"""checks/secret_scan.py fails on a key or token of each kind it lists, in every file git tracks, and on nothing else.

    python3 -m unittest discover -s checks -v

Every value of a kind is built when the test runs, from a prefix and a body made by a loop, never written here as it
would stand, so the scan of this repo does not find its own tests (#67). The cases that need git make a small repo of
their own in a scratch directory. The last case scans this repo's own tree, as the job `own` runs it. Standard library
only.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import secret_scan  # noqa: E402
import testing  # noqa: E402

SCRIPT = os.path.join(HERE, "secret_scan.py")
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
DIGITS = "0123456789"
ALNUM = LETTERS + DIGITS
UPPER = LETTERS[:26] + DIGITS
WIDE = ALNUM + "_-"
DASHED = ALNUM + "-"


def body(length, alphabet, seed=0):
    """length characters from alphabet, in a fixed order that seed shifts. Different seeds give different values."""
    return "".join(alphabet[(index * 7 + seed) % len(alphabet)] for index in range(length))


# (the subtype, its kind, its prefix, the fixed parts before the last, the shortest and longest length of the last part,
# the alphabet of the last part). Each subtype that secret_scan.py lists is here.
SUBTYPES = (
    ("ghp_", "github-token", "gh" + "p_", (), 36, 36, ALNUM),
    ("gho_", "github-token", "gh" + "o_", (), 36, 36, ALNUM),
    ("ghu_", "github-token", "gh" + "u_", (), 36, 36, ALNUM),
    ("ghs_", "github-token", "gh" + "s_", (), 36, 1000, ALNUM + "._-"),
    ("ghr_", "github-token", "gh" + "r_", (), 36, 36, ALNUM),
    ("github_pat_", "github-token", "github" + "_pat_", ((22, ALNUM), "_"), 59, 59, ALNUM),
    ("AKIA", "aws-access-key-id", "AK" + "IA", (), 16, 16, UPPER),
    ("ASIA", "aws-access-key-id", "AS" + "IA", (), 16, 16, UPPER),
    ("xoxa-", "slack-token", "xo" + "xa-", (), 18, 255, DASHED),
    ("xoxb-", "slack-token", "xo" + "xb-", (), 18, 255, DASHED),
    ("xoxp-", "slack-token", "xo" + "xp-", (), 18, 255, DASHED),
    ("xoxr-", "slack-token", "xo" + "xr-", (), 18, 255, DASHED),
    ("sk-ant-", "anthropic-key", "sk" + "-ant-", (), 80, 200, WIDE),
    ("sk-proj-", "openai-key", "sk" + "-proj-", (), 40, 200, WIDE),
    ("sk-", "openai-key", "sk" + "-", (), 48, 48, ALNUM),
    ("AIza", "google-api-key", "AI" + "za", (), 35, 35, WIDE),
    ("sk_live_", "stripe-live-key", "sk" + "_live_", (), 24, 255, ALNUM),
    ("rk_live_", "stripe-live-key", "rk" + "_live_", (), 24, 255, ALNUM),
)
DASHES = "-" * 5
# The words between BEGIN and PRIVATE KEY in each form of header the scan knows.
KEY_HEADERS = ("RSA ", "EC ", "DSA ", "OPENSSH ", "ENCRYPTED ", "", "PGP ")


def value(subtype, length=None, seed=0):
    """A value of subtype, with its last part of length characters, its shortest by default."""
    _, _, prefix, fixed, shortest, _, alphabet = subtype
    text = prefix
    for part in fixed:
        text += part if isinstance(part, str) else body(part[0], part[1], seed)
    return text + body(shortest if length is None else length, alphabet, seed + 3)


def private_key(words, seed=0):
    """A private key block with the words of its header, and a body built from seed."""
    block = "BLOCK" if words == "PGP " else ""
    head = "%sBEGIN %sPRIVATE KEY%s%s" % (DASHES, words, " " + block if block else "", DASHES)
    tail = "%sEND %sPRIVATE KEY%s%s" % (DASHES, words, " " + block if block else "", DASHES)
    return "%s\n%s\n%s\n%s\n" % (head, body(64, ALNUM + "+/", seed), body(20, ALNUM, seed + 1), tail)


def kinds(text):
    """[(kind, value as text)] that secret_scan finds in text."""
    return [(kind, found.decode("utf-8")) for _, kind, found in secret_scan.found(text.encode("utf-8"))]


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class Kinds(unittest.TestCase):
    """Each subtype, its lengths and its boundaries, read by secret_scan.found."""

    def test_each_subtype_is_found_at_its_shortest_and_longest_length(self):
        for subtype in SUBTYPES:
            for length in sorted({subtype[4], subtype[5]}):
                with self.subTest(subtype=subtype[0], length=length):
                    each = value(subtype, length)
                    self.assertEqual(kinds("key = %s\n" % each), [(subtype[1], each)])

    def test_one_character_too_short_or_too_long_is_not_found(self):
        for subtype in SUBTYPES:
            for length in (subtype[4] - 1, subtype[5] + 1):
                with self.subTest(subtype=subtype[0], length=length):
                    self.assertEqual(kinds("key = %s\n" % value(subtype, length)), [])

    def test_a_fixed_part_one_character_short_is_not_found(self):
        subtype = next(each for each in SUBTYPES if each[0] == "github_pat_")
        whole = value(subtype)
        self.assertEqual(kinds(whole), [("github-token", whole)])
        self.assertEqual(kinds(whole[:len(subtype[2]) + 21] + whole[len(subtype[2]) + 22:] + "x"), [])

    def test_a_letter_or_digit_right_before_or_after_is_not_found(self):
        # At its longest length, so that a character after it cannot be read as a longer value of the same kind.
        for subtype in SUBTYPES:
            each = value(subtype, subtype[5])
            for text in ("a" + each, "7" + each, each + "a", each + "7"):
                with self.subTest(subtype=subtype[0], text=text[:1] + "..." + text[-1:]):
                    self.assertEqual(kinds(text), [])

    def test_a_character_outside_the_alphabet_is_a_boundary(self):
        for subtype in SUBTYPES:
            each = value(subtype, subtype[5])
            for text in ('"%s"' % each, "=%s;" % each, "\0%s\0" % each, "_%s " % each, "%s\n" % each):
                with self.subTest(subtype=subtype[0], text=repr(text[:1] + text[-1:])):
                    self.assertEqual(kinds(text), [(subtype[1], each)])

    def test_an_underscore_or_dash_after_a_subtype_whose_alphabet_lacks_it_is_a_boundary(self):
        # A value in Markdown or a name is often followed by _ or -, and a kind without them in its alphabet still counts.
        for subtype in SUBTYPES:
            each = value(subtype, subtype[5])
            for mark in "_-":
                if mark in subtype[6]:
                    continue
                with self.subTest(subtype=subtype[0], mark=mark):
                    self.assertEqual(kinds(each + mark), [(subtype[1], each)])

    def test_a_github_installation_token_in_its_jwt_form_is_found_whole(self):
        # Since October 2026 GitHub mints these as ghs_, the app's id, _ and a JWT of three parts joined by dots.
        jwt = ".".join(("ey" + "J" + body(140, ALNUM, 1), body(200, ALNUM, 2), body(160, WIDE, 3)))
        for each in ("gh" + "s_" + "123456_" + jwt, "gh" + "s_" + jwt):
            with self.subTest(length=len(each)):
                self.assertEqual(kinds('token = "%s"\n' % each), [("github-token", each)])

    def test_a_legacy_openai_key_inside_a_longer_key_is_part_of_that_key(self):
        legacy = next(each for each in SUBTYPES if each[0] == "sk-")
        inner = value(legacy)
        for prefix in ("sk-proj-", "sk-ant-"):
            outer = next(each for each in SUBTYPES if each[0] == prefix)
            whole = outer[2] + body(10, ALNUM, 1) + "-" + inner + "_" + body(outer[4], ALNUM, 2)
            with self.subTest(prefix=prefix):
                self.assertEqual(kinds("key = %s\n" % whole), [(outer[1], whole)])
        # Standing on its own, followed by _ or -, it is still found.
        self.assertEqual(kinds("key = %s_\n" % inner), [("openai-key", inner)])

    def test_a_character_outside_the_alphabet_ends_the_value_and_one_inside_does_not(self):
        github = value(SUBTYPES[0])
        self.assertEqual(kinds(github[:-1] + "-" + github[-1]), [])
        stripe = value(SUBTYPES[-1], 30)
        self.assertEqual(kinds(stripe + "-tail"), [("stripe-live-key", stripe)])
        self.assertEqual(kinds(stripe + "tail"), [("stripe-live-key", stripe + "tail")])

    def test_a_lowercase_letter_is_not_in_an_aws_key_id(self):
        aws = value(SUBTYPES[6])
        self.assertEqual(kinds(aws[:-1] + "q"), [])

    def test_each_form_of_private_key_is_found_with_its_whole_block(self):
        for words in KEY_HEADERS:
            with self.subTest(words=words):
                block = private_key(words)
                text = "before\n" + block + "after\n"
                self.assertEqual(kinds(text), [("private-key", block.rstrip("\n"))])

    def test_a_private_key_without_its_end_runs_to_the_end_of_the_file(self):
        block = private_key("RSA ")
        cut_short = block[:block.index(DASHES + "END")]
        self.assertEqual(kinds(cut_short), [("private-key", cut_short)])

    def test_two_keys_with_the_same_header_differ_in_value(self):
        first, second = private_key("RSA ", 1), private_key("RSA ", 2)
        found = kinds(first + second)
        self.assertEqual([kind for kind, _ in found], ["private-key", "private-key"])
        self.assertNotEqual(sha(found[0][1]), sha(found[1][1]))

    def test_a_public_key_a_certificate_or_words_in_prose_are_not_found(self):
        for text in ("%sBEGIN PUBLIC KEY%s" % (DASHES, DASHES), "%sBEGIN CERTIFICATE%s" % (DASHES, DASHES),
                     "%sBEGIN rsa private key%s" % (DASHES, DASHES), "a private key block, from BEGIN to END",
                     "the prefixes " + ", ".join(subtype[2] for subtype in SUBTYPES)):
            with self.subTest(text=text):
                self.assertEqual(kinds(text), [])

    def test_every_kind_is_tested(self):
        self.assertEqual(sorted(set(subtype[1] for subtype in SUBTYPES) | {"private-key"}), sorted(secret_scan.NAMES))


def environment(home):
    return testing.environment(drop="GIT_", HOME=home, LC_ALL="C", PYTHONDONTWRITEBYTECODE="1",
                               **testing.identity("Ratchet test"))


class Scan(unittest.TestCase):
    """secret_scan.py run as a project runs it, on a small git repo."""

    def setUp(self):
        self.scratch = os.path.realpath(tempfile.mkdtemp(prefix="ratchet-test-"))
        self.addCleanup(shutil.rmtree, self.scratch)
        self.env = environment(self.scratch)
        self.repo = os.path.join(self.scratch, "repo")
        os.makedirs(self.repo)
        self.git("init", "-q")
        self.write({"README.md": "A project.\n"})

    def git(self, *args, directory=None):
        return testing.git(directory or self.repo, *args, env=self.env)

    def write(self, files, add=True):
        for path, data in files.items():
            full = os.path.join(self.repo, *path.split("/"))
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "wb") as handle:
                handle.write(data if isinstance(data, bytes) else data.encode("utf-8"))
            if add:
                self.git("add", "--", path)

    def allow(self, entries, raw=None):
        self.write({secret_scan.ALLOW: raw if raw is not None else json.dumps({"allow": entries})})

    def scan(self, root=None, env=None):
        result = subprocess.run([sys.executable, "-I", SCRIPT] + ([root] if root else []), cwd=self.repo,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, env=env or self.env)
        return result.returncode, result.stdout

    def assertScan(self, status, *lines, root=None, env=None):
        code, output = self.scan(root, env)
        self.assertEqual(code, status, output)
        for line in lines:
            self.assertIn(line, output)
        return output

    def test_each_subtype_fails_naming_the_file_the_line_and_the_kind_never_the_value(self):
        values = {}
        for number, subtype in enumerate(SUBTYPES):
            values["src/%02d.txt" % number] = (subtype, value(subtype, seed=number))
            self.write({"src/%02d.txt" % number: "first line\nsecond line, then key = %s\n" % values["src/%02d.txt" % number][1]})
        for words in KEY_HEADERS:
            self.write({"keys/%s.pem" % (words.strip() or "PLAIN"): "a key\n" + private_key(words)})
        output = self.assertScan(1, "secret_scan: FAIL: %d finding(s) and 0 stale entries" % (len(SUBTYPES) + len(KEY_HEADERS)))
        for path, (subtype, each) in values.items():
            self.assertIn("secret_scan: %s:2: %s, sha256 %s\n" % (path, subtype[1], sha(each)), output)
            self.assertNotIn(each, output)
            self.assertNotIn(each[len(subtype[2]):], output)
        for words in KEY_HEADERS:
            self.assertIn("secret_scan: keys/%s.pem:2: private-key, sha256 %s\n" % (words.strip() or "PLAIN",
                                                                                    sha(private_key(words).rstrip("\n"))), output)

    def test_nothing_found_passes(self):
        self.assertScan(0, "secret_scan: 1 tracked files read, nothing found\n")

    def test_a_value_on_the_allow_list_passes_only_in_its_file_and_for_its_kind(self):
        each = value(SUBTYPES[0])
        self.write({"docs/guide.md": "token: %s\n" % each, "docs/other.md": "token: %s\n" % each})
        self.allow([{"file": "docs/guide.md", "kind": "github-token", "sha256": sha(each), "reason": "A revoked token, shown in the guide"}])
        output = self.assertScan(1, "secret_scan: docs/other.md:1: github-token, sha256 %s" % sha(each),
                                 "1 finding(s) and 0 stale entries")
        self.assertNotIn("docs/guide.md:1", output)
        self.write({"docs/other.md": "nothing here\n"})
        self.assertScan(0, "nothing found, 1 allowed by .secret-scan-allow.json")

    def test_an_entry_matches_one_value_not_every_value_of_its_kind_in_the_file(self):
        first, second = value(SUBTYPES[0], seed=1), value(SUBTYPES[0], seed=2)
        self.write({"docs/guide.md": "%s\n%s\n" % (first, second)})
        self.allow([{"file": "docs/guide.md", "kind": "github-token", "sha256": sha(first), "reason": "A revoked token"}])
        output = self.assertScan(1, "secret_scan: docs/guide.md:2: github-token, sha256 %s" % sha(second))
        self.assertNotIn("docs/guide.md:1:", output)

    def test_an_entry_for_another_kind_with_the_same_sha256_does_not_pass(self):
        each = value(SUBTYPES[0])
        self.write({"docs/guide.md": each + "\n"})
        self.allow([{"file": "docs/guide.md", "kind": "openai-key", "sha256": sha(each), "reason": "Wrong kind"}])
        self.assertScan(1, "docs/guide.md:1: github-token", "the entry for docs/guide.md, openai-key")

    def test_an_entry_that_matches_nothing_fails(self):
        self.allow([{"file": "README.md", "kind": "github-token", "sha256": "a" * 64, "reason": "Gone since"}])
        self.assertScan(1, "secret_scan: .secret-scan-allow.json: the entry for README.md, github-token, sha256 %s, matches "
                        "nothing in the tree. Remove it" % ("a" * 64), "0 finding(s) and 1 stale entry in")

    def test_an_empty_allow_list_passes_and_an_absent_one_is_empty(self):
        self.allow([])
        self.assertScan(0, "nothing found")
        self.git("rm", "-q", "-f", secret_scan.ALLOW)
        self.assertFalse(os.path.lexists(os.path.join(self.repo, secret_scan.ALLOW)))
        self.assertScan(0, "1 tracked files read, nothing found")

    def test_a_malformed_allow_list_cannot_run(self):
        good = {"file": "README.md", "kind": "github-token", "sha256": "a" * 64, "reason": "A revoked token"}
        cases = {
            "an unknown field": json.dumps({"allow": [dict(good, note="x")]}),
            "a missing field": json.dumps({"allow": [{key: good[key] for key in ("file", "kind", "sha256")}]}),
            "a field twice": '{"allow": [{"file": "README.md", "file": "README.md", "kind": "github-token", "sha256": "%s", '
                             '"reason": "x"}]}' % ("a" * 64),
            "a field twice at the top": '{"allow": [], "allow": []}',
            "another field at the top": json.dumps({"allow": [], "deny": []}),
            "a list at the top": json.dumps([good]),
            "allow not a list": json.dumps({"allow": good}),
            "an entry not an object": json.dumps({"allow": ["README.md"]}),
            "a field not text": json.dumps({"allow": [dict(good, sha256=1)]}),
            "an unknown kind": json.dumps({"allow": [dict(good, kind="password")]}),
            "a sha256 in capitals": json.dumps({"allow": [dict(good, sha256="A" * 64)]}),
            "a sha256 too short": json.dumps({"allow": [dict(good, sha256="a" * 63)]}),
            "an absolute file": json.dumps({"allow": [dict(good, file="/README.md")]}),
            "a file with ..": json.dumps({"allow": [dict(good, file="docs/../README.md")]}),
            "a file with .": json.dumps({"allow": [dict(good, file="./README.md")]}),
            "a file with a backslash": json.dumps({"allow": [dict(good, file="docs\\guide.md")]}),
            "an empty reason": json.dumps({"allow": [dict(good, reason="")]}),
            "a reason of two lines": json.dumps({"allow": [dict(good, reason="one\ntwo")]}),
            "a reason with no word": json.dumps({"allow": [dict(good, reason="--")]}),
            "an entry twice": json.dumps({"allow": [good, dict(good, reason="Again")]}),
            "not JSON": "allow: []",
            "NaN": '{"allow": [NaN]}',
        }
        for name, raw in cases.items():
            with self.subTest(case=name):
                self.allow(None, raw=raw)
                self.assertScan(2, "secret_scan: cannot run: .secret-scan-allow.json")
        with self.subTest(case="not UTF-8"):
            self.allow(None, raw=b'{"allow": [], "x": "\xff"}')
            self.assertScan(2, "secret_scan: cannot run: .secret-scan-allow.json: not a valid data file: it is not valid UTF-8")
        with self.subTest(case="a folder in its place"):
            self.git("rm", "-q", "--cached", secret_scan.ALLOW)
            os.remove(os.path.join(self.repo, secret_scan.ALLOW))
            os.mkdir(os.path.join(self.repo, secret_scan.ALLOW))
            self.assertScan(2, "secret_scan: cannot run: .secret-scan-allow.json: not a valid data file")

    def test_a_file_git_does_not_track_is_not_read(self):
        self.write({"notes.txt": value(SUBTYPES[0]) + "\n"}, add=False)
        self.assertScan(0, "1 tracked files read, nothing found")
        self.git("add", "notes.txt")
        self.assertScan(1, "notes.txt:1: github-token")

    def test_a_file_git_ignores_and_tracks_is_read(self):
        self.write({".gitignore": "*.log\n"})
        self.write({"run.log": value(SUBTYPES[6]) + "\n"}, add=False)
        self.assertScan(0, "nothing found")
        self.git("add", "-f", "run.log")
        self.assertScan(1, "run.log:1: aws-access-key-id")

    def test_a_binary_file_is_read_as_bytes(self):
        each = value(SUBTYPES[-1], 40)
        self.write({"data.bin": b"\x00\xff\xfe\x89PNG\r\n\x1a\n\x00" + each.encode("ascii") + b"\x00\xc3\x28\n"})
        self.assertScan(1, "data.bin:3: stripe-live-key")

    def test_a_tracked_link_is_not_followed(self):
        outside = os.path.join(self.scratch, "outside.txt")
        with open(outside, "w", encoding="utf-8") as handle:
            handle.write(value(SUBTYPES[0]) + "\n")
        os.symlink(outside, os.path.join(self.repo, "link.txt"))
        self.git("add", "link.txt")
        self.assertScan(0, "2 tracked files read, nothing found")

    def test_a_tracked_file_missing_from_the_work_tree_cannot_run(self):
        self.write({"gone.txt": "x\n"})
        os.remove(os.path.join(self.repo, "gone.txt"))
        self.assertScan(2, "secret_scan: cannot run: gone.txt is tracked and cannot be read")

    def test_not_a_git_work_tree_cannot_run(self):
        plain = os.path.join(self.scratch, "plain")
        os.mkdir(plain)
        self.assertScan(2, "secret_scan: cannot run: %s is not in a git work tree" % plain, root=plain)
        self.assertScan(2, "secret_scan: cannot run: %s is not a directory" % os.path.join(plain, "none"),
                        root=os.path.join(plain, "none"))

    def test_a_folder_below_the_top_cannot_run(self):
        self.write({"docs/guide.md": "x\n"})
        self.assertScan(2, "is not the top of its git work tree", root=os.path.join(self.repo, "docs"))

    def test_the_root_given_is_read_not_the_repo_git_variables_name(self):
        # A hook sets GIT_DIR. The scan reads the root it is given, and git there, not the repository the variable names.
        other = os.path.join(self.scratch, "other")
        os.mkdir(other)
        self.git("init", "-q", directory=other)
        self.write({"key.txt": value(SUBTYPES[0]) + "\n"})
        env = dict(self.env, GIT_DIR=os.path.join(other, ".git"), GIT_WORK_TREE=other)
        self.assertScan(1, "key.txt:1: github-token", root=self.repo, env=env)

    def test_the_default_root_is_the_current_directory(self):
        self.write({"key.txt": value(SUBTYPES[0]) + "\n"})
        self.assertScan(1, "key.txt:1: github-token")


class ThisRepo(unittest.TestCase):
    def test_this_repo_passes(self):
        # The scan of the tree this suite runs in: in the job own, the pull request's checkout; in the job base, the tree
        # of the code, which holds the pull request's code of the checks.
        result = subprocess.run([sys.executable, "-I", SCRIPT, ROOT], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                universal_newlines=True, env=testing.environment())
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("tracked files read, nothing found", result.stdout)


if __name__ == "__main__":
    unittest.main()
