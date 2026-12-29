"""Tests for tools/steward_shadow_compare.py: invented decisions against a fake GitHub history."""
import contextlib
import datetime as dt
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import steward_record as rec  # noqa: E402
import steward_shadow_compare as cmp  # noqa: E402
from test_steward_inventory import BOT, HEAD, NOW, OLD, ORG, PERSON, REPO, FakeGitHub, ago, setUpModule  # noqa: E402, F401

BASE, MERGE = f"/repos/{ORG}/{REPO}", "c" * 40


def record(number=1, proposed="merge", planned="comment-only", days=5, kind="pr", state=HEAD, judged=True, tier="A", **gated):
    at = NOW - dt.timedelta(days=days)
    item = {"repository": REPO, "kind": kind, "number": number, "head_sha": state, "revision": state, "url": "u",
            "title": "T | @someone"}
    out = rec.new(dict(rec.run_info(at, f"run-{days}"), code_sha="d" * 40), item)
    rec.add_step(out, "queue", "queued", [], at, tier=tier)
    if judged:
        rec.add_step(out, "judge", proposed, [], at, answer={"action": proposed, "valid": True})
        rec.add_gate(out, dict({"action": "none", "planned_action": planned, "reasons": ["r"], "tier": tier}, **gated), at)
    return out


class History(unittest.TestCase):
    def setUp(self):
        self.fake = FakeGitHub()
        self.fake.routes[f"{BASE}/commits"] = []
        self.fake.routes[f"{BASE}/pulls"] = []

    def pull(self, number=1, merged=None, closed=None, by=PERSON, head=HEAD, reviews=()):
        self.fake.routes[f"{BASE}/issues/{number}"] = {
            "state": "closed" if merged or closed else "open", "closed_at": merged or closed, "closed_by": by,
            "state_reason": None}
        self.fake.routes[f"{BASE}/pulls/{number}"] = {"head": {"sha": head}, "merged_at": merged, "merged_by": by,
                                                       "merge_commit_sha": MERGE}
        self.fake.routes[f"{BASE}/pulls/{number}/reviews"] = list(reviews)

    def issue(self, reason="completed", closed=ago(1)):
        self.fake.routes[f"{BASE}/issues/1"] = {"state": "closed" if closed else "open", "closed_at": closed,
                                                "closed_by": PERSON, "state_reason": reason}

    def commits(self, *texts):
        self.fake.routes[f"{BASE}/commits"] = [{"commit": {"message": text}} for text in texts]

    def found(self, *records):
        return cmp.compare(self.fake.client(), ORG, list(records) or [record()], NOW)

    def results(self, *records):
        return {row["view"]: row["result"] for row in self.found(*records)["rows"]}

    def models(self, *records):
        return self.results(*records)["models"]


class Outcomes(History):
    def test_merge_against_each_outcome(self):
        for outcome, want in (({"merged": ago(1)}, "agree"), ({"closed": ago(1)}, "serious"), ({}, "open"),
                              ({"merged": ago(1), "head": OLD}, "differ"), ({"merged": ago(1), "by": BOT}, "automated"),
                              ({"closed": ago(1), "by": BOT}, "automated"), ({"merged": ago(1), "by": None}, "agree")):
            with self.subTest(outcome=outcome):
                self.pull(**outcome)
                self.assertEqual(self.models(), want)

    def test_close_and_leave(self):
        for proposed in ("close", "salvage-then-close"):
            self.pull(merged=ago(1))
            self.assertEqual(self.models(record(proposed=proposed)), "serious")
            self.pull(closed=ago(1))
            self.assertEqual(self.models(record(proposed=proposed)), "agree")
        for proposed in ("hand-to-human", "comment-only", "keep-open-dependent"):
            self.assertEqual(self.models(record(proposed=proposed)), "left")

    def test_issues(self):
        for proposed, reason, want in (("issue-close", "not_planned", "agree"), ("issue-close", "completed", "agree"),
                                       ("issue-to-pr", "completed", "agree"), ("issue-to-pr", "not_planned", "differ"),
                                       ("issue-to-pr", "duplicate", "differ"), ("comment-only", "completed", "left")):
            with self.subTest(proposed=proposed, reason=reason):
                self.issue(reason)
                self.assertEqual(self.models(record(kind="issue", proposed=proposed)), want)
        self.issue(None, None)
        self.assertEqual(self.models(record(kind="issue", proposed="issue-close")), "open")

    def test_a_reverted_merge_is_serious(self):
        self.pull(merged=ago(2))
        for text in (f"Revert\n\nThis reverts commit {MERGE}.", f"This reverts commit {MERGE[:9]}", f"Reverts {ORG}/{REPO}#1",
                     "Reverts #1"):
            with self.subTest(text=text):
                self.commits("other", text)
                self.assertEqual(self.models(), "serious")
        for text in (f"This reverts commit {HEAD}", f"Reverts {ORG}/openamrobot-ui#1", "Reverts #11", "reverts nothing #1"):
            with self.subTest(text=text):
                self.commits(text)
                self.assertEqual(self.models(), "agree")

    def test_a_revert_named_only_in_its_pull_request_is_found(self):
        """Both real reverts of this organization's history left no usual line in the commit."""
        self.pull(merged=ago(2))

        def reverting(title="T", body=None, branch="b", base="main", merged=ago(1)):
            return {"number": 28, "title": title, "body": body, "head": {"ref": branch}, "merged_at": merged,
                    "updated_at": ago(1), "base": {"ref": base, "repo": {"default_branch": "main"}}}
        link = f"Reverts [#1](https://github.com/{ORG}/{REPO}/pull/1)."
        for change, want in (({"body": link}, "serious"), ({"body": f"Reverts {ORG}/{REPO}#1."}, "serious"),
                             ({"branch": "revert-1-docs"}, "serious"), ({"title": 'Revert "docs: x (#1)"'}, "serious"),
                             ({"body": link, "merged": None}, "agree"), ({"body": link, "base": "other"}, "agree"),
                             ({"branch": "revert-11-docs"}, "agree"), ({"title": 'Revert "docs: x (#7)" (#1)'}, "agree"),
                             ({"title": "docs: reverting (#1)"}, "agree")):
            with self.subTest(change=change):
                self.fake.routes[f"{BASE}/pulls"] = [reverting(**change)]
                self.assertEqual(self.models(), want)
        self.fake.routes[f"{BASE}/pulls"] = 500
        self.assertEqual(self.models(), "not-read")

    def test_changes_requested_after_the_decision(self):
        def review(days, state="CHANGES_REQUESTED", association="MEMBER", user=PERSON):
            return {"state": state, "submitted_at": ago(days), "author_association": association, "user": user}
        for reviews, want in (([review(1)], "differ"), ([review(6)], "open"), ([review(6), review(1)], "differ"),
                              ([review(1, "COMMENTED")], "open"), ([review(1, association="NONE")], "open"),
                              ([review(1, user=BOT)], "open")):
            with self.subTest(reviews=reviews):
                self.pull(reviews=reviews)
                self.assertEqual(self.models(), want)
        self.assertEqual(self.models(record(proposed="close")), "open")

    def test_what_cannot_be_read_is_never_agreement(self):
        self.assertEqual(self.models(), "not-read")                         # GitHub does not know the item
        self.pull(merged=ago(1))
        self.fake.routes[f"{BASE}/commits"] = 500                         # the reverts are unknown
        self.assertEqual(self.models(), "not-read")


class Choice(History):
    def test_models_and_rules_are_compared_separately(self):
        self.pull(closed=ago(1))
        self.assertEqual(self.results(record(planned="hand-to-human")), {"models": "serious", "rules": "left"})
        self.assertEqual(self.results(record(proposed="hand-to-human", planned="notice-close")),
                         {"models": "left", "rules": "agree"})

    def test_a_ready_hand_over_is_a_merge_and_qualifies(self):
        self.pull(merged=ago(1))
        self.pull(2, closed=ago(1))
        self.pull(3, merged=ago(1))
        found = self.found(record(1, planned="hand-to-human", ready=True), record(2, planned="hand-to-human", ready=True),
                           record(3, planned="hand-to-human"))
        rules = {row["number"]: row["result"] for row in found["rows"] if row["view"] == "rules"}
        self.assertEqual(rules, {1: "agree", 2: "serious", 3: "left"})
        self.assertEqual(cmp.qualification(found["rows"]), {REPO: [1, 2]})

    def test_a_later_careful_answer_does_not_hide_an_earlier_merge(self):
        self.pull(closed=ago(1))
        later, earlier = record(proposed="comment-only", days=3), record(proposed="merge", days=6)
        for order in ((later, earlier), (earlier, later)):
            self.assertEqual(self.models(*order), "serious")
        self.assertEqual(len(self.found(later, earlier)["rows"]), 2)      # one item, two views

    def test_the_newest_decision_counts_when_none_would_finish_it(self):
        self.pull()
        old, new = record(proposed="comment-only", days=6), record(proposed="comment-only", days=3)
        for order in ((old, new), (new, old)):
            self.assertEqual(self.found(*order)["rows"][0]["record_id"].split("/")[0], "run-3")

    def test_a_decision_after_people_finished_does_not_count(self):
        self.pull(closed=ago(5))
        found = self.found(record(days=2))
        self.assertEqual((found["rows"], found["items"], found["judged_after_people_finished"]), ([], 0, 1))
        self.assertEqual(self.models(record(days=2), record(days=9, proposed="close")), "agree")

    def test_records_without_a_judgement_are_counted_not_compared(self):
        found = self.found(record(judged=False))
        self.assertEqual((found["items"], found["records_without_judgement"], found["rows"]), (0, 1, []))
        self.assertEqual(self.fake.sent, [])

    def test_a_judgement_without_an_answer_is_left_to_people(self):
        self.pull(merged=ago(1))
        bare = record(judged=False)
        rec.add_step(bare, "judge", "hand-to-human", ["refused"], NOW - dt.timedelta(days=4), answer=None)
        self.assertEqual(self.results(bare), {"models": "left", "rules": "left"})

    def test_an_invalid_answer_is_left_to_people(self):
        self.pull(merged=ago(1))
        bad = record()
        bad["steps"][1]["evidence"]["answer"]["valid"] = False
        self.assertEqual(self.models(bad), "left")

    def test_every_action_of_the_gate_and_the_schema_is_known(self):
        """A new finishing action must be given an intent here, not silently counted as "leave"."""
        schema = json.loads((ROOT / "harness/steward/verdict.schema.json").read_text())
        actions = set(schema["properties"]["action"]["enum"]) | set(cmp.re.findall(
            r'result\("([\w-]+)"', (ROOT / "tools/steward_gate.py").read_text()))
        leave = {"none", "wait", "comment-only", "hand-to-human", "dependent", "blocked", "keep-open-dependent"}
        self.assertEqual(actions - set(cmp.INTENT), leave)


class Report(History):
    def main(self, *records):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            for one in records:
                rec.save(one, Path(tmp) / "records")
            code = cmp.main(["--records", f"{tmp}/records", "--out", f"{tmp}/out"], gh=self.fake.client(), now=NOW)
            return code, (Path(tmp) / "out/shadow_comparison.md").read_text(), json.loads(
                (Path(tmp) / "out/comparison.json").read_text())

    def test_the_files_and_the_wording(self):
        self.pull(1, merged=ago(1))
        self.pull(2, closed=ago(1))
        code, text, data = self.main(record(1), record(2, tier="B"))
        self.assertEqual((code, len(data["rows"])), (0, 4))
        self.assertIn("Agreed with people on 1 of 2 decisions that can be checked. Serious disagreements: 1.", text)
        self.assertIn("| A | merge | 1 | 0 | 0 | 0 | 0 | 0 | 0 |", text)
        self.assertIn("| B | merge | 0 | 1 | 0 | 0 | 0 | 0 | 0 |", text)
        self.assertIn("people closed it without merging", text)
        self.assertNotIn("@someone", text)
        self.assertNotIn("T | ", text)
        self.assertTrue(all(method == "GET" for method, _ in self.fake.sent))

    def test_open_items_are_no_evidence(self):
        self.pull()
        code, text, _ = self.main(record())
        self.assertEqual(code, 0)
        self.assertIn("No decision can be checked yet", text)
        self.assertNotIn("Agreed with people", text)

    def test_an_unread_item_is_visible_and_fails_the_run(self):
        code, text, _ = self.main(record())
        self.assertEqual(code, 1)
        self.assertIn("| A | merge | 0 | 0 | 0 | 0 | 0 | 0 | 1 |", text)

    def test_several_versions_are_named(self):
        self.pull()
        other = record(days=4)
        other["run"]["policy_sha256"] = "e" * 64
        self.assertIn("2 versions", self.main(record(), other)[1])
        self.assertNotIn("versions", self.main(record())[1])

    def test_a_missing_directory_is_an_error(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            cmp.main(["--records", "/does/not/exist", "--out", "/tmp/x"], gh=self.fake.client())


if __name__ == "__main__":
    unittest.main()
