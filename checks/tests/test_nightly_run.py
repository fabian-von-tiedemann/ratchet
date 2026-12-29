"""maintain/nightly_run.py is red unless today's scheduled run of the nightly scan passed, and the two workflows keep the
form that was reviewed (#335).

    python3 -m unittest discover -s checks/tests -v

The API is a fake that filters runs as GitHub does. No test reaches the network. Standard library only.
"""

import contextlib
import datetime
import io
import json
import os
import re
import sys
import unittest
import urllib.parse
from unittest import mock

# The scripts stand one directory up, in checks/ (#378).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # checks/

import testing  # noqa: E402

# The scripts of Ratchet's own maintenance stand in maintain/, beside checks/ (D-2026-11-27-maintain-apart).
sys.path.insert(0, testing.MAINTAIN)
import nightly_run  # noqa: E402
import watch_sources  # noqa: E402
from test_release import workflow_code, workflow_text  # noqa: E402

WORKFLOWS = os.path.join(os.path.dirname(HERE), ".github", "workflows")
RUNS = "https://api.github.com/repos/example/ratchet/actions/workflows/nightly-scan.yml/runs"
# When the watch runs in the tests: some minutes late on a Tuesday.
NOW = datetime.datetime(2026, 12, 22, 6, 25, 3, tzinfo=datetime.timezone.utc)
PASSED = "nightly_run: today's scheduled run of the nightly secret scan passed\n"
FAIL = "nightly_run: FAIL: the nightly secret scan: "
MISSING = FAIL + "today's scheduled run is missing: the newest one on main is from "


def run(at, conclusion="success", status="completed", event="schedule", branch="main"):
    return {"created_at": at, "conclusion": conclusion, "status": status, "event": event, "head_branch": branch}


class FakeGitHub:
    """Answers with the runs that match the query, in the order given, the newest first. answer, if set, is given instead."""

    def __init__(self, *runs, answer=None):
        self.runs, self.answer, self.calls = runs, answer, []

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url, headers.get("Authorization"), body))
        if isinstance(self.answer, Exception):
            raise self.answer
        if self.answer is not None:
            return self.answer
        path, _, query = url.partition("?")
        query = {key: values[0] for key, values in urllib.parse.parse_qs(query, strict_parsing=True).items()}
        found = [each for each in self.runs if path == RUNS and query.get("event", each["event"]) == each["event"]
                 and query.get("branch", each["head_branch"]) == each["head_branch"]]
        return 200, json.dumps({"total_count": len(found), "workflow_runs": found[:int(query["per_page"])]}).encode("utf-8")


class Freshness(unittest.TestCase):
    def check(self, github, now=NOW, target="example/ratchet"):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            status = nightly_run.main([], {"GITHUB_REPOSITORY": target, "GITHUB_TOKEN": "a-token"}, github, now)
        return status, output.getvalue()

    def assertRed(self, output, github, now=NOW):
        self.assertEqual(self.check(github, now), (1, output))

    def test_a_scheduled_run_of_today_that_passed_passes(self):
        for at in ("2026-12-22T01:17:00Z", "2026-12-22T01:31:40Z", "2026-12-22T05:59:59Z"):
            with self.subTest(at=at):
                github = FakeGitHub(run(at), run("2026-12-21T01:20:00Z", "failure"))
                self.assertEqual(self.check(github), (0, PASSED))
                self.assertEqual(github.calls, [("GET", RUNS + "?branch=main&event=schedule&per_page=1", "Bearer a-token", None)])

    def test_a_missed_night_is_red_that_day_and_green_after_the_next_good_one(self):
        # The run of the 22nd never came. The one before it is 29 hours old when the watch looks.
        before = run("2026-12-21T01:20:00Z")
        self.assertRed(MISSING + "2026-12-21 01:20\n", FakeGitHub(before))
        after = FakeGitHub(run("2026-12-23T01:20:00Z"), before)
        self.assertEqual(self.check(after, NOW + datetime.timedelta(days=1)), (0, PASSED))

    def test_a_run_from_before_the_scan_starts_today_is_not_todays(self):
        self.assertRed(MISSING + "2026-12-22 01:16\n", FakeGitHub(run("2026-12-22T01:16:59Z")))

    def test_no_run_at_all_is_red(self):
        self.assertRed(FAIL + "there is no scheduled run on main\n", FakeGitHub())

    def test_a_run_that_did_not_pass_is_red(self):
        for conclusion in ("failure", "cancelled", "timed_out", "skipped", "neutral", None):
            with self.subTest(conclusion=conclusion):
                self.assertRed(FAIL + "today's scheduled run is not a success\n", FakeGitHub(run("2026-12-22T01:20:00Z", conclusion)))
        for status in ("in_progress", "queued"):
            with self.subTest(status=status):
                self.assertRed(FAIL + "today's scheduled run is not completed\n", FakeGitHub(run("2026-12-22T01:20:00Z", None, status)))

    def test_a_run_by_hand_or_on_another_branch_does_not_hide_a_scheduled_failure_or_a_missed_night(self):
        for good in (run("2026-12-22T05:00:00Z", event="workflow_dispatch"), run("2026-12-22T05:00:00Z", branch="other")):
            with self.subTest(good=good):
                self.assertRed(FAIL + "today's scheduled run is not a success\n", FakeGitHub(good, run("2026-12-22T01:20:00Z", "failure")))
                self.assertRed(MISSING + "2026-12-21 01:20\n", FakeGitHub(good, run("2026-12-21T01:20:00Z")))
                # An answer that holds it although it was not asked for is refused.
                self.assertRed(FAIL + "the answer holds a run that is not a scheduled run on main\n",
                               FakeGitHub(answer=(200, json.dumps({"workflow_runs": [good]}).encode("utf-8"))))

    def test_a_time_that_is_malformed_or_in_the_future_is_red(self):
        for at in (None, 5, "", "2026-12-22", "2026-12-22T01:20:00", "2026-12-22T01:20:00+00:00", "2026-13-22T01:20:00Z",
                   "2026-12-22T01:20:00Z\n::error::x", "2026-12-22T06:25:04Z", "2026-12-23T01:20:00Z"):
            with self.subTest(at=at):
                self.assertRed(FAIL + "the newest scheduled run on main has a time that is malformed or in the future\n",
                               FakeGitHub(run(at)))

    def test_an_error_of_the_api_is_red_and_nothing_from_it_is_printed(self):
        text = "\n::error::text"
        what = FAIL + "reading the newest scheduled run"
        for answer, said in (((403, text.encode("utf-8")), what + " gave 403\n"), ((404, b"{}"), what + " gave 404\n"),
                             ((200, text.encode("utf-8")), what + " gave an answer that is not JSON\n"),
                             (OSError(text), what + " failed before an answer came\n"),
                             (KeyError(text), FAIL + "an error it does not know, KeyError\n")):
            with self.subTest(said=said):
                self.assertRed(said, FakeGitHub(answer=answer))
        for answer in ([], None, {}, {"workflow_runs": None}, {"workflow_runs": ["text"]}):
            with self.subTest(answer=answer):
                self.assertRed(FAIL + "the answer is not a list of runs\n", FakeGitHub(answer=(200, json.dumps(answer).encode("utf-8"))))

    def test_a_repository_that_is_not_owner_and_repo_is_red_and_sends_nothing(self):
        for target in ("", "ratchet", "example/..", "example/ratchet?x"):
            with self.subTest(target=target):
                github = FakeGitHub(run("2026-12-22T01:20:00Z"))
                self.assertEqual(self.check(github, target=target),
                                 (1, FAIL + "GITHUB_REPOSITORY is not set, or is not of the form owner/repo\n"))
                self.assertEqual(github.calls, [])

    def test_the_transport_is_the_one_of_watch_sources(self):
        with mock.patch.object(watch_sources, "urllib_http", FakeGitHub(run("2026-12-22T01:20:00Z"))):
            self.assertEqual(self.check(None), (0, PASSED))


class Workflows(unittest.TestCase):
    """Each workflow without its comments and blank lines is exactly what was reviewed, so a run on another schedule or
    with other rights, a checkout or a fetch that reads less, a step that no longer runs after one that failed or that may
    fail unseen, and a job that is gone, each turn a test red. The checkout may be moved to another pinned commit."""

    CHECKOUT = ["      - uses: actions/checkout@<commit> # v<version>", "        with:", "          persist-credentials: false"]

    def code(self, name):
        with open(os.path.join(WORKFLOWS, name), "rb") as handle:
            lines = workflow_code(workflow_text(handle.read()))
        return [re.sub(r"@[0-9a-f]{40} # v[0-9]+(?:\.[0-9]+)*\Z", "@<commit> # v<version>", line) for line in lines]

    def test_the_nightly_scan_is_the_reviewed_form(self):
        self.assertEqual(self.code("nightly-scan.yml"), [
            "name: nightly-scan",
            "on:",
            "  schedule:",
            '    - cron: "%d %d * * *"' % (nightly_run.STARTS[1], nightly_run.STARTS[0]),
            "  workflow_dispatch:",
            "permissions:",
            "  contents: read",
            "  issues: read",
            "  pull-requests: read",
            "concurrency:",
            "  group: nightly-scan",
            "  cancel-in-progress: false",
            "jobs:",
            "  scan:",
            "    runs-on: ubuntu-24.04",
            "    timeout-minutes: 15",
            "    steps:",
        ] + self.CHECKOUT + [
            "          fetch-depth: 0",
            "      - name: The tree holds no key or token",
            "        if: always()",
            "        run: python3 checks/secret_scan.py",
            "      - name: Fetch the head of every pull request",
            "        if: always()",
            '        run: git fetch --quiet origin "+refs/pull/*/head:refs/pull/*/head"',
            "      - name: The history holds no key or token",
            "        if: always()",
            "        run: python3 checks/secret_scan.py --history",
            "      - name: The text of issues, pull requests and comments holds no key or token",
            "        if: always()",
            "        env:",
            "          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}",
            "        run: python3 maintain/scan_posts.py",
        ])

    def test_the_source_watch_runs_the_freshness_check_in_a_job_of_its_own(self):
        self.assertEqual(self.code("watch-sources.yml"), [
            "name: watch-sources",
            "on:",
            "  schedule:",
            '    - cron: "17 6 * * *"',
            "  workflow_dispatch:",
            "permissions:",
            "  contents: read",
            "  issues: write",
            "concurrency:",
            "  group: watch-sources",
            "  cancel-in-progress: false",
            "jobs:",
            "  watch:",
            "    runs-on: ubuntu-latest",
            "    timeout-minutes: 5",
            "    steps:",
        ] + self.CHECKOUT + [
            "      - name: Tell when a pinned source has moved",
            "        env:",
            "          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}",
            "        run: python3 maintain/watch_sources.py --data sources.json",
            "  nightly:",
            "    runs-on: ubuntu-24.04",
            "    timeout-minutes: 5",
            "    permissions:",
            "      actions: read",
            "    steps:",
        ] + self.CHECKOUT + [
            "      - name: Tell when today's nightly secret scan is missing or did not pass",
            "        env:",
            "          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}",
            "        run: python3 maintain/nightly_run.py",
        ])


if __name__ == "__main__":
    unittest.main()
