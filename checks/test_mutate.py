"""The tests of checks/mutate.py, the check that each guard in checks/mutations.json is killed by a test it names.

    python3 -m unittest discover -s checks -v

Each case is a seeded repo: a copy of the fixture repo under checks/fixtures/mutate/repo, with one list from
checks/fixtures/mutate/lists as its checks/mutations.json, committed with git in a scratch directory, and the check
run on it as CI runs it. A link or an untracked file that a case needs is made in the scratch copy, never committed
under checks/fixtures/, where checks/expected_tests.py refuses a link. Standard library only.
"""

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

    def write(self, root, path, text):
        with open(os.path.join(root, *path.split("/")), "w", encoding="utf-8") as handle:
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
