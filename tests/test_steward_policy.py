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

    def reserved(self, path, repo):
        import steward_gate
        return steward_gate.reserved_reasons({"repository": repo, "files": [path]}, POLICY)

    def test_ui_motion_and_stop_code_is_reserved_for_people_in_the_ui_repository_only(self):
        # Shared rules v3 (7 Dec 2026) make UI code tier B for agents; the steward still never finishes it.
        for path in ["web/src/shared/motion/softwareStop.js", "web/src/shared/motion/motionGate.js",
                     "web/src/components/MotionStopBanner.jsx", "web/src/pages/DockingControl.jsx",
                     "web/src/pages/MissionRunner.jsx", "web/src/pages/RoutePage.jsx"]:
            self.assertEqual(self.tier(path, "openamrobot-ui"), "B", path)
            self.assertTrue(self.reserved(path, "openamrobot-ui"), path)
        self.assertFalse(self.reserved("web/src/shared/motion/motionGate.js", "openamrobot-docs"))
        self.assertEqual(self.tier("web/src/shared/motion/softwareStop.js", "openamrobot-docs"), "B")
        self.assertEqual(self.tier("web/src/pages/Dashboard.jsx", "openamrobot-ui"), "B")

    def test_command_path_nodes_of_the_navigation_package_are_reserved_for_people(self):
        for name in ["safety_stop_gate_node.py", "ui_cmd_vel_relay_node.py", "navigate_to_pose_goal_proxy_node.py"]:
            path = f"ros2/src/openamrobot_nav2/openamrobot_nav2/{name}"
            self.assertTrue(self.reserved(path, "openamr-platform-sw"), path)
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
        self.assertEqual(STEWARD["notice_hours"], {"merge": 24, "merge_person_draft": 48, "close": 48})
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
        self.assertEqual([(models[role]["family"], models[role]["model_id"]) for role in ("reviewer", "verifier", "judge")],
                         [("kimi", "moonshotai.kimi-k3"), ("gptoss", "openai.gpt-oss-120b-1:0"),
                          ("claude", "anthropic.claude-fable-5-2")])
        self.assertTrue(models["judge"]["writes_code"])
        self.assertFalse(models["reviewer"].get("writes_code") or models["verifier"].get("writes_code"))
        self.assertTrue(models["all_three_required"])
        self.assertEqual((models["role_arn_variable"], models["region_variable"]), ("AWS_ROLE_ARN", "AWS_REGION"))
        self.assertEqual((models["environment"], STEWARD["identities"]["publish_environment"]),
                         ("autopilot-models", "autopilot-publish"))
        self.assertEqual(models["reviewer"]["reasoning_effort"], "high")   # the model default is max
        self.assertEqual(models["reviewer"]["service_tier"], "standard")
        # First run, 2026-12-16: with 8 000 tokens gpt-oss spent the whole answer on reasoning on all
        # five items (no JSON), and Kimi on two. The limit holds reasoning and answer together.
        self.assertEqual([models[role]["max_output_tokens"] for role in ("reviewer", "verifier", "judge")],
                         [16000, 32000, 32000])
        self.assertEqual(models["verifier"]["reasoning_effort"], "medium")

    def test_firmware_and_hardware_are_tier_c_and_every_repository_is_in_full_scope(self):
        # #106 at cff1c27: v3 is a proposal, so all four firmware and hardware repositories are tier C.
        self.assertEqual(set(POLICY["tiers"]["C"]["repositories"]), {"openamr-platform-fw", "openamr-upperbody-fw",
                                                                     "openamr-platform-hw", "openamr-upperbody-hw"})
        self.assertEqual(STEWARD["review_only_repositories"], [])
        for name, cfg in POLICY["repositories"].items():
            self.assertEqual(cfg.get("steward"), "full", name)
            self.assertIsInstance(cfg.get("proof_ready"), bool, name)
        tier = lambda path, repo: hl.tier_of(path, repo, POLICY)  # noqa: E731
        self.assertEqual(tier("docs/build.md", "openamr-platform-fw"), "C")
        self.assertEqual(tier("firmware/can/transport.c", "openamr-platform-fw"), "C")
        self.assertEqual(tier("mechanical/cad/chassis/plate.step", "openamr-platform-hw"), "C")
        self.assertEqual(tier("firmware/drive/include/oamr/drive_safety_hooks.h", "openamr-platform-fw"), "C")
        self.assertEqual(tier("boards/nucleo_h723zg/OpenAMRobot.ioc", "openamr-platform-fw"), "C")
        self.assertEqual(tier("firmware/ctl017/monitor/main.c", "openamr-upperbody-fw"), "C")
        self.assertEqual(tier("electrical/wiring/harness.csv", "openamr-platform-hw"), "C")
        self.assertEqual(tier(".github/workflows/firmware-host-tests.yml", "openamr-platform-fw"), "D")

    def test_reserved_core_covers_every_safety_path_and_the_stewards_own_authority(self):
        import harness_lib
        reserved = STEWARD["reserved"]
        maintainers = harness_lib.load_yaml(ROOT / "maintainers.yaml")
        self.assertLessEqual(set(maintainers["safety_paths"]), set(reserved["safety_paths"]))
        for glob in ("**/*twist_mux*", "**/*collision_monitor*", "**/*velocity_smoother*", "**/openamrobot_policy_runner/**", "**/*.ioc"):
            self.assertIn(glob, reserved["safety_paths"])
        for repo in ("openamr-platform-fw", "openamr-upperbody-fw", "openamr-platform-hw", "openamrobot-ui", "openamr-platform-sw"):
            self.assertTrue(reserved["safety_repository_paths"][repo], repo)
        own = reserved["authority_repository_paths"][".github"]
        for glob in ("harness/**", "tools/**", "agent-rules/**", ".github/**"):
            self.assertIn(glob, own)
        self.assertIn("maintainers.yaml", reserved["authority_paths"])
        self.assertEqual(set(reserved["keyword_repositories"]), {"openamr-platform-fw", "openamr-upperbody-fw",
                                                                 "openamr-platform-hw", "openamr-upperbody-hw"})
        self.assertIn("LICENSE*", reserved["legal_paths"])
        self.assertEqual(reserved["register_paths"], ["decisions.yaml", "harness/baseline.yaml"])
        # Every reserved safety path of a firmware or hardware repository is also tier C for a fresh item.
        # UI motion code and the Nav2 command-path nodes are tier B under shared rules v3 and
        # reserved for the steward only.
        for repo, globs in reserved["safety_repository_paths"].items():
            if repo in ("openamrobot-ui", "openamr-platform-sw"):
                continue
            both = POLICY["tiers"]["C"]["paths"] + POLICY["tiers"]["C"]["repository_paths"].get(repo, [])
            self.assertLessEqual(set(globs), set(both), repo)

    def test_stale_drafts_own_work_and_outside_authors_are_the_decided_rules(self):
        self.assertEqual(STEWARD["stale_drafts"], {"min_age_days": 21, "treat_as": "B", "demote_tiers": []})
        self.assertEqual(STEWARD["drafts"]["person_authored"], {"merge": "after-notice", "min_age_days": 21})
        self.assertEqual(STEWARD["drafts"]["agent_authored"], "merge-after-notice")
        self.assertEqual(STEWARD["own_work"], {"merge": "independent-panel"})
        self.assertEqual(STEWARD["merge"]["external_authors"], "maintainer-accepts")
        # Write access is read when the action is taken; no author association opens the inside path.
        self.assertNotIn("member_associations", STEWARD["merge"])
        self.assertEqual(STEWARD["live_facts"], {"max_age_minutes": 30})
        self.assertEqual(STEWARD["reserved"]["safety_map_accepted_repositories"], [])
        self.assertIs(STEWARD["merge"]["workflow_changes_need_guard"], True)
        self.assertIs(STEWARD["merge"]["contract_changes_need_request"], True)

    def test_budget_names_the_variables_of_the_ledger_and_the_freeze_follows_the_release_plan(self):
        budget = STEWARD["budget"]
        flow = (ROOT / ".github" / "workflows" / "steward-bedrock.yml").read_text(encoding="utf-8")
        for name in ("first_run_cap_variable", "pilot_cap_variable", "prices_variable", "ledger_variable"):
            self.assertIn(f"vars.{budget[name]}", flow, name)
        self.assertEqual(budget["monthly_cap"], "not-built")
        window = STEWARD["freeze_windows"][0]
        self.assertEqual((window["name"], window["merge_tiers"], window["allow_labels"]), ("rc.2", ["A"], ["rc.2"]))
        self.assertLess(window["from"], window["to"])

    def test_truth_path_never_waits_and_never_quotes_in_public(self):
        truth = STEWARD["truth"]
        self.assertEqual((truth["repository"], truth["branch"], truth["sla_hours"]), ("audits", "baseline", 24))
        self.assertEqual(truth["register_merge"], "steward-when-proven")
        self.assertEqual(truth["consumer_pull_requests"], {"notice_hours": 0, "exempt_from_pr_caps": True, "merge": "when-proof-passes"})
        self.assertEqual(truth["reserved_consumers"], "urgent-issue-to-owners")
        self.assertEqual(truth["public_quotes"], "never")
        self.assertIn("audits", POLICY["private"])

    def test_switches_are_separate_variables(self):
        switches = STEWARD["switches"]
        names = [switches["enabled"], switches["stage"], switches["stop_repositories"], switches["bypass_repositories"],
                 *switches["actions"].values()]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(all(re.fullmatch(r"AUTOPILOT_[A-Z_]+", name) for name in names), names)
        for action in ("comment", "close", "merge", "salvage_pr", "issue_pr", "improve", "truth"):
            self.assertIn(action, switches["actions"])

    def test_no_money_figure_is_kept_in_the_policy(self):
        text = (ROOT / "harness" / "policy.yaml").read_text(encoding="utf-8")
        steward_text = text[text.index("\nsteward:"):]
        self.assertIsNone(re.search(r"(\$|USD|EUR|€)\s?\d|\d\s?(USD|EUR|€)", steward_text))
        self.assertEqual(STEWARD["budget"]["on_missing_or_invalid"], "no-model-call")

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


if __name__ == "__main__":
    unittest.main()
