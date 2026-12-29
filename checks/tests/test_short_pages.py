"""repo.short-pages: the word caps that generate.py --check holds the first pages, HANDOVER.md and the changelog to.

    python3 -m unittest discover -s checks/tests -v

Each case writes the pages and the changelog it needs in a scratch directory of its own, or a copy of this repo, and
runs the check on them. The case across pull requests makes a small git repo of a copy of this one, a pull request
that lengthens a page and raises its cap in the same commit, and the merge, and judges it with from_base.py.
The cases of TRYING.md's example version run generate.py --check on a copy of this repo, a release among them.
Standard library only.
"""

import os
import re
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
import from_base
import generate
import registry
import testing
from test_checks import FETCH, RepoCopy, fetch_problem, first_entry, run  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # checks/
ROOT = os.path.dirname(HERE)


def words(count):
    return " ".join(["word"] * count)


def entry(version, short=10, bullets=(10,), dated=True, extra=""):
    """A changelog entry: its heading, "In short" of `short` words in all (None for none), one bullet per count."""
    lines = ["## %s (%s)" % (version, "2026-11-26" if dated else "unreleased"), ""]
    if short is not None:
        lines += ["In short: " + words(short - 2), ""]
    lines += ["- " + words(count) for count in bullets]
    return "\n".join(lines) + "\n" + extra + "\n"


def changelog(*entries):
    return "# Changelog\n\n" + "".join(entries)


class Pages(unittest.TestCase):
    """The caps of the pages, and the changelog, on a scratch directory that holds only what each case writes."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="ratchet-test-")
        self.addCleanup(shutil.rmtree, self.root)
        for name, cap in generate.PAGE_CAPS.items():
            self.page(name, cap)

    def page(self, name, count, data=None):
        with open(os.path.join(self.root, name), "wb") as handle:
            handle.write(data if data is not None else ("# Title\n\n" + words(count - 2) + "\n").encode("utf-8"))

    def problems(self, text=None):
        return generate.short_page_problems(self.root, text if text is not None else changelog(entry("0.17")))

    def test_the_five_pages_and_their_caps_are_pinned(self):
        """Read from the rule, not from generate.py, so a page dropped from PAGE_CAPS, or a cap moved, turns this red."""
        self.assertEqual(generate.PAGE_CAPS, {"README.md": 1600, "TRYING.md": 700, "STARTING.md": 1300,
                                              "UPGRADING.md": 900, "HANDOVER.md": 2000})

    def test_each_page_at_its_cap_passes(self):
        self.assertEqual(self.problems(), [])
        self.page("README.md", generate.PAGE_CAPS["README.md"] - 300)
        self.assertEqual(self.problems(), [])

    def test_a_page_one_word_over_its_cap_fails_naming_it(self):
        for name, cap in sorted(generate.PAGE_CAPS.items()):
            with self.subTest(name=name):
                self.page(name, cap + 1)
                self.assertEqual(self.problems(), ["%s: %d words, over its cap of %d (repo.short-pages). Shorten it"
                                                   % (name, cap + 1, cap)])
                self.page(name, cap)

    def test_a_missing_page_fails(self):
        for name in sorted(generate.PAGE_CAPS):
            with self.subTest(name=name):
                os.remove(os.path.join(self.root, name))
                self.assertEqual(self.problems(), ["%s: missing, and repo.short-pages caps its words" % name])
                self.page(name, 5)

    def test_a_page_that_is_not_utf8_fails(self):
        for name in sorted(generate.PAGE_CAPS):
            with self.subTest(name=name):
                self.page(name, 0, b"# Title\n\ncaf\xe9\n")
                with self.assertRaises(registry.RegistryError) as raised:
                    self.problems()
                self.assertIn(name, str(raised.exception))
                self.assertIn("Every file a check reads is UTF-8", str(raised.exception))
                self.page(name, 5)

    def test_in_short_at_60_words_passes_and_at_61_fails(self):
        self.assertEqual(self.problems(changelog(entry("0.17", short=60))), [])
        self.assertEqual(self.problems(changelog(entry("0.17", short=61))),
                         ['CHANGELOG.md:5: "In short" in the entry of 0.17 has 61 words, over the cap of 60 (repo.short-pages)'])

    def test_in_short_is_counted_to_the_first_blank_line(self):
        text = changelog(entry("0.17", short=None, extra="")).replace(
            "\n- ", "\nIn short: %s\n%s\n\n- " % (words(30), words(29)), 1)
        self.assertEqual(self.problems(text),
                         ['CHANGELOG.md:5: "In short" in the entry of 0.17 has 61 words, over the cap of 60 (repo.short-pages)'])

    def test_a_bullet_at_40_words_passes_and_at_41_fails(self):
        self.assertEqual(self.problems(changelog(entry("0.17", bullets=(40, 40)))), [])
        self.assertEqual(self.problems(changelog(entry("0.17", bullets=(40, 41)))),
                         ["CHANGELOG.md:8: a bullet of 41 words in the entry of 0.17, over the cap of 40 (repo.short-pages)"])

    def test_an_entry_from_0_17_with_no_in_short_fails(self):
        for dated in (True, False):
            with self.subTest(dated=dated):
                self.assertEqual(self.problems(changelog(entry("0.17", short=None, dated=dated))),
                                 ['CHANGELOG.md: the entry of 0.17 has no paragraph that starts with "In short:" (repo.short-pages)'])

    def test_a_bullet_wrapped_over_lines_is_counted_whole(self):
        wrapped = changelog(entry("0.17", bullets=())).rstrip("\n") + "\n\n- %s\n  %s\n\n" % (words(20), words(21))
        self.assertEqual(self.problems(wrapped),
                         ["CHANGELOG.md:7: a bullet of 41 words in the entry of 0.17, over the cap of 40 (repo.short-pages)"])
        unindented = wrapped.replace("\n  word", "\nword")
        self.assertEqual(self.problems(unindented),
                         ["CHANGELOG.md:7: a bullet of 41 words in the entry of 0.17, over the cap of 40 (repo.short-pages)"])

    def test_a_bullet_ends_at_the_next_bullet_a_blank_line_a_table_row_or_the_count(self):
        ends = {"next bullet": "- " + words(5), "blank line": "", "table row": "| a | b |",
                "generated count": "<!-- generated:count -->"}
        for name, line in ends.items():
            with self.subTest(end=name):
                text = changelog(entry("0.17", bullets=(30,))).rstrip("\n") + "\n" + line + "\n" + words(30) + "\n"
                self.assertEqual(self.problems(text), [])

    def test_entries_before_0_17_are_not_counted(self):
        old = entry("0.16", short=None, bullets=(184,))
        self.assertEqual(self.problems(changelog(entry("0.17"), old)), [])
        for version in ("0.9", "0.10", "0.16"):
            with self.subTest(version=version):
                self.assertEqual(self.problems(changelog(entry("0.17"), entry(version, short=None, bullets=(184,)))), [])

    def test_versions_are_compared_as_numbers(self):
        for version in ("0.18", "0.170", "1.0", "2.3"):
            with self.subTest(version=version):
                problems = self.problems(changelog(entry(version, bullets=(41,)), entry("0.17")))
                self.assertEqual(problems, ["CHANGELOG.md:7: a bullet of 41 words in the entry of %s, over the cap of 40 "
                                            "(repo.short-pages)" % version])

    def test_a_dated_entry_with_a_table_and_the_count_passes(self):
        table = "| Path | Steps | Seconds |\n|---|---|---|\n| " + " | ".join([words(30)] * 3) + " |\n"
        count = "<!-- generated:count -->\n" + words(90) + "\n<!-- /generated -->\n"
        text = changelog(entry("0.18", bullets=(40, 40), extra="\n" + table + "\n" + count), entry("0.17"))
        self.assertEqual(self.problems(text), [])
        glued = changelog(entry("0.18", bullets=(40,), extra=table + count), entry("0.17"))
        self.assertEqual(self.problems(glued), [])


class ThisRepo(unittest.TestCase):

    def test_the_pages_and_the_changelog_of_this_repo_pass(self):
        self.assertEqual(generate.short_page_problems(ROOT, registry.read(os.path.join(ROOT, "CHANGELOG.md"))), [])

    def test_generate_check_fails_on_a_page_over_its_cap_in_a_copy_of_this_repo(self):
        copy = os.path.join(tempfile.mkdtemp(prefix="ratchet-test-"), "ratchet")
        self.addCleanup(shutil.rmtree, os.path.dirname(copy))
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        path = os.path.join(copy, "HANDOVER.md")
        with open(path, encoding="utf-8") as handle:
            count = len(handle.read().split())
        with open(path, "a", encoding="utf-8") as handle:
            handle.write("\n" + words(generate.PAGE_CAPS["HANDOVER.md"] - count + 1) + "\n")
        result = subprocess.run([sys.executable, "-B", os.path.join(copy, "maintain", "generate.py"), "--check"],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("HANDOVER.md: %d words, over its cap of %d (repo.short-pages)"
                      % (generate.PAGE_CAPS["HANDOVER.md"] + 1, generate.PAGE_CAPS["HANDOVER.md"]), result.stdout)


class AcrossPullRequests(unittest.TestCase):
    """A pull request that lengthens a page past the base's cap and raises the cap in the same commit passes its own
    generate.py --check, and fails the base's, as the job `base` runs it."""

    def setUp(self):
        scratch = os.path.realpath(tempfile.mkdtemp(prefix="ratchet-test-"))
        self.addCleanup(shutil.rmtree, scratch)
        self.repo = os.path.join(scratch, "repo")
        shutil.copytree(ROOT, self.repo, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        self.env = testing.environment(HOME=scratch, LC_ALL="C", PYTHONDONTWRITEBYTECODE="1",
                                       **testing.identity("Ratchet test"))
        self.git("init", "-q", "-b", "main")
        self.git("config", "commit.gpgsign", "false")
        self.base = self.commit("the base")

    def git(self, *args):
        return testing.git(self.repo, *args, env=self.env)

    def commit(self, message):
        return testing.commit(self.repo, message, self.env)

    def edit(self, name, change):
        path = os.path.join(self.repo, name)
        with open(path, encoding="utf-8", newline="") as handle:
            text = handle.read()
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(change(text))

    def test_raising_the_cap_with_the_page_fails_the_base(self):
        cap = generate.PAGE_CAPS["HANDOVER.md"]
        self.git("switch", "-q", "-c", "pr", self.base)
        self.edit("HANDOVER.md", lambda text: text + "\n" + words(cap + 50 - len(text.split())) + "\n")
        old = '"HANDOVER.md": %d}' % cap
        self.edit("maintain/generate.py", lambda text: text.replace(old, '"HANDOVER.md": %d}' % (cap + 100), 1)
                  if old in text else self.fail("the test expects %r in generate.py" % old))
        self.commit("the pull request")
        self.git("switch", "-q", "main")
        self.git("merge", "-q", "--no-ff", "-m", "the merge", "pr")

        own = subprocess.run([sys.executable, "-B", "maintain/generate.py", "--check"], cwd=self.repo, env=self.env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        self.assertEqual(own.returncode, 0, own.stdout)

        outputs = []

        def run(work, command):
            result = subprocess.run([sys.executable, "-B"] + list(command), cwd=work, env=self.env,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
            outputs.append(result.stdout)
            return result.returncode

        with unittest.mock.patch.object(from_base, "run", run), unittest.mock.patch("sys.stdout"):
            problems = from_base.judge(self.repo, self.base, data_commands=(("maintain/generate.py", "--check"),),
                                       code_commands=())
        self.assertIn("the base's `python3 maintain/generate.py --check` failed in the tree of the data, with exit status 1",
                      problems)
        self.assertIn("HANDOVER.md: %d words, over its cap of %d (repo.short-pages)" % (cap + 50, cap), "".join(outputs))


def release_date(root):
    """A date for the release that a test gives the first entry: the date of the newest dated entry in the changelog at
    root, since the dates of the entries must not go back as the versions rise. A fixed date falls behind once a
    release is dated after it (#162)."""
    with open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8") as handle:
        return max(re.findall(r"(?m)^## [0-9]+\.[0-9]+ \(([0-9]{4}-[0-9]{2}-[0-9]{2})\)$", handle.read()))


class TryingVersion(RepoCopy, unittest.TestCase):
    """generate.py --check holds TRYING.md's example map to the version that README.md fetches, the newest version with a
    date in the changelog. Not to ratchet.json, which between releases is the version not yet released (#221). A release
    that moves the command must move the example too, as 0.17 did not."""

    def example(self, version, times=1):
        """Write the example map's version line `times` times, as version, in place of the one line it holds."""
        path = os.path.join(self.copy, "TRYING.md")
        with open(path, encoding="utf-8", newline="") as handle:
            text = handle.read()
        lines = re.findall(r'(?m)^ *"ratchet": "[^"\n]*",$', text)
        self.assertEqual(len(lines), 1, "the test expects one version line in TRYING.md")
        indent = lines[0][:len(lines[0]) - len(lines[0].lstrip(" "))]
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text.replace(lines[0], "\n".join([indent + '"ratchet": "%s",' % version] * times)))

    def message(self, found, fetched):
        return ('TRYING.md: the example map says "ratchet": "%s", and README.md fetches v%s, the newest version with a date '
                "in CHANGELOG.md. Write %s there" % (found, fetched, fetched))

    def test_this_repo_names_the_version_that_readme_fetches(self):
        # Case 1.
        released = generate.changelog_context(ROOT)[1]
        with open(os.path.join(ROOT, "TRYING.md"), encoding="utf-8") as handle:
            self.assertEqual(generate.trying_version_problems(handle.read(), released), [])
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
            self.assertEqual(generate.fetch_problems(handle.read(), released), [])

    def test_the_version_of_ratchet_json_fails_while_it_is_unreleased(self):
        # Case 2, the fault of #221: the example at 0.18, from ratchet.json, while README.md fetches v0.17.
        version, fetched = first_entry(self.copy)
        self.assertNotEqual(version, fetched)
        self.example(version)
        self.assert_check_fails(self.message(version, fetched))

    def test_an_older_version_fails(self):
        # Case 3, the fault of 0.17: the release left the example at the version before.
        version, fetched = first_entry(self.copy)
        with open(os.path.join(self.copy, "CHANGELOG.md"), encoding="utf-8") as handle:
            dated = re.findall(r"(?m)^## ([0-9]+\.[0-9]+) \([0-9]{4}-[0-9]{2}-[0-9]{2}\)$", handle.read())
        older = dated[dated.index(fetched) + 1]
        self.example(older)
        self.assert_check_fails(self.message(older, fetched))

    def test_no_version_line_or_two_fail(self):
        # Case 4. Two lines fail even when both name the right version.
        for times in (0, 2):
            with self.subTest(times=times):
                self.setUp()
                version, fetched = first_entry(self.copy)
                self.example(fetched, times)
                self.assert_check_fails('TRYING.md: the example map must hold one line "ratchet": "<version>", found %d' % times)

    def test_readme_with_no_command_or_two_fails_naming_readme(self):
        # Case 5, and the case of two identical commands from the plan review: fetch_problems refuses them, with no
        # second reader of README.md's tag. The example is held to the changelog, so it is not named.
        version, fetched = first_entry(self.copy)
        for name, other, counts in (("none", None, (0, 0)), ("two different", version, (1, 1)), ("two identical", fetched, (2, 0))):
            with self.subTest(name):
                self.setUp()
                first_entry(self.copy)
                if other is None:
                    self.edit("README.md", "   %s\n" % (FETCH % fetched), "")
                else:
                    self.append("README.md", "\n```sh\n%s\n```\n" % (FETCH % other))
                code, output = run("generate.py", "--check", root=self.copy)
                self.assertEqual(code, 1, output)
                self.assertIn(fetch_problem(fetched, *counts), output)
                self.assertNotIn("TRYING.md", output)

    def test_a_release_that_leaves_the_example_behind_fails_and_moving_it_passes(self):
        # Case 6: the pull request of a release dates the first entry and moves README.md's command, and generate.py
        # --check fails until the example moves with it.
        version, fetched = first_entry(self.copy)
        self.edit("CHANGELOG.md", "## %s (unreleased)\n" % version, "## %s (%s)\n" % (version, release_date(self.copy)))
        self.edit("README.md", "--branch v%s " % fetched, "--branch v%s " % version)
        code, output = run("generate.py", root=self.copy, cwd=self.copy)
        self.assertEqual(code, 1, output)
        self.assertIn(self.message(fetched, version), output)
        code, output = run("generate.py", "--check", root=self.copy)
        self.assertEqual(code, 1, output)
        self.assertIn(self.message(fetched, version), output)
        self.assertIn("FAIL: 0 file(s) out of date, 1 other problem(s)", output)
        self.example(version)
        code, output = run("generate.py", "--check", root=self.copy)
        self.assertEqual(code, 0, output)


if __name__ == "__main__":
    unittest.main()
