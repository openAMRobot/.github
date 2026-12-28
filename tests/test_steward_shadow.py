"""Tests for tools/steward_snapshot.py, tools/steward_live.py and tools/steward_shadow.py: a whole
shadow run on a fake GitHub, a small local git repository and scripted model answers. The answers
are invented; no test says anything about how well the real models judge."""
import contextlib
import datetime as dt
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import harness_lib as hl  # noqa: E402
import steward_context as ctx  # noqa: E402
import steward_gate as gate  # noqa: E402
import steward_inventory as inv  # noqa: E402
import steward_live as live  # noqa: E402
import steward_record as rec  # noqa: E402
import steward_shadow as shadow  # noqa: E402
import steward_snapshot as snap  # noqa: E402
from test_steward_context import BASE, Local, commit, git  # noqa: E402
from test_steward_inventory import NOW, ORG, REPO, ago, policy, setUpModule  # noqa: E402, F401
from test_steward_review import (FAMILIES, IDS, PRICES, REVIEW, VERIFICATION, Bedrock, ClientError,  # noqa: E402
                                 anthropic, openai)
import steward_budget as sb  # noqa: E402

ON = {"HARNESS_ENABLED": "true", "AUTOPILOT_ENABLED": "true", "AUTOPILOT_STOP_REPOS": "", "AWS_REGION": "eu-central-1",
      "STEWARD_BUDGET_CAP": "100", "STEWARD_PRICES_JSON": json.dumps(PRICES), "STEWARD_BLOCKED_TERMS": "Fixture Corp",
      "STEWARD_LEDGER_S3": "", "STEWARD_ROUTING": "",
      **{f"STEWARD_MODEL_{FAMILIES[role].upper()}": model_id for role, model_id in IDS.items()}}
RULES = [{"type": "pull_request", "parameters": {"require_code_owner_review": True}},
         {"type": "required_status_checks", "parameters": {"required_status_checks": [{"context": "DCO"}]}}]


class World(Local):
    """One open pull request (1, docs) and one open issue (2), inventoried, queued and cloned."""

    def setUp(self):
        super().setUp()
        self.fake.routes[BASE] = {"default_branch": "main", "private": False}
        self.pr = self.fake.add_pr(1, files=[{"filename": "docs/a.md"}], state="open", body="Text",
                                   head={"sha": self.head, "repo": {"full_name": f"{ORG}/{REPO}"}})
        self.fake.add_issue(2, state="open", body="b.md is wrong. See ESTOP-TERM.", days=30)
        self.issue = self.fake.routes[f"{BASE}/issues"][-1]
        self.fake.routes.update({
            f"{BASE}/issues/2": self.issue, f"{BASE}/issues/2/timeline": [],
            f"{BASE}/commits/{self.head}/check-runs": {"total_count": 1, "check_runs": [
                {"name": "DCO", "status": "completed", "conclusion": "success"}]},
            f"{BASE}/commits/{self.head}/statuses": [], f"{BASE}/rules/branches/main": RULES,
            f"{BASE}/commits/main": {"sha": self.main},
            f"{BASE}/actions/runs": [{"workflow_id": 7, "event": "push", "conclusion": "success", "created_at": ago(1),
                                      "head_sha": self.main, "html_url": "u"}]})
        self.folder, self.sent = self.tmp / "run", []
        (self.folder / "context").mkdir(parents=True)
        self.gh, self.policy = self.fake.client(), policy()
        self.collect()

    def collect(self, previous=None):
        result = inv.inventory(self.policy, self.gh, ORG, NOW, [REPO], previous)
        self.entries = result["entries"]
        self.items = [entry["item"] for entry in self.entries]
        pack = ctx.context(self.gh, ORG, REPO, self.items, self.tmp / f"{REPO}.bare", NOW, url=str(self.origin))
        self.assertEqual(pack["errors"], [])
        decisions = inv.build_queue(self.entries, self.policy, NOW)
        for name, data in (("inventory.json", result), ("queue.json", decisions), (f"context/context-{REPO}.json", pack)):
            (self.folder / name).write_text(json.dumps(data))
        self.pack, self.clone = pack, self.tmp / f"{REPO}.bare"
        return decisions

    def verdict(self, number=1, **over):
        pull = number == 1
        out = {"schema_version": 1, "repository": REPO, "kind": "pr" if pull else "issue", "number": number,
               "head_sha": self.head if pull else None,
               "evidence": [{"id": "E1", "source": "diff" if pull else "thread", "ref": "docs/a.md", "quote": "more" if pull
                             else "b.md is wrong"}],
               "findings": [], "disagreements": [], "value_units": [], "decisions_impact": "none", "register_entries": [],
               "restores_removed_code": False, "contradicts_decision": False, "reverses_newer_work": False,
               "depends_on": [], "required_fixes": [], "class": "current" if pull else "keep-open",
               "action": "merge" if pull else "comment-only", "confidence": "high", "human_question": None,
               "comment": "Fine."}
        out.update(over)
        return out

    def models(self, *verdicts, **over):
        script = {"reviewer": [openai(REVIEW)] * 9, "verifier": [openai(VERIFICATION)] * 9,
                  "judge": [anthropic(v) for v in verdicts or (self.verdict(2), self.verdict(1))]}
        script.update(over)
        return Bedrock(**script)

    def run_shadow(self, client, env=None, *more, clock=lambda: NOW):
        """(exit code, records by item number). The issue (older) is item one of the repository."""
        ledger = self.tmp / "ledger.json"
        if not ledger.exists():
            sb.create(sb.FileStore(ledger), 0)
        with mock.patch.dict("os.environ", {**ON, "STEWARD_LEDGER": str(ledger), **(env or {})}), contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            code = shadow.main(["--run", str(self.folder), "--clones", str(self.tmp), *more], gh=self.gh, client=client, clock=clock)
        saved = rec.load(self.folder / "records") if (self.folder / "records").exists() else []
        return code, {record["item"]["number"]: record for record in saved}

    def order(self):
        return [d["number"] for d in shadow.work_list(json.loads((self.folder / "queue.json").read_text()))]


class ShadowRun(World):
    def test_a_whole_run_plans_and_writes_nothing(self):
        self.assertEqual(self.order(), [1, 2])
        code, records = self.run_shadow(self.models(self.verdict(1), self.verdict(2)))
        self.assertEqual((code, sorted(records)), (0, [1, 2]))
        for record in records.values():
            self.assertEqual([step["step"] for step in record["steps"]],
                             ["queue", "snapshot", "review", "verify", "judge", "gate"])
            self.assertEqual(record["result"]["executed_action"], "none")
        last = records[1]["steps"][-1]
        self.assertEqual(shadow.proposal(records[1]), "merge")
        self.assertEqual(records[1]["result"]["planned_action"], "comment-only")     # no proof job for this repository yet
        self.assertTrue(any("proof_ready" in reason for reason in last["reasons"]))
        self.assertEqual((last["evidence"]["dry_run"], last["evidence"]["live"]["complete"]), (True, True))
        self.assertTrue(all(method == "GET" for method, _ in self.fake.sent))
        self.assertIn("Nothing was written", (self.folder / "shadow_report.md").read_text())

    def test_a_proof_reaches_the_models_and_the_gate(self):
        entry = next(e["item"] for e in json.loads((self.folder / "inventory.json").read_text())["entries"]
                     if e["item"]["kind"] == "pr")
        found = {"repository": entry["repository"], "number": entry["number"], "head_sha": entry["head_sha"],
                 "default_sha": "d" * 40, "default": {"result": "PASS", "tests_executed": 41},
                 "merged": {"result": "FAIL", "tests_executed": 40}, "tests_lost": ["t.lost"]}
        context = self.folder / "context" / f"context-{entry['repository']}.json"
        pack = json.loads(context.read_text())
        pack["default_sha"] = found["default_sha"]
        context.write_text(json.dumps(pack))
        proofs = self.tmp / "proofs"
        proofs.mkdir()
        (proofs / f"proof-{entry['repository']}-{entry['number']}.json").write_text(json.dumps(found))
        seen, decide = [], shadow.gate.decide
        with mock.patch.object(shadow.gate, "decide", lambda *args: seen.append((args[0]["kind"], args[3])) or decide(*args)):
            self.run_shadow(self.models(self.verdict(1), self.verdict(2)), None, "--proofs", str(proofs))
        self.assertEqual(dict(seen), {"issue": None, "pr": found})
        path = next((self.folder / "snapshots").rglob(f"pr-*-{entry['number']}.json"))
        self.assertEqual(json.loads(path.read_text())["proof"], found)
        record = rec.load(self.folder / "records")
        kept = {r["item"]["kind"]: [s["evidence"]["result"] for s in r["steps"] if s["step"] == "proof"] for r in record}
        self.assertEqual(kept, {"issue": [], "pr": [found]})

    def test_stage_5_in_the_environment_changes_nothing(self):
        _, records = self.run_shadow(self.models(self.verdict(1), self.verdict(2)), {"AUTOPILOT_STAGE": "5"})
        self.assertEqual({r["steps"][-1]["evidence"]["dry_run"] for r in records.values()}, {True})

    def test_the_models_read_what_the_saved_snapshot_says(self):
        transport = self.models(self.verdict(1), self.verdict(2))
        _, records = self.run_shadow(transport)
        saved = json.loads((self.folder / records[1]["steps"][1]["evidence"]["file"]).read_text())
        self.assertIn("+more", saved["corpus"])
        self.assertIn(json.dumps(saved["diff"])[1:-1], json.dumps(transport.bodies("judge")[0]))

    def test_both_switches_are_needed_before_a_model_is_called(self):
        for name in ("HARNESS_ENABLED", "AUTOPILOT_ENABLED"):
            transport = self.models()
            self.assertEqual(self.run_shadow(transport, {name: ""}), (3, {}))
            self.assertEqual(transport.sent, [])

    def test_without_prices_limit_ledger_names_or_region_no_model_is_called(self):
        for name in ("STEWARD_PRICES_JSON", "STEWARD_BUDGET_CAP", "STEWARD_LEDGER", "STEWARD_BLOCKED_TERMS", "AWS_REGION"):
            transport = self.models()
            self.assertEqual(self.run_shadow(transport, {name: ""}), (3, {}))
            self.assertEqual(transport.sent, [])

    def test_a_ledger_that_does_not_exist_stops_before_any_item(self):
        transport = self.models()
        self.assertEqual(self.run_shadow(transport, {"STEWARD_LEDGER": str(self.tmp / "gone.json")}), (3, {}))
        self.assertEqual(transport.sent, [])

    def test_a_stopped_repository_is_left_alone(self):
        transport = self.models()
        self.assertEqual(self.run_shadow(transport, {"AUTOPILOT_STOP_REPOS": REPO}), (0, {}))
        self.assertEqual(transport.sent, [])

    def test_a_provider_that_is_down_ends_the_run_and_the_item_comes_back(self):
        code, records = self.run_shadow(self.models(verifier=[ClientError("AccessDeniedException")]))
        self.assertEqual((code, list(records)), (0, [1]))
        self.assertEqual([s["step"] for s in records[1]["steps"]], ["queue", "snapshot", "review", "verify"])
        self.assertEqual(rec.last_judged(records.values()), {})
        self.assertIsNone(records[1]["result"]["planned_action"])
        self.assertIn("Stopped early (a model provider failed): 1 ", (self.folder / "shadow_report.md").read_text())

    def test_a_judge_that_is_down_brings_the_item_back(self):
        # First run, interfaces#36: Bedrock answered ServiceUnavailableException three times for the
        # judge. The record had a judge step (outcome paused) and the item was skipped as judged.
        down = [ClientError("ServiceUnavailableException")] * 9
        with mock.patch("time.sleep"):
            code, records = self.run_shadow(self.models(judge=down))
        self.assertEqual(code, 0)
        self.assertEqual(records[1]["steps"][-1]["step"], "judge")
        self.assertEqual(records[1]["steps"][-1]["outcome"], "paused")
        self.assertEqual(rec.last_judged(records.values()), {})

    def test_the_spending_limit_ends_the_run_and_the_items_come_back(self):
        transport = self.models()
        code, records = self.run_shadow(transport, {"STEWARD_BUDGET_CAP": "0.0001"})
        self.assertEqual((code, sorted(records), transport.sent), (0, [1], []))
        self.assertEqual(records[1]["steps"][-1]["outcome"], "budget")
        self.assertEqual(rec.last_judged(records.values()), {})
        self.assertIn("the spending limit refused a call", (self.folder / "shadow_report.md").read_text())

    def test_no_new_item_starts_when_the_time_is_up(self):
        times = iter([NOW, NOW] + [NOW + dt.timedelta(minutes=31)] * 99)
        transport = self.models(self.verdict(1), self.verdict(2))
        code, records = self.run_shadow(transport, None, "--minutes", "30", clock=lambda: next(times))
        self.assertEqual((code, list(records), len(transport.sent)), (0, [1], 3))        # item one is finished
        self.assertIn("time is up", (self.folder / "shadow_report.md").read_text())

    def test_a_confidential_name_keeps_an_item_from_the_models(self):
        transport = self.models(self.verdict(1))
        _, records = self.run_shadow(transport, {"STEWARD_BLOCKED_TERMS": "ESTOP-TERM"})     # the issue says it
        self.assertEqual(records[2]["steps"][-2]["outcome"], "invalid")
        self.assertEqual(records[2]["result"]["planned_action"], "hand-to-human")
        self.assertNotIn("estop", json.dumps(records[2]["steps"]).lower())
        self.assertEqual(len(transport.sent), 3)                                           # the pull request only

    def test_every_call_is_in_the_ledger_and_in_the_evidence(self):
        _, records = self.run_shadow(self.models(self.verdict(1), self.verdict(2)))
        entries = json.loads((self.tmp / "ledger.json").read_text())["entries"]
        lines = (self.folder / "evidence.jsonl").read_text().splitlines()
        calls = [call for record in records.values() for step in record["steps"] for call in step["evidence"].get("calls", [])]
        self.assertEqual((len(entries), len(lines), len(calls)), (6, 6, 6))
        self.assertAlmostEqual(sum(entry["actual"] for entry in entries), sum(call["usd"] for call in calls), places=5)
        self.assertEqual(entries[0]["purpose"], f"shadow:{REPO}#1:reviewer")

    def test_an_invalid_answer_goes_to_a_person_once(self):
        bad = self.verdict(1, evidence=[{"id": "E1", "source": "diff", "ref": "x", "quote": "never in the snapshot"}])
        _, records = self.run_shadow(self.models(bad, bad, self.verdict(2)))
        self.assertEqual(records[1]["result"]["planned_action"], "hand-to-human")
        self.assertEqual(records[1]["steps"][-2]["outcome"], "invalid")
        judged = rec.last_judged(records.values())
        self.assertIn((REPO, 1), judged)
        self.assertEqual({d["outcome"] for d in self.collect(judged)}, {"unchanged"})

    def test_an_item_that_changed_since_the_inventory_is_not_judged(self):
        self.issue["title"] = "Another title"
        self.pr["state"] = "closed"
        transport = self.models()
        _, records = self.run_shadow(transport)
        self.assertEqual({r["steps"][-1]["outcome"] for r in records.values()}, {"changed"})
        self.assertEqual(transport.sent, [])

    def test_text_of_a_private_repository_never_goes_to_a_model(self):
        for private in (True, None):
            self.fake.routes[BASE]["private"] = private
            transport = self.models()
            _, records = self.run_shadow(transport)
            self.assertEqual({r["steps"][-1]["outcome"] for r in records.values()}, {"not-read"})
            self.assertEqual(transport.sent, [])
            shutil.rmtree(self.folder / "records")

    def test_a_push_while_the_models_answer_makes_the_gate_wait(self):
        transport = self.models(self.verdict(1), self.verdict(2))
        answer = transport.invoke_model

        def push(**request):
            self.pr["head"] = dict(self.pr["head"], sha="f" * 40)
            return answer(**request)
        transport.invoke_model = push
        _, records = self.run_shadow(transport)
        self.assertEqual(records[1]["result"]["planned_action"], "wait")
        self.assertIn("head changed", records[1]["steps"][-1]["reasons"][0])

    def test_facts_that_fail_after_the_models_plan_nothing_and_keep_the_answers(self):
        transport = self.models(self.verdict(1), self.verdict(2))
        answer = transport.invoke_model

        def fail(**request):
            self.fake.routes[f"{BASE}/pulls/1"] = 404
            return answer(**request)
        transport.invoke_model = fail
        _, records = self.run_shadow(transport)
        self.assertEqual(records[1]["result"]["planned_action"], "wait")
        self.assertEqual(shadow.proposal(records[1]), "merge")

    def test_prepare_only_calls_no_model_and_records_nothing(self):
        transport = self.models()
        code, records = self.run_shadow(transport, {"HARNESS_ENABLED": ""}, "--prepare-only")
        self.assertEqual((code, records, transport.sent), (0, {}, []))
        self.assertEqual(len(list((self.folder / "snapshots").rglob("*.json"))), 2)


class Parts(unittest.TestCase):
    def test_items_of_one_repository_follow_each_other(self):
        rows = [{"repository": r, "number": n, "position": n, "outcome": "queued"} for n, r in enumerate("bacab", 1)]
        rows.append({"repository": "b", "number": 9, "position": None, "outcome": "waiting"})
        self.assertEqual([d["number"] for d in shadow.work_list(rows)], [1, 5, 2, 4, 3])
        self.assertEqual([d["number"] for d in shadow.work_list(rows, (), 4)], [1, 2, 4, 3])      # the first four, then grouped

    def test_text_from_outside_cannot_format_or_mention_in_the_report(self):
        run = {"id": "r", "started_at": ago(0), "code_sha": "c", "policy_sha256": "p"}
        item = {"repository": REPO, "kind": "issue", "number": 1, "title": "a | b\n# c <img> @someone", "url": "u"}
        record = rec.add_step(rec.new(run, item), "snapshot", "changed", ["x | y"], NOW)
        row = shadow.report([record], 0).splitlines()[-1]
        self.assertEqual(row.count("|"), 6)
        self.assertNotIn("<img>", row)
        self.assertNotIn("@someone", row)


class Snapshot(World):
    def build(self, number=1):
        item = next(item for item in self.items if item["number"] == number)
        return snap.build(self.gh, ORG, item, self.pack, self.clone, self.policy, self.items, NOW)

    def test_a_same_head_description_edit_invalidates_the_pr_snapshot(self):
        self.pr["body"] = "Edited after the inventory"
        with self.assertRaisesRegex(snap.Changed, "changed since the inventory"):
            self.build()

    def test_the_pull_request_as_the_models_see_it(self):
        out = self.build()
        self.assertEqual(out["files"], [{"path": "docs/a.md", "status": "M", "tier": "A"}])
        self.assertEqual((out["checks"], out["tier"], out["head_sha"]), ({"DCO": "success"}, "A", self.head))
        self.assertEqual(out["direction"]["later_commits_on_files"][0].split()[-1], "c")
        self.assertIn("null", out["proof"])
        for text in ("+more", "renamed to docs/new.md", "snapshot.rule_card"):
            self.assertIn(text, out["corpus"])

    def test_the_issue_gets_the_files_and_decisions_it_names(self):
        self.fake.routes[f"{BASE}/issues/2/timeline"] = [
            {"event": "cross-referenced", "source": {"issue": {"number": 7, "title": "Fix", "state": "closed",
             "repository": {"name": REPO, "private": False}, "pull_request": {"merged_at": ago(3)}}}},
            {"event": "cross-referenced", "source": {"issue": {"number": 8, "title": "Secret", "state": "open",
             "repository": {"name": "audits", "private": True}}}}]
        out = self.build(2)
        self.assertEqual(out["files_on_default"], [{"path": "b.md", "text": "bb"}])
        self.assertIsNone(out["head_sha"])
        self.assertEqual([(entry["number"], entry["merged_at"]) for entry in out["related"]], [(7, ago(3))])
        self.assertNotIn("Secret", out["corpus"])

    def test_a_decision_counts_only_by_its_whole_id(self):
        register = [{"id": "BMS"}, {"id": "MASS"}]
        self.assertEqual(snap.named_entries(register, "see BMS."), ["BMS"])
        self.assertEqual(snap.named_entries(register, "MASS-LEDGER, XBMS"), [])

    def test_a_cut_says_so(self):
        self.assertEqual(snap.cut("abc", 3, "x"), "abc")
        self.assertIn("has 4 characters", snap.cut("abcd", 3, "x"))
        self.fake.history(1, comments=[{"body": str(n), "created_at": ago(5, n), "user": None} for n in range(70)])
        rows = snap.thread(self.gh, BASE, self.items[0] if self.items[0]["number"] == 1 else self.items[1])
        self.assertEqual((len(rows), rows[0], rows[-1]["body"]), (61, "[CUT: 10 older comments]", "0"))

    def test_a_line_that_main_removed_and_the_pull_request_adds_again(self):
        line = "a line that main removed on purpose\n"
        start = commit(self.origin, {"code.py": line + "x = 1\n"})
        removed = commit(self.origin, {"code.py": "x = 1\n"})
        git(self.origin, "switch", "-q", "-c", "again", start)
        self.fake.routes[BASE]["default_branch"] = "main"
        diff = f"diff --git a/code.py b/code.py\n--- a/code.py\n+++ b/code.py\n@@ -1 +1,3 @@\n+{line}+a line that is new here\n"
        out = snap.direction(self.origin, start, removed, ["code.py"], diff)
        self.assertEqual(out["readded_removed_lines"], [f"code.py: {line.strip()}"])
        self.assertEqual(len(out["later_commits_on_files"]), 1)
        self.assertEqual(snap.direction(self.origin, start, removed, ["code.py"], "")["readded_removed_lines"], [])

    def test_a_path_cannot_leave_the_folder(self):
        for path in ("../x", "/etc/x", "a/../../x", ".git/config", "a//b", "a/./b"):
            self.assertFalse(snap.plain_path(path), path)
        self.assertTrue(snap.plain_path("a/.github/b..c"))
        with mock.patch.object(snap.staleness, "exists_at", return_value=True), \
                mock.patch.object(snap, "git_text", side_effect=AssertionError("read")):
            self.assertEqual(snap.register_findings(self.origin, "main", ["../x", "/etc/x"], REPO, ROOT), [])

    def test_check_runs_the_worst_run_of_a_name_counts(self):
        def runs(*rows, count=None):
            self.fake.routes["/c/commits/x/check-runs"] = {"total_count": len(rows) if count is None else count, "check_runs": [
                {"name": "t", "status": status, "conclusion": conclusion} for status, conclusion in rows]}
            self.fake.routes["/c/commits/x/statuses"] = [{"context": "cla", "state": "error"}, {"context": "cla", "state": "success"}]
            return snap.checks(self.gh, "/c", "x")
        good, bad, open_run = ("completed", "success"), ("completed", "timed_out"), ("in_progress", None)
        self.assertEqual(runs(good, bad, open_run), {"t": "failure", "cla": "failure"})
        self.assertEqual(runs(open_run, good)["t"], "pending")
        self.assertEqual(runs(("completed", "skipped"))["t"], "success")
        self.fake.routes["/c/commits/x/check-runs"] = {"total_count": 1, "check_runs": []}
        with self.assertRaises(RuntimeError):
            snap.checks(self.gh, "/c", "x")


class Live(World):
    def read(self, verdict=None, number=1):
        item = next(item for item in self.items if item["number"] == number)
        return live.read(self.gh, ORG, item, dict(verdict or self.verdict(number), valid=True), self.clone, self.policy,
                         self.items, NOW)

    def test_every_fact_of_the_merge_path_is_read(self):
        facts = self.read()
        self.assertEqual((facts["errors"], gate.live_gaps(facts, "merge", self.policy, NOW)), ([], []))
        self.assertEqual((facts["statuses"], facts["required_status_checks"], facts["default_sha"]),
                         ({"DCO": "success"}, ["DCO"], self.main))
        self.assertIs(facts["steward_can_bypass"], False)

    def test_a_fact_that_fails_is_left_out_and_the_gate_waits(self):
        for route, fact in ((f"{BASE}/rules/branches/main", "required_status_checks"),
                            (f"{BASE}/commits/{self.head}/check-runs", "failed_checks"),
                            (f"{BASE}/pulls/1/reviews", "changes_requested"),
                            (f"{BASE}/actions/workflows", "default_branch_red")):
            with self.subTest(fact=fact):
                kept = self.fake.routes[route]
                self.fake.routes[route] = 404
                facts = self.read()
                self.fake.routes[route] = kept
                self.assertNotIn(fact, facts)
                self.assertIs(facts["complete"], False)
                self.assertTrue(gate.live_gaps(facts, "merge", self.policy, NOW))

    def test_a_default_branch_without_runs_is_unknown(self):
        self.fake.routes[f"{BASE}/actions/runs"] = []
        self.assertIn("default_branch_red", gate.live_gaps(self.read(), "merge", self.policy, NOW))

    def test_the_last_review_of_a_person_counts(self):
        def facts(*states, head=self.head):
            self.fake.routes[f"{BASE}/pulls/1/reviews"] = [
                {"state": state, "user": {"login": who}, "commit_id": head} for who, state in states]
            return live.review_facts(self.gh, BASE, 1, self.head)
        self.assertEqual(facts(("a", "CHANGES_REQUESTED"), ("b", "APPROVED")), {"changes_requested": True})
        self.assertEqual(facts(("a", "CHANGES_REQUESTED"), ("a", "COMMENTED"))["changes_requested"], True)
        self.assertEqual(facts(("a", "CHANGES_REQUESTED"), ("a", "APPROVED")), {"changes_requested": False})
        self.assertIs(facts(("a", "APPROVED"), head="old")["code_owner_approved"], False)

    def test_people_after_the_snapshot_are_counted_and_bots_are_not(self):
        since = "2026-12-17T09:51:30Z"
        self.fake.routes[f"{BASE}/issues/1/comments"] = [
            {"user": {"login": "author", "type": "User"}, "created_at": "2026-12-17T09:40:00Z"},
            {"user": {"login": "ci[bot]", "type": "Bot"}, "created_at": "2026-12-17T09:55:00Z"}]
        self.fake.routes[f"{BASE}/pulls/1/reviews"] = [
            {"user": {"login": "owner", "type": "User"}, "submitted_at": "2026-12-17T09:56:00Z", "state": "COMMENTED"}]
        self.fake.routes[f"{BASE}/pulls/1/comments"] = []
        item = next(item for item in self.items if item["number"] == 1)
        self.assertEqual(live.people_after(self.gh, BASE, item, since), {"people_after_snapshot": 1})
        facts = live.read(self.gh, ORG, item, dict(self.verdict(1), valid=True), self.clone, self.policy,
                          self.items, NOW, since=since)
        self.assertEqual(facts["people_after_snapshot"], 1)
        self.assertNotIn("people_after_snapshot", self.read())          # no snapshot time: the gate waits

    def test_same_second_and_edited_comments_are_counted(self):
        since = "2026-12-17T09:51:30Z"
        person = {"login": "owner", "type": "User"}
        self.fake.routes[f"{BASE}/issues/1/comments"] = [
            {"user": person, "created_at": since},
            {"user": person, "created_at": "2026-12-17T09:40:00Z", "updated_at": "2026-12-17T09:55:00Z"},
        ]
        self.fake.routes[f"{BASE}/pulls/1/reviews"] = []
        self.fake.routes[f"{BASE}/pulls/1/comments"] = [
            {"user": person, "created_at": "2026-12-17T09:41:00Z", "updated_at": "2026-12-17T09:56:00Z"},
        ]
        item = next(item for item in self.items if item["number"] == 1)
        self.assertEqual(live.people_after(self.gh, BASE, item, since), {"people_after_snapshot": 3})

    def unit(self, destination, ref, quote="line 3 is long enough"):
        return {"evidence": [{"id": "E1", "source": "file", "ref": ref, "quote": quote}],
                "value_units": [{"id": "U1", "destination": destination, "destination_ref": ref, "evidence_ids": ["E1"]}]}

    def places(self, kind, verdict):
        return live.destinations(self.gh, ORG, self.origin, "main", {"repository": REPO, "kind": kind, "number": 1}, verdict)

    def test_a_home_counts_only_when_it_is_found(self):
        commit(self.origin, {"c.md": "x\nline 3 is long enough\n"})
        self.assertEqual(self.places("pr", self.unit("on-main", "c.md:2")), {"c.md:2": "on-default"})
        for ref, quote in (("gone.md", "line 3 is long enough"), ("c.md", "not in the file at all"), ("c.md", "x")):
            self.assertEqual(self.places("pr", self.unit("on-main", ref, quote)), {})
        for where in ("steward-pr", "new-issue", "issue-note", "retired"):
            self.assertEqual(self.places("pr", self.unit(where, "#2")), {})
        self.fake.routes[f"{BASE}/issues/5"] = {"state": "open", "pull_request": {"merged_at": None}}
        self.fake.routes[f"{BASE}/issues/6"] = {"state": "closed", "pull_request": {"merged_at": ago(1)}}
        self.assertEqual(self.places("pr", self.unit("open-pr", "#5")), {"#5": "open"})
        self.assertEqual(self.places("pr", self.unit("open-pr", f"{REPO}#6")), {f"{REPO}#6": "merged"})
        self.assertEqual(self.places("pr", self.unit("open-pr", "#2")), {})           # an issue, not a pull request
        self.assertEqual(self.places("issue", self.unit("issue-note", "#2")), {"#2": "open"})

    def test_the_proof_that_an_issue_is_solved(self):
        def proven(source, ref, quote="line 3 is long enough"):
            return live.proof_on_default(self.origin, "main", {"evidence": [{"source": source, "ref": ref, "quote": quote}]})
        commit(self.origin, {"c.md": "line 3 is long enough\n"})
        self.assertTrue(proven("context", f"commit {self.main[:10]}"))
        self.assertFalse(proven("context", f"commit {self.head[:10]}"))         # only on the pull request
        self.assertTrue(proven("file", "c.md"))
        self.assertFalse(proven("thread", "c.md"))

    def test_open_pull_requests_for_an_issue(self):
        verdict = self.verdict(2, action="issue-to-pr", **{"class": "actionable"})
        self.assertEqual(self.read(verdict, 2)["open_prs_referencing"], 0)
        self.items[[i["number"] for i in self.items].index(1)]["linked_issues"] = ["#2", "#3"]
        self.assertEqual(self.read(verdict, 2)["open_prs_referencing"], 1)

    def test_disputed_entries(self):
        root = self.tmp / "root"
        (root / "harness").mkdir(parents=True)
        shutil.copy(ROOT / "decisions.yaml", root)
        in_force = hl.load_yaml(ROOT / "decisions.yaml")["in_force"]["source"]
        ids = [entry["id"] for entry in hl.load_yaml(ROOT / "decisions.yaml")["decisions"]]
        (root / "harness" / "baseline.yaml").write_text("p03: another\n")
        self.assertEqual(live.disputed_entries(self.gh, ORG, self.policy, root), sorted(ids))
        (root / "harness" / "baseline.yaml").write_text(f"p03: {in_force}\n")
        self.fake.routes[f"/repos/{ORG}/.github/issues"] = [{"title": f"Change {ids[0]}", "body": None}]
        self.assertEqual(live.disputed_entries(self.gh, ORG, self.policy, root), [ids[0]])

    def test_steward_pull_requests_are_counted(self):
        own = self.policy["steward"]["identities"]["own_authors"][0]
        rows = [{"item": {"kind": "pr", "repository": REPO, "author": author, "created_at": at}}
                for author, at in ((own, ago(0)), (own, ago(3)), ("someone", ago(0)))]
        self.assertEqual(live.usage(rows, self.policy, NOW), {"prs_opened_today": 1, "open_steward_prs": {REPO: 2}})


if __name__ == "__main__":
    unittest.main()
