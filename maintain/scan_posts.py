#!/usr/bin/env python3
"""Scan the text of this repo's issues, pull requests and their comments for keys and tokens, for ratchet.no-secrets.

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
import hashlib
import re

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


def scan(github, target):
    """(lines to print, exit status) for every title and body in the three lists."""
    lines, counts = [], []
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
        counts.append("%d %s" % (count, what))
    read = ", ".join(counts)
    if lines:
        return lines + ["scan_posts: FAIL: %d finding(s) in %s. A value is never printed. A real secret is revoked first, "
                        "then edited out of the text" % (len(lines), read)], 1
    return ["scan_posts: %s read, nothing found" % read], 0


def main(argv=None, environ=None, http=None):
    argparse.ArgumentParser(description="Scan the titles and bodies of the issues, pull requests and comments of the repository "
                                        "that GITHUB_REPOSITORY names, for keys and tokens. GITHUB_TOKEN is sent if it is "
                                        "set.").parse_args(argv)
    environ = os.environ if environ is None else environ
    target = environ.get("GITHUB_REPOSITORY") or ""
    try:
        if not watch_sources.TARGET.fullmatch(target) or target.split("/")[1] in (".", ".."):
            raise PostsError("GITHUB_REPOSITORY is not set, or is not of the form owner/repo")
        github = watch_sources.GitHub(http or watch_sources.urllib_http, environ.get("GITHUB_TOKEN") or None, PATHS)
        lines, status = scan(github, target)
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
