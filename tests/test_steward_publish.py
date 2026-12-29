"""Tests for tools/steward_publish.py and its workflow job: one comment per item and nothing else."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import harness_lib as hl  # noqa: E402
import steward_inventory as inv  # noqa: E402
import steward_publish as pub  # noqa: E402
import steward_record as rec  # noqa: E402
from test_steward_inventory import HEAD, NOW, ORG, PERSON, REPO, FakeGitHub  # noqa: E402

BASE = f"/repos/{ORG}/{REPO}"
BOT = "openamrobot-steward[bot]"
FLOW = yaml.safe_load((ROOT / ".github" / "workflows" / "steward-bedrock.yml").read_text(encoding="utf-8"))
JOB = FLOW["jobs"]["publish"]


class Writer(pub.CommentsOnly):
    def __init__(self, status=201):
        self.sent = []

        def transport(method, url, body):
            self.sent.append((method, url.replace("https://api.github.com", ""), body))
            return status, {}, {"html_url": "https://github.com/c/1", "message": "refused"}
        super().__init__(token="", transport=transport)


class Publish(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp, self.fake = Path(folder.name), FakeGitHub()
        self.pr = self.fake.add_pr(1, state="open")
        self.fake.add_issue(2, state="open")
        self.issue = self.fake.routes[f"{BASE}/issues"][-1]
        self.fake.routes.update({BASE: {"private": False}, f"{BASE}/issues/2": self.issue})
        self.records = {row["number"]: rec.save(self.record(kind, row), self.tmp / "records")
                        for kind, row in (("pr", self.pr), ("issue", self.issue))}

    def record(self, kind, row, planned="comment-only", comment="Current: the author decides. @someone fixes #7"):
        revision = inv.revision(row["title"], row["body"])
        item = {"repository": REPO, "kind": kind, "number": row["number"], "url": row["html_url"], "revision": revision,
                "cycles": 1, **({"head_sha": HEAD} if kind == "pr" else {})}
        record = rec.new(rec.run_info(NOW, "R"), item)
        rec.add_step(record, "queue", "queued", [], NOW)
        rec.add_step(record, "snapshot", "frozen", [], NOW)
        rec.add_step(record, "judge", "ok", [], NOW, answer={"class": "current", "comment": comment}, calls=[])
        return rec.add_gate(record, {"action": "none", "planned_action": planned, "reasons": ["r"]}, NOW)

    def run_it(self, *more, writer=None, env=None, bot=BOT):
        writer = writer or Writer()
        env = {**pub.SWITCHES, "STEWARD_BOT_NAME": "", "AUTOPILOT_STOP_REPOS": "",
               "STEWARD_BLOCKED_TERMS": "private example", **(env or {})}
        with mock.patch.dict("os.environ", env), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            code = pub.main(["--records", str(self.tmp / "records"), "--out", str(self.tmp / "out"), "--run-url", "https://run",
                             "--bot", bot, *more], gh=self.fake.client(), writer=writer)
        path = self.tmp / "out" / "receipts.json"
        rows = {row["number"]: row for row in json.loads(path.read_text())} if path.exists() else {}
        return code, rows, writer.sent

    def test_the_test_result_is_a_fixed_line(self):
        def body(files=(), **found):
            record = self.record("pr", self.pr)
            record["facts"]["files"] = list(files)
            if found:
                rec.add_step(record, "proof", "ran", [], NOW, result=dict({"tests_lost": []}, **found))
            return pub.comment_body(record, "https://run")[0]
        good, bad = {"result": "PASS", "tests_executed": 29}, {"result": "FAIL", "tests_executed": 58}
        self.assertIn("**Tests:** NOT RUN by the Steward", body())
        text = body(default=good, merged=good)
        self.assertIn("default branch PASS (29 tests), with this pull request merged PASS (29 tests).", text)
        self.assertNotIn("check that change first", text)
        self.assertTrue(inv.REVIEW_MARKER.match(text))
        text = body(default=good, merged=bad, tests_lost=["@evil"])
        self.assertIn("merged FAIL.", text)
        self.assertNotIn("58", text)
        text = body(["tools/verify.sh"], default=good, merged=good, tests_lost=["@evil test"])
        self.assertIn("no longer run: 1. This pull request can change how the tests are run", text)
        self.assertNotIn("evil", text)
        self.assertNotIn("**Tests", pub.comment_body(self.record("issue", self.issue), "https://run")[0])

    def test_one_comment_per_item_with_the_marker_the_inventory_reads(self):
        code, rows, sent = self.run_it("--apply")
        self.assertEqual((code, rows[1]["result"], rows[2]["result"]), (0, "posted", "posted"))
        self.assertEqual({path for _, path, _ in sent}, {f"{BASE}/issues/1/comments", f"{BASE}/issues/2/comments"})
        body = next(body["body"] for _, path, body in sent if "/issues/1/" in path)
        own = {"body": body, "created_at": "2026-12-24T00:00:00Z", "user": {"type": "Bot", "login": BOT}}
        facts = inv.comment_facts([own], BOT)
        self.assertEqual((facts["cycles"], facts["last_review"]["state_id"]), (2, HEAD))
        self.assertNotIn("@someone", body)                  # nobody is mentioned
        self.assertNotIn("fixes #7", body)                  # and nothing is closed
        self.assertIn("people decide", body)

    def test_the_next_review_edits_the_same_comment_and_never_one_by_somebody_else(self):
        marker = pub.MARKER.format(head=HEAD, cls="current", cycle=1)
        old = "2020-01-01T00:00:00Z"
        self.fake.history(1, comments=[
            {"id": 5, "body": marker, "created_at": old, "user": {"type": "Bot", "login": BOT}},
            {"id": 6, "body": marker, "created_at": old, "user": PERSON},
            {"id": 7, "body": marker, "created_at": old, "user": {"type": "Bot", "login": "other[bot]"}}])
        _, _, sent = self.run_it("--apply")
        self.assertEqual([(m, p) for m, p, _ in sent if m == "PATCH"], [("PATCH", f"{BASE}/issues/comments/5")])
        self.assertEqual(sum("/issues/1/" in path for _, path, _ in sent), 0)

    def test_nothing_is_written_without_apply_or_with_any_switch_off(self):
        _, rows, sent = self.run_it()
        self.assertEqual((rows[1]["result"], sent), ("planned", []))
        for name in pub.SWITCHES:
            _, rows, sent = self.run_it("--apply", env={name: ""})
            self.assertEqual((rows[1]["result"], sent), ("planned", []), name)

    def test_an_item_that_changed_is_not_commented_on(self):
        later = "2099-01-01T00:00:00Z"
        changes = {
            "closed": lambda: self.pr.update(state="closed"),
            "head": lambda: self.pr.update(head=dict(self.pr["head"], sha="f" * 40)),
            "description": lambda: self.pr.update(body="Safety impact: moves the E-stop"),
            "person commented": lambda: self.fake.history(1, comments=[{"id": 1, "body": "x", "created_at": later, "user": PERSON}]),
            "not public": lambda: self.fake.routes.update({BASE: {"private": True}}),
            "not read": lambda: self.fake.routes.update({f"{BASE}/pulls/1/reviews": 500}),
        }
        for reason, change in changes.items():
            with self.subTest(reason), mock.patch("time.sleep"):
                self.setUp()
                change()
                _, rows, sent = self.run_it("--apply")
                self.assertEqual(rows[1]["result"], "skipped")
                self.assertIn(reason, rows[1]["reason"])
                self.assertFalse([path for _, path, _ in sent if "/issues/1/" in path])

    def test_a_stopped_repository_and_a_wait_get_no_comment(self):
        _, rows, sent = self.run_it("--apply", env={"AUTOPILOT_STOP_REPOS": REPO})
        self.assertEqual(({row["result"] for row in rows.values()}, sent), ({"skipped"}, []))
        for change in ({"planned": "wait"}, {"comment": " "}, {"comment": "key AKIAABCDEFGHIJKLMNOP"}):
            self.assertIsNone(pub.comment_body(self.record("pr", self.pr, **change), "u")[0], change)

    def test_confidential_text_is_neither_posted_nor_recorded(self):
        self.records[1].unlink()
        rec.save(self.record("pr", self.pr, comment="This mentions PRIVATE-example."), self.tmp / "records")
        code, rows, sent = self.run_it("--apply")
        self.assertEqual((code, rows[1]["result"]), (0, "skipped"))
        self.assertIn("confidential term", rows[1]["reason"])
        self.assertNotIn("body", rows[1])
        self.assertFalse([path for _, path, _ in sent if "/issues/1/" in path])

    def test_enabled_publisher_requires_a_valid_confidential_term_list(self):
        for terms in ("", "abc"):
            with self.subTest(terms=terms):
                code, rows, sent = self.run_it("--apply", env={"STEWARD_BLOCKED_TERMS": terms})
                self.assertEqual((code, rows, sent), (2, {}, []))

    def test_human_comment_arriving_during_lookup_blocks_the_write(self):
        transport = self.fake.transport

        def comment_during_lookup(method, url, body):
            response = transport(method, url, body)
            if f"{BASE}/issues/1/comments" in url:
                self.fake.history(1, comments=[
                    {"id": 20, "body": "Evidence update", "created_at": "2099-01-01T00:00:00Z", "user": PERSON},
                ])
            return response

        with mock.patch.object(self.fake, "transport", side_effect=comment_during_lookup):
            code, rows, sent = self.run_it("--apply")
        self.assertEqual((code, rows[1]["result"]), (0, "skipped"))
        self.assertIn("person commented", rows[1]["reason"])
        self.assertFalse([path for _, path, _ in sent if "/issues/1/" in path])

    def test_a_failed_write_is_recorded_once_and_fails_the_run(self):
        code, rows, sent = self.run_it("--apply", writer=Writer(500))
        self.assertEqual((code, rows[1]["result"], len(sent)), (1, "failed", 2))

    def test_the_app_must_be_the_bot_the_inventory_looks_for(self):
        code, rows, sent = self.run_it("--apply", bot="someone-else[bot]")
        self.assertEqual((code, rows, sent), (2, {}, []))

    def test_the_writer_can_only_create_and_edit_comments(self):
        writer = Writer()
        for method, path, body in (("PUT", f"{BASE}/pulls/1/merge", {}), ("PATCH", f"{BASE}/issues/1", {"state": "closed"}),
                                   ("PATCH", f"{BASE}/pulls/1", {"state": "closed"}), ("POST", f"{BASE}/issues/1/labels", {"labels": ["x"]}),
                                   ("DELETE", f"{BASE}/issues/comments/5", None), ("POST", "/graphql", {"body": "x"}),
                                   ("PATCH", f"{BASE}/issues/comments/5", {"body": "x", "state": "closed"})):
            with self.subTest(path=path, method=method), self.assertRaises(PermissionError):
                writer.request(method, path, body)
        self.assertEqual(writer.sent, [])

    def test_the_job_is_off_by_default_and_apart_from_the_models(self):
        policy = hl.load_policy(ROOT)["steward"]
        self.assertEqual(JOB["environment"], policy["identities"]["publish_environment"])
        self.assertEqual(JOB["needs"], "run")
        for part in ("vars.AUTOPILOT_STAGE == '5'", "vars.AUTOPILOT_COMMENT == 'true'", "github.ref == 'refs/heads/main'"):
            self.assertIn(part, JOB["if"])
        self.assertEqual(JOB["permissions"], {"contents": "read"})
        self.assertNotIn("AWS", str(JOB))
        self.assertNotIn("STEWARD_APP", str(FLOW["jobs"]["run"]))
        post = next(step for step in JOB["steps"] if step.get("name") == "Post the review comments")
        self.assertEqual(post["env"]["STEWARD_BLOCKED_TERMS"], "${{ secrets.STEWARD_BLOCKED_TERMS }}")
        token = next(step for step in JOB["steps"] if "create-github-app-token" in step.get("uses", ""))
        asked = {key: value for key, value in token["with"].items() if key.startswith("permission-")}
        self.assertEqual(asked, {"permission-issues": "write", "permission-pull-requests": "write"})
        for step in JOB["steps"]:
            self.assertNotIn("${{", step.get("run", ""))


if __name__ == "__main__":
    unittest.main()
