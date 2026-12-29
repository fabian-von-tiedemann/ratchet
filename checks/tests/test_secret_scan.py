"""checks/secret_scan.py fails on a key or token of each kind it lists, in every file git tracks, and on nothing else.

    python3 -m unittest discover -s checks/tests -v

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

# The scripts stand one directory up, in checks/ (#378).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # checks/
ROOT = os.path.dirname(HERE)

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


class Repo(unittest.TestCase):
    """A small git repo, and secret_scan.py run on it as a project runs it."""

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

    def scan(self, root=None, env=None, flags=()):
        result = subprocess.run([sys.executable, "-I", SCRIPT] + list(flags) + ([root] if root else []), cwd=self.repo,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, env=env or self.env)
        return result.returncode, result.stdout

    def assertScan(self, status, *lines, root=None, env=None, flags=()):
        code, output = self.scan(root, env, flags)
        self.assertEqual(code, status, output)
        for line in lines:
            self.assertIn(line, output)
        return output

    def assertHistory(self, status, *lines, root=None, env=None):
        return self.assertScan(status, *lines, root=root, env=env, flags=("--history",))


class Scan(Repo):
    """The scan of the tree."""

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


class History(Repo):
    """secret_scan.py --history (#335)."""

    def setUp(self):
        super().setUp()
        self.commit("Start")

    def commit(self, message):
        return testing.commit(self.repo, message, self.env)

    def test_a_value_that_a_later_commit_removed_is_found_in_the_history_and_not_in_the_tree(self):
        each = value(SUBTYPES[0])
        self.write({"src/config.txt": "key = %s\n" % each})
        self.commit("Add")
        blob = self.git("rev-parse", "HEAD:src/config.txt")
        self.git("rm", "-q", "src/config.txt")
        self.commit("Remove")
        output = self.assertHistory(1, "secret_scan: blob %s: github-token, sha256 %s\n" % (blob, sha(each)),
                                    "secret_scan: FAIL: 1 finding(s) and 0 stale entries in")
        self.assertNotIn(each, output)
        self.assertNotIn("config", output)
        self.assertScan(0, "nothing found")

    def test_a_history_with_nothing_in_it_passes_and_says_what_was_read(self):
        # A blob, a commit and a tag, by two refs. A tree is not counted.
        self.git("tag", "-a", "v1", "-m", "One")
        self.assertHistory(0, "secret_scan: 3 blobs, commits and tags of 2 refs and HEAD read, nothing found\n")

    def test_a_value_only_in_a_commit_message_is_found(self):
        each = value(SUBTYPES[0])
        commit = self.commit("Use %s" % each)
        self.assertHistory(1, "secret_scan: commit %s: github-token, sha256 %s\n" % (commit, sha(each)))

    def test_a_value_only_in_the_message_of_an_annotated_tag_is_found(self):
        each = value(SUBTYPES[0])
        self.git("tag", "-a", "v1", "-m", "Use %s" % each)
        self.assertHistory(1, "secret_scan: tag %s: github-token, sha256 %s\n" % (self.git("rev-parse", "v1"), sha(each)),
                           "FAIL: 1 finding(s)")

    def test_a_value_that_only_the_head_of_a_pull_request_reaches_is_found(self):
        each = value(SUBTYPES[0])
        main = self.git("rev-parse", "HEAD")
        self.write({"key.txt": each + "\n"})
        head = self.commit("A pull request")
        blob = self.git("rev-parse", "HEAD:key.txt")
        self.git("reset", "-q", "--hard", main)
        self.assertHistory(0, "nothing found")
        self.git("update-ref", "refs/pull/1/head", head)
        self.assertEqual(self.git("for-each-ref", "--contains", head, "--format=%(refname)"), "refs/pull/1/head")
        self.assertHistory(1, "secret_scan: blob %s: github-token, sha256 %s\n" % (blob, sha(each)))

    def test_a_commit_that_only_a_detached_head_reaches_is_read(self):
        self.git("checkout", "-q", "--detach")
        self.assertHistory(1, "secret_scan: commit %s: github-token" % self.commit("Use %s" % value(SUBTYPES[0])))

    def test_one_object_at_two_paths_and_in_two_commits_is_one_finding(self):
        each = value(SUBTYPES[0])
        self.write({"a.txt": "%s\n%s\n" % (each, each)})
        self.commit("One")
        self.write({"docs/b.txt": "%s\n%s\n" % (each, each)})
        self.commit("Two")
        output = self.assertHistory(1, "FAIL: 1 finding(s)")
        self.assertEqual(output.count(sha(each)), 1)

    def test_an_object_is_read_as_it_is_stored_not_as_a_replacement_shows_it(self):
        self.write({"a.txt": value(SUBTYPES[0]) + "\n", "b.txt": "nothing\n"})
        self.commit("Both")
        blob = self.git("rev-parse", "HEAD:a.txt")
        self.git("replace", blob, self.git("rev-parse", "HEAD:b.txt"))
        self.assertHistory(1, "secret_scan: blob %s: github-token" % blob)

    def test_a_commit_that_a_graft_hides_is_read(self):
        each = value(SUBTYPES[0])
        self.write({"key.txt": each + "\n"})
        self.commit("Add")
        blob = self.git("rev-parse", "HEAD:key.txt")
        self.git("rm", "-q", "key.txt")
        head = self.commit("Remove")
        os.makedirs(os.path.join(self.repo, ".git", "info"), exist_ok=True)
        with open(os.path.join(self.repo, ".git", "info", "grafts"), "w") as handle:
            handle.write(head + "\n")
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "1")
        self.assertHistory(1, "secret_scan: blob %s: github-token" % blob)

    def test_a_shallow_clone_and_a_repo_with_no_commit_cannot_run(self):
        self.commit("Two")
        shallow, empty = os.path.join(self.scratch, "shallow"), os.path.join(self.scratch, "empty")
        self.git("clone", "-q", "--depth", "1", "file://" + self.repo, shallow, directory=self.scratch)
        self.assertHistory(2, "secret_scan: cannot run: the clone is shallow", root=shallow)
        os.mkdir(empty)
        self.git("init", "-q", directory=empty)
        self.assertHistory(2, "secret_scan: cannot run: no ref reaches an object", root=empty)

    def test_a_missing_object_cannot_run(self):
        self.write({"gone.txt": "gone\n"})
        self.commit("Add")
        blob = self.git("rev-parse", "HEAD:gone.txt")
        os.remove(os.path.join(self.repo, ".git", "objects", blob[:2], blob[2:]))
        self.assertHistory(2, "secret_scan: cannot run: git rev-list failed")

    def test_an_object_that_a_partial_clone_lacks_is_not_fetched_and_cannot_run(self):
        self.git("config", "uploadpack.allowFilter", "true")
        partial = os.path.join(self.scratch, "partial")
        self.git("clone", "-q", "--no-checkout", "--filter=blob:none", "file://" + self.repo, partial, directory=self.scratch)
        self.assertHistory(2, "secret_scan: cannot run: git ", root=partial)

    def with_git(self, command, body):
        """The environment in which git is a script that runs body when command is among its arguments, and git otherwise."""
        directory = tempfile.mkdtemp(dir=self.scratch)
        path = os.path.join(directory, "git")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("#!%s\nimport subprocess, sys\nargs = [%r] + sys.argv[1:]\nif %r in args:\n    %s\n"
                         "sys.exit(subprocess.run(args).returncode)\n" % (sys.executable, shutil.which("git"), command, body))
        os.chmod(path, 0o755)
        return dict(self.env, PATH=directory + os.pathsep + self.env["PATH"])

    def test_a_git_process_that_fails_or_an_answer_cut_short_cannot_run(self):
        out = "sys.stdout.buffer.write(%s); sys.stdout.flush(); sys.exit(0)"
        first = "sys.stdin.buffer.readline().strip()"
        fails = "sys.exit(subprocess.run(args).returncode or 3)"
        # Every object asked for is answered with an empty one of another id.
        other = ("[(sys.stdout.buffer.write(b'0' * 40 + b' blob 0\\n\\n'), sys.stdout.flush()) for each in sys.stdin.buffer]; "
                 "sys.exit(0)")
        cases = (
            ("rev-list", fails, "git rev-list failed"),
            ("rev-list", out % "b'warning: something\\n'", "git rev-list gave a line that does not start with the id"),
            ("for-each-ref", fails, "git for-each-ref failed"),
            ("cat-file", fails, "git cat-file failed"),
            ("cat-file", "sys.exit(0)", "git cat-file "),
            ("cat-file", out % (first + " + b' missing\\n'"), "git cat-file did not give object"),
            ("cat-file", other, "git cat-file did not give object"),
            ("cat-file", out % (first + " + b' blob 500\\nshort'"), "git cat-file gave only a part of object"),
        )
        self.assertHistory(0, "nothing found", env=self.with_git("nothing", "pass"))
        for command, body, message in cases:
            with self.subTest(command=command, message=message):
                output = self.assertHistory(2, "secret_scan: cannot run: " + message, env=self.with_git(command, body))
                self.assertEqual(output.count("\n"), 1, output)

    def lists(self, allow=(), history=()):
        self.allow(None, raw=json.dumps({"allow": list(allow), "history": list(history)}))
        self.commit("Allow")

    def test_an_entry_of_either_list_lets_its_value_through_in_the_history(self):
        first, second = value(SUBTYPES[0], seed=1), value(SUBTYPES[0], seed=2)
        self.write({"old/a.txt": first + "\n", "b.txt": second + "\n"})
        self.commit("Add")
        self.git("rm", "-q", "b.txt")
        self.git("mv", "old", "new")
        entry = {"file": "new/a.txt", "kind": "github-token", "sha256": sha(first), "reason": "A revoked token"}
        # The value of allow stands in the history under another path too, and in another object.
        self.git("rm", "-q", "--cached", "new/a.txt")
        self.write({"new/a.txt": "Longer now: %s\n" % first})
        self.lists([entry])
        output = self.assertHistory(1, "sha256 %s\n" % sha(second), "FAIL: 1 finding(s) and 0 stale entries")
        self.assertNotIn(sha(first), output)
        self.lists([entry], [{"kind": "github-token", "sha256": sha(second), "reason": "Removed and revoked"}])
        self.assertHistory(0, "nothing found, 2 allowed by .secret-scan-allow.json")
        self.assertScan(0, "nothing found, 1 allowed by .secret-scan-allow.json")

    def test_an_entry_of_history_matches_one_kind_and_does_not_let_a_value_of_the_tree_through(self):
        each = value(SUBTYPES[0])
        self.write({"a.txt": each + "\n"})
        self.lists(history=[{"kind": "github-token", "sha256": sha(each), "reason": "Removed, it says"}])
        self.assertHistory(0, "1 allowed")
        self.assertScan(1, "secret_scan: a.txt:1: github-token", "1 finding(s) and 0 stale entries")
        self.lists(history=[{"kind": "openai-key", "sha256": sha(each), "reason": "Wrong kind"}])
        self.assertHistory(1, "1 finding(s) and 1 stale entry in")

    def test_an_entry_that_matches_nothing_fails_only_the_scan_that_uses_it(self):
        self.lists(history=[{"kind": "github-token", "sha256": "a" * 64, "reason": "Never there"}])
        self.assertHistory(1, "secret_scan: .secret-scan-allow.json: the history entry for github-token, sha256 %s, matches nothing "
                           "in the history. Remove it" % ("a" * 64), "0 finding(s) and 1 stale entry in")
        self.assertScan(0, "nothing found")
        self.lists([{"file": "README.md", "kind": "github-token", "sha256": "a" * 64, "reason": "Never there"}])
        self.assertHistory(0, "nothing found")
        self.assertScan(1, "0 finding(s) and 1 stale entry in")

    def test_a_malformed_list_cannot_run_in_either_mode(self):
        good = {"kind": "github-token", "sha256": "a" * 64, "reason": "Removed and revoked"}
        cases = {
            "an unknown field": {"allow": [], "history": [dict(good, file="README.md")]},
            "a missing field": {"allow": [], "history": [{"kind": "github-token", "sha256": "a" * 64}]},
            "an entry twice": {"allow": [], "history": [good, dict(good, reason="Again")]},
            "an unknown kind": {"allow": [], "history": [dict(good, kind="password")]},
            "a sha256 too short": {"allow": [], "history": [dict(good, sha256="a" * 63)]},
            "an empty reason": {"allow": [], "history": [dict(good, reason="")]},
            "a field not text": {"allow": [], "history": [dict(good, sha256=1)]},
            "history not a list": {"allow": [], "history": good},
            "no allow": {"history": [good]},
            "a malformed entry of allow": {"allow": [good], "history": []},
        }
        for name, data in cases.items():
            with self.subTest(case=name):
                self.allow(None, raw=json.dumps(data))
                self.assertScan(2, "secret_scan: cannot run: .secret-scan-allow.json")
                self.assertHistory(2, "secret_scan: cannot run: .secret-scan-allow.json")


class Names(Repo):
    """How a path is printed: a name can hold a value, and a line that a runner reads as a command (#335)."""

    def test_a_path_that_may_not_be_printed_is_named_by_its_sha256_in_every_mode(self):
        each, other = value(SUBTYPES[0], seed=1), value(SUBTYPES[0], seed=2)
        for name in (each, "docs/%s.txt" % each, "a\n::error::text", "a ##[error]text", "a\rb", "caf\u00e9.txt", "a\tb", "\x1b[1m"):
            with self.subTest(name=ascii(name)):
                self.setUp()
                self.write({name: other + "\n"})
                tree = self.assertScan(1, "secret_scan: the path with sha256 %s:1: github-token, sha256 %s\n" % (sha(name), sha(other)))
                self.git("commit", "-q", "-m", "Add")
                history = self.assertHistory(1, "secret_scan: blob ")
                os.remove(os.path.join(self.repo, *name.split("/")))
                gone = self.assertScan(2, "secret_scan: cannot run: the path with sha256 %s is tracked" % sha(name))
                for output in (tree, history, gone):
                    for text in (name, each, "::", "##["):
                        self.assertNotIn(text, output)
                    for line in output.splitlines():
                        self.assertTrue(line.startswith("secret_scan: "), line)

    def test_no_error_quotes_the_allow_list_or_its_path(self):
        each = value(SUBTYPES[0])
        root = os.path.join(self.scratch, each)
        os.mkdir(root)
        self.git("init", "-q", directory=root)
        path = os.path.join(root, ".secret-scan-allow.json")
        entry = {"file": "README.md", "kind": "github-token", "sha256": "a" * 64, "reason": "Gone since"}
        for text in (each, "##[error]x", "\n::error::x"):
            # A key between two colons is refused as the name of a picture, and a | is refused anywhere.
            reason = ":%s:" % text if text == each else text + "|"
            for name, data in {
                "a field twice": '{"allow": [], %s: 1, %s: 2}' % ((json.dumps(text),) * 2),
                "a field it does not know": json.dumps({"allow": [], text: 1}),
                "an entry's field it does not know": json.dumps({"allow": [dict(entry, **{text: "x"})]}),
                "a reason": json.dumps({"allow": [dict(entry, reason=reason)]}),
                "a file": json.dumps({"allow": [dict(entry, file="../" + text)]}),
                "a kind": json.dumps({"allow": [dict(entry, kind=text)]}),
                "a sha256": json.dumps({"allow": [dict(entry, sha256=text)]}),
                "a history reason": json.dumps({"allow": [], "history": [{"kind": "github-token", "sha256": "a" * 64,
                                                                           "reason": reason}]}),
                "not JSON": text,
                "a link to nothing": None,
            }.items():
                with self.subTest(case=name, text=ascii(text)):
                    if os.path.lexists(path):
                        os.remove(path)
                    if data is None:
                        os.symlink(os.path.join(root, "none"), path)
                    else:
                        with open(path, "w", encoding="utf-8") as handle:
                            handle.write(data)
                    for flags in ((), ("--history",)):
                        output = self.assertScan(2, "secret_scan: cannot run: .secret-scan-allow.json", root=root, flags=flags)
                        for hidden in (each, "##[", "::"):
                            self.assertNotIn(hidden, output)
                        self.assertEqual(output.count("\n"), 1, output)

    def test_a_path_in_printable_ascii_is_printed_as_it_stands(self):
        self.write({"docs/a b (1) [x]#.txt": value(SUBTYPES[0]) + "\n"})
        self.assertScan(1, "secret_scan: docs/a b (1) [x]#.txt:1: github-token")

    def test_the_file_of_a_stale_entry_and_the_root_follow_the_same_rule(self):
        each = value(SUBTYPES[0])
        self.allow([{"file": "docs/" + each, "kind": "github-token", "sha256": "a" * 64, "reason": "Gone since"}])
        self.assertNotIn(each, self.assertScan(1, "the entry for the path with sha256 %s, github-token" % sha("docs/" + each)))
        root = os.path.join(self.scratch, each)
        self.assertNotIn(each, self.assertScan(2, "cannot run: the path with sha256 %s is not a directory" % sha(root), root=root))
        os.mkdir(root)
        self.assertNotIn(each, self.assertScan(2, "is not in a git work tree", root=root))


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
