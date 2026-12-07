#!/usr/bin/env python3
"""Judge a pull request by the base branch's checks (the job `base` of .github/workflows/checks.yml).

    git show "HEAD^1:maintain/from_base.py" > "$dir/from_base.py"
    python3 -I "$dir/from_base.py" --base-sha BASE --head-sha HEAD

Run in a checkout of the merge commit that GitHub makes for a pull request, with the full history and the tags.
The workflow takes this file from the base commit, HEAD^1, never from the pull request, and runs it from a
directory of its own. It then:

- checks that HEAD is a merge commit whose second parent is the pull request's head, --head-sha, and whose first
  parent is the base, --base-sha, or a later commit of the base branch. The first parent is the base it judges by.
- fails when the pull request changes .github/workflows/checks.yml, the job that runs this, or the runner of the
  suite, checks/expected_tests.py or checks/suite_runner.py: the base branch cannot judge what judges it.
- makes the tree of the data: the merge commit, with the code of the checks taken from the base, in checks/ and in
  maintain/, and each file of code that only the pull request has left empty, so that a link to it leads somewhere.
  It runs the base's maintain/generate.py --check, checks/check_register.py on register.json and REGISTER.md, and
  maintain/released_text.py there. So the base's scripts read the pull request's ratchet.json, register.json,
  generated text and changelog, and none of the pull request's code runs.
- makes the tree of the code: the base commit, with the pull request's code of the checks, in checks/ and in
  maintain/, but the base's tests and the base's runner of the suite. It runs the base's expected_tests.py there, and then the base's
  test_released_text.py --released-copy, which takes a copy of that tree through the release steps and runs the
  base's suite on it once more (D-2026-11-24-faster-suite). So the base's tests and fixtures, under the base's
  runner, judge the pull request's checks, on the base's data, before and after a release.
- makes the snapshot: the merge commit as it stands, every file it tracks, with nothing taken from the base. It runs the
  base's checks/secret_scan.py, from the tree of the data, on the snapshot: the script is the base's, and every file it
  reads is the merge's, the pull request's code of the checks and its tests among them. Neither tree above holds every
  file of the merge. A base that has no checks/secret_scan.py runs no scan, and says so: a pull request that removes
  the scan is caught by the base's own test of it, in the tree of the code.

The code of the checks is the same in each of its two directories, checks/ and maintain/ (D-2026-11-27-maintain-apart):
every file directly in it whose name ends in .py, and every file in a directory in it other than fixtures/. The tests
are the files test_*.py directly in either, and the runner is checks/expected_tests.py and checks/suite_runner.py.
Everything else, checks/fixtures/ and checks/README.md among it, is data: generate.py writes part of it.

When one of these fails, it prints why, and which paths the pull request changes that the base judges by. It never
passes a pull request silently. Which changes the base cannot judge, and how such a pull request is merged, is in
maintain/README.md#from_basepy.

Standard library only. CI runs it on Python 3.9 and the newest Python 3.
"""

import sys

# No bytecode is written next to the checks, where a link could lead it out of the repo (round 3 of #100).
sys.dont_write_bytecode = True

import argparse
import os
import re
import shutil
import subprocess
import tempfile

WORKFLOW = ".github/workflows/checks.yml"
RUNNER = ("checks/expected_tests.py", "checks/suite_runner.py")
# The directories that hold the code of the checks: what a project runs, and what only Ratchet's own maintenance runs.
CODE = ("checks", "maintain")
SHA = re.compile(r"^[0-9a-f]{40}\Z")
# What the base runs in each tree, from the top of the tree. Each is a command that the job `own`, or the job
# `released`, also runs on the pull request's own checks. The suite on a released copy runs in the tree of the code,
# so that the base's tests judge the pull request's checks after a release too, as they did when that run was a
# part of ReleaseSteps in the suite (D-2026-11-24-faster-suite).
DATA_COMMANDS = (
    ("maintain/generate.py", "--check"),
    ("checks/check_register.py", "register.json", "--markdown", "REGISTER.md"),
    ("maintain/released_text.py",),
)
CODE_COMMANDS = (
    ("checks/expected_tests.py",),
    ("checks/test_released_text.py", "--released-copy"),
)
# What the base runs on the snapshot, the merge as it stands: each command is the base's script, run from the tree of
# the data, with the snapshot's path after it. The job `own` runs the same scan through checks/test_secret_scan.py.
SNAPSHOT_COMMANDS = (
    ("checks/secret_scan.py",),
)
WHY = ("The base branch's checks judge a pull request: its scripts read the pull request's data, and its tests and "
       "runner judge the pull request's checks. A pull request that changes the workflow or the runner of the suite, "
       "or changes a check or the form of a data file in a way the base's tests reject, leaves the job red. When the "
       "maintainer has read the change, and the red is that deliberate incompatibility and no other failure, the "
       "maintainer merges it by the sole owner's bypass, with the reason in the pull request's first lines "
       "(ratchet.protected-main, D-2026-11-29-sole-owner-bypass). Nothing here passes it silently.")


class JudgeError(Exception):
    pass


def git(repo, *args, data=None):
    """What git prints, as bytes. Raises JudgeError when it fails."""
    # Every path is a path, never a pattern: a name such as "checks/*.py" means that one file.
    result = subprocess.run(["git", "--literal-pathspecs", "-C", repo] + list(args), input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode != 0:
        raise JudgeError("git %s failed: %s" % (" ".join(args), result.stderr.decode("utf-8", "replace").strip()))
    return result.stdout


def rev(repo, name):
    return git(repo, "rev-parse", "--verify", "--quiet", name + "^{commit}").decode("ascii").strip()


def files(repo, commit):
    """Every path that commit tracks, as text."""
    listed = git(repo, "ls-tree", "-r", "-z", "--name-only", commit)
    return [path.decode("utf-8", "surrogateescape") for path in listed.split(b"\0") if path]


def is_code(path):
    """Whether a path is code of the checks: a .py file directly in checks/ or maintain/, or any file in a directory in
    either other than fixtures/."""
    parts = path.split("/")
    if parts[0] not in CODE or len(parts) < 2:
        return False
    if len(parts) == 2:
        return parts[1].endswith(".py")
    return parts[1] != "fixtures"


def is_test(path):
    parts = path.split("/")
    return len(parts) == 2 and parts[0] in CODE and parts[1].startswith("test_") and parts[1].endswith(".py")


def judged_by(path):
    """Whether the base judges by a path: the code of the checks, or the workflow that runs them."""
    return is_code(path) or path == WORKFLOW


def the_base(repo, base_sha, head_sha):
    """The commit to judge by: the first parent of HEAD, after checking that HEAD is the merge of head_sha into the base."""
    for name, value in (("--base-sha", base_sha), ("--head-sha", head_sha)):
        if not SHA.match(value or ""):
            raise JudgeError("%s must be a full commit id of 40 lowercase hex digits, and it is %r" % (name, value))
    parents = git(repo, "rev-list", "--parents", "-n", "1", "HEAD").decode("ascii").split()[1:]
    if len(parents) != 2:
        raise JudgeError("HEAD is not the merge commit of a pull request: it has %d parent(s), not 2. Check out the merge "
                         "commit that GitHub makes, as actions/checkout does on pull_request" % len(parents))
    base, head = parents
    if head != head_sha:
        raise JudgeError("the second parent of HEAD is %s, not the pull request's head %s" % (head, head_sha))
    if base != base_sha and subprocess.run(["git", "-C", repo, "merge-base", "--is-ancestor", base_sha, base]).returncode != 0:
        raise JudgeError("the first parent of HEAD, %s, is not the base %s or a later commit of it" % (base, base_sha))
    return base


def tree(repo, commit, path):
    """A work tree of its own at path, detached at commit, sharing the repo's objects and tags."""
    git(repo, "worktree", "add", "--quiet", "--detach", path, commit)
    return path


def swap(work, remove, add_from, add):
    """In the work tree, remove the paths in remove, then check out the paths in add from the commit add_from."""
    if remove:
        git(work, "rm", "-q", "-r", "-f", "--ignore-unmatch", "--pathspec-from-file=-", "--pathspec-file-nul",
            data=b"\0".join(path.encode("utf-8", "surrogateescape") for path in remove))
    if add:
        git(work, "checkout", add_from, "--pathspec-from-file=-", "--pathspec-file-nul",
            data=b"\0".join(path.encode("utf-8", "surrogateescape") for path in add))


def placeholders(work, paths):
    """Write an empty file at each path in the work tree, so that a link to it leads somewhere and none of its code runs."""
    for path in paths:
        full = os.path.join(work, *path.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "x", encoding="utf-8"):
            pass


def run(work, command):
    """Run one command of the base in a work tree. Returns its exit status. Its output goes where this process's goes."""
    sys.stdout.flush()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.call([sys.executable, "-B"] + list(command), cwd=work, env=env)


def judge(repo, base, head="HEAD", data_commands=DATA_COMMANDS, code_commands=CODE_COMMANDS, snapshot_commands=SNAPSHOT_COMMANDS):
    """Judge head by the checks of base. Returns the problems, each as a line of text."""
    problems = []
    # By commit id: in a work tree of its own, a name such as HEAD names that tree's commit.
    base, head = rev(repo, base), rev(repo, head)
    base_files, head_files = files(repo, base), files(repo, head)
    changed = [path.decode("utf-8", "surrogateescape") for path in
               git(repo, "diff", "-z", "--name-only", "--no-renames", base, head).split(b"\0") if path]
    if WORKFLOW in changed:
        problems.append("the pull request changes %s, the job that runs these checks. The base branch cannot judge the "
                        "job that judges it" % WORKFLOW)
    # The base's runner judges in both trees, so a runner that the pull request softens would never be judged here, and
    # once merged it would be the base's runner for the next pull request (round 1 of #121).
    for path in RUNNER:
        if path in changed:
            problems.append("the pull request changes %s, the runner of the suite. The base branch cannot judge the runner "
                            "that judges it" % path)
    scratch = os.path.realpath(tempfile.mkdtemp(prefix="ratchet-from-base-"))
    works = []
    try:
        # The tree of the data: the merge, with the base's code of the checks, from both directories. None of the pull
        # request's code is left in it, so a softened maintain/generate.py of the pull request never judges its data.
        data = tree(repo, head, os.path.join(scratch, "data"))
        works.append(data)
        swap(data, [path for path in head_files if is_code(path)], base, [path for path in base_files if is_code(path)])
        # A file of code that only the pull request has is there, empty: a link to it from the data leads somewhere, and a
        # module that would stand in for one the base imports, such as json.py, has nothing in it.
        placeholders(data, sorted(set(path for path in head_files if is_code(path)) - set(base_files)))
        # The tree of the code: the base, with the pull request's code of the checks from both directories, file by file,
        # but the base's tests and runner. Only code is taken from the pull request, never a whole directory.
        code = tree(repo, base, os.path.join(scratch, "code"))
        works.append(code)
        theirs = [path for path in head_files if is_code(path) and not is_test(path) and path not in RUNNER]
        ours = [path for path in base_files if is_code(path) and not is_test(path) and path not in RUNNER]
        swap(code, ours, head, theirs)
        for name, work, commands in (("data", data, data_commands), ("code", code, code_commands)):
            for command in commands:
                shown = "python3 " + " ".join(command)
                # Every script it runs is the base's. One that the base does not have would be the pull request's file,
                # or the empty one in its place, which passes: the base cannot judge by a check it does not have.
                if command[0] not in base_files:
                    problems.append("the base has no %s, so its `%s` cannot judge the tree of the %s" % (command[0], shown, name))
                    continue
                print("from_base: in the tree of the %s: %s" % (name, shown))
                status = run(work, command)
                if status != 0:
                    problems.append("the base's `%s` failed in the tree of the %s, with exit status %d" % (shown, name, status))
        # The snapshot is made only when the base has a script to run on it.
        snapshot = None
        for command in snapshot_commands:
            shown = "python3 " + " ".join(command)
            if command[0] not in base_files:
                print("from_base: the base has no %s, so its `%s` does not run on the merge as it stands" % (command[0], shown))
                continue
            if snapshot is None:
                snapshot = tree(repo, head, os.path.join(scratch, "snapshot"))
                works.append(snapshot)
            print("from_base: on the merge as it stands, with the base's script: %s" % shown)
            status = run(data, tuple(command) + (snapshot,))
            if status != 0:
                problems.append("the base's `%s` failed on the merge as it stands, with exit status %d" % (shown, status))
    finally:
        for work in works:
            subprocess.run(["git", "-C", repo, "worktree", "remove", "--force", work], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.rmtree(scratch, ignore_errors=True)
        subprocess.run(["git", "-C", repo, "worktree", "prune"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if problems:
        touched = [path for path in changed if judged_by(path)]
        problems.append("paths this pull request changes that the base judges by: %s" % (", ".join(touched) if touched else "none"))
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description="Judge a pull request by the base branch's checks.")
    parser.add_argument("--base-sha", required=True, help="the base of the pull request, github.event.pull_request.base.sha")
    parser.add_argument("--head-sha", required=True, help="the head of the pull request, github.event.pull_request.head.sha")
    parser.add_argument("--repo", default=".", help="the checkout of the merge commit")
    args = parser.parse_args(argv)
    repo = os.path.realpath(args.repo)
    try:
        base = the_base(repo, args.base_sha, args.head_sha)
        print("from_base: judging %s, the merge of %s, by the checks of the base %s" % (rev(repo, "HEAD"), args.head_sha, base))
        problems = judge(repo, base)
    except JudgeError as error:
        problems = [str(error)]
    if problems:
        print("from_base: FAIL: the base branch's checks do not pass this pull request:")
        for problem in problems:
            print("- " + problem)
        print(WHY)
        return 1
    print("from_base: the base branch's checks pass this pull request, in the tree of the data and in the tree of the code.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
