"""Tests for the steward (Autopilot) section of harness/policy.yaml and for the per-repository
protected paths it relies on. They pin the numbers the owner decided (age bands, notice
windows, caps) and the exact Amazon Bedrock model IDs, so a typo or a quiet change fails here."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import harness_lib as hl  # noqa: E402

POLICY = hl.load_policy(ROOT)
STEWARD = POLICY["steward"]


class RepositoryPaths(unittest.TestCase):
    def tier(self, path, repo):
        return hl.tier_of(path, repo, POLICY)

    def test_ui_motion_and_stop_code_is_tier_c_in_the_ui_repository_only(self):
        for path in ["web/src/shared/motion/softwareStop.js", "web/src/shared/motion/motionGate.js",
                     "web/src/components/MotionStopBanner.jsx", "web/src/pages/DockingControl.jsx",
                     "web/src/pages/MissionRunner.jsx", "web/src/pages/RoutePage.jsx"]:
            self.assertEqual(self.tier(path, "openamrobot-ui"), "C", path)
        self.assertEqual(self.tier("web/src/shared/motion/softwareStop.js", "openamrobot-docs"), "B")
        self.assertEqual(self.tier("web/src/pages/Dashboard.jsx", "openamrobot-ui"), "B")

    def test_command_path_nodes_of_the_navigation_package_are_tier_c(self):
        for name in ["safety_stop_gate_node.py", "ui_cmd_vel_relay_node.py", "navigate_to_pose_goal_proxy_node.py"]:
            self.assertEqual(self.tier(f"ros2/src/openamrobot_nav2/openamrobot_nav2/{name}", "openamr-platform-sw"), "C")
        self.assertEqual(self.tier("ros2/src/openamrobot_nav2/test/test_status_rules.py", "openamr-platform-sw"), "A")

    def test_the_harness_itself_is_tier_d_in_the_github_repository(self):
        for path in ["tools/steward_gate.py", "tools/harness_guard.py", "tests/test_harness.py", "rollout/verify.sh",
                     ".github/PULL_REQUEST_TEMPLATE.md", "public-extract-allowlist.yaml", "harness/policy.yaml"]:
            self.assertEqual(self.tier(path, ".github"), "D", path)
        self.assertEqual(self.tier("tools/build_site.py", "openamrobot-docs"), "B")
        self.assertEqual(self.tier("tests/test_site.py", "openamrobot-docs"), "A")

    def test_register_sync_exception_still_reaches_its_test_files(self):
        self.assertTrue(hl.mission_allows("tests/test_check_decisions.py", ".github", POLICY, "register-sync"))
        ok, _ = hl.allowed_write("tests/test_check_decisions.py", ".github", POLICY, True, mission="register-sync")
        self.assertTrue(ok)
        ok, _ = hl.allowed_write("tests/test_harness.py", ".github", POLICY, True, mission="register-sync")
        self.assertFalse(ok)


class StewardSection(unittest.TestCase):
    def test_age_bands_notice_windows_and_caps_are_the_decided_values(self):
        self.assertEqual(STEWARD["age_bands"], {"review_only_under_days": 14, "autonomous_from_days": 14,
                                                "all_queued_from_days": 30})
        self.assertEqual(STEWARD["notice_hours"], {"merge": 24, "close": 48})
        caps = STEWARD["caps"]
        self.assertEqual((caps["reviewed_items_per_day"], caps["new_prs_per_day_organization"],
                          caps["open_steward_prs_per_repository"], caps["cycles_per_episode"],
                          caps["comments_per_item_per_head"]), (20, 2, 1, 3, 1))
        self.assertEqual(STEWARD["autonomous_tiers"], ["A", "B"])
        self.assertEqual(sum(lane["share"] for lane in STEWARD["queue"]["lanes"]), caps["reviewed_items_per_day"])

    def test_stage_five_allows_tier_a_and_b_merges_and_closes(self):
        stage = POLICY["stages"][5]
        self.assertEqual(stage["name"], "steward")
        for write in ("merge-tier-a", "merge-tier-b", "close-tier-a-b"):
            self.assertIn(write, stage["writes"])
        self.assertEqual(STEWARD["required_stage"], 5)
        # Stages 0 to 4 keep their writes: the steward stage adds, it does not widen the others.
        self.assertEqual(POLICY["stages"][0]["writes"], [])
        self.assertNotIn("merge-tier-b", POLICY["stages"][4]["writes"])

    def test_bedrock_model_ids_are_exact(self):
        models = STEWARD["models"]
        self.assertEqual(models["region"], "eu-central-1")
        self.assertEqual((models["reviewer"]["model_id"], models["reviewer"]["invoke_id"]),
                         ("moonshotai.kimi-k3", "global.moonshotai.kimi-k3"))
        self.assertEqual((models["verifier"]["model_id"], models["verifier"]["invoke_id"]),
                         ("openai.gpt-oss-120b-1:0", "openai.gpt-oss-120b-1:0"))
        self.assertEqual((models["judge"]["model_id"], models["judge"]["invoke_id"]),
                         ("anthropic.claude-fable-5-2", "global.anthropic.claude-fable-5-2"))
        self.assertTrue(models["judge"]["writes_code"])
        self.assertFalse(models["reviewer"].get("writes_code") or models["verifier"].get("writes_code"))
        self.assertTrue(models["all_three_required"])
        self.assertEqual((models["role_arn_variable"], models["account_id_variable"], models["region_variable"]),
                         ("AUTOPILOT_AWS_ROLE_ARN", "AUTOPILOT_AWS_ACCOUNT_ID", "AUTOPILOT_AWS_REGION"))
        self.assertEqual((models["environment"], STEWARD["identities"]["publish_environment"]),
                         ("autopilot-models", "autopilot-publish"))
        self.assertEqual(models["reviewer"]["reasoning_effort"], "high")   # the model default is max

    def test_every_repository_has_a_steward_scope_and_protected_repositories_are_review_only(self):
        protected = set(POLICY["tiers"]["C"]["repositories"])
        self.assertEqual(set(STEWARD["review_only_repositories"]), protected)
        for name, cfg in POLICY["repositories"].items():
            self.assertIn(cfg.get("steward"), ("full", "review"), name)
            self.assertIsInstance(cfg.get("proof_ready"), bool, name)
            if name in protected:
                self.assertEqual(cfg["steward"], "review", name)
                self.assertFalse(cfg["proof_ready"], name)

    def test_switches_are_separate_variables(self):
        switches = STEWARD["switches"]
        names = [switches["enabled"], switches["stage"], switches["stop_repositories"], switches["bypass_repositories"],
                 *switches["actions"].values()]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(all(re.fullmatch(r"AUTOPILOT_[A-Z_]+", name) for name in names), names)
        for action in ("comment", "close", "merge", "salvage_pr", "issue_pr"):
            self.assertIn(action, switches["actions"])

    def test_no_money_figure_is_kept_in_the_policy(self):
        text = (ROOT / "harness" / "policy.yaml").read_text(encoding="utf-8")
        steward_text = text[text.index("\nsteward:"):]
        self.assertIsNone(re.search(r"(\$|USD|EUR|€)\s?\d|\d\s?(USD|EUR|€)", steward_text))
        self.assertEqual(STEWARD["budget"]["on_missing_or_invalid"], "no-model-call")
        self.assertEqual(STEWARD["budget"]["daily_usd_variable"], "AUTOPILOT_DAILY_USD")

    def test_close_and_merge_hard_conditions_are_on(self):
        merge, close = STEWARD["merge"], STEWARD["close"]
        for key in ("require_clean_apply", "require_proof", "require_proof_default_sha_is_current",
                    "require_head_sha_unchanged", "require_default_branch_green", "require_ruleset_status_checks",
                    "require_no_failed_check_on_head", "require_no_changes_requested", "require_base_is_default_branch",
                    "block_when_register_entry_disputed"):
            self.assertIs(merge[key], True, key)
        self.assertEqual(set(merge["block_when"]), {"restores_removed_code", "contradicts_decision", "reverses_newer_work"})
        self.assertEqual(close["already_landed_requires"], "staleness-landed-full")
        self.assertIs(close["every_value_unit_needs_destination"], True)
        self.assertIs(close["never_close_again_after_reopen"], True)
        self.assertEqual(close["steward_pr_destination_counts_when"], "merged")
        self.assertEqual(STEWARD["drafts"]["person_authored"], "never-merge")


if __name__ == "__main__":
    unittest.main()
