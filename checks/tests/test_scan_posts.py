"""maintain/scan_posts.py finds a value in each text it reads, and a decision that names no file (#379), and prints nothing
from an answer (#335).

    python3 -m unittest discover -s checks/tests -v

The API is a fake that answers in pages as the GitHub REST API does and records every call. No test reaches the
network: the transport is watch_sources.py's, and its tests are in test_watch_sources.py. Every value of a kind is built
when the test runs, by test_secret_scan.py's own functions. Standard library only.
"""

import contextlib
import datetime
import io
import json
import os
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
import scan_posts  # noqa: E402
import watch_sources  # noqa: E402
from test_secret_scan import SUBTYPES, sha, value  # noqa: E402

TARGET = "example/ratchet"
REPO = "https://api.github.com/repos/" + TARGET
PAGE = "https://github.com/" + TARGET
SECRET = value(SUBTYPES[0], seed=1)
TOKEN = value(SUBTYPES[3], seed=2)
FOUND = "github-token, sha256 " + sha(SECRET)
FILED = "D-2026-12-29-tests-apart"
NOW = datetime.datetime(2027, 1, 10, 12, 0, 0, tzinfo=datetime.timezone.utc)


def issue(number, title="A title", body="A body", state="open", **more):
    return dict({"number": number, "title": title, "body": body, "state": state}, **more)


def comment(number, under, body="A comment"):
    return {"id": number, "body": body, "issue_url": "%s/issues/%d" % (REPO, under)}


def review_comment(number, under, body="A comment"):
    return {"id": number, "body": body, "pull_request_url": "%s/pulls/%d" % (REPO, under)}


class FakeGitHub:
    """Answers the three lists in pages, the open issues only unless every state is asked for, as GitHub does. fail maps
    (the list, the page) to an answer, or to an error to raise."""

    def __init__(self, issues=(), comments=(), reviews=(), fail=None):
        self.lists = {"/issues": list(issues), "/issues/comments": list(comments), "/pulls/comments": list(reviews)}
        self.fail = fail or {}
        self.calls = []

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url, dict(headers), body))
        path, _, query = url[len(REPO):].partition("?")
        query = {key: values[0] for key, values in urllib.parse.parse_qs(query, strict_parsing=True).items()}
        size, page = int(query["per_page"]), int(query["page"])
        if (path, page) in self.fail:
            outcome = self.fail[(path, page)]
            if isinstance(outcome, Exception):
                raise outcome
            return outcome
        records = [each for each in self.lists[path] if path != "/issues" or query.get("state", "open") in ("all", each.get("state", "open"))]
        return 200, json.dumps(records[(page - 1) * size:page * size]).encode("utf-8")


class Base(unittest.TestCase):
    def scan(self, github, target=TARGET, token=TOKEN, now=None):
        environ = {key: text for key, text in (("GITHUB_REPOSITORY", target), ("GITHUB_TOKEN", token)) if text is not None}
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            status = scan_posts.main([], environ, github, now)
        for text in (SECRET, TOKEN, "::", "##["):
            self.assertNotIn(text, output.getvalue())
        return status, output.getvalue()

    def assertScan(self, status, output, github, **given):
        self.assertEqual(self.scan(github, **given), (status, output))


class Finds(Base):
    def test_a_value_in_each_text_is_found_and_named_by_a_link_its_kind_and_its_sha256(self):
        text = "Use %s now" % SECRET
        for where, lists in (("issues/7: the title", {"issues": [issue(7, title=text)]}),
                             ("issues/7: the body", {"issues": [issue(7, body=text)]}),
                             ("issues/7#issuecomment-5000000001: the body", {"comments": [comment(5000000001, 7, text)]}),
                             ("pull/8#discussion_r5000000002: the body", {"reviews": [review_comment(5000000002, 8, text)]})):
            with self.subTest(where=where):
                status, output = self.scan(FakeGitHub(**lists))
                self.assertEqual(status, 1, output)
                self.assertEqual(output.split("\n")[0], "scan_posts: %s/%s: %s" % (PAGE, where, FOUND))
                self.assertIn("scan_posts: FAIL: 1 finding(s) in ", output)

    def test_a_closed_issue_and_a_merged_pull_request_are_read(self):
        for state in ("closed", "open"):
            with self.subTest(state=state):
                status, output = self.scan(FakeGitHub([issue(7, body=SECRET, state=state, pull_request={"merged_at": "2026-12-01"})]))
                self.assertEqual(status, 1, output)

    def test_a_value_on_the_second_page_of_each_list_is_found(self):
        for lists in ({"issues": [issue(n) for n in range(1, 101)] + [issue(101, body=SECRET)]},
                      {"comments": [comment(n, 1) for n in range(1, 101)] + [comment(101, 1, SECRET)]},
                      {"reviews": [review_comment(n, 1) for n in range(1, 101)] + [review_comment(101, 1, SECRET)]}):
            with self.subTest(list=list(lists)):
                status, output = self.scan(FakeGitHub(**lists))
                self.assertEqual(status, 1, output)
                self.assertIn(FOUND, output)

    def test_a_page_with_fewer_records_than_asked_for_does_not_end_a_list(self):
        github = FakeGitHub([issue(1)], fail={("/issues", 2): (200, json.dumps([issue(2, body=SECRET)]).encode("utf-8"))})
        self.assertEqual(self.scan(github)[0], 1)

    def test_nothing_found_passes_and_says_how_much_was_read(self):
        github = FakeGitHub([issue(1), issue(2)], [comment(5, 1)])
        self.assertScan(0, "scan_posts: 2 issues and pull requests, 1 comments, 0 comments in diffs read, nothing found\n", github)
        self.assertEqual({(method, headers["Authorization"], body) for method, _, headers, body in github.calls},
                         {("GET", "Bearer " + TOKEN, None)})

    def test_a_body_that_is_null_is_skipped(self):
        github = FakeGitHub([issue(1, body=None)], [comment(5, 1, None)], [review_comment(6, 1, None)])
        self.assertEqual(self.scan(github)[0], 0)

    def test_a_text_that_is_not_valid_unicode_is_read(self):
        self.assertEqual(self.scan(FakeGitHub([issue(1, body="\ud800 " + SECRET)]))[0], 1)


class CannotRun(Base):
    def test_a_record_of_another_form_cannot_run(self):
        def without(record, field):
            return {key: each for key, each in record.items() if key != field}

        issues = [without(issue(7), "body"), without(issue(7), "title"), issue(7, title=None), issue(7, body=5), "text"]
        issues += [issue(number) for number in (None, "7", True, 0, -1, 7.5, SECRET)]
        comments = [without(comment(5, 7), "body"), without(comment(5, 7), "issue_url"), dict(comment(5, 7), id="5"),
                    dict(comment(5, 7), issue_url=REPO + "/issues/7/" + SECRET), dict(comment(5, 7), issue_url="https://example.com/issues/7")]
        cases = [{"fail": {("/issues", 1): (200, json.dumps([record]).encode("utf-8"))}} for record in issues]
        cases += [{"comments": [record]} for record in comments]
        cases += [{"reviews": [dict(review_comment(5, 7), pull_request_url=REPO + "/issues/7")]}]
        for case in cases:
            with self.subTest(case=str(case)):
                status, output = self.scan(FakeGitHub(**case))
                self.assertEqual(status, 2, output)
                self.assertTrue(output.startswith("scan_posts: cannot run: "), output)
                self.assertNotIn("an error it does not know", output)

    def test_an_answer_that_is_not_a_list_cannot_run(self):
        for answer in ({"message": SECRET}, None, "text", {}):
            with self.subTest(answer=answer):
                self.assertScan(2, "scan_posts: cannot run: page 1 of the comments is not a list of records\n",
                                FakeGitHub(fail={("/issues/comments", 1): (200, json.dumps(answer).encode("utf-8"))}))

    def test_a_page_that_fails_cannot_run_and_nothing_from_the_answer_is_printed(self):
        text = "\n::error::%s ##[error]%s\n" % (SECRET, SECRET)
        for path, what in (("/issues", "issues and pull requests"), ("/issues/comments", "comments"), ("/pulls/comments", "comments in diffs")):
            for page in (1, 2):
                for outcome, said in (((500, text.encode("utf-8")), " gave 500"), ((302, b"[]"), " gave 302"),
                                      ((200, text.encode("utf-8")), " gave an answer that is not JSON"),
                                      (OSError(text), " failed before an answer came")):
                    with self.subTest(path=path, page=page, said=said):
                        github = FakeGitHub([issue(1)], [comment(5, 1)], [review_comment(6, 1)], fail={(path, page): outcome})
                        self.assertScan(2, "scan_posts: cannot run: reading page %d of the %s%s\n" % (page, what, said), github)

    def test_an_error_the_scan_does_not_know_is_named_by_its_kind_only(self):
        self.assertScan(2, "scan_posts: cannot run: an error it does not know, KeyError\n",
                        FakeGitHub(fail={("/issues", 1): KeyError(SECRET)}))

    def test_a_list_with_more_pages_than_the_scan_reads_cannot_run(self):
        with mock.patch.object(scan_posts, "PAGES", 1):
            self.assertScan(2, "scan_posts: cannot run: the list of issues and pull requests goes on after page 1, and the scan "
                               "reads no further\n", FakeGitHub([issue(number) for number in range(1, 102)]))

    def test_a_list_that_ends_on_the_last_page_read_passes_and_one_record_more_cannot_run(self):
        # #344: a list that ended on page 100 was reported as going on after it.
        for count in (9900, 9901, 10000):
            with self.subTest(count=count):
                self.assertScan(0, "scan_posts: %d issues and pull requests, 0 comments, 0 comments in diffs read, nothing found\n" % count,
                                FakeGitHub([issue(number) for number in range(1, count + 1)]))
        self.assertScan(2, "scan_posts: cannot run: the list of issues and pull requests goes on after page 100, and the scan "
                           "reads no further\n", FakeGitHub([issue(number) for number in range(1, 10002)]))

    def test_a_value_in_the_last_record_of_the_last_page_read_is_found(self):
        github = FakeGitHub([issue(number) for number in range(1, 10000)] + [issue(10000, body=SECRET)])
        status, output = self.scan(github)
        self.assertEqual(status, 1, output)
        self.assertEqual(output.split("\n")[0], "scan_posts: %s/issues/10000: the body: %s" % (PAGE, FOUND))

    def test_the_page_after_the_last_one_read_must_be_an_empty_list(self):
        goes_on = "the list of issues and pull requests goes on after page 1, and the scan reads no further"
        form = "page 2 of the issues and pull requests is not a list of records"
        for answer, said in (((200, json.dumps([issue(2)]).encode("utf-8")), goes_on), ((200, b"null"), form), ((200, b"{}"), form),
                             ((500, b"[]"), "reading page 2 of the issues and pull requests gave 500")):
            with self.subTest(said=said, answer=answer):
                with mock.patch.object(scan_posts, "PAGES", 1):
                    self.assertScan(2, "scan_posts: cannot run: %s\n" % said, FakeGitHub([issue(1)], fail={("/issues", 2): answer}))

    def test_a_repository_that_is_not_owner_and_repo_cannot_run_and_sends_nothing(self):
        for target in (None, "", "ratchet", "example/..", "example/ratchet/issues", "example/ratchet?x", SECRET):
            with self.subTest(target=target):
                github = FakeGitHub()
                self.assertScan(2, "scan_posts: cannot run: GITHUB_REPOSITORY is not set, or is not of the form owner/repo\n",
                                github, target=target)
                self.assertEqual(github.calls, [])


class Decisions(Base):
    """#379: a decision was written in a post, and no file in decisions/ held it."""

    def post(self, body, association="COLLABORATOR", created="2027-01-01T00:00:00Z", **more):
        return issue(7, body=body, author_association=association, created_at=created, **more)

    def assertStatus(self, status, body, now=NOW, **given):
        found, output = self.scan(FakeGitHub([self.post(body, **given)]), now=now)
        self.assertEqual(found, status, output)
        return output

    def test_each_phrase_is_red_and_passes_with_a_file_named_in_its_paragraph(self):
        phrases = ["Not now (D).", "decided by the maintainer", "Decision by the maintainer", "THE MAINTAINER DECIDED it",
                   "The maintainer\ndecided it", "The maintainer said  yes"]
        phrases += ["the maintainer " + verb for verb in ("decided", "said yes", "chose", "agreed", "has decided", "has said yes",
                                                         "has chosen", "has agreed")]
        for phrase in phrases:
            with self.subTest(phrase=phrase):
                self.assertStatus(1, "Thanks. %s on Monday." % phrase)
                self.assertStatus(0, "Thanks. %s on Monday (`%s`)." % (phrase, FILED))
        for text in ("(d)", "The maintainer reads every change", "They decided it", "the maintainer decides"):
            with self.subTest(text=text):
                self.assertStatus(0, text)

    def test_only_an_id_with_a_file_in_the_same_paragraph_names_the_file(self):
        told = "The maintainer decided it."
        for body in (told + "\n\n" + FILED, FILED + "\r\n\r\n" + told, FILED + "\r\r" + told, FILED + "\n \t\n" + told, told + " " + FILED + "\n\n" + told,
                     told + " D-2026-12-29-no-such-file", told + " x" + FILED, told + " " + FILED + "-and-more"):
            with self.subTest(body=body):
                self.assertStatus(1, body)
        for body in (told + "\n" + FILED, told + "\r\n" + FILED, told + " D-2026-12-29-no-such-file, " + FILED, told + " " + FILED.replace("-", "\\-"),
                     told + " [file](https://example.com/decisions/%s.md)" % FILED):
            with self.subTest(body=body):
                self.assertStatus(0, body)

    def test_the_author_the_first_day_and_the_seven_days_have_two_sides(self):
        told = "The maintainer decided it."
        for association in ("OWNER", "COLLABORATOR"):
            self.assertStatus(1, told, association=association)
        for association in ("MEMBER", "CONTRIBUTOR", "FIRST_TIME_CONTRIBUTOR", "FIRST_TIMER", "MANNEQUIN", "NONE"):
            self.assertStatus(0, told, association=association)
        for status, created in ((0, "2026-12-19T23:59:59Z"), (1, "2026-12-20T00:00:00Z"), (1, "2027-01-03T12:00:00Z"),
                                (0, "2027-01-03T12:00:01Z")):
            with self.subTest(created=created):
                self.assertStatus(status, told, created=created)

    def test_an_author_or_a_time_of_another_form_cannot_run(self):
        for given in ({"association": None}, {"association": "collaborator"}, {"association": ["OWNER"]}, {"created": None},
                      {"created": "2027-01-01"}, {"created": "2027-13-01T00:00:00Z"}):
            with self.subTest(given=given):
                output = self.assertStatus(2, "The maintainer decided it. " + SECRET, **given)
                self.assertIn("issues/7 has an author_association or a created_at of a form the scan does not know", output)

    def test_each_list_is_read_a_post_is_named_once_and_a_key_beside_it_is_still_found(self):
        body = "The maintainer decided it. Unprinted.\n\nNot now (D). %s" % SECRET
        more = {"author_association": "OWNER", "created_at": "2027-01-01T00:00:00Z"}
        github = FakeGitHub([self.post(body)], [dict(comment(5, 7, body), **more)], [dict(review_comment(6, 8, body), **more)])
        status, output = self.scan(github, now=NOW)
        self.assertEqual(status, 1, output)
        for where in ("issues/7", "issues/7#issuecomment-5", "pull/8#discussion_r6"):
            self.assertEqual(output.count("scan_posts: %s/%s: a paragraph tells of a decision and names no file" % (PAGE, where)), 1, output)
            self.assertIn("%s/%s: the body: %s" % (PAGE, where, FOUND), output)
        self.assertIn("scan_posts: FAIL: 3 finding(s) in ", output)
        self.assertIn("scan_posts: FAIL: 3 post(s) in ", output)
        self.assertNotIn("Unprinted", output)


class Transport(Base):
    def test_only_the_three_lists_are_requested_and_no_other_path_is_sent(self):
        github = FakeGitHub()
        self.scan(github)
        tail = "sort=created&direction=asc&per_page=100&page=1"
        self.assertEqual([url for _, url, _, _ in github.calls],
                         [REPO + "/issues?state=all&" + tail, REPO + "/issues/comments?" + tail, REPO + "/pulls/comments?" + tail])
        client = watch_sources.GitHub(github, None, scan_posts.PATHS)
        for path in ("/issues", "/issues/7", "/issues?state=all&" + tail + "0000", "/issues/comments?" + tail + "&x=1"):
            with self.subTest(path=path):
                with self.assertRaises(watch_sources.WatchError):
                    client.get("/repos/" + TARGET + path, "reading a thing")
        self.assertEqual(len(github.calls), 3)

    def test_the_transport_is_the_one_of_watch_sources(self):
        github = FakeGitHub([issue(7, body=SECRET)])
        with mock.patch.object(watch_sources, "urllib_http", github):
            self.assertEqual(self.scan(None)[0], 1)


if __name__ == "__main__":
    unittest.main()
