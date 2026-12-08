#!/usr/bin/env python3
"""Fail when released text is not as it stood at its tag (repo.version, repo.tags-stay).

    python3 maintain/released_text.py      in a checkout that holds the tags

See "released_text.py" in maintain/README.md.
"""

import sys

# No bytecode is written next to the checks, where a link could lead it out of the repo (round 3 of #100).
sys.dont_write_bytecode = True
# Its own directory and checks/ on the path, named explicitly, so that python3 -I, which leaves the script's directory
# out of sys.path, still finds the modules beside it and the modules of the checks it uses.
import os  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "checks"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import argparse
import os
import re
import subprocess

import form
import registry

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAG = re.compile(r"^v([0-9]+\.[0-9]+)\Z")
HEADING = re.compile(r"^## ([0-9]+\.[0-9]+) \([0-9]{4}-[0-9]{2}-[0-9]{2}\)\Z")
UNRELEASED = re.compile(r"^## ([0-9]+\.[0-9]+) \(unreleased\)\Z")


class GitError(Exception):
    pass


def git(root, *args):
    """The bytes git prints, or None when it fails with "does not exist" or the like. Raises GitError when git cannot run."""
    try:
        result = subprocess.run(["git", "-C", root] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError as error:
        raise GitError(str(error))
    if result.returncode != 0:
        return None
    return result.stdout


def text(data, name):
    """The text of a file's bytes, as strict UTF-8 with CRLF read as LF."""
    try:
        return data.decode("utf-8", errors="strict").replace("\r\n", "\n")
    except UnicodeDecodeError as error:
        raise ValueError("%s: is not valid UTF-8, at byte %d" % (name, error.start))


def entries(changelog):
    """[(heading, text of the entry)], in order. An entry runs from a line that starts with "## " to the next one, or to the end."""
    starts = [match.start() for match in re.finditer(r"^## ", changelog, re.M)]
    return [(changelog[a:].split("\n", 1)[0], changelog[a:b]) for a, b in zip(starts, starts[1:] + [len(changelog)])]


def version_of(heading):
    match = HEADING.match(heading) or UNRELEASED.match(heading)
    return match.group(1) if match else None


def tags(root):
    """Return ({version: tag}, problems)."""
    toplevel = git(root, "rev-parse", "--show-toplevel")
    if toplevel is None or os.path.realpath(toplevel.decode("utf-8", "replace").strip()) != os.path.realpath(root):
        return {}, ["cannot list the tags: %s is not the top of a git checkout" % root]
    listed = git(root, "tag", "--list")
    if listed is None:
        return {}, ["cannot list the tags of %s" % root]
    found, problems = {}, []
    for tag in listed.decode("utf-8", "replace").split():
        match = TAG.match(tag)
        if match:
            found[match.group(1)] = tag
        else:
            problems.append("the tag %r is not of the form vMAJOR.MINOR, so the check does not know what it releases" % tag)
    if not found and not problems:
        problems.append("there are no tags, so nothing released can be compared. Fetch them: in CI the checkout needs fetch-depth: 0")
    return found, problems


def check(root):
    """Return (problems, summary, note). The note is form_check's line on how the form stands, or None."""
    released, problems = tags(root)
    path = os.path.join(root, "CHANGELOG.md")
    if not os.path.isfile(path):
        return problems + ["CHANGELOG.md: the file is missing"], None, None
    with open(path, "rb") as handle:
        try:
            current = entries(text(handle.read(), "CHANGELOG.md"))
        except ValueError as error:
            return problems + [str(error)], None, None
    by_version, counted = {}, {}
    for heading, entry in current:
        version = version_of(heading)
        if version is None:
            problems.append('CHANGELOG.md: %r is not the heading of an entry. An entry is headed "## <version> (<date>)", and the '
                            'first may be headed "## <version> (unreleased)"' % heading)
            continue
        counted[version] = counted.get(version, 0) + 1
        by_version.setdefault(version, (heading, entry))
    problems += ["CHANGELOG.md: the entry of %s stands %d times" % (v, n) for v, n in sorted(counted.items()) if n > 1]

    compared = 0
    for version, tag in sorted(released.items(), key=lambda item: tuple(int(p) for p in item[0].split("."))):
        if version not in by_version:
            problems.append("the tag %s has no entry in CHANGELOG.md" % tag)
        data = git(root, "show", "%s:CHANGELOG.md" % tag)
        if data is None:
            continue
        try:
            then = entries(text(data, "CHANGELOG.md at %s" % tag))
        except ValueError as error:
            problems.append(str(error))
            continue
        for heading, entry in then:
            compared += 1
            now = by_version.get(version_of(heading))
            if now is None:
                problems.append("CHANGELOG.md has no entry %s, which the tag %s holds" % (heading, tag))
            elif now != (heading, entry):
                problems.append("CHANGELOG.md: the entry %s is not as it stood at the tag %s" % (now[0], tag))
    pending = None
    for number, (heading, _) in enumerate(current):
        version = version_of(heading)
        if UNRELEASED.match(heading):
            if number > 0:
                problems.append('CHANGELOG.md: the entry %s is headed "(unreleased)", and only the first entry may be. '
                                "An entry is released from the moment it has a date" % heading)
            elif version in released:
                problems.append('CHANGELOG.md: the entry %s is headed "(unreleased)", and the tag %s exists. '
                                "A released version stays released" % (heading, released[version]))
            else:
                pending = version
        elif number > 0 and version is not None and version not in released:
            problems.append("CHANGELOG.md: the entry %s has no tag v%s. Only the first entry may be a version that is not yet released" % (heading, version))

    path = os.path.join(root, "ratchet.json")
    state, version = None, None
    if not os.path.isfile(path):
        problems.append("ratchet.json: the file is missing")
    else:
        with open(path, "rb") as handle:
            data = handle.read()
        source, version = None, None
        try:
            source = text(data, "ratchet.json")
            parsed = registry.strict_loads(source)
        except RecursionError:
            problems.append("ratchet.json: not a valid data file: it is nested too deeply")
        except ValueError as error:
            problems.append(str(error) if source is None else "ratchet.json: not a valid data file: %s" % error)
        else:
            invalid = registry.validate(parsed, root)
            problems += ["ratchet.json: %s" % problem for problem in invalid]
            if not invalid:
                version = parsed["version"]
        if version is not None:
            if version in released:
                then = git(root, "show", "%s:ratchet.json" % released[version])
                if then is None:
                    problems.append("ratchet.json: names %s, which is released, and the tag %s holds no ratchet.json" % (version, released[version]))
                else:
                    try:
                        same = text(then, "ratchet.json at %s" % released[version]) == source
                    except ValueError as error:
                        problems.append(str(error))
                        same = True
                    if not same:
                        problems.append("ratchet.json: names %s, which is released, and is not as it stood at the tag %s. "
                                        "A change to the rules raises the version" % (version, released[version]))
                    state = "ratchet.json is as it stood at the tag %s." % released[version]
            else:
                state = "ratchet.json names %s, which has no tag yet." % version
    note = None
    if version is not None and released:
        first = current[0] if current and version_of(current[0][0]) not in released else None
        found, note = form_check(root, parsed, released, first)
        problems += found
    if pending is not None:
        state = ((state or "") + " The first entry, %s, is unreleased." % pending).strip()
    summary = "%d entries in %d tags, each as it stood there. Every tag has an entry. %s" % (compared, len(released), state or "")
    return problems, summary.strip(), note


def form_now(root, ratchet):
    """The form of the checkout: its ratchet.json, already read and valid, and the paths of its two registers. Raises
    form.Unreadable."""
    def read(path):
        full = os.path.join(root, *path.split("/"))
        if not os.path.isfile(full):
            raise form.Unreadable("%s: the file is missing" % path)
        with open(full, "rb") as handle:
            return handle.read()
    return ratchet, form.register_form(read, lambda path: path)


def form_then(root, tag):
    """The form at a tag: its ratchet.json, read with upgrade.load_older, and the paths of its two registers. Raises
    form.Unreadable."""
    def read(path):
        data = git(root, "show", "%s:%s" % (tag, path))
        if data is None:
            raise form.Unreadable("%s at %s: the file is missing" % (path, tag))
        return data
    return (form.ratchet_form("ratchet.json at %s" % tag, read("ratchet.json")),
            form.register_form(read, lambda path: "%s at %s" % (path, tag)))


def form_differences(then, now, first):
    """Each difference of form, as text: those of form.differences, then the first entry of the changelog when it lists
    a change of form. first is (heading, entry) of the first entry while its version has no tag, or None."""
    found = ["%s: %s" % (part, change) for part, change in form.differences(then[0], now[0], then[1], now[1])]
    if first is not None and form.lists_change(first[1]):
        found.append('CHANGELOG.md: the first entry, %s, lists a change of form, under a line "%s"' % (first[0], form.MARKER))
    return found


def form_check(root, ratchet, released, first):
    """(problems, note) for the form of the checkout against the newest tag (repo.version, issue #71).

    ratchet is the checkout's ratchet.json, read and valid, released is {version: tag}, and first is as
    form_differences takes it. The note is one line on how the form stands, or None."""
    version = ratchet["version"]
    newest = max(released, key=registry.version_key)
    tag, major, tagged = released[newest], registry.version_key(version)[0], registry.version_key(newest)[0]
    if major != tagged:
        return [], "The form is not compared: %s has another major version than the newest tag, %s." % (version, tag)
    try:
        found = form_differences(form_then(root, tag), form_now(root, ratchet), first)
    except form.Unreadable as error:
        reason = str(error).replace("\n", "; ")
        if major == 0:
            return [], ("The form cannot be read at the newest tag, %s, which fails nothing while the major version is 0: "
                        "%s" % (tag, reason))
        return ["the form cannot be read at the newest tag, %s, or in this checkout, and %s has its major version, so "
                "it must keep its form (repo.version): %s" % (tag, version, reason)], None
    if major == 0:
        if not found:
            return [], ("The form is as it stood at %s. While the major version is 0, a minor version may change it "
                        "(D-2026-11-18-form-change-before-1-0)." % tag)
        return [], ("The form differs from %s, which a minor version may do while the major version is 0 "
                    "(D-2026-11-18-form-change-before-1-0): %s." % (tag, "; ".join(found)))
    if not found:
        return [], "The form is as it stood at %s, as %s keeps it within the major version %d (repo.version)." % (tag, version, major)
    return ["the form is not as it stood at %s, and %s has its major version %d. Only a major version changes the form "
            "(repo.version): %s" % (tag, version, major, change) for change in found], None


def main(argv=None):
    parser = argparse.ArgumentParser(description="Fail when released text is not as it stood at its tag.")
    parser.add_argument("--root", default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        problems, summary, note = check(os.path.abspath(args.root))
    except GitError as error:
        problems, summary, note = ["cannot run git: %s" % error], None, None
    if problems:
        print("released_text: FAIL: %d problem(s). Released text must stay as it stood at its tag (repo.tags-stay), and from 1.0 the form within a major version (repo.version):" % len(problems))
        for problem in problems:
            print("- " + problem)
    else:
        print("released_text: released text matches its tags: " + summary)
    if note is not None:
        print("released_text: " + note)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
