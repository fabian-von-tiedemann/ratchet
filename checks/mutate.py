#!/usr/bin/env python3
"""Fail when a guard listed in checks/mutations.json can be taken out and every test that names it still passes.

    python3 checks/mutate.py

Reads checks/mutations.json strictly. For each mutation listed there, in a fresh
copy of the files git tracks, as they stand in the work tree, it runs the named
tests, replaces the one occurrence of `find` in `file` with `replace`, and runs
the named tests again. It fails, naming the mutation and the problem, when:

- the list is not strict JSON in its form: an object with the field
  "mutations", a list of one or more mutations, each with exactly the fields id,
  file, find, replace, tests and why, and the field rules or not, each of its
  form, and the field "host_only" or not, a list of one or more rows each with
  exactly the fields key and why; or two mutations share an id, or host_only
  lists a key twice
- register.json, at the root of the repo, is missing, not tracked, a link, or is
  not strict JSON in
  the part this reads: an object whose fields "adopted" and "own" are lists of
  rows, each an object with a key and, if it has one, the status "built" or "text
  only for now", and
  no key twice
- a key in rules is not a key of a row of register.json, a key in host_only is
  not one or its row does not have the status "built", or a key is both in rules
  and in host_only
- a row of register.json has the status "built", and no mutation names its key
  in rules, and host_only does not list it
- the repo is not a git work tree, git tracks an entry that is not a regular
  file, such as a link or a submodule, or a tracked file is missing from the work
  tree, a part of its path being missing or a file there, a link, or reached
  through one
- `file` is not a relative path to a regular file that git tracks: it holds
  "..", is absolute, is a link, or is not tracked
- `find` does not occur exactly once in `file`, counting overlapping
  occurrences, or `replace` equals `find`
- a .py file no longer compiles after the mutation, so a syntax error never
  counts as a kill
- a named test is not collected by `unittest discover` on checks/ in the copy,
  or is collected more than once, or the run of the named tests did not finish
- in either run, a collected test did not start, or a test was collected after
  the run started
- in the run before the mutation, a named test did not pass
- in either run, a named test errored, was skipped, was an expected failure or
  an unexpected success, or had an outcome outside its own run, such as an error
  in a set-up of its class: an error does not show that the test reached the
  guard
- after the mutation, every named test passed: the mutation survives.

A mutation is killed when, after the run before it passed and the mutated file
compiled, at least one named test failed, an assertion that did not hold, and no
named test had any other outcome than passed or failed.

The named tests run in a child process: this same file, run with python3 -I -B
in its child mode, from the root of the copy. -I keeps checks/ off sys.path, so
the tests import the copy's modules, the mutated one among them, and not the
ones beside this file. The child writes the records that checks/suite_runner.py
writes, in the same form, and this process reads them with the strict reader
of checks/expected_tests.py.

A row that register.json marks built is so tied to at least one guard of its
check that, taken out, makes a named test fail, unless the list says the row is
enforced at the host only (#278). It reads only the keys and the statuses of
register.json, and check_register.py judges the rest of its form. It does not
read a row's "where", does not see whether the guard named is the check's main
one, and does not judge the reason given for a row enforced at the host only.

It does not choose mutations: it sees only the guards listed. A guard with no
entry can go unseen. The list is the owner's to read, like every file under
checks/ (ratchet.owner-paths). Threat model: mistakes and drift, as
checks/README.md says, not test code written to defeat it.

Standard library only. Run on Python 3.9 and 3.12.
"""

import sys

# No bytecode is written next to the checks, where a link could lead it out of the repo (round 3 of #100).
sys.dont_write_bytecode = True
import os  # noqa: E402

import argparse
import json
import re
import shutil
import stat
import subprocess
import tempfile
import time
import unittest

# The child mode, which runs the named tests and records them. It is given first on the command line, and it imports
# nothing from beside this file.
CHILD = "--child"
# The recorder of the child's run, set by child().
RECORDER = None


def flatten(suite):
    """Every test in a suite, in the order the suite runs them."""
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from flatten(test)
        elif test is not None:
            yield test


class Recorder:
    """Writes the records of the child's run, in the form of checks/suite_runner.py, one JSON object per line, each
    flushed when it is written."""

    def __init__(self, path):
        self.handle = open(path, "x", encoding="utf-8", newline="\n")
        self.instances = 0
        # id(test) -> (test, instance). The test is kept, so that its id is not used again by another object.
        self.known = {}
        # instance -> the outcomes unittest gave it so far, for each test that started and has not stopped
        self.running = {}
        self.outcomes = 0

    def write(self, record):
        self.handle.write(json.dumps(record, ensure_ascii=True) + "\n")
        self.handle.flush()

    def instance_of(self, test, new=False):
        entry = self.known.get(id(test))
        if entry is not None and entry[0] is test:
            return entry[1]
        if not new:
            return None
        self.instances += 1
        self.known[id(test)] = (test, self.instances)
        return self.instances

    def collect(self, tests):
        for test in tests:
            self.write({"record": "collected", "instance": self.instance_of(test, new=True), "test": test.id()})

    def start(self, test):
        instance = self.instance_of(test, new=True)
        self.running[instance] = []
        self.write({"record": "start", "instance": instance, "test": test.id()})

    def stop(self, test):
        instance = self.instance_of(test)
        got = self.running.pop(instance, None)
        if got:
            self.outcome_record(instance, test, got)

    def outcome(self, test, outcome):
        case = getattr(test, "test_case", test) if isinstance(test, unittest.case._SubTest) else test
        instance = self.instance_of(case)
        if instance in self.running:
            self.running[instance].append(outcome)
            return
        # A set-up or tear-down of a class or a module, which unittest gives as a holder, not as a test.
        self.outcome_record(self.instance_of(case, new=True), case, [outcome])

    def outcome_record(self, instance, test, outcomes):
        self.outcomes += 1
        self.write({"record": "outcome", "instance": instance, "test": test.id(), "outcomes": outcomes})

    def complete(self, collected, tests_run):
        self.write({"record": "complete", "collected": collected, "tests_run": tests_run, "outcomes": self.outcomes, "loaded": 0})
        self.handle.close()


class RecordingResult(unittest.TextTestResult):
    """unittest's text result, which also gives every outcome to the recorder."""

    def startTest(self, test):
        RECORDER.start(test)
        super().startTest(test)

    def stopTest(self, test):
        super().stopTest(test)
        RECORDER.stop(test)

    def addSuccess(self, test):
        super().addSuccess(test)
        RECORDER.outcome(test, "passed")

    def addError(self, test, err):
        super().addError(test, err)
        RECORDER.outcome(test, "errored")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        RECORDER.outcome(test, "failed")

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        RECORDER.outcome(test, "skipped")

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        RECORDER.outcome(test, "expected failure")

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        RECORDER.outcome(test, "unexpected success")

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            RECORDER.outcome(test, "failed" if issubclass(err[0], test.failureException) else "errored")


def child(argv):
    """The child mode: CHILD RECORDS START TEST... Discovers the tests under START, as unittest discover -s START does,
    runs those whose id is one of the TESTs, in the order discover gives them, and records the run in RECORDS, a file
    that must not exist yet. Exit 0 when every test that ran passed, 1 otherwise."""
    global RECORDER
    records, start, wanted = argv[0], argv[1], set(argv[2:])
    RECORDER = Recorder(records)
    chosen = [test for test in flatten(unittest.TestLoader().discover(start)) if test.id() in wanted]
    RECORDER.collect(chosen)
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2, resultclass=RecordingResult).run(unittest.TestSuite(chosen))
    RECORDER.complete(len(chosen), result.testsRun)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__" and sys.argv[1:2] == [CHILD]:
    sys.exit(child(sys.argv[2:]))

# Its own directory on the path, named explicitly, so that python3 -I still finds the modules beside it. The child mode
# above has returned before this line, so it never imports them.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import expected_tests  # noqa: E402
import registry  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# The list, and the directory discover starts from, relative to the root of the repo.
LIST = "checks/mutations.json"
START = "checks"
FIELDS = ("id", "file", "find", "replace", "tests", "why")
# The field a mutation may have besides those: the keys of the rows of register.json whose check holds the guard (#278).
RULES = "rules"
# The field the list may have besides "mutations": the rows marked built that are enforced at the host only, each with
# its key and why, a reason of one line.
HOST_ONLY = "host_only"
HOST_FIELDS = ("key", "why")
# The register this repo keeps, relative to the root of the repo, and the status of a row whose check is built.
REGISTER = "register.json"
BUILT = "built"
# The statuses a row may have, as check_register.STATUSES has them (review of dfca490).
STATUSES = (BUILT, "text only for now")
# A key of a row of the register: a prefix and a name joined by a dot, each lowercase letters and digits in words joined
# by -, as check_register.py reads the key of an own rule. A key of Ratchet's, ratchet.<name>, has the same form.
KEY = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\.[a-z0-9]+(?:-[a-z0-9]+)*\Z")
ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\Z")
# The issue or pull request the guard comes from.
WHY = re.compile(r"^#[1-9][0-9]*\Z")
# A test's id as unittest discover -s checks gives it: the module, the class and the method, each a Python name.
TEST = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*){2,}\Z")
# A part of a path. "." and ".." are refused apart.
PART = re.compile(r"^[A-Za-z0-9_.-]+\Z")
# The modes of a regular file in the index of git, in the output of git ls-files -s.
REGULAR = ("100644", "100755")
PASSED, FAILED = ["passed"], "failed"


def path_problem(path):
    """Why path is not a relative path of the form a mutation names, or None."""
    if path.startswith("/"):
        return "is an absolute path. Name a path relative to the root of the repo"
    parts = path.split("/")
    if ".." in parts:
        return 'holds "..". Name the path without it'
    if any(part in ("", ".") or not PART.match(part) for part in parts):
        return "is not a plain relative path: parts of letters, digits, _ . and -, with / between them"
    return None


def utf8_problem(value):
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeEncodeError:
        return "is not strict UTF-8: it holds a lone surrogate"
    return None


def list_problems(data):
    """([mutation, ...], problems) for the parsed list. A mutation with a problem is left out."""
    if not isinstance(data, dict):
        return [], ["%s: the list is one JSON object" % LIST]
    unknown = sorted(set(data) - {"mutations", HOST_ONLY})
    if unknown:
        return [], ["%s: unknown field %r. The list has the field \"mutations\", and may have \"%s\"" % (LIST, unknown[0], HOST_ONLY)]
    entries = data.get("mutations")
    if not isinstance(entries, list) or not entries:
        return [], ["%s: \"mutations\" must be a list of one or more mutations" % LIST]
    mutations, problems, seen = [], host_only_problems(data), set()
    for number, entry in enumerate(entries, 1):
        where = "%s: mutation %d" % (LIST, number)
        if not isinstance(entry, dict):
            problems.append("%s: a mutation is one JSON object" % where)
            continue
        if isinstance(entry.get("id"), str) and ID.match(entry["id"]):
            where = "%s (%s)" % (where, entry["id"])
        found = []
        unknown = sorted(set(entry) - set(FIELDS) - {RULES})
        if unknown:
            found.append("unknown field %r" % unknown[0])
        found += ["missing field %r" % field for field in FIELDS if field not in entry]
        if found:
            problems += ["%s: %s" % (where, problem) for problem in found]
            continue
        if not isinstance(entry["id"], str) or not ID.match(entry["id"]):
            found.append("id must be lowercase letters and digits, in words joined by -")
        elif entry["id"] in seen:
            found.append("the id %s is given to two mutations" % entry["id"])
        if not isinstance(entry["file"], str):
            found.append("file must be text")
        elif path_problem(entry["file"]):
            found.append("file %s %s" % (entry["file"], path_problem(entry["file"])))
        for field in ("find", "replace"):
            if not isinstance(entry[field], str):
                found.append("%s must be text" % field)
            elif utf8_problem(entry[field]):
                found.append("%s %s" % (field, utf8_problem(entry[field])))
        if isinstance(entry["find"], str) and not entry["find"]:
            found.append("find must not be empty")
        elif entry["find"] == entry["replace"]:
            found.append("replace equals find, so nothing would change")
        tests = entry["tests"]
        if not isinstance(tests, list) or not tests or any(not isinstance(test, str) or not TEST.match(test) for test in tests):
            found.append("tests must be a list of one or more test ids, each module.Class.method as unittest discover -s %s gives it" % START)
        elif len(set(tests)) != len(tests):
            found.append("tests names a test twice")
        if not isinstance(entry["why"], str) or not WHY.match(entry["why"]):
            found.append("why must name the issue or pull request the guard comes from, as #N")
        if RULES in entry:
            found += keys_problems(RULES, entry[RULES], "the keys of the rows of %s whose check holds the guard" % REGISTER)
        if isinstance(entry["id"], str):
            seen.add(entry["id"])
        if found:
            problems += ["%s: %s" % (where, problem) for problem in found]
        else:
            mutations.append(entry)
    return mutations, problems


def keys_problems(field, keys, what):
    """Problems with the value of a field that lists keys of rows of the register, named by the field."""
    if not isinstance(keys, list) or not keys or any(not isinstance(key, str) or not KEY.match(key) for key in keys):
        return ["%s must be a list of one or more keys, %s, each a prefix and a name joined by a dot" % (field, what)]
    if len(set(keys)) != len(keys):
        return ["%s names a key twice" % field]
    return []


def host_only_problems(data):
    """Problems with the field host_only of the list, if it has one."""
    if HOST_ONLY not in data:
        return []
    entries = data[HOST_ONLY]
    if not isinstance(entries, list) or not entries:
        return ["%s: \"%s\" must be a list of one or more rows enforced at the host only" % (LIST, HOST_ONLY)]
    problems, keys = [], []
    for number, entry in enumerate(entries, 1):
        where = "%s: %s %d" % (LIST, HOST_ONLY, number)
        if not isinstance(entry, dict) or set(entry) != set(HOST_FIELDS):
            problems.append("%s: each row of %s is an object with exactly the fields %s" % (where, HOST_ONLY, " and ".join(HOST_FIELDS)))
            continue
        if not isinstance(entry["key"], str) or not KEY.match(entry["key"]):
            problems.append("%s: key must be the key of a row of %s, a prefix and a name joined by a dot" % (where, REGISTER))
        elif entry["key"] in keys:
            problems.append("%s: the key %s is listed twice" % (where, entry["key"]))
        else:
            keys.append(entry["key"])
        reason = registry.text_problem(entry["why"])
        if reason or not entry["why"]:
            problems.append("%s: why is the reason, one line of text: it %s" % (where, reason or "is empty"))
    return problems


def register_rows(root):
    """({key: its status, or None}, problems) for the rows of register.json at root, read strictly. Only the keys and the
    statuses are read: check_register.py judges the rest of the register's form."""
    path = os.path.join(root, REGISTER)
    if not os.path.lexists(path):
        return {}, ["%s: the file is missing. mutate.py reads the status of each row there" % REGISTER]
    try:
        register = registry.load_json(path)
    except registry.RegistryError as error:
        return {}, ["%s: %s" % (REGISTER, error)]
    return rows_of(register)


def rows_of(register):
    """({key: its status, or None}, problems) for a parsed register."""
    if not isinstance(register, dict):
        return {}, ["%s: the register is one JSON object" % REGISTER]
    rows, problems = {}, []
    for field in ("adopted", "own"):
        if not isinstance(register.get(field), list):
            problems.append("%s: \"%s\" must be a list of rows" % (REGISTER, field))
            continue
        for number, entry in enumerate(register[field], 1):
            where = "%s: %s %d" % (REGISTER, field, number)
            if not isinstance(entry, dict) or not isinstance(entry.get("key"), str) or not KEY.match(entry["key"]):
                problems.append("%s: a row is an object whose key is a prefix and a name joined by a dot" % where)
            elif "status" in entry and entry["status"] not in STATUSES:
                problems.append("%s (%s): status must be \"built\" or \"text only for now\"" % (where, entry["key"]))
            elif entry["key"] in rows:
                problems.append("%s: the key %s stands in two rows" % (where, entry["key"]))
            else:
                rows[entry["key"]] = entry.get("status")
    return rows, problems


def coverage(data, mutations, rows):
    """([(a key marked built, how it is held)], problems): each row marked built is named in the rules of a mutation or
    listed in host_only, and every key in either is a key of a row, a key in host_only of a row marked built."""
    named = {}
    for mutation in mutations:
        for key in mutation.get(RULES, []):
            named.setdefault(key, []).append(mutation["id"])
    host = [entry["key"] for entry in data.get(HOST_ONLY, [])]
    problems = []
    for key, ids in sorted(named.items()):
        if key not in rows:
            problems.append("%s: the mutation %s names %s in rules, and %s holds no row %s" % (LIST, ids[0], key, REGISTER, key))
        if key in host:
            problems.append("%s: %s lists %s, and the mutation %s names it in rules. A key stands in one of the two"
                            % (LIST, HOST_ONLY, key, ids[0]))
    for key in host:
        if key not in rows:
            problems.append("%s: %s lists %s, and %s holds no row %s" % (LIST, HOST_ONLY, key, REGISTER, key))
        elif rows[key] != BUILT:
            problems.append("%s: %s lists %s, whose row in %s does not have the status \"%s\"" % (LIST, HOST_ONLY, key, REGISTER, BUILT))
    held = []
    for key in sorted(key for key, status in rows.items() if status == BUILT):
        if key in named:
            held.append((key, "named by " + ", ".join(named[key])))
        elif key in host:
            held.append((key, "enforced at the host only"))
        else:
            problems.append("%s: the row %s has the status \"%s\", and no mutation in %s names it in rules, and %s does not "
                            "list it. Add a mutation of a guard of its check that a test kills, or list it in %s with the reason"
                            % (REGISTER, key, BUILT, LIST, HOST_ONLY, HOST_ONLY))
    return held, problems


def tracked_files(root):
    """({path: mode}, problems) for every entry that git tracks under root, the paths relative to root with / between
    the parts. An entry that is not a regular file is a problem: the copy holds regular files only."""
    result = registry._git(root, "ls-files", "-s", "-z")
    if result is None or result.returncode != 0:
        return {}, ["%s: git cannot list the files it tracks there. mutate.py runs in a git work tree" % root]
    files, problems = {}, []
    for entry in [entry for entry in result.stdout.split(b"\0") if entry]:
        head, tab, name = entry.partition(b"\t")
        path, mode = os.fsdecode(name), head.split(b" ")[0].decode("ascii", errors="replace")
        if not tab:
            return {}, ["%s: git ls-files gave a line mutate.py cannot read" % root]
        files[path] = mode
        if mode not in REGULAR:
            problems.append("%s: git tracks it as %s, not as a regular file. mutate.py copies regular files only, so it "
                            "runs on no repo that tracks a link or a submodule" % (path, "a symbolic link" if mode == registry.LINK_MODE else "mode " + mode))
    if not files:
        problems.append("%s: git tracks no file there" % root)
    return files, problems


def copy_tracked(root, files, target):
    """Copy every tracked file, as it stands in the work tree, from root into target, a new directory. Problems for a
    file that is missing, is not a regular file, or is reached through a link."""
    problems = []
    for path in sorted(files):
        source = os.path.join(root, *path.split("/"))
        try:
            link = registry.link_on_path(os.path.abspath(root), os.path.abspath(source))
            status = os.lstat(source) if link is None else None
        except (FileNotFoundError, NotADirectoryError):
            # NotADirectoryError: a part of its path is a file in the work tree where git has a directory (#271).
            problems.append("%s: git tracks it, and it is missing from the work tree" % path)
            continue
        if link is not None:
            problems.append("%s: it is a symbolic link in the work tree, or reached through one, %s, and is not copied"
                            % (path, os.path.relpath(link, os.path.abspath(root)).replace(os.sep, "/")))
            continue
        if not stat.S_ISREG(status.st_mode):
            problems.append("%s: it is not a regular file in the work tree" % path)
            continue
        with os.fdopen(os.open(source, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)), "rb") as handle:
            data = handle.read()
        destination = os.path.join(target, *path.split("/"))
        os.makedirs(os.path.dirname(destination), exist_ok=True)
        with open(destination, "xb") as handle:
            handle.write(data)
        if files[path] == "100755":
            os.chmod(destination, 0o755)
    return problems


def occurrences(text, find):
    """How many times find occurs in text, overlapping occurrences counted."""
    count, at = 0, text.find(find)
    while at != -1:
        count += 1
        at = text.find(find, at + 1)
    return count


def mutated_text(copy, mutation, files):
    """(the text of the file after the mutation, problems)."""
    path = mutation["file"]
    if path not in files:
        return None, ["file %s is not a file that git tracks" % path]
    if files[path] not in REGULAR:
        return None, ["file %s is not a regular file that git tracks" % path]
    with open(os.path.join(copy, *path.split("/")), "rb") as handle:
        data = handle.read()
    try:
        text = data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        return None, ["file %s %s" % (path, registry.not_utf8(error))]
    count = occurrences(text, mutation["find"])
    if count != 1:
        return None, ["find occurs %d times in %s. It must occur exactly once" % (count, path)]
    text = text.replace(mutation["find"], mutation["replace"], 1)
    if path.endswith(".py"):
        try:
            compile(text, path, "exec", dont_inherit=True)
        except (SyntaxError, ValueError) as error:
            return None, ["%s no longer compiles after the mutation (%s), so the mutation cannot count as killed"
                          % (path, str(error).split("\n")[0])]
    return text, []


def write_mutation(copy, path, text):
    """Write the mutated text over the file in the copy."""
    with open(os.path.join(copy, *path.split("/")), "wb") as handle:
        handle.write(text.encode("utf-8"))


def run_named(copy, tests, records):
    """Run the named tests in the copy in a child process. (its exit status, what it printed)."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    result = subprocess.run([sys.executable, "-I", "-B", os.path.abspath(__file__), CHILD, records,
                             os.path.join(copy, START)] + list(tests),
                            cwd=copy, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            encoding="utf-8", errors="replace")
    return result.returncode, result.stdout


def outcomes_of(records, tests, status):
    """({test: its outcomes}, problems) for the records of one run of the named tests, read strictly."""
    read, problems = expected_tests.read_records(records)
    if status < 0:
        problems.append("the run was stopped by signal %d" % -status)
    elif status not in (0, 1):
        problems.append("the run exited with status %d" % status)
    kinds = [record["record"] for _, record in read]
    if kinds.count("complete") != 1 or kinds[-1:] != ["complete"]:
        problems.append("the run did not finish: there is not one completion record at its end")
    else:
        complete = read[-1][1]
        for field, kind in (("collected", "collected"), ("tests_run", "start"), ("outcomes", "outcome"), ("loaded", "loaded")):
            if complete[field] != kinds.count(kind):
                problems.append("the completion record counts %d %s, and the records hold %d" % (complete[field], field, kinds.count(kind)))
    collected, started, outcomes = {}, {}, {}
    for _, record in read:
        kind, instance = record["record"], record.get("instance")
        if kind == "collected":
            if started:
                problems.append("%s: collected after the run started" % record["test"])
                continue
            if instance in collected:
                problems.append("%s: collected twice as one instance" % record["test"])
            collected[instance] = record["test"]
        elif kind == "start":
            if collected.get(instance) != record["test"] or instance in started:
                problems.append("%s: a start that is not of a test collected once" % record["test"])
            started[instance] = record["test"]
        elif kind == "outcome":
            if started.get(instance) != record["test"] or record["test"] in outcomes:
                problems.append("%s: %s, outside its own run" % (record["test"], ", ".join(record["outcomes"])))
            else:
                outcomes[record["test"]] = record["outcomes"]
        elif kind == "loaded":
            problems.append("a record of a fixture loaded, which the run of named tests does not write")
    # Every collected instance, named or not, as expected_tests.compare holds it (#271).
    for instance in sorted(set(collected) - set(started)):
        problems.append("%s: collected and did not run" % collected[instance])
    names = list(collected.values())
    for test in tests:
        if names.count(test) == 0:
            problems.append("%s: not collected by unittest discover -s %s in the copy" % (test, START))
        elif names.count(test) > 1:
            problems.append("%s: collected %d times" % (test, names.count(test)))
        elif test in started.values() and test not in outcomes:
            problems.append("%s: started and has no outcome" % test)
    return outcomes, problems


def baseline_problems(baseline):
    """Problems for each named test that did not pass in the run before the mutation, from {test: outcomes}."""
    return ["%s: %s in the run before the mutation, which must pass" % (test, ", ".join(got))
            for test, got in sorted(baseline.items()) if got != PASSED]


def judge(mutated):
    """(the tests that killed the mutation, problems), from {test: outcomes} of the run after the mutation, once the
    run before it passed. Only the named tests are in it."""
    problems, killed = [], []
    for test, got in sorted(mutated.items()):
        if got == PASSED:
            continue
        if got and all(outcome == FAILED for outcome in got):
            killed.append(test)
        else:
            problems.append("%s: %s after the mutation, which does not show that the test reached the guard" % (test, ", ".join(got)))
    if not problems and not killed:
        problems.append("survived: every named test passed with the mutation in place")
    return killed, problems


def run_mutation(pristine, files, mutation, work):
    """(the tests that killed it, problems, what the runs printed) for one mutation, in a fresh copy of pristine in
    work, a directory that does not exist yet and is removed at the end."""
    text, problems = mutated_text(pristine, mutation, files)
    if problems:
        return [], problems, ""
    copy = os.path.join(work, "copy")
    shutil.copytree(pristine, copy)
    try:
        before = os.path.join(work, "before.jsonl")
        status, printed = run_named(copy, mutation["tests"], before)
        baseline, problems = outcomes_of(before, mutation["tests"], status)
        problems = [problem + " (the run before the mutation)" for problem in problems] + baseline_problems(baseline)
        if problems:
            return [], problems, printed
        write_mutation(copy, mutation["file"], text)
        after = os.path.join(work, "after.jsonl")
        status, printed = run_named(copy, mutation["tests"], after)
        result, problems = outcomes_of(after, mutation["tests"], status)
        if problems:
            return [], [problem + " (the run after the mutation)" for problem in problems], printed
        killed, problems = judge(result)
        return killed, problems, printed if problems else ""
    finally:
        shutil.rmtree(work)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Fail when a guard listed in checks/mutations.json can be taken out and "
                                                 "every test that names it still passes.")
    parser.add_argument("--root", default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    started = time.time()
    try:
        data = registry.load_json(os.path.join(args.root, *LIST.split("/")))
    except registry.RegistryError as error:
        print("mutate: FAIL: %s: %s" % (LIST, error))
        return 1
    mutations, problems = list_problems(data)
    held = []
    files, found = tracked_files(args.root) if not problems else ({}, [])
    problems += found
    work = tempfile.mkdtemp(prefix="ratchet-mutate-")
    try:
        pristine = os.path.join(work, "tracked")
        if not problems:
            problems += copy_tracked(args.root, files, pristine)
        # The register is read from the copy of the tracked files, so a link or an untracked file is never read
        # (review of dfca490).
        if not problems and REGISTER not in files:
            problems.append("%s: the file is missing, or git does not track it. mutate.py reads the status of each row "
                            "there" % REGISTER)
        elif not problems:
            rows, problems = register_rows(pristine)
            if not problems:
                held, problems = coverage(data, mutations, rows)
        if problems:
            print("mutate: FAIL: %d problem(s), and no mutation was run:" % len(problems))
            for problem in problems:
                print("- " + problem)
            return 1
        for key, how in held:
            print("mutate: %s, built in %s: %s" % (key, REGISTER, how))
        failed = []
        for number, mutation in enumerate(mutations, 1):
            name = "%s (%s)" % (mutation["id"], mutation["why"])
            sys.stdout.flush()
            killed, found, printed = run_mutation(pristine, files, mutation, os.path.join(work, "mutation-%d" % number))
            if found:
                failed.append(mutation["id"])
                print("mutate: FAIL: %s:" % name)
                for problem in found:
                    print("- " + problem)
                if printed:
                    print("  What the run printed:")
                    print("\n".join("  | " + line for line in printed.rstrip("\n").split("\n")))
            else:
                print("mutate: %s: killed by %s" % (name, ", ".join(killed)))
    finally:
        shutil.rmtree(work)
    seconds = time.time() - started
    if failed:
        print("mutate: FAIL: %d of %d mutations in %s were not killed: %s. In %.0f seconds"
              % (len(failed), len(mutations), LIST, ", ".join(failed), seconds))
        return 1
    print("mutate: every mutation in %s was killed by a test it names: %d mutations, in %.0f seconds" % (LIST, len(mutations), seconds))
    return 0


if __name__ == "__main__":
    sys.exit(main())
