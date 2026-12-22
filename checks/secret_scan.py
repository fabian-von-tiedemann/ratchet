#!/usr/bin/env python3
"""A secret scan for ratchet.no-secrets: keys and tokens of a fixed list of kinds, in every file that git tracks, or in
the history.

    python3 checks/secret_scan.py [ROOT]
    python3 checks/secret_scan.py --history [ROOT]

See "secret_scan.py" in checks/README.md.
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
HISTORY_FIELDS = ("kind", "sha256", "reason")
SHA256 = re.compile(r"^[0-9a-f]{64}\Z")
# A path in the allow list: parts of ASCII letters, digits, _, . and -, joined by /, none of them . or .. alone.
FILE = re.compile(r"^[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\Z")
# The variables that name a repository from outside, as a git hook sets them. The scan reads ROOT, and only ROOT.
LOCATION = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")
# What git is told besides: an object is read as it is stored, not as refs/replace/ or .git/info/grafts shows it, and none
# is fetched.
AS_STORED = {"GIT_NO_REPLACE_OBJECTS": "1", "GIT_GRAFT_FILE": os.devnull, "GIT_NO_LAZY_FETCH": "1"}
GITLINK = b"160000"
LINK = b"120000"
OBJECT_ID = re.compile(br"[0-9a-f]{40}(?:[0-9a-f]{24})?")
# The line git cat-file --batch writes before an object: its id, its type and its size.
OBJECT = re.compile(br"([0-9a-f]+) (blob|tree|commit|tag) ([0-9]+)\n")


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
    """A path, as bytes or text, as it is printed. One that holds a value of a kind, a character outside printable ASCII
    or ##[, which a runner of GitHub Actions reads as a command anywhere in a line, is named by its sha256."""
    path = os.fsencode(path)
    if all(32 <= byte <= 126 for byte in path) and b"##[" not in path and not found(path):
        return path.decode("ascii")
    return "the path with sha256 %s" % hashlib.sha256(path).hexdigest()


def environment():
    return dict({key: value for key, value in os.environ.items() if key not in LOCATION}, **AS_STORED)


def git(root, *args):
    try:
        result = subprocess.run(["git", "-C", root] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                env=environment())
    except OSError as error:
        raise ScanError("git could not run: %s" % error.strerror)
    if result.returncode != 0:
        return None
    return result.stdout


def work_tree(root):
    """The real path of root, after checking that it is the top of a git work tree."""
    if not os.path.isdir(root):
        raise ScanError("%s is not a directory" % shown(root))
    top = git(root, "rev-parse", "--show-toplevel")
    if top is None or not top.strip():
        raise ScanError("%s is not in a git work tree" % shown(root))
    top = top.rstrip(b"\n").decode("utf-8", "surrogateescape")
    if os.path.realpath(top) != os.path.realpath(root):
        raise ScanError("%s is not the top of its git work tree, which is %s" % (shown(root), shown(top)))
    return os.path.realpath(root)


def tracked(top):
    """[(mode, path)] of every path that git tracks in top, as bytes, each once, in the index's order."""
    listed = git(top, "ls-files", "-s", "-z")
    if listed is None:
        raise ScanError("git ls-files failed in %s" % shown(top))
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
    """([(file, kind, sha256)], [(kind, sha256)]): the entries of allow, for a file of the tree, and of history, for a
    value that only the history holds, each in its order. An absent list is empty. No error quotes the file or its path:
    either can hold a value, or a line that a runner reads as a command."""
    path = os.path.join(top, ALLOW)
    if not os.path.lexists(path):
        return [], []
    try:
        data = registry.load_json(path)
    except registry.RegistryError as error:
        raise ScanError("%s: not a valid data file: it %s" % (ALLOW, (
            "is not valid UTF-8" if isinstance(error.__context__, UnicodeDecodeError)
            else "must be a regular file that holds strict JSON, with no field twice")))
    if not isinstance(data, dict) or sorted(data) not in (["allow"], ["allow", "history"]) \
            or not all(isinstance(entries, list) for entries in data.values()):
        raise ScanError('%s must be an object with the field "allow", a list, and no other but "history", a list' % ALLOW)
    return (read_entries(data["allow"], "entry", ALLOW_FIELDS),
            read_entries(data.get("history", []), "history entry", HISTORY_FIELDS))


def read_entries(entries, name, fields):
    """Each entry's fields but its reason, as a tuple, after checking the form of every one."""
    keys = []
    for number, entry in enumerate(entries, 1):
        where = "%s: %s %d" % (ALLOW, name, number)
        if not isinstance(entry, dict) or sorted(entry) != sorted(fields):
            raise ScanError("%s must be an object with the fields %s, and no other" % (where, ", ".join(fields)))
        if not all(isinstance(entry[field], str) for field in fields):
            raise ScanError("%s: every field must be text" % where)
        if "file" in fields and (not FILE.match(entry["file"]) or any(part in (".", "..") for part in entry["file"].split("/"))):
            raise ScanError("%s: file must be a plain path from the top of the repo, in ASCII letters, digits, _, . and -" % where)
        if entry["kind"] not in NAMES:
            raise ScanError("%s: kind must be one of %s" % (where, ", ".join(NAMES)))
        if not SHA256.match(entry["sha256"]):
            raise ScanError("%s: sha256 must be 64 lowercase hex digits" % where)
        if registry.text_problem(entry["reason"]) or not registry.WORD.search(entry["reason"]):
            raise ScanError("%s: reason must say why, in words, on one line of the characters listed in checks/README.md" % where)
        key = tuple(entry[field] for field in fields if field != "reason")
        if key in keys:
            raise ScanError("%s names the same %s as an entry before it" % (where, " and ".join(fields[:-1])))
        keys.append(key)
    return keys


def failed(findings, stale, read):
    """The last line of a scan that fails."""
    return ("secret_scan: FAIL: %d finding(s) and %d stale entr%s in %s, in %s. A value is never printed. A real secret is "
            "revoked first, then removed" % (findings, stale, "y" if stale == 1 else "ies", ALLOW, read))


def passed(read, allowed):
    """The last line of a scan that passes."""
    return "secret_scan: %s read, nothing found%s" % (read, ", %d allowed by %s" % (allowed, ALLOW) if allowed else "")


def scan(root):
    """(lines to print, exit status) for the work tree at root."""
    top = work_tree(root)
    allowed, _ = read_allow(top)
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
                     % (ALLOW, shown(file), kind, digest))
    read = "%d tracked files" % count
    if findings or stale:
        return lines + [failed(findings, len(stale), read)], 1
    return lines + [passed(read, len(used))], 0


def reachable(top):
    """The id of every object that a ref in top, or HEAD, reaches, as bytes, each once."""
    if git(top, "rev-parse", "--is-shallow-repository") != b"false\n":
        raise ScanError("the clone is shallow, or git cannot say, so a part of the history is not there. Fetch all of it first")
    listed = git(top, "rev-list", "--all", "--objects")
    if listed is None:
        raise ScanError("git rev-list failed: a ref is broken, or an object is missing")
    # The id stands before the first space. The name after it is not read, and may hold any byte but a newline.
    ids = [line.partition(b" ")[0] for line in listed.split(b"\n") if line]
    if not ids:
        raise ScanError("no ref reaches an object, so there is no history to read")
    if not all(OBJECT_ID.fullmatch(each) for each in ids):
        raise ScanError("git rev-list gave a line that does not start with the id of an object")
    return ids


def stored(top, ids):
    """(id, type, bytes) of each object, in order, through one git cat-file --batch, one object at a time."""
    try:
        with subprocess.Popen(["git", "-C", top, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, env=environment()) as process:
            for each in ids:
                process.stdin.write(each + b"\n")
                process.stdin.flush()
                header = OBJECT.fullmatch(process.stdout.readline())
                if not header or header.group(1) != each:
                    raise ScanError("git cat-file did not give object %s" % each.decode("ascii"))
                size = int(header.group(3))
                data = process.stdout.read(size + 1)
                if len(data) != size + 1:
                    raise ScanError("git cat-file gave only a part of object %s" % each.decode("ascii"))
                yield each, header.group(2).decode("ascii"), data[:-1]
            process.stdin.close()
            if process.wait() != 0:
                raise ScanError("git cat-file failed")
    except OSError:
        raise ScanError("git cat-file stopped before every object was read")


def scan_history(root):
    """(lines to print, exit status) for every blob, commit and annotated tag that a ref in root, or HEAD, reaches."""
    top = work_tree(root)
    tree, history = read_allow(top)
    refs = git(top, "for-each-ref", "--format=%(objectname)")
    if refs is None:
        raise ScanError("git for-each-ref failed in %s" % shown(top))
    allowed = set(history) | {(kind, digest) for _, kind, digest in tree}
    used, findings, lines, count = set(), 0, [], 0
    for name, form, data in stored(top, reachable(top)):
        if form == "tree":
            continue
        count += 1
        # A value that stands twice in one object is one finding: no line number tells the two apart here.
        for kind, digest in dict.fromkeys((kind, hashlib.sha256(value).hexdigest()) for _, kind, value in found(data)):
            if (kind, digest) in allowed:
                used.add((kind, digest))
                continue
            findings += 1
            lines.append("secret_scan: %s %s: %s, sha256 %s" % (form, name.decode("ascii"), kind, digest))
    stale = [entry for entry in history if entry not in used]
    for kind, digest in stale:
        lines.append("secret_scan: %s: the history entry for %s, sha256 %s, matches nothing in the history. Remove it"
                     % (ALLOW, kind, digest))
    read = "%d blobs, commits and tags of %d refs and HEAD" % (count, len(refs.splitlines()))
    if findings or stale:
        return lines + [failed(findings, len(stale), read)], 1
    return lines + [passed(read, len(used))], 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Scan every file that git tracks, or the history, for keys and tokens of a "
                                                 "fixed list of kinds.")
    parser.add_argument("--history", action="store_true", help="read every blob, commit and annotated tag that a ref reaches, "
                                                               "instead of the files of the tree")
    parser.add_argument("root", nargs="?", default=".", help="the top of a git work tree, the current directory by default")
    args = parser.parse_args(argv)
    try:
        lines, status = (scan_history if args.history else scan)(args.root)
    except ScanError as error:
        print("secret_scan: cannot run: %s" % error)
        return 2
    for line in lines:
        print(line)
    return status


if __name__ == "__main__":
    sys.exit(main())
