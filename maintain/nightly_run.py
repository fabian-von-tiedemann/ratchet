#!/usr/bin/env python3
"""Fail when today's scheduled run of nightly-scan.yml on main is missing, not completed or not a success.

    GITHUB_REPOSITORY=owner/repo python3 maintain/nightly_run.py

See "nightly_run.py" in maintain/README.md.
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
import re

import registry
import watch_sources

# When nightly-scan.yml starts, hour and minute in UTC. A test holds it to the workflow's schedule.
STARTS = (1, 17)
QUERY = "/actions/workflows/nightly-scan.yml/runs?branch=main&event=schedule&per_page=1"
# The one request path the check builds. Any other is not sent.
PATHS = [re.compile(r"/repos/%s/(?!\.\.?/)%s" % (registry.OWNER, registry.REPOSITORY) + re.escape(QUERY))]
TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


def created(run):
    """When a run was created, or None if the run does not say so in the form GitHub writes."""
    text = run.get("created_at")
    if not isinstance(text, str) or not TIME.fullmatch(text):
        return None
    try:
        return datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return None


def problem(answer, now):
    """Why the answer does not show a scheduled run of today that passed, or None."""
    runs = answer.get("workflow_runs") if isinstance(answer, dict) else None
    if not isinstance(runs, list) or not all(isinstance(run, dict) for run in runs):
        return "the answer is not a list of runs"
    if not runs:
        return "there is no scheduled run on main"
    run = runs[0]
    if run.get("event") != "schedule" or run.get("head_branch") != "main":
        return "the answer holds a run that is not a scheduled run on main"
    at = created(run)
    if at is None or at > now:
        return "the newest scheduled run on main has a time that is malformed or in the future"
    if at < now.replace(hour=STARTS[0], minute=STARTS[1], second=0, microsecond=0):
        return "today's scheduled run is missing: the newest one on main is from %s" % at.strftime("%Y-%m-%d %H:%M")
    if run.get("status") != "completed":
        return "today's scheduled run is not completed"
    if run.get("conclusion") != "success":
        return "today's scheduled run is not a success"
    return None


def main(argv=None, environ=None, http=None, now=None):
    argparse.ArgumentParser(description="Fail when today's scheduled run of nightly-scan.yml on main, in the repository that "
                                        "GITHUB_REPOSITORY names, is missing, not completed or not a success. GITHUB_TOKEN "
                                        "is sent if it is set.").parse_args(argv)
    environ = os.environ if environ is None else environ
    target = environ.get("GITHUB_REPOSITORY") or ""
    try:
        if not watch_sources.TARGET.fullmatch(target) or target.split("/")[1] in (".", ".."):
            raise watch_sources.WatchError("GITHUB_REPOSITORY is not set, or is not of the form owner/repo")
        github = watch_sources.GitHub(http or watch_sources.urllib_http, environ.get("GITHUB_TOKEN") or None, PATHS)
        _, answer = github.get("/repos/%s" % target + QUERY, "reading the newest scheduled run")
        found = problem(answer, now or datetime.datetime.now(datetime.timezone.utc))
    except watch_sources.WatchError as error:
        found = str(error)
    except Exception as error:
        # Only the kind of the error: its text may hold anything.
        found = "an error it does not know, %s" % type(error).__name__
    if found:
        print("nightly_run: FAIL: the nightly secret scan: %s" % found)
        return 1
    print("nightly_run: today's scheduled run of the nightly secret scan passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
