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
    policy["steward"]["freeze_windows"] = []       # the calendar is tested on its own
    reserved = policy["steward"]["reserved"]       # the unaccepted safety map is tested on its own
    reserved["safety_map_accepted_repositories"] = list(reserved["keyword_repositories"])
    return policy


def activated(policy):
    """The policy as the v3 proposal would make it at stage 3 (#106): ordinary firmware and contracts
    leave tier C. Today it is inactive; this shows that the steward's own guards still hold then."""
    tier_c = policy["tiers"]["C"]
    tier_c["repositories"] = [repo for repo in tier_c["repositories"] if not repo.endswith("-fw")]
    tier_c["paths"] = [glob for glob in tier_c["paths"] if glob not in ("**/*.msg", "**/*.srv", "**/*.action")]
    return policy


def case(**over):
    data = {
        "item": {"repository": REPO, "kind": "pr", "number": 12, "created_at": days_ago(20),
                 "files": ["site/build.py", "site/pages/index.md"], "files_complete": True, "labels": [],
                 "draft": False, "author": "contributor", "ai_disclosed": False,
                 "safety_hits": [], "base_ref": "main", "default_branch": "main",
                 "reopened_after_steward_close": False, "hardware_evidence_requested": False, "cycles": 1,
                 "revision": "rev-1"},
        "verdict": {"valid": True, "errors": [], "repository": REPO, "kind": "pr", "number": 12, "head_sha": HEAD,
                    "class": "current", "action": "merge", "register_entries": [], "value_units": [],
                    "required_fixes": [], "depends_on": [], "restores_removed_code": False,
                    "contradicts_decision": False, "reverses_newer_work": False},
        "staleness": {"head_sha": HEAD, "default_sha": MAIN, "applies": "clean", "net_change": True,
                      "landed": "none", "stacked": False},
        "proof": {"head_sha": HEAD, "default_sha": MAIN,
                  "default": {"result": "PASS", "tests_executed": 40}, "merged": {"result": "PASS", "tests_executed": 41}},
        "live": {"state": "open", "complete": True, "read_at": NOW.isoformat(), "author_has_write": True,
                 "head_sha": HEAD, "default_sha": MAIN, "default_branch_red": False,
                 "failed_checks": [], "required_status_checks": ["DCO", "license/cla"],
                 "statuses": {"DCO": "success", "license/cla": "success"}, "changes_requested": False,
                 "requires_code_owner_review": True, "steward_can_bypass": True, "code_owner_approved": False,
                 "notice": {"kind": "merge", "head_sha": HEAD, "created_at": hours_ago(25)},
                 "human_comments_after_notice": 0, "disputed_entries": [], "destinations": {}, "panel": {},
                 "workflow_guard": None, "contract_change_request_accepted": False, "people_after_snapshot": 0,
                 "revision": "rev-1"},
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
    if now is not NOW and data["live"].get("read_at") == NOW.isoformat():
        data["live"]["read_at"] = now.isoformat()      # the publisher reads right before it acts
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
        self.assertAction(case(item__created_at=days_ago(14)), "notice-merge")       # the notice starts now, not earlier
        self.assertEqual(run(case(item__created_at=days_ago(30, -1)))["band"], "14-to-30")
        self.assertEqual(run(case(item__created_at=days_ago(30)))["band"], "30-plus")

    def test_tier_c_d_and_unknown_are_never_merged(self):
        self.assertAction(case(item__files=["site/build.py", ".github/workflows/ci.yml"]), "hand-to-human", "tier D")
        hw = "openamr-platform-hw"   # shared rules v3: every path of the hardware repositories is tier C
        self.assertAction(case(item__repository=hw, verdict__repository=hw, item__files=["mechanical/cad/plate.step"]),
                          "hand-to-human", "tier C")
        self.assertAction(case(item__files=[]), "hand-to-human", "tier unknown")
        self.assertAction(case(item__files_complete=False), "hand-to-human", "tier unknown")
        # A rename counts with its old path: the publisher passes both names.
        self.assertAction(case(item__files=["docs/guide.md", ".github/workflows/ci.yml"]), "hand-to-human", "tier D")

    def test_contracts_are_tier_c_and_a_change_request_does_not_open_them(self):
        # #106 at cff1c27: .msg, .srv and .action files stay tier C and human approved, also in v3.
        msg = dict(item__files=["ros2/src/pkg/msg/State.msg"])
        for accepted in (False, True):
            data = case(live__contract_change_request_accepted=accepted, **msg)
            self.assertEqual(self.assertAction(data, "hand-to-human", "tier C")["tier"], "C")
        later = activated(base_policy())
        self.assertAction(case(**msg), "comment-only", "contract change request", policy=later)
        self.assertAction(case(live__contract_change_request_accepted=True, **msg), "merge", policy=later)

    def test_launch_files_docking_and_the_robot_model_are_tier_c(self):
        for path in ("ros2/src/pkg/launch/bringup.launch.py", "ros2/src/openamrobot_docking/src/dock.py",
                     "ros2/src/pkg/urdf/base.urdf.xacro"):
            self.assertEqual(self.assertAction(case(item__files=[path]), "hand-to-human")["tier"], "C", path)

    def test_hardware_repositories_are_tier_c_as_a_whole(self):
        # Shared rules v3 (7 Dec 2026): the hardware repositories stay tier C, electrical and mechanical design.
        for repo in ("openamr-platform-hw", "openamr-upperbody-hw"):
            policy = base_policy()
            policy["repositories"][repo]["proof_ready"] = True
            policy["steward"]["reserved"]["safety_map_accepted_repositories"] = [repo]
            docs = case(item__repository=repo, item__files=["docs/readme.md"], verdict__repository=repo)
            self.assertEqual(self.assertAction(docs, "hand-to-human", "tier C", policy=policy)["tier"], "C")

    def test_firmware_is_tier_c_as_a_whole_until_v3_is_activated(self):
        for repo in ("openamr-platform-fw", "openamr-upperbody-fw"):
            policy = base_policy()
            policy["repositories"][repo]["proof_ready"] = True
            for path in ("docs/readme.md", "app/can/transport.c"):
                data = case(item__repository=repo, item__files=[path], verdict__repository=repo)
                self.assertEqual(self.assertAction(data, "hand-to-human", "tier C", policy=policy)["tier"], "C")
            activated(policy)
            docs = case(item__repository=repo, item__files=["docs/readme.md"], verdict__repository=repo)
            self.assertEqual(self.assertAction(docs, "merge", policy=policy)["tier"], "A")
            code = case(item__repository=repo, item__files=["app/can/transport.c"], verdict__repository=repo)
            self.assertEqual(self.assertAction(code, "merge", policy=policy)["tier"], "B")
            # The per-repository brake still works when the owner sets it.
            policy["repositories"][repo]["steward"] = "review"
            self.assertAction(docs, "hand-to-human", "review-only repository", policy=policy)
            policy["repositories"][repo]["steward"] = "full"
            policy["steward"]["review_only_repositories"] = [repo]
            self.assertAction(docs, "hand-to-human", "review-only repository", policy=policy)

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
        self.assertAction(case(live__required_status_checks=None), "wait", "live facts incomplete")
        self.assertAction(case(live__changes_requested=True), "comment-only", "requested changes")
        out = self.assertAction(case(live__steward_can_bypass=False), "hand-to-human", "no review exception")
        self.assertIs(out["ready"], True)
        # A failing condition is reported as such, not as a ready hand-over.
        self.assertAction(case(live__steward_can_bypass=False, live__failed_checks=["quality/test"]), "comment-only", "a check failed")
        self.assertAction(case(live__steward_can_bypass=False, live__notice=None), "hand-to-human", "no review exception")
        self.assertAction(case(live__steward_can_bypass=False, live__requires_code_owner_review=False), "merge")
        self.assertIs(self.assertAction(case(live__author_has_write=False), "hand-to-human")["ready"], True)
        self.assertAction(case(live__steward_can_bypass=False, live__code_owner_approved=True), "merge")

    def test_red_or_unread_default_branch_blocks_every_merge(self):
        self.assertAction(case(live__default_branch_red=True), "wait", "red")
        data = case()
        del data["live"]["default_branch_red"]
        self.assertAction(data, "wait", "red")

    def test_a_persons_draft_merges_only_from_21_days_and_after_48_hours(self):
        self.assertAction(case(item__draft=True), "comment-only", "younger than 21 days")
        old = dict(item__draft=True, item__created_at=days_ago(23))
        self.assertAction(case(**old), "wait", "merge notice running")              # the notice is 25 hours old
        self.assertAction(case(live__notice=None, **old), "notice-merge", "48 hour notice")
        self.assertAction(case(live__notice={"kind": "merge", "head_sha": HEAD, "created_at": hours_ago(48)}, **old), "merge")
        policy = base_policy()
        policy["steward"]["drafts"]["person_authored"] = {"merge": "never", "min_age_days": 21}
        self.assertAction(case(live__notice={"kind": "merge", "head_sha": HEAD, "created_at": hours_ago(48)}, **old),
                          "comment-only", "draft by a person", policy=policy)

    def test_an_agent_authored_draft_merges_after_the_24_hour_notice(self):
        self.assertAction(case(item__draft=True, item__ai_disclosed=True), "merge")
        policy = base_policy()
        policy["steward"]["drafts"]["agent_authored"] = "never-merge"
        self.assertAction(case(item__draft=True, item__ai_disclosed=True), "comment-only", "not merged by policy", policy=policy)

    def test_own_pull_requests_need_both_independent_reviewers(self):
        for bot in ("openamrobot-steward[bot]", "openamrobot-harness[bot]"):
            own = dict(item__author=bot, item__draft=True, live__author_has_write=None)
            self.assertAction(case(**own), "comment-only", "both independent reviewers")
            self.assertAction(case(live__panel={"reviewer": "merge", "verifier": "comment-only"}, **own),
                              "comment-only", "both independent reviewers")
            self.assertAction(case(live__panel={"reviewer": "merge", "verifier": "merge"}, **own), "merge")
        policy = base_policy()
        policy["steward"]["own_work"]["merge"] = "never"
        self.assertAction(case(item__author="openamrobot-harness[bot]", live__panel={"reviewer": "merge", "verifier": "merge"}),
                          "comment-only", "both independent reviewers", policy=policy)

    def test_a_contribution_from_outside_is_proven_then_accepted_by_a_maintainer(self):
        out = self.assertAction(case(live__author_has_write=False), "hand-to-human", "a maintainer accepts")
        self.assertEqual(out["tier"], "B")
        # A failing condition is reported as such, not as a hand-over.
        self.assertAction(case(live__author_has_write=False, live__failed_checks=["quality/test"]), "comment-only", "a check failed")
        # A private organization member shows as CONTRIBUTOR; write access to the repository decides.
        self.assertAction(case(item__author_association="CONTRIBUTOR", live__author_has_write=True), "merge")

    def test_workflow_and_contract_changes_need_their_own_proof(self):
        old_draft = dict(item__draft=True, item__ai_disclosed=True, item__created_at=days_ago(23))
        workflow = dict(item__files=["site/build.py", ".github/workflows/ci.yml"], **old_draft)
        # Shared rules v3: a workflow (tier D) is never merged by an agent; with the 5 Dec demotion
        # switched back on in the policy, the workflow guard still has to pass.
        self.assertAction(case(live__workflow_guard="pass", **workflow), "hand-to-human", "tier D")
        demoting = base_policy()
        demoting["steward"]["stale_drafts"]["demote_tiers"] = ["C", "D"]
        self.assertAction(case(**workflow), "comment-only", "workflow guard did not pass", policy=demoting)
        self.assertAction(case(live__workflow_guard="fail", **workflow), "comment-only", "workflow guard did not pass",
                          policy=demoting)
        self.assertAction(case(live__workflow_guard="pass", **workflow), "merge", policy=demoting)
        contract = dict(item__files=["ros2/src/pkg/msg/State.msg"], **old_draft)
        self.assertAction(case(live__contract_change_request_accepted=True, **contract), "hand-to-human", "tier C")
        self.assertAction(case(**contract), "comment-only", "without an accepted contract change request", policy=demoting)
        self.assertAction(case(live__contract_change_request_accepted=True, **contract), "merge", policy=demoting)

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
        policy["steward"]["freeze_windows"][0]["allow_labels"] = ["rc.2"]
        self.assertAction(case(item__labels=["rc.2"]), "merge", policy=policy)
        policy["steward"]["freeze_windows"][0]["except_repositories"] = [REPO]
        self.assertAction(case(), "merge", policy=policy)

    def test_the_committed_policy_carries_the_rc2_freeze(self):
        policy = hl.load_policy(ROOT)
        policy["repositories"]["openamrobot-ui"]["proof_ready"] = True
        ui = case(item__repository="openamrobot-ui", verdict__repository="openamrobot-ui", item__files=["web/src/pages/Dashboard.jsx"])
        self.assertAction(ui, "wait", "release freeze rc.2", policy=policy)
        self.assertAction(ui, "merge", policy=policy, now=dt.datetime(2026, 12, 19, 12, 0, 0, tzinfo=dt.timezone.utc))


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
        out = self.assertAction(case(switches__stage="4"), "none")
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


class StaleDrafts(Base):
    """Old drafts. The owner decision of 5 Dec 2026 made a tier C or D draft of 21 days tier B.
    Shared rules v3 (7 Dec 2026) say an agent never merges a tier C or D path, so the committed
    policy demotes nothing (demote_tiers is empty). The mechanism stays and is tested with it on."""

    WORKFLOW = dict(item__files=[".github/workflows/ci.yml"], live__workflow_guard="pass")

    def demoting(self):
        policy = base_policy()
        policy["steward"]["stale_drafts"]["demote_tiers"] = ["C", "D"]
        return policy

    def old(self, days=21, **over):
        base = dict(item__draft=True, item__ai_disclosed=True, item__created_at=days_ago(days))
        base.update(over)
        return case(**base)

    def test_the_committed_policy_demotes_nothing(self):
        self.assertEqual(base_policy()["steward"]["stale_drafts"]["demote_tiers"], [])
        out = self.assertAction(self.old(**self.WORKFLOW), "hand-to-human", "tier D")
        self.assertEqual((out["tier"], out["demoted"]), ("D", False))
        self.assertAction(self.old(60, **self.WORKFLOW), "hand-to-human", "tier D")

    def test_tier_d_drafts_fall_to_tier_b_at_21_days_to_the_second_when_switched_on(self):
        policy = self.demoting()
        out = self.assertAction(self.old(**self.WORKFLOW), "notice-merge", policy=policy)
        self.assertEqual((out["tier"], out["path_tier"], out["demoted"], out["reserved"]), ("B", "D", True, False))
        young = self.assertAction(self.old(21, item__created_at=days_ago(21, -1), **self.WORKFLOW), "hand-to-human",
                                  "tier D", policy=policy)
        self.assertEqual((young["tier"], young["demoted"]), ("D", False))

    def test_only_drafts_are_demoted(self):
        ready = case(item__created_at=days_ago(40), **self.WORKFLOW)
        self.assertAction(ready, "hand-to-human", "tier D", policy=self.demoting())

    def test_a_demoted_draft_still_needs_every_merge_condition(self):
        policy, wf = self.demoting(), self.WORKFLOW
        self.assertAction(self.old(proof__merged={"result": "FAIL", "tests_executed": 41}, **wf), "comment-only",
                          "fail on the pull request merged", policy=policy)
        self.assertAction(self.old(switches__merge="A", **wf), "comment-only", "does not allow tier B", policy=policy)
        self.assertAction(self.old(live__notice=None, **wf), "notice-merge", policy=policy)
        self.assertAction(self.old(staleness__applies="conflicts", **wf), "comment-only", "does not apply cleanly", policy=policy)
        self.assertAction(self.old(item__files=[".github/workflows/ci.yml"]), "comment-only", "workflow guard", policy=policy)

    def test_an_old_demoted_draft_can_be_closed_with_salvage(self):
        verdict = dict(case()["verdict"], **{"class": "already-landed"}, action="close")
        data = self.old(24, item__files=[".github/workflows/ci.yml"], verdict=verdict, staleness__landed="full",
                        staleness__net_change=False, live__notice={"kind": "close", "head_sha": HEAD, "created_at": hours_ago(49)})
        self.assertAction(data, "close", policy=self.demoting())
        self.assertAction(data, "hand-to-human", "tier D")

    def test_the_reserved_core_is_never_demoted(self):
        reserved = self.old(item__files=["ros2/src/nav/config/robot_joint_limits.yaml"])
        self.assertAction(reserved, "hand-to-human", "reserved (safety)", policy=self.demoting())

    def test_demotion_can_be_switched_off_in_policy(self):
        policy = self.demoting()
        del policy["steward"]["stale_drafts"]
        self.assertAction(self.old(**self.WORKFLOW), "hand-to-human", "tier D", policy=policy)

class ReservedCore(Base):
    """Safety, the steward's own authority, legal texts and the register stay with people at any age."""

    def old(self, repo, files, **over):
        policy = base_policy()
        policy["repositories"][repo]["proof_ready"] = True
        base = dict(item__repository=repo, verdict__repository=repo, item__files=files, item__draft=True,
                    item__ai_disclosed=True, item__created_at=days_ago(60))
        base.update(over)
        return case(**base), policy

    def test_reserved_paths_are_never_demoted_and_are_flagged_urgent(self):
        cases = [
            ("openamr-platform-fw", ["firmware/drive/include/oamr/drive_safety_hooks.h"], "reserved (safety)"),
            ("openamr-platform-fw", ["firmware/app/ESTOP_monitor.c"], "reserved (safety)"),
            ("openamr-platform-fw", ["boards/nucleo_h723zg/OpenAMRobot.ioc"], "reserved (safety)"),
            ("openamr-upperbody-fw", ["firmware/ctl017/monitor/main.c"], "reserved (safety)"),
            ("openamr-platform-hw", ["electrical/wiring/harness_endpoints.csv"], "reserved (safety)"),
            ("openamr-platform-sw", ["ros2/src/openamrobot_nav2/config/twist_mux.yaml"], "reserved (safety)"),
            ("openamr-platform-sw", ["ros2/src/openamrobot_nav2/openamrobot_nav2/safety_stop_gate_node.py"], "reserved (safety)"),
            ("openamrobot-ui", ["web/src/shared/motion/softwareStop.js"], "reserved (safety)"),
            ("openamrobot-docs", ["LICENSE"], "reserved (legal)"),
            ("openamrobot-docs", ["NOTICE.md"], "reserved (legal)"),
            ("openamrobot-docs", ["AGENTS.md"], "reserved (authority)"),
            ("openamrobot-docs", [".github/CODEOWNERS"], "reserved (authority)"),
            (".github", ["harness/policy.yaml"], "reserved (authority)"),
            (".github", ["tools/steward_gate.py"], "reserved (authority)"),
            (".github", ["decisions.yaml"], "reserved (register)"),
        ]
        for repo, files, reason in cases:
            data, policy = self.old(repo, files + ["docs/notes.md"])
            out = self.assertAction(data, "hand-to-human", reason, policy=policy)
            self.assertEqual((out["reserved"], out["demoted"], out["urgent"]), (True, False, True), files)

    def test_a_safety_keyword_in_a_changed_line_reserves_an_innocent_file(self):
        data, policy = self.old("openamr-platform-fw", ["app/loop.c"], item__safety_hits=["e-stop in app/loop.c"])
        self.assertAction(data, "hand-to-human", "matches a safety keyword", policy=policy)
        data, policy = self.old("openamr-platform-fw", ["app/loop.c"])
        self.assertAction(data, "hand-to-human", "tier C", policy=policy)
        self.assertAction(data, "merge", policy=activated(policy))
        # The keyword scan is for firmware and hardware repositories; elsewhere the paths decide.
        data, policy = self.old("openamrobot-docs", ["site/build.py"], item__safety_hits=["e-stop in site/build.py"])
        self.assertAction(data, "merge", policy=policy)

    def test_a_young_reserved_item_is_not_urgent_and_a_workflow_in_a_product_repository_is_not_reserved(self):
        data, policy = self.old("openamrobot-docs", ["LICENSE"], item__created_at=days_ago(15))
        self.assertFalse(self.assertAction(data, "hand-to-human", "reserved (legal)", policy=policy)["urgent"])
        data, policy = self.old("openamrobot-docs", [".github/workflows/docs.yml"], live__workflow_guard="pass")
        # Not reserved, but tier D: under shared rules v3 a person merges it.
        out = self.assertAction(data, "hand-to-human", "tier D", policy=policy)
        self.assertFalse(out["reserved"])

    def test_a_reserved_item_that_already_landed_is_still_closed_by_a_person(self):
        verdict = dict(case()["verdict"], **{"class": "already-landed"}, action="close")
        data, policy = self.old("openamrobot-docs", ["LICENSE"], verdict=verdict, staleness__landed="full")
        self.assertAction(data, "hand-to-human", "reserved (legal)", policy=policy)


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


class NoticeEligibility(Base):
    """A notice counts only when it was posted after the item became eligible and nothing that
    decides eligibility changed since. Reported by the independent test lane, 13 Dec 2026."""

    @staticmethod
    def notice(hours, kind="merge", head=HEAD):
        return {"kind": kind, "head_sha": head, "created_at": hours_ago(hours)}

    def test_a_notice_from_before_day_14_does_not_count(self):
        item = dict(item__created_at=days_ago(15))
        self.assertAction(case(live__notice=self.notice(24 * 5), **item), "notice-merge")
        self.assertAction(case(live__notice=self.notice(24.01), **item), "notice-merge")
        self.assertAction(case(live__notice=self.notice(24), **item), "merge")          # posted on day 14 to the second
        self.assertAction(case(live__notice=self.notice(24 * 400), **item), "notice-merge")      # older than the item

    def test_a_persons_draft_needs_a_notice_from_day_21_on(self):
        draft = dict(item__draft=True, item__ai_disclosed=False)
        early, later = dict(draft, item__created_at=days_ago(21)), dict(draft, item__created_at=days_ago(23))
        self.assertAction(case(live__notice=self.notice(24 * 6), **early), "notice-merge", "48 hour notice")
        self.assertAction(case(live__notice=self.notice(48.01), **later), "notice-merge", "48 hour notice")
        self.assertAction(case(live__notice=self.notice(48), **later), "merge")
        self.assertAction(case(live__notice=self.notice(47.9), **later), "wait", "merge notice running")

    def test_a_demoted_draft_needs_a_notice_from_day_21_on(self):
        policy = base_policy()
        policy["steward"]["stale_drafts"]["demote_tiers"] = ["C", "D"]
        draft = dict(item__draft=True, item__ai_disclosed=True, item__files=["launch/robot.launch.py"])
        self.assertAction(case(live__notice=self.notice(24 * 3), item__created_at=days_ago(22), **draft), "notice-merge",
                          policy=policy)
        self.assertAction(case(live__notice=self.notice(24), item__created_at=days_ago(22), **draft), "merge", policy=policy)

    def test_a_close_notice_from_before_day_14_does_not_count(self):
        for make, head in ((close_case, HEAD), (issue_case, "rev-1")):
            item = dict(item__created_at=days_ago(16))
            self.assertAction(make(live__notice=self.notice(24 * 4, "close", head), **item), "notice-close")
            self.assertAction(make(live__notice=self.notice(48, "close", head), **item), "close")

    def test_a_change_of_eligibility_after_the_notice_starts_a_new_one(self):
        for fact in ("labels_changed_at", "eligibility_changed_at"):
            self.assertAction(case(**{f"item__{fact}": hours_ago(2)}), "notice-merge")
            self.assertAction(case(**{f"item__{fact}": hours_ago(26)}), "merge")
            self.assertAction(case(**{f"item__{fact}": None}), "merge")
            self.assertAction(case(**{f"item__{fact}": "rubbish"}), "wait", "notice time")

    def test_a_notice_without_a_usable_time_writes_nothing(self):
        for bad in (None, "", "rubbish", 5, "2026-12-01T00:00:00", hours_ago(-2)):        # the last two: no zone, future
            for make, kind, head in ((case, "merge", HEAD), (close_case, "close", HEAD), (issue_case, "close", "rev-1")):
                with self.subTest(bad=bad, make=make.__name__):
                    self.assertAction(make(live__notice={"kind": kind, "head_sha": head, "created_at": bad}), "wait", "notice time")
        self.assertAction(case(live__notice={"kind": "merge", "head_sha": HEAD}), "wait", "notice time")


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
        self.assertAction(close_case(item__files=[".github/workflows/ci.yml"]), "hand-to-human", "tier D")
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
    data = case(verdict=verdict, item__kind="issue", item__files=None, live__head_sha=None, live__revision="rev-1",
                live__notice={"kind": "close", "head_sha": "rev-1", "created_at": hours_ago(50)},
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
        self.assertAction(issue_case("duplicate", verdict__value_units=[unit("issue-note", "openamrobot-docs#3")],
                                     live__destinations={"openamrobot-docs#3": "open"}), "close")
        self.assertAction(issue_case("obsolete-by-decision"), "hand-to-human", "decision reference")
        self.assertAction(issue_case("obsolete-by-decision", verdict__register_entries=["LIFT"]), "close")

    def test_issue_to_pr_switch_existing_work_and_caps(self):
        self.assertAction(issue_case("actionable", "issue-to-pr"), "open-steward-pr")
        self.assertAction(issue_case("actionable", "issue-to-pr", switches__issue_pr="false"), "comment-only", "switch is off")
        self.assertAction(issue_case("actionable", "issue-to-pr", live__open_prs_referencing=1), "dependent", "already works")
        self.assertAction(issue_case("actionable", "issue-to-pr", usage__prs_opened_today=2), "wait", "daily limit")
        self.assertAction(issue_case("actionable", "issue-to-pr", usage__open_steward_prs={REPO: 1}), "wait")
        self.assertAction(issue_case("actionable", "issue-to-pr", item__created_at=days_ago(2)), "comment-only", "under 14 days")


class Evidence(Base):
    """Missing evidence is not permission (outside final check, 6 Dec 2026). Each test removes or
    ages one input and expects that nothing is written."""

    def test_write_access_needs_positive_evidence_read_at_action_time(self):
        for unproven in (False, None):
            out = self.assertAction(case(live__author_has_write=unproven), "hand-to-human", "not confirmed")
            self.assertEqual(out["tier"], "B")
        # The association GitHub shows decides nothing, and neither does an older inventory record.
        self.assertAction(case(item__author_association="MEMBER", live__author_has_write=False), "hand-to-human")
        self.assertAction(case(item__author_association="OWNER", live__author_has_write=None), "hand-to-human")
        self.assertAction(case(item__author_has_write=True, live__author_has_write=False), "hand-to-human", "not confirmed")
        self.assertAction(case(item__author_association="NONE", live__author_has_write=True), "merge")

    def test_every_item_fact_is_needed_before_anything_is_decided(self):
        for name in list(gate.ITEM_FACTS) + list(gate.PR_FACTS):
            data = case()
            del data["item"][name]
            out = self.assertAction(data, "none" if name == "repository" else "wait")
            if name != "repository":
                self.assertIn(name, out["reasons"][0])
        wrong = {"labels": None, "draft": "false", "cycles": True, "files_complete": 1, "author": "", "created_at": 20261211}
        for name, value in wrong.items():
            self.assertAction(case(**{f"item__{name}": value}), "wait", "inventory record is incomplete")
        # The opt-out lives in the labels: an unread label list stops even a comment.
        comment = case(verdict__action="comment-only", item__labels=None)
        self.assertAction(comment, "wait", "inventory record is incomplete")
        self.assertAction(case(item__kind="discussion"), "wait", "kind")
        for name in gate.ISSUE_FACTS:
            data = issue_case()
            del data["item"][name]
            self.assertAction(data, "wait", name)

    def test_every_live_fact_of_a_write_path_is_needed(self):
        paths = {"merge": case, "close": close_case, "issue-close": issue_case,
                 "issue-to-pr": lambda: issue_case("actionable", "issue-to-pr")}
        for path, build in paths.items():
            self.assertNotEqual(run(build())["action"], "wait", path)
            for name in gate.LIVE_FACTS[path]:
                data = build()
                del data["live"][name]
                out = self.assertAction(data, "wait")
                if name == "head_sha" and path != "issue-close":
                    continue      # caught one step earlier: the verdict is for a head that was not read
                if name == "revision":
                    continue      # caught one step earlier: the text cannot be compared with the snapshot
                self.assertIn("live facts incomplete", out["reasons"][0], path)
                self.assertIn(name, out["reasons"][0], path)
        wrong = {"human_comments_after_notice": None, "statuses": [], "failed_checks": None, "changes_requested": 0,
                 "default_branch_red": None, "disputed_entries": None, "author_has_write": "yes", "notice": []}
        for name, value in wrong.items():
            self.assertAction(case(**{f"live__{name}": value}), "wait", "live facts incomplete")
        self.assertAction(case(live__human_comments_after_notice=True), "wait", "human_comments_after_notice")

    def test_a_read_that_did_not_finish_or_is_old_writes_nothing(self):
        def read(minutes):
            return (NOW - dt.timedelta(minutes=minutes)).isoformat()
        self.assertAction(case(live__complete=False), "wait", "finished read")
        data = case()
        del data["live"]["complete"]
        self.assertAction(data, "wait", "finished read")
        self.assertAction(case(live__read_at=read(29)), "merge")
        self.assertAction(case(live__read_at=read(31)), "wait", "read_at")
        self.assertAction(case(live__read_at=read(-5)), "wait", "read_at")
        for bad in (None, "yesterday", "2026-12-11T18:00:00"):
            self.assertAction(case(live__read_at=bad), "wait", "read_at")
        policy = base_policy()
        del policy["steward"]["live_facts"]
        self.assertAction(case(), "wait", "read_at", policy=policy)
        self.assertAction(close_case(live__complete=False), "wait", "finished read")
        self.assertAction(issue_case(live__read_at=read(45)), "wait", "read_at")

    def test_a_review_comment_and_a_hand_over_do_not_need_the_write_facts(self):
        thin = {"state": "open", "head_sha": HEAD, "people_after_snapshot": 0, "revision": "rev-1"}
        self.assertAction(case(verdict__action="comment-only", live=thin), "comment-only")
        self.assertAction(case(verdict__action="hand-to-human", live=thin), "hand-to-human")
        self.assertAction(case(live=thin), "wait", "live facts incomplete")

    def test_a_person_after_the_snapshot_makes_every_action_wait(self):
        # openamrobot-ui#116: a review was posted five minutes after another person's review of
        # the same head, without reading it. The steward answers it in a new cycle instead.
        for action in ("comment-only", "hand-to-human", "merge"):
            self.assertAction(case(verdict__action=action, live__people_after_snapshot=1), "wait",
                              "a person commented or reviewed after the snapshot")
            missing = case(verdict__action=action)
            del missing["live"]["people_after_snapshot"]
            self.assertAction(missing, "wait", "could not be read")
            self.assertAction(case(verdict__action=action, live__people_after_snapshot=True), "wait", "could not be read")

    def test_an_edit_of_the_title_or_description_after_the_snapshot_makes_every_action_wait(self):
        # The models judged the text of the snapshot. "Safety impact: None" edited to name the
        # E-stop afterwards must not be acted on with the old answer (Mohamed, on #124).
        for make in (case, issue_case):
            for action in ("comment-only", "hand-to-human"):
                self.assertAction(make(verdict__action=action, live__revision="rev-2"), "wait",
                                  "title or description changed after the snapshot")
                missing = make(verdict__action=action)
                del missing["live"]["revision"]
                self.assertAction(missing, "wait", "could not be compared")
                unknown = make(verdict__action=action)
                del unknown["item"]["revision"]
                self.assertAction(unknown, "wait", "could not be compared")
        self.assertAction(case(live__revision="rev-2"), "wait", "title or description changed after the snapshot")

    def test_merge_and_close_are_bound_to_todays_default_branch(self):
        moved = "n" * 40
        # A revert on the default branch during the notice window can undo "already landed".
        self.assertAction(close_case(live__default_sha=moved), "wait", "not for today's default branch")
        self.assertAction(close_case(staleness__default_sha=moved), "wait", "not for today's default branch")
        self.assertAction(close_case("harmful", "close", staleness__landed="none", verdict__contradicts_decision=True,
                                     live__default_sha=moved), "wait", "not for today's default branch")
        self.assertAction(case(staleness__default_sha=moved), "wait", "not for today's default branch")
        self.assertAction(close_case(live__default_sha=""), "wait", "default_sha")

    def test_an_issue_notice_is_bound_to_the_revision_it_was_posted_for(self):
        self.assertAction(issue_case(), "close")
        # The issue was edited after the notice (and before this snapshot): the old notice does not
        # count, a new one starts.
        self.assertAction(issue_case(item__revision="rev-2", live__revision="rev-2"), "notice-close")
        self.assertAction(issue_case(live__notice={"kind": "close", "head_sha": None, "created_at": hours_ago(50)}), "notice-close")
        data = issue_case()
        del data["live"]["revision"]
        self.assertAction(data, "wait", "revision")

    def test_a_duplicate_closes_only_on_the_canonical_issue_the_verdict_names(self):
        note = unit("issue-note", "openamrobot-docs#3")
        self.assertAction(issue_case("duplicate", verdict__value_units=[note],
                                     live__destinations={"openamrobot-docs#3": "open"}), "close")
        self.assertAction(issue_case("duplicate", verdict__value_units=[note],
                                     live__destinations={"openamrobot-docs#3": "exists"}), "close")
        # Another issue in the map is not the canonical one.
        self.assertAction(issue_case("duplicate", verdict__value_units=[note],
                                     live__destinations={"openamrobot-docs#4": "open"}), "hand-to-human", "canonical issue")
        self.assertAction(issue_case("duplicate", live__destinations={"openamrobot-docs#3": "open"}),
                          "hand-to-human", "canonical issue")
        two = [note, unit("issue-note", "openamrobot-docs#4", "U2")]
        self.assertAction(issue_case("duplicate", verdict__value_units=two, live__destinations={
            "openamrobot-docs#3": "open", "openamrobot-docs#4": "open"}), "hand-to-human", "canonical issue")
        itself = unit("issue-note", "openamrobot-docs#12")
        self.assertAction(issue_case("duplicate", verdict__value_units=[itself],
                                     live__destinations={"openamrobot-docs#12": "open"}), "hand-to-human", "canonical issue")

    def test_counters_that_were_not_read_are_not_zero(self):
        units = [unit("steward-pr", "openamrobot-docs#901")]
        for usage in (None, {}, {"prs_opened_today": 0}, {"prs_opened_today": False, "open_steward_prs": {}}):
            self.assertAction(close_case("drifted-valuable", "salvage-then-close", units, usage=usage), "wait", "were not read")
            self.assertAction(issue_case("actionable", "issue-to-pr", usage=usage), "wait", "were not read")

    def test_an_unread_comment_count_voids_the_notice(self):
        START = NOW - dt.timedelta(days=6)
        notice = {"kind": "merge", "head_sha": HEAD, "created_at": hours_ago(25)}
        self.assertEqual(gate.notice_state({"notice": notice, "human_comments_after_notice": 0}, "merge", HEAD, 24, NOW, START)[0], "passed")
        for unread in ({"notice": notice}, {"notice": notice, "human_comments_after_notice": None},
                       {"notice": notice, "human_comments_after_notice": True}):
            self.assertEqual(gate.notice_state(unread, "merge", HEAD, 24, NOW, START)[0], "void")
        self.assertEqual(gate.notice_state({"notice": dict(notice, head_sha=None), "human_comments_after_notice": 0},
                                           "merge", None, 24, NOW, START)[0], "none")

    def test_a_dry_run_returns_no_action_and_keeps_the_plan(self):
        for switches in (dict(switches__stage="4"), dict(switches__stage=""), dict(switches__comment="false")):
            out = run(case(**switches))
            self.assertEqual((out["action"], out["planned_action"], out["dry_run"]), ("none", "merge", True))
        out = run(close_case(switches__stage="0"))
        self.assertEqual((out["action"], out["planned_action"]), ("none", "close"))
        live = run(case())
        self.assertEqual((live["action"], live["planned_action"], live["dry_run"]), ("merge", "merge", False))


class SafetyMap(Base):
    """Unknown means protected: in the repositories whose file names do not say what is safety
    logic, the steward finishes nothing until the electrical owner has accepted the safety map."""

    FW = "openamr-platform-fw"

    def firmware(self, policy, **over):
        policy["repositories"][self.FW]["proof_ready"] = True
        policy["steward"]["freeze_windows"] = []
        base = dict(item__repository=self.FW, verdict__repository=self.FW, item__files=["tools/release/pack.py"])
        base.update(over)
        return case(**base)

    def test_the_committed_policy_accepts_no_safety_map_yet(self):
        reserved = hl.load_policy(ROOT)["steward"]["reserved"]
        self.assertEqual(reserved["safety_map_accepted_repositories"], [])
        self.assertEqual(len(reserved["keyword_repositories"]), 4)

    def test_firmware_and_hardware_are_handed_over_until_their_safety_map_is_accepted(self):
        policy = hl.load_policy(ROOT)
        data = self.firmware(policy)
        out = self.assertAction(data, "hand-to-human", "safety map of this repository is not accepted", policy=policy)
        self.assertEqual((out["tier"], out["reserved"]), ("C", False))
        activated(policy)                # the safety map is a brake of its own, whatever the tier
        out = self.assertAction(data, "hand-to-human", "safety map of this repository is not accepted", policy=policy)
        self.assertEqual((out["tier"], out["reserved"]), ("B", False))
        self.assertAction(self.firmware(policy, verdict__action="close", **{"verdict__class": "already-landed"}),
                          "hand-to-human", "safety map", policy=policy)
        # A review comment is still written, and a young item is still review only.
        self.assertAction(self.firmware(policy, verdict__action="comment-only"), "comment-only", policy=policy)
        self.assertAction(self.firmware(policy, item__created_at=days_ago(3)), "comment-only", "under 14 days", policy=policy)

    def test_an_accepted_repository_follows_the_same_rules_as_every_other(self):
        policy = hl.load_policy(ROOT)
        policy["steward"]["reserved"]["safety_map_accepted_repositories"] = [self.FW]
        self.assertAction(self.firmware(policy), "hand-to-human", "tier C", policy=policy)
        self.assertAction(self.firmware(policy), "merge", policy=activated(policy))
        other = "openamr-upperbody-fw"
        policy["repositories"][other]["proof_ready"] = True
        data = self.firmware(policy, item__repository=other, verdict__repository=other)
        self.assertAction(data, "hand-to-human", "safety map", policy=policy)

    def test_repositories_outside_the_keyword_scan_are_not_touched_by_the_rule(self):
        policy = hl.load_policy(ROOT)
        policy["repositories"][REPO]["proof_ready"] = True
        policy["steward"]["freeze_windows"] = []
        self.assertAction(case(), "merge", policy=policy)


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
