"""Tests for tools/steward_keywords.py: safety logic is found in changed lines whatever the file is
called, removed lines count, and documentation is not scanned."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import steward_keywords as ss  # noqa: E402


def diff(path, *lines):
    body = "\n".join(lines)
    return f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n@@ -1,0 +1,{len(lines)} @@\n{body}\n"


class Keywords(unittest.TestCase):
    def ids(self, text):
        return [hit["id"] for hit in ss.hits(text)]

    def test_every_pattern_compiles_and_has_a_unique_id(self):
        keywords, skip = ss.load_keywords()
        self.assertGreaterEqual(len(keywords), 20)
        self.assertEqual(len({name for name, _ in keywords}), len(keywords))
        self.assertIn(".md", skip)

    def test_safety_logic_in_an_innocent_file_name_is_found(self):
        cases = {
            "+    if (estop_pressed) { outputs_off(); }": "e-stop",
            "+  HAL_GPIO_WritePin(MOTOR_ENABLE_GPIO_Port, MOTOR_ENABLE_Pin, GPIO_PIN_SET);": "motor-enable",
            "+    release_brake();  /* brakes off before motion */": "brake",
            "+  write_sdo(node, 0x6040, 0, 0x000F);": "forbidden-object-index",
            "+#define QUICK_STOP_DECEL 2000": "quick-stop",
            "+  if (charge_inhibit) return;": "charge-inhibit",
            "+  HAL_IWDG_Refresh(&hiwdg);": "independent-watchdog",
            "+const stopLock = useStopLock();": "stop-lock",
        }
        for line, expected in cases.items():
            self.assertEqual(self.ids(diff("firmware/app/loop.c", line)), [expected], line)

    def test_removed_lines_count(self):
        self.assertEqual(self.ids(diff("firmware/app/loop.c", "-    if (estop_pressed) { outputs_off(); }")), ["e-stop"])

    def test_ordinary_code_and_documentation_do_not_hit(self):
        self.assertEqual(self.ids(diff("firmware/can/transport.c", "+  frame.id = 0x181;", "+  odometry_update(dt);")), [])
        self.assertEqual(self.ids(diff("docs/guide.md", "+Press the E-stop and release the brake.")), [])
        self.assertEqual(self.ids(diff("README.md", "-The watchdog resets the board.")), [])

    def test_bulk_files_are_not_scanned_and_a_line_too_long_to_scan_is_reported(self):
        self.assertEqual(self.ids(diff("mechanical/cad/part.step", "+#12=PRODUCT('brake disc','brake',$,(#3));")), [])
        self.assertEqual(self.ids(diff("web/package-lock.json", '+    "emergency-stop": "1.0.0",')), [])
        # What was not scanned is not known to be safe: the line is a hit of its own.
        self.assertEqual(self.ids(diff("firmware/app/table.c", "+" + "0x00, " * 300 + "estop")), [ss.NOT_SCANNED])
        self.assertEqual(self.ids(diff("firmware/app/table.c", "-" + "0x00, " * 300)), [ss.NOT_SCANNED])
        self.assertEqual(self.ids(diff("firmware/app/table.c", "+" + "x" * ss.MAX_LINE_LENGTH)), [])
        self.assertEqual(self.ids(diff("mechanical/cad/part.step", "+" + "0" * 5000)), [])
        self.assertEqual(ss.summary(ss.hits(diff("firmware/app/table.c", "+" + "0x00, " * 300))),
                         [ss.NOT_SCANNED + " in firmware/app/table.c"])
        self.assertEqual(self.ids(diff("firmware/app/table.c", "+estop_table[] = {0x00};")), ["e-stop"])

    def test_summary_is_one_entry_per_keyword_and_file(self):
        text = diff("firmware/app/loop.c", "+  estop();", "+  e_stop_latch = 1;") + diff("ui/a.js", "+softwareStop();")
        self.assertEqual(ss.summary(ss.hits(text)), ["e-stop in firmware/app/loop.c", "stop-lock in ui/a.js"])

    def test_deleted_file_is_scanned_under_its_old_name(self):
        text = ("diff --git a/firmware/app/guard.c b/firmware/app/guard.c\n--- a/firmware/app/guard.c\n+++ /dev/null\n"
                "@@ -1,1 +0,0 @@\n-  motor_enable(false);\n")
        self.assertEqual([(hit["id"], hit["path"], hit["sign"]) for hit in ss.hits(text)],
                         [("motor-enable", "firmware/app/guard.c", "-")])


if __name__ == "__main__":
    unittest.main()
