"""The pilot workflow matches the AWS setup of 13 Dec 2026 and cannot hide a failure."""
import re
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
        work = next(step for step in JOB["steps"] if step.get("name") == "First run or pilot")
        self.assertLess(work["timeout-minutes"] * 60, int(aws["with"]["role-duration-seconds"]))
        names = [step.get("name") or step.get("uses", "") for step in JOB["steps"]]
        self.assertLess(names.index("Read the open items and choose"), names.index(aws["uses"]))      # no AWS session yet

    def test_the_confidential_names_reach_only_the_steps_that_need_them(self):
        holders = [step.get("name") for step in JOB["steps"] if "secrets." in str(step.get("env", {}))]
        self.assertEqual(holders, ["Refuse before any credential when a switch or an input is missing", "First run or pilot"])
        self.assertNotIn("secrets.", str(JOB["env"]))

    def test_no_input_is_pasted_into_a_script(self):
        for step in JOB["steps"]:
            self.assertNotIn("${{", step.get("run", ""), step.get("name"))

    def test_every_tool_call_uses_options_that_exist(self):
        runs = "\n".join(step.get("run", "") for step in JOB["steps"]).replace("\\\n", " ")
        for line in runs.splitlines():
            found = re.search(r"python3 (tools/\w+\.py)(.*)", line)
            if found:
                text = (ROOT / found[1]).read_text(encoding="utf-8")
                for option in re.findall(r"--[a-z-]+", found[2]):
                    self.assertIn(f'"{option}"', text, line)

    def test_only_the_pilot_gets_the_pilot_limit(self):
        self.assertEqual(JOB["env"]["STEWARD_BUDGET_CAP"],
                         "${{ inputs.mode == 'pilot' && vars.STEWARD_PILOT_CAP_USD || vars.STEWARD_FIRST_RUN_CAP_USD }}")

    def test_a_failed_command_before_a_pipe_fails_the_step(self):
        self.assertEqual(FLOW["defaults"]["run"]["shell"], "bash")       # GitHub runs it with pipefail

    def test_started_by_hand_one_run_at_a_time_from_main(self):
        self.assertEqual(list(FLOW[True]), ["workflow_dispatch"])
        self.assertEqual(FLOW["concurrency"], {"group": "steward-bedrock", "cancel-in-progress": False})
        self.assertEqual(JOB["if"], "github.ref == 'refs/heads/main'")


if __name__ == "__main__":
    unittest.main()
