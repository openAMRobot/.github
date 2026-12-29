"""Tests for tools/steward_record.py: a record is complete, says what was planned, can never
claim a write and is never overwritten."""
import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import harness_lib as hl  # noqa: E402
import steward_gate as gate  # noqa: E402
import steward_record as rec  # noqa: E402

NOW = dt.datetime(2026, 12, 12, 18, 0, 0, tzinfo=dt.timezone.utc)
ITEM = {"repository": ".github", "kind": "pr", "number": 12, "head_sha": "a" * 40, "url": "u",
        "created_at": "2026-11-20T00:00:00Z", "labels": [], "files": ["README.md"], "files_complete": True,
        "draft": False, "author": "x", "ai_disclosed": True, "base_ref": "main", "default_branch": "main",
        "reopened_after_steward_close": False, "cycles": 0, "revision": "r"}


def record(now=NOW, run_id=None):
    return rec.new(rec.run_info(now, run_id), ITEM)


def decide(stage):
    switches = {"master": "true", "enabled": "true", "stage": stage, "comment": "true"}
    verdict = {"valid": True, "action": "comment-only", "head_sha": "a" * 40}
    return gate.decide(ITEM, verdict, None, None, {"state": "open", "head_sha": "a" * 40, "people_after_snapshot": 0,
                                                       "revision": "r"},
                       hl.load_policy(ROOT), switches, NOW)


class Record(unittest.TestCase):
    def test_the_planned_action_is_kept_and_nothing_is_executed(self):
        out = rec.add_gate(record(), decide("0"), NOW)
        self.assertEqual(out["result"], {"planned_action": "comment-only", "executed_action": "none"})
        self.assertEqual(out["steps"][-1]["evidence"]["dry_run"], True)
        self.assertTrue(out["steps"][-1]["reasons"])
        self.assertEqual(rec.problems(out), [])

    def test_a_gate_that_would_write_is_refused(self):
        with self.assertRaises(ValueError):
            rec.add_gate(record(), decide("5"), NOW)

    def test_a_record_that_claims_a_write_or_another_mode_cannot_be_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            for change in ({"mode": "live"}, {"result": {"planned_action": "merge", "executed_action": "merge"}},
                           {"extra": 1}):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    rec.save(dict(record(), **change), tmp)
            self.assertEqual(list(Path(tmp).rglob("*")), [])

    def test_a_saved_record_is_visible_and_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = rec.save(record(), tmp)
            self.assertFalse(path.name.startswith("."))
            with self.assertRaises(FileExistsError):
                rec.save(record(), tmp)

    def test_it_names_the_code_and_the_policy(self):
        run = record()["run"]
        self.assertRegex(run["code_sha"], r"^([0-9a-f]{40}(-dirty)?|unknown(-dirty)?)$")
        self.assertRegex(run["policy_sha256"], r"^[0-9a-f]{64}$")

    def test_the_newest_judgement_wins_and_a_broken_file_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            for days, name in ((0, "a"), (3, "z")):       # the older run sorts last by name
                at = NOW - dt.timedelta(days=days)
                rec.save(rec.add_step(record(at, name), "judge", "merge", [], at), tmp)
            self.assertEqual(rec.last_judged(rec.load(tmp))[(".github", 12)]["at"], rec.stamp(NOW))
            (Path(tmp) / "broken.json").write_text(json.dumps({"mode": "shadow"}))
            with self.assertRaises(ValueError):
                rec.load(tmp)


if __name__ == "__main__":
    unittest.main()
