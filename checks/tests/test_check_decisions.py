"""checks/check_decisions.py fails on a file git tracks that cites a decision a later one replaced or ended, and on a
header or a name of a decision out of its form, and on nothing else (#211, D-2026-11-27-stale-text, point 5).

    python3 -m unittest discover -s checks/tests -v

Each case runs the script as a project runs it, with python3 -I, on a small git repo of its own in a scratch directory,
with invented decisions. The numbers in the names are the cases of the plan the check was built from; these tests
are its list of cases, and checks/README.md states the claim. The last cases turn each guard of the script off, in a
copy, and show that a case here goes red. Standard library only.
"""

import ast
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

# The scripts stand one directory up, in checks/ (#378).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # checks/
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "maintain"))

import check_decisions  # noqa: E402
import testing  # noqa: E402

SCRIPT = os.path.join(HERE, "check_decisions.py")
# The modules the script reads, which a copy of it needs beside it.
MODULES = ("check_decisions.py", "registry.py", "secret_scan.py")
OLD = "D-2030-01-01-old"
NEW = "D-2030-02-01-new"
GONE = "D-2030-01-02-gone"
LATER = "D-2030-02-02-later"
KEPT = "D-2030-01-03-kept"
SAME = "D-2030-01-01-same"


def environment(home, **changes):
    return testing.environment(drop="GIT_", HOME=home, LC_ALL="C", PYTHONDONTWRITEBYTECODE="1",
                               **dict(testing.identity("Ratchet test"), **changes))


def decision(ident, header=None, body="## Question\n\nq\n\n## Answer\n\na\n", **fields):
    """A decision file in the template's form. fields are written in the order given, with "_" for a space in the name.
    header, when given, is the text of the header lines instead."""
    if header is None:
        lines = ["- Date: %s" % ident[2:12], "- Decided by: the owner", "- Kind: decision (D)"]
        lines += ["- %s: %s" % (name.replace("_", " "), value) for name, value in fields.items()]
        header = "\n".join(lines) + "\n"
    return "# %s: a decision\n\n%s\n%s" % (ident, header, body)


class Repo(unittest.TestCase):
    """A small git repo, with a README, and the script run on it as a project runs it."""

    script = SCRIPT

    def setUp(self):
        self.scratch = os.path.realpath(tempfile.mkdtemp(prefix="ratchet-test-"))
        self.addCleanup(shutil.rmtree, self.scratch)
        self.env = environment(self.scratch)
        self.repo = os.path.join(self.scratch, "repo")
        os.makedirs(self.repo)
        testing.git(self.repo, "init", "-q", env=self.env)
        self.write({"README.md": "A project.\n"})

    def write(self, files, add=True):
        for path, data in files.items():
            full = os.path.join(self.repo, *path.split("/"))
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "wb") as handle:
                handle.write(data if isinstance(data, bytes) else data.encode("utf-8"))
            if add:
                testing.git(self.repo, "add", "--", path, env=self.env)

    def decisions(self, *items, folder="decisions"):
        """Each item is (id, fields) or (id, fields, header): the files of the decisions, tracked."""
        files = {}
        for item in items:
            ident, fields = item[0], item[1]
            files["%s/%s.md" % (folder, ident)] = decision(ident, item[2] if len(item) > 2 else None, **fields)
        self.write(files)

    def retire(self):
        """OLD replaced by NEW, GONE ended by LATER, KEPT amended by NEW."""
        self.decisions((OLD, {}), (GONE, {}), (KEPT, {}),
                       (NEW, {"Replaces": OLD, "Amends": "%s (a point)" % KEPT, "Ends": "none"}),
                       (LATER, {"Replaces": "none", "Amends": "none", "Ends": GONE}))

    def check(self, *args, root=None, env=None, flags=("-I",)):
        result = subprocess.run([sys.executable] + list(flags) + [self.script] + ([root or self.repo]) + list(args),
                                cwd=self.repo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True,
                                env=env or self.env)
        return result.returncode, result.stdout

    def assertCheck(self, status, *lines, args=(), root=None):
        code, output = self.check(*args, root=root)
        self.assertEqual(code, status, output)
        for line in lines:
            self.assertIn(line, output)
        return output

    def assertCannotRun(self, *lines, args=(), root=None):
        output = self.assertCheck(2, "check_decisions: cannot run: ", *lines, args=args, root=root)
        self.assertEqual(len(output.splitlines()), 1, output)
        return output


def cites(path, line, ident, how):
    return "check_decisions: %s:%d: cites %s, which is %s" % (path, line, ident, how)


class Citations(Repo):
    def test_01_a_repo_with_no_decisions_folder_passes_and_says_so(self):
        self.write({"AGENTS.md": "See %s.\n" % OLD})
        output = self.assertCheck(0, "there is no folder decisions, so there are no decision files to read and no "
                                     "citation is checked. A log of decisions in one file is not read")
        self.assertEqual(len(output.splitlines()), 1, output)

    def test_02_decisions_with_no_fields_pass_and_so_do_their_citations(self):
        self.decisions((OLD, {}), (NEW, {}))
        self.write({"AGENTS.md": "See %s and %s.\n" % (OLD, NEW)})
        self.assertCheck(0, "check_decisions: 2 decisions read, 0 retired, 2 files read, 0 binary files not read")

    def test_03_a_citation_of_a_replaced_decision_fails_and_of_the_later_one_passes(self):
        self.retire()
        self.write({"AGENTS.md": "# Rules\n\nFollow %s.\n" % NEW})
        self.assertCheck(0, "5 decisions read, 2 retired, 2 files read")
        self.write({"AGENTS.md": "# Rules\n\nFollow %s.\n" % OLD})
        output = self.assertCheck(1, cites("AGENTS.md", 3, OLD, "replaced by " + NEW),
                                  "check_decisions: FAIL: 1 problem(s); 5 decisions read, 2 retired, 2 files read")
        self.assertIn("Cite the decision that holds now", output)

    def test_04_a_citation_of_an_ended_decision_fails(self):
        self.retire()
        self.write({"docs/guide.md": "x\n%s holds.\n" % GONE})
        self.assertCheck(1, cites("docs/guide.md", 2, GONE, "ended by " + LATER))

    def test_05_amends_does_not_retire(self):
        self.retire()
        self.write({"AGENTS.md": "%s still holds in part.\n" % KEPT})
        self.assertCheck(0, "5 decisions read, 2 retired")

    def test_06_what_a_citation_is(self):
        self.retire()
        failing = {
            "a Markdown link": "[the decision](decisions/%s.md)" % OLD,
            "a link definition": "[old]: decisions/%s.md" % OLD,
            "escaped hyphens": OLD.replace("-", "\\-"),
            "two backslashes": OLD.replace("-", "\\\\-"),
            "in code": "`%s`" % OLD,
        }
        for case, text in sorted(failing.items()):
            with self.subTest(case=case):
                self.write({"AGENTS.md": text + "\n"})
                self.assertCheck(1, cites("AGENTS.md", 1, OLD, "replaced by " + NEW))
        passing = {
            "a longer slug": OLD + "-b",
            "a longer word after": OLD + "x",
            "an underscore after": OLD + "_x",
            "a word before": "x" + OLD,
            "a hyphen before": "-" + OLD,
        }
        for case, text in sorted(passing.items()):
            with self.subTest(case=case):
                self.write({"AGENTS.md": text + "\n"})
                self.assertCheck(0, "2 retired, 2 files read")

    def test_07_a_field_of_another_form_fails(self):
        cases = {
            "none;": "is not the id of a decision",
            OLD.upper(): "is not the id of a decision",
            OLD + " ": "is not the id of a decision",
            OLD + ", " + GONE: "is not the id of a decision",
            OLD + ";" + GONE: "is not the id of a decision",
            "D-2030-02-30-x": "is not the id of a decision",
            "": "is not the id of a decision",
            "None": "is not the id of a decision",
            "%s; %s" % (OLD, OLD): "Replaces names %s twice" % OLD,
        }
        for value, problem in sorted(cases.items()):
            with self.subTest(value=value):
                self.decisions((OLD, {}), (GONE, {}), (NEW, {"Replaces": value}))
                self.assertCheck(1, "check_decisions: decisions/%s.md: " % NEW, problem)
        with self.subTest(value="two ids"):
            self.decisions((OLD, {}), (GONE, {}), (NEW, {"Replaces": "%s; %s" % (GONE, OLD)}))
            self.assertCheck(0, "3 decisions read, 2 retired")

    def test_07_a_field_twice_fails(self):
        self.decisions((OLD, {}), (NEW, {}, "- Date: 2030-02-01\n- Ends: none\n- Ends: %s\n" % OLD))
        self.assertCheck(1, "decisions/%s.md: line 5: Ends stands twice in the header" % NEW)

    def test_08_a_name_of_a_decision_with_no_file_or_of_itself_fails(self):
        self.decisions((OLD, {}), (NEW, {"Replaces": GONE}))
        self.assertCheck(1, "decisions/%s.md: Replaces names %s, which has no file in decisions" % (NEW, GONE))
        self.decisions((NEW, {"Ends": NEW}))
        self.assertCheck(1, "decisions/%s.md: Ends names the decision itself" % NEW)

    def test_09_an_entry_that_is_not_a_decision_is_named_and_not_read(self):
        self.retire()
        self.write({"decisions/README.md": "Cites %s.\n" % OLD, "decisions/sub/x.md": "x\n",
                    "decisions/D-2030-02-30-bad.md": "not a decision\n", "decisions/D-2030-03-01-x.txt": "x\n"})
        os.symlink("%s.md" % OLD, os.path.join(self.repo, "decisions", "D-2030-03-02-link.md"))
        self.write({"AGENTS.md": "x\n"})
        output = self.assertCheck(0, "check_decisions: decisions/README.md: not a decision file, not read",
                                  "check_decisions: decisions/sub: not a decision file, not read",
                                  "check_decisions: decisions/D-2030-02-30-bad.md: not a decision file, not read",
                                  "check_decisions: decisions/D-2030-03-01-x.txt: not a decision file, not read",
                                  "check_decisions: decisions/D-2030-03-02-link.md: not a decision file, not read",
                                  "5 decisions read, 2 retired")
        self.assertNotIn("FAIL", output)

    def test_10_a_citation_inside_the_decisions_folder_passes(self):
        self.retire()
        self.write({"decisions/notes/log.md": "%s was the rule.\n" % OLD})
        self.assertCheck(0, "5 decisions read, 2 retired, 1 files read")

    def test_11_an_excluded_path_is_not_read(self):
        self.retire()
        self.write({"CHANGELOG.md": "## 1.0\n\n- %s\n" % OLD, "docs/old/a.md": "%s\n" % GONE, "AGENTS.md": "x\n"})
        self.assertCheck(1, cites("CHANGELOG.md", 3, OLD, "replaced by " + NEW),
                         cites("docs/old/a.md", 1, GONE, "ended by " + LATER))
        self.assertCheck(0, "2 files read, 0 binary files not read, excluded CHANGELOG.md, excluded docs/old",
                         args=("--exclude", "CHANGELOG.md", "--exclude", "docs/old"))

    def test_12_an_untracked_file_passes_and_a_tracked_binary_file_is_named(self):
        self.retire()
        self.write({"notes.md": "%s\n" % OLD}, add=False)
        self.write({"logo.png": b"\x89PNG\r\n\x1a\n" + OLD.encode() + b"\n"})
        self.assertCheck(0, "check_decisions: logo.png: not UTF-8 text with no NUL byte, not read",
                         "1 files read, 1 binary files not read")

    def test_13_another_decisions_folder(self):
        self.retire()
        shutil.move(os.path.join(self.repo, "decisions"), os.path.join(self.repo, "docs", "decided"))
        testing.git(self.repo, "add", "-A", env=self.env)
        self.write({"AGENTS.md": "%s\n" % OLD})
        self.assertCheck(0, "there is no folder decisions")
        self.assertCheck(1, cites("AGENTS.md", 1, OLD, "replaced by " + NEW), args=("--decisions", "docs/decided"))

    def test_13_a_linked_folder_an_outside_exclusion_or_no_work_tree_cannot_run(self):
        self.retire()
        os.rename(os.path.join(self.repo, "decisions"), os.path.join(self.repo, "real"))
        os.symlink("real", os.path.join(self.repo, "decisions"))
        self.assertCannotRun("decisions is a link, or a link is on the path to it")
        os.remove(os.path.join(self.repo, "decisions"))
        os.rename(os.path.join(self.repo, "real"), os.path.join(self.repo, "decisions"))
        self.assertCannotRun("--exclude '%s' must be a path relative to ROOT" % os.path.join(self.repo, "README.md"),
                             args=("--exclude", os.path.join(self.repo, "README.md")))
        self.assertCannotRun("--exclude '../repo/README.md' must be a path relative to ROOT",
                             args=("--exclude", "../repo/README.md"))
        outside = os.path.join(self.scratch, "outside")
        os.makedirs(outside)
        self.assertCannotRun("is not in a git work tree", root=outside)

    def test_14_maintain_reads_citations_with_the_script_s_code(self):
        import decisions
        self.assertIs(decisions.CITATION, check_decisions.CITATION)
        self.assertIs(decisions.ESCAPED_HYPHEN, check_decisions.ESCAPED_HYPHEN)
        self.assertIs(decisions.citations, check_decisions.citations)
        with open(os.path.join(ROOT, "maintain", "decisions.py"), "rb") as handle:
            tree = ast.parse(handle.read())
        defined = set(node.name for node in tree.body if isinstance(node, ast.FunctionDef))
        defined |= set(target.id for node in tree.body if isinstance(node, ast.Assign) for target in node.targets
                       if isinstance(target, ast.Name))
        self.assertFalse(defined & {"CITATION", "ESCAPED_HYPHEN", "citations"}, "one text defines a citation")

    def test_16_a_file_not_utf8_or_with_a_nul_byte_is_named_and_not_read(self):
        self.retire()
        self.write({"a.txt": b"\xff" + OLD.encode() + b"\n", "b.txt": OLD.encode() + b"\x00\n"})
        self.assertCheck(0, "check_decisions: a.txt: not UTF-8 text with no NUL byte, not read",
                         "check_decisions: b.txt: not UTF-8 text with no NUL byte, not read",
                         "1 files read, 2 binary files not read")

    def test_17_a_tracked_file_gone_or_unreadable_cannot_run(self):
        self.retire()
        self.write({"AGENTS.md": "x\n"})
        os.remove(os.path.join(self.repo, "AGENTS.md"))
        self.assertCannotRun("AGENTS.md is tracked and cannot be read")
        self.write({"AGENTS.md": "x\n"})
        path = os.path.join(self.repo, "AGENTS.md")
        os.chmod(path, 0)
        self.addCleanup(os.chmod, path, stat.S_IRUSR | stat.S_IWUSR)
        if os.access(path, os.R_OK):
            self.skipTest("this user reads a file with no permissions")
        self.assertCannotRun("AGENTS.md is tracked and cannot be read")

    def test_18_a_root_below_the_top_of_the_work_tree_cannot_run(self):
        self.retire()
        self.assertCannotRun("is not the top of its git work tree", root=os.path.join(self.repo, "decisions"))

    def test_19_a_tracked_link_is_not_followed_and_a_submodule_is_named(self):
        self.retire()
        self.write({"real.md": "x\n"})
        os.symlink(OLD, os.path.join(self.repo, "link"))
        testing.git(self.repo, "add", "link", env=self.env)
        commit = testing.commit(self.repo, "one", self.env)
        testing.git(self.repo, "update-index", "--add", "--cacheinfo", "160000,%s,vendor/sub" % commit, env=self.env)
        self.assertCheck(0, "check_decisions: link: a link, not followed",
                         "check_decisions: vendor/sub: a submodule, not read", "2 files read")

    def test_20_two_citations_on_one_line_and_a_chain(self):
        self.decisions((OLD, {}), (GONE, {"Replaces": OLD}), (NEW, {"Ends": GONE}))
        self.write({"AGENTS.md": "%s and %s, and %s again.\n" % (OLD, GONE, OLD)})
        output = self.assertCheck(1, cites("AGENTS.md", 1, OLD, "replaced by " + GONE),
                                  cites("AGENTS.md", 1, GONE, "ended by " + NEW), "FAIL: 2 problem(s)")
        self.assertEqual(output.count("cites %s" % OLD), 1, output)


class Headers(Repo):
    """Each header problem, one test each (case 21)."""

    def assertHeader(self, text, *lines):
        self.write({"decisions/%s.md" % NEW: text})
        return self.assertCheck(1, *lines)

    def test_21_a_header_line_with_another_name_fails(self):
        self.assertHeader(decision(NEW, Replace=OLD), "decisions/%s.md: line 6: 'Replace' is not a name of the header" % NEW)

    def test_21_a_header_line_with_no_space_after_the_colon_fails(self):
        self.assertHeader(decision(NEW, header="- Date: 2030-02-01\n- Replaces:%s\n" % OLD),
                          'decisions/%s.md: line 4: each line of the header is "- <name>: <value>"' % NEW)

    def test_21_an_indented_header_line_fails(self):
        self.assertHeader(decision(NEW, header="- Date: 2030-02-01\n  - Ends: none\n"),
                          'decisions/%s.md: line 4: each line of the header is "- <name>: <value>"' % NEW)

    def test_21_a_name_twice_fails(self):
        self.assertHeader(decision(NEW, header="- Kind: decision (D)\n- Kind: decision (D)\n"),
                          "decisions/%s.md: line 4: Kind stands twice in the header" % NEW)

    def test_21_a_file_that_ends_before_the_empty_line_fails(self):
        self.assertHeader("# %s: x\n\n- Date: 2030-02-01\n- Ends: none\n" % NEW,
                          "decisions/%s.md: the file ends before the empty line that ends the header" % NEW)

    def test_21_an_empty_line_3_fails(self):
        # Review of #229: a second empty line after the title ended an empty header, and the Replaces below it was read
        # as body, so the old decision was not retired and its citation passed.
        self.decisions((OLD, {}))
        self.write({"AGENTS.md": "See %s.\n" % OLD})
        self.assertHeader("# %s: x\n\n\n- Date: 2030-02-01\n- Replaces: %s\n\n## Question\n" % (NEW, OLD),
                          "decisions/%s.md: line 3 is empty, and the header starts on line 3" % NEW)

    def test_21_a_carriage_return_alone_in_the_header_fails(self):
        # Review of #229: a carriage return alone joined a Replaces to the line before it, which is not read.
        self.decisions((OLD, {}))
        self.write({"AGENTS.md": "See %s.\n" % OLD})
        self.assertHeader("# %s: x\n\n- Date: 2030-02-01\r- Replaces: %s\n\n## Question\n" % (NEW, OLD),
                          'decisions/%s.md: line 3: each line of the header is "- <name>: <value>"' % NEW)

    def test_21_both_fields_out_of_form_are_each_named(self):
        self.decisions((OLD, {}), (NEW, {"Replaces": "x", "Ends": "y"}))
        self.assertCheck(1, "decisions/%s.md: Replaces is" % NEW, "decisions/%s.md: Ends is" % NEW)

    def test_21_first_two_lines_out_of_form_fail(self):
        for text in ("%s: x\n\n- Ends: none\n\n" % NEW, "# x\n- Ends: none\n\n", "# x", "", "#x\n\n- Ends: none\n\n"):
            with self.subTest(text=text):
                self.assertHeader(text, 'decisions/%s.md: line 1 starts with "# " and line 2 is empty' % NEW)

    def test_21_a_decision_not_utf8_cannot_run(self):
        self.write({"decisions/%s.md" % NEW: decision(NEW).encode() + b"\xff\n"})
        self.assertCannotRun("decisions/%s.md is not valid UTF-8, at byte" % NEW)

    def test_21_an_unreadable_decision_cannot_run(self):
        self.write({"decisions/%s.md" % NEW: decision(NEW)})
        path = os.path.join(self.repo, "decisions", "%s.md" % NEW)
        os.chmod(path, 0)
        self.addCleanup(os.chmod, path, stat.S_IRUSR | stat.S_IWUSR)
        if os.access(path, os.R_OK):
            self.skipTest("this user reads a file with no permissions")
        self.assertCannotRun("decisions/%s.md cannot be read" % NEW)

    def test_21_an_example_header_in_the_body_and_crlf_pass(self):
        body = "## Question\n\nq\n\n```\n- Replaces: nonsense\n- Replace: x\n```\n\n## Answer\n\na\n"
        self.write({"decisions/%s.md" % OLD: decision(OLD).replace("\n", "\r\n"),
                    "decisions/%s.md" % NEW: decision(NEW, body=body, Replaces=OLD).replace("\n", "\r\n"),
                    "AGENTS.md": "%s\n" % OLD})
        self.assertCheck(1, cites("AGENTS.md", 1, OLD, "replaced by " + NEW), "FAIL: 1 problem(s)")


class Paths(Repo):
    """Each path problem, one test each (case 22)."""

    def setUp(self):
        super().setUp()
        self.retire()

    def test_22_dir_and_exclude_must_be_relative_plain_paths(self):
        for value in ("/decisions", "./decisions", "decisions/.", "a//decisions", "decisions/", "..", "../x", ""):
            for flag, what in (("--decisions", "DIR"), ("--exclude", "--exclude")):
                with self.subTest(flag=flag, value=value):
                    self.assertCannotRun("%s %r must be a path relative to ROOT" % (what, value), args=(flag, value))

    def test_22_an_exclusion_that_matches_no_tracked_file_cannot_run(self):
        self.write({"docs/older/a.md": "x\n"})
        self.assertCannotRun("--exclude docs/old matches no file that git tracks", args=("--exclude", "docs/old"))
        self.write({"untracked.md": "x\n"}, add=False)
        self.assertCannotRun("--exclude untracked.md matches no file", args=("--exclude", "untracked.md"))

    def test_22_an_exclusion_does_not_match_a_longer_name(self):
        self.write({"docs/old/a.md": "x\n", "docs/older/a.md": "%s\n" % OLD})
        self.assertCheck(1, cites("docs/older/a.md", 1, OLD, "replaced by " + NEW), args=("--exclude", "docs/old"))

    def test_22_a_link_on_the_path_to_dir_cannot_run(self):
        os.makedirs(os.path.join(self.repo, "real"))
        shutil.move(os.path.join(self.repo, "decisions"), os.path.join(self.repo, "real", "decisions"))
        os.symlink("real", os.path.join(self.repo, "docs"))
        self.assertCannotRun("docs/decisions is a link, or a link is on the path to it",
                             args=("--decisions", "docs/decisions"))

    def test_22_a_dir_given_and_missing_cannot_run(self):
        self.assertCannotRun("decided does not exist", args=("--decisions", "decided"))
        self.assertCannotRun("decisions/sub does not exist", args=("--decisions", "decisions/sub"))

    def test_22_a_dir_that_is_not_a_directory_cannot_run(self):
        self.assertCannotRun("README.md is not a directory", args=("--decisions", "README.md"))
        shutil.rmtree(os.path.join(self.repo, "decisions"))
        self.write({"decisions": "a file\n"}, add=False)
        self.assertCannotRun("decisions is not a directory")


class Dates(Repo):
    """Each date and cycle problem, and a same-day pair that passes (case 23)."""

    def test_23_a_name_of_a_later_decision_fails(self):
        for field in ("Replaces", "Ends"):
            with self.subTest(field=field):
                self.decisions((OLD, {field: NEW}), (NEW, {}))
                self.assertCheck(1, "decisions/%s.md: %s names %s, which is dated after it" % (OLD, field, NEW))

    def test_23_two_decisions_of_one_day_that_name_each_other_fail(self):
        self.decisions((OLD, {"Replaces": SAME}), (SAME, {"Ends": OLD}))
        self.assertCheck(1, "decisions: these decisions name each other in a cycle: %s -> %s -> %s" % (OLD, SAME, OLD))

    def test_23_a_cycle_of_three_fails(self):
        third = "D-2030-01-01-third"
        self.decisions((OLD, {"Replaces": SAME}), (SAME, {"Replaces": third}), (third, {"Ends": OLD}))
        self.assertCheck(1, "in a cycle: %s -> %s -> %s -> %s" % (OLD, SAME, third, OLD))

    def test_23_two_decisions_of_one_day_that_name_one_way_pass(self):
        self.decisions((OLD, {"Replaces": SAME}), (SAME, {}))
        self.write({"AGENTS.md": "%s\n" % OLD})
        self.assertCheck(0, "2 decisions read, 1 retired")
        self.decisions((OLD, {}), (SAME, {"Replaces": OLD}))
        self.assertCheck(1, cites("AGENTS.md", 1, OLD, "replaced by " + SAME))


class WritesNothing(Repo):
    def listing(self, top):
        found = []
        for folder, folders, files in os.walk(top):
            folders.sort()
            for name in sorted(folders + files):
                path = os.path.join(folder, name)
                found.append((os.path.relpath(path, top), os.lstat(path).st_mtime_ns if name not in folders else 0))
        return found

    def test_24_a_run_writes_nothing_with_bytecode_allowed(self):
        self.retire()
        self.write({"AGENTS.md": "%s\n" % OLD})
        copy = os.path.join(self.scratch, "checks")
        os.makedirs(copy)
        for name in MODULES:
            shutil.copy(os.path.join(HERE, name), copy)
        self.script = os.path.join(copy, "check_decisions.py")
        env = dict(self.env)
        del env["PYTHONDONTWRITEBYTECODE"]
        # The tree is the repo and the folder of the script. HOME is left out: the Python of macOS writes its own
        # startup bytecode under it, without -I.
        before = self.listing(self.repo) + self.listing(copy)
        for flags in (("-I",), ()):
            with self.subTest(flags=flags):
                code, output = self.check(env=env, flags=flags)
                self.assertEqual(code, 1, output)
                self.assertIn(cites("AGENTS.md", 1, OLD, "replaced by " + NEW), output)
                self.assertEqual(self.listing(self.repo) + self.listing(copy), before)


# Each guard of the script, turned off in a copy: (the guard, the text that holds it, what stands in its place, a case
# that goes red). The text stands exactly once in the script, so a guard that moves fails here first.
MUTANTS = (
    ("the retired set", "parts.setdefault(other, []).append(", "(lambda *_: None)(", "Citations.test_03_a_citation_of_a_replaced_decision_fails_and_of_the_later_one_passes"),
    ("the first two lines", 'not lines[0].startswith("# ") or lines[1] != ""', "False", "Headers.test_21_first_two_lines_out_of_form_fail"),
    ("the end of the header", 'return {}, ["%s: the file ends before', 'break\n            return {}, ["%s: the file ends before', "Headers.test_21_a_file_that_ends_before_the_empty_line_fails"),
    ("the shape of a header line", "        if not match:\n            problems.append(", "        if not match:\n            continue\n            problems.append(", "Headers.test_21_a_header_line_with_no_space_after_the_colon_fails"),
    ("an empty line 3", "            if number == 3:", "            if False:", "Headers.test_21_an_empty_line_3_fails"),
    ("a carriage return in a header line", '"- ([^:\\r]*): ([^\\r]*)\\Z"', '"- ([^:]*): (.*)\\Z"', "Headers.test_21_a_carriage_return_alone_in_the_header_fails"),
    ("the names of the header", "elif match.group(1) not in NAMES:", "elif False:", "Headers.test_21_a_header_line_with_another_name_fails"),
    ("a name twice", "elif match.group(1) in fields:", "elif False:", "Headers.test_21_a_name_twice_fails"),
    ("the form of an id", "if registry.decision_date(ident) is None:\n            return None", "if False:\n            return None", "Citations.test_07_a_field_of_another_form_fails"),
    ("an id twice", "if idents.count(ident) > 1:", "if False:", "Citations.test_07_a_field_of_another_form_fails"),
    ("the decision itself", "if other == ident:\n                    problems", "if False:\n                    problems", "Citations.test_08_a_name_of_a_decision_with_no_file_or_of_itself_fails"),
    ("a decision with no file", "elif other not in known:", "elif False:", "Citations.test_08_a_name_of_a_decision_with_no_file_or_of_itself_fails"),
    ("the date", "elif registry.decision_date(other) > date:", "elif False:", "Dates.test_23_a_name_of_a_later_decision_fails"),
    ("the cycle", "for cycle in cycles(edges):", "for cycle in []:", "Dates.test_23_two_decisions_of_one_day_that_name_each_other_fail"),
    ("the exclusion of DIR", "if under(name, dir_name) or any(", "if any(", "Citations.test_10_a_citation_inside_the_decisions_folder_passes"),
    ("--exclude", " or any(under(name, exclude) for exclude in excludes):\n            continue", ":\n            continue", "Citations.test_11_an_excluded_path_is_not_read"),
    ("--exclude by parts", 'return path == prefix or path.startswith(prefix + "/")', "return path.startswith(prefix)", "Paths.test_22_an_exclusion_does_not_match_a_longer_name"),
    ("an exclusion that matches nothing", "            raise CheckError(\"--exclude %s matches", "            pass  # (\"--exclude %s matches", "Paths.test_22_an_exclusion_that_matches_no_tracked_file_cannot_run"),
    ("the binary skip", 'if text is None or "\\0" in text:', "if text is None:", "Citations.test_16_a_file_not_utf8_or_with_a_nul_byte_is_named_and_not_read"),
    ("the git listing", "secret_scan.tracked(top)", "[(b'100644', os.path.relpath(os.path.join(d, f), top).encode()) for d, _, fs in os.walk(top) if '.git' not in d.split(os.sep) for f in fs]", "Citations.test_12_an_untracked_file_passes_and_a_tracked_binary_file_is_named"),
    ("a link not followed", "if mode == secret_scan.LINK or os.path.islink(full):", "if False:", "Citations.test_19_a_tracked_link_is_not_followed_and_a_submodule_is_named"),
    ("the form of a path", 'if value.startswith("/") or any(part in ("", ".", "..") for part in parts):', "if False:", "Paths.test_22_dir_and_exclude_must_be_relative_plain_paths"),
    ("a link to DIR", "if stat.S_ISLNK(mode):\n            raise CheckError", "if False:\n            raise CheckError", "Paths.test_22_a_link_on_the_path_to_dir_cannot_run"),
)


class Guards(unittest.TestCase):
    """Case 15: each guard, turned off once in a copy of the script, turns its case red."""

    def test_15_each_guard_turned_off_turns_its_case_red(self):
        with open(SCRIPT, encoding="utf-8") as handle:
            source = handle.read()
        scratch = os.path.realpath(tempfile.mkdtemp(prefix="ratchet-test-"))
        self.addCleanup(shutil.rmtree, scratch)
        env = environment(scratch)
        # The first copy is the script as it stands, and each case passes on it: so a red below is the guard, not the copy.
        whole = (("nothing", "", "", " ".join(sorted(set(case for _, _, _, case in MUTANTS)))),)
        for guard, old, new, case in whole + MUTANTS:
            with self.subTest(guard=guard):
                self.assertEqual(source.count(old), 1 if old else len(source) + 1, "the guard's text stands once in the script: %r" % old)
                copy = os.path.join(scratch, guard.replace(" ", "-").replace("--", ""))
                os.makedirs(os.path.join(copy, "tests"))
                for name in MODULES:
                    shutil.copy(os.path.join(HERE, name), copy)
                for name in ("testing.py", "test_check_decisions.py"):
                    shutil.copy(os.path.join(testing.TESTS, name), os.path.join(copy, "tests"))
                with open(os.path.join(copy, "check_decisions.py"), "w", encoding="utf-8") as handle:
                    handle.write(source.replace(old, new))
                result = subprocess.run([sys.executable, "-B", "-m", "unittest", *["test_check_decisions." + name for name in case.split()]],
                                        cwd=os.path.join(copy, "tests"), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                        universal_newlines=True)
                if not old:
                    self.assertEqual(result.returncode, 0, result.stdout)
                    continue
                self.assertNotEqual(result.returncode, 0, "with %s turned off, %s still passes" % (guard, case))
                self.assertIn("FAILED", result.stdout)


if __name__ == "__main__":
    unittest.main()
