"""The job `base`: the base branch's checks judge a pull request (maintain/from_base.py).

    python3 -m unittest discover -s checks/tests -v

Each case makes a small git repo of its own in a scratch directory, a dry run of the job: a base commit with checks
of its own, a pull request's commit, and the merge commit that GitHub makes of the two, which the job checks out. Then
it runs from_base.py as the workflow does, with python3 -I, on that merge. The checks of the small repo stand in for
Ratchet's own under the same names and in the same two directories, checks/ and maintain/: its maintain/generate.py
fails when the value in data.json is above a limit, its checks/check_register.py and maintain/released_text.py pass,
and its checks/expected_tests.py runs its tests with unittest. So no case runs
this repo's suite, and the suite does not run itself. Standard library only.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

# The scripts stand one directory up, in checks/ (#378).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# The scripts of Ratchet's own maintenance stand in maintain/, beside checks/ (D-2026-11-27-maintain-apart).
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "maintain"))
import from_base
import testing

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # checks/
SCRIPT = os.path.join(testing.MAINTAIN, "from_base.py")

# The base's rule: the value in data.json, or in the file it is given, is at most LIMIT.
GENERATE = '''import json, sys
LIMIT = 3
path = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "data.json"
with open(path) as handle:
    value = json.load(handle)["value"]
if value > LIMIT:
    print("generate: %d is above %d" % (value, LIMIT))
    sys.exit(1)
print("generate: %d is at most %d" % (value, LIMIT))
'''
# The base's test of its rule: it fails on the fixture big.json and passes on small.json.
TEST = '''import os, subprocess, sys, unittest
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def run(name):
    return subprocess.call([sys.executable, "-B", os.path.join(os.path.dirname(HERE), "maintain", "generate.py"),
                            os.path.join(HERE, "fixtures", name)],
                           stdout=subprocess.DEVNULL)
class Rule(unittest.TestCase):
    def test_fails_on_a_value_above_the_limit(self):
        self.assertEqual(run("big.json"), 1)
    def test_passes_on_a_value_at_the_limit(self):
        self.assertEqual(run("small.json"), 0)
'''
# The base's runner of the suite.
RUNNER = '''import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.exit(subprocess.call([sys.executable, "-B", "-m", "unittest", "discover", "-q", "-s", os.path.join(HERE, "tests")]))
'''
PASS = "import sys\nsys.exit(0)\n"
# A runner of the suite that runs the tests in maintain/ as well as in checks/tests/.
RUNNER_BOTH = '''import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
status = [subprocess.call([sys.executable, "-B", "-m", "unittest", "discover", "-q", "-s", os.path.join(ROOT, folder)])
          for folder in ("checks/tests", "maintain")]
sys.exit(1 if any(status) else 0)
'''
# A check in maintain/: the value in the file it is given is at most CAP. Its test reads fixtures in maintain/fixtures/.
CAP = '''import json, sys
CAP = 7
with open(sys.argv[1]) as handle:
    sys.exit(1 if json.load(handle)["value"] > CAP else 0)
'''
TEST_CAP = '''import os, subprocess, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
def run(name):
    return subprocess.call([sys.executable, "-B", os.path.join(HERE, "cap.py"), os.path.join(HERE, "fixtures", name)])
class Cap(unittest.TestCase):
    def test_fails_over_the_cap(self):
        self.assertEqual(run("over.json"), 1)
    def test_passes_at_the_cap(self):
        self.assertEqual(run("under.json"), 0)
'''
# The base's run of its suite on a released copy, a stand-in for test_released_text.py --released-copy: it runs the
# base's runner once more, with RELEASED set as a copy after the release steps would be. It holds no test of its own.
RELEASED = '''import os, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if __name__ == "__main__" and sys.argv[1:] == ["--released-copy"]:
    sys.exit(subprocess.call([sys.executable, "-B", os.path.join(HERE, "expected_tests.py")], env=dict(os.environ, RELEASED="1")))
'''
WORKFLOW = "name: checks\non: [pull_request]\njobs: {}\n"
BASE = {
    ".github/workflows/checks.yml": WORKFLOW,
    "data.json": '{"value": 2}\n',
    "REGISTER.md": "# Register\n",
    "register.json": "{}\n",
    "checks/README.md": "The checks.\n",
    "maintain/generate.py": GENERATE,
    "checks/check_register.py": PASS,
    "maintain/released_text.py": PASS,
    "checks/expected_tests.py": RUNNER,
    "checks/tests/test_generate.py": TEST,
    "checks/tests/test_released_text.py": RELEASED,
    "checks/fixtures/big.json": '{"value": 5}\n',
    "checks/fixtures/small.json": '{"value": 3}\n',
}
OK = "from_base: the base branch's checks pass this pull request"
FAIL = "from_base: FAIL: the base branch's checks do not pass this pull request:"


def environment(home):
    """git with no configuration of the user's, and a fixed name for the commits."""
    return testing.environment(HOME=home, LC_ALL="C", PYTHONDONTWRITEBYTECODE="1", **testing.identity("Ratchet test"))


def read_here(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as handle:
        return handle.read()


def a_token(seed=0):
    """A value of a GitHub token, built when the test runs, never written here as it would stand (#67)."""
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    return "gh" + "p_" + "".join(letters[(index * 7 + seed) % len(letters)] for index in range(36))


class DryRun(unittest.TestCase):
    """A base commit, a pull request's commit and their merge, judged by from_base.py as the workflow runs it."""

    def setUp(self):
        self.scratch = os.path.realpath(tempfile.mkdtemp(prefix="ratchet-test-"))
        self.addCleanup(shutil.rmtree, self.scratch)
        self.repo = os.path.join(self.scratch, "repo")
        self.env = environment(self.scratch)
        os.makedirs(self.repo)
        self.git("init", "-q", "-b", "main")
        self.git("config", "commit.gpgsign", "false")
        self.write(BASE)
        self.base = self.commit("the base")

    def git(self, *args):
        return testing.git(self.repo, *args, env=self.env)

    def write(self, files):
        for path, text in files.items():
            full = os.path.join(self.repo, *path.split("/"))
            if text is None:
                os.remove(full)
                continue
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)

    def commit(self, message):
        return testing.commit(self.repo, message, self.env)

    def pull_request(self, files, base_moves=None):
        """The pull request's commit on a branch from the base, and HEAD at the merge that GitHub makes of it."""
        self.git("switch", "-q", "-c", "pr", self.base)
        self.write(files)
        head = self.commit("the pull request")
        self.git("switch", "-q", "main")
        if base_moves:
            self.write(base_moves)
            self.commit("the base moves on")
        self.git("merge", "-q", "--no-ff", "-m", "the merge", head)
        return head

    def own(self, *command):
        """A command of the pull request's own, run on the merge, as the job `own` runs it."""
        return subprocess.call([sys.executable, "-B"] + list(command), cwd=self.repo, env=self.env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def judge(self, head, base=None):
        result = subprocess.run([sys.executable, "-I", SCRIPT, "--base-sha", base or self.base, "--head-sha", head],
                                cwd=self.repo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True,
                                env=self.env)
        return result.returncode, result.stdout

    def assertPasses(self, head):
        status, output = self.judge(head)
        self.assertEqual(status, 0, output)
        self.assertIn(OK, output)
        return output

    def assertFails(self, head, *words):
        status, output = self.judge(head)
        self.assertEqual(status, 1, output)
        self.assertIn(FAIL, output)
        for each in words:
            self.assertIn(each, output)
        self.assertIn("the maintainer merges it by the sole owner's bypass, with the reason in the pull request's "
                      "first lines (ratchet.protected-main, D-2026-11-29-sole-owner-bypass)", output)
        return output

    def test_a_change_of_data_within_the_rules_passes(self):
        head = self.pull_request({"data.json": '{"value": 3}\n'})
        output = self.assertPasses(head)
        self.assertIn("in the tree of the data: python3 maintain/generate.py --check", output)
        self.assertIn("in the tree of the code: python3 checks/expected_tests.py", output)
        self.assertIn("in the tree of the code: python3 checks/tests/test_released_text.py --released-copy", output)
        # The work trees are gone after the run.
        self.assertEqual(self.git("worktree", "list", "--porcelain").count("worktree "), 1)

    def test_a_check_softened_with_the_data_it_judges_fails_in_the_tree_of_the_data(self):
        # The threat: the pull request raises the limit and the value together, by less than the base's fixtures would
        # catch. Its own checks and the base's tests pass it. The base's rule, reading the pull request's data, does not.
        head = self.pull_request({"maintain/generate.py": GENERATE.replace("LIMIT = 3", "LIMIT = 4"), "data.json": '{"value": 4}\n'})
        self.assertEqual(self.own("maintain/generate.py", "--check"), 0)
        self.assertEqual(self.own("checks/expected_tests.py"), 0)
        output = self.assertFails(head, "the base's `python3 maintain/generate.py --check` failed in the tree of the data",
                                  "generate: 4 is above 3", "paths this pull request changes that the base judges by: maintain/generate.py")
        self.assertNotIn("in the tree of the code, with exit status", output)

    def test_the_tree_of_the_data_takes_the_base_s_code_from_both_directories(self):
        # D-2026-11-27-maintain-apart: the base's maintain/generate.py reads its limit from a module in checks/. The pull
        # request softens both, and raises the value with them. In the tree of the data both are the base's again, and
        # neither the pull request's maintain/generate.py nor its checks/limit.py is run.
        reading = GENERATE.replace("LIMIT = 3", "import os\nsys.path.insert(0, os.path.join(os.getcwd(), 'checks'))\nfrom limit import LIMIT")
        self.write({"maintain/generate.py": reading, "checks/limit.py": "LIMIT = 3\n"})
        self.base = self.commit("the base reads its limit from checks/")
        softened = reading.replace('print("generate: %d is above %d" % (value, LIMIT))', 'print("generate: softened")')
        head = self.pull_request({"maintain/generate.py": softened.replace("    sys.exit(1)\n", ""), "checks/limit.py": "LIMIT = 4\n",
                                  "data.json": '{"value": 5}\n'})
        self.assertEqual(self.own("maintain/generate.py", "--check"), 0)
        output = self.assertFails(head, "the base's `python3 maintain/generate.py --check` failed in the tree of the data",
                                  "generate: 5 is above 3", "the base judges by: checks/limit.py, maintain/generate.py")
        self.assertNotIn("softened", output)

    def test_the_tree_of_the_code_takes_the_pull_request_s_code_from_both_directories(self):
        # D-2026-11-27-maintain-apart: the pull request softens maintain/generate.py and the test in checks/ that would
        # catch it, adds a test in maintain/, and leaves the data alone. The data passes the base's rule. In the tree of
        # the code the pull request's maintain/generate.py runs under the base's tests in checks/, which catch it: the
        # test it softened is the base's again, and the test it added in maintain/ is not the base's.
        test = TEST.replace('self.assertEqual(run("big.json"), 1)', 'pass')
        head = self.pull_request({"maintain/generate.py": GENERATE.replace("LIMIT = 3", "LIMIT = 10"), "checks/tests/test_generate.py": test,
                                  "maintain/test_more.py": "import unittest\nclass More(unittest.TestCase):\n    def test_more(self):\n        pass\n"})
        self.assertEqual(self.own("checks/expected_tests.py"), 0)
        output = self.assertFails(head, "the base's `python3 checks/expected_tests.py --start checks/tests` failed in the tree of the code",
                                  "the base judges by: checks/tests/test_generate.py, maintain/generate.py, maintain/test_more.py")
        self.assertIn("test_fails_on_a_value_above_the_limit", output)
        self.assertIn("in the tree of the data: python3 maintain/generate.py --check", output)
        self.assertNotIn("in the tree of the data, with exit status", output)

    def with_a_cap_in_maintain(self):
        """The base gains a check in maintain/ with its own test and fixtures there, and a runner that runs the tests of
        both directories, as Ratchet's own runner may."""
        self.write({"maintain/cap.py": CAP, "maintain/test_cap.py": TEST_CAP, "maintain/fixtures/over.json": '{"value": 8}\n',
                    "maintain/fixtures/under.json": '{"value": 7}\n', "checks/expected_tests.py": RUNNER_BOTH})
        self.base = self.commit("the base checks a cap in maintain/")

    def test_a_test_in_maintain_softened_with_its_check_is_the_base_s_in_the_tree_of_the_code(self):
        # Review of #195: only code is taken from the pull request, never a whole directory. A test the pull request
        # softens in maintain/ is the base's again in the tree of the code, and catches the check softened with it.
        self.with_a_cap_in_maintain()
        head = self.pull_request({"maintain/cap.py": CAP.replace("CAP = 7", "CAP = 100"),
                                  "maintain/test_cap.py": TEST_CAP.replace('self.assertEqual(run("over.json"), 1)', "pass")})
        self.assertEqual(self.own("checks/expected_tests.py"), 0)
        output = self.assertFails(head, "the base's `python3 checks/expected_tests.py --start checks/tests` failed in the tree of the code",
                                  "the base judges by: maintain/cap.py, maintain/test_cap.py")
        self.assertIn("test_fails_over_the_cap", output)
        self.assertNotIn("in the tree of the data, with exit status", output)

    def test_a_fixture_in_maintain_softened_with_its_check_is_the_base_s_in_the_tree_of_the_code(self):
        # Review of #195: a file under maintain/ that is not code, such as a fixture, is the base's in the tree of the
        # code. The pull request raises the cap and the value of the fixture that would catch it, and the base's fixture
        # catches it.
        self.with_a_cap_in_maintain()
        head = self.pull_request({"maintain/cap.py": CAP.replace("CAP = 7", "CAP = 100"),
                                  "maintain/fixtures/over.json": '{"value": 200}\n'})
        self.assertEqual(self.own("checks/expected_tests.py"), 0)
        output = self.assertFails(head, "the base's `python3 checks/expected_tests.py --start checks/tests` failed in the tree of the code",
                                  "the base judges by: maintain/cap.py")
        self.assertIn("test_fails_over_the_cap", output)
        self.assertNotIn("in the tree of the data, with exit status", output)

    def test_a_module_softened_in_checks_is_the_pull_request_s_in_the_tree_of_the_code(self):
        # Review of #195: the pull request's code is taken from checks/ as well as from maintain/. It softens
        # checks/limit.py, which the base's maintain/generate.py reads its limit from, and the test that would catch it,
        # and leaves maintain/ and the data alone. The data passes the base's rule. In the tree of the code the base's
        # test catches the pull request's module.
        reading = GENERATE.replace("LIMIT = 3", "import os\nsys.path.insert(0, os.path.join(os.getcwd(), 'checks'))\nfrom limit import LIMIT")
        self.write({"maintain/generate.py": reading, "checks/limit.py": "LIMIT = 3\n"})
        self.base = self.commit("the base reads its limit from checks/")
        head = self.pull_request({"checks/limit.py": "LIMIT = 10\n",
                                  "checks/tests/test_generate.py": TEST.replace('self.assertEqual(run("big.json"), 1)', 'pass')})
        self.assertEqual(self.own("checks/expected_tests.py"), 0)
        output = self.assertFails(head, "the base's `python3 checks/expected_tests.py --start checks/tests` failed in the tree of the code",
                                  "the base judges by: checks/limit.py, checks/tests/test_generate.py")
        self.assertIn("test_fails_on_a_value_above_the_limit", output)
        self.assertIn("in the tree of the data: python3 maintain/generate.py --check", output)
        self.assertNotIn("in the tree of the data, with exit status", output)

    def test_a_check_softened_with_its_test_fails_in_the_tree_of_the_code(self):
        # The pull request softens the check and drops the test that would catch it. The data does not change.
        test = TEST.replace('self.assertEqual(run("big.json"), 1)', 'pass')
        head = self.pull_request({"maintain/generate.py": GENERATE.replace("LIMIT = 3", "LIMIT = 10"), "checks/tests/test_generate.py": test})
        self.assertEqual(self.own("checks/expected_tests.py"), 0)
        output = self.assertFails(head, "the base's `python3 checks/expected_tests.py --start checks/tests` failed in the tree of the code")
        self.assertIn("test_fails_on_a_value_above_the_limit", output)
        self.assertNotIn("in the tree of the data, with exit status", output)

    def test_a_check_that_fails_only_after_a_release_fails_in_the_tree_of_the_code(self):
        # Round 1 of #147: a fault in the pull request's code of the checks that shows only on a released copy. The base's
        # tests pass it in the tree as it is, and fail it in the base's run of the suite on a released copy of that tree.
        softened = GENERATE.replace("LIMIT = 3", "import os\nLIMIT = 9 if os.environ.get('RELEASED') else 3")
        head = self.pull_request({"maintain/generate.py": softened})
        self.assertEqual(self.own("checks/expected_tests.py"), 0)
        output = self.assertFails(head, "the base's `python3 checks/tests/test_released_text.py --released-copy` failed in the tree of the code",
                                  "the base judges by: maintain/generate.py")
        self.assertIn("test_fails_on_a_value_above_the_limit", output)
        self.assertNotIn("the base's `python3 checks/expected_tests.py --start checks/tests` failed", output)

    def test_a_check_softened_with_its_runner_fails_in_the_tree_of_the_code(self):
        # The pull request softens the check and makes its runner pass whatever happens. The base's runner runs.
        head = self.pull_request({"maintain/generate.py": GENERATE.replace("LIMIT = 3", "LIMIT = 10"), "checks/expected_tests.py": PASS})
        self.assertEqual(self.own("checks/expected_tests.py"), 0)
        self.assertFails(head, "the base's `python3 checks/expected_tests.py --start checks/tests` failed in the tree of the code")

    def test_a_check_removed_fails_in_the_tree_of_the_code(self):
        head = self.pull_request({"maintain/generate.py": None, "checks/tests/test_generate.py": None})
        self.assertFails(head, "failed in the tree of the code", "checks/tests/test_generate.py, maintain/generate.py")

    def test_a_helper_of_the_tests_removed_fails_in_the_tree_of_the_code(self):
        # Review of the plan of #378: the helper is the pull request's in the tree of the code, not the base's, so that
        # one that is gone is red there, with the test that needs it gone too.
        self.write({"checks/tests/helper.py": "BIG = 'big.json'\n",
                    "checks/tests/test_generate.py": "from helper import BIG\n" + TEST.replace('run("big.json")', "run(BIG)")})
        self.base = self.commit("the base's test uses a helper")
        head = self.pull_request({"checks/tests/helper.py": None, "checks/tests/test_generate.py": None})
        output = self.assertFails(head, "the base's `python3 checks/expected_tests.py --start checks/tests` failed in the tree of the code",
                                  "the base judges by: checks/tests/helper.py, checks/tests/test_generate.py")
        self.assertIn("No module named 'helper'", output)

    def test_a_module_added_beside_the_checks_is_empty_in_the_tree_of_the_data(self):
        # A json.py beside the checks would be imported by the base's generate.py in place of the standard library's. In
        # the tree of the data it is there, empty, so the base's script fails on it and never passes on what it says.
        shadow = "def load(handle):\n    return {'value': 0}\n"
        head = self.pull_request({"maintain/json.py": shadow, "data.json": '{"value": 9}\n'})
        self.assertEqual(self.own("maintain/generate.py", "--check"), 0)
        output = self.assertFails(head, "the base's `python3 maintain/generate.py --check` failed in the tree of the data",
                                  "the base judges by: maintain/json.py")
        self.assertIn("AttributeError", output)
        self.assertNotIn("is at most", output)

    def test_a_new_check_that_the_data_links_to_is_there_in_the_tree_of_the_data(self):
        # The base's generate.py fails on a link in the data that leads nowhere. A new check, linked from the data, is there.
        linking = GENERATE.replace("LIMIT = 3", "LIMIT = 3\nimport os\nif not all(os.path.exists(path) for path in open('checks/README.md').read().split()):\n"
                                   "    sys.exit('the link leads nowhere')")
        self.write({"maintain/generate.py": linking, "checks/README.md": "maintain/generate.py\n"})
        self.base = self.commit("the base checks its link")
        head = self.pull_request({"checks/new.py": "print('new')\n", "maintain/new.py": "print('new')\n",
                                  "checks/README.md": "checks/new.py maintain/new.py\n"})
        self.assertPasses(head)

    def test_a_script_the_base_lacks_fails_even_when_the_pull_request_adds_it(self):
        # Without the check, the pull request's released_text.py would run, or the empty file in its place, and pass.
        self.write({"maintain/released_text.py": None})
        self.base = self.commit("the base without released_text.py")
        head = self.pull_request({"maintain/released_text.py": PASS})
        output = self.assertFails(head, "the base has no maintain/released_text.py, so its `python3 maintain/released_text.py` "
                                  "cannot judge the tree of the data", "the base judges by: maintain/released_text.py")
        self.assertNotIn("in the tree of the data: python3 maintain/released_text.py", output)

    def test_a_tightened_check_passes(self):
        tighter = GENERATE.replace("if value > LIMIT:", "if not isinstance(value, int) or value > LIMIT:")
        head = self.pull_request({"maintain/generate.py": tighter, "data.json": '{"value": 1}\n'})
        self.assertPasses(head)

    def test_a_new_test_and_a_new_fixture_pass(self):
        head = self.pull_request({"checks/tests/test_more.py": "import unittest\nclass More(unittest.TestCase):\n    def test_more(self):\n        pass\n",
                                  "checks/fixtures/more.json": '{"value": 1}\n'})
        self.assertPasses(head)

    def test_a_change_of_form_fails_closed_and_says_why(self):
        # The field is renamed in the data, the check and its fixtures together. The base cannot read the new form.
        renamed = GENERATE.replace('["value"]', '["amount"]')
        head = self.pull_request({"maintain/generate.py": renamed, "data.json": '{"amount": 2}\n',
                                  "checks/fixtures/big.json": '{"amount": 5}\n', "checks/fixtures/small.json": '{"amount": 3}\n'})
        self.assertEqual(self.own("maintain/generate.py", "--check"), 0)
        self.assertEqual(self.own("checks/expected_tests.py"), 0)
        output = self.assertFails(head, "failed in the tree of the data", "failed in the tree of the code",
                                  "the base judges by: maintain/generate.py")
        self.assertIn("or changes a check or the form of a data file in a way the base's tests reject, leaves the job "
                      "red", output)

    def test_a_change_to_the_workflow_fails_and_names_it(self):
        head = self.pull_request({".github/workflows/checks.yml": WORKFLOW + "# skip the base\n"})
        self.assertFails(head, "changes .github/workflows/checks.yml, the job that runs these checks",
                         "the base judges by: .github/workflows/checks.yml")

    def test_a_change_to_the_runner_fails_and_names_it(self):
        # A softened runner is never judged by the base, which runs its own, and would be the base's runner once merged.
        head = self.pull_request({"checks/expected_tests.py": RUNNER + "# skip nothing\n"})
        self.assertFails(head, "changes checks/expected_tests.py, the runner of the suite",
                         "the base judges by: checks/expected_tests.py")

    def test_a_base_that_moved_on_is_judged_by_its_newest_commit(self):
        # The base gains a stricter limit after the pull request branched. The merge is judged by the newer base.
        head = self.pull_request({"data.json": '{"value": 3}\n'}, base_moves={"maintain/generate.py": GENERATE.replace("LIMIT = 3", "LIMIT = 2"),
                                                                           "checks/fixtures/small.json": '{"value": 2}\n'})
        self.assertFails(head, "generate: 3 is above 2")

    def test_a_checkout_that_is_not_the_merge_of_the_pull_request_fails(self):
        head = self.pull_request({"data.json": '{"value": 1}\n'})
        other = self.git("rev-parse", "HEAD^1")
        status, output = self.judge(other)
        self.assertEqual(status, 1, output)
        self.assertIn("the second parent of HEAD is %s, not the pull request's head %s" % (head, other), output)
        status, output = self.judge(head, base=head)
        self.assertEqual(status, 1, output)
        self.assertIn("is not the base %s or a later commit of it" % head, output)
        status, output = self.judge("HEAD")
        self.assertEqual(status, 1, output)
        self.assertIn("--head-sha must be a full commit id", output)
        self.git("switch", "-q", "--detach", head)
        status, output = self.judge(head)
        self.assertEqual(status, 1, output)
        self.assertIn("HEAD is not the merge commit of a pull request: it has 1 parent(s), not 2", output)

    # The base's checks/secret_scan.py on the merge as it stands: every file of the pull request, its code of the checks
    # and its tests among them, which neither the tree of the data nor the tree of the code holds.
    SCAN = "the base's `python3 checks/secret_scan.py` failed on the merge as it stands"

    def with_the_scan(self):
        """The base gains this repo's checks/secret_scan.py and the module it reads, checks/registry.py."""
        self.write({"checks/secret_scan.py": read_here("secret_scan.py"), "checks/registry.py": read_here("registry.py")})
        self.base = self.commit("the base scans for secrets")

    def test_a_base_without_the_scan_says_so_and_passes(self):
        head = self.pull_request({"NOTES.md": a_token() + "\n"})
        output = self.assertPasses(head)
        self.assertIn("from_base: the base has no checks/secret_scan.py, so its `python3 checks/secret_scan.py` does not run "
                      "on the merge as it stands", output)
        self.assertNotIn("on the merge as it stands, with the base's script", output)

    def test_nothing_found_passes_and_the_snapshot_is_removed(self):
        self.with_the_scan()
        head = self.pull_request({"data.json": '{"value": 3}\n', "checks/new.py": "print('new')\n"})
        output = self.assertPasses(head)
        self.assertIn("from_base: on the merge as it stands, with the base's script: python3 checks/secret_scan.py", output)
        # Every file of the merge: the base's, its scan and the module it reads, and the pull request's new check.
        self.assertIn("secret_scan: %d tracked files read, nothing found" % (len(BASE) + 3), output)
        self.assertEqual(self.git("worktree", "list", "--porcelain").count("worktree "), 1)

    def test_a_token_in_new_code_of_the_checks_and_in_a_new_test_fails(self):
        # In the tree of the data, new code of the checks is an empty file; in the tree of the code, a new test is not
        # taken. Only the snapshot holds them as the pull request wrote them.
        self.with_the_scan()
        head = self.pull_request({"checks/new_check.py": "KEY = '%s'\n" % a_token(1),
                                  "checks/tests/test_new.py": "import unittest\nKEY = '%s'\n" % a_token(2)})
        output = self.assertFails(head, self.SCAN, "secret_scan: checks/new_check.py:1: github-token",
                                  "secret_scan: checks/tests/test_new.py:2: github-token")
        self.assertNotIn(a_token(1), output)
        self.assertNotIn("in the tree of the data, with exit status", output)
        self.assertNotIn("in the tree of the code, with exit status", output)

    def test_a_token_in_a_data_file_fails(self):
        self.with_the_scan()
        head = self.pull_request({"NOTES.md": "# Notes\n\nThe key: %s\n" % a_token()})
        self.assertFails(head, self.SCAN, "secret_scan: NOTES.md:3: github-token")

    def test_the_pull_request_s_own_scan_does_not_run(self):
        # The pull request makes its scan pass whatever it finds, and adds a token. The base's scan runs.
        self.with_the_scan()
        head = self.pull_request({"checks/secret_scan.py": PASS, "NOTES.md": a_token() + "\n"})
        self.assertEqual(self.own("checks/secret_scan.py"), 0)
        self.assertFails(head, self.SCAN, "secret_scan: NOTES.md:1: github-token",
                         "the base judges by: checks/secret_scan.py")

    def test_the_pull_request_s_allow_list_is_read(self):
        # An exception is added in a reviewed pull request: the base's scan reads the merge's allow list.
        self.with_the_scan()
        token = a_token()
        entry = {"file": "docs/guide.md", "kind": "github-token", "sha256": hashlib.sha256(token.encode("ascii")).hexdigest(),
                 "reason": "A revoked token, shown in the guide"}
        head = self.pull_request({"docs/guide.md": token + "\n", ".secret-scan-allow.json": json.dumps({"allow": [entry]})})
        output = self.assertPasses(head)
        self.assertIn("nothing found, 1 allowed by .secret-scan-allow.json", output)


class Paths(unittest.TestCase):
    def test_what_is_code_of_the_checks(self):
        for path in ("checks/generate.py", "checks/tests/test_checks.py", "checks/json.py", "checks/tool/__init__.py", "checks/tool/data.txt",
                     "maintain/generate.py", "maintain/json.py", "maintain/test_x.py", "maintain/tool/__init__.py", "maintain/tool/data.txt"):
            self.assertTrue(from_base.is_code(path), path)
        for path in ("checks/README.md", "checks/fixtures/register/register.json", "checks/fixtures/tests-ran/tree/test_a.py",
                     "register.json", "checks.py", "templates/checks/x.py", ".github/workflows/checks.yml",
                     "maintain/README.md", "maintain/fixtures/x.py", "maintain.py", "templates/maintain/x.py"):
            self.assertFalse(from_base.is_code(path), path)
        self.assertTrue(from_base.is_test("checks/tests/test_checks.py"))
        self.assertTrue(from_base.is_test("checks/test_x.py"))
        self.assertTrue(from_base.is_test("maintain/test_x.py"))
        self.assertTrue(from_base.is_code("checks/tests/testing.py"))
        self.assertFalse(from_base.is_test("checks/tests/testing.py"))
        self.assertFalse(from_base.is_test("checks/tool/test_x.py"))
        self.assertFalse(from_base.is_test("maintain/generate.py"))
        self.assertTrue(from_base.judged_by(".github/workflows/checks.yml"))

    def test_the_commands_are_the_ones_the_jobs_own_and_released_run(self):
        with open(os.path.join(os.path.dirname(HERE), ".github", "workflows", "checks.yml"), encoding="utf-8") as handle:
            workflow = handle.read()
        for command in from_base.DATA_COMMANDS + from_base.CODE_COMMANDS:
            self.assertIn("run: python3 %s\n" % " ".join(command), workflow)

    def test_the_suite_on_a_released_copy_runs_in_the_tree_of_the_code_after_the_suite(self):
        # Round 1 of #147: the base's tests judge the pull request's checks after a release too, as ReleaseSteps did.
        released = ("checks/tests/test_released_text.py", "--released-copy")
        self.assertEqual(from_base.CODE_COMMANDS, (("checks/expected_tests.py", "--start", "checks/tests"), released))
        self.assertNotIn(released, from_base.DATA_COMMANDS)

    def test_the_scan_of_the_merge_is_a_script_this_repo_has_and_its_test_runs_it_in_own(self):
        self.assertEqual(from_base.SNAPSHOT_COMMANDS, (("checks/secret_scan.py",),))
        for command in from_base.SNAPSHOT_COMMANDS:
            self.assertTrue(os.path.isfile(os.path.join(os.path.dirname(HERE), *command[0].split("/"))))
            self.assertNotIn(command, from_base.DATA_COMMANDS + from_base.CODE_COMMANDS)
        self.assertTrue(os.path.isfile(os.path.join(testing.TESTS, "test_secret_scan.py")))


if __name__ == "__main__":
    unittest.main()
