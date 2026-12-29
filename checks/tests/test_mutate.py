"""The tests of checks/mutate.py, the check that each guard in checks/mutations.json is killed by a test it names.

    python3 -m unittest discover -s checks/tests -v

Each case is a seeded repo: a copy of the fixture repo under checks/fixtures/mutate/repo, with one list from
checks/fixtures/mutate/lists as its checks/mutations.json and one register from checks/fixtures/mutate/registers as its
register.json, or none, committed with git in a scratch directory, and the check run on it as CI runs it. A link or an untracked file that a case needs is made in the scratch copy, never committed
under checks/fixtures/, where checks/expected_tests.py refuses a link. Standard library only.
"""

import json
import os
import subprocess
import sys
import unittest

# The scripts stand one directory up, in checks/ (#378).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from suite_runner import FixtureTest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # checks/
ROOT = os.path.dirname(HERE)
import mutate  # noqa: E402
import registry  # noqa: E402
import testing  # noqa: E402

NEGATIVE = "test_sample.Clamp.test_a_negative_value_is_clamped"
POSITIVE = "test_sample.Clamp.test_a_positive_value_is_kept"
ENV = testing.environment(drop="GIT_", **testing.identity("Test"))
OPTIONS = ["-c", "commit.gpgsign=false"]
# A test that discover collects twice as one instance, and that stops the run, so that its second occurrence never
# starts. Written into the seeded copy, not committed under checks/fixtures/.
TWICE = """import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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
    def seed(self, case, before=None, register="none-built"):
        """The root of a seeded repo for one case: the fixture repo with the list of the case and the register named, or
        no register.json when it is None, before(root) called on it, and everything committed."""
        root = self.fixture_directory("mutate/repo")
        with open(os.path.join(root, "checks", "mutations.json"), "wb") as handle:
            handle.write(self.fixture_bytes("mutate/lists/%s.json" % case))
        if register is not None:
            with open(os.path.join(root, "register.json"), "wb") as handle:
                handle.write(self.fixture_bytes("mutate/registers/%s.json" % register))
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

    def assertFails(self, case, *says, before=None, after=None, register="none-built"):
        root = self.seed(case, before, register)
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
        self.assertFails("not-collected", "test_sample.Clamp.test_gone: not collected by unittest discover -s checks/tests in the copy")

    def test_a_test_collected_twice_as_one_instance_fails(self):
        """Case 6, a run that stops after the first of two occurrences of one test (review of b0c7aad)."""
        def twice(root):
            with open(os.path.join(root, "checks", "tests", "test_twice.py"), "w", encoding="utf-8") as handle:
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
        with open(os.path.join(root, "checks", "tests", "test_refusals.py"), "w", encoding="utf-8") as handle:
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


class Built(Seeded):
    """A row of register.json marked built has a mutation that names it, or is enforced at the host only (#278)."""

    def test_a_built_row_named_by_a_killed_mutation_passes(self):
        """Case 1."""
        code, out = self.check(self.seed("rules-named", register="one-built"))
        self.assertEqual(code, 0, out)
        self.assertIn("mutate: repo.sample, built in register.json: named by clamp-below-zero\n", out)
        self.assertIn("mutate: clamp-below-zero (#1): killed by %s\n" % NEGATIVE, out)

    def test_a_built_row_that_no_mutation_names_fails_naming_it(self):
        """Case 2."""
        self.assertFails("killed", 'register.json: the row repo.sample has the status "built", and no mutation in '
                         "checks/mutations.json names it in rules, and host_only does not list it", "no mutation was run",
                         register="one-built")

    def test_a_built_row_enforced_at_the_host_only_passes_with_no_mutation(self):
        """Case 3."""
        code, out = self.check(self.seed("host-only", register="one-built"))
        self.assertEqual(code, 0, out)
        self.assertIn("mutate: repo.sample, built in register.json: enforced at the host only\n", out)

    def test_a_key_in_rules_that_the_register_does_not_hold_fails(self):
        """Case 4."""
        self.assertFails("rules-named", "checks/mutations.json: the mutation clamp-below-zero names repo.sample in rules, and "
                         "register.json holds no row repo.sample", "no mutation was run")

    def test_a_key_in_host_only_that_is_not_built_or_not_in_the_register_fails(self):
        """Case 5."""
        for register, says in (("not-built", 'host_only lists repo.sample, whose row in register.json does not have the status "built"'),
                               ("none-built", "host_only lists repo.sample, and register.json holds no row repo.sample")):
            with self.subTest(register=register):
                self.assertFails("host-only", "checks/mutations.json: " + says, "no mutation was run", register=register)

    def test_a_key_both_in_rules_and_in_host_only_fails(self):
        """Case 6."""
        self.assertFails("both", "checks/mutations.json: host_only lists repo.sample, and the mutation clamp-below-zero names "
                         "it in rules. A key stands in one of the two", "no mutation was run", register="one-built")

    def test_a_repo_with_no_register_fails_naming_the_file(self):
        """Case 8."""
        self.assertFails("killed", "- register.json: the file is missing, or git does not track it", "no mutation was run", register=None)

    def test_a_register_that_is_a_link_or_not_tracked_is_not_read(self):
        """Review of dfca490: the register is read from the copy of the tracked files."""
        def untracked(root):
            testing.git(root, "rm", "-q", "--cached", "register.json", env=ENV, options=OPTIONS)
            testing.git(root, "commit", "-q", "-m", "untrack the register", env=ENV, options=OPTIONS)
        def link_after(root):
            # What the link leads to is not data, so a check that read it would name that, and not the link
            # (review of a7cc666).
            outside = os.path.join(self.scratch(), "outside.json")
            with open(outside, "w", encoding="utf-8") as handle:
                handle.write("not json")
            os.remove(os.path.join(root, "register.json"))
            os.symlink(outside, os.path.join(root, "register.json"))
        with self.subTest(register="untracked"):
            self.assertFails("killed", "- register.json: the file is missing, or git does not track it",
                             "no mutation was run", after=untracked)
        with self.subTest(register="a link"):
            out = self.assertFails("killed", "register.json: it is a symbolic link in the work tree",
                                   "no mutation was run", after=link_after)
            self.assertNotIn("not a valid data file", out)

    def test_a_register_out_of_the_form_it_reads_fails(self):
        row = {"key": "repo.sample", "status": "built"}
        self.assertEqual(mutate.rows_of({"adopted": [], "own": [row], "project": "x"}), ({"repo.sample": "built"}, []))
        self.assertEqual(mutate.rows_of({"adopted": [{"key": "ratchet.a-rule"}], "own": []}), ({"ratchet.a-rule": None}, []))
        for register, says in (
                ([], "register.json: the register is one JSON object"),
                ({"adopted": []}, 'register.json: "own" must be a list of rows'),
                ({"adopted": [{"status": "built"}], "own": []}, "register.json: adopted 1: a row is an object whose key is a prefix and a name joined by a dot"),
                ({"adopted": [], "own": [{"key": "sample", "status": "built"}]}, "register.json: own 1: a row is an object whose key is a prefix and a name joined by a dot"),
                ({"adopted": [], "own": [dict(row, status=True)]}, 'register.json: own 1 (repo.sample): status must be "built" or "text only for now"'),
                ({"adopted": [], "own": [dict(row, status="Built")]}, 'register.json: own 1 (repo.sample): status must be "built" or "text only for now"'),
                ({"adopted": [], "own": [dict(row, status="")]}, 'register.json: own 1 (repo.sample): status must be "built" or "text only for now"'),
                ({"adopted": [], "own": [row, row]}, "register.json: own 2: the key repo.sample stands in two rows"),
                ({"adopted": [], "own": [dict(row, key="ratchet.sample")]}, "register.json: own 1 (ratchet.sample): a key in own does not start with ratchet."),
                ({"adopted": [dict(row, key="repo.other")], "own": []}, "register.json: adopted 1 (repo.other): a key in adopted starts with ratchet.")):
            with self.subTest(register=register):
                self.assertEqual(mutate.rows_of(register)[1], [says])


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

    def test_a_test_collected_after_an_outcome_with_no_start_fails(self):
        outcomes, problems = self.outcomes(self.record("collected", 1, NEGATIVE), self.record("outcome", 1, NEGATIVE, "passed"),
                                           self.record("collected", 2, POSITIVE), self.complete(2, 0, 1))
        self.assertEqual(problems, ["%s: passed, outside its own run" % NEGATIVE, "%s: collected after the run started" % POSITIVE,
                                    "%s: collected and did not run" % NEGATIVE])

    def test_a_test_that_started_and_has_no_outcome_fails_whether_named_or_not(self):
        outcomes, problems = self.outcomes(self.record("collected", 1, NEGATIVE), self.record("collected", 2, POSITIVE),
                                           self.record("start", 1, NEGATIVE), self.record("outcome", 1, NEGATIVE, "passed"),
                                           self.record("start", 2, POSITIVE), self.complete(2, 2, 1))
        self.assertEqual(problems, ["%s: started and has no outcome" % POSITIVE])

    def test_an_outcome_of_another_test_leaves_the_instance_with_no_outcome(self):
        # #315: an outcome outside its own run does not finish the instance that started.
        outcomes, problems = self.outcomes(self.record("collected", 1, NEGATIVE), self.record("start", 1, NEGATIVE),
                                           self.record("outcome", 1, POSITIVE, "passed"), self.complete(1, 1, 1))
        self.assertEqual(problems, ["%s: passed, outside its own run" % POSITIVE, "%s: started and has no outcome" % NEGATIVE])

    def test_an_outcome_before_its_start_leaves_the_instance_with_no_outcome(self):
        # #315: an outcome before the start of its instance does not finish it.
        outcomes, problems = self.outcomes(self.record("collected", 1, NEGATIVE), self.record("outcome", 1, NEGATIVE, "passed"),
                                           self.record("start", 1, NEGATIVE), self.complete(1, 1, 1))
        self.assertEqual(problems, ["%s: passed, outside its own run" % NEGATIVE, "%s: started and has no outcome" % NEGATIVE])

    def test_a_named_test_that_started_and_has_no_outcome_fails(self):
        outcomes, problems = self.outcomes(self.record("collected", 1, NEGATIVE), self.record("start", 1, NEGATIVE),
                                           self.complete(1, 1, 0))
        self.assertEqual(problems, ["%s: started and has no outcome" % NEGATIVE])

    def test_the_second_instance_under_one_id_with_no_outcome_fails_by_its_instance(self):
        # An outcome is tracked by instance: the first instance's outcome does not stand for the second.
        outcomes, problems = self.outcomes(self.record("collected", 1, NEGATIVE), self.record("collected", 2, NEGATIVE),
                                           self.record("start", 1, NEGATIVE), self.record("outcome", 1, NEGATIVE, "passed"),
                                           self.record("start", 2, NEGATIVE), self.complete(2, 2, 1))
        self.assertEqual(problems, ["%s: started and has no outcome" % NEGATIVE, "%s: collected 2 times" % NEGATIVE])

    def test_two_instances_under_one_id_fail(self):
        # #277: the branch for one id collected as two instances, apart from one instance collected twice.
        outcomes, problems = self.outcomes(self.record("collected", 1, NEGATIVE), self.record("collected", 2, NEGATIVE),
                                           self.record("start", 1, NEGATIVE), self.record("outcome", 1, NEGATIVE, "passed"),
                                           self.record("start", 2, NEGATIVE), self.record("outcome", 2, NEGATIVE, "passed"),
                                           self.complete(2, 2, 2))
        self.assertEqual(problems, ["%s: passed, outside its own run" % NEGATIVE, "%s: collected 2 times" % NEGATIVE])

    def test_a_completion_record_whose_counts_disagree_fails(self):
        # #277: each count of the completion record is compared with the records.
        outcomes, problems = self.outcomes(self.record("collected", 1, NEGATIVE), self.record("start", 1, NEGATIVE),
                                           self.record("outcome", 1, NEGATIVE, "passed"), self.complete(2, 1, 1))
        self.assertEqual(problems, ["the completion record counts 2 collected, and the records hold 1"])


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

    def test_rules_and_host_only_out_of_their_form_are_named(self):
        """Case 7, #278."""
        good = {"id": "a-guard", "file": "checks/a.py", "find": "x", "replace": "y", "tests": ["test_a.A.test_a"], "why": "#2",
                "rules": ["repo.a-rule", "ratchet.b-rule"]}
        host = {"key": "repo.c-rule", "why": "The host enforces it"}
        self.assertEqual(mutate.list_problems({"mutations": [good], "host_only": [host]}), ([good], []))
        for rules, says in (("repo.a-rule", "rules must be a list of one or more keys"), ([], "rules must be a list of one or more keys"),
                            (["repo"], "rules must be a list of one or more keys"), (["Repo.a"], "rules must be a list of one or more keys"),
                            (["repo.a", "repo.a"], "rules names a key twice")):
            with self.subTest(rules=rules):
                mutations, problems = mutate.list_problems({"mutations": [dict(good, rules=rules)]})
                self.assertEqual((mutations, len(problems)), ([], 1), problems)
                self.assertIn("mutation 1 (a-guard): " + says, problems[0])
        for value, says in (({}, '"host_only" must be a list of one or more rows'), ([], '"host_only" must be a list of one or more rows'),
                            ([{"key": "repo.c-rule"}], "host_only 1: each row of host_only is an object with exactly the fields key and why"),
                            ([dict(host, more=1)], "host_only 1: each row of host_only is an object with exactly"),
                            ([dict(host, key="c-rule")], "host_only 1: key must be the key of a row of register.json"),
                            ([host, host], "host_only 2: the key repo.c-rule is listed twice"),
                            ([dict(host, why="")], "host_only 1: why is the reason, one line of text: it is empty"),
                            ([dict(host, why="a\nb")], "host_only 1: why is the reason, one line of text: it must be one line")):
            with self.subTest(host_only=value):
                problems = mutate.list_problems({"mutations": [good], "host_only": value})[1]
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("checks/mutations.json: " + says, problems[0])

    def test_occurrences_are_counted_overlapping(self):
        self.assertEqual(mutate.occurrences("aaa", "aa"), 2)
        self.assertEqual(mutate.occurrences("abc", "d"), 0)
        self.assertEqual(mutate.occurrences("a.b.a", "a"), 2)


class ThisRepo(unittest.TestCase):
    def test_the_list_of_this_repo_is_in_its_form_and_each_find_occurs_once(self):
        # Case 12 is the step of the job own, which runs every mutation. This reads the list only.
        data = registry.load_json(os.path.join(ROOT, "checks", "mutations.json"))
        mutations, problems = mutate.list_problems(data)
        self.assertEqual(problems, [])
        self.assertTrue(4 <= len(mutations) <= 19, len(mutations))
        # Each row this repo's register marks built is named by a mutation or enforced at the host only (#278).
        rows, problems = mutate.register_rows(ROOT)
        self.assertEqual(problems, [])
        held, problems = mutate.coverage(data, mutations, rows)
        self.assertEqual(problems, [])
        self.assertEqual([key for key, how in held if how == "enforced at the host only"], ["ratchet.protected-main"])
        for mutation in mutations:
            with self.subTest(mutation=mutation["id"]):
                with open(os.path.join(ROOT, *mutation["file"].split("/")), encoding="utf-8") as handle:
                    self.assertEqual(mutate.occurrences(handle.read(), mutation["find"]), 1)


if __name__ == "__main__":
    unittest.main()
