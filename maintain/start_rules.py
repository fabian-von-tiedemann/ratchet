#!/usr/bin/env python3
"""Say whether Ratchet uses all of its start rules (issue #72).

    python3 maintain/start_rules.py [ROOT]

Criterion 6 of D-2026-11-19-one-point-oh. ROOT, by default the checkout this script stands in, holds ratchet.json and
register.json. The script reads ratchet.json with registry.load, and register.json with registry.load_json and
check_register.check against that ratchet.json, as checks/check_register.py reads them. The path to each, ROOT and
the file's name, is checked as given with registry.link_problem, as that check checks its paths: one with a part ".."
or that passes through a symbolic link is refused. Then, for each key in "start" in ratchet.json, it says:

1. whether register.json adopts it, copied or by reference;
2. whether its ratchet names a check, that is, starts with "Check: ";
3. for an adopted key that names a check, its status in the register, "built" or "text only for now".

Exit 0: holds. register.json adopts every start key, and each of them that names a check is "built".
Exit 1: does not hold, naming each start key that falls short and why: it is not adopted, or it names a check and is
not "built".
Exit 2: cannot tell. ROOT is empty, or ratchet.json or register.json is missing, has a part ".." or passes through a
symbolic link in its path, is not strict UTF-8, or does not read strictly: a field twice, a start key that is not a
rule, a register that check_register.check refuses.

It does not judge whether a check marked "built" works, or where it is enforced: ratchet.si-harden and each "where"
carry that. It is a report for the maintainer's decision on 1.0, in no required job. It writes nothing and reaches
no network.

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

import check_register  # noqa: E402
import registry  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ("ratchet.json", "register.json")
CHECK = "Check: "
BUILT = "built"
NOTE = ("The report does not judge whether a check marked \"built\" works, or where it is enforced: ratchet.si-harden "
        "and each \"where\" in the register carry that.")


def read(root):
    """(ratchet, register), each read strictly, or (None, problems). root is taken as given: each path is checked with
    registry.link_problem, as check_register.py checks its paths, and then opened by that same path."""
    paths = dict((name, os.path.join(root, name)) for name in FILES)
    problems = []
    for name in FILES:
        link = registry.link_problem(paths[name])
        if link:
            problems.append(link)
        elif not os.path.lexists(paths[name]):
            problems.append("%s: the file is missing" % name)
    if problems:
        return None, problems
    try:
        ratchet = registry.load(paths["ratchet.json"])
    except registry.RegistryError as error:
        return None, str(error).split("\n")
    try:
        register = registry.load_json(paths["register.json"])
    except registry.RegistryError as error:
        return None, ["register.json: %s" % error]
    found, _ = check_register.check(register, ratchet)
    if found:
        return None, ["register.json: %s" % problem for problem in found]
    return (ratchet, register), []


def judge(root):
    """(exit code, verdict, lines). Each line is a start key and what the report says of it, or a problem."""
    files, problems = read(root)
    if problems:
        return 2, "cannot tell", problems
    ratchet, register = files
    by_key = registry.rules_by_key(ratchet)
    adopted = dict((entry["key"], entry) for entry in register["adopted"])
    lines, short = [], []
    taken = checked = built = 0
    for key in ratchet["start"]:
        names = by_key[key]["ratchet"].startswith(CHECK)
        entry = adopted.get(key)
        if entry is None:
            lines.append("%s: not adopted. Falls short: register.json does not adopt it." % key)
            short.append(key)
            continue
        taken += 1
        if not names:
            lines.append("%s: adopted; text only, so it needs no status." % key)
            continue
        checked += 1
        if entry["status"] == BUILT:
            built += 1
            lines.append("%s: adopted; names a check; built." % key)
        else:
            lines.append('%s: adopted; names a check; %s. Falls short: it is not "built".' % (key, entry["status"]))
            short.append(key)
    total = len(ratchet["start"])
    lines.append("%d of the %d start rules are adopted. %d of those name a check, and %d of them are built."
                 % (taken, total, checked, built))
    if short:
        lines.append("Falls short: %s." % ", ".join(short))
        return 1, "does not hold", lines
    return 0, "holds", lines


def main(argv=None):
    parser = argparse.ArgumentParser(description="Say whether register.json adopts every start rule, each that names a "
                                                 "check built. It writes nothing.")
    parser.add_argument("root", nargs="?", default=ROOT, help="the directory that holds ratchet.json and register.json")
    args = parser.parse_args(argv)
    if args.root == "":
        # Refused, never read as the working directory, as check_register.py refuses an empty path.
        print("start_rules: cannot run: ROOT is empty: give a path, or leave it out")
        return 2
    # The path is checked as given, never made absolute first: os.path.abspath would fold "jump/.." away before
    # registry.link_problem sees it, while the file is opened through jump, which may be a link (Codex's review of
    # 6c9793f). check_register.py checks its paths the same way.
    code, verdict, lines = judge(args.root)
    print("start_rules: %s. Criterion 6 of D-2026-11-19-one-point-oh, Ratchet uses all of its start rules: register.json "
          "adopts every key in start in ratchet.json, and each of them that names a check is built:" % verdict)
    for line in lines:
        print("- " + line)
    print(NOTE)
    return code


if __name__ == "__main__":
    sys.exit(main())
