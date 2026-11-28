"""The form of Ratchet's data files, as maintain/form_age.py and maintain/released_text.py read it (issues #70 and #71).

Not a script: the two import it. The form is three things:

1. ratchet.json: the fields at the top and the fields that at least one rule holds, read with upgrade.load_older and
   compared with upgrade.form_changes.
2. register.json and templates/register.json: the field paths they use, at the top, in a row of "adopted", in its
   "translation" and in a row of "own", the union of the two files, each read strictly with registry.parse_json.
3. A line that is exactly "Changes of form:" in a changelog entry, under which AGENTS.md ("How to write the
   changelog", point 3) lists every change of form.

A reader raises Unreadable, with the name of the file, when what it reads is missing, does not read strictly, or is
not of its kind. It reads only the bytes it is given: where they come from is the caller's.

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

import registry  # noqa: E402
import upgrade  # noqa: E402

MARKER = "Changes of form:"
REGISTERS = ("register.json", "templates/register.json")


class Unreadable(Exception):
    """What the form is read from is missing, does not read strictly, or is not of its kind."""


def ratchet_form(name, data):
    """The ratchet.json of these bytes, read with upgrade.load_older. Raises Unreadable."""
    try:
        return upgrade.load_older(name, data)
    except upgrade.UpgradeError as error:
        raise Unreadable(str(error))


def objects(value, name, where):
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise Unreadable("%s: %s must be a list of objects" % (name, where))
    return value


def register_paths(data, name):
    """The field paths that a register uses: the top fields, and the fields of a row of adopted, of its translation and
    of a row of own. Raises Unreadable when the parts it reads are not of their kind."""
    if not isinstance(data, dict):
        raise Unreadable("%s: the top level must be an object" % name)
    paths = set(data)
    for row in objects(data.get("adopted", []), name, "adopted"):
        paths |= set("adopted[]." + field for field in row)
        if "translation" in row:
            if not isinstance(row["translation"], dict):
                raise Unreadable("%s: a translation must be an object" % name)
            paths |= set("adopted[].translation." + field for field in row["translation"])
    for row in objects(data.get("own", []), name, "own"):
        paths |= set("own[]." + field for field in row)
    return paths


def register_form(read, name):
    """The union of the field paths of the files in REGISTERS. read(path) gives the bytes of one, or raises Unreadable,
    and name(path) names it. The files are read in turn, each parsed before the next is read. Raises Unreadable."""
    paths = set()
    for path in REGISTERS:
        try:
            data = registry.parse_json(read(path))
        except registry.RegistryError as error:
            raise Unreadable("%s: %s" % (name(path), error))
        paths |= register_paths(data, name(path))
    return paths


def lists_change(entry):
    """Whether a changelog entry has a line that is exactly MARKER."""
    return MARKER in entry.split("\n")


def differences(old_ratchet, new_ratchet, old_paths, new_paths):
    """Each difference of form between two ratchet.json files and two sets of register paths, as (part, text): first
    those of ratchet.json, as upgrade.form_changes names them, then the paths that are new, then those that are gone,
    each sorted."""
    found = [("ratchet.json", change) for change in upgrade.form_changes(old_ratchet, new_ratchet)]
    found += [("register.json and templates/register.json", '"%s" is new' % path) for path in sorted(new_paths - old_paths)]
    found += [("register.json and templates/register.json", '"%s" is gone' % path) for path in sorted(old_paths - new_paths)]
    return found
