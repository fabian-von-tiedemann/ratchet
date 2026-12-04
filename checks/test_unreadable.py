"""Files that cannot be read, and --check against the real run for a file a row names in stands_in (#162).

    python3 -m unittest discover -s checks -v

init.py, in --check and in a real run, and check_register.py never stop with a traceback because a file they read
cannot be read. A file the run judges fails it with exit 1, a file it needs to run at all stops it with exit 2, and the
git config, read only to find the remote, is said to be unknown and the run goes on.

The tests close the class by record and replay. Each mode below runs once with the two primitives that open a file,
builtins.open and os.open, traced, in init.py and in the register check that a real run starts as a child process, and
every path opened for reading is recorded. Then the mode runs again once for each recorded path, with that path made
unreadable by the same hook, an injected PermissionError, so no chmod and no dependence on who runs the tests. A reader
added later in these modes is recorded, and so is tested. The guarantee is for the modes that run here, not for every
mode.

Then --check and a real run are compared, line for line, on the problems they print for each file a start writes that
a register can name in stands_in, the files taken from init.py's own plan and the path validator of check_register.py.

Each project is a git repo in a directory from tempfile, with a clone of a copy of this checkout as its .ratchet, as in
test_init.py. Standard library only.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import check_register  # noqa: E402
import init  # noqa: E402
import registry  # noqa: E402
import testing  # noqa: E402

# The variable that hands the hook its orders. It does not start with PYTHON, so the register check that a real run
# starts with python3 -E still sees it.
ORDERS = "RATCHET_TEST_FAULTS"
UNREADABLE = ("cannot be read", "Permission denied")

# Installed first in each traced process: every open for reading, with builtins.open or os.open, records the path it
# opens, resolved, and the one path named unreadable raises PermissionError, as a file with no read permission does.
HOOK = r'''
import builtins, errno, json, os, sys
_orders = json.loads(os.environ["%s"])
_real_open, _real_os_open = builtins.open, os.open

def _opened(path):
    if isinstance(path, int):
        return
    name = os.path.realpath(os.fsdecode(path))
    if _orders.get("record"):
        with _real_open(_orders["record"], "a", encoding="utf-8") as handle:
            handle.write(name + "\n")
    if name == _orders.get("unreadable"):
        raise PermissionError(errno.EACCES, "Permission denied", os.fsdecode(path))

def _open(file, mode="r", *args, **kwargs):
    if not set(mode) & set("wxa+"):
        _opened(file)
    return _real_open(file, mode, *args, **kwargs)

def _os_open(path, flags, *args, **kwargs):
    if not flags & (os.O_WRONLY | os.O_RDWR):
        _opened(path)
    return _real_os_open(path, flags, *args, **kwargs)

builtins.open = _open
os.open = _os_open
''' % ORDERS

# A script run under the hook: python3 -c CHILD <script> <its arguments>.
CHILD = HOOK + r'''
import runpy
sys.argv = sys.argv[1:]
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
runpy.run_path(sys.argv[0], run_name="__main__")
'''

# init.py run under the hook, from the project's root as README says, with the register check it starts at the end of a
# real run put under the hook too.
INIT = HOOK + r'''
import subprocess
sys.path.insert(0, os.path.join(os.getcwd(), ".ratchet", "checks"))
import init
_run = subprocess.run

def _traced(command, *args, **kwargs):
    if isinstance(command, list) and command[1:3] == ["-E", "-s"] and command[3].endswith("check_register.py"):
        command = command[:3] + ["-c", %r] + command[3:]
    return _run(command, *args, **kwargs)

init.subprocess.run = _traced
sys.exit(init.main(sys.argv[1:]))
''' % CHILD


def environment():
    return testing.environment(LC_ALL="C")


def git(cwd, *args):
    return testing.git(cwd, *args, env=environment(), options=[
        "-c", "user.name=Ratchet test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false",
        "-c", "init.defaultBranch=main"] + testing.quiet_options())


def run(code, args, cwd, orders):
    """Run python3 -c code with args in cwd, the hook given orders. (exit code, output)."""
    env = dict(environment(), PWD=cwd)
    env[ORDERS] = json.dumps(orders)
    result = subprocess.run([sys.executable, "-B", "-c", code] + list(args), cwd=cwd, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, universal_newlines=True)
    return result.returncode, result.stdout


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def filled_in(text):
    for placeholder in check_register.PLACEHOLDERS:
        text = text.replace(placeholder, "Filled in.")
    return text


def problem_lines(output, after):
    """The lines indented under the first line of output that starts with after, up to the first line that is not."""
    lines = output.split("\n")
    start = next(number for number, line in enumerate(lines) if line.startswith(after)) + 1
    found = []
    for line in lines[start:]:
        if not line.startswith("  "):
            break
        if not line.startswith("  FAIL: "):
            found.append(line)
    return found


class Unreadable(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.base = tempfile.mkdtemp(prefix="ratchet-test-")
        cls.source = os.path.join(cls.base, "ratchet")
        shutil.copytree(ROOT, cls.source, ignore=shutil.ignore_patterns(".git", "__pycache__", "fixtures", ".claude"))
        git(cls.source, "init", "-q")
        git(cls.source, "add", "-A")
        git(cls.source, "commit", "-q", "-m", "Ratchet as it stands")
        cls.ratchet = registry.load(os.path.join(ROOT, "ratchet.json"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.base)

    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="ratchet-test-")
        self.addCleanup(shutil.rmtree, self.directory)
        self.count = 0

    def project(self, prepare=None):
        """A new project: a git repo with .ratchet cloned into it, prepared by prepare(project)."""
        self.count += 1
        project = os.path.join(self.directory, "project-%d" % self.count)
        os.mkdir(project)
        git(project, "init", "-q")
        git(project, "clone", "-q", self.source, ".ratchet")
        if prepare:
            prepare(project)
        return project

    def worktree(self):
        """A new project that is a worktree, with a .git file, of a repo whose config names a remote."""
        self.count += 1
        main = os.path.join(self.directory, "main-%d" % self.count)
        os.mkdir(main)
        git(main, "init", "-q")
        git(main, "commit", "-q", "--allow-empty", "-m", "start")
        git(main, "remote", "add", "origin", "https://example.invalid/demo.git")
        project = os.path.join(self.directory, "worktree-%d" % self.count)
        git(main, "worktree", "add", "-q", project)
        git(project, "clone", "-q", self.source, ".ratchet")
        return project

    def recorded(self, code, args, cwd):
        """(exit code, output, the paths opened for reading, resolved, in the order first opened) of one traced run."""
        record = os.path.join(self.directory, "record-%d" % self.count)
        self.count += 1
        result = run(code, args, cwd, {"record": record})
        with open(record, encoding="utf-8") as handle:
            paths = list(dict.fromkeys(handle.read().split("\n")[:-1]))
        os.remove(record)
        return result + (paths,)

    def replay(self, mode, code, args, fresh, classify):
        """Run a mode once traced, then once for each path it read under the directory of the test, that path made
        unreadable, each on a project from fresh(), and assert the policy that classify(path, project) gives for it:
        (the exit code, a text the output must hold or None, a text it must not hold or None). The relative names of
        the paths replayed."""
        project = fresh()
        baseline, output, paths = self.recorded(code, args, project)
        self.assertNotIn("Traceback", output, "%s: %s" % (mode, output))
        inside = os.path.realpath(self.directory)
        replayed = []
        for path in paths:
            if os.path.commonpath([inside, path]) != inside:
                continue
            target = fresh()
            name = os.path.relpath(path, os.path.realpath(project))
            if name.startswith(".."):
                # A file outside the project, as the common directory of a worktree: its place for target, named by
                # its path under the directory of the test.
                path = self.moved(path, project, target)
                name = os.path.relpath(path, inside)
            else:
                path = os.path.join(os.path.realpath(target), name)
            expected, holds, lacks = classify(name, baseline)
            code_, said = run(code, args, target, {"unreadable": path})
            with self.subTest(mode=mode, unreadable=name):
                self.assertNotIn("Traceback", said, said)
                self.assertEqual(code_, expected, said)
                named = [line for line in said.split("\n")
                         if name.replace(os.sep, "/") in line and any(words in line for words in UNREADABLE)]
                self.assertTrue(named, "%s is not named as unreadable:\n%s" % (name, said))
                if holds:
                    self.assertIn(holds, said)
                if lacks:
                    self.assertNotIn(lacks, said)
            replayed.append(name.replace(os.sep, "/"))
        return replayed

    def moved(self, path, project, target):
        """path, a file outside project that belongs to it, as the common directory of a worktree, at its place for
        target: the same path under the directory of target's repo."""
        source, moved = os.path.realpath(project), os.path.realpath(target)
        source_main = os.path.join(os.path.dirname(source), os.path.basename(source).replace("worktree-", "main-"))
        target_main = os.path.join(os.path.dirname(moved), os.path.basename(moved).replace("worktree-", "main-"))
        self.assertEqual(os.path.commonpath([source_main, path]), source_main, path)
        # The repo names the worktree's own directory after the worktree, as .git/worktrees/worktree-<n>.
        return target_main + path[len(source_main):].replace(os.path.basename(source), os.path.basename(moved))

    def init_policy(self, name, baseline):
        """What init.py does when the file name, relative to the project, cannot be read."""
        parts = name.split(os.sep)
        if parts[0] == ".ratchet" or name == ".git":
            return 2, None, None
        if os.path.basename(name) in ("config", "commondir"):
            # Never that the config names no remote: it may name one.
            return baseline, "so the repo's remote is unknown", "names no remote"
        if name == ".gitignore":
            return 1, "Check that it has the line /.ratchet/", "does not ignore .ratchet"
        return 1, None, None

    def test_init_names_every_file_it_cannot_read_with_its_exit_code(self):
        def gitignore(project):
            write(os.path.join(project, ".gitignore"), "build/\n")

        def started(project):
            gitignore(project)
            code, output = run(INIT, [], project, {})
            self.assertEqual(code, 0, output)

        def own(project):
            gitignore(project)
            write(os.path.join(project, "AGENTS.md"), "# Our rules\n\nNo secrets.\n<!-- ratchet:rule ratchet.no-secrets -->\n")

        def adopted(project):
            own(project)
            code, output = run(INIT, ["--adopt", "ratchet.no-secrets"], project, {})
            self.assertEqual(code, 0, output)

        # A started project is not changed by a second run, so one serves every replay of that mode.
        second = self.project(started)
        adopted_once = self.project(adopted)
        modes = (
            ("a start", [], lambda: self.project(gitignore)),
            ("a second run", [], lambda: second),
            ("a second run, --check", ["--check"], lambda: second),
            # With --name the project's name is not looked for in the git config, so only the rules that wait for a
            # remote read it.
            ("a second run, --name, --check", ["--check", "--name", "demo"], lambda: second),
            ("a start in a worktree, --check", ["--check"], self.worktree),
            ("adopt mode, --adopt", ["--adopt", "ratchet.no-secrets"], lambda: self.project(own)),
            ("adopt mode, --adopt, --check", ["--check", "--adopt", "ratchet.no-secrets"], lambda: self.project(own)),
            ("adopt mode again, --check", ["--check"], lambda: adopted_once),
        )
        replayed = set()
        for mode, args, fresh in modes:
            replayed.update(self.replay(mode, INIT, args, fresh, self.init_policy))
        # The tracer saw the readers the issue names, so a replay that records nothing cannot pass.
        for name in ("AGENTS.md", "register.json", "REGISTER.md", ".github/workflows/ratchet.yml", ".gitignore", ".git",
                     ".git/config", ".ratchet/ratchet.json", ".ratchet/templates/AGENTS.md"):
            self.assertIn(name, replayed)
        self.assertTrue(any(name.endswith("commondir") for name in replayed), sorted(replayed))

    def test_check_register_names_every_file_it_cannot_read_with_its_exit_code(self):
        script = os.path.join(".ratchet", "checks", "check_register.py")

        def project():
            def prepare(project):
                code, output = run(INIT, [], project, {})
                self.assertEqual(code, 0, output)
                path = os.path.join(project, "AGENTS.md")
                with open(path, encoding="utf-8") as handle:
                    write(path, filled_in(handle.read()))
                with open(os.path.join(project, "register.json"), encoding="utf-8") as handle:
                    register = json.load(handle)
                # The generated block in its own file, and a row by reference whose marker stands in another.
                register["instructions"] = "RULES.md"
                key = next(key for key in registry.rules_by_key(self.ratchet)
                           if key not in [rule["key"] for rule in register["adopted"]])
                register["adopted"].append(init.reference_row(key, "OURS.md", self.ratchet))
                write(os.path.join(project, "register.json"), json.dumps(register, indent=2) + "\n")
                write(os.path.join(project, "OURS.md"), "# Ours\n" + check_register.MARKER % key + "\n")
                write(os.path.join(project, "RULES.md"), check_register.render_block(register))
                write(os.path.join(project, "REGISTER.md"), check_register.render(register))
            return self.project(prepare)

        shared = project()

        def policy(name, baseline):
            return (2 if name == os.path.join(".ratchet", "ratchet.json") else 1), None, None

        modes = (
            ("--markdown and --agents", ["register.json", "--markdown", "REGISTER.md", "--agents", "AGENTS.md"]),
            ("--print-instructions", ["register.json", "--print-instructions"]),
        )
        replayed = set()
        for mode, args in modes:
            code, output = run(CHILD, [script] + args, shared, {})
            self.assertEqual(code, 0, output)
            replayed.update(self.replay(mode, CHILD, [script] + args, lambda: shared, policy))
        for name in ("register.json", "REGISTER.md", "AGENTS.md", "OURS.md", "RULES.md", ".ratchet/ratchet.json"):
            self.assertIn(name, replayed)

    def test_check_and_a_real_run_print_the_same_problems_for_a_file_a_start_writes_that_a_row_names(self):
        # The files a start writes, from init.py's own plan, that the register's path validator accepts in stands_in.
        empty = self.project()
        code, output = run(INIT, ["--check"], empty, {})
        self.assertEqual(code, 0, output)
        planned = re.findall(r"(?m)^would write +(\S+)$", output)
        eligible = [name for name in planned if check_register.instructions_problem(name, check_register.STANDS_IN) is None]
        self.assertEqual(sorted(eligible), ["AGENTS.md", "CLAUDE.md", "REGISTER.md"])
        for name in eligible:
            def prepare(project):
                register = json.loads(init.register_text("demo", self.ratchet))
                key = next(key for key in registry.rules_by_key(self.ratchet)
                           if key not in [rule["key"] for rule in register["adopted"]])
                register["adopted"].append(init.reference_row(key, name, self.ratchet))
                write(os.path.join(project, "register.json"), json.dumps(register, indent=2) + "\n")
            project = self.project(prepare)
            with self.subTest(stands_in=name):
                checked, check_output = run(INIT, ["--check"], project, {})
                real, output = run(INIT, [], project, {})
                self.assertIn("init: a new start", check_output)
                expected = problem_lines(check_output, "init: the register it would leave does not pass")
                found = problem_lines(output, "init: python3 ")
                self.assertTrue(expected, check_output)
                self.assertEqual(expected, found, check_output + output)
                self.assertEqual((checked, real), (1, 1), check_output + output)


if __name__ == "__main__":
    unittest.main()
