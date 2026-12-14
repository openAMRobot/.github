"""The pilot workflow matches the AWS setup of 13 Dec 2026 and cannot hide a failure."""
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
FLOW = yaml.safe_load((ROOT / ".github" / "workflows" / "steward-bedrock.yml").read_text(encoding="utf-8"))
JOB = FLOW["jobs"]["run"]


class StewardBedrockWorkflow(unittest.TestCase):
    def test_environment_role_and_permissions(self):
        self.assertEqual(JOB["environment"], "autopilot-models")
        self.assertEqual(JOB["permissions"], {"contents": "read", "id-token": "write", "actions": "read"})
        aws = next(step for step in JOB["steps"] if "configure-aws-credentials" in step.get("uses", ""))
        self.assertEqual(aws["with"]["role-to-assume"], "${{ vars.AWS_ROLE_ARN }}")
        self.assertLess(JOB["timeout-minutes"] * 60, int(aws["with"]["role-duration-seconds"]))

    def test_only_the_pilot_gets_the_pilot_limit(self):
        self.assertEqual(JOB["env"]["STEWARD_BUDGET_CAP"],
                         "${{ inputs.mode == 'pilot' && vars.STEWARD_PILOT_CAP_USD || vars.STEWARD_FIRST_RUN_CAP_USD }}")

    def test_a_failed_command_before_a_pipe_fails_the_step(self):
        self.assertEqual(FLOW["defaults"]["run"]["shell"], "bash")       # GitHub runs it with pipefail

    def test_started_by_hand_one_run_at_a_time_from_main(self):
        self.assertEqual(list(FLOW[True]), ["workflow_dispatch"])
        self.assertEqual(FLOW["concurrency"], {"group": "steward-bedrock", "cancel-in-progress": False})
        self.assertEqual(JOB["if"], "github.ref == 'refs/heads/main'")
        self.assertEqual(FLOW[True]["workflow_dispatch"]["inputs"]["concurrency"]["default"], "1")


if __name__ == "__main__":
    unittest.main()
