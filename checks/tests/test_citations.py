"""D-2026-11-27-stale-text, point 3: generate.py fails on a living file that cites a decision a later one replaced or
ended.

    python3 -m unittest discover -s checks/tests -v

The cases of what a citation is and which files are living run in a scratch root of their own, with a small decisions/
and the files each case needs, through the functions generate.py calls. The cases of the whole run use a copy of this
repo and run generate.py itself. Standard library only.
"""

import os
import shutil
import sys
import tempfile
import unittest

# The scripts stand one directory up, in checks/ (#378).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from test_checks import RepoCopy, run

# The scripts of Ratchet's own maintenance stand in maintain/, beside checks/ (D-2026-11-27-maintain-apart).
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "maintain"))
import decisions  # noqa: E402
import generate  # noqa: E402

HEAD = "# %s: a decision\n\n- Date: %s\n- Decided by: the owner\n- Kind: decision (D)\n%s\n## Question\n\nq\n\n## Answer\n\na\n"
NONE = "- Replaces: none\n- Amends: none\n- Ends: none\n"
# Four decisions of 2026-11-20, and two later ones that name three of them. "free" is named by none.
DECIDED = {
    "D-2026-11-20-ended": "",
    "D-2026-11-20-gone": "",
    "D-2026-11-20-kept": "",
    "D-2026-11-20-free": "",
    "D-2026-11-20-both": "",
    "D-2026-11-28-a": "- Replaces: D-2026-11-20-gone\n- Amends: D-2026-11-20-both (a point); D-2026-11-20-kept (a point)\n"
                      "- Ends: D-2026-11-20-ended\n",
    "D-2026-11-28-b": "- Replaces: none\n- Amends: none\n- Ends: D-2026-11-20-both\n",
}
ENDED = "ended by D-2026-11-28-a"
GONE = "replaced by D-2026-11-28-a"


def problem(name, line, ident, how):
    return "%s:%d: cites %s, which is %s. Cite the decision that holds now, or a rule key" % (name, line, ident, how)


class Citations(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="ratchet-test-")
        self.addCleanup(shutil.rmtree, self.root)
        self.write_decisions(DECIDED)

    def write(self, name, text):
        path = os.path.join(self.root, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)

    def write_decisions(self, decided):
        """Each decision, with the status block that generate.py writes into it."""
        for ident, fields in decided.items():
            self.write("decisions/%s.md" % ident, HEAD % (ident, ident[2:12], fields))
        files, problems, _ = decisions.examine(self.root)
        self.assertEqual(problems, [])
        for path, (_, expected) in files.items():
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write(expected)

    def problems(self):
        """What generate.py reports for the citations under the scratch root, with the decisions read as it reads them."""
        _, found, retired = decisions.examine(self.root)
        return found, generate.citation_problems(self.root, retired)

    def assert_cites(self, name, text, expected):
        self.write(name, text)
        found, problems = self.problems()
        self.assertEqual(found, [])
        self.assertEqual(problems, expected)

    def test_a_link_to_an_ended_decision_fails(self):
        # Case 1, as AGENTS.md:164 stood before #207.
        self.assert_cites("AGENTS.md", "Read this.\nSee [D-2026-11-20-ended](decisions/D-2026-11-20-ended.md).\n",
                          [problem("AGENTS.md", 2, "D-2026-11-20-ended", ENDED)])

    def test_a_bare_id_of_a_replaced_decision_fails(self):
        # Case 2.
        self.assert_cites("templates/GLOSSARY.md", "A term, as D-2026-11-20-gone says.\n",
                          [problem("templates/GLOSSARY.md", 1, "D-2026-11-20-gone", GONE)])

    def test_an_amended_decision_or_one_nothing_names_passes(self):
        # Cases 3 and 4: an amended decision still stands.
        self.assert_cites("README.md", "D-2026-11-20-kept and [D-2026-11-20-free](decisions/D-2026-11-20-free.md).\n", [])

    def test_a_decision_amended_by_one_and_ended_by_another_fails(self):
        self.assert_cites("README.md", "As D-2026-11-20-both says.\n",
                          [problem("README.md", 1, "D-2026-11-20-both", "ended by D-2026-11-28-b")])

    def test_a_citation_in_decisions_passes(self):
        # Case 5: a decision cites earlier ones by design.
        self.write_decisions(dict(DECIDED, **{"D-2026-11-28-c": "- Replaces: none\n- Amends: none\n- Ends: none\n"}))
        path = os.path.join(self.root, "decisions", "D-2026-11-28-c.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text + "\nAs D-2026-11-20-ended and D-2026-11-20-gone said.\n")
        self.assertEqual(self.problems(), ([], []))

    def test_only_the_first_entry_of_the_changelog_is_living(self):
        # Case 6: the released entries are history.
        released = "## 0.1 (2026-11-20)\n\nIn short: as D-2026-11-20-ended says.\n"
        self.assert_cites("CHANGELOG.md", "# Changelog\n\n" + released, [])
        self.assert_cites("CHANGELOG.md", "# Changelog, D-2026-11-20-ended\n\n" + released,
                          [problem("CHANGELOG.md", 1, "D-2026-11-20-ended", ENDED)])
        self.assert_cites("CHANGELOG.md", "# Changelog\n\n## 0.2 (unreleased)\n\n- D-2026-11-20-gone.\n\n" + released,
                          [problem("CHANGELOG.md", 5, "D-2026-11-20-gone", GONE)])

    def test_a_comment_in_a_script_or_a_workflow_fails(self):
        # Case 7, and a comment in a workflow and in a module of the checks that is not a test.
        for name, text, line, ident, how in (
                ("maintain/tool.py", "x = 1\n# As D-2026-11-20-gone says.\n", 2, "D-2026-11-20-gone", GONE),
                (".github/workflows/checks.yml", "on: push\n# D-2026-11-20-ended\n", 2, "D-2026-11-20-ended", ENDED),
                ("checks/tests/testing.py", "# D-2026-11-20-gone\n", 1, "D-2026-11-20-gone", GONE)):
            with self.subTest(name=name):
                self.assert_cites(name, text, [problem(name, line, ident, how)])
                os.remove(os.path.join(self.root, *name.split("/")))

    def test_a_reference_link_destination_fails(self):
        self.assert_cites("CONTRIBUTING.md", "See [the decision][d].\n\n[d]: decisions/D-2026-11-20-ended.md\n",
                          [problem("CONTRIBUTING.md", 3, "D-2026-11-20-ended", ENDED)])

    def test_a_json_value_and_the_other_living_files_fail(self):
        for name in ("values.json", "register.json", "templates/register.json", "docs/index.html",
                     ".github/pull_request_template.md", ".github/ISSUE_TEMPLATE/proposal.yml", "checks/README.md",
                     "maintain/README.md"):
            with self.subTest(name=name):
                self.assert_cites(name, '{\n  "text": "As D-2026-11-20-ended says."\n}\n',
                                  [problem(name, 2, "D-2026-11-20-ended", ENDED)])
                os.remove(os.path.join(self.root, *name.split("/")))

    def test_an_id_with_markdown_escapes_fails(self):
        # The generated tables escape each hyphen, as REGISTER.md and the block of AGENTS.md do.
        self.assert_cites("REGISTER.md", "| repo.x | text | D\\-2026\\-11\\-20\\-gone |\n",
                          [problem("REGISTER.md", 1, "D-2026-11-20-gone", GONE)])

    def test_an_id_is_matched_exactly(self):
        # A longer slug, a longer word or a longer date is another id, or none.
        self.assert_cites("README.md", "D-2026-11-20-ended-two, XD-2026-11-20-ended, D-2026-11-20-endedX, "
                                       "D-2026-11-20-ended_x, D-2026-11-20-endeds, D-2026-11-200-ended.\n", [])
        # A citation ends at a character that cannot go on an id: a full stop, a link's end, a hyphen alone.
        self.assert_cites("README.md", "D-2026-11-20-ended.\n(D-2026-11-20-ended)\nD-2026-11-20-ended- \n`D-2026-11-20-ended`\n",
                          [problem("README.md", line, "D-2026-11-20-ended", ENDED) for line in (1, 2, 3, 4)])

    def test_one_problem_for_each_line_and_id(self):
        self.assert_cites("AGENTS.md", "[D-2026-11-20-ended](decisions/D-2026-11-20-ended.md), D-2026-11-20-gone\n",
                          [problem("AGENTS.md", 1, "D-2026-11-20-ended", ENDED),
                           problem("AGENTS.md", 1, "D-2026-11-20-gone", GONE)])

    def test_a_missing_status_block_still_fails(self):
        # Retirement is read from the later decision's fields, not from the status block of the earlier one.
        path = os.path.join(self.root, "decisions", "D-2026-11-20-ended.md")
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(HEAD % ("D-2026-11-20-ended", "2026-11-20", ""))
        self.write("AGENTS.md", "D-2026-11-20-ended\n")
        found, problems = self.problems()
        self.assertEqual(len(found), 0)
        files, _, _ = decisions.examine(self.root)
        self.assertNotEqual(*files[path])
        self.assertEqual(problems, [problem("AGENTS.md", 1, "D-2026-11-20-ended", ENDED)])

    def test_history_tests_and_fixtures_are_not_read(self):
        for name in ("checks/tests/test_x.py", "checks/fixtures/x/AGENTS.md", "docs/notes/x.md", ".claude/x.md",
                     ".hidden.md", "checks/data.txt"):
            self.write(name, "D-2026-11-20-ended\n")
        self.assertEqual(self.problems(), ([], []))

    def test_a_link_is_not_read(self):
        self.write("elsewhere.txt", "D-2026-11-20-ended\n")
        os.symlink(os.path.join(self.root, "elsewhere.txt"), os.path.join(self.root, "LINKED.md"))
        self.assertEqual(self.problems(), ([], []))

    def test_a_decision_that_amends_and_ends_the_same_one_fails(self):
        # One decision cannot name another in two fields: the form of decisions/ refuses it, so the run fails.
        self.write("decisions/D-2026-11-28-c.md", HEAD % ("D-2026-11-28-c", "2026-11-28",
                                                          "- Replaces: none\n- Amends: D-2026-11-20-free (a point)\n"
                                                          "- Ends: D-2026-11-20-free\n"))
        found, _ = self.problems()
        self.assertEqual(found, ["decisions/D-2026-11-28-c.md: names D-2026-11-20-free in more than one field"])


class ThisRepo(RepoCopy, unittest.TestCase):
    """The whole run of generate.py, on a copy of this repo."""

    OLD = ("gives the token's limits and what it weakens, and [D-2026-11-19-review-by-risk](decisions/D-2026-11-19-review-by-risk.md) "
           "a word given in advance.")
    BEFORE_207 = ("gives the token's limits and what it weakens, [D-2026-11-19-review-by-risk](decisions/D-2026-11-19-review-by-risk.md) "
                  "a word given in advance, and [D-2026-11-22-standing-approval](decisions/D-2026-11-22-standing-approval.md) "
                  "a standing approval for a named set of pull requests.")
    STALE = "D-2026-11-22-standing-approval, which is ended by D-2026-11-27-stale-text"

    def test_this_repo_cites_no_retired_decision(self):
        _, found, retired = decisions.examine(self.copy)
        self.assertEqual(found, [])
        self.assertIn("D-2026-11-22-standing-approval", retired)
        self.assertEqual(generate.citation_problems(self.copy, retired), [])

    def test_the_line_before_207_fails_and_check_writes_nothing(self):
        self.edit("AGENTS.md", self.OLD, self.BEFORE_207)
        with open(os.path.join(self.copy, "AGENTS.md"), "rb") as handle:
            before = handle.read()
        code, output = run("generate.py", "--check", root=self.copy)
        self.assertEqual(code, 1, output)
        line = before.decode("utf-8").split("\n").index(
            [text for text in before.decode("utf-8").split("\n") if "standing-approval" in text][0]) + 1
        self.assertIn("AGENTS.md:%d: cites %s. Cite the decision that holds now, or a rule key" % (line, self.STALE), output)
        self.assertIn("FAIL: 0 file(s) out of date, 1 other problem(s)", output)
        with open(os.path.join(self.copy, "AGENTS.md"), "rb") as handle:
            self.assertEqual(handle.read(), before)

    def test_write_mode_writes_what_is_valid_and_exits_1(self):
        # Case 9: as for a problem of the hand-written text, the valid outputs are written and the run exits 1.
        # A where of register.json that cites the ended decision: the JSON value and the generated register. The block of
        # AGENTS.md holds no where (D-2026-12-22-block-without-status).
        self.edit("register.json", "D-2026-11-16-code-owner", "D-2026-11-22-standing-approval")
        # It reads the text as it stands before the write: the data file is named, and the generated text is written.
        code, output = run("generate.py", root=self.copy)
        self.assertEqual(code, 1, output)
        with open(os.path.join(self.copy, "register.json"), encoding="utf-8") as handle:
            line = [number for number, text in enumerate(handle.read().split("\n"), 1) if "standing-approval" in text]
        self.assertIn("wrote REGISTER.md\nregister.json:%d: cites %s." % (line[0], self.STALE), output)
        self.assertIn("FAIL: 1 problem(s) in the hand-written text", output)
        # Then --check names the generated register too, in its escaped form, and writes nothing.
        code, output = run("generate.py", "--check", root=self.copy)
        self.assertEqual(code, 1, output)
        named = sorted(set(line.split(":")[0] for line in output.split("\n") if "cites " + self.STALE in line))
        self.assertEqual(named, ["REGISTER.md", "register.json"])
        self.assertIn("FAIL: 0 file(s) out of date", output)


if __name__ == "__main__":
    unittest.main()
