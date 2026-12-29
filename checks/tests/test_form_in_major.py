"""The check that the form does not change within a major version, in maintain/released_text.py (issue #71).

    python3 -m unittest discover -s checks/tests -v

Each case makes a git repo of its own in a scratch directory, with its own tags, as test_released_text.py does, and
runs the guard there in a child process. A case that the guard refuses is then judged once more in this process with
released_text.form_check taken out, so that the test shows which part refused it: the new comparison, or the strict
reader that every check shares. Standard library only.
"""

import copy
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

# The scripts stand one directory up, in checks/ (#378).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# The scripts of Ratchet's own maintenance stand in maintain/, beside checks/ (D-2026-11-27-maintain-apart).
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "maintain"))
import registry
import released_text
import test_form_age
import test_released_text
import testing
from test_form_age import put
from test_released_text import git

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OK = "released_text: released text matches its tags"
MARKER = "\nChanges of form:\n\n- A field is new.\n"
REFUSED = "Only a major version changes the form (repo.version)"
# One date for each tag a case makes, in order. Any dates do, so long as they do not go back.
DATES = ("2027-01-01", "2027-02-01", "2027-03-01", "2027-04-01")
CHECK_FILE = "checks/new.py"


def files_at(version, entries):
    """test_form_age.files_at, with a rule that has no reference_check: the field a case adds or removes."""
    files = test_form_age.files_at(version, entries)
    del files["ratchet.json"]["rules"][0]["reference_check"]
    return files


def add_reference_check(files):
    files["ratchet.json"]["rules"][0]["reference_check"] = CHECK_FILE


def add_own_status(name):
    """A change that adds the path "own[].status" to the register name, and to no other."""
    def change(files):
        register = files[name]
        if not register["own"]:
            register["own"].append({"key": "repo.own", "rule": "An own rule.", "ratchet": "Check: a test.", "source": ""})
        register["own"][0].update(ratchet="Check: a test.", status="text only for now")
    return change


def drop_translation(files):
    del files["register.json"]["adopted"][0]["translation"]


class Seeded(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="ratchet-test-")
        self.addCleanup(shutil.rmtree, self.root)
        git(self.root, "init", "-q")
        # The file a reference_check names, so that the strict reader finds it in the checkout.
        put(self.root, CHECK_FILE, "")

    def seed(self, *tags, change=None):
        """Commit and tag each tag in turn, each with an entry dated from DATES. change(tag, files) may change the files
        of a tag before it is committed."""
        self.entries = []
        for tag, date in zip(tags, DATES):
            self.entries.insert(0, (tag[1:], date, False))
            files = files_at(tag[1:], self.entries)
            if change:
                change(tag, files)
            for name, value in files.items():
                put(self.root, name, value)
            test_released_text.commit_and_tag(self.root, tag)

    def work(self, version, change=None, heading="(unreleased)", form=False, tagged=False):
        """Write the checkout of version, not yet tagged, with a first entry headed heading, which lists a change of form
        when form is true. With tagged, the checkout is that of the newest tag, version, and only change(files) is new."""
        files = files_at(version, self.entries)
        if not tagged:
            files["CHANGELOG.md"] = files["CHANGELOG.md"].replace(
                "# Changelog\n\n", "# Changelog\n\n## %s %s\n\nIn short: version %s.\n%s\n" % (version, heading, version,
                                                                                            MARKER if form else ""), 1)
        if change:
            change(files)
        for name, value in files.items():
            put(self.root, name, value)

    def guard(self):
        result = subprocess.run(
            [sys.executable, testing.script(ROOT, "released_text.py"), "--root", self.root],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True,
            env=test_released_text.git_environment(self.root))
        self.assertNotIn("Traceback", result.stdout)
        return result.returncode, result.stdout

    def without_form_check(self):
        """The problems the guard finds in this process with form_check taken out, as if the comparison were not built."""
        with unittest.mock.patch.object(released_text, "form_check", lambda *args: ([], None)), \
                unittest.mock.patch.dict(os.environ, test_released_text.git_environment(self.root)):
            return released_text.check(self.root)[0]

    def assertPasses(self, *says):
        code, output = self.guard()
        self.assertEqual(code, 0, output)
        self.assertIn(OK, output)
        for said in says:
            self.assertIn(said, output)
        return output

    def assertRefused(self, *problems):
        """The guard fails and lists each problem, and passes with form_check taken out: the comparison refused it."""
        code, output = self.guard()
        self.assertEqual(code, 1, output)
        listed = [line[2:] for line in output.splitlines() if line.startswith("- ")]
        for problem in problems:
            self.assertTrue(any(problem in line for line in listed), "%r is not listed in:\n%s" % (problem, output))
        self.assertEqual(self.without_form_check(), [], "the case does not pass without the comparison, so the comparison "
                                                        "is not what refuses it:\n%s" % output)
        return output


class WithinAMajorVersion(Seeded):
    """Version 1.1 after the tag v1.0, unless a case says otherwise."""

    def test_same_form_passes(self):
        """Case 1."""
        self.seed("v1.0")
        self.work("1.1")
        self.assertPasses("released_text: The form is as it stood at v1.0, as 1.1 keeps it within the major version 1 "
                          "(repo.version).")

    def test_a_field_added_at_the_top_of_ratchet_json_is_refused_by_the_strict_reader(self):
        """Case 2. Every top field is required, so no top field can be added that the strict reader accepts: the reader
        refuses it, with the comparison or without it. The comparison would name it too."""
        self.seed("v1.0")
        self.work("1.1", lambda files: files["ratchet.json"].update(added=[]))
        code, output = self.guard()
        self.assertEqual(code, 1, output)
        self.assertIn("- ratchet.json: unknown field 'added'", output)
        self.assertEqual(self.without_form_check(), ["ratchet.json: unknown field 'added'"])
        then = files_at("1.0", [])["ratchet.json"]
        now = dict(then, added=[])
        self.assertEqual(released_text.form_differences((then, set()), (now, set()), None), ['ratchet.json: "added" is new'])

    def test_a_field_removed_from_the_top_of_ratchet_json_is_refused_by_the_strict_reader(self):
        """Case 4, at the top: the same, for a field removed."""
        self.seed("v1.0")
        self.work("1.1", lambda files: files["ratchet.json"].pop("experimental_cap"))
        code, output = self.guard()
        self.assertEqual(code, 1, output)
        self.assertEqual(self.without_form_check(), ["ratchet.json: missing field 'experimental_cap'"])
        then = files_at("1.0", [])["ratchet.json"]
        now = dict((field, value) for field, value in then.items() if field != "experimental_cap")
        self.assertEqual(released_text.form_differences((then, set()), (now, set()), None),
                         ['ratchet.json: "experimental_cap" is gone'])

    def test_a_field_added_to_a_rule_fails(self):
        """Case 3."""
        self.seed("v1.0")
        self.work("1.1", add_reference_check)
        self.assertRefused('the form is not as it stood at v1.0, and 1.1 has its major version 1. ' + REFUSED +
                           ': ratchet.json: "reference_check" in a rule is new')

    def test_a_field_removed_from_a_rule_fails(self):
        """Case 4."""
        self.seed("v1.0", change=lambda tag, files: add_reference_check(files))
        self.work("1.1")
        self.assertRefused('ratchet.json: "reference_check" in a rule is gone')

    def test_a_path_added_to_register_json_fails(self):
        """Case 5, in register.json."""
        self.seed("v1.0")
        self.work("1.1", add_own_status("register.json"))
        self.assertRefused('register.json and templates/register.json: "own[].status" is new')

    def test_a_path_added_to_templates_register_json_fails(self):
        """Case 5, in templates/register.json."""
        self.seed("v1.0")
        self.work("1.1", add_own_status("templates/register.json"))
        self.assertRefused('register.json and templates/register.json: "own[].status" is new')

    def test_a_path_removed_from_a_register_fails(self):
        """Case 5, a path gone."""
        self.seed("v1.0")
        self.work("1.1", drop_translation)
        output = self.assertRefused('register.json and templates/register.json: "adopted[].translation" is gone',
                                    'register.json and templates/register.json: "adopted[].translation.sha256" is gone')
        self.assertNotIn("is new", output)

    def test_changes_of_form_in_the_unreleased_entry_fails(self):
        """Case 6."""
        self.seed("v1.0")
        self.work("1.1", form=True)
        self.assertRefused('CHANGELOG.md: the first entry, ## 1.1 (unreleased), lists a change of form, under a line "Changes of form:"')

    def test_changes_of_form_in_a_dated_first_entry_with_no_tag_fails(self):
        """The review's case for the release boundary: on the day of a release the entry has its date and no tag yet."""
        self.seed("v1.0")
        self.work("1.1", heading="(2027-02-01)", form=True)
        self.assertRefused("CHANGELOG.md: the first entry, ## 1.1 (2027-02-01), lists a change of form")

    def test_changes_of_form_in_the_entry_of_a_tagged_major_version_passes(self):
        """The entry of a tag is released: 1.0 changed the form as a major version may, and the checkout of v1.0 keeps it."""
        self.seed("v0.19", "v1.0", change=lambda tag, files: files.update({"CHANGELOG.md": files["CHANGELOG.md"].replace(
            "In short: version 1.0.\n", "In short: version 1.0.\n" + MARKER)}))
        git(self.root, "checkout", "-q", "--", ".")
        self.assertPasses("The form is as it stood at v1.0")

    def test_a_path_added_after_the_tag_of_the_same_version_fails(self):
        """ratchet.json names 1.0, which has its tag, and a register gains a path afterwards."""
        self.seed("v1.0")
        self.work("1.0", add_own_status("register.json"), tagged=True)
        self.assertRefused('the form is not as it stood at v1.0, and 1.0 has its major version 1. ' + REFUSED +
                           ': register.json and templates/register.json: "own[].status" is new')

    def test_a_form_that_cannot_be_read_at_the_tag_fails(self):
        """Review point 3: a version with the major version of the tag, 1 or more, must read the form at its tag."""
        self.seed("v1.0", change=lambda tag, files: files.pop("templates/register.json"))
        self.work("1.1")
        self.assertRefused("the form cannot be read at the newest tag, v1.0, or in this checkout, and 1.1 has its major "
                           "version, so it must keep its form (repo.version): templates/register.json at v1.0: the file is missing")

    def test_a_form_that_cannot_be_read_in_the_checkout_fails(self):
        self.seed("v1.0")
        self.work("1.1")
        os.remove(os.path.join(self.root, "templates", "register.json"))
        self.assertRefused("so it must keep its form (repo.version): templates/register.json: the file is missing")

    def test_a_register_that_is_not_strict_fails(self):
        self.seed("v1.0")
        self.work("1.1")
        put(self.root, "register.json", '{"project": "test", "project": "twice"}\n')
        self.assertRefused("register.json: not a valid data file: the field 'project' appears twice in one object")


class AcrossMajorVersions(Seeded):
    def test_a_new_major_version_may_change_the_form(self):
        """Case 7: 2.0 after v1.3. The form at the tag is not read, so v1.3 may lack a register."""
        def change(files):
            add_reference_check(files)
            add_own_status("templates/register.json")(files)

        self.seed("v1.0", "v1.1", "v1.2", "v1.3", change=lambda tag, files: files.pop("templates/register.json")
                  if tag == "v1.3" else None)
        self.work("2.0", change, form=True)
        output = self.assertPasses("released_text: The form is not compared: 2.0 has another major version than the newest tag, v1.3.")
        self.assertNotIn("cannot be read", output)

    def test_1_0_after_0_19_may_change_the_form(self):
        """The review's case: 1.0 after v0.19 is a change of major version."""
        self.seed("v0.19")
        self.work("1.0", drop_translation, form=True)
        self.assertPasses("The form is not compared: 1.0 has another major version than the newest tag, v0.19.")


class BeforeOnePointOh(Seeded):
    def form_lines(self, output):
        return [line for line in output.splitlines() if "form" in line]

    def test_a_minor_version_may_change_the_form_and_says_so_on_one_line(self):
        """Case 8: 0.19 after v0.18."""
        self.seed("v0.18")
        self.work("0.19", add_reference_check, form=True)
        output = self.assertPasses()
        self.assertEqual(self.form_lines(output), [
            'released_text: The form differs from v0.18, which a minor version may do while the major version is 0 '
            '(D-2026-11-18-form-change-before-1-0): ratchet.json: "reference_check" in a rule is new; CHANGELOG.md: the '
            'first entry, ## 0.19 (unreleased), lists a change of form, under a line "Changes of form:".'])

    def test_the_same_form_says_so_on_one_line(self):
        self.seed("v0.18")
        self.work("0.19")
        output = self.assertPasses()
        self.assertEqual(self.form_lines(output), [
            "released_text: The form is as it stood at v0.18. While the major version is 0, a minor version may change it "
            "(D-2026-11-18-form-change-before-1-0)."])

    def test_a_form_that_cannot_be_read_at_the_tag_fails_nothing(self):
        """Review point 3: while the major version is 0, as in the base's own tests, whose tag v0.3 has no register."""
        self.seed("v0.18", change=lambda tag, files: files.pop("register.json"))
        self.work("0.19")
        output = self.assertPasses()
        self.assertEqual(self.form_lines(output), [
            "released_text: The form cannot be read at the newest tag, v0.18, which fails nothing while the major version "
            "is 0: register.json at v0.18: the file is missing"])

    def test_the_form_is_compared_with_the_newest_tag_by_number(self):
        """v0.10 is newer than v0.9, so it is the tag the form is compared with."""
        self.seed("v0.9", "v0.10")
        self.work("0.11")
        self.assertPasses("The form is as it stood at v0.10.")
        self.assertEqual(max(["0.9", "0.10"], key=registry.version_key), "0.10")


if __name__ == "__main__":
    unittest.main()
