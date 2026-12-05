"""Tests for tools/steward_gate.py: every path from a verdict to an action. The base case is a
tier B pull request, 20 days old, that every rule allows to merge after its notice. Each test
changes one fact and expects the gate to refuse, wait or hand over, so removing a rule from the
gate makes its test fail."""
import copy
import datetime as dt
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import harness_lib as hl  # noqa: E402
import steward_gate as gate  # noqa: E402

NOW = dt.datetime(2026, 12, 11, 18, 0, 0, tzinfo=dt.timezone.utc)
HEAD, MAIN = "a" * 40, "m" * 40
REPO = "openamrobot-docs"


def days_ago(days, seconds=0):
    return (NOW - dt.timedelta(days=days, seconds=seconds)).isoformat().replace("+00:00", "Z")


def hours_ago(hours):
    return (NOW - dt.timedelta(hours=hours)).isoformat().replace("+00:00", "Z")


def base_policy():
    policy = copy.deepcopy(hl.load_policy(ROOT))
    policy["repositories"][REPO]["proof_ready"] = True
    return policy


def case(**over):
    data = {
        "item": {"repository": REPO, "kind": "pr", "number": 12, "created_at": days_ago(20),
                 "files": ["site/build.py", "site/pages/index.md"], "files_complete": True, "labels": [],
                 "draft": False, "author": "contributor", "ai_disclosed": False, "base_ref": "main",
                 "default_branch": "main", "reopened_after_steward_close": False, "cycles": 1},
        "verdict": {"valid": True, "errors": [], "repository": REPO, "kind": "pr", "number": 12, "head_sha": HEAD,
                    "class": "current", "action": "merge", "register_entries": [], "value_units": [],
                    "required_fixes": [], "depends_on": [], "restores_removed_code": False,
                    "contradicts_decision": False, "reverses_newer_work": False},
        "staleness": {"head_sha": HEAD, "default_sha": MAIN, "applies": "clean", "net_change": True,
                      "landed": "none", "stacked": False},
        "proof": {"head_sha": HEAD, "default_sha": MAIN,
                  "default": {"result": "PASS", "tests_executed": 40}, "merged": {"result": "PASS", "tests_executed": 41}},
        "live": {"state": "open", "head_sha": HEAD, "default_sha": MAIN, "default_branch_red": False,
                 "failed_checks": [], "required_status_checks": ["DCO", "license/cla"],
                 "statuses": {"DCO": "success", "license/cla": "success"}, "changes_requested": False,
                 "requires_code_owner_review": True, "steward_can_bypass": True, "code_owner_approved": False,
                 "notice": {"kind": "merge", "head_sha": HEAD, "created_at": hours_ago(25)},
                 "human_comments_after_notice": 0, "disputed_entries": [], "destinations": {}},
        "switches": {"master": "true", "enabled": "true", "stage": "5", "stop_repositories": "", "comment": "true",
                     "close": "true", "merge": "AB", "salvage_pr": "true", "issue_pr": "true"},
        "usage": {"prs_opened_today": 0, "open_steward_prs": {}},
    }
    for path, value in over.items():
        target = data
        keys = path.split("__")
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
    return data


def run(data, policy=None, now=NOW):
    return gate.decide(data["item"], data["verdict"], data["staleness"], data["proof"], data["live"],
                       policy or base_policy(), data["switches"], now, data["usage"])


class Base(unittest.TestCase):
    def assertAction(self, data, action, fragment=None, policy=None, now=NOW):
        out = run(data, policy, now)
        self.assertEqual(out["action"], action, out)
        if fragment:
            self.assertTrue(any(fragment in reason for reason in out["reasons"]), out["reasons"])
        return out


class Merge(Base):
    def test_base_case_merges_with_the_head_sha_as_guard(self):
        out = self.assertAction(case(), "merge")
        self.assertEqual((out["sha"], out["method"], out["tier"], out["band"], out["dry_run"]),
                         (HEAD, "squash", "B", "14-to-30", False))

    def test_notice_comes_first_then_the_window_then_the_merge(self):
        self.assertAction(case(live__notice=None), "notice-merge")
        out = self.assertAction(case(live__notice={"kind": "merge", "head_sha": HEAD, "created_at": hours_ago(23.9)}),
                                "wait", "merge notice running")
        self.assertTrue(out["due"])
        self.assertAction(case(live__notice={"kind": "merge", "head_sha": HEAD, "created_at": hours_ago(24)}), "merge")
        # A notice for an older head or of the other kind does not count.
        self.assertAction(case(live__notice={"kind": "merge", "head_sha": "b" * 40, "created_at": hours_ago(48)}),
                          "notice-merge")
        self.assertAction(case(live__notice={"kind": "close", "head_sha": HEAD, "created_at": hours_ago(72)}),
                          "notice-merge")

    def test_a_person_commenting_after_the_notice_voids_it(self):
        self.assertAction(case(live__human_comments_after_notice=1), "comment-only", "notice is void")

    def test_age_bands_to_the_second(self):
        self.assertAction(case(item__created_at=days_ago(14, -1)), "comment-only", "under 14 days")
        self.assertAction(case(item__created_at=days_ago(14)), "merge")
        self.assertEqual(run(case(item__created_at=days_ago(30, -1)))["band"], "14-to-30")
        self.assertEqual(run(case(item__created_at=days_ago(30)))["band"], "30-plus")

    def test_tier_c_d_and_unknown_are_never_merged(self):
        self.assertAction(case(item__files=["site/build.py", ".github/workflows/ci.yml"]), "hand-to-human", "tier D")
        self.assertAction(case(item__files=["ros2/src/pkg/msg/State.msg"]), "hand-to-human", "tier C")
        self.assertAction(case(item__files=[]), "hand-to-human", "tier unknown")
        self.assertAction(case(item__files_complete=False), "hand-to-human", "tier unknown")
        # A rename counts with its old path: the publisher passes both names.
        self.assertAction(case(item__files=["docs/guide.md", "launch/robot.launch.py"]), "hand-to-human", "tier C")

    def test_firmware_and_hardware_repositories_are_review_only(self):
        for repo in ("openamr-platform-fw", "openamr-upperbody-fw", "openamr-platform-hw", "openamr-upperbody-hw"):
            data = case(item__repository=repo, item__files=["docs/readme.md"], verdict__repository=repo)
            policy = base_policy()
            policy["repositories"][repo]["proof_ready"] = True
            self.assertAction(data, "hand-to-human", policy=policy)
            # Also when a later harness policy makes firmware paths tier B for supervised agent
            # authoring (shared rules v3): the steward's own list keeps the repository review-only.
            policy["tiers"]["C"]["repositories"] = []
            self.assertAction(data, "hand-to-human", "review-only repository", policy=policy)
            policy["repositories"][repo]["steward"] = "full"
            self.assertAction(data, "hand-to-human", "review-only repository", policy=policy)

    def test_merge_switch_per_tier(self):
        self.assertAction(case(switches__merge="A"), "comment-only", "does not allow tier B")
        self.assertAction(case(switches__merge="off"), "comment-only", "does not allow tier B")
        self.assertAction(case(switches__merge="true"), "comment-only", "does not allow tier B")
        self.assertAction(case(switches__merge="A", item__files=["docs/guide.md"]), "merge")

    def test_proof_on_todays_default_branch_is_required(self):
        policy = base_policy()
        policy["repositories"][REPO]["proof_ready"] = False
        self.assertAction(case(), "comment-only", "proof_ready is false", policy=policy)
        self.assertAction(case(proof=None), "wait", "no proof")
        self.assertAction(case(proof__default_sha="o" * 40), "wait", "not for the current head on today's default branch")
        self.assertAction(case(proof__head_sha="b" * 40), "wait", "not for the current head")
        self.assertAction(case(proof__merged={"result": "FAIL", "tests_executed": 41}), "comment-only", "fail on the pull request merged")
        self.assertAction(case(proof__default={"result": "FAIL", "tests_executed": 40}), "comment-only", "before any change")

    def test_test_count_must_not_fall_and_must_not_be_zero(self):
        self.assertAction(case(proof__merged={"result": "PASS", "tests_executed": 39}), "comment-only", "fall from 40 to 39")
        self.assertAction(case(proof__merged={"result": "PASS", "tests_executed": 0},
                               proof__default={"result": "PASS", "tests_executed": 0}), "comment-only", "no executed test count")
        self.assertAction(case(proof__merged={"result": "PASS", "tests_executed": None}), "comment-only", "no executed test count")
        self.assertAction(case(proof__merged={"result": "PASS", "tests_executed": 40}), "merge")

    def test_staleness_must_be_clean_current_and_not_stacked(self):
        self.assertAction(case(staleness__applies="conflicts"), "comment-only", "does not apply cleanly")
        self.assertAction(case(staleness__applies="error"), "comment-only", "does not apply cleanly")
        self.assertAction(case(staleness__net_change=False), "comment-only", "changes nothing")
        self.assertAction(case(staleness__head_sha="b" * 40), "wait", "older head")
        self.assertAction(case(item__base_ref="feature/stack"), "dependent", "based on another branch")
        self.assertAction(case(staleness__stacked=True), "dependent", "based on another branch")

    def test_head_changed_after_the_verdict_starts_a_new_cycle(self):
        self.assertAction(case(live__head_sha="b" * 40), "wait", "head changed after the verdict")

    def test_checks_statuses_reviews_and_rules(self):
        self.assertAction(case(live__failed_checks=["quality/test"]), "comment-only", "a check failed")
        self.assertAction(case(live__statuses={"DCO": "failure", "license/cla": "success"}), "comment-only", "DCO is failure")
        self.assertAction(case(live__statuses={"license/cla": "success"}), "comment-only", "DCO is missing")
        self.assertAction(case(live__statuses={"DCO": "pending", "license/cla": "success"}), "wait", "DCO is pending")
        self.assertAction(case(live__required_status_checks=None), "comment-only", "branch rules were not read")
        self.assertAction(case(live__changes_requested=True), "comment-only", "requested changes")
        self.assertAction(case(live__steward_can_bypass=False), "comment-only", "not a bypass actor")
        self.assertAction(case(live__steward_can_bypass=False, live__code_owner_approved=True), "merge")

    def test_red_or_unread_default_branch_blocks_every_merge(self):
        self.assertAction(case(live__default_branch_red=True), "wait", "red")
        data = case()
        del data["live"]["default_branch_red"]
        self.assertAction(data, "wait", "red")

    def test_drafts_and_own_pull_requests(self):
        self.assertAction(case(item__draft=True), "comment-only", "draft by a person")
        self.assertAction(case(item__draft=True, item__ai_disclosed=True), "merge")
        policy = base_policy()
        policy["steward"]["drafts"]["agent_authored"] = "never-merge"
        self.assertAction(case(item__draft=True, item__ai_disclosed=True), "comment-only", "draft by a person", policy=policy)
        for bot in ("openamrobot-steward[bot]", "openamrobot-harness[bot]"):
            self.assertAction(case(item__author=bot), "comment-only", "adopt, adapt or reject")

    def test_disputed_register_entry_and_freeze_window_wait(self):
        self.assertAction(case(verdict__register_entries=["ESTOP-SCOPE"], live__disputed_entries=["ESTOP-SCOPE", "LIFT"]),
                          "wait", "ESTOP-SCOPE")
        self.assertAction(case(verdict__register_entries=["NAV-LIDAR"], live__disputed_entries=["ESTOP-SCOPE"]), "merge")
        policy = base_policy()
        policy["steward"]["freeze_windows"] = [{"name": "rc.2", "from": "2026-12-11T17:00:00Z",
                                               "to": "2026-12-18T23:59:59Z", "merge_tiers": ["A"]}]
        self.assertAction(case(), "wait", "release freeze rc.2", policy=policy)
        self.assertAction(case(item__files=["docs/guide.md"]), "merge", policy=policy)
        self.assertAction(case(), "merge", policy=policy, now=dt.datetime(2026, 12, 19, 0, 0, 1, tzinfo=dt.timezone.utc))


class StopsAndLabels(Base):
    def test_global_and_repository_stops_write_nothing(self):
        self.assertAction(case(switches__master="false"), "none")
        self.assertAction(case(switches__enabled=""), "none")
        self.assertAction(case(switches__stop_repositories="openamrobot-ui, openamrobot-docs"), "none", "AUTOPILOT_STOP_REPOS")
        self.assertAction(case(item__repository="openamr", verdict__repository="openamr"), "none", "not enrolled")
        self.assertAction(case(live__state="closed"), "none")

    def test_no_ai_and_hold(self):
        self.assertAction(case(item__labels=["no-ai"]), "none", "no-ai")
        self.assertAction(case(item__labels=["hold"]), "comment-only", "hold label")

    def test_stage_below_five_or_comment_switch_off_is_a_dry_run(self):
        out = self.assertAction(case(switches__stage="4"), "merge")
        self.assertTrue(out["dry_run"])
        self.assertTrue(run(case(switches__stage=""))["dry_run"])
        self.assertTrue(run(case(switches__comment="false"))["dry_run"])
        self.assertFalse(run(case())["dry_run"])

    def test_invalid_verdict_is_a_hand_over(self):
        bad = {"valid": False, "errors": ["action force-merge is not one of"], "action": "hand-to-human"}
        self.assertAction(case(verdict=bad), "hand-to-human", "invalid verdict")

    def test_verdict_that_asks_for_a_person_is_respected(self):
        self.assertAction(case(verdict__action="hand-to-human"), "hand-to-human")
        self.assertAction(case(verdict__action="comment-only"), "comment-only")

    def test_cycle_limit_records_a_blocker(self):
        self.assertAction(case(item__cycles=3, verdict__required_fixes=["add the missing test"]), "blocked", "three cycles")
        self.assertAction(case(item__cycles=3), "merge")

    def test_dependent_is_a_label_in_every_tier(self):
        verdict = dict(case()["verdict"], **{"class": "dependent"}, action="keep-open-dependent", depends_on=["openamrobot-docs#3"])
        self.assertAction(case(verdict=verdict), "dependent", "openamrobot-docs#3")
        self.assertAction(case(verdict=verdict, item__files=[".github/workflows/ci.yml"]), "dependent")
        self.assertAction(case(verdict=verdict, item__created_at=days_ago(3)), "comment-only", "under 14 days")


def close_case(cls="already-landed", action="close", units=None, **over):
    verdict = dict(case()["verdict"], **{"class": cls}, action=action, value_units=units or [])
    live_notice = {"kind": "close", "head_sha": HEAD, "created_at": hours_ago(49)}
    data = case(verdict=verdict, live__notice=live_notice, staleness__landed="full", staleness__net_change=False)
    for path, value in over.items():
        target = data
        keys = path.split("__")
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
    return data


def unit(destination, ref, uid="U1"):
    return {"id": uid, "kind": "fix", "summary": "s", "destination": destination, "destination_ref": ref, "evidence_ids": ["E1"]}


class Close(Base):
    def test_already_landed_closes_only_when_the_merged_tree_equals_the_default_branch(self):
        self.assertAction(close_case(), "close")
        self.assertAction(close_case(staleness__landed="partial"), "hand-to-human", "would still change")
        self.assertAction(close_case(staleness__landed="none"), "hand-to-human", "would still change")

    def test_close_notice_is_48_hours(self):
        self.assertAction(close_case(live__notice=None), "notice-close")
        self.assertAction(close_case(live__notice={"kind": "close", "head_sha": HEAD, "created_at": hours_ago(47.9)}),
                          "wait", "close notice running")
        self.assertAction(close_case(live__notice={"kind": "close", "head_sha": HEAD, "created_at": hours_ago(48)}), "close")
        self.assertAction(close_case(live__human_comments_after_notice=2), "comment-only", "notice is void")
        # A merge notice never counts for a close.
        self.assertAction(close_case(live__notice={"kind": "merge", "head_sha": HEAD, "created_at": hours_ago(99)}),
                          "notice-close")

    def test_close_switch_tier_age_and_reopen_protection(self):
        self.assertAction(close_case(switches__close="false"), "comment-only", "close switch is off")
        self.assertAction(close_case(item__files=["firmware/drive/main.c"]), "hand-to-human", "tier C")
        self.assertAction(close_case(item__created_at=days_ago(13)), "comment-only", "under 14 days")
        self.assertAction(close_case(item__reopened_after_steward_close=True), "hand-to-human", "never closes it again")

    def test_salvage_before_close(self):
        units = [unit("steward-pr", "openamrobot-docs#90")]
        salvage = close_case("drifted-valuable", "salvage-then-close", units)
        out = self.assertAction(salvage, "salvage", "not merged")
        self.assertEqual(out["units"], ["U1"])
        # The steward pull request is open: the source waits for it to merge.
        self.assertAction(close_case("drifted-valuable", "salvage-then-close", units,
                                     live__destinations={"openamrobot-docs#90": "open"}), "dependent", "only after")
        # Merged: every unit has its home, the notice passed, the source closes.
        self.assertAction(close_case("drifted-valuable", "salvage-then-close", units,
                                     live__destinations={"openamrobot-docs#90": "merged"}), "close")

    def test_salvage_respects_switch_and_caps(self):
        units = [unit("steward-pr", "new")]
        self.assertAction(close_case("drifted-valuable", "salvage-then-close", units, switches__salvage_pr="false"),
                          "hand-to-human", "salvage switch is off")
        self.assertAction(close_case("drifted-valuable", "salvage-then-close", units, usage__prs_opened_today=2),
                          "wait", "daily limit")
        self.assertAction(close_case("drifted-valuable", "salvage-then-close", units,
                                     usage__open_steward_prs={REPO: 1}), "wait", "already has an open steward pull request")

    def test_a_destination_the_publisher_cannot_find_goes_to_a_person(self):
        self.assertAction(close_case("drifted-valuable", "salvage-then-close", [unit("on-main", "commit 1234abc")]),
                          "hand-to-human", "not verified on the default branch")
        self.assertAction(close_case("drifted-valuable", "salvage-then-close", [unit("open-pr", "openamrobot-docs#74")]),
                          "hand-to-human", "is not open")
        self.assertAction(close_case("drifted-valuable", "salvage-then-close", [unit("open-pr", "openamrobot-docs#74")],
                                     live__destinations={"openamrobot-docs#74": "open"}), "close")
        notes = [unit("issue-note", "openamrobot-docs#5"), unit("retired", "obsolete by LIFT", "U2")]
        self.assertAction(close_case("drifted-valuable", "salvage-then-close", notes), "salvage", "does not exist yet")
        self.assertAction(close_case("drifted-valuable", "salvage-then-close", notes,
                                     live__destinations={"openamrobot-docs#5": "exists"}), "close")

    def test_harmful_needs_a_deterministic_reason(self):
        self.assertAction(close_case("harmful", "close", staleness__landed="none"), "hand-to-human", "harmful without")
        self.assertAction(close_case("harmful", "close", staleness__landed="none", verdict__contradicts_decision=True), "close")
        self.assertAction(close_case("harmful", "close", staleness__landed="none",
                                     proof__merged={"result": "FAIL", "tests_executed": 3}), "close")
        self.assertAction(close_case("harmful", "close", staleness__landed="none", staleness__applies="conflicts"), "close")


def issue_case(cls="solved-on-main", action="issue-close", **over):
    verdict = dict(case()["verdict"], kind="issue", head_sha=None, **{"class": cls}, action=action)
    data = case(verdict=verdict, item__kind="issue", item__files=None, live__head_sha=None,
                live__notice={"kind": "close", "head_sha": None, "created_at": hours_ago(50)},
                live__issue_proof_on_default=True, live__open_prs_referencing=0)
    for path, value in over.items():
        target = data
        keys = path.split("__")
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
    return data


class Issues(Base):
    def test_solved_issue_closes_with_proof_after_the_notice(self):
        self.assertAction(issue_case(), "close")
        self.assertAction(issue_case(live__notice=None), "notice-close")
        self.assertAction(issue_case(live__issue_proof_on_default=False), "hand-to-human", "not found on the default branch")

    def test_hardware_evidence_and_protected_labels_keep_an_issue_with_people(self):
        self.assertAction(issue_case(item__hardware_evidence_requested=True), "hand-to-human", "hardware evidence")
        self.assertAction(issue_case(item__labels=["needs-human:safety"]), "hand-to-human", "tier C")
        self.assertAction(issue_case(item__labels=["tier:C"]), "hand-to-human", "tier C")
        self.assertAction(issue_case(item__reopened_after_steward_close=True), "hand-to-human", "never closes it again")

    def test_duplicate_and_obsolete_need_their_reference(self):
        self.assertAction(issue_case("duplicate"), "hand-to-human", "canonical issue")
        self.assertAction(issue_case("duplicate", live__destinations={"openamrobot-docs#3": "open"}), "close")
        self.assertAction(issue_case("obsolete-by-decision"), "hand-to-human", "decision reference")
        self.assertAction(issue_case("obsolete-by-decision", verdict__register_entries=["LIFT"]), "close")

    def test_issue_to_pr_switch_existing_work_and_caps(self):
        self.assertAction(issue_case("actionable", "issue-to-pr"), "open-steward-pr")
        self.assertAction(issue_case("actionable", "issue-to-pr", switches__issue_pr="false"), "comment-only", "switch is off")
        self.assertAction(issue_case("actionable", "issue-to-pr", live__open_prs_referencing=1), "dependent", "already works")
        self.assertAction(issue_case("actionable", "issue-to-pr", usage__prs_opened_today=2), "wait", "daily limit")
        self.assertAction(issue_case("actionable", "issue-to-pr", usage__open_steward_prs={REPO: 1}), "wait")
        self.assertAction(issue_case("actionable", "issue-to-pr", item__created_at=days_ago(2)), "comment-only", "under 14 days")


class Cli(unittest.TestCase):
    def test_cli_reads_one_json_file(self):
        import contextlib
        import io
        import json
        import tempfile
        data = case()
        data["now"] = NOW.isoformat()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "in.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                self.assertEqual(gate.main(["--input", str(path)]), 0)
        # The command line gives exactly what the function gives on the committed policy
        # (whatever proof_ready says for this repository on the day).
        out = json.loads(buffer.getvalue())
        direct = gate.decide(data["item"], data["verdict"], data["staleness"], data["proof"], data["live"],
                             hl.load_policy(ROOT), data["switches"], NOW, data["usage"])
        self.assertEqual(out, json.loads(json.dumps(direct)))
        expected = "merge" if hl.load_policy(ROOT)["repositories"][REPO]["proof_ready"] else "comment-only"
        self.assertEqual(out["action"], expected)


if __name__ == "__main__":
    unittest.main()
