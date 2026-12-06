"""The tests of checks/mutate.py, the check that each guard in checks/mutations.json is killed by a test it names.

    python3 -m unittest discover -s checks -v

Each case is a seeded repo: a copy of the fixture repo under checks/fixtures/mutate/repo, with one list from
checks/fixtures/mutate/lists as its checks/mutations.json, committed with git in a scratch directory, and the check
run on it as CI runs it. A link or an untracked file that a case needs is made in the scratch copy, never committed
under checks/fixtures/, where checks/expected_tests.py refuses a link. Standard library only.
"""

import json
import os
import subprocess
import sys
import unittest

from suite_runner import FixtureTest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import mutate  # noqa: E402
import registry  # noqa: E402
import testing  # noqa: E402

NEGATIVE = "test_sample.Clamp.test_a_negative_value_is_clamped"
POSITIVE = "test_sample.Clamp.test_a_positive_value_is_kept"
ENV = testing.environment(drop="GIT_", **testing.identity("Test"))
OPTIONS = ["-c", "commit.gpgsign=false"]
# A test that discover collects twice as one instance, and that stops the run, so that its second occurrence never
# starts. Written into the seeded copy, not committed under checks/fixtures/.
TWICE = """import unittest

import sample


class Twice(unittest.TestCase):
    def test_stops_the_run(self):
        self._outcome.result.stop()
        self.assertEqual(sample.clamp(-1), 0)


def load_tests(loader, tests, pattern):
    case = Twice("test_stops_the_run")
    return unittest.TestSuite([case, case])
"""
# Named tests that pass before the mutation, which moves the guard of clamp to -5, and after it exit, stop the run, fail
# in a set-up or tear-down of their class, or are an expected failure or an unexpected success (#271). Written into the
# seeded copy, not committed under checks/fixtures/.
REFUSALS = """import os
import unittest

import sample

# True only in the run after the mutation.
MUTATED = sample.clamp(-1) != 0


def after_the_mutation(test):
    # An expected failure in the run after the mutation, and a plain test before it.
    return unittest.expectedFailure(test) if MUTATED else test


class Exits(unittest.TestCase):
    def test_exits_when_the_guard_is_gone(self):
        if MUTATED:
            os._exit(1)
        self.assertEqual(sample.clamp(-1), 0)


class Stops(unittest.TestCase):
    def test_a_stops_the_run(self):
        if MUTATED:
            self._outcome.result.stop()
        self.assertEqual(sample.clamp(-1), 0)

    def test_b_never_starts(self):
        self.assertEqual(sample.clamp(2), 2)


class SetUpClassErrors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if MUTATED:
            raise RuntimeError("the set-up of the class")

    def test_clamps(self):
        self.assertEqual(sample.clamp(-1), 0)


class TearDownClassErrors(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        if MUTATED:
            raise RuntimeError("the tear-down of the class")

    def test_clamps(self):
        self.assertEqual(sample.clamp(-1), 0)


class Expected(unittest.TestCase):
    @after_the_mutation
    def test_fails_as_expected(self):
        self.assertEqual(sample.clamp(-1), 0)

    @after_the_mutation
    def test_passes_unexpectedly(self):
        self.assertEqual(sample.clamp(2), 2)
"""


class Seeded(FixtureTest):
    def seed(self, case, before=None):
        """The root of a seeded repo for one case: the fixture repo with the list of the case, before(root) called on it,
        and everything committed."""
        root = self.fixture_directory("mutate/repo")
        with open(os.path.join(root, "checks", "mutations.json"), "wb") as handle:
            handle.write(self.fixture_bytes("mutate/lists/%s.json" % case))
        testing.git(root, "init", "-q", env=ENV, options=OPTIONS)
        if before is not None:
            before(root)
        testing.commit(root, "fixture", ENV, options=OPTIONS)
        return root

    def check(self, root):
        result = subprocess.run([sys.executable, "-B", os.path.join(HERE, "mutate.py"), "--root", root], cwd=root,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, timeout=300)
        # A traceback in what a run of the named tests printed, quoted after "  | ", is the tests'. Any other is the check's.
        own = [line for line in result.stdout.split("\n") if not line.startswith("  | ")]
        self.assertNotIn("Traceback", "\n".join(own), result.stdout)
        return result.returncode, result.stdout

    def assertFails(self, case, *says, before=None, after=None):
        root = self.seed(case, before)
        if after is not None:
            after(root)
        code, out = self.check(root)
        self.assertEqual(code, 1, out)
        for said in says:
            self.assertIn(said, out)
        self.assertNotIn("killed by", out)
        return out


class Runs(Seeded):
    def test_a_killed_mutation_passes_and_changes_nothing(self):
        """Case 1."""
        root = self.seed("killed")
        code, out = self.check(root)
        self.assertEqual(code, 0, out)
        self.assertIn("mutate: clamp-below-zero (#1): killed by %s\n" % NEGATIVE, out)
        self.assertIn("1 mutations", out)
        self.assertEqual(testing.git(root, "status", "--porcelain", "--ignored", env=ENV), "")

    def test_a_surviving_mutation_fails_naming_it(self):
        """Case 2."""
        self.assertFails("survives", "mutate: FAIL: clamp-below-zero (#1):\n- survived: every named test passed",
                         "were not killed: clamp-below-zero.")

    def test_two_mutations_one_killed_fail_naming_only_the_survivor(self):
        """Case 11."""
        root = self.seed("one-of-two")
        code, out = self.check(root)
        self.assertEqual(code, 1, out)
        self.assertIn("mutate: guarded (#1): killed by %s\n" % NEGATIVE, out)
        self.assertIn("mutate: FAIL: unguarded (#1):\n- survived", out)
        fails = [line for line in out.split("\n") if "FAIL" in line]
        self.assertEqual(len(fails), 2, out)
        for line in fails:
            self.assertNotIn("guarded,", line)
            self.assertNotIn(" guarded", line)
        self.assertIn("1 of 2 mutations in checks/mutations.json were not killed: unguarded.", out)

    def test_a_red_baseline_fails(self):
        """Case 7."""
        self.assertFails("baseline-red", "test_sample.Clamp.test_a_wrong_expectation: failed in the run before the mutation, which must pass")

    def test_a_baseline_in_which_a_named_test_is_skipped_fails(self):
        """Case 8b."""
        self.assertFails("baseline-skipped", "test_sample.Clamp.test_never_runs: skipped in the run before the mutation")

    def test_a_test_that_is_not_collected_fails(self):
        """Case 6."""
        self.assertFails("not-collected", "test_sample.Clamp.test_gone: not collected by unittest discover -s checks in the copy")

    def test_a_test_collected_twice_as_one_instance_fails(self):
        """Case 6, a run that stops after the first of two occurrences of one test (review of b0c7aad)."""
        def twice(root):
            with open(os.path.join(root, "checks", "test_twice.py"), "w", encoding="utf-8") as handle:
                handle.write(TWICE)
        self.assertFails("collected-twice", "test_twice.Twice.test_stops_the_run: collected twice as one instance", before=twice)

    def test_a_mutation_that_breaks_the_syntax_is_not_a_kill(self):
        """Case 8."""
        self.assertFails("syntax", "checks/sample.py no longer compiles after the mutation", "cannot count as killed")

    def test_a_named_test_that_errors_or_is_skipped_after_the_mutation_is_not_a_kill(self):
        """Case 8a."""
        for case, outcome in (("errors", "errored"), ("skipped", "skipped")):
            with self.subTest(case=case):
                self.assertFails(case, "%s: %s after the mutation, which does not show that the test reached the guard" % (NEGATIVE, outcome))

    def refusals(self, root):
        with open(os.path.join(root, "checks", "test_refusals.py"), "w", encoding="utf-8") as handle:
            handle.write(REFUSALS)

    def test_a_run_with_no_completion_record_fails(self):
        """#271: a named test ends the child with os._exit after the mutation."""
        self.assertFails("exits", "- the run did not finish: there is not one completion record at its end (the run after the mutation)",
                         before=self.refusals)

    def test_a_named_test_that_does_not_start_because_the_run_stopped_fails(self):
        """#271: the first named test calls result.stop() after the mutation, and fails, so the second never starts."""
        self.assertFails("stopped", "- test_refusals.Stops.test_b_never_starts: collected and did not run (the run after the mutation)",
                         before=self.refusals)

    def test_an_error_in_a_set_up_or_tear_down_of_the_class_fails(self):
        """#271: setUpClass or tearDownClass of a named test's class raises after the mutation."""
        for case, where in (("set-up-class", "setUpClass (test_refusals.SetUpClassErrors)"),
                            ("tear-down-class", "tearDownClass (test_refusals.TearDownClassErrors)")):
            with self.subTest(case=case):
                self.assertFails(case, "- %s: errored, outside its own run (the run after the mutation)" % where, before=self.refusals)

    def test_an_expected_failure_or_an_unexpected_success_after_the_mutation_is_not_a_kill(self):
        """#271."""
        for case, test, outcome in (("expected-failure", "test_fails_as_expected", "expected failure"),
                                    ("unexpected-success", "test_passes_unexpectedly", "unexpected success")):
            with self.subTest(case=case):
                self.assertFails(case, "- test_refusals.Expected.%s: %s after the mutation, which does not show that the test reached "
                                 "the guard" % (test, outcome), before=self.refusals)


class Records(FixtureTest):
    """outcomes_of given records that the child does not write today, each as strict as expected_tests.compare (#271)."""

    def outcomes(self, *records):
        path = os.path.join(self.scratch(), "records.jsonl")
        with open(path, "x", encoding="utf-8", newline="\n") as handle:
            for record in records:
                handle.write(json.dumps(record) + "\n")
        return mutate.outcomes_of(path, [NEGATIVE], 0)

    def record(self, kind, instance, test, *outcomes):
        record = {"record": kind, "instance": instance, "test": test}
        if outcomes:
            record["outcomes"] = list(outcomes)
        return record

    def complete(self, collected, tests_run, outcomes):
        return {"record": "complete", "collected": collected, "tests_run": tests_run, "outcomes": outcomes, "loaded": 0}

    def test_the_records_of_a_run_that_passed_give_no_problem(self):
        self.assertEqual(self.outcomes(self.record("collected", 1, NEGATIVE), self.record("start", 1, NEGATIVE),
                                       self.record("outcome", 1, NEGATIVE, "passed"), self.complete(1, 1, 1)),
                         ({NEGATIVE: ["passed"]}, []))

    def test_a_collected_test_that_did_not_start_fails_whether_named_or_not(self):
        outcomes, problems = self.outcomes(self.record("collected", 1, NEGATIVE), self.record("collected", 2, POSITIVE),
                                           self.record("start", 1, NEGATIVE), self.record("outcome", 1, NEGATIVE, "passed"),
                                           self.complete(2, 1, 1))
        self.assertEqual(problems, ["%s: collected and did not run" % POSITIVE])

    def test_a_test_collected_after_the_run_started_fails(self):
        outcomes, problems = self.outcomes(self.record("collected", 1, NEGATIVE), self.record("start", 1, NEGATIVE),
                                           self.record("collected", 2, POSITIVE), self.record("outcome", 1, NEGATIVE, "passed"),
                                           self.complete(2, 1, 1))
        self.assertEqual(problems, ["%s: collected after the run started" % POSITIVE])


class Form(Seeded):
    def test_find_missing_or_twice_or_equal_to_replace_fails(self):
        """Cases 3, 4 and 5."""
        self.assertFails("find-missing", "find occurs 0 times in checks/sample.py. It must occur exactly once")
        self.assertFails("find-twice", "find occurs 2 times in checks/sample.py. It must occur exactly once")
        self.assertFails("replace-equals-find", "replace equals find, so nothing would change", "no mutation was run")

    def test_a_file_that_is_not_a_tracked_regular_file_inside_the_repo_fails(self):
        """Case 9."""
        self.assertFails("dot-dot", 'file checks/../checks/sample.py holds "..". Name the path without it')
        self.assertFails("absolute", "file /checks/sample.py is an absolute path")
        self.assertFails("untracked", "file checks/untracked.py is not a file that git tracks",
                         after=lambda root: self.write(root, "checks/untracked.py", "ENABLED = True\n"))
        self.assertFails("link", "checks/linked.py: git tracks it as a symbolic link",
                         before=lambda root: os.symlink("sample.py", os.path.join(root, "checks", "linked.py")))
        self.assertFails("killed", "checks/sample.py: it is a symbolic link in the work tree", after=self.link_in_work_tree)

    def test_a_tracked_entry_that_the_copy_cannot_hold_fails(self):
        """#271: a submodule, a tracked file missing from the work tree, one reached through a linked directory, and one
        whose directory is a file in the work tree. Each is made in the scratch copy."""
        note = lambda root: self.write(root, "docs/note.txt", "A note.\n")
        cases = (
            ("submodule", "- vendor/sub: git tracks it as mode 160000, not as a regular file", None, self.submodule),
            ("missing", "- checks/sample.py: git tracks it, and it is missing from the work tree", None,
             lambda root: os.remove(os.path.join(root, "checks", "sample.py"))),
            ("linked directory", "- docs/note.txt: it is a symbolic link in the work tree, or reached through one, docs, and is not copied",
             note, self.linked_directory),
            ("directory is a file", "- docs/note.txt: git tracks it, and it is missing from the work tree", note, self.directory_is_a_file),
        )
        for case, says, before, after in cases:
            with self.subTest(case=case):
                self.assertFails("killed", says, "no mutation was run", before=before, after=after)

    def submodule(self, root):
        # A gitlink in the index, as a submodule adds, with no submodule behind it.
        testing.git(root, "update-index", "--add", "--cacheinfo", "160000,%s,vendor/sub" % ("1" * 40), env=ENV, options=OPTIONS)

    def linked_directory(self, root):
        os.rename(os.path.join(root, "docs"), os.path.join(root, "elsewhere"))
        os.symlink("elsewhere", os.path.join(root, "docs"))

    def directory_is_a_file(self, root):
        os.remove(os.path.join(root, "docs", "note.txt"))
        os.rmdir(os.path.join(root, "docs"))
        self.write(root, "docs", "A file where git has a directory.\n")

    def write(self, root, path, text):
        path = os.path.join(root, *path.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def link_in_work_tree(self, root):
        # A tracked regular file that a link has taken the place of in the work tree.
        sample = os.path.join(root, "checks", "sample.py")
        os.rename(sample, os.path.join(root, "elsewhere.py"))
        os.symlink(os.path.join("..", "elsewhere.py"), sample)

    def test_a_list_out_of_its_form_fails(self):
        """Case 10."""
        self.assertFails("unknown-field", "mutation 1 (clamp-below-zero): unknown field 'note'")
        self.assertFails("field-twice", "the field 'id' appears twice in one object")
        self.assertFails("duplicate-id", "mutation 2 (clamp-below-zero): the id clamp-below-zero is given to two mutations")
        self.assertFails("empty", '"mutations" must be a list of one or more mutations')

    def test_each_field_out_of_its_form_is_named(self):
        good = {"id": "a-guard", "file": "checks/a.py", "find": "x", "replace": "y", "tests": ["test_a.A.test_a"], "why": "#2"}
        self.assertEqual(mutate.list_problems({"mutations": [good]}), ([good], []))
        cases = {
            "id": ("A_guard", "id must be lowercase"), "file": ("checks//a.py", "is not a plain relative path"),
            "find": ("", "find must not be empty"), "replace": ("\ud800", "replace is not strict UTF-8"),
            "tests": (["test_a.test_a"], "tests must be a list"), "why": ("2", "why must name the issue"),
        }
        for field, (value, says) in sorted(cases.items()):
            with self.subTest(field=field):
                mutations, problems = mutate.list_problems({"mutations": [dict(good, **{field: value})]})
                self.assertEqual(mutations, [])
                self.assertEqual(len(problems), 1, problems)
                self.assertIn(says, problems[0])
        for data, says in (([], "one JSON object"), ({"mutations": [good], "more": 1}, "unknown field 'more'"),
                           ({"mutations": [dict(good, tests=["test_a.A.test_a"] * 2)]}, "names a test twice")):
            with self.subTest(data=data):
                self.assertIn(says, " ".join(mutate.list_problems(data)[1]))

    def test_occurrences_are_counted_overlapping(self):
        self.assertEqual(mutate.occurrences("aaa", "aa"), 2)
        self.assertEqual(mutate.occurrences("abc", "d"), 0)
        self.assertEqual(mutate.occurrences("a.b.a", "a"), 2)


class ThisRepo(unittest.TestCase):
    def test_the_list_of_this_repo_is_in_its_form_and_each_find_occurs_once(self):
        # Case 12 is the step of the job own, which runs every mutation. This reads the list only.
        mutations, problems = mutate.list_problems(registry.load_json(os.path.join(ROOT, "checks", "mutations.json")))
        self.assertEqual(problems, [])
        self.assertTrue(4 <= len(mutations) <= 8, len(mutations))
        for mutation in mutations:
            with self.subTest(mutation=mutation["id"]):
                with open(os.path.join(ROOT, *mutation["file"].split("/")), encoding="utf-8") as handle:
                    self.assertEqual(mutate.occurrences(handle.read(), mutation["find"]), 1)


if __name__ == "__main__":
    unittest.main()
