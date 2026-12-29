"""The report on the start rules, maintain/start_rules.py (issue #72).

    python3 -m unittest discover -s checks/tests -v

Each case writes a ratchet.json and a register.json of its own in a scratch directory and runs the script there in a
child process, as test_form_age.py does. Standard library only.
"""

import copy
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
import check_register
import registry
import test_released_text
import testing
from test_released_text import run

SCRIPT = "start_rules.py"
VERSION = "0.18"
# The start rules as this repo holds them on 2026-12-01, with the two whose ratchet is text only, and the register as
# it stands that day, before D-2026-12-01-start-rules-adopted: ratchet.no-secrets has no where. Case 7 pins them here,
# in a seeded copy, and never in this repo's live register.
TEN = ("ratchet.register-on-top", "ratchet.protected-main", "ratchet.decision-as-file", "ratchet.owner-paths",
       "ratchet.fresh-context", "ratchet.root-cause", "ratchet.evidence-before-done", "ratchet.no-secrets",
       "ratchet.material-not-instructions", "ratchet.lesson-names-check")
TEN_TEXT_ONLY = ("ratchet.evidence-before-done", "ratchet.material-not-instructions")
TEN_ADOPTED = {"ratchet.register-on-top": "built", "ratchet.protected-main": "built",
               "ratchet.decision-as-file": "built", "ratchet.owner-paths": "text only for now",
               "ratchet.root-cause": "text only for now", "ratchet.evidence-before-done": None,
               "ratchet.no-secrets": ("text only for now", None), "ratchet.material-not-instructions": None}
# The whole note, both sentences, written out here and not imported from start_rules.py (#236, #270).
NOTE = ('The report does not judge whether a check marked "built" works, or where it is enforced: ratchet.si-harden '
        'and each "where" in the register carry that. Nor does it judge whether the "where" of an explained rule '
        'gives a good reason: the maintainer reads it.')


def rule(key, check=True):
    return {"key": key, "part": "core", "principle": "principle.one", "status": "core",
            "enforcement": "enforced" if check else "text-only", "rule": "The rule %s." % key,
            "ratchet": "Check: a test." if check else "Text only: a test.", "source": ""}


def ratchet(keys, text_only=(), start=None):
    """A ratchet.json that registry.load reads: one rule for each key, each with a check unless named in text_only."""
    return {"version": VERSION, "experimental_cap": 0, "start": list(keys if start is None else start),
            "principles": [{"key": "principle.one", "title": "One", "text": "A principle."}],
            "parts": [{"id": "core", "file": "RATCHET.md", "title": "The core"}],
            "rules": [rule(key, key not in text_only) for key in keys]}


def register(data, adopted):
    """A register.json for data: a copied row for each key in adopted, with the status given, or none for a rule that is
    text only. A status alone gets the where "In a test."; a pair (status, where) gets that where, or none for None, and
    a status of None in a pair leaves the status out."""
    by_key = registry.rules_by_key(data)
    rows = []
    for key, status in adopted.items():
        row = dict((field, by_key[key][field]) for field in ("key", "rule", "ratchet", "source"))
        status, where = status if isinstance(status, tuple) else (status, None if status is None else "In a test.")
        if status is not None:
            row["status"] = status
        if where is not None:
            row["where"] = where
        rows.append(row)
    return {"project": "test", "ratchet_version": VERSION, "adopted": rows, "own": []}


def put(root, name, value):
    path = os.path.join(root, name)
    if isinstance(value, dict):
        value = json.dumps(value, indent=2) + "\n"
    with open(path, "wb") as handle:
        handle.write(value if isinstance(value, bytes) else value.encode("utf-8"))


def snapshot(root):
    """Every path under root, with the bytes of each file."""
    found = {}
    for folder, folders, names in os.walk(root):
        for name in folders + names:
            path = os.path.join(folder, name)
            with_bytes = None
            if os.path.isfile(path) and not os.path.islink(path):
                with open(path, "rb") as handle:
                    with_bytes = handle.read()
            found[os.path.relpath(path, root)] = with_bytes
    return found


class Seeded(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="ratchet-test-")
        self.addCleanup(shutil.rmtree, self.root)

    def seed(self, keys=("ratchet.one", "ratchet.two"), text_only=(), adopted=None, start=None):
        self.ratchet = ratchet(keys, text_only, start)
        if adopted is None:
            adopted = dict((key, None if key in text_only else "built") for key in keys)
        self.register = register(self.ratchet, adopted)
        put(self.root, "ratchet.json", self.ratchet)
        put(self.root, "register.json", self.register)

    def assertReport(self, code, *says, root=None):
        found, out = run(SCRIPT, root or self.root, cwd=self.root)
        self.assertEqual(found, code, out)
        for said in says:
            self.assertIn(said, out)
        self.assertNotIn("Traceback", out)
        self.assertIn(NOTE, out)
        return out


class Holds(Seeded):
    def test_every_start_key_adopted_and_built_holds(self):
        """Case 1."""
        self.seed()
        out = self.assertReport(0, "start_rules: holds.", "- ratchet.one: adopted; names a check; built.",
                                "- ratchet.two: adopted; names a check; built.",
                                "- 2 of the 2 start rules are adopted. 2 of those name a check, and 2 of them are built.",
                                "- Built, 2: ratchet.one, ratchet.two.", "- Text only, 0: none.", "- Explained, 0: none.")
        self.assertNotIn("Falls short", out)

    def test_a_text_only_start_key_needs_no_status(self):
        """Case 4: an adopted start key whose ratchet is "Text only" has no status, and passes."""
        self.seed(text_only=("ratchet.two",))
        self.assertNotIn("status", self.register["adopted"][1])
        out = self.assertReport(0, "start_rules: holds.", "- ratchet.two: adopted; text only, so it needs no status.",
                                "- 2 of the 2 start rules are adopted. 1 of those name a check, and 1 of them are built.",
                                "- Built, 1: ratchet.one.", "- Text only, 1: ratchet.two.", "- Explained, 0: none.")
        self.assertNotIn("Falls short", out)

    def test_a_check_text_only_for_now_with_a_where_is_explained_and_holds(self):
        """Case 3 of D-2026-12-01-criterion-6-explained: a start key that names a check, is "text only for now" and
        says in its where why, counts as explained, apart from the built ones."""
        self.seed(adopted={"ratchet.one": "built", "ratchet.two": "text only for now"})
        out = self.assertReport(0, "start_rules: holds.",
                                "- ratchet.two: adopted; names a check; text only for now, explained in its where.",
                                "2 of those name a check, and 1 of them are built.",
                                "- Built, 1: ratchet.one.", "- Text only, 0: none.", "- Explained, 1: ratchet.two.")
        self.assertNotIn("Falls short", out)

    def test_a_rule_outside_start_is_not_counted(self):
        """Only the keys in start are read: a rule outside it, not adopted, changes nothing."""
        self.seed(keys=("ratchet.one", "ratchet.two", "ratchet.other"), start=("ratchet.one", "ratchet.two"),
                  adopted={"ratchet.one": "built", "ratchet.two": "built"})
        out = self.assertReport(0, "start_rules: holds.", "2 of the 2 start rules are adopted")
        self.assertNotIn("ratchet.other", out)

    def test_a_start_key_adopted_by_reference_counts(self):
        """A row by reference adopts its key as a copied row does."""
        self.seed()
        self.register["adopted"][1] = {"key": "ratchet.two", "stands_in": "RULES.md",
                                       "sha256": check_register.reference_sha256(self.ratchet["rules"][1]),
                                       "status": "built", "where": "In a test."}
        put(self.root, "register.json", self.register)
        self.assertReport(0, "start_rules: holds.", "- ratchet.two: adopted; names a check; built.")

    def test_writes_nothing(self):
        """The run leaves the directory as it was, byte for byte."""
        self.seed(adopted={"ratchet.one": "built"})
        before = snapshot(self.root)
        self.assertReport(1)
        self.assertEqual(snapshot(self.root), before)

    def test_writes_no_bytecode_beside_the_script(self):
        """The script, run from a copy of the checks and of maintain/ with bytecode allowed, leaves that copy as it was."""
        self.seed()
        copied = tempfile.mkdtemp(prefix="ratchet-test-")
        self.addCleanup(shutil.rmtree, copied)
        for folder, source in (("checks", testing.CHECKS), ("maintain", testing.MAINTAIN)):
            os.mkdir(os.path.join(copied, folder))
            for name in os.listdir(source):
                if name.endswith(".py"):
                    shutil.copy(os.path.join(source, name), os.path.join(copied, folder))
        before = snapshot(copied)
        environment = test_released_text.git_environment(self.root)
        environment.pop("PYTHONDONTWRITEBYTECODE", None)
        result = subprocess.run([sys.executable, testing.script(copied, SCRIPT), self.root], stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, universal_newlines=True, cwd=self.root, env=environment)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(snapshot(copied), before)


class DoesNotHold(Seeded):
    def test_a_start_key_not_adopted_does_not_hold(self):
        """Case 2."""
        self.seed(adopted={"ratchet.one": "built"})
        self.assertReport(1, "start_rules: does not hold.",
                          "- ratchet.two: not adopted. Falls short: register.json does not adopt it.",
                          "- 1 of the 2 start rules are adopted.", "- Falls short: ratchet.two.")

    def test_a_check_text_only_for_now_with_no_where_does_not_hold(self):
        """Case 4: an adopted start key that names a check and is "text only for now", with no where or an empty one,
        is neither built nor explained."""
        for name, where in (("no where", None), ("empty", "")):
            with self.subTest(name):
                self.setUp()
                self.seed(adopted={"ratchet.one": "built", "ratchet.two": ("text only for now", where)})
                self.assertEqual("where" in self.register["adopted"][1], where is not None)
                self.assertReport(1, "start_rules: does not hold.",
                                  "- ratchet.two: adopted; names a check; text only for now, with no where. Falls short: "
                                  "it is neither built nor explained.",
                                  "- Built, 1: ratchet.one.", "- Explained, 0: none.", "- Falls short: ratchet.two.")

    def test_this_repo_on_2026_12_01_names_the_three(self):
        """Case 7, pinned in a seeded copy of the ten start rules and the register as they stood on 2026-12-01."""
        self.seed(keys=TEN, text_only=TEN_TEXT_ONLY, adopted=TEN_ADOPTED)
        out = self.assertReport(1, "start_rules: does not hold.",
                                "- 8 of the 10 start rules are adopted. 6 of those name a check, and 3 of them are built.",
                                "- Built, 3: ratchet.register-on-top, ratchet.protected-main, ratchet.decision-as-file.",
                                "- Text only, 2: ratchet.evidence-before-done, ratchet.material-not-instructions.",
                                "- Explained, 2: ratchet.owner-paths, ratchet.root-cause.",
                                "- Falls short: ratchet.fresh-context, ratchet.no-secrets, ratchet.lesson-names-check.")
        for key in ("ratchet.fresh-context", "ratchet.lesson-names-check"):
            self.assertIn("- %s: not adopted." % key, out)
        self.assertIn("- ratchet.no-secrets: adopted; names a check; text only for now, with no where. Falls short: it "
                      "is neither built nor explained.", out)
        for key in ("ratchet.owner-paths", "ratchet.root-cause"):
            self.assertIn("- %s: adopted; names a check; text only for now, explained in its where." % key, out)
        for key in ("ratchet.register-on-top", "ratchet.protected-main", "ratchet.decision-as-file"):
            self.assertIn("- %s: adopted; names a check; built." % key, out)
        for key in TEN_TEXT_ONLY:
            self.assertIn("- %s: adopted; text only, so it needs no status." % key, out)


class CannotTell(Seeded):
    def test_a_start_key_that_is_not_a_rule_cannot_tell(self):
        """Case 5."""
        self.seed(start=("ratchet.one", "ratchet.two", "ratchet.none"))
        self.assertReport(2, "start_rules: cannot tell.", "start names ratchet.none, which is not a rule")

    def test_register_unreadable_cannot_tell(self):
        """Case 6: register.json missing, not strict UTF-8, with a field twice, or valid JSON and not a valid register."""
        for name, value, said in (
                ("missing", None, "register.json: the file is missing"),
                ("utf-8", b'{"project": "\xff"}', "not valid UTF-8"),
                ("twice", '{"own": [], "own": []}', "appears twice"),
                ("version", None, "register.json: the register follows Ratchet 0.17, but this check is Ratchet 0.18")):
            with self.subTest(name):
                self.setUp()
                self.seed()
                if name == "missing":
                    os.remove(os.path.join(self.root, "register.json"))
                elif name == "version":
                    put(self.root, "register.json", dict(self.register, ratchet_version="0.17"))
                else:
                    put(self.root, "register.json", value)
                self.assertReport(2, "start_rules: cannot tell.", said)

    def test_a_status_or_where_the_register_refuses_cannot_tell(self):
        """Case 4, the rest: a where of spaces only, a status check_register does not know, and a rule that names a
        check with no status are refused by check_register.check, as before, so the report cannot tell."""
        for name, status, said in (
                ("spaces", ("text only for now", "   "), "ratchet.two: where must be one line"),
                ("unknown", "done", 'the status of ratchet.two is "done"'),
                ("no status", (None, None), "ratchet.two names a check, so it needs a status")):
            with self.subTest(name):
                self.setUp()
                self.seed(adopted={"ratchet.one": "built", "ratchet.two": status})
                self.assertReport(2, "start_rules: cannot tell.", said)

    def test_ratchet_json_unreadable_cannot_tell(self):
        """ratchet.json missing, or with a field twice."""
        for name, value, said in (
                ("missing", None, "ratchet.json: the file is missing"),
                ("twice", '{"version": "0.18", "version": "0.18"}', "appears twice")):
            with self.subTest(name):
                self.setUp()
                self.seed()
                if value is None:
                    os.remove(os.path.join(self.root, "ratchet.json"))
                else:
                    put(self.root, "ratchet.json", value)
                self.assertReport(2, "start_rules: cannot tell.", said)

    def test_a_link_cannot_tell(self):
        """A register.json that is a symbolic link is refused, as check_register.py refuses it, and not read."""
        self.seed()
        elsewhere = tempfile.mkdtemp(prefix="ratchet-test-")
        self.addCleanup(shutil.rmtree, elsewhere)
        put(elsewhere, "register.json", self.register)
        os.remove(os.path.join(self.root, "register.json"))
        os.symlink(os.path.join(elsewhere, "register.json"), os.path.join(self.root, "register.json"))
        self.assertReport(2, "start_rules: cannot tell.", "passes through a symbolic link")

    def test_a_root_through_a_link_and_dot_dot_cannot_tell(self):
        """ROOT given as jump/.., where jump is a link: the path is checked as given, before anything folds the ".."
        away, so the report never reads the register beside jump while the path leads into the folder jump points to
        (Codex's review of 6c9793f). check_register.py refuses the same path."""
        lexical, physical = os.path.join(self.root, "lexical"), os.path.join(self.root, "physical")
        os.makedirs(os.path.join(physical, "child"))
        os.mkdir(lexical)
        data = ratchet(("ratchet.one", "ratchet.two"))
        for folder, status in ((lexical, "built"), (physical, "text only for now")):
            put(folder, "ratchet.json", data)
            put(folder, "register.json", register(data, {"ratchet.one": "built", "ratchet.two": status}))
        os.symlink(os.path.join(physical, "child"), os.path.join(lexical, "jump"))
        given = os.path.join(lexical, "jump", "..")
        self.assertReport(2, "start_rules: cannot tell.", 'holds ".."', root=given)
        found, out = run("check_register.py", os.path.join(given, "register.json"), "--source",
                         os.path.join(given, "ratchet.json"), cwd=self.root)
        self.assertEqual(found, 2, out)
        self.assertIn('holds ".."', out)

    def test_a_root_that_is_a_link_cannot_tell(self):
        """ROOT that is itself a symbolic link to a folder, given from the working directory, is refused, as a path
        through a link, and check_register.py refuses the same path the same way."""
        self.seed()
        os.symlink(self.root, os.path.join(self.root, "again"))
        self.assertReport(2, "start_rules: cannot tell.", "passes through a symbolic link", root="again")
        found, out = run("check_register.py", os.path.join("again", "register.json"), "--source",
                         os.path.join("again", "ratchet.json"), cwd=self.root)
        self.assertEqual(found, 2, out)
        self.assertIn("passes through a symbolic link", out)

    def test_an_empty_root_is_refused(self):
        """An empty ROOT is refused, never read as the working directory, as check_register.py refuses an empty path."""
        self.seed()
        found, out = run(SCRIPT, "", cwd=self.root)
        self.assertEqual(found, 2, out)
        self.assertIn("ROOT is empty", out)


class ThisRepo(unittest.TestCase):
    def test_this_repo_reads_and_reports_each_start_key(self):
        """Case 7, on this repo: its form and exit code only, since the register changes as checks are built."""
        found, out = run(SCRIPT)
        self.assertIn(found, (0, 1), out)
        self.assertNotIn("Traceback", out)
        lines = out.split("\n")
        self.assertTrue(lines[0].startswith("start_rules: %s." % ("holds" if found == 0 else "does not hold")), out)
        start = registry.load(os.path.join(test_released_text.ROOT, "ratchet.json"))["start"]
        for key in start:
            self.assertEqual(sum(line.startswith("- %s: " % key) for line in lines), 1, out)
        self.assertEqual(found == 1, any(line.startswith("- Falls short: ") for line in lines), out)
        self.assertIn(NOTE, out)


if __name__ == "__main__":
    sys.exit(unittest.main())
