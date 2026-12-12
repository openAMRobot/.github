"""Policy v3 (PR #106) is stage 1, policy only: it activates no new permission.

The v3 proposal lives in harness/policy.yaml `proposed_v3`, which no tool reads. The
effective tiers, firmware enrolment and merge gate stay as before, and every expanded
authority in the prose is marked inactive until enforcement (stage 2) and activation
(stage 3) are approved."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import harness_lib as hl  # noqa: E402

POLICY = hl.load_policy(ROOT)
MARK = "inactive until enforcement (stage 2) and activation (stage 3) are approved"
FIRMWARE = ("openamr-platform-fw", "openamr-upperbody-fw")


class ProposalIsInactive(unittest.TestCase):
    def test_proposal_is_marked_inactive(self):
        self.assertEqual(POLICY["proposed_v3"]["status"], MARK)
        self.assertEqual(POLICY["proposed_v3"]["firmware_build"]["status"], "disabled")

    def test_no_tool_reads_the_proposal(self):
        readers = [p for p in list((ROOT / "tools").glob("*.py")) + list((ROOT / "harness").rglob("*.py"))
                   if "proposed_v3" in p.read_text(encoding="utf-8")]
        self.assertEqual(readers, [])

    def test_firmware_stays_tier_c_and_not_enrolled_for_build(self):
        for repo in FIRMWARE:
            self.assertIn(repo, POLICY["tiers"]["C"]["repositories"])
            self.assertFalse(POLICY["repositories"][repo]["build"], repo)
            self.assertEqual(hl.tier_of("Core/Src/odometry.c", repo, POLICY), "C")

    def test_firmware_build_waits_for_required_status_contexts(self):
        statuses = POLICY["merge_gate"]["required_statuses"]
        for repo in FIRMWARE:
            if POLICY["repositories"][repo]["build"]:
                self.assertTrue(statuses.get(repo), f"{repo}: build needs required status contexts")

    def test_contracts_launch_nav2_and_docking_stay_tier_c(self):
        for path in ["ros2/msg/ArmStatus.msg", "test/fixtures/Foo.srv", "tests/Bar.action",
                     "ros2/src/pkg/launch/bringup.launch.py", "launch/ui_launch.py",
                     "ros2/src/openamrobot_nav2/launch/localization_launch.py",
                     "ros2/src/openamrobot_docking/src/dock.py"]:
            self.assertEqual(hl.tier_of(path, "openamr-platform-sw", POLICY), "C", path)

    def test_every_expanded_authority_is_marked_inactive(self):
        shared = " ".join((ROOT / "agent-rules" / "SHARED_RULES.md").read_text(encoding="utf-8").split())
        bullets = shared.split(" - ")
        for authority in ("[SAFETY-PROPOSAL] draft PR", "An agent merges only through the harness merge gate"):
            bullet = next(b for b in bullets if authority in b)
            self.assertIn(MARK, bullet, authority)
        core = " ".join((ROOT / "harness" / "CORE_RULES.md").read_text(encoding="utf-8").split())
        self.assertEqual(core.count(MARK), 2)
        readme = " ".join((ROOT / "harness" / "README.md").read_text(encoding="utf-8").split())
        self.assertIn("Policy v3 proposal (PR #106), " + MARK, readme)

    def test_merge_gate_still_merges_tier_a_only(self):
        import harness_merge_gate as gate
        pr = {"labels": [{"name": "ai-generated"}, {"name": "tier:B"}], "head": {"sha": "a" * 40}}
        reasons = gate.decide(pr, [{"filename": "src/x.py"}], [], {"check_runs": []}, [], None,
                              "openamrobot-manifest", POLICY, None, bot="bot")
        self.assertIn("not an ai-generated tier A PR", reasons)
        self.assertIn("a tier B, C or D label is present", reasons)

if __name__ == "__main__":
    unittest.main()
