#!/usr/bin/env python3
"""Scan the text of this repo's issues, pull requests and their comments for keys and tokens, for ratchet.no-secrets,
and for a decision that names no decision file, for ratchet.decision-as-file.

    GITHUB_REPOSITORY=owner/repo python3 maintain/scan_posts.py

See "scan_posts.py" in maintain/README.md.
"""

import sys

# No bytecode is written next to the checks, where a link could lead it out of the repo (round 3 of #100).
sys.dont_write_bytecode = True
# Its own directory and checks/ on the path, named explicitly, so that python3 -I, which leaves the script's directory
# out of sys.path, still finds the modules beside it and the modules of the checks it uses.
import os  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "checks"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import argparse
import datetime
import hashlib
import re

import check_decisions
import nightly_run
import registry
import secret_scan
import watch_sources

# The most pages read of one list, of 100 records each. A list that goes on after them stops the scan.
PAGES = 100
# The oldest first, so that a record made while the scan reads does not move another over the edge of a page.
QUERY = "?%ssort=created&direction=asc&per_page=100&page=%d"
_PARENT = r"https://api\.github\.com/repos/%s/%s/%%s/([0-9]{1,9})" % (registry.OWNER, registry.REPOSITORY)
# Each list: its path and the start of its query, what it holds, the fields of a record that are scanned, the field that
# names the issue or pull request a comment stands under with its form, and the link to a record, built from numbers.
LISTS = (
    ("/issues", "state=all&", "issues and pull requests", ("title", "body"), None, None, "issues/%d"),
    ("/issues/comments", "", "comments", ("body",), "issue_url", re.compile(_PARENT % "issues"), "issues/%d#issuecomment-%d"),
    ("/pulls/comments", "", "comments in diffs", ("body",), "pull_request_url", re.compile(_PARENT % "pulls"),
     "pull/%d#discussion_r%d"),
)
# Every request path the scan builds, with a page from 1 to 999 in place of the 0. Any other is not sent.
PATHS = [re.compile(r"/repos/%s/(?!\.\.?/)%s" % (registry.OWNER, registry.REPOSITORY)
                    + re.escape(path + QUERY % (query, 0))[:-1] + r"[1-9][0-9]{0,2}")
         for path, query, *_ in LISTS]

DECISIONS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "decisions")
# What tells of a decision in a paragraph whose whitespace is made single spaces. A tripwire: other words get past it.
TELLS = re.compile(r"\(D\)|(?i:\bthe maintainer (?:has )?(?:decided|said yes|chosen?|agreed)\b|\b(?:decided|decision) by the maintainer\b)")
BLANK_LINE = re.compile(r"\n\s*\n")
# Every value that GitHub documents for author_association, and whether the post is held to name its file.
ASSOCIATIONS = {"OWNER": True, "COLLABORATOR": True, "MEMBER": False, "CONTRIBUTOR": False, "FIRST_TIME_CONTRIBUTOR": False,
                "FIRST_TIMER": False, "MANNEQUIN": False, "NONE": False}
# The day the failure of #379 began, and the time a decision's file has to be merged.
SINCE = datetime.datetime(2026, 12, 20, tzinfo=datetime.timezone.utc)
GRACE = datetime.timedelta(days=7)


class PostsError(Exception):
    """The scan cannot run: exit 2."""


def is_id(value):
    return isinstance(value, int) and not isinstance(value, bool) and 0 < value < 10 ** 18


def link(target, record, what, parent, form, shape):
    """The link to a record, from the target and numbers. No text of the answer is in it."""
    number = record.get("number" if parent is None else "id")
    match = form.fullmatch(record[parent]) if parent and isinstance(record.get(parent), str) else None
    if not is_id(number) or (parent and not match):
        raise PostsError("the list of %s holds a record of a form the scan does not know" % what)
    return "https://github.com/%s/" % target + shape % ((int(match.group(1)), number) if parent else number)


def records(github, target, path, query, what):
    """Every record of a list, page by page, up to the first page that holds none. The page after the last one read is
    asked for too, since only an empty one shows that the list ended there."""
    for page in range(1, PAGES + 2):
        _, answer = github.get("/repos/%s" % target + path + QUERY % (query, page), "reading page %d of the %s" % (page, what))
        if not isinstance(answer, list) or not all(isinstance(record, dict) for record in answer):
            raise PostsError("page %d of the %s is not a list of records" % (page, what))
        if not answer:
            return
        if page > PAGES:
            raise PostsError("the list of %s goes on after page %d, and the scan reads no further" % (what, PAGES))
        yield from answer


def lacks_file(text):
    """Whether a paragraph of the text tells of a decision and cites none whose file stands in decisions/."""
    for paragraph in BLANK_LINE.split("\n".join(text.splitlines())):
        paragraph = " ".join(paragraph.split())
        cited = check_decisions.CITATION.findall(check_decisions.ESCAPED_HYPHEN.sub("-", paragraph))
        if TELLS.search(paragraph) and not any(os.path.isfile(os.path.join(DECISIONS, ident + ".md")) for ident in cited):
            return True
    return False


def is_held(record, where, now):
    """Whether a post is one that must name the file of a decision: by its author and the time it was created."""
    association, at = record.get("author_association"), nightly_run.created(record)
    if not isinstance(association, str) or association not in ASSOCIATIONS or at is None:
        raise PostsError("%s has an author_association or a created_at of a form the scan does not know" % where)
    return ASSOCIATIONS[association] and SINCE <= at <= now - GRACE


def scan(github, target, now):
    """(lines to print, exit status) for every title and body in the three lists."""
    lines, counts, unfiled = [], [], []
    for path, query, what, fields, parent, form, shape in LISTS:
        count = 0
        for record in records(github, target, path, query, what):
            count += 1
            where = link(target, record, what, parent, form, shape)
            for field in fields:
                # GitHub gives null for a body that was left empty. A title is never null, and neither field is left out.
                if not isinstance(record.get(field), str) and not (field == "body" and record.get(field, "") is None):
                    raise PostsError("%s has no %s of a form the scan knows" % (where, field))
                text = (record[field] or "").encode("utf-8", "surrogatepass")
                for kind, digest in dict.fromkeys((kind, hashlib.sha256(value).hexdigest())
                                                  for _, kind, value in secret_scan.found(text)):
                    lines.append("scan_posts: %s: the %s: %s, sha256 %s" % (where, field, kind, digest))
            if lacks_file(record["body"] or "") and is_held(record, where, now):
                unfiled.append("scan_posts: %s: a paragraph tells of a decision and names no file in decisions/" % where)
        counts.append("%d %s" % (count, what))
    read = ", ".join(counts)
    if lines:
        lines.append("scan_posts: FAIL: %d finding(s) in %s. A value is never printed. A real secret is revoked first, "
                     "then edited out of the text" % (len(lines), read))
    if unfiled:
        lines += unfiled + ["scan_posts: FAIL: %d post(s) in %s tell of a decision and do not name its file. Write the file, and "
                            "name its id in the same paragraph" % (len(unfiled), read)]
    if lines:
        return lines, 1
    return ["scan_posts: %s read, nothing found" % read], 0


def main(argv=None, environ=None, http=None, now=None):
    argparse.ArgumentParser(description="Scan the titles and bodies of the issues, pull requests and comments of the repository "
                                        "that GITHUB_REPOSITORY names, for keys and tokens, and for a decision that names "
                                        "no decision file. GITHUB_TOKEN is sent if it is set.").parse_args(argv)
    environ = os.environ if environ is None else environ
    target = environ.get("GITHUB_REPOSITORY") or ""
    try:
        if not watch_sources.TARGET.fullmatch(target) or target.split("/")[1] in (".", ".."):
            raise PostsError("GITHUB_REPOSITORY is not set, or is not of the form owner/repo")
        github = watch_sources.GitHub(http or watch_sources.urllib_http, environ.get("GITHUB_TOKEN") or None, PATHS)
        lines, status = scan(github, target, now or datetime.datetime.now(datetime.timezone.utc))
    except (PostsError, watch_sources.WatchError) as error:
        lines, status = ["scan_posts: cannot run: %s" % error], 2
    except Exception as error:
        # Only the kind of the error: its text may hold anything.
        lines, status = ["scan_posts: cannot run: an error it does not know, %s" % type(error).__name__], 2
    for line in lines:
        print(line)
    return status


if __name__ == "__main__":
    sys.exit(main())
