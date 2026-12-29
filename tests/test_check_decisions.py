"""Tests for tools/check_decisions.py against the fixture repository.

All text in these tests is synthetic. The real-register tests use invented
sentences that exercise each pattern; they quote no plan, audit or supplier
document.
"""
import contextlib
import io
import os
import re
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_decisions as cd  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"
REPO = FIXTURES / "decisions_repo"
DECISIONS = FIXTURES / "decisions.yaml"


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = cd.main([str(a) for a in args])
    return code, out.getvalue()


def setUpModule():
    # Tests never write to the real GitHub Actions log or job summary of the CI run.
    patcher = unittest.mock.patch.dict(os.environ)
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)
    for key in ("GITHUB_ACTIONS", "GITHUB_STEP_SUMMARY", "WATCHDOG_ANNOTATION", "WATCHDOG_ANNOTATIONS"):
        os.environ.pop(key, None)


class RegisterLoading(unittest.TestCase):
    def test_duplicate_source_keys_fail_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "decisions.yaml"
            path.write_text("schema_version: 1\nsources:\n  P-03-rev20.6: first\n  P-03-rev20.6: second\n", encoding="utf-8")
            with self.assertRaisesRegex(cd.DecisionError, "duplicate mapping key"):
                cd.load_decisions(path)


class FixtureMatrix(unittest.TestCase):
    """Matching value, contradicting value, unlisted file type, superseded citation."""

    def setUp(self):
        self.decisions = cd.load_decisions(DECISIONS, ROOT / "maintainers.yaml")
        self.stats = {}
        self.findings, self.allowed = cd.scan(REPO, self.decisions, "platform-fixture", stats=self.stats)

    def at(self, rel):
        return [f for f in self.findings if f["file"] == rel]

    def test_matching_value_is_clean(self):
        self.assertEqual(self.at("config/params.yaml"), [])

    def test_contradicting_value_reports_file_line_found_and_decided(self):
        (f,) = self.at("README.md")
        self.assertEqual((f["line"], f["found"], f["decided"], f["source"]), (3, "mast_1400", "1350 mm", "FIX-DOC item 1"))

    def test_unlisted_file_type_is_not_scanned_but_counted(self):
        self.assertEqual(self.at("legacy/notes.txt"), [])
        self.assertGreaterEqual(self.stats["unscanned"], 1)
        only = {}
        cd.scan(REPO, self.decisions, "platform-fixture", only=["legacy/notes.txt"], stats=only)
        self.assertEqual(only["unscanned"], 1)

    def test_superseded_decision_still_cited(self):
        (f,) = self.at("docs/citation.md")
        self.assertEqual((f["line"], f["found"]), (3, "FIX-DOC rev 1 item 1"))
        self.assertIn("superseded source still cited", f["message"])

    def test_all_findings(self):
        where = sorted((f["file"], f["line"], f["id"]) for f in self.findings)
        self.assertEqual(where, [
            ("README.md", 3, "FIX-MAST"),
            ("docs/citation.md", 3, "FIX-MAST"),
            ("launch/robot.launch.py", 2, "FIX-MAST"),
            ("launch/robot.launch.py", 3, "FIX-IMU"),
            ("package.xml", 4, "FIX-MAST"),
            ("urdf/robot.xacro", 2, "FIX-MAST"),
        ])

    def test_allow_marker_is_reported_not_silenced(self):
        self.assertEqual([(a["file"], a["line"]) for a in self.allowed], [("docs/history.md", 4)])
        self.assertIn("superseded plan", self.allowed[0]["reason"])

    def test_unless_exemption_and_excluded_paths(self):
        files = {f["file"] for f in self.findings}
        self.assertNotIn("CHANGELOG.md", files)
        self.assertFalse(any(f["file"] == "docs/history.md" for f in self.findings))

    def test_repository_filter_and_per_check_files(self):
        findings, _ = cd.scan(REPO, self.decisions, "docs-fixture")
        self.assertNotIn("FIX-IMU", {f["id"] for f in findings})
        self.assertEqual(len(findings), 5)

    def test_open_decisions_are_not_scanned(self):
        self.assertNotIn("FIX-OPEN", {f["id"] for f in self.findings})

    def test_changed_files_scope(self):
        self.assertEqual(cd.scan(REPO, self.decisions, "x", only=["config/params.yaml"])[0], [])
        self.assertEqual(len(cd.scan(REPO, self.decisions, "x", only=["README.md", "gone.md"])[0]), 1)

    def test_checker_never_writes(self):
        before = {p: p.stat().st_mtime_ns for p in REPO.rglob("*") if p.is_file()}
        before[DECISIONS] = DECISIONS.stat().st_mtime_ns
        run("--decisions", DECISIONS, "--root", REPO, "--repository", "platform-x")
        after = {p: p.stat().st_mtime_ns for p in before}
        self.assertEqual(before, after)


class CommandLine(unittest.TestCase):
    def test_exit_one_on_contradiction(self):
        code, out = run("--decisions", DECISIONS, "--root", REPO, "--repository", "platform-x")
        self.assertEqual(code, 1)
        self.assertIn("Mismatch with approved decision: FIX-MAST (5 finding(s))", out)
        self.assertIn("\n    README.md:3: found 'mast_1400'\n", out)
        self.assertIn("result: 6 contradiction(s), 1 allowed", out)
        self.assertIn("textual consistency only", out)

    def test_finding_explains_decision_why_fix_and_links(self):
        code, out = run("--decisions", DECISIONS, "--root", REPO, "--repository", "platform-x")
        block = out.split("Mismatch with approved decision: FIX-MAST (5 finding(s))", 1)[1].split("\nMismatch", 1)[0]
        self.assertIn("\n  Decision: 1350 mm\n", block)
        # Decision, Why, Fix and More once per group; one Why line per distinct reason.
        self.assertEqual(block.count("  Decision:"), 1)
        self.assertEqual(block.count("  Fix:"), 1)
        self.assertIn("\n  Why:      baseline is mast_1350.\n            superseded source still cited", block)
        self.assertIn("\n  Fix:      ", block)
        self.assertIn("FIX-MAST in decisions.yaml: https://github.com/openAMRobot/.github/blob/main/decisions.yaml#L", block)
        self.assertIn("WATCHDOG.md#decisions-of-record", block)
        self.assertIn("\n  Found:\n    README.md:3: found 'mast_1400'\n    docs/citation.md:3: found 'FIX-DOC rev 1 item 1'\n", block)
        self.assertEqual(block.count(": found "), 5)
        self.assertIn("Decisions of record summary: 6 finding(s) (FIX-MAST 5, FIX-IMU 1)", out)
        self.assertIn("Next step: ", out)
        self.assertNotIn("CONTRADICTION ", out)

    def test_github_actions_annotations_and_job_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            summary = Path(tmp, "summary.md")
            env = {"GITHUB_ACTIONS": "true", "WATCHDOG_ANNOTATION": "error", "GITHUB_STEP_SUMMARY": str(summary)}
            with unittest.mock.patch.dict("os.environ", env):
                code, out = run("--decisions", DECISIONS, "--root", REPO, "--repository", "platform-x")
            self.assertEqual(code, 1)
            self.assertIn("::error file=README.md,line=3,title=Mismatch with approved decision (FIX-MAST)::", out)
            self.assertEqual(out.count("::error file="), 6)
            text = summary.read_text(encoding="utf-8")
            self.assertIn("| FIX-MAST | 5 |", text)
            self.assertIn("<details><summary>FIX-MAST: 5 finding(s)</summary>", text)

    def test_no_annotations_outside_github_actions(self):
        with unittest.mock.patch.dict("os.environ", {"GITHUB_ACTIONS": ""}):
            code, out = run("--decisions", DECISIONS, "--root", REPO, "--repository", "platform-x")
        self.assertNotIn("::warning", out)
        self.assertNotIn("::error", out)

    def test_exit_zero_when_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "README.md").write_text("mast_1350 is the baseline\n", encoding="utf-8")
            code, out = run("--decisions", DECISIONS, "--root", tmp)
        self.assertEqual(code, 0, out)

    def test_exit_two_on_missing_root(self):
        self.assertEqual(run("--decisions", DECISIONS, "--root", "/nonexistent-root")[0], 2)


class Schema(unittest.TestCase):
    def write(self, text):
        tmp = tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False)
        tmp.write(text)
        tmp.close()
        self.addCleanup(Path(tmp.name).unlink)
        return tmp.name

    BASE = """schema_version: 1
in_force: {source: D, date: 2026-10-07}
sources: {D: {title: t}}
decisions:
  - id: A
    title: t
    kind: value
    status: recorded
    value: 1
    unit: mm
    date: null
    review_by: 2026-11-18
    source: {document: D, item: i}
    applies_to: {repositories: ["*"], files: ["**/*.md"]}
    check: [{pattern: '(?P<found>x)'}]
    verification: {machine: x in text, human: {reviewer: platform-lead, evidence: drawing}}
    owner: platform-lead
"""

    def test_base_is_valid(self):
        self.assertEqual(len(cd.load_decisions(self.write(self.BASE), ROOT / "maintainers.yaml")), 1)

    def test_requires_in_force_and_review_by(self):
        with self.assertRaisesRegex(cd.DecisionError, "in_force"):
            cd.load_decisions(self.write(self.BASE.replace("in_force: {source: D, date: 2026-10-07}\n", "")))
        with self.assertRaisesRegex(cd.DecisionError, "review_by"):
            cd.load_decisions(self.write(self.BASE.replace("    review_by: 2026-11-18\n", "")))

    def test_review_warnings_are_non_blocking_and_deterministic(self):
        data = {"decisions": [{"id": "A", "review_by": "2026-10-06"},
                              {"id": "B", "review_by": "2026-10-08"}]}
        self.assertEqual(cd.review_warnings(data, cd.date(2026, 10, 7)),
                         ["A review_by 2026-10-06 is past due"])

    def test_rejects_invalid_entries(self):
        cases = {
            "duplicate id": self.BASE + self.BASE.split("decisions:\n", 1)[1],
            "pattern needs": self.BASE.replace("(?P<found>x)", "x"),
            "not listed under sources": self.BASE.replace("document: D", "document: E"),
            "status must be": self.BASE.replace("status: recorded", "status: maybe"),
            "kind must be": self.BASE.replace("kind: value", "kind: wish"),
            "missing owner": self.BASE.replace("    owner: platform-lead\n", ""),
            "needs value": self.BASE.replace("    value: 1\n", ""),
            "repositories and files": self.BASE.replace(', files: ["**/*.md"]', ""),
            "verification needs": self.BASE.replace("machine: x in text, ", ""),
            "schema_version": self.BASE.replace("schema_version: 1", "schema_version: 9"),
        }
        for expected, text in cases.items():
            with self.subTest(expected=expected):
                with self.assertRaisesRegex(cd.DecisionError, expected):
                    cd.load_decisions(self.write(text))

    def test_summary_and_fix_hint_are_optional_short_single_lines(self):
        ok = self.BASE.replace("    title: t\n", "    title: t\n    summary: Mast is 1 mm.\n    fix_hint: Use 1 mm.\n")
        decision = cd.load_decisions(self.write(ok))[0]
        self.assertEqual((decision["summary"], decision["fix_hint"]), ("Mast is 1 mm.", "Use 1 mm."))
        for field in ("summary", "fix_hint"):
            for bad in ("'" + "x" * 121 + "'", "''", "|\n      two\n      lines", "[a]"):
                with self.subTest(field=field, value=bad):
                    text = self.BASE.replace("    title: t\n", f"    title: t\n    {field}: {bad}\n")
                    with self.assertRaisesRegex(cd.DecisionError, f"{field} must be one non-empty line"):
                        cd.load_decisions(self.write(text))

    SUPERSEDED = BASE.replace("status: recorded", "status: superseded").replace(
        "    check: [{pattern: '(?P<found>x)'}]\n",
        "    superseded_by: {document: D, item: j, decision: B, citation: '(?P<found>old)', unless: 'history'}\n")

    def test_superseded_entry_scans_only_its_citation(self):
        (d,) = cd.load_decisions(self.write(self.SUPERSEDED), ROOT / "maintainers.yaml")
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.md").write_text("x here\nold value\nold value in history\n", encoding="utf-8")
            findings, _ = cd.scan(tmp, [d], "r")
        self.assertEqual([(f["line"], f["found"]) for f in findings], [(2, "old")])
        self.assertIn("superseded by D j (B)", findings[0]["message"])
        self.assertEqual(findings[0]["decided"], "superseded by B")

    def test_superseded_entry_needs_superseded_by(self):
        cases = {
            "superseded needs superseded_by": self.SUPERSEDED.replace(
                "    superseded_by: {document: D, item: j, decision: B, citation: '(?P<found>old)', unless: 'history'}\n", ""),
            "superseded_by document 'E' not listed": self.SUPERSEDED.replace("superseded_by: {document: D", "superseded_by: {document: E"),
            "superseded_by citation needs": self.SUPERSEDED.replace("'(?P<found>old)'", "'old'"),
            "missing check": self.BASE.replace("    check: [{pattern: '(?P<found>x)'}]\n", ""),
        }
        for expected, text in cases.items():
            with self.subTest(expected=expected):
                with self.assertRaisesRegex(cd.DecisionError, expected):
                    cd.load_decisions(self.write(text))

    def test_unless_scope_sentence(self):
        text = self.BASE.replace("check: [{pattern: '(?P<found>x)'}]",
                                 "check: [{pattern: '(?P<found>\\bxx\\b)', unless: 'never', unless_scope: sentence}]")
        decisions = cd.load_decisions(self.write(text))
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.md").write_text("Never xx here. But xx there.\nNever xx; never xx.\n", encoding="utf-8")
            lines = [f["line"] for f in cd.scan(tmp, decisions)[0]]
        self.assertEqual(lines, [1])
        with self.assertRaisesRegex(cd.DecisionError, "unless_scope must be one of"):
            cd.load_decisions(self.write(text.replace("unless_scope: sentence", "unless_scope: file")))
        self.assertEqual(cd.unless_text("A b. C d; e f", 6, "sentence"), "C d;")
        self.assertEqual(cd.unless_text("A b. C d; e f", 6, None), "A b. C d; e f")

    def test_owner_and_reviewer_must_be_maintainers_roles(self):
        with self.assertRaisesRegex(cd.DecisionError, "owner 'somebody' is not a role"):
            cd.load_decisions(self.write(self.BASE.replace("owner: platform-lead", "owner: somebody")),
                              ROOT / "maintainers.yaml")
        with self.assertRaisesRegex(cd.DecisionError, "reviewer 'somebody' is not a role"):
            cd.load_decisions(self.write(self.BASE.replace("reviewer: platform-lead", "reviewer: somebody")),
                              ROOT / "maintainers.yaml")


class RealRegister(unittest.TestCase):
    """The organization's decisions.yaml is valid and its patterns behave on synthetic text."""

    @classmethod
    def setUpClass(cls):
        cls.decisions = cd.load_decisions(ROOT / "decisions.yaml", ROOT / "maintainers.yaml")

    def ids(self, name, text, repository="openamr-platform-sw"):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            return sorted(f["id"] for f in cd.scan(tmp, self.decisions, repository)[0])

    def test_every_entry_has_provenance_verification_and_owner(self):
        for d in self.decisions:
            self.assertTrue(d["source"]["item"], d["id"])
            self.assertTrue(d["verification"]["human"]["evidence"], d["id"])

    def test_owner_roles_of_16_october(self):
        # Platform lead decision of 16 October 2026: electrical/safety/firmware and robot-description roles.
        roles = yaml.safe_load((ROOT / "maintainers.yaml").read_text(encoding="utf-8"))["roles"]
        self.assertEqual(roles["electrical-owner"]["handle"], "evans-kwashie")
        self.assertEqual(roles["robot-description-owner"]["handle"], "fridayali")
        by_id = {d["id"]: d for d in self.decisions}
        for did in ("ESTOP-SCOPE", "RESET-BUTTON", "CHARGING", "BMS-FAULTS", "MAIN-PROTECTION", "SAFETY-PROCUREMENT"):
            self.assertEqual(by_id[did]["owner"], "electrical-owner", did)
        self.assertEqual(by_id["NAV-LIDAR"]["owner"], "robot-description-owner")
        # Where the platform lead holds the decision, it stays owner; the new role reviews the model evidence.
        for did in ("NEAR-FIELD-FRAMES", "FRAMES-REP105", "CAMERAS"):
            self.assertEqual(by_id[did]["owner"], "platform-lead", did)
            self.assertEqual(by_id[did]["verification"]["human"]["reviewer"], "robot-description-owner", did)

    def test_every_entry_has_summary_and_fix_hint(self):
        for d in self.decisions:
            with self.subTest(id=d["id"]):
                self.assertTrue(d.get("summary"))
                self.assertTrue(d.get("fix_hint"))
                self.assertTrue(d.get("_line"))

    def test_finding_prints_summary_not_long_value(self):
        records = [{"file": "a.md", "line": 1, "id": d["id"], "found": "x", "message": "m"} for d in self.decisions]
        for record, d in zip(cd.to_watchdog(records, self.decisions), self.decisions):
            with self.subTest(id=d["id"]):
                self.assertEqual(record["decision"], d["summary"])
                self.assertEqual(record["fix"], d["fix_hint"])
                self.assertLessEqual(len(record["decision"]), 120)

    def test_non_numeric_decisions_are_present(self):
        kinds = {d["id"]: d["kind"] for d in self.decisions}
        for did in ("MAX-ASSEMBLED-HEIGHT", "NO-SUSPENSION", "RS485-NOT-IN-2-0", "DOCK-NO-CONTACTS",
                    "DOCKING-NOT-CHARGING", "TELEMETRY-NOT-SAFETY-EVIDENCE"):
            self.assertIn(kinds[did], {"exclusion", "distinction"}, did)

    def test_imu_topic_attributed_to_firmware(self):
        self.assertEqual(self.ids("launch/a.launch.py", "# the MCU bridge publishes /imu/data and /odom\n"),
                         ["IMU-TOPIC-OWNERSHIP"])
        self.assertEqual(self.ids("launch/a.launch.py", "# MCU bridge: /odom/unfiltered, /imu/data\n"),
                         ["IMU-TOPIC-OWNERSHIP"])
        self.assertEqual(self.ids("docs/imu.md", "The MCU publishes /imu/data_raw; the host filter publishes /imu/data.\n"), [])

    def test_imu_topic_history_label_is_accepted(self):
        # Regression: a line that labels the old firmware topic as outdated history is not a finding.
        self.assertEqual(self.ids("electrical/sensors/imu.md",
                                  "*(Older revisions of this doc said the firmware publishes `/imu/data` directly"
                                  " \u2014 that is outdated;\n", "openamr-platform-hw"), [])
        self.assertEqual(self.ids("docs/imu.md", "The firmware publishes `/imu/data` directly.\n",
                                  "openamr-platform-hw"), ["IMU-TOPIC-OWNERSHIP"])

    def test_shoulder_height_versus_envelope(self):
        self.assertEqual(self.ids("docs/a.md", "Shoulder axis at 1700 mm.\n", "openamrobot-docs"), ["MAX-ASSEMBLED-HEIGHT"])
        self.assertEqual(self.ids("docs/a.md", "Maximum assembled height 1700 mm, not a shoulder height.\n",
                                  "openamrobot-docs"), [])

    def test_colour_scheme_of_14_december(self):
        # Product Owner decision of 14 Dec 2026: target look, not yet in the rev23 drawings and BOM, no paint code chosen.
        (d,) = [d for d in self.decisions if d["id"] == "COLOUR-SCHEME"]
        self.assertEqual(str(d["date"]), "2026-12-14")
        self.assertTrue(any("enters the hardware package with the next hardware run" in v for v in d["values"]))
        repo = "openamrobot-docs"
        self.assertEqual(self.ids("docs/a.md", "The colour scheme is already in the drawings of rev23.\n", repo), ["COLOUR-SCHEME"])
        self.assertEqual(self.ids("docs/a.md", "The colour scheme is not yet in the drawings and BOM.\n", repo), [])
        self.assertEqual(self.ids("docs/a.md", "Colour scheme: side panels RAL 9005 matt.\n", repo), ["COLOUR-SCHEME"])
        self.assertEqual(self.ids("docs/a.md", "Colour scheme: side panels black #2A2C2F, matt.\n", repo), [])
        self.assertEqual(self.ids("docs/a.md", "Colour scheme: rev23 still carries RAL 9016 white.\n", repo), [])
        self.assertEqual(self.ids("docs/a.md", "The colour scheme is already in the drawings.\n", "openamrobot-ui"), [])

    def test_rev23_decisions_of_13_december_recorded(self):
        # Product Owner decisions of 13 Dec 2026 (rev23 issue 2, data pack of 14 Dec 2026).
        data = yaml.safe_load((ROOT / "decisions.yaml").read_text(encoding="utf-8"))
        self.assertIn("rev23-issue2-2026-12-13", data["sources"])
        by_id = {d["id"]: d for d in self.decisions}
        recorded = ("COMPUTE", "COMPUTE-FUSE", "ELECTRONICS-BRIDGE", "LIDAR-MOUNT", "COMPUTE-OPTION-B-PANEL",
                    "LIFT-BASE-JOINT", "HARNESS-PRELIMINARY", "REV23-BASELINE")
        still_open = ("COMPUTE-FUSE-RATINGS", "STOP-CIRCUIT-REV23", "CONNECTOR-TYPES", "REAR-TOWER-TERMINALS",
                      "BATTERY-RESTRAINT")
        for did, status in [(x, "recorded") for x in recorded] + [(x, "open") for x in still_open]:
            d = by_id[did]
            self.assertEqual((d["status"], str(d["date"]), d["source"]["document"]),
                             (status, "2026-12-13", "rev23-issue2-2026-12-13"), did)
        compute = " ".join(by_id["COMPUTE"]["values"])
        for phrase in ("Jetson Orin on the J401 carrier, on cartridge ELP-L", "Jetson AGX Thor Developer Kit",
                       "DDR-240B-24", "LWP-01", "never fitted together"):
            self.assertIn(phrase, compute)
        self.assertIn("10 A for variant A, 15 A for option B, both proposed", " ".join(by_id["COMPUTE-FUSE"]["values"]))
        self.assertIn("135 mm (rev22, rev J: 130.8 mm)", " ".join(by_id["ELECTRONICS-BRIDGE"]["values"]))
        self.assertIn("4 x ISO 4762 M8 x 25", " ".join(by_id["LIFT-BASE-JOINT"]["values"]))
        self.assertIn("18 Nm, proposed", " ".join(by_id["LIFT-BASE-JOINT"]["values"]))
        self.assertIn("ELB-01 rev L", " ".join(by_id["NAV-LIDAR"]["values"]))
        self.assertEqual(by_id["STOP-CIRCUIT-REV23"]["owner"], "electrical-owner")

    def test_rev23_decisions_of_13_december_checks(self):
        repo = "openamrobot-docs"
        cases = [
            # COMPUTE: both computers together; Robotics 104 as current
            ("The Jetson Orin on the J401 and the AGX Thor are fitted together in the base.\n", ["COMPUTE"]),
            ("Variant A (Orin on J401) and option B (AGX Thor) are never fitted together.\n", []),
            ("Both computers are fitted in the base.\n", ["COMPUTE"]),
            ("The compute is the Jetson Orin NX 8 GB on the reComputer Robotics 104.\n", ["COMPUTE"]),
            ("D-01 named the Robotics 104 carrier; rev23 uses the J401.\n", []),
            ('  "layout|Jetson Orin NX on Robotics 104 position (A2)": GI-119\n', []),  # issue-ID history key
            ("Conflict a: decisions.yaml COMPUTE (8 Nov 2026): Jetson Orin NX 8 GB on the Seeed reComputer Robotics 104.\n", []),
            ("Open: contract change for COMPUTE (J401 vs Robotics 104).\n", []),
            ("| Compute | Seeed reComputer Robotics 104 carrier with Jetson Orin NX 8 GB, an NVMe SSD and a long note (D-01) |\n",
             ["COMPUTE"]),
            # COMPUTE-FUSE
            ("F-CMP: 15 A for the Thor, approved by the electrical lead.\n", ["COMPUTE-FUSE"]),
            ("F-CMP: variant A 10 A, option B 15 A, proposed until the electrical lead has approved them.\n", []),
            ("The robot has two compute fuses in FB-A.\n", ["COMPUTE-FUSE"]),
            ("One compute fuse position F-CMP serves both variants.\n", []),
            # ELECTRONICS-BRIDGE
            ("The bridge ELB-01 stands 130.8 mm clear.\n", ["ELECTRONICS-BRIDGE"]),
            ("The bridge ELB-01 rev L stands 135 mm clear (was 130.8 mm).\n", []),
            ("Bridge ELB-01 rev K with the stepped shelf.\n", ["ELECTRONICS-BRIDGE"]),
            ("ELB-01 rev K was withdrawn on 13 Dec 2026.\n", []),
            # LIDAR-MOUNT
            ("The LiDAR sits on the spacer OAMR2-LDR-02 on support LDR-01.\n", ["LIDAR-MOUNT"]),
            ("LDR-01, LDR-02 and LDR-03 are removed; LDR-04 sits on the tongue.\n", []),
            # COMPUTE-OPTION-B-PANEL
            ("Option B: the Thor sits in the cradle THB-01.\n", ["COMPUTE-OPTION-B-PANEL"]),
            ("THB-01, THB-02 and DDH-01 were replaced by the lower panel LWP-01.\n", []),
            ("The AGX Thor sits on cartridge ELP-L.\n", ["COMPUTE-OPTION-B-PANEL"]),
            # LIFT-BASE-JOINT
            ("The lift base is held by 4 x DIN 464 M8 x 25 knurled thumb screws.\n", ["LIFT-BASE-JOINT"]),
            ("The DIN 464 M8 thumb screws of rev22 are replaced by ISO 4762 M8 x 25.\n", []),
            ("Tighten to 18 Nm (confirmed).\n", ["LIFT-BASE-JOINT"]),
            ("Tighten to 18 Nm, proposed until the joint test is confirmed.\n", []),
            # HARNESS-PRELIMINARY
            ("The rev23 harness is final and released for cutting.\n", ["HARNESS-PRELIMINARY"]),
            ("The rev23 harness is preliminary, not final.\n", []),
            ("The preliminary harness is on hold.\n", ["HARNESS-PRELIMINARY"]),
            ("The preliminary harness is released without holds; it is no longer on hold.\n", []),
            # REV23-BASELINE
            ("rev23 is partially released; rev22 was withdrawn.\n", ["REV23-BASELINE"]),
            ("rev22 is kept as the baseline and rev23 is released as a whole.\n", []),
            ("The rev23 robot is assembled and powered.\n", ["REV23-BASELINE"]),
            ("Nothing of rev23 is built, assembled or powered.\n", []),
        ]
        for text, want in cases:
            self.assertEqual(self.ids("docs/a.md", text, repo), want, text)
        # open entries are not scanned
        self.assertEqual(self.ids("docs/a.md", "The stop circuit is approved.\n", repo), [])

    def test_superseded_mast_entries(self):
        cases = {
            "Shoulder-axis installation height 1350 mm.\n": ["MAST-INSTALL-HEIGHT"],
            "The mast_1350 slot is the installation baseline.\n": ["MAST-INSTALL-HEIGHT"],
            "Four indexed mast positions, mast_1300 to mast_1450.\n": ["MAST-POSITIONS"],
            "Mast top at 1500 mm on one MISUMI HFS6-60120 profile.\n": ["MAST-TOP-HEIGHT"],
            "Maximum assembled height 1600 mm.\n": ["MAX-ASSEMBLED-HEIGHT"],
        }
        for text, expected in cases.items():
            self.assertEqual(self.ids("docs/a.md", text, "x"), expected, text)
        for text in ("Shoulder axis 1000 to 1350 mm on the lift.\n",
                     "The superseded mast_1350 installation baseline (P-03 rev18.2).\n",
                     "Maximum assembled height 1700 mm, not a shoulder height.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)
        by_id = {d["id"]: d for d in self.decisions}
        for did in ("MAST-INSTALL-HEIGHT", "MAST-POSITIONS", "MAST-TOP-HEIGHT"):
            self.assertEqual(by_id[did]["status"], "superseded", did)
            self.assertEqual((by_id[did]["superseded_by"]["document"], by_id[did]["superseded_by"]["item"]),
                             ("P-03-rev18.7", "item 8"), did)
        self.assertEqual(by_id["MAX-ASSEMBLED-HEIGHT"]["source"]["document"], "P-03-rev18.7")

    def test_exclusions(self):
        self.assertEqual(self.ids("docs/a.md", "The base uses sprung drive wheels.\n", "x"), ["NO-SUSPENSION"])
        self.assertEqual(self.ids("docs/a.md", "No sprung drive wheels in 2.0.\n", "x"), [])
        self.assertEqual(self.ids("docs/a.md", "The dock has two charging contacts.\n", "openamrobot-docs"), ["DOCK-NO-CONTACTS"])
        self.assertEqual(self.ids("docs/a.md", "There are no charging contacts.\n", "openamrobot-docs"), [])
        self.assertEqual(self.ids("docs/a.md", "The drive talks RS485 to the base.\n", "openamr-platform-hw"), ["RS485-NOT-IN-2-0"])
        self.assertEqual(self.ids("docs/a.md", "The lift controller moves the arms.\n", "x"), [])

    def test_docking_never_establishes_charging(self):
        self.assertEqual(self.ids("src/dock.py", "def isCharging(self): return true\n", "openamr-platform-sw"),
                         ["DOCKING-NOT-CHARGING"])
        self.assertEqual(self.ids("web/a.ts", "// when docked the robot is connected to external power\n",
                                  "openamrobot-ui"), ["DOCKING-NOT-CHARGING"])

    def test_legacy_charging_dock_fields_are_accepted(self):
        # Regression: a comment that labels the upstream charging-dock fields as legacy is not a finding.
        self.assertEqual(self.ids("config/dock_trigger.yaml",
                                  "    # Legacy fields read by opennav_docking::SimpleChargingDock \u2014 kept so the\n",
                                  "openamr-platform-sw"), [])
        self.assertEqual(self.ids("config/nav2_params.yaml", "      plugin: 'opennav_docking::SimpleChargingDock'\n",
                                  "openamr-platform-sw"), ["DOCKING-NOT-CHARGING"])

    def test_telemetry_is_not_safety_evidence(self):
        self.assertEqual(self.ids("docs/a.md", "The watchdog is our safety layer.\n", "x"), ["TELEMETRY-NOT-SAFETY-EVIDENCE"])
        self.assertEqual(self.ids("docs/a.md", "The watchdog is functional, not a safety layer.\n", "x"), [])

    def test_estop_recommendation(self):
        self.assertEqual(self.ids("docs/a.md", "An uncertified button is fine for prototypes.\n", "x"),
                         ["SAFETY-PROCUREMENT"])

    def test_wiring_not_in_the_cover_slot(self):
        # P-03 rev20.4 item 28 (8 Nov 2026): no cable or busbar in the slot between the panel upper edges and the cover, none on a
        # panel edge; upper-body cables through the two openings beside the lift.
        repo = "openamrobot-docs"
        for text in ("The side trunk cable runs along the cover slot to the rear.\n",
                     "The side trunk cable runs along the cover slot zone to the rear.\n",   # review on #90: a word elsewhere must not exempt it
                     "The harness runs through the cover slot; the mast is nearby.\n",
                     "The harness runs through the cover slot in the rear cover skirt.\n",
                     "The cable runs along the cover slot in the rear panel area.\n",
                     "The wiring runs through the cover slot on the front panel.\n",
                     "The BMS busbar rises across the side slot to the tray.\n",
                     "The trunk cable lies on the upper edge of the side panel.\n",
                     # third review on #90: a named cover slot followed by a location is still the cover slot
                     "The harness runs through the cover slot.\n",
                     "The harness runs through the cover slot in the rear cover skirt.\n",
                     "The cable runs along the cover slot in the rear panel area.\n",
                     "The wiring runs through the cover slot on the front panel.\n",
                     # an unqualified slot followed by a cover, panel or base location is the cover slot too
                     "The cable runs in the slot in the rear cover skirt.\n",
                     "The cable runs in the slot of the rear panel area.\n",
                     "The harness runs along the slot on the side panels.\n",
                     # an allowed route and a prohibited one in one sentence or one line
                     "The motor leads pass through the slot in the electronics bracket and the trunk cable runs along the cover slot.\n",
                     "The motor leads pass through the slot in the electronics bracket, while the side trunk harness runs through the cover slot.\n",
                     "Upper-body cables enter through the two openings left and right of the lift; the trunk cable runs along the cover slot.\n",
                     "No cable runs in the cover slot at the front. The trunk cable runs along the cover slot at the rear.\n",
                     "The rear cable was rerouted in October. The harness runs through the cover slot on the front panel.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), ["WIRING-ROUTING"], text)
        for text in ("No cable runs in the cover slot.\n",
                     "The motor leads pass through the slot in the electronics bracket.\n",
                     "The branch leads pass through the slot in the centre-bracket side wall.\n",
                     "The sensor cable runs in the slot of the static column.\n",
                     "The sensor cable runs in the slot of the static column bracket.\n",
                     "The lift leads pass through the slot in the mast adapter bracket.\n",
                     "The harness is clipped in the slot of the aluminium extrusion profile.\n",
                     "Sleeve P-clips sit in the T-slot of the static column.\n",
                     "Upper-body cables enter the base through the two openings left and right of the lift.\n",
                     # clearly historical text
                     "Until 8 Nov 2026 the trunk cable ran along the cover slot (superseded by P-03 rev20.5 item 29).\n",
                     "The harness was routed through the cover slot in the rear cover skirt in the October model.\n",
                     "Historical: the cable runs along the cover slot on the front panel (CAD Rev A).\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)
        by_id = {d["id"]: d for d in self.decisions}
        values = " ".join(by_id["WIRING-ROUTING"]["values"])
        for phrase in ("lower edge of the top cover", "upper edges of the side, front and rear panels", "two openings left and right of the lift",
                       "at the rear (no LiDAR)", "chassis and the cover do not change",
                       "scripts/roadmap_model/slot_rule.py", "exact segment test"):
            self.assertIn(phrase, values)
        self.assertNotIn("sampled every", values)   # the docs check is an exact segment test, not a sampling step

    def test_bom_7_15_is_the_roadmap_extract_source_not_canonical(self):
        # Owner review of docs #84 (10 Nov 2026): the public roadmap parts extract comes from BOM Issue 7.15; Issue 7.14 stays the
        # canonical procurement baseline until the BOM owner confirms 7.15.
        d = {d["id"]: d for d in self.decisions}["BOM-ISSUE-IN-FORCE"]
        self.assertIn("Issue 7.14", d["value"])
        self.assertEqual(d["public_extract"]["source"], "BOM-Issue-7.15")
        self.assertTrue(d["public_extract"]["canonical"].startswith("no:"))
        data = yaml.load((ROOT / "decisions.yaml").read_text(encoding="utf-8"), Loader=cd.RegisterLoader)
        self.assertIn("source of the public roadmap parts extract", data["sources"]["BOM-Issue-7.15"]["title"])
        self.assertEqual(self.ids("docs/a.md", "The canonical BOM is Issue 7.15.\n", "x"), ["BOM-ISSUE-IN-FORCE"])
        self.assertEqual(self.ids("docs/a.md", "Hardware page PARTS imported from BOM Issue 7.15 (roadmap extract).\n", "x"), [])

    def test_receiver_frame_20_mm_sides_15_mm_above(self):
        # P-03 rev20.4 item 28 (8 Nov 2026): no metal within 20 mm of the receiver sides (plastic frame), 15 mm above.
        repo = "openamrobot-docs"
        for text in ("No metal within 15 mm of any side of the receiver.\n", "Keep a 15 mm offset from any side of the receiver.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), ["CHARGING"], text)
        for text in ("No metal within 20 mm of the receiver sides; parts above it sit 15 mm above its top.\n",
                     "The 15 mm from any side was replaced by the 20 mm plastic frame.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)
        # Owner ruling of 27 Dec 2026: the receiver is excluded; its clearances are history.
        entry = {d["id"]: d for d in self.decisions}["CHARGING"]
        history = " ".join(s["value"] for s in entry["supersedes"])
        for phrase in ("20 +-10 mm", "within 20 mm of the receiver sides", "plastic frame screwed to the steel base sheet", "designed by the mechanical owner",
                       "15 mm above its top"):
            self.assertIn(phrase, history)
            self.assertNotIn(phrase, " ".join(entry["values"]))

    def test_tof_pitch_is_10_degrees(self):
        # Alex decision 20 Oct 2026: ToF cliff pitch 10 degrees down; 20 degrees is superseded.
        self.assertEqual(self.ids("docs/a.md", "The TF-Luna is pitched 20 degrees down.\n", "openamrobot-docs"), ["NEAR-FIELD-FRAMES"])
        self.assertEqual(self.ids("docs/a.md", "The TF-Luna is pitched 10 degrees down.\n", "openamrobot-docs"), [])
        self.assertEqual(self.ids("docs/a.md", "The TF-Luna pitch replaced the earlier 20 degree value.\n", "openamrobot-docs"), [])
        self.assertEqual(self.ids("docs/a.md", "The TF-Luna 10 degree pitch is final.\n", "openamrobot-docs"), ["NEAR-FIELD-FRAMES"])
        self.assertEqual(self.ids("docs/a.md", "The TF-Luna 10 degree pitch is final after the bench test.\n", "openamrobot-docs"), [])

    def test_shared_base_charger(self):
        self.assertEqual(self.ids("docs/a.md", "Release 001 charges through a WCM-300 receiver.\n", "openamrobot-docs"), ["SHARED-BASE"])
        self.assertEqual(self.ids("docs/a.md", "The WCM-300 is the existing unit on the robot today.\n", "openamrobot-docs"), [])

    def test_embodied_ai_repository(self):
        self.assertEqual(self.ids("docs/a.md", "The recorder lives in openamrobot-interfaces.\n", "openamrobot-interfaces"), ["EMBODIED-AI-REPO"])
        self.assertEqual(self.ids("docs/a.md", "The recorder does not live in openamrobot-interfaces.\n", "openamrobot-interfaces"), [])

    def test_platform_pin(self):
        self.assertEqual(self.ids("docs/a.md", "A6 was tested against platform-sw main.\n", "openamr-upperbody-sw"), ["PLATFORM-PIN"])
        self.assertEqual(self.ids("docs/a.md", "A6 was tested against platform-sw dfd44a5.\n", "openamr-upperbody-sw"), [])

    def test_base_link_height_is_a_frame_value(self):
        by_id = {d["id"]: d for d in self.decisions}
        self.assertTrue(any("base_link 0.098 m" in v for v in by_id["FRAMES-REP105"]["values"]))
        self.assertFalse(any("base_link 0.098 m" in v for v in by_id["CAMERAS"]["values"]))

    def test_bom_issue_in_force(self):
        self.assertEqual(self.ids("docs/a.md", "The canonical BOM is Issue 6.\n", "x"), ["BOM-ISSUE-IN-FORCE"])
        self.assertEqual(self.ids("docs/a.md", "BOM per P-03 rev18.1 line 7.\n", "x"), ["BOM-ISSUE-IN-FORCE"])
        self.assertEqual(self.ids("docs/a.md", "Issue 7.6 is canonical; Issue 6 is superseded.\n", "x"), [])

    # P-03 rev20.2 item 26: BOM Issue 7.14 is canonical; Issue 7.10 and 7.11 are retired.
    def test_bom_issue_7_14_in_force(self):
        for text in ("The canonical BOM is Issue 7.\n", "BOM Issue 7.1 is the BOM of record.\n",
                     "BOM Issue 7.8 is canonical.\n", "BOM Issue 7.9 is canonical.\n",
                     "BOM Issue 7.10 is canonical.\n", "BOM Issue 7.11 is the BOM in force.\n",
                     "The canonical BOM is Issue 7.11.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["BOM-ISSUE-IN-FORCE"], text)
        for text in ("BOM Issue 7.14 is canonical.\n", "Issue 7.10 was canonical until Issue 7.14 superseded it.\n",
                     "The earlier canonical BOM was Issue 7.11.\n", "The canonical BOM is Issue 7.14.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)
        by_id = {d["id"]: d for d in self.decisions}
        retired = [s["value"] for s in by_id["BOM-ISSUE-IN-FORCE"]["supersedes"]]
        self.assertIn("Issue 7.10", retired)
        self.assertIn("Issue 7.11", retired)

    # P-03 rev19.2 item 20 (E-01 rev1.1): each check flags the stale wording and accepts a
    # sentence that labels it as superseded, removed or legacy.
    # Owner ruling of 27 Dec 2026: wireless charging is excluded, so a deferral to 3.0 contradicts CHARGING too.
    def test_wireless_charging_is_not_deferred_to_3_0(self):
        repo = "openamrobot-docs"
        for text in ("Wireless charging (WCM-300) with auto-docking is OpenAMRobot 3.0.\n",
                     "Wireless charging is deferred to 3.0.\n", "OpenAMRobot 3.0 wireless charging.\n"):
            expected = ["CHARGING", "DOCK-NO-CONTACTS"] + (["SHARED-BASE"] if "WCM-300" in text else [])
            self.assertEqual(self.ids("docs/a.md", text, repo), expected, text)
        for text in ("There is no wireless charging, now or later.\n",
                     "Wireless charging is 3.0 (superseded by P-03 rev19.2 item 20).\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)

    def test_automotive_relays_are_not_the_2_0_estop(self):
        for text in ("K1 and K2 are automotive relays.\n", "Use automotive relays for the E-stop contactors.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["SAFETY-PROCUREMENT"], text)
        for text in ("Automotive relays as K1 and K2 (superseded; v0.0.1 only).\n",
                     "K1 and K2 are Gigavac GX11CAC contactors.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)

    def test_edm_variant_is_gate_edm_stop(self):
        self.assertEqual(self.ids("docs/a.md", "The EDM variant is selected.\n", "x"), ["SAFETY-PROCUREMENT"])
        self.assertEqual(self.ids("docs/a.md", "The EDM variant is decided at gate EDM-STOP before ordering.\n",
                                  "x"), [])

    # P-03 rev19.6 item 22 (E-01 rev1.3): Gigavac GX11CAC contactors, linked auxiliaries in the PNOZ reset loop.
    def test_linked_auxiliary_variant_is_the_gx11cac(self):
        self.assertEqual(self.ids("docs/a.md", "The EDM variant is selected: Gigavac GX11CAC, BUY-32 pending.\n",
                                  "x"), [])

    def test_lev100h_is_superseded(self):
        for text in ("K1 and K2 are TE KILOVAC LEV100H contactors.\n", "Contactor: LEV100 family, normally open.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["SAFETY-PROCUREMENT"], text)
        for text in ("K1 and K2 were LEV100H (superseded by the Gigavac GX11CAC).\n",
                     "Historical: TE KILOVAC LEV100H in rev19.2.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)

    def test_no_separate_k1_k2_firmware_feedback(self):
        for text in ("K1 and K2 feedback is read by the firmware on two inputs.\n",
                     "The STM32 monitors K1/K2 feedback.\n", "Contactor feedback goes to an STM32 GPIO.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["SAFETY-CHAIN-IO"], text)
        for text in ("K1/K2 feedback to the firmware (superseded by P-03 rev19.6 item 22).\n",
                     "The K1 and K2 auxiliaries sit in the PNOZ reset loop; the firmware reads Y32.\n",
                     "There is no K1/K2 feedback input to the firmware.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)

    def test_estop_cuts_actuator_power_only(self):
        repo = "openamr-platform-hw"
        for text in ("The E-stop cuts all power to the robot.\n", "Pressing the E-stop shuts down the Jetson.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), ["ESTOP-SCOPE"], text)
        for text in ("The E-stop cuts actuator power only; the Jetson stays powered.\n",
                     "The E-stop cuts all power (superseded, v0.0.1 only).\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)

    def test_single_reset_button(self):
        repo = "openamr-platform-hw"
        for text in ("Electronics Reset is separate from the safety RESET.\n",
                     "A separate electronics reset button reboots the controller.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), ["RESET-BUTTON"], text)
        for text in ("There is no separate electronics reset button.\n",
                     "Electronics reset button (removed in P-03 rev19.2).\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)

    def test_charging_plug_presence_removed(self):
        repo = "openamr-platform-hw"
        for text in ("Charging is inhibited by the charge-plug-presence switch.\n", "Plug presence input on the STM32.\n",
                     "Plug switch PWR-020 on the rear panel.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), ["CHARGING"], text)
        for text in ("Plug-presence switch PWR-020 (removed, superseded by wireless charging).\n",
                     "Manual charging through the SB50 inlet PWR-019.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)

    def test_wireless_charging_presented_as_current(self):
        """Owner ruling of 27 Dec 2026: manual charging only, no wireless charging now or later."""
        repo = "openamr-platform-hw"
        for text in ("Charging uses the TZBOT WCM-500-24 at 28.4 V.\n",
                     "Wireless charging is prepared in 2.0.\n",
                     "The robot supports wireless charging; the receiver is installed later.\n",
                     "| Charger | WCM-500 | 1 |\n",
                     "The receiver is not yet fitted for wireless charging.\n",
                     "There is no lift controller. The robot charges with the WCM-500-24.\n"):   # a "no" in another sentence
            self.assertEqual(self.ids("docs/a.md", text, repo), ["CHARGING"], text)
        for text in ("There is no wireless charging, now or later.\n",
                     "Wireless charging is not part of 2.0.\n",
                     "The TZBOT WCM-500-24 was removed on 27 Dec 2026.\n",
                     "| WCM-500-24 | superseded | manual charging through SB50 |\n",
                     "Manual charging only: Daly charger through the SB50 inlet PWR-019.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)

    def test_public_offer_matches_manual_charging_decision(self):
        offer = (ROOT / "profile" / "README.md").read_text(encoding="utf-8")
        self.assertIn("manual charging only through the SB50 inlet", offer)
        self.assertNotRegex(offer, r"(?i)\bwireless(?:ly)?[- ]charg\w*|\bWCM-?500(?:-24)?\b")

    def test_2026_12_27_manual_charging_only_recorded(self):
        data = yaml.safe_load((ROOT / "decisions.yaml").read_text(encoding="utf-8"))
        self.assertEqual(data["sources"]["owner-decisions-2026-12-27"],
                         {"title": "Owner rulings of 27 Dec 2026", "evidence": "not held in any repository; provenance only"})
        by_id = {d["id"]: d for d in self.decisions}
        for did in ("CHARGING", "DOCK-NO-CONTACTS", "SHARED-BASE", "BATTERY-PLACEMENT"):
            entry = by_id[did]
            self.assertEqual(entry["source"]["document"], "owner-decisions-2026-12-27", did)
            self.assertEqual((entry["date"], entry["review_by"]), (cd.as_date("2026-12-27"), cd.as_date("2027-02-07")), did)
            self.assertTrue(any("replaced by owner-decisions-2026-12-27" in s["source"] for s in entry["supersedes"]), did)
        for did in ("SHARED-BASE", "BATTERY-PLACEMENT"):
            self.assertNotRegex(" ".join(by_id[did]["values"]), "(?i)wireless|WCM|receiver")
        # Kept word for word until the electrical owner rules (charge relay KCHG, start and fault lines, PNOZ supply).
        for text in ("SB50 connector, F-CHG 30 A charge branch, KCHG charge relay and the start and fault lines are designed and wired",
                     "the charge relay NC contact opens the PNOZ supply, so actuators cannot be enabled while charging and a RESET is needed after"):
            self.assertIn(text, by_id["CHARGING"]["values"])

    # Platform decision of 2 Nov 2026: manual SB50 charging with the Daly charger at any time.
    def test_daly_charger_is_not_bench_only(self):
        repo = "openamr-platform-hw"
        for text in ("The Daly 28.4 V / 20 A charger is bench only.\n",
                     "Bench-only charging with the Daly PWR-005.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), ["CHARGING"], text)
        for text in ("Manual charging through SB50 with the Daly 28.4 V / 20 A charger at any time.\n",
                     "The Daly charger was bench only (superseded on 2 Nov 2026).\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)
        by_id = {d["id"]: d for d in self.decisions}
        values = " ".join(by_id["CHARGING"]["values"])
        for phrase in ("KCHG", "available at any time", "PWR-019"):
            self.assertIn(phrase, values)
        # Owner ruling of 27 Dec 2026: the wireless values are kept as history only.
        history = " ".join(s["value"] for s in by_id["CHARGING"]["supersedes"])
        for phrase in ("prepared in OpenAMRobot 2.0", "170 x 150 x 52 mm", "bottom 2 mm below the base sheet (about 50 mm above the floor)",
                       "installed physically later", "turns 180 degrees"):
            self.assertIn(phrase, history)
            self.assertNotIn(phrase, values)
        self.assertNotIn("turns 180 degrees", by_id["DOCK-NO-CONTACTS"]["value"])
        self.assertTrue(any("turns 180 degrees" in s["value"] for s in by_id["DOCK-NO-CONTACTS"]["supersedes"]))

    def test_battery_in_two_trays(self):
        for text in ("Battery: a single row of 8 cells across the robot.\n",
                     "The 8 LF105 cells across the robot at the rear.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["BATTERY-PLACEMENT"], text)
        for text in ("8 x LF105 in two removable trays of 4 cells in the rear side pockets, joined by PWR-018.\n",
                     "The single row of 8 cells was replaced by two trays.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)

    def test_2026_11_08_baseline_checks(self):
        # P-03 rev20.6 item 30 (decision baseline of 8 Nov 2026): new and changed patterns
        cases = [
            ("config/ekf.yaml", "    imu0: /imu/data\n", "openamr-platform-sw", ["IMU-TOPIC-OWNERSHIP"]),
            ("config/ekf.yaml", "    imu0: /imu/data_raw\n", "openamr-platform-sw", []),
            ("docs/a.md", "The 2.0 compute is the Jetson Orin NX 16 GB on a reComputer Robotics J401.\n", "x", ["COMPUTE"]),
            ("docs/a.md", "Jetson Orin on the J401 carrier (was the Orin NX 16 GB, then the Robotics 104 of D-01).\n", "x", []),
            ("docs/a.md", "The foot is fixed with four screws on a 224 x 40 mm pattern.\n", "x", ["LIFT"]),
            ("docs/a.md", "The foot is fixed through the 260 x 30 mm tabs; 224 x 40 mm is DOLD-internal.\n", "x", []),
            ("docs/a.md", "Stop sensors IME12-04BNSZC0S, PNP 24 V.\n", "openamr-upperbody-fw", ["UPPERBODY-CONTROLLER"]),
            ("docs/a.md", "Stop sensors IME12-04BNSZC0S, NPN NO, 10 to 30 V.\n", "openamr-upperbody-fw", []),
            ("docs/a.md", "Build 1 uses a 0.3 m/s cap.\n", "x", ["SPEED-CEILING"]),
            ("docs/a.md", "Resume restarts the last goal.\n", "openamr-platform-sw", ["STOP-RELEASE"]),
            ("docs/a.md", "Resume never restarts the last goal; the operator sends a new goal.\n", "openamr-platform-sw", []),
            ("docs/a.md", "A reconnect resumes motion.\n", "openamr-platform-sw", ["UI-LINK-LOSS"]),
        ]
        for name, text, repo, want in cases:
            self.assertEqual(self.ids(name, text, repo), want, text)

    def test_2026_11_02_values_recorded(self):
        data = yaml.safe_load((ROOT / "decisions.yaml").read_text(encoding="utf-8"))
        self.assertIn("Alex decision 2026-11-02", data["sources"])
        self.assertIn("P-03 rev20.4 item 28", data["in_force"]["note"])
        by_id = {d["id"]: d for d in self.decisions}
        changed = ("CHARGING", "DOCK-NO-CONTACTS", "OPERATOR-PANEL", "TABLET-MOUNT", "HEAD-CAMERA-IDENTITY",
                   "SAFETY-PROCUREMENT", "BATTERY-PLACEMENT", "LIFT", "FRAMES-REP105")
        refined_3_nov = ("SAFETY-PROCUREMENT", "BATTERY-PLACEMENT")  # Alex decision 2026-11-03
        refined_8_nov = ("TABLET-MOUNT", "HEAD-CAMERA-IDENTITY", "CHARGING", "LIFT")  # P-03 rev20.4 item 28 to rev20.6 item 30 (8 Nov 2026)
        doc_8_nov = {"LIFT": "P-03-rev20.6"}  # LIFT: D-20 and D-21 (rev20.6 item 30)
        refined_27_dec = ("CHARGING", "DOCK-NO-CONTACTS", "BATTERY-PLACEMENT")  # owner rulings of 27 Dec 2026
        for did in changed:
            day = "2026-11-08" if did in refined_8_nov else "2026-11-03" if did in refined_3_nov else "2026-11-02"
            doc = doc_8_nov.get(did, "P-03-rev20.4") if did in refined_8_nov else "Alex decision " + day
            if did in refined_27_dec:
                day, doc = "2026-12-27", "owner-decisions-2026-12-27"
            self.assertEqual(by_id[did]["source"]["document"], doc, did)
            self.assertEqual(by_id[did]["date"], cd.as_date(day), did)
            self.assertTrue(any("Alex decision 2026-11-02" in s["source"] for s in by_id[did]["supersedes"]), did)
        lift = " ".join(by_id["LIFT"]["values"])
        for phrase in ("verified in simulation", "IME12-04BNSZC0S", "120 / 295 / 470 mm",
                       "425 x 100 x 10 mm, 6082-T6", "centre-frame arch", "260 x 30 mm", "DIN 7984 M8 x 14",
                       "224 x 40 mm pattern is DOLD-internal", "350 x 140 x 10 mm", "NPN, normally open"):
            self.assertIn(phrase, lift)
        # COMPUTE: D-01 (P-03 rev20.5 item 29) is kept in the supersedes history since the rev23 decisions of 13 Dec 2026.
        self.assertTrue(any("Orin NX 8 GB" in s_["value"] and "P-03-rev20.5" in s_["source"]
                            for s_ in by_id["COMPUTE"]["supersedes"]))
        self.assertIn("the EKF reads /imu/data_raw directly", " ".join(by_id["IMU-TOPIC-OWNERSHIP"]["values"]))
        for did in ("STOP-RELEASE", "UI-LINK-LOSS", "UPPERBODY-CONTROLLER", "MASS-LEDGER"):
            self.assertEqual(by_id[did]["source"]["document"], "P-03-rev20.6", did)
        self.assertNotIn("lift approved in principle", by_id["LIFT"]["values"])
        self.assertTrue(any("wheel radius 0.100 m" in v and "2 mm tyre compression" in v
                            for v in by_id["FRAMES-REP105"]["values"]))
        tablet = " ".join(by_id["TABLET-MOUNT"]["values"])
        for phrase in ("55 mm lower", "40 mm on 2 Nov 2026", "10 mm below the Getac bottom edge", "no rotation and no landscape"):
            self.assertIn(phrase, tablet)

    def test_2026_11_03_values_recorded(self):
        data = yaml.safe_load((ROOT / "decisions.yaml").read_text(encoding="utf-8"))
        self.assertIn("Alex decision 2026-11-03", data["sources"])
        by_id = {d["id"]: d for d in self.decisions}
        safety = " ".join(by_id["SAFETY-PROCUREMENT"]["values"])
        for phrase in ("K1/K2 decided: Gigavac GX11CAC", "LC1D80BD", "3RT2045", "do not fit"):
            self.assertIn(phrase, safety)
        battery = " ".join(by_id["BATTERY-PLACEMENT"]["values"])
        for phrase in ("164 x 66 x 21 mm", "right side wall", "SafetyHub 150", "Blue Sea 5046", "busbars", "nothing on top of the cells"):
            self.assertIn(phrase, battery)
        # 3 Nov gap above the receiver, kept on 8 Nov; history since the owner ruling of 27 Dec 2026
        self.assertIn("15 mm above its top", " ".join(s["value"] for s in by_id["CHARGING"]["supersedes"]))
        self.assertIn("open U-ring guide", " ".join(by_id["LIFT"]["values"]))

    def test_2026_11_08_item_30_values_recorded(self):
        """P-03 rev20.6 item 30: D-20 lift fixing, D-21 backing plate (LIFT) and D-01 compute (COMPUTE)."""
        data = yaml.safe_load((ROOT / "decisions.yaml").read_text(encoding="utf-8"))
        self.assertIn("P-03-rev20.6", data["sources"])
        by_id = {d["id"]: d for d in self.decisions}
        lift = " ".join(by_id["LIFT"]["values"])
        for phrase in ("260 x 30 mm", "DIN 7984 M8 x 14", "tapped in MEC-019", "350 x 140 x 10 mm", "internal to the DOLD assembly",
                       "laser-cut tapped steel plate", "press-in nuts"):
            self.assertIn(phrase, lift)
        self.assertNotIn("four fixing screws on a 224 x 40 mm pattern", lift)
        self.assertTrue(any("224 x 40 mm" in s_["value"] for s_ in by_id["LIFT"]["supersedes"]))
        compute = by_id["COMPUTE"]
        self.assertTrue(any("Robotics 104" in s_["value"] for s_ in compute["supersedes"]))
        self.assertTrue(any("Orin NX 16 GB" in s_["value"] for s_ in compute["supersedes"]))
        # ROADMAP.md follows COMPUTE: since the rev23 decisions of 13 Dec 2026, variant A on the J401 carrier
        # is the default and the AGX Thor of option B is never fitted with it.
        roadmap = (ROOT / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn("NVIDIA Jetson Orin on the J401 carrier", roadmap)
        self.assertIn("never fitted together", roadmap)
        self.assertNotIn("Robotics 104", roadmap)

    def test_bms_run_ok_dropped(self):
        repo = "openamr-platform-fw"
        self.assertEqual(self.ids("docs/a.md", "The BMS RUN_OK contact (D26) opens on a fault.\n", repo),
                         ["BMS-FAULTS"])
        for text in ("RUN_OK (D26) is dropped; faults arrive over CAN2.\n", "RUN_OK contact: legacy, v0.0.1 only.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)

    def test_main_protection_has_no_circuit_breaker(self):
        repo = "openamr-platform-hw"
        for text in ("A 100 A main circuit breaker protects the battery.\n", "Battery output goes to a circuit breaker.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), ["MAIN-PROTECTION"], text)
        for text in ("Main fuse F0 110 A Class T, then a lockable disconnect; no circuit breaker.\n",
                     "Main circuit breaker (superseded by F0 110 A Class T).\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)

    def test_nav_lidar(self):
        repo = "openamr-platform-sw"
        self.assertEqual(self.ids("docs/a.md", "Navigation LiDAR: Hokuyo UST-10LX.\n", repo), ["NAV-LIDAR"])
        self.assertEqual(self.ids("docs/a.md", "The UST-10LX was dropped on cost.\n", repo), [])
        self.assertEqual(self.ids("docs/a.md", "Mount the RPLIDAR A1M8 on the base.\n", repo), ["NAV-LIDAR"])
        self.assertEqual(self.ids("docs/a.md", "RPLIDAR A1 on the existing robot (Gate A).\n", repo), [])
        self.assertEqual(self.ids("docs/a.md", "RPLIDAR S3 (S3M1-R2) via sllidar_ros2; the RPLIDAR is on USB.\n",
                                  repo), [])

    def test_release_milestones(self):
        # Owner plan of 30 Nov 2026: v2.0.0 target 22 January 2027, at the latest 29 January 2027.
        for text in ("OpenAMRobot 2.0 final release: 18 December 2026.\n", "OpenAMRobot 2.0 final release: 30 November 2026.\n",
                     "Then v2.0.0 follows on 18 December 2026.\n", "- 18 Dec 2026: v2.0.0\n",
                     "v2.0.0-rc.1 comes first and v2.0.0 on 18 December 2026.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["RELEASE-MILESTONES"], text)
        for text in ("v2.0.0 target: 22 January 2027 (at the latest 29 January 2027).\n",
                     "The v2.0.0 date of 18 December 2026 is superseded.\n",
                     "Archive check of v2.0.0-rc.2 on 18 December 2026.\n",
                     "rc.2 target 18 Dec 2026 (conditional), v2.0.0 target 22 January 2027.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)

    def test_release_milestones_owner_plan_of_30_november_recorded(self):
        entry = {d["id"]: d for d in self.decisions}["RELEASE-MILESTONES"]
        self.assertEqual(entry["source"]["document"], "owner-plan-2026-11-30")
        self.assertEqual(entry["date"], cd.as_date("2026-11-30"))
        for text in ("8 January 2027: M1, first physical drive of the base", "15 January 2027: M2, whole robot with arms and lift",
                     "v2.0.0 target: 22 January 2027 (at the latest 29 January 2027)"):
            self.assertIn(text, entry["values"])
        self.assertNotIn("18 December 2026", " ".join(entry["values"]))
        self.assertTrue(any("18 December 2026: OpenAMRobot 2.0 final release" in s["value"] for s in entry["supersedes"]))

    def test_base_controller_io(self):
        repo = "openamrobot-docs"
        self.assertEqual(self.ids("docs/a.md", "Gate B: STM32H743 bench controller.\n", repo), ["BASE-CONTROLLER-IO"])
        self.assertEqual(self.ids("docs/a.md", "Bench board: NUCLEO-H743ZI2.\n", repo), ["BASE-CONTROLLER-IO"])
        for line in ("The STM32H743 is superseded by the STM32H723ZG.\n",
                     "Legacy bench board: NUCLEO-H743ZI2.\n",
                     "Historical note: the STM32H743 bench build.\n",
                     "The NUCLEO-H743ZI2 was replaced by the NUCLEO-H723ZG.\n",
                     "Base controller: STM32H723ZG on a NUCLEO-H723ZG bench board.\n"):
            self.assertEqual(self.ids("docs/a.md", line, repo), [], line)

    def test_lift_approved_in_principle(self):
        for text in ("OpenAMRobot 2.0 has no lift.\n",
                     "- a fixed mast for the arms\n",
                     "The linear lift is deferred to OpenAMRobot 3.0.\n",
                     "Fixed mast (lift in 3.0), mounting plates.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["LIFT"], text)
        for text in ("Lift approved in principle: DOLD Hexalift V4 350 mm primary, TiMOTION TL3 400 mm fallback.\n",
                     "The Hexalift V1 was replaced by the V4 (P-03 rev18.8 item 16).\n",
                     "Base plate positions centre and +50 mm (bp000, bp050).\n",
                     "Lift motion only in the stowed or carry safe pose with the base stopped.\n",
                     "No lift motion while the base moves.\n",
                     "The fixed mast is superseded by the lift (P-03 rev18.7 item 8).\n",
                     "The lift column moves the shoulder axis from 1000 to 1350 mm.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)

    def test_lift_v4_and_two_base_plate_positions(self):
        for text in ("Lift: DOLD Hexalift V1 350 mm primary.\n",
                     "Column ID dold_v1_350.\n",
                     "Base plate: five fore-aft positions, centre to +200 mm.\n",
                     "Configurations bp000 to bp200, including bp150.\n",
                     "Positions centre, +50, +100, +150 and +200 mm.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["LIFT"], text)

    def test_arm_mount_and_config_ids(self):
        repo = "openamr-upperbody-sw"
        self.assertEqual(self.ids("docs/a.md", "Attach the arm base links to openarm_body_link0.\n", repo),
                         ["ARM-MOUNT"])
        self.assertEqual(self.ids("docs/a.md", "The upstream openarm_body_link0 is not used.\n", repo), [])
        self.assertEqual(self.ids("docs/a.md", "Select the robot with mast_id.\n", repo), ["CONFIG-IDS"])
        self.assertEqual(self.ids("docs/a.md", "mast_id is replaced by column and base_plate.\n", repo), [])

    def test_hfs6_arm_profile_is_current(self):
        for text in ("Arm profile MISUMI HFS6-60120, 340 mm, on the lift adapter plate.\n",
                     "Base-plate top face, arm mount point 180 mm ahead of the column axis.\n",
                     "Shoulder-axis height 1350 mm at L1350 on the lift.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)
        self.assertEqual(self.ids("docs/a.md", "One HFS6-60120 profile bolted to the centre bracket as the mast.\n", "x"),
                         ["MAST-TOP-HEIGHT"])

    def test_datum_height_stack(self):
        for text in ("The steel chassis deck top is at 300 mm.\n", "Base-plate top face 310 mm above the floor.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["DATUM-HEIGHT-STACK"], text)
        for text in ("Steel chassis deck top 294 mm (MMP STEP); floor Z = 0.\n",
                     "Base-plate top face 304 mm, the reference for lift and shoulder heights.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)

    def test_frames_rep105(self):
        for text in ("base_link sits on the floor under the robot.\n",
                     "base_footprint is at axle height.\n",
                     "imu_link is mounted next to the drive motor.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["FRAMES-REP105"], text)
        for text in ("base_footprint on the floor under the drive-axle midpoint; base_link at axle height, x forward, z up.\n",
                     "imu_link on the centreline, away from the motor magnetic fields.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)

    def test_battery_placement_rear_edge(self):
        self.assertEqual(self.ids("docs/a.md", "The battery is centred at 25 percent of the length from the rear.\n", "x"),
                         ["BATTERY-PLACEMENT"])
        for text in ("The battery sits as close to the rear edge as practical, keeping service clearances.\n",
                     "The battery was centred at 25 percent (superseded by P-03 rev18.7 item 9).\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)

    def test_base_controller_io_rev18_7(self):
        for text in ("Two MB7040 sensors, one per I2C bus.\n", "micro-ROS over USB to the Jetson.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["BASE-CONTROLLER-IO"], text)
        for text in ("Four MaxBotix MB7060 sensors, each on a dedicated STM32 UART at 9600 8N1.\n",
                     "MCU to Jetson over Ethernet, micro-ROS over UDP; micro-ROS over USB on the bench only.\n",
                     "MB7040 on I2C is superseded.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)

    def test_head_camera_recorded_and_base_camera_tilt(self):
        for text in ("Head camera: ZED 2i on the mast.\n", "The head camera is a ZED X Mini.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["HEAD-CAMERA-IDENTITY"], text)
        self.assertEqual(self.ids("docs/a.md", "The Gemini 336L is tilted 20 degrees up.\n", "openamrobot-docs"),
                         ["CAMERAS"])
        for text in ("Stereolabs ZED Mini (SKU ZED-121210) on the lift carriage, pitch 25 degrees down.\n",
                     "Gemini 336L 142.5 mm above the floor, tilted 10 degrees up (positions 5, 10, 15).\n"):
            self.assertEqual(self.ids("docs/a.md", text, "openamrobot-docs"), [], text)

    def test_sensor_layout_alex_2026_10_12(self):
        for text in ("Two MaxBotix MB7060 sensors on dedicated UARTs.\n", "Ultrasonics: 2 x MB7060.\n",
                     "Cliff sensing with four TF-Luna.\n", "Fit 4 x TF-Luna on the panels.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["BASE-CONTROLLER-IO"], text)
        for text in ("Four MaxBotix MB7060 in the edge holes, two TF-Luna cliff sensors in the centre holes.\n",
                     "Two MaxBotix MB7060 (superseded by four).\n", "Legacy layout: 4 x TF-Luna.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)

    def test_base_camera_height_243_superseded(self):
        repo = "openamrobot-docs"
        for text in ("Gemini 336L about 243 mm above the floor.\n", "The base camera sits at 243 mm.\n",
                     "243 mm above the floor: Orbbec Gemini 336L.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), ["CAMERAS"], text)
        for text in ("Gemini 336L 142.5 mm above the floor; base_camera_link (0.376, 0, 0.0445).\n",
                     "The base camera at 243 mm is superseded.\n", "Historical: Gemini 336L at 243 mm.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)

    def test_icm42688p_is_the_2_0_imu(self):
        for text in ("The ICM-42688-P is selected as the OpenAMRobot 2.0 IMU.\n",
                     "ICM-42688-P (TDK EV_ICM-42688-P, SPI4) is the baseline IMU; WHO_AM_I 0x47 at boot.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)
        self.assertEqual(self.ids("docs/a.md", "The Gate A IMU is the MPU6050.\n", "x"), ["BASE-CONTROLLER-GATES"])

    # P-03 rev20.2 item 26: the TDK EV_ICM-42688-P replaces the MIKROE-4237 board.
    def test_mikroe_4237_is_superseded(self):
        for text in ("ICM-42688-P (MIKROE-4237, SPI) is the baseline IMU.\n", "IMU board: MIKROE-4237 on SPI4.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["BASE-CONTROLLER-GATES"], text)
        for text in ("MIKROE-4237 is superseded by the TDK EV_ICM-42688-P.\n",
                     "The EV_ICM-42688-P replaces the MIKROE-4237 (same sensor).\n",
                     "Historical: the IMU was on a MIKROE-4237.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)
        # Robot-description files are covered by FRAMES-REP105, without a duplicate finding.
        self.assertEqual(self.ids("urdf/base.urdf.xacro", "<!-- imu_link: ICM-42688-P on MIKROE-4237 -->\n"),
                         ["FRAMES-REP105"])
        self.assertEqual(self.ids("urdf/base.urdf.xacro", "<!-- imu_link: EV_ICM-42688-P (replaces MIKROE-4237) -->\n"), [])
        by_id = {d["id"]: d for d in self.decisions}
        self.assertTrue(any("EV_ICM-42688-P" in v for v in by_id["FRAMES-REP105"]["values"]))
        self.assertTrue(any("SPI4" in v and "EV_ICM-42688-P" in v for v in by_id["BASE-CONTROLLER-GATES"]["values"]))

    # P-03 rev20.2 item 26: values recorded without a new pattern.
    def test_rev20_2_values_in_force(self):
        # P-03 rev20.2 values stay; P-03 rev20.6 (8 Nov 2026) is the addendum in force (item 30: Build 1 decision baseline).
        data = yaml.safe_load((ROOT / "decisions.yaml").read_text(encoding="utf-8"))
        self.assertEqual((data["in_force"]["source"], data["in_force"]["date"]), ("P-03-rev20.6", cd.as_date("2026-11-08")))
        by_id = {d["id"]: d for d in self.decisions}
        self.assertTrue(any("DDR-240B-24" in v and "F-LIFT 15 A" in v for v in by_id["POWER-RAILS"]["values"]))
        self.assertTrue(any("6 Nm holding" in v for v in by_id["DRIVETRAIN"]["values"]))
        self.assertNotIn("pending", by_id["DRIVETRAIN"]["fix_hint"])
        self.assertTrue(any("holding test on the delivered unit" in v for v in by_id["LIFT"]["values"]))
        self.assertIn("not a configuration ID", by_id["CONFIG-IDS"]["note"])
        for did in ("BOM-ISSUE-IN-FORCE", "FRAMES-REP105", "BASE-CONTROLLER-GATES", "DRIVETRAIN", "LIFT"):
            self.assertTrue(by_id[did]["supersedes"], did)
        self.assertEqual((by_id["COMPONENT-AVAILABILITY"]["kind"], by_id["COMPONENT-AVAILABILITY"]["owner"]),
                         ("limit", "platform-lead"))
        self.assertEqual(by_id["TABLET-MOUNT"]["kind"], "configuration")

    def test_component_availability(self):
        for name in ("docs/BOM.md", "hw/procurement/parts.yaml", "bom/bom_2_0.yml"):
            self.assertEqual(self.ids(name, "PSU-01 single-source part, selected.\n", "x"),
                             ["COMPONENT-AVAILABILITY"], name)
        for text in ("PSU-01 single-source part, named option next to PSU-02 (second-sourced).\n",
                     "Selected: PSU-02; single-source alternative PSU-01 as an option.\n",
                     "PSU-01 is single-source and not selected.\n"):
            self.assertEqual(self.ids("docs/BOM.md", text, "x"), [], text)
        # Outside BOM and procurement files the rule is not scanned.
        self.assertEqual(self.ids("docs/a.md", "PSU-01 single-source part, selected.\n", "x"), [])

    # Alex decision 2026-11-02: ZX80 portrait only on a fixed mount; no rotation, no landscape.
    def test_tablet_mount(self):
        for text in ("The ZX80 tablet default position is landscape.\n",
                     "Tablet mount: landscape (default, 234 x 149.8 mm) or portrait (149.8 x 234 mm).\n",
                     "The ZX80 sits on a rotatable mount.\n",
                     "The tablet position is a configuration ID.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["TABLET-MOUNT"], text)
        for text in ("The ZX80 tablet is in portrait (149.8 x 234 mm) on a fixed mount.\n",
                     "The ZX80 tablet has no landscape position and no rotation.\n",
                     "The rotatable mount with a landscape default is superseded.\n",
                     "The tablet position is a mount setting, not a configuration ID.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)

    def test_mpu6050_explanatory_gate_a_text_is_accepted(self):
        # Text explaining why the Gate A chip is not an MPU6050 is not a finding.
        for text in ("| `WHO_AM_I` (reg 0x75) | **0x70** (an MPU6050 would return 0x68; Gate A unit) |\n",
                     "The board labeled \"MPU6050\" is actually an MPU6500.\n",
                     "the board was labelled / assumed to be an MPU6050, but it is an MPU6500\n",
                     "A real MPU6500 is not a real MPU6050.\n",
                     "Use the MPU9250 path instead of MPU6050.\n",
                     "#define USE_MPU6050 0\n",
                     "The MPU9250 driver recognises it; the MPU6050 driver rejects it.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)
        for text in ("The base uses an MPU6050 IMU.\n", "IMU: MPU6050 on I2C.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["BASE-CONTROLLER-GATES"], text)

    def test_power_rails_24v_to_5v_12v(self):
        repo = "openamr-platform-hw"
        self.assertEqual(self.ids("docs/a.md", "DC-DC: 24 V to 5 V / 12 V for the peripherals.\n", repo),
                         ["POWER-RAILS"])
        for text in ("Gate A unit: DROK converter 24 V to 5 V / 12 V.\n",
                     "Legacy converter 24V -> 5V/12V.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)

    def test_column_axis_not_on_drive_axle(self):
        repo = "openamr-upperbody-sw"
        for text in ("The column axis at bp000 is on the drive axle.\n", "Drive axle and column axis coincide at bp000.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), ["ARM-MOUNT"], text)
        for text in ("Column axis 330 mm behind the front edge: x +0.060 at bp000, x +0.110 at bp050.\n",
                     "Column axis on the drive axle (superseded).\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)

    def test_lidar_link_pose(self):
        repo = "openamr-platform-sw"
        self.assertEqual(self.ids("config/a.yaml", "lidar_xyz: [0.335, 0.0, 0.18]\n", repo), ["NAV-LIDAR"])
        for path in ("urdf/base.urdf.xacro", "urdf/base.urdf"):
            self.assertEqual(self.ids(path, '<origin xyz="0.335 0 0.18" rpy="0 0 3.14159"/>\n', repo),
                             ["NAV-LIDAR"], path)
            self.assertEqual(self.ids(path, '<origin xyz="0.330 0 0.124" rpy="0 0 3.14159"/>\n', repo), [], path)
        for text in ("lidar_xyz: [0.330, 0.0, 0.124]  # yaw pi, 7.1 mm spacer\n",
                     "lidar_xyz: [0.335, 0.0, 0.18]  # legacy Gate A pose\n"):
            self.assertEqual(self.ids("config/a.yaml", text, repo), [], text)

    def test_near_field_frames_tof_pitch_is_screening(self):
        repo = "openamr-platform-hw"
        # Alex decision 20 Oct 2026: 20 degrees is superseded; the pitch is 10 degrees down.
        self.assertEqual(self.ids("docs/a.md", "tof_front pitched 20 degrees down, final.\n", repo),
                         ["NEAR-FIELD-FRAMES"])
        self.assertEqual(self.ids("docs/a.md", "tof_front pitched 20 degrees down (screening value until the bench test).\n", repo),
                         ["NEAR-FIELD-FRAMES"])
        for text in ("tof_front pitched 10 degrees down (until the bench test).\n",
                     "us_front_left (0.390, +0.130, -0.0066); tof_rear (-0.390, 0, -0.0066, yaw pi).\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)

    def test_release_milestones_no_v0_2_or_13_november(self):
        for text in ("v0.2 is the first release built from the harness.\n",
                     "Readiness declaration for v0.2.\n",
                     "Development cycle 2 ends 13 November 2026.\n",
                     "The 14 September to 13 November cycle.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["RELEASE-MILESTONES"], text)
        for text in ("Development cycle 2 ends 20 November 2026 with v2.0.0-rc.1.\n",
                     "The v0.2 release plan is superseded by v2.0.0-rc.1.\n",
                     "The cycle originally ended 13 November (superseded by RELEASE-MILESTONES).\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)

    def test_lift_check_after_cross_repository_dry_run(self):
        for text in ("- **Lift module:** separate OpenAMRobot 3.0 scope.\n",
                     "Scope: the future OpenAMRobot 3.0 lift controller.\n",
                     "There is no lift in 2.0.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), ["LIFT"], text)
        for text in ("No lift firmware is implemented yet; the CAN3 lift interface is a release gate.\n",
                     "No lift controller exists yet.\n",
                     "Planning groups: arm, arm+lift.\n"):
            self.assertEqual(self.ids("docs/a.md", text, "x"), [], text)

    def test_head_camera_lens_60_mm_ahead(self):
        # P-03 rev20.4 item 28 (8 Nov 2026): lens 60 mm ahead of the arm mount point; 57 mm on 2 Nov, 42 mm in P-03 rev20.1 item 18, 22 mm before.
        repo = "openamrobot-docs"
        for text in ("Head-camera lens 0.057 m ahead of and 0.223 m above the arm mount point.\n",
                     "The ZED Mini lens sits 57 mm ahead of the arm mount.\n",
                     "Head-camera lens 0.022 m ahead of and 0.223 m above the arm mount point.\n",
                     "The ZED Mini lens sits 22 mm ahead of the shoulder.\n",
                     "Head-camera lens 0.042 m ahead of and 0.223 m above the arm mount point.\n",
                     "The ZED Mini lens sits 42 mm ahead of the arm mount.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), ["HEAD-CAMERA-IDENTITY"], text)
        for text in ("Head-camera lens 0.060 m ahead of and 0.223 m above the arm mount point.\n",
                     "The lens was 57 mm ahead of the arm mount before the 8 Nov decision.\n",
                     "Lens 0.042 m ahead (superseded by 60 mm).\n",
                     "Historical layout: lens 22 mm ahead of the shoulder.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)
        by_id = {d["id"]: d for d in self.decisions}
        self.assertIn("lens 0.060 m ahead of and 0.223 m above", " ".join(by_id["HEAD-CAMERA-IDENTITY"]["values"]))

    def test_head_camera_pitch_baseline_30(self):
        # P-03 rev20.1 items 15 and 17 (values of the rev20.0 28 Oct 2026 corrections): baseline pitch 30 degrees, hp30; was 25 degrees, hp25.
        repo = "openamr-upperbody-sw"
        self.assertEqual(self.ids("docs/a.md", "Head-camera pitch 15 to 35 degrees down, baseline 25 degrees.\n", repo),
                         ["HEAD-CAMERA-IDENTITY"])
        for text in ("head_pitch hp15 to hp35, baseline hp25.\n", "Configuration: baseline hp25.\n",
                     "head_pitch: baseline 25\n",
                     "`head_pitch` (`hp15` to `hp35` in 5 degree steps, baseline `hp25`).\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), ["CONFIG-IDS"], text)
        for text in ("Head-camera pitch 15 to 35 degrees down, baseline 30 degrees.\n",
                     "head_pitch hp15 to hp35, baseline hp30.\n",
                     "head_pitch baseline hp30 (was hp25).\n",
                     "Head-camera pitch baseline 25 degrees (superseded by 30).\n",
                     "Historical: head_pitch baseline hp25.\n",
                     "head_pitch hp25 is one of the five steps.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)

    def test_second_estop_is_not_the_openarm_kit_button(self):
        # P-03 rev20.0 item 24: second XB4BS8445 with ZBE-102 on the static lift column replaces the kit button.
        repo = "openamrobot-docs"
        for text in ("The OpenArm kit supplies the chest button.\n",
                     "Chest E-stop: from the OpenArm kit.\n",
                     "Second E-stop from the OpenArm 2.0 kit.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), ["SAFETY-PROCUREMENT"], text)
        for text in ("Second E-stop: Schneider XB4BS8445 with ZBE-102 on top of the moving adapter plate, button up.\n",
                     "The chest button was from the OpenArm kit.\n",
                     "Chest E-stop from the OpenArm kit (superseded by P-03 rev20.0 item 24).\n",
                     "It replaces the OpenArm kit button.\n",
                     "Historical: the OpenArm kit chest button.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)

    def test_second_estop_on_the_adapter_plate(self):
        # Alex decision 2026-11-02: second E-stop on top of the moving adapter plate; no longer on the static column.
        repo = "openamrobot-docs"
        for text in ("Second E-stop: Schneider XB4BS8445 with ZBE-102 on the rear face of the static lift column.\n",
                     "The E-stop on the static column, close to its upper edge.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), ["SAFETY-PROCUREMENT"], text)
        for text in ("Second E-stop on the adapter plate, behind the arm post; no longer on the static column.\n",
                     "The second E-stop was on the static lift column (superseded).\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)
        by_id = {d["id"]: d for d in self.decisions}
        self.assertIn("0.90 / 1.08 / 1.25 m", " ".join(by_id["SAFETY-PROCUREMENT"]["values"]))

    def test_p03_rev20_1_values_are_cited(self):
        # Owner decision 30 Oct 2026: P-03 rev20.1 values stay cited (30 degrees, hp30, ZX80 panel);
        # P-03 rev20.2 is in force from 1 Nov 2026 (test_rev20_2_values_in_force).
        data = yaml.safe_load((ROOT / "decisions.yaml").read_text(encoding="utf-8"))
        self.assertEqual(data["in_force"]["source"], "P-03-rev20.6")
        self.assertIn("P-03-rev20.1", data["sources"])
        by_id = {d["id"]: d for d in self.decisions}
        self.assertEqual(by_id["CONFIG-IDS"]["source"]["document"], "P-03-rev20.1")
        # Alex decision 2026-11-02 is the primary source; the rev20.1 values stay cited in the item.
        expected = {"HEAD-CAMERA-IDENTITY": "P-03-rev20.4", "OPERATOR-PANEL": "Alex decision 2026-11-02"}
        for did in ("HEAD-CAMERA-IDENTITY", "OPERATOR-PANEL"):
            self.assertEqual(by_id[did]["source"]["document"], expected[did], did)
            self.assertIn("P-03-rev20.1", by_id[did]["source"]["item"], did)
        self.assertIn("baseline 30 degrees", " ".join(by_id["HEAD-CAMERA-IDENTITY"]["values"]))
        self.assertIn("(baseline hp30)", " ".join(by_id["CONFIG-IDS"]["values"]))
        self.assertIn("item 24", by_id["OPERATOR-PANEL"]["source"]["item"])
        self.assertIn("ZX80", by_id["OPERATOR-PANEL"]["source"]["item"])

    def test_ui_manual_velocity_input_is_proposed_and_not_scanned(self):
        # Alex decision 30 Oct 2026; source PR openamr-platform-sw #90 open, so stored as open (Proposed).
        by_id = {d["id"]: d for d in self.decisions}
        entry = by_id["UI-MANUAL-VELOCITY-INPUT"]
        self.assertEqual(entry["status"], "open")
        self.assertTrue(entry["title"].startswith("Proposed:"))
        bad = ("The UI publishes geometry_msgs/Twist on /ui/cmd_vel.\n",
               "Call /safety/stop_lock_engage again to release the lock.\n",
               "/safety/stop_lock uses best_effort QoS.\n")
        good = ("The UI publishes geometry_msgs/TwistStamped on /ui/cmd_vel.\n",
                "/safety/stop_lock_engage engages; /safety/stop_lock_release releases.\n",
                "/safety/stop_lock is reliable and transient local.\n",
                "/ui/cmd_vel is not geometry_msgs/Twist.\n")
        for text in bad:
            self.assertEqual(self.ids("docs/a.md", text, "openamrobot-ui"), [], text)
            self.assertTrue(any(re.search(c["pattern"], text, re.IGNORECASE)
                                and not re.search(c.get("unless") or "$^", text, re.IGNORECASE)
                                for c in entry["check"]), text)
        for text in good:
            self.assertFalse(any(re.search(c["pattern"], text, re.IGNORECASE)
                                 and not re.search(c.get("unless") or "$^", text, re.IGNORECASE)
                                 for c in entry["check"]), text)

    def test_safety_stopped_comes_only_from_the_hardwired_chain(self):
        # Alex decision 30 Oct 2026: status vocabulary.
        repo = "openamrobot-ui"
        for text in ("Set SAFETY_STOPPED when /safety/stop_lock is true.\n",
                     "A heartbeat timeout raises SAFETY_STOPPED.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), ["STATUS-VOCABULARY"], text)
        for text in ("SAFETY_STOPPED comes only from the hardwired chain diagnostic.\n",
                     "The stop lock shows STOPPED (SOFTWARE), not SAFETY_STOPPED.\n",
                     "Robot states: READY, EXECUTING, WAITING, BLOCKED, RECOVERING, NEEDS_ASSISTANCE, SAFETY_STOPPED, FAULTED.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)

    def test_software_stop_is_base_only_and_not_an_estop(self):
        # Alex decision 30 Oct 2026 and E-01 rev1.5: E-stop means only the hardwired buttons.
        repo = "openamrobot-ui"
        for text in ("Press the software E-stop on the panel.\n",
                     "The UI E-stop halts the robot.\n",
                     "Stop (software) halts the base, both arms and the lift.\n",
                     "Stop (software) is a safety function.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), ["STOP-SCOPE"], text)
        for text in ("Stop (software), base-only: stops base motion.\n",
                     "Target: Stop (software) will cover base, arms and lift.\n",
                     "Stop (software) is a functional stop, not a safety function.\n",
                     "There is no software E-stop; E-stop means the hardwired buttons.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)

    def test_operator_panel_is_the_getac_zx80(self):
        # P-03 rev20.1 item 24: Getac ZX80, 8 inch, 1920 x 1200; supersedes ZX10.
        repo = "openamrobot-ui"
        self.assertEqual(self.ids("docs/a.md", "Operator panel: Getac ZX10.\n", repo), ["OPERATOR-PANEL"])
        for text in ("Operator panel: Getac ZX80, 8 inch, 1920 x 1200, portrait.\n",
                     "The ZX10 was replaced by the ZX80.\n",
                     "Getac ZX10 (superseded).\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)
        by_id = {d["id"]: d for d in self.decisions}
        self.assertIn("portrait only (149.8 mm wide x 234 mm tall) on a fixed mount", by_id["OPERATOR-PANEL"]["value"])

    def test_zx80_portrait_only_no_landscape(self):
        # Alex decision 2026-11-02: portrait only on a fixed mount; landscape or rotation presented as current is flagged.
        repo = "openamrobot-ui"
        good = ("Layout for the ZX80 in portrait.\n",
                "The ZX80 default orientation is portrait.\n",
                "ZX80: portrait only, no landscape position.\n",
                "The ZX80 landscape default was superseded on 2 Nov 2026.\n")
        bad = ("ZX80: landscape by default; portrait is the second locked position.\n",
               "Layout for the ZX80 in landscape.\n",
               "The ZX80 rotating mount locks in two positions.\n")
        for text in good:
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)
            self.assertEqual(self.ids("src/layout.ts", "// " + text, repo), [], text)
        for text in bad:
            # One finding per line: TABLET-MOUNT in text files, OPERATOR-PANEL in UI code.
            self.assertEqual(self.ids("docs/a.md", text, repo), ["TABLET-MOUNT"], text)
            self.assertEqual(self.ids("src/layout.ts", "// " + text, repo), ["OPERATOR-PANEL"], text)

    def test_ui_gate_a_is_6_november(self):
        # Alex decision 30 Oct 2026: full UI Gate A on 6 November 2026; 30 October was partial (A1).
        repo = "openamrobot-docs"
        self.assertEqual(self.ids("docs/a.md", "UI Gate A passed on 30 October 2026.\n", repo), ["UI-GATE-A"])
        for text in ("Full UI Gate A on 6 November 2026.\n",
                     "30 October 2026: partial UI Gate A result (A1).\n",
                     "Gate A (Teensy, MPU6500) test log of 30 October 2026.\n"):
            self.assertEqual(self.ids("docs/a.md", text, repo), [], text)

    def test_legacy_label_exempts_compute(self):
        self.assertEqual(self.ids("README.md", "Legacy build: Raspberry Pi 5.\n", "openamr-platform-hw"), [])
        self.assertEqual(self.ids("README.md", "Compute: Raspberry Pi 5.\n", "openamr-platform-hw"), ["COMPUTE"])


if __name__ == "__main__":
    unittest.main()
