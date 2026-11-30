#!/usr/bin/env python3
"""A secret scan for ratchet.no-secrets: keys and tokens of a fixed list of kinds, in every file that git tracks.

    python3 checks/secret_scan.py [ROOT]

ROOT is the top of a git work tree, the current directory by default. The scan reads, as bytes, every file that git
tracks there, as it stands in the work tree, and fails on each value of one of the kinds below. It names the file, the
line, the kind and the sha256 of the value, never the value itself:

    github-token        ghp_, gho_, ghu_ or ghr_ and 36 letters or digits; ghs_ and 36 to 1000 letters, digits,
                        ., _ or -; github_pat_, 22 letters or digits, _ and 59 letters or digits
    aws-access-key-id   AKIA or ASIA and 16 capital letters or digits
    slack-token         xoxa-, xoxb-, xoxp- or xoxr- and 18 to 255 letters, digits or -
    anthropic-key       sk-ant- and 80 to 200 letters, digits, _ or -
    openai-key          sk-proj- and 40 to 200 letters, digits, _ or -; sk- and 48 letters or digits
    google-api-key      AIza and 35 letters, digits, _ or -
    stripe-live-key     sk_live_ or rk_live_ and 24 to 255 letters or digits
    private-key         a line BEGIN ... PRIVATE KEY between five dashes, as PEM and OpenSSH write it, or BEGIN PGP
                        PRIVATE KEY BLOCK; the value is the block up to its END line, or to the end of the file

A token counts only when no ASCII letter or digit stands right before it, and no character of its own alphabet right
after it. So a value one character too long, or glued to a word, is not that kind.

An exception is an entry in .secret-scan-allow.json at ROOT, read strictly. It names the file, the kind, the sha256 of
the value, and the reason. A finding passes only when an entry names its file, kind and sha256. An entry that matches
nothing fails, so the list cannot rot. With no such file the list is empty:

    {"allow": [{"file": "docs/example.md", "kind": "github-token", "sha256": "<64 hex digits>", "reason": "A revoked token, shown in the guide"}]}

Exit 0: nothing found. Exit 1: each finding and each stale entry is named. Exit 2: it cannot run: ROOT is not the top of
a git work tree, the allow list is unreadable or malformed, or a tracked file cannot be read.

It does not find a secret of another kind, such as a password or a token of another service, guesses at no entropy,
reads no history, nothing inside a compressed file, and no personal data. checks/README.md says what it claims.

Standard library only. CI runs it on Python 3.9 and the newest Python 3.
"""

import sys

# No bytecode is written next to the checks, where a link could lead it out of the repo (round 3 of #100).
sys.dont_write_bytecode = True
# Its own directory on the path, named explicitly, so that python3 -I, which leaves the script's directory out of
# sys.path, still finds the modules beside it.
import os  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import argparse
import hashlib
import re
import stat
import subprocess

import registry

ALLOW = ".secret-scan-allow.json"
ALLOW_FIELDS = ("file", "kind", "sha256", "reason")
SHA256 = re.compile(r"^[0-9a-f]{64}\Z")
# A path in the allow list: parts of ASCII letters, digits, _, . and -, joined by /, none of them . or .. alone.
FILE = re.compile(r"^[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\Z")
# The variables that name a repository from outside, as a git hook sets them. The scan reads ROOT, and only ROOT.
LOCATION = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")
GITLINK = b"160000"
LINK = b"120000"


def token(prefix, body, alphabet):
    """A pattern for a prefix and a body: no ASCII letter or digit right before it, and no character of alphabet after."""
    return re.compile(br"(?<![A-Za-z0-9])(?:" + prefix + br")" + body + br"(?![" + alphabet + br"])")


ALNUM = br"A-Za-z0-9"
WIDE = br"A-Za-z0-9_\-"
# Each kind, with its patterns. Every one is written from parts, so no line of this file is a value of its kind.
KINDS = (
    ("github-token", (token(br"gh[pour]_", br"[A-Za-z0-9]{36}", ALNUM),
                      # An installation token: 36 letters or digits, or since October 2026 a JWT of about 520
                      # characters with . and _, which GitHub's own pattern for both forms covers.
                      token(br"ghs_", br"[A-Za-z0-9._\-]{36,1000}", br"A-Za-z0-9._\-"),
                      token(br"github_pat_", br"[A-Za-z0-9]{22}_[A-Za-z0-9]{59}", ALNUM))),
    ("aws-access-key-id", (token(br"AKIA|ASIA", br"[A-Z0-9]{16}", ALNUM),)),
    ("slack-token", (token(br"xox[abpr]-", br"[A-Za-z0-9\-]{18,255}", br"A-Za-z0-9\-"),)),
    ("anthropic-key", (token(br"sk-ant-", br"[A-Za-z0-9_\-]{80,200}", WIDE),)),
    ("openai-key", (token(br"sk-proj-", br"[A-Za-z0-9_\-]{40,200}", WIDE),
                    token(br"sk-", br"[A-Za-z0-9]{48}", ALNUM))),
    ("google-api-key", (token(br"AIza", br"[A-Za-z0-9_\-]{35}", WIDE),)),
    ("stripe-live-key", (token(br"[sr]k_live_", br"[A-Za-z0-9]{24,255}", ALNUM),)),
)
PRIVATE_KEY = "private-key"
DASHES = b"-" * 5
# The header of a private key, and the words between BEGIN and PRIVATE KEY, which the END line repeats.
PRIVATE_BEGIN = re.compile(re.escape(DASHES) + br"BEGIN ((?:[A-Z0-9]+ )*)PRIVATE KEY( BLOCK)?" + re.escape(DASHES))
NAMES = tuple(name for name, _ in KINDS) + (PRIVATE_KEY,)


class ScanError(Exception):
    """The scan cannot run: exit 2."""


def shown(path):
    """A path as bytes, as text that can always be printed."""
    return path.decode("utf-8", "backslashreplace")


def git(root, *args):
    env = {key: value for key, value in os.environ.items() if key not in LOCATION}
    try:
        result = subprocess.run(["git", "-C", root] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    except OSError as error:
        raise ScanError("git could not run: %s" % error)
    if result.returncode != 0:
        return None
    return result.stdout


def work_tree(root):
    """The real path of root, after checking that it is the top of a git work tree."""
    if not os.path.isdir(root):
        raise ScanError("%s is not a directory" % root)
    top = git(root, "rev-parse", "--show-toplevel")
    if top is None or not top.strip():
        raise ScanError("%s is not in a git work tree" % root)
    top = top.rstrip(b"\n").decode("utf-8", "surrogateescape")
    if os.path.realpath(top) != os.path.realpath(root):
        raise ScanError("%s is not the top of its git work tree, which is %s" % (root, top))
    return os.path.realpath(root)


def tracked(top):
    """[(mode, path)] of every path that git tracks in top, as bytes, each once, in the index's order."""
    listed = git(top, "ls-files", "-s", "-z")
    if listed is None:
        raise ScanError("git ls-files failed in %s" % top)
    seen, entries = set(), []
    for record in listed.split(b"\0"):
        if not record:
            continue
        info, _, path = record.partition(b"\t")
        if path not in seen:
            seen.add(path)
            entries.append((info.split(b" ")[0], path))
    return entries


def read_tracked(top, path):
    """The bytes of a tracked path in the work tree. A link is not followed: what is read is the path it holds."""
    full = os.path.join(os.fsencode(top), path)
    try:
        mode = os.lstat(full).st_mode
        if stat.S_ISLNK(mode):
            return os.readlink(full)
        if not stat.S_ISREG(mode):
            raise ScanError("%s is tracked and is not a regular file or a link in the work tree" % shown(path))
        handle = os.open(full, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    except OSError as error:
        raise ScanError("%s is tracked and cannot be read: %s" % (shown(path), error.strerror))
    try:
        if not stat.S_ISREG(os.fstat(handle).st_mode):
            raise ScanError("%s is tracked and is not a regular file" % shown(path))
        chunks = []
        while True:
            chunk = os.read(handle, 1 << 20)
            if not chunk:
                return b"".join(chunks)
            chunks.append(chunk)
    except OSError as error:
        raise ScanError("%s is tracked and cannot be read: %s" % (shown(path), error.strerror))
    finally:
        os.close(handle)


def found(data):
    """[(byte offset, kind, value)] of every value of a kind in data, in the order they stand."""
    values = []
    for name, patterns in KINDS:
        for pattern in patterns:
            values += [(match.start(), name, match.group()) for match in pattern.finditer(data)]
    for match in PRIVATE_BEGIN.finditer(data):
        end = re.compile(re.escape(DASHES) + b"END " + re.escape(match.group(1)) + b"PRIVATE KEY"
                         + re.escape(match.group(2) or b"") + re.escape(DASHES))
        closing = end.search(data, match.end())
        values.append((match.start(), PRIVATE_KEY, data[match.start():closing.end() if closing else len(data)]))
    # A token that stands inside a longer token, such as sk- and 48 letters or digits inside the body of a project key,
    # is part of that value, not a value of its own.
    tokens = [(start, start + len(value)) for start, name, value in values if name != PRIVATE_KEY]
    values = [each for each in values
              if each[1] == PRIVATE_KEY
              or not any(start <= each[0] and each[0] + len(each[2]) <= end and end - start > len(each[2])
                         for start, end in tokens)]
    return sorted(values, key=lambda value: (value[0], value[1]))


def read_allow(top):
    """[(file, kind, sha256)] of the entries in the allow list, in its order. An absent list is empty."""
    path = os.path.join(top, ALLOW)
    if not os.path.lexists(path):
        return []
    try:
        data = registry.load_json(path)
    except registry.RegistryError as error:
        raise ScanError("%s: %s" % (ALLOW, error))
    if not isinstance(data, dict) or list(data) != ["allow"] or not isinstance(data["allow"], list):
        raise ScanError('%s must be an object with one field, "allow", a list' % ALLOW)
    entries = []
    for number, entry in enumerate(data["allow"], 1):
        where = "%s: entry %d" % (ALLOW, number)
        if not isinstance(entry, dict) or sorted(entry) != sorted(ALLOW_FIELDS):
            raise ScanError("%s must be an object with the fields %s, and no other" % (where, ", ".join(ALLOW_FIELDS)))
        if not all(isinstance(entry[field], str) for field in ALLOW_FIELDS):
            raise ScanError("%s: every field must be text" % where)
        if not FILE.match(entry["file"]) or any(part in (".", "..") for part in entry["file"].split("/")):
            raise ScanError("%s: file must be a plain path from the top of the repo, in ASCII letters, digits, _, . and -" % where)
        if entry["kind"] not in NAMES:
            raise ScanError("%s: kind must be one of %s" % (where, ", ".join(NAMES)))
        if not SHA256.match(entry["sha256"]):
            raise ScanError("%s: sha256 must be 64 lowercase hex digits" % where)
        problem = registry.text_problem(entry["reason"])
        if problem or not registry.WORD.search(entry["reason"]):
            raise ScanError("%s: reason %s" % (where, problem or "must say why, in words"))
        key = (entry["file"], entry["kind"], entry["sha256"])
        if key in entries:
            raise ScanError("%s names the same file, kind and sha256 as an entry before it" % where)
        entries.append(key)
    return entries


def scan(root):
    """(lines to print, exit status) for the work tree at root."""
    top = work_tree(root)
    allowed = read_allow(top)
    used, findings, lines, count = set(), 0, [], 0
    for mode, path in tracked(top):
        if mode == GITLINK:
            lines.append("secret_scan: %s: a submodule, not read" % shown(path))
            continue
        data = read_tracked(top, path)
        count += 1
        name = path.decode("utf-8", "surrogateescape")
        for offset, kind, value in found(data):
            digest = hashlib.sha256(value).hexdigest()
            if (name, kind, digest) in allowed:
                used.add((name, kind, digest))
                continue
            findings += 1
            lines.append("secret_scan: %s:%d: %s, sha256 %s" % (shown(path), data.count(b"\n", 0, offset) + 1, kind, digest))
    stale = [entry for entry in allowed if entry not in used]
    for file, kind, digest in stale:
        lines.append("secret_scan: %s: the entry for %s, %s, sha256 %s, matches nothing in the tree. Remove it"
                     % (ALLOW, file, kind, digest))
    if findings or stale:
        lines.append("secret_scan: FAIL: %d finding(s) and %d stale entr%s in %s, in %d tracked files. A value is never "
                     "printed. A real secret is revoked first, then removed" % (findings, len(stale), "y" if len(stale) == 1 else "ies",
                                                                                 ALLOW, count))
        return lines, 1
    lines.append("secret_scan: %d tracked files read, nothing found%s" % (
        count, ", %d allowed by %s" % (len(used), ALLOW) if used else ""))
    return lines, 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Scan every file that git tracks for keys and tokens of a fixed list of kinds.")
    parser.add_argument("root", nargs="?", default=".", help="the top of a git work tree, the current directory by default")
    args = parser.parse_args(argv)
    try:
        lines, status = scan(args.root)
    except ScanError as error:
        print("secret_scan: cannot run: %s" % error)
        return 2
    for line in lines:
        print(line)
    return status


if __name__ == "__main__":
    sys.exit(main())
