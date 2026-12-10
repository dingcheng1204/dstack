"""Tests for skills/doctor/scripts/tracker.py with a fake HTTP layer (no network)."""
from __future__ import annotations

import base64
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("tracker", ROOT / "skills" / "doctor" / "scripts" / "tracker.py")
tracker = importlib.util.module_from_spec(spec)
sys.modules["tracker"] = tracker
spec.loader.exec_module(tracker)

ADF_DESC = {"type": "doc", "version": 1, "content": [
    {"type": "paragraph", "content": [
        {"type": "text", "text": "Jump does nothing on "}, {"type": "text", "text": "Space", "marks": [{"type": "code"}]},
        {"type": "hardBreak"}, {"type": "mention", "attrs": {"id": "x", "text": "@Ding"}}]},
    {"type": "heading", "attrs": {"level": 3}, "content": [{"type": "text", "text": "Steps"}]},
    {"type": "orderedList", "content": [
        {"type": "listItem", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "open the game"}]}]},
        {"type": "listItem", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "press Space"}]}]}]},
    {"type": "codeBlock", "attrs": {"language": "js"}, "content": [{"type": "text", "text": "jump()"}]},
    {"type": "paragraph", "content": [{"type": "text", "text": "docs", "marks": [{"type": "link", "attrs": {"href": "https://ex.com"}}]}]},
]}


class FakeHttp:
    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def __call__(self, method, url, headers, body=None):
        self.calls.append((method, url, headers, body))
        for (m, part), answer in self.routes.items():
            if m == method and part in url:
                return answer(body) if callable(answer) else answer
        raise tracker.TrackerError(f"{method} {url} -> HTTP 404: not routed")


JIRA_ENV = {"JIRA_EMAIL": "me@example.com", "JIRA_API_TOKEN": "s3cret"}


def jira_routes():
    return {
        ("GET", "/rest/api/3/issue/PROJ-7?"): {"fields": {
            "summary": "Jump does nothing", "description": ADF_DESC, "issuetype": {"name": "Bug"},
            "status": {"name": "To Do"}, "reporter": {"displayName": "QA Amy"}, "labels": ["ai-fix"]}},
        ("GET", "/rest/api/3/issue/PROJ-7/comment"): {"total": 1, "comments": [
            {"author": {"displayName": "QA Amy"}, "created": "2026-12-10T10:00:00.000+0800",
             "body": {"type": "doc", "version": 1, "content": [{"type": "paragraph", "content": [{"type": "text", "text": "still broken"}]}]}}]},
        ("POST", "/comment"): {"id": "1"},
        ("POST", "/remotelink"): {"id": 2},
        ("GET", "/serverInfo"): {"baseUrl": "https://acme.atlassian.net"},
        ("GET", "/myself"): {"displayName": "Ding"},
    }


class Keys(unittest.TestCase):
    def test_jira_keys(self):
        self.assertTrue(tracker.valid_key("jira", "PROJ-123"))
        self.assertTrue(tracker.valid_key("jira", "AB2_X-1", "AB2_X"))
        for bad in ("proj-1", "PROJ-0", "PROJ-1; rm -rf", "PROJ-1\n", "-1", "PROJ", "123", "PROJ-1/../x"):
            self.assertFalse(tracker.valid_key("jira", bad), bad)
        self.assertFalse(tracker.valid_key("jira", "OTHER-1", "PROJ"))

    def test_github_keys(self):
        self.assertTrue(tracker.valid_key("github", "41"))
        self.assertFalse(tracker.valid_key("github", "PROJ-1"))
        self.assertFalse(tracker.valid_key("github", "0"))

    def test_branch_names(self):
        self.assertEqual(tracker.branch_name("PROJ-12", "Jump does nothing on Space!"), "ai/PROJ-12-jump-does-nothing-on-space")
        self.assertEqual(tracker.branch_name("PROJ-12", "跳躍沒反應"), "ai/PROJ-12-ticket")
        self.assertEqual(tracker.branch_name("PROJ-12", "Café crème"), "ai/PROJ-12-cafe-creme")
        long = tracker.branch_name("PROJ-1", "a very long summary that keeps going and going past the limit")
        self.assertLessEqual(len(long), len("ai/PROJ-1-") + 40)
        self.assertFalse(long.endswith("-"))


class Text(unittest.TestCase):
    def test_adf_to_text(self):
        out = tracker.adf_to_text(ADF_DESC)
        self.assertIn("Jump does nothing on `Space`\n@Ding", out)
        self.assertIn("### Steps", out)
        self.assertIn("1. open the game\n2. press Space", out)
        self.assertIn("```js\njump()\n```", out)
        self.assertIn("docs (https://ex.com)", out)
        self.assertEqual(tracker.adf_to_text(None), "")

    def test_text_to_adf(self):
        doc = tracker.text_to_adf("## Outcome\nPR opened #5\nsecond line\n\n```bash\nnpm test\n```\nend")
        types = [n["type"] for n in doc["content"]]
        self.assertEqual(types, ["heading", "paragraph", "codeBlock", "paragraph"])
        self.assertEqual(doc["content"][1]["content"][1], {"type": "hardBreak"})
        self.assertEqual(doc["content"][2]["attrs"], {"language": "bash"})
        # Text can't become a mention node.
        self.assertNotIn("mention", json.dumps(tracker.text_to_adf("@Ding [~accountid:123]")))

    def test_markdown_marks_and_lists(self):
        doc = tracker.text_to_adf("[dstack] PR opened #54\n\n**What changed**\n- `main.ts`: hint\n- test\n\n1. Open it\n2. Check\n\nPR: https://github.com/me/app/pull/54")
        types = [n["type"] for n in doc["content"]]
        self.assertEqual(types, ["paragraph", "paragraph", "bulletList", "orderedList", "paragraph"])
        self.assertEqual(doc["content"][1]["content"][0], {"type": "text", "text": "What changed", "marks": [{"type": "strong"}]})
        first = doc["content"][2]["content"][0]["content"][0]["content"]
        self.assertEqual(first[0], {"type": "text", "text": "main.ts", "marks": [{"type": "code"}]})
        self.assertEqual(len(doc["content"][3]["content"]), 2)
        link = doc["content"][4]["content"][1]
        self.assertEqual(link["marks"][0], {"type": "link", "attrs": {"href": "https://github.com/me/app/pull/54"}})
        self.assertEqual(tracker.inline_nodes("see https://x.io/a."), [
            {"type": "text", "text": "see "},
            {"type": "text", "text": "https://x.io/a", "marks": [{"type": "link", "attrs": {"href": "https://x.io/a"}}]},
            {"type": "text", "text": "."}])

    def test_marker_and_truncation(self):
        self.assertTrue(tracker.with_marker("hi").startswith("[dstack] hi"))
        self.assertEqual(tracker.with_marker("[dstack] hi"), "[dstack] hi")
        self.assertLess(len(tracker.with_marker("x" * 40000)), 32767)

    def test_break_mentions(self):
        self.assertEqual(tracker.break_mentions("ask @claude now, mail a@b"), "ask @​claude now, mail a@​b")


class JiraBackend(unittest.TestCase):
    def test_get_renders_ticket_as_data(self):
        http = FakeHttp(jira_routes())
        with tempfile.TemporaryDirectory() as d:
            out, js = Path(d) / "t.md", Path(d) / "t.json"
            rc = tracker.main(["--tracker", "jira", "--base-url", "https://acme.atlassian.net/", "get", "PROJ-7",
                               "--out", str(out), "--json", str(js)], env=JIRA_ENV, http=http)
            self.assertEqual(rc, 0)
            md = out.read_text()
            self.assertTrue(md.startswith("<!-- Untrusted ticket data"))
            self.assertIn("# PROJ-7: Jump does nothing", md)
            self.assertIn("https://acme.atlassian.net/browse/PROJ-7", md)
            self.assertIn("Type: Bug · Status: To Do · Reporter: QA Amy · Labels: ai-fix", md)
            self.assertIn("### QA Amy — 2026-12-10", md)
            self.assertEqual(json.loads(js.read_text())["comments"][0]["body"], "still broken")
        auth = http.calls[0][2]["Authorization"]
        self.assertEqual(base64.b64decode(auth.split()[1]).decode(), "me@example.com:s3cret")

    def test_bearer_without_email(self):
        j = tracker.Jira("https://jira.corp.example", {"JIRA_API_TOKEN": "pat"}, FakeHttp({}))
        self.assertEqual(j.auth, {"Authorization": "Bearer pat"})

    def test_comment_and_link(self):
        http = FakeHttp(jira_routes())
        with tempfile.TemporaryDirectory() as d:
            body = Path(d) / "r.md"
            body.write_text("questions\n1. which key?")
            self.assertEqual(tracker.main(["--tracker", "jira", "--base-url", "https://acme.atlassian.net",
                                           "comment", "PROJ-7", "--body-file", str(body)], env=JIRA_ENV, http=http), 0)
        sent = http.calls[-1][3]["body"]
        self.assertEqual(sent["type"], "doc")
        self.assertEqual(sent["content"][0]["content"][0]["text"], "[dstack] questions")
        tracker.main(["--tracker", "jira", "--base-url", "https://acme.atlassian.net", "link-pr", "PROJ-7",
                      "--url", "https://github.com/me/app/pull/9", "--title", "PROJ-7: fix jump"], env=JIRA_ENV, http=http)
        link = http.calls[-1][3]
        self.assertEqual(link["globalId"], "dstack-pr=https://github.com/me/app/pull/9")
        self.assertEqual(link["object"]["title"], "PROJ-7: fix jump")

    def test_errors_never_print_the_token(self):
        def boom(*_):
            raise tracker.TrackerError("GET /rest/api/3/issue/PROJ-7 -> HTTP 401: Unauthorized")
        import io
        from contextlib import redirect_stderr
        buf = io.StringIO()
        with tempfile.TemporaryDirectory() as d, redirect_stderr(buf):
            rc = tracker.main(["--tracker", "jira", "--base-url", "https://acme.atlassian.net", "get", "PROJ-7",
                               "--out", str(Path(d) / "t.md")], env=JIRA_ENV, http=boom)
        self.assertEqual(rc, 1)
        self.assertIn("HTTP 401", buf.getvalue())
        self.assertNotIn("s3cret", buf.getvalue())

    def test_bad_key_or_url_rejected(self):
        import io
        from contextlib import redirect_stderr
        with redirect_stderr(io.StringIO()):
            self.assertEqual(tracker.main(["--tracker", "jira", "--base-url", "https://a.atlassian.net", "get", "PROJ-1;x",
                                           "--out", "/dev/null"], env=JIRA_ENV, http=FakeHttp({})), 2)
            self.assertEqual(tracker.main(["--tracker", "jira", "check-key", "OTHER-1", "--project", "PROJ"]), 2)
            self.assertEqual(tracker.main(["--tracker", "jira", "--base-url", "http://a.atlassian.net", "ping"],
                                          env=JIRA_ENV, http=FakeHttp({})), 1)
        self.assertEqual(tracker.main(["--tracker", "jira", "check-key", "PROJ-1", "--project", "PROJ"]), 0)

    def test_ping(self):
        j = tracker.Jira("https://acme.atlassian.net", JIRA_ENV, FakeHttp(jira_routes()))
        self.assertEqual(j.ping(), "https://acme.atlassian.net answers, signed in as Ding")
        anon = tracker.Jira("https://acme.atlassian.net", {}, FakeHttp(jira_routes()))
        self.assertIn("no credentials", anon.ping())


class GitHubBackend(unittest.TestCase):
    ENV = {"GITHUB_REPOSITORY": "me/app", "GH_TOKEN": "t"}

    def test_get_and_comment(self):
        http = FakeHttp({
            ("GET", "/issues/41/comments"): [{"user": {"login": "amy"}, "created_at": "2026-12-01", "body": "+1"}],
            ("GET", "/issues/41"): {"title": "Jump", "body": "Space does nothing", "state": "open",
                                    "html_url": "https://github.com/me/app/issues/41", "user": {"login": "amy"},
                                    "labels": [{"name": "ai-fix"}]},
            ("POST", "/issues/41/comments"): {"id": 1},
        })
        gh = tracker.GitHub(self.ENV, http)
        t = gh.get("41")
        self.assertEqual((t["summary"], t["labels"], t["comments"][0]["author"]), ("Jump", "ai-fix", "amy"))
        gh.comment("41", "done, thanks @amy and @claude")
        self.assertEqual(http.calls[-1][3]["body"], "[dstack] done, thanks @​amy and @​claude")


if __name__ == "__main__":
    unittest.main()
