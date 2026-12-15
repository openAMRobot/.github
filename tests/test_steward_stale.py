"""Stale draft plan (owner decisions OD-1, OD-2; directive R3): tools/steward_stale.py.

Report and plan only: the tool is proposed and inactive, writes nothing and changes no
tier. Each test pins one rule so that reverting it fails the test."""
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
import harness_lib as hl  # noqa: E402
import steward_stale as st  # noqa: E402

POLICY = hl.load_policy(ROOT)
CFG = st.load_config(ROOT / "tools" / "steward_stale.yaml", POLICY)
T0 = dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc)
HEAD = "a" * 40
OTHER = "b" * 40
H = dt.timedelta(hours=1)
D = dt.timedelta(days=1)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def pr(author="bot", files=("src/openamrobot_ui/app.py",), repo="openamrobot-ui", **extra):
    base = {"number": 7, "repo": repo, "draft": True, "created_at": iso(T0), "updated_at": iso(T0),
            "last_commit_at": iso(T0), "head_recorded_at": iso(T0), "head_sha": HEAD,
            "author_type": author, "files": list(files), "labels": [], "comments": [], "notices": [],
            "linked": []}
    base.update(extra)
    return base


def notice(kind, at, sha=HEAD):
    return {"kind": kind, "head_sha": sha, "posted_at": iso(at)}


def plan(item, at):
    return st.plan(item, at, CFG)


class Config(unittest.TestCase):
    def test_parameters_and_inactive_status(self):
        self.assertEqual(CFG["status"], st.STATUS)
        self.assertIn("inactive until the CI owner and platform lead land it via policy", CFG["status"])
        self.assertEqual((CFG["agent_notice_from_days"], CFG["agent_notice_hours"]), (14, 24))
        self.assertEqual((CFG["human_notice_from_days"], CFG["human_notice_hours"]), (21, 48))
        self.assertEqual(CFG["disposition_days"], 30)
        self.assertEqual(CFG["dispositions"], ["finish", "salvage", "supersede", "close-with-evidence",
                                               "reserved-core-handover"])
        self.assertEqual(CFG["reserved_tiers"], ["C", "D"])

    def test_status_change_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "c.yaml")
            path.write_text("status: active\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                st.load_config(path, POLICY)

    def test_policy_is_not_changed(self):
        # The proposal is not in force: the steward section of the policy lowers no tier by age. The
        # tool itself is tier D like every tool of this repository.
        for rel in ("tools/steward_stale.py", "tools/steward_stale.yaml"):
            self.assertEqual(hl.tier_of(rel, ".github", POLICY), "D", rel)
        self.assertEqual(hl.load_yaml(ROOT / "harness" / "policy.yaml")["steward"]["stale_drafts"]["demote_tiers"], [])

    def test_tool_makes_no_github_write(self):
        text = (ROOT / "tools" / "steward_stale.py").read_text(encoding="utf-8")
        for token in ("urllib", "requests", "harness_gh", "subprocess", "GITHUB_TOKEN"):
            self.assertNotIn(token, text)


class AgentNotice(unittest.TestCase):
    def test_day_13_nothing(self):
        out = plan(pr(), T0 + 13 * D + 23 * H)
        self.assertEqual(out["actions"], [])
        self.assertEqual(out["state"], "fresh")

    def test_day_14_notice_due(self):
        out = plan(pr(), T0 + 14 * D)
        self.assertEqual(out["actions"], ["notice_agent"])

    def test_notice_window_24h(self):
        item = pr(notices=[notice("agent", T0 + 14 * D)])
        out = plan(item, T0 + 14 * D + 23 * H)
        self.assertEqual(out["actions"], [])
        self.assertEqual(out["state"], "notice_running")
        out = plan(item, T0 + 15 * D)
        self.assertEqual(out["actions"], ["eligible_takeover"])

    def test_agent_rule_does_not_apply_to_a_person(self):
        out = plan(pr(author="human"), T0 + 15 * D)
        self.assertEqual(out["actions"], [])


class HumanNotice(unittest.TestCase):
    def test_day_21_notice_due(self):
        self.assertEqual(plan(pr(author="human"), T0 + 20 * D + 23 * H)["actions"], [])
        self.assertEqual(plan(pr(author="human"), T0 + 21 * D)["actions"], ["notice_human"])

    def test_window_48h_then_day_23_eligible(self):
        item = pr(author="human", notices=[notice("human", T0 + 21 * D)])
        self.assertEqual(plan(item, T0 + 22 * D + 23 * H)["actions"], [])
        out = plan(item, T0 + 23 * D)
        self.assertEqual(out["actions"], ["eligible_takeover"])
        self.assertEqual(out["notice_ends"], iso(T0 + 23 * D))

    def test_agent_notice_does_not_count_for_a_person(self):
        item = pr(author="human", notices=[notice("agent", T0 + 21 * D)])
        self.assertEqual(plan(item, T0 + 23 * D)["actions"], ["notice_human"])


class HumanComment(unittest.TestCase):
    def test_comment_after_notice_stops(self):
        item = pr(notices=[notice("agent", T0 + 14 * D)],
                  comments=[{"author_type": "human", "created_at": iso(T0 + 14 * D + H)}])
        out = plan(item, T0 + 31 * D)
        self.assertEqual(out["actions"], ["stop_human_commented"])

    def test_bot_comment_or_earlier_comment_does_not_stop(self):
        item = pr(notices=[notice("agent", T0 + 14 * D)],
                  comments=[{"author_type": "bot", "created_at": iso(T0 + 14 * D + H)},
                            {"author_type": "human", "created_at": iso(T0 + 13 * D)}])
        self.assertEqual(plan(item, T0 + 15 * D)["actions"], ["eligible_takeover"])


class Disposition(unittest.TestCase):
    def test_day_30_requires_disposition_close_needs_replacement(self):
        item = pr(author="human", notices=[notice("human", T0 + 21 * D)])
        self.assertNotIn("require_disposition", plan(item, T0 + 29 * D)["actions"])
        out = plan(item, T0 + 30 * D)
        self.assertEqual(out["actions"], ["eligible_takeover", "require_disposition"])
        self.assertEqual(out["disposition_options"], ["finish", "salvage", "supersede"])
        self.assertIn("close blocked: no replacement or issue that keeps the work is named", out["reasons"])

    def test_close_allowed_with_replacement_and_no_dependency(self):
        item = pr(linked=[{"kind": "pr", "repo": "openamrobot-ui", "number": 9, "relation": "superseded_by",
                           "state": "open"}])
        out = plan(item, T0 + 30 * D)
        self.assertIn("close-with-evidence", out["disposition_options"])

    def test_dependency_blocks_close(self):
        item = pr(linked=[{"kind": "pr", "repo": "openamrobot-ui", "number": 9, "relation": "superseded_by",
                           "state": "open"},
                          {"kind": "issue", "repo": "openamrobot-ui", "number": 3, "relation": "references",
                           "state": "open"}])
        out = plan(item, T0 + 30 * D)
        self.assertIn("require_disposition", out["actions"])
        self.assertNotIn("close-with-evidence", out["disposition_options"])
        self.assertEqual([d["number"] for d in out["dependencies"]], [3])
        closed = pr(linked=[item["linked"][0], dict(item["linked"][1], state="closed")])
        self.assertIn("close-with-evidence", plan(closed, T0 + 30 * D)["disposition_options"])


class ReservedCore(unittest.TestCase):
    def assert_reserved(self, item):
        for day in (14, 21, 23, 30, 90):
            out = plan(dict(item, notices=[notice("agent", T0 + 14 * D), notice("human", T0 + 21 * D)]),
                       T0 + day * D)
            self.assertEqual(out["actions"], ["hold_reserved_core"], (item["files"], day))
            self.assertEqual(out["state"], "reserved_core")
        self.assertTrue(out["urgent"])
        self.assertEqual(out["disposition_options"], ["reserved-core-handover"])

    def test_firmware_repository(self):
        self.assert_reserved(pr(repo="openamr-platform-fw", files=["Core/Src/odometry.c"]))

    def test_msg_file(self):
        self.assert_reserved(pr(repo="openamrobot-interfaces", files=["msg/ArmStatus.msg"]))

    def test_safety_path(self):
        self.assert_reserved(pr(repo="openamr-platform-sw", files=["src/estop_relay.py"]))

    def test_harness_path(self):
        self.assert_reserved(pr(repo=".github", files=["harness/policy.yaml"]))

    def test_one_reserved_file_reserves_the_whole_pr(self):
        self.assert_reserved(pr(files=["src/openamrobot_ui/app.py", "docs/x.md", "launch/ui_launch.py"]))

    def test_tier_label_c_or_d_and_unknown_files(self):
        self.assert_reserved(pr(labels=[{"name": "tier:C"}]))
        self.assert_reserved(pr(files=[]))

    def test_od2_path_tier_is_reported_but_tier_in_force_decides(self):
        out = plan(pr(repo="openamr-platform-fw", files=["Core/Src/odometry.c"]), T0 + 30 * D)
        self.assertEqual((out["tier"], out["tier_path_only"]), ("C", "B"))
        safety = plan(pr(repo="openamr-platform-fw", files=["Core/Src/watchdog.c"]), T0 + 30 * D)
        self.assertEqual(safety["tier_path_only"], "C")


class Labels(unittest.TestCase):
    def test_no_ai_and_hold_are_respected(self):
        for label in ("no-ai", "hold"):
            out = plan(pr(labels=[{"name": label}], notices=[notice("agent", T0 + 14 * D)]), T0 + 31 * D)
            self.assertEqual(out["actions"], [], label)
            self.assertEqual(out["state"], "paused")

    def test_not_a_draft(self):
        self.assertEqual(plan(pr(draft=False), T0 + 40 * D)["actions"], [])


class HeadChange(unittest.TestCase):
    def test_notice_for_another_head_does_not_count(self):
        item = pr(notices=[notice("agent", T0 + 14 * D, sha=OTHER)])
        self.assertEqual(plan(item, T0 + 16 * D)["actions"], ["notice_agent"])

    def test_notice_head_must_match_exactly(self):
        item = pr(notices=[notice("agent", T0 + 14 * D, sha=HEAD[:12])])
        self.assertEqual(plan(item, T0 + 16 * D)["actions"], ["notice_agent"])

    def test_new_head_restarts_the_clock(self):
        pushed = T0 + 20 * D
        item = pr(head_sha=OTHER, head_recorded_at=iso(pushed), last_commit_at=iso(T0),
                  notices=[notice("agent", T0 + 14 * D)])
        out = plan(item, T0 + 31 * D)
        self.assertEqual(out["actions"], [])
        self.assertEqual(out["age_basis"], iso(pushed))
        self.assertEqual(plan(item, pushed + 14 * D)["actions"], ["notice_agent"])

    def test_backdated_commit_never_ages_a_draft(self):
        item = pr(created_at=iso(T0 + 10 * D), head_recorded_at=iso(T0 + 10 * D), last_commit_at=iso(T0))
        self.assertEqual(plan(item, T0 + 15 * D)["actions"], [])

    def test_no_takeover_without_github_recorded_head_time(self):
        item = pr(head_recorded_at=None, notices=[notice("agent", T0 + 14 * D)])
        out = plan(item, T0 + 16 * D)
        self.assertEqual(out["actions"], [])
        self.assertEqual(out["state"], "notice_ended")


class Cli(unittest.TestCase):
    def test_cli_prints_a_plan_per_pr(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "prs.json")
            path.write_text(json.dumps([pr(), pr(repo="openamr-platform-fw", files=["Core/Src/x.c"])]),
                            encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(st.main(["--prs", str(path), "--now", iso(T0 + 14 * D)]), 0)
        result = json.loads(buf.getvalue())
        self.assertEqual(result["writes"], "none")
        self.assertEqual([p["actions"] for p in result["plans"]], [["notice_agent"], ["hold_reserved_core"]])
        for p in result["plans"]:
            self.assertTrue(set(p["actions"]) <= set(st.ACTIONS))


if __name__ == "__main__":
    unittest.main()
