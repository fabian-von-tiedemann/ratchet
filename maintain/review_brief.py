#!/usr/bin/env python3
"""Write one review assignment for one pull request of this repo, at one head, for one reviewer (issue #281).

    python3 maintain/review_brief.py --pr N --base SHA --head SHA --reviewer codex|gemini \
        --effort medium|high|xhigh --issue N [--issue N ...] [--plan PATH] [--findings PATH] --out DIR

The control room uses it to start a review in a fresh context (ratchet.fresh-context). It fills the template
maintain/review-brief.md, beside this script, with the arguments and with the kinds of finding that block a merge,
read from the rule of repo.review-classes in register.json, which it reads strictly with registry.load_json. A
Gemini assignment keeps the template's part for the second reviewer, and a Codex one leaves it out. --plan names the
plan the pull request builds. --findings is a file of an earlier review's numbered findings, copied verbatim under
"Earlier findings". There is no argument for what the author fixed. --base is the pull request's base, the field
base.sha of the pull request in GitHub's API, which the control room reads: the assignment names the diff
git diff BASE...HEAD and has the reviewer check, before reading it, that its merge-base with the head is the
merge-base of the pull request's base branch with the head, and state its size (issue #286).

The lock: the assignment is written to DIR/<pr>-<first 12 of head>-<reviewer>.md, opened with exclusive create, so a
second run for the same pull request, head and reviewer into the same directory fails and writes nothing. The file is
the assignment that was used, kept next to the review.

It refuses, exits 1, naming the argument or the file, and writes nothing, when: --base or --head is not 40 lowercase
hex digits; --base is the same as --head;
--reviewer or --effort is not in its list; --pr or an --issue is not a positive integer written without a leading zero;
--plan or --findings is not a regular file; the findings file is empty, only white space, or not strict UTF-8; --out is
not a directory; an argument is missing or unknown, or is a short form of one; the template is not strict UTF-8, holds a
"{{" or "}}" that is not a placeholder, a placeholder or part it does not know, a part that does not stand once, opened
and closed alone on its lines, or a placeholder that gets no value; register.json does not read strictly or its rule of
repo.review-classes does not end with the sentence that lists the kinds; or an assignment for the same pull request,
head and reviewer already stands in DIR.

It does not see whether the control room uses it, or starts a review by hand anyway. It does not check that a findings
file holds only a reviewer's findings. A second DIR gets past the lock. It fetches nothing, so it does not check that
the head is the pull request's or that the base is its base: the reviewer checks the base, and it does not count the
diff: the reviewer states its size.

Standard library only. CI runs it on Python 3.9 and the newest Python 3.
"""

import sys

# No bytecode is written next to the checks, where a link could lead it out of the repo (round 3 of #100).
sys.dont_write_bytecode = True
# Its own directory and checks/ on the path, named explicitly, so that python3 -I, which leaves the script's directory
# out of sys.path, still finds the modules beside it and the modules of the checks it uses.
import os  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "checks"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import argparse  # noqa: E402
import re  # noqa: E402
import stat  # noqa: E402

import registry  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEMPLATE = os.path.join(HERE, "review-brief.md")
REGISTER = os.path.join(ROOT, "register.json")
REPO = "fabian-von-tiedemann/ratchet"
REVIEWERS = ("codex", "gemini")
EFFORTS = ("medium", "high", "xhigh")
SHORT = 12
HEAD = re.compile(r"[0-9a-f]{40}")
NUMBER = re.compile(r"[1-9][0-9]*")
# The rule whose last sentence lists the kinds of finding that block a merge, and how that sentence starts.
CLASSES = "repo.review-classes"
LEAD = "The kinds of finding that block a merge in this repo are: "
# The values a template may name, and its parts, each of which stands once, opened and closed alone on its lines.
VALUES = ("pr", "base", "head", "short_head", "reviewer", "effort", "issues", "plan", "findings", "blocking_kinds")
PARTS = ("gemini", "plan", "findings")
BRACES = re.compile(r"\{\{([^{}]*)\}\}")
NAME = re.compile(r"[a-z_]+")


class Refused(Exception):
    """A refusal: the message names the argument or the file."""


class Parser(argparse.ArgumentParser):
    """argparse, but a missing, unknown or malformed argument is a refusal that exits 1, as every other one does."""

    def error(self, message):
        raise Refused(message)


def regular(path, argument):
    """Refuse unless path is a regular file. A link to one is followed."""
    try:
        mode = os.stat(path).st_mode
    except OSError as error:
        raise Refused("%s %s: %s" % (argument, path, error.strerror or error))
    if not stat.S_ISREG(mode):
        raise Refused("%s %s: not a regular file" % (argument, path))


def read_text(path, name):
    """The text of a regular file, read as strict UTF-8, opened without blocking so a FIFO is refused and not waited
    on, as registry.load_json opens a data file."""
    try:
        handle = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
    except OSError as error:
        raise Refused("%s: cannot be read: %s" % (name, error.strerror or error))
    try:
        if not stat.S_ISREG(os.fstat(handle).st_mode):
            raise Refused("%s: not a regular file" % name)
        chunks = []
        while True:
            chunk = os.read(handle, 65536)
            if not chunk:
                break
            chunks.append(chunk)
    except OSError as error:
        raise Refused("%s: cannot be read: %s" % (name, error.strerror or error))
    finally:
        os.close(handle)
    try:
        return b"".join(chunks).decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise Refused("%s: %s" % (name, registry.not_utf8(error)))


def blocking_kinds(path=REGISTER):
    """The kinds of finding that block a merge, in order, from the last sentence of repo.review-classes in register.json."""
    try:
        register = registry.load_json(path)
    except registry.RegistryError as error:
        raise Refused("register.json: %s" % error)
    own = register.get("own") if isinstance(register, dict) else None
    rows = [row for row in own if isinstance(row, dict) and row.get("key") == CLASSES] if isinstance(own, list) else []
    if len(rows) != 1 or not isinstance(rows[0].get("rule"), str):
        raise Refused("register.json: no one rule of %s in own" % CLASSES)
    rule = rows[0]["rule"]
    if rule.count(LEAD) != 1:
        raise Refused("register.json: the rule of %s does not hold the sentence %r once" % (CLASSES, LEAD.strip()))
    tail = rule.split(LEAD, 1)[1]
    if not tail.endswith(".") or ". " in tail:
        raise Refused("register.json: the sentence that lists the kinds is not the last of the rule of %s" % CLASSES)
    kinds = tail[:-1].split("; ")
    if any(not kind.strip() or kind != kind.strip() for kind in kinds):
        raise Refused("register.json: a kind in the rule of %s is empty or has spaces at its ends" % CLASSES)
    return kinds


def fill(template, values, parts):
    """The template with each kept part's lines and each placeholder's value. values maps a name to its text; parts
    maps each part to whether it is kept. A placeholder in a value is never read: each value is put in once, as text."""
    for found in BRACES.finditer(template):
        inner = found.group(1)
        name = inner[1:] if inner[:1] in ("#", "/") else inner
        if not NAME.fullmatch(name) or name not in (PARTS if inner[:1] in ("#", "/") else VALUES):
            raise Refused("the template: an unknown placeholder {{%s}}" % inner)
    stray = BRACES.sub("", template)
    if "{{" in stray or "}}" in stray:
        raise Refused("the template: a {{ or }} that is not a placeholder")
    lines = template.split("\n")
    for part in PARTS:
        for marker in ("{{#%s}}" % part, "{{/%s}}" % part):
            alone = [line for line in lines if line == marker]
            if len(alone) != 1 or template.count(marker) != 1:
                raise Refused("the template: %s does not stand once, alone on its line" % marker)
    kept, inside = [], None
    for line in lines:
        opened = re.fullmatch(r"\{\{#([a-z_]+)\}\}", line)
        closed = re.fullmatch(r"\{\{/([a-z_]+)\}\}", line)
        if opened:
            if inside is not None:
                raise Refused("the template: the part %s opens inside the part %s" % (opened.group(1), inside))
            inside = opened.group(1)
        elif closed:
            if closed.group(1) != inside:
                raise Refused("the template: {{/%s}} closes no open part" % closed.group(1))
            inside = None
        elif inside is None or parts[inside]:
            kept.append(line)
    text = "\n".join(kept)
    missing = sorted(set(found.group(1) for found in BRACES.finditer(text) if found.group(1) not in values))
    if missing:
        raise Refused("the template: no value for %s" % ", ".join("{{%s}}" % name for name in missing))
    return BRACES.sub(lambda found: values[found.group(1)], text)


def assignment(args):
    """(file name, text) of the assignment, or Refused. Reads the template, register.json and the findings file."""
    if not NUMBER.fullmatch(args.pr):
        raise Refused("--pr %s: not a positive integer" % args.pr)
    if not HEAD.fullmatch(args.head):
        raise Refused("--head %s: not 40 lowercase hex digits" % args.head)
    if not HEAD.fullmatch(args.base):
        raise Refused("--base %s: not 40 lowercase hex digits" % args.base)
    if args.base == args.head:
        raise Refused("--base %s: the same as --head" % args.base)
    if args.reviewer not in REVIEWERS:
        raise Refused("--reviewer %s: not one of %s" % (args.reviewer, ", ".join(REVIEWERS)))
    if args.effort not in EFFORTS:
        raise Refused("--effort %s: not one of %s" % (args.effort, ", ".join(EFFORTS)))
    for issue in args.issue:
        if not NUMBER.fullmatch(issue):
            raise Refused("--issue %s: not a positive integer" % issue)
    if args.plan is not None:
        regular(args.plan, "--plan")
    findings = None
    if args.findings is not None:
        regular(args.findings, "--findings")
        findings = read_text(args.findings, "--findings %s" % args.findings)
        if not findings.strip():
            raise Refused("--findings %s: empty" % args.findings)
    if not os.path.isdir(args.out):
        raise Refused("--out %s: not a directory" % args.out)
    kinds = blocking_kinds()
    values = {
        "pr": args.pr,
        "base": args.base,
        "head": args.head,
        "short_head": args.head[:SHORT],
        "reviewer": args.reviewer,
        "effort": args.effort,
        "issues": "\n".join("  - #%s: https://api.github.com/repos/%s/issues/%s" % (issue, REPO, issue)
                            for issue in args.issue),
        "blocking_kinds": "\n".join("%d. %s" % (number, kind) for number, kind in enumerate(kinds, 1)),
    }
    if args.plan is not None:
        values["plan"] = os.path.abspath(args.plan)
    if findings is not None:
        values["findings"] = findings.rstrip()
    parts = {"gemini": args.reviewer == "gemini", "plan": args.plan is not None, "findings": findings is not None}
    text = fill(read_text(TEMPLATE, "the template maintain/review-brief.md"), values, parts)
    return "%s-%s-%s.md" % (args.pr, args.head[:SHORT], args.reviewer), text


def write_assignment(path, text):
    """Create path with exclusive create and write text, or Refused when it stands already. A file left half written
    by an error is removed."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
    try:
        handle = os.open(path, flags, 0o644)
    except FileExistsError:
        raise Refused("an assignment for this pull request, head and reviewer already stands: %s" % path)
    except OSError as error:
        raise Refused("--out: cannot create %s: %s" % (path, error.strerror or error))
    data = text.encode("utf-8")
    try:
        while data:
            data = data[os.write(handle, data):]
    except OSError as error:
        os.close(handle)
        os.unlink(path)
        raise Refused("--out: cannot write %s: %s" % (path, error.strerror or error))
    os.close(handle)


def main(argv=None):
    parser = Parser(prog="review_brief", allow_abbrev=False, description="Write one review assignment for one pull request, head and "
                                                     "reviewer, and refuse a second one into the same directory.")
    parser.add_argument("--pr", required=True)
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--reviewer", required=True)
    parser.add_argument("--effort", required=True)
    parser.add_argument("--issue", required=True, action="append")
    parser.add_argument("--plan")
    parser.add_argument("--findings")
    parser.add_argument("--out", required=True)
    try:
        args = parser.parse_args(argv)
        name, text = assignment(args)
        path = os.path.join(args.out, name)
        write_assignment(path, text)
    except Refused as refusal:
        print("review_brief: refused: %s. Nothing was written." % refusal)
        return 1
    print("review_brief: wrote %s" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
