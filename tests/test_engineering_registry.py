"""Tests for tools/engineering_registry.py and the imported registry under harness/engineering.

The registry is data only: every record PROPOSED and unarmed. Negative cases mutate a copy
of the imported registry in a temporary directory; the checked-in data is never changed.
"""
import contextlib
import csv
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import engineering_registry as er  # noqa: E402

REGISTRY = ROOT / "harness" / "engineering"
DECISIONS = ROOT / "decisions.yaml"
SYNTHETIC = ROOT / "tests" / "fixtures" / "engineering_registry" / "synthetic_robot_profile.yaml"

# Counts of the review package of 13 Dec 2026 (VALIDATION_REPORT.md of the package).
EXPECTED = {
    "existing requirements (Qaa-n)": 85,
    "existing rule-card checks": 96,
    "existing indicators (K01 to K60)": 60,
    "proposed rules": 238,
    "proposed rules, class hard_gate (unarmed)": 69,
    "proposed metrics": 218,
    "proposed metrics with a review baseline": 119,
    "proposed metrics NOT_MEASURED": 99,
    "profile parameters": 63,
    "profile parameters quarantined": 16,
    "skills": 80,
    "missions": 45,
    "existing areas": 18,
    "companion items in the crosswalk": 659,
    "existing IDs in the crosswalk": 241,
    "retired IDs": 8,
    "records armed": 0,
    "robot profiles": 1,
}

_BASELINE = {}


def baseline():
    if not _BASELINE:
        _BASELINE["result"] = er.validate(REGISTRY, DECISIONS)
    return _BASELINE["result"]


class MutatedCopy:
    """A temporary copy of the registry for one negative case."""

    def __enter__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name) / "engineering"
        shutil.copytree(REGISTRY, self.dir)
        return self

    def __exit__(self, *exc):
        self.tmp.cleanup()

    def edit(self, rel, change):
        path = self.dir / rel
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        change(doc)
        path.write_text(er.dump_yaml(doc), encoding="utf-8")

    def validate(self):
        return er.validate(self.dir, DECISIONS)


class ImportedRegistry(unittest.TestCase):
    def test_validate_passes_on_imported_data(self):
        errors, _ = baseline()
        self.assertEqual(errors, [])

    def test_counts_match_the_package(self):
        _, counts = baseline()
        for key, value in EXPECTED.items():
            self.assertEqual(counts.get(key), value, key)

    def test_counts_subcommand_reports_the_same_numbers(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = er.main(["counts", str(REGISTRY)])
        self.assertEqual(status, 0)
        self.assertIn("proposed rules: 238", out.getvalue())
        self.assertIn("proposed metrics: 218", out.getvalue())
        self.assertIn("skills: 80", out.getvalue())

    def test_every_record_is_proposed_and_unarmed(self):
        files, errors = er.load_registry(REGISTRY)
        self.assertEqual(errors, [])
        records = [r for doc in files.values() for r in doc["records"]]
        self.assertGreater(len(records), 900)
        self.assertEqual({r["registry_status"] for r in records}, {"PROPOSED"})
        self.assertEqual({r["enforcement"] for r in records}, {"unarmed"})

    def test_approved_profile_values_point_to_decisions_yaml(self):
        doc = yaml.safe_load((REGISTRY / "profile" / "openamrobot_2_0.yaml").read_text(encoding="utf-8"))
        decided = [r for r in doc["records"] if r["approval_status"] in ("APPROVED", "DECIDED_NOT_SYNCED")]
        self.assertEqual(len(decided), 40)
        for r in decided:
            self.assertIsNone(r["value"], r["id"])
            self.assertTrue(r.get("value_ref") or r.get("value_withheld"), r["id"])


class NegativeCases(unittest.TestCase):
    def test_duplicate_id_fails(self):
        with MutatedCopy() as reg:
            def dup(doc):
                doc["records"].append(dict(doc["records"][0]))
                doc["count"] += 1
            reg.edit("rules/std.yaml", dup)
            errors, _ = reg.validate()
        self.assertTrue(any("duplicate ID ENG-STD-" in e for e in errors), errors)

    def test_duplicate_id_across_files_fails(self):
        with MutatedCopy() as reg:
            first = yaml.safe_load((reg.dir / "rules" / "std.yaml").read_text(encoding="utf-8"))["records"][0]

            def add(doc):
                doc["records"].append(first)
                doc["count"] += 1
            reg.edit("rules/gt.yaml", add)
            errors, _ = reg.validate()
        self.assertTrue(any(f"duplicate ID {first['id']} (also in rules/" in e for e in errors), errors)

    def test_armed_gate_fails(self):
        with MutatedCopy() as reg:
            def arm(doc):
                gate = next(r for r in doc["records"] if r["class"] == "hard_gate")
                gate["enforcement"] = "armed"
            reg.edit("rules/ci.yaml", arm)
            errors, counts = reg.validate()
        self.assertTrue(any("ARMED" in e for e in errors), errors)
        self.assertEqual(counts["records armed"], 1)

    def test_dangling_crosswalk_reference_fails(self):
        with MutatedCopy() as reg:
            with open(reg.dir / er.CROSSWALK, "a", encoding="utf-8", newline="") as fh:
                csv.writer(fh, lineterminator="\n").writerow(
                    ["existing_id", "Q01-1", "extended by", "rule", "ENG-ZZZ-999", "test", "dangling", ""])
            errors, _ = reg.validate()
        self.assertTrue(any("ENG-ZZZ-999 does not resolve" in e for e in errors), errors)

    def test_dangling_record_crosswalk_fails(self):
        with MutatedCopy() as reg:
            def dangle(doc):
                doc["records"][0]["crosswalk"]["existing_ids"].append("Q99-9")
            reg.edit("rules/std.yaml", dangle)
            errors, _ = reg.validate()
        self.assertTrue(any("Q99-9 does not resolve" in e for e in errors), errors)

    def test_copied_approved_value_fails(self):
        with MutatedCopy() as reg:
            def copy_value(doc):
                rec = next(r for r in doc["records"] if r.get("value_ref"))
                rec["value"] = 1
            reg.edit("profile/openamrobot_2_0.yaml", copy_value)
            errors, _ = reg.validate()
        self.assertTrue(any("schema: value" in e for e in errors), errors)

    def test_unknown_value_ref_fails(self):
        with MutatedCopy() as reg:
            def bad_ref(doc):
                next(r for r in doc["records"] if r.get("value_ref"))["value_ref"] = "decisions.yaml#NO-SUCH-ENTRY"
            reg.edit("profile/openamrobot_2_0.yaml", bad_ref)
            errors, _ = reg.validate()
        self.assertTrue(any("NO-SUCH-ENTRY is not an entry of decisions.yaml" in e for e in errors), errors)

    def test_count_mismatch_fails(self):
        with MutatedCopy() as reg:
            reg.edit("metrics/std.yaml", lambda doc: doc["records"].pop())
            errors, _ = reg.validate()
        self.assertTrue(any("metrics/std.yaml: count" in e for e in errors), errors)

    def test_internal_link_fails_public_hygiene(self):
        with MutatedCopy() as reg:
            def link(doc):
                doc["records"][0]["notes"] = "see https://" + "docs" + ".google.com/document/d/abc/edit"
            reg.edit("rules/std.yaml", link)
            errors, _ = reg.validate()
        self.assertTrue(any("public hygiene google-drive-link" in e for e in errors), errors)

    def test_cli_exit_status(self):
        with MutatedCopy() as reg:
            reg.edit("rules/std.yaml", lambda doc: doc["records"][0].update(enforcement="armed"))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                status = er.main(["validate", str(reg.dir), "--decisions", str(DECISIONS)])
        self.assertEqual(status, 1)
        self.assertIn("result: FAIL", out.getvalue())


class Loader(unittest.TestCase):
    def test_duplicate_yaml_key_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "dup.yaml")
            path.write_text("id: A\nid: B\n", encoding="utf-8")
            with self.assertRaises(yaml.YAMLError):
                er.load_yaml(path)


class SecondRobot(unittest.TestCase):
    def test_synthetic_second_profile_validates(self):
        with MutatedCopy() as reg:
            shutil.copy(SYNTHETIC, reg.dir / "profile" / "synthetic.yaml")
            errors, counts = reg.validate()
        self.assertEqual(errors, [])
        self.assertEqual(counts["robot profiles"], 2)
        self.assertEqual(counts["profile parameters"], 66)

    def test_variant_of_another_robot_fails(self):
        with MutatedCopy() as reg:
            doc = yaml.safe_load(SYNTHETIC.read_text(encoding="utf-8"))
            doc["records"][0]["applicability"] = ["option_a"]
            (reg.dir / "profile" / "synthetic.yaml").write_text(er.dump_yaml(doc), encoding="utf-8")
            errors, _ = reg.validate()
        self.assertTrue(any("'option_a' is not a variant of robot 'synthetic-diff-drive-1'" in e for e in errors),
                        errors)

    def test_same_robot_twice_fails(self):
        with MutatedCopy() as reg:
            shutil.copy(SYNTHETIC, reg.dir / "profile" / "a.yaml")
            shutil.copy(SYNTHETIC, reg.dir / "profile" / "b.yaml")
            errors, _ = reg.validate()
        self.assertTrue(any("robot 'synthetic-diff-drive-1' also profiled" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
