#!/usr/bin/env python3
"""A check of citations to retired decisions, for ratchet.decision-as-file: no living text cites, by its exact id, a
decision that a later one replaces or ends.

    python3 checks/check_decisions.py [ROOT] [--decisions DIR] [--exclude PATH]...

ROOT is the top of a git work tree, the current directory by default. DIR is the folder of decision files, "decisions"
by default, and each PATH a file or folder to leave out. Both are relative to ROOT, written with "/", with no empty part,
no "." or ".." part, and not absolute.

The decisions. Each entry of DIR that is a plain file, not a link, named D-YYYY-MM-DD-<slug>.md with a date that exists,
is a decision. Any other entry is named as not read, and does not fail. A decision is read as bytes, strict UTF-8, with
CRLF read as LF, in the one form that templates/DECISION.md writes:

    # <title>                                        line 1 starts with "# "
    <empty line>                                     line 2
    - <name>: <value>                                from line 3 to the first empty line, each name once, one of
    ...                                              Date, Decided by, Kind, Replaces, Amends, Ends
    <empty line>

Only Replaces and Ends are read past their name. Each is "none", or exact decision ids separated by "; ", each named
once, each a decision with a file in DIR, not the decision itself, and not dated after it. Names that form a cycle fail.
A header with neither field passes, as one written before Ratchet 0.17. Amends is not read: an amended decision still
stands. The body is not read.

Retired. A decision is retired when another decision names it in Replaces or Ends.

The living files are every file git tracks under ROOT, outside DIR and each PATH, that is strict UTF-8 text with no NUL
byte. A tracked file that is not is counted and named as not read; so are a tracked link, which is not followed, and a
submodule. A PATH matches a tracked path equal to it, or one that starts with it and then "/". A citation is the exact id
of a decision, not inside a longer word or a longer id; a backslash before a hyphen does not hide one.

Exit 0: nothing found, or no DIR "decisions" when no --decisions is given, which it says. Exit 1: each problem named:
a header out of its form, a field out of its form, a name of a decision that has no file, of itself, of a later one, a
cycle of names, and each line of a living file that cites a retired decision, with the file, the line, the id and the
decision that replaced or ended it. Exit 2: it cannot run: ROOT is not the top of a git work tree, DIR or a PATH is out
of its form, DIR or any part of the path to it is a link, DIR given with --decisions is missing, DIR is not a directory,
a PATH matches no tracked file, or a decision or a tracked file cannot be read or a decision is not UTF-8.

It does not see a citation in other words, a citation of the part of an amended decision that no longer holds, a log of
decisions in one file, the rest of a decision's form, or a file git does not track. It writes nothing.
checks/README.md says what it claims.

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
import re
import stat

import registry
import secret_scan

FOLDER = "decisions"
NAMES = ("Date", "Decided by", "Kind", "Replaces", "Amends", "Ends")
RETIRING = ("Replaces", "Ends")
WORDS = {"Replaces": "replaced by", "Ends": "ended by"}
HEADER_LINE = re.compile(r"- ([^:\r]*): ([^\r]*)\Z")
# A citation: the exact form of a decision's id, not inside a longer word or a longer id. A backslash before a hyphen, as
# the generated tables escape it, does not hide one. maintain/decisions.py reads Ratchet's own citations with these.
CITATION = re.compile(r"(?<![A-Za-z0-9_-])D-[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(?:-[a-z0-9]+)*(?![A-Za-z0-9_]|-[a-z0-9])")
ESCAPED_HYPHEN = re.compile(r"\\+-")


class CheckError(Exception):
    """The check cannot run: exit 2."""


def citations(text, retired):
    """(line number, id, how it was retired) for each retired decision that the text cites, once for each line and id."""
    found = []
    for number, line in enumerate(text.split("\n"), 1):
        seen = set()
        for match in CITATION.finditer(ESCAPED_HYPHEN.sub("-", line)):
            ident = match.group(0)
            if ident in retired and ident not in seen:
                seen.add(ident)
                found.append((number, ident, retired[ident]))
    return found


def relative_path(value, what):
    """The parts of a path relative to ROOT, or CheckError when it is not one."""
    parts = value.split("/")
    if value.startswith("/") or any(part in ("", ".", "..") for part in parts):
        raise CheckError('%s %r must be a path relative to ROOT, written with "/", with no empty part and no "." or ".." '
                         "part" % (what, value))
    return parts


def decisions_folder(top, parts, given):
    """The path of DIR, or None when it is the default and missing. A link on the way to it, a DIR given and missing, and
    a DIR that is not a directory are CheckError."""
    path = top
    for part in parts:
        path = os.path.join(path, part)
        try:
            mode = os.lstat(path).st_mode
        except FileNotFoundError:
            if given:
                raise CheckError("%s does not exist" % "/".join(parts))
            return None
        except OSError as error:
            raise CheckError("%s cannot be read: %s" % ("/".join(parts), error.strerror))
        if stat.S_ISLNK(mode):
            raise CheckError("%s is a link, or a link is on the path to it" % "/".join(parts))
        if not stat.S_ISDIR(mode):
            raise CheckError("%s is not a directory" % "/".join(parts))
    return path


def read_decision(path, shown):
    """The text of a decision file, strict UTF-8, CRLF read as LF."""
    try:
        data = registry.read_plain(path)
    except OSError as error:
        raise CheckError("%s cannot be read: %s" % (shown, error.strerror))
    if data is None:
        raise CheckError("%s cannot be read: it is gone" % shown)
    try:
        text = data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise CheckError("%s %s. A decision file is UTF-8" % (shown, registry.not_utf8(error)))
    return text.replace("\r\n", "\n")


def header(shown, text):
    """({name: value}, problems) for the header of one decision."""
    lines = text.split("\n")
    if text.endswith("\n"):
        lines.pop()
    if len(lines) < 2 or not lines[0].startswith("# ") or lines[1] != "":
        return {}, ['%s: line 1 starts with "# " and line 2 is empty' % shown]
    fields, problems, number = {}, [], 2
    while True:
        if number >= len(lines):
            return {}, ["%s: the file ends before the empty line that ends the header" % shown]
        line = lines[number]
        number += 1
        if line == "":
            if number == 3:
                # An empty line 3 would end an empty header, and a Replaces or Ends below it would be read as body
                # and retire nothing (review of #229).
                problems.append("%s: line 3 is empty, and the header starts on line 3" % shown)
            break
        match = HEADER_LINE.match(line)
        if not match:
            problems.append('%s: line %d: each line of the header is "- <name>: <value>", with one space after the colon'
                            % (shown, number))
        elif match.group(1) not in NAMES:
            problems.append("%s: line %d: %r is not a name of the header, which are %s"
                            % (shown, number, match.group(1), ", ".join(NAMES)))
        elif match.group(1) in fields:
            problems.append("%s: line %d: %s stands twice in the header" % (shown, number, match.group(1)))
        else:
            fields[match.group(1)] = match.group(2)
    return fields, problems


def named(shown, field, value):
    """The ids that one Replaces or Ends field names, or a problem."""
    if value == "none":
        return [], None
    idents = value.split("; ")
    for ident in idents:
        if registry.decision_date(ident) is None:
            return None, ('%s: %s is "none" or decision ids separated by "; ", and %r is not the id of a decision with a '
                          "date that exists" % (shown, field, ident))
    for ident in sorted(set(idents)):
        if idents.count(ident) > 1:
            return None, "%s: %s names %s twice" % (shown, field, ident)
    return idents, None


def cycles(edges):
    """Each cycle of names among the decisions, as a list of ids starting from its smallest, sorted."""
    found = set()

    def walk(path):
        for other in edges.get(path[-1], ()):
            if other == path[0]:
                low = path.index(min(path))
                found.add(tuple(path[low:] + path[:low]))
            elif other not in path and other > path[0]:
                walk(path + [other])

    for ident in sorted(edges):
        walk([ident])
    return sorted(list(cycle) for cycle in found)


def read_decisions(top, folder, dir_name):
    """(retired, problems, notes, count): {id: "replaced by <id>; ended by <id>"} for each retired decision, in the order
    of the later decisions' ids, each problem with the decisions, each entry not read, and the number of decisions."""
    problems, notes, relations, known = [], [], {}, set()
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        shown = "%s/%s" % (dir_name, name)
        mode = os.lstat(path).st_mode
        if (stat.S_ISLNK(mode) or not stat.S_ISREG(mode) or not name.endswith(".md")
                or registry.decision_date(name[:-3]) is None):
            notes.append("%s: not a decision file, not read" % shown)
            continue
        ident = name[:-3]
        known.add(ident)
        fields, found = header(shown, read_decision(path, shown))
        problems += found
        if found:
            continue
        named_by, whole = {}, True
        for field in RETIRING:
            if field not in fields:
                named_by[field] = []
                continue
            idents, problem = named(shown, field, fields[field])
            if problem:
                # Each field is judged, so a bad Replaces does not hide a bad Ends (review of #229).
                problems.append(problem)
                whole = False
                continue
            named_by[field] = idents
        if whole:
            relations[ident] = named_by
    edges = {}
    for ident in sorted(relations):
        shown = "%s/%s.md" % (dir_name, ident)
        date = registry.decision_date(ident)
        for field in RETIRING:
            for other in relations[ident][field]:
                if other == ident:
                    problems.append("%s: %s names the decision itself" % (shown, field))
                elif other not in known:
                    problems.append("%s: %s names %s, which has no file in %s" % (shown, field, other, dir_name))
                elif registry.decision_date(other) > date:
                    problems.append("%s: %s names %s, which is dated after it" % (shown, field, other))
                else:
                    edges.setdefault(ident, set()).add(other)
    edges = dict((ident, sorted(others)) for ident, others in edges.items())
    for cycle in cycles(edges):
        problems.append("%s: these decisions name each other in a cycle: %s" % (dir_name, " -> ".join(cycle + cycle[:1])))
    parts = {}
    for ident in sorted(relations):
        for field in RETIRING:
            for other in relations[ident][field]:
                if other != ident and other in known:
                    parts.setdefault(other, []).append("%s %s" % (WORDS[field], ident))
    retired = dict((ident, "; ".join(items)) for ident, items in parts.items())
    return retired, problems, notes, len(known)


def under(path, prefix):
    """Whether a tracked path, as text, is the path prefix or under it."""
    return path == prefix or path.startswith(prefix + "/")


def check(root, dir_name=None, excludes=()):
    """(lines to print, exit status) for the work tree at root."""
    given = dir_name is not None
    dir_name = dir_name if given else FOLDER
    dir_parts = relative_path(dir_name, "DIR")
    for exclude in excludes:
        relative_path(exclude, "--exclude")
    try:
        top = secret_scan.work_tree(root)
        entries = [(mode, path.decode("utf-8", "surrogateescape"), path) for mode, path in secret_scan.tracked(top)]
    except secret_scan.ScanError as error:
        raise CheckError(str(error))
    for exclude in excludes:
        if not any(under(name, exclude) for _, name, _ in entries):
            raise CheckError("--exclude %s matches no file that git tracks. Remove it" % exclude)
    excluded = "".join(", excluded %s" % exclude for exclude in excludes)
    folder = decisions_folder(top, dir_parts, given)
    if folder is None:
        return ["check_decisions: there is no folder %s, so there are no decision files to read and no citation is "
                "checked. A log of decisions in one file is not read%s" % (FOLDER, excluded)], 0
    try:
        retired, problems, notes, count = read_decisions(top, folder, dir_name)
    except OSError as error:
        raise CheckError("%s cannot be read: %s" % (dir_name, error.strerror))
    read, binary = 0, 0
    for mode, name, path in entries:
        if under(name, dir_name) or any(under(name, exclude) for exclude in excludes):
            continue
        shown = secret_scan.shown(path)
        if mode == secret_scan.GITLINK:
            notes.append("%s: a submodule, not read" % shown)
            continue
        full = os.path.join(os.fsencode(top), path)
        if mode == secret_scan.LINK or os.path.islink(full):
            notes.append("%s: a link, not followed" % shown)
            continue
        try:
            data = secret_scan.read_tracked(top, path)
        except secret_scan.ScanError as error:
            raise CheckError(str(error))
        try:
            text = data.decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            text = None
        if text is None or "\0" in text:
            binary += 1
            notes.append("%s: not UTF-8 text with no NUL byte, not read" % shown)
            continue
        read += 1
        for number, ident, how in citations(text, retired):
            problems.append("%s:%d: cites %s, which is %s. Cite the decision that holds now" % (shown, number, ident, how))
    summary = "%d decisions read, %d retired, %d files read, %d binary files not read%s" % (
        count, len(retired), read, binary, excluded)
    lines = ["check_decisions: %s" % note for note in notes] + ["check_decisions: %s" % problem for problem in problems]
    if problems:
        lines.append("check_decisions: FAIL: %d problem(s); %s" % (len(problems), summary))
        return lines, 1
    lines.append("check_decisions: %s" % summary)
    return lines, 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Fail on a file git tracks that cites a decision a later one replaced "
                                                 "or ended.")
    parser.add_argument("root", nargs="?", default=".", help="the top of a git work tree, the current directory by default")
    parser.add_argument("--decisions", metavar="DIR", help="the folder of decision files, relative to ROOT; decisions by "
                                                           "default")
    parser.add_argument("--exclude", metavar="PATH", action="append", default=[],
                        help="a file or folder, relative to ROOT, whose citations are not read; may be given more than once")
    args = parser.parse_args(argv)
    try:
        lines, status = check(args.root, args.decisions, args.exclude)
    except CheckError as error:
        print("check_decisions: cannot run: %s" % error)
        return 2
    for line in lines:
        print(line)
    return status


if __name__ == "__main__":
    sys.exit(main())
