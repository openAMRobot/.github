"""Tests for tools/steward_proof.py: which runs count as a proof, and what they show."""
import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import steward_inventory as inv  # noqa: E402
import steward_proof as proof  # noqa: E402
from test_steward_context import commit, git  # noqa: E402
from test_steward_inventory import FW, HEAD, REPO, ago, policy  # noqa: E402

LOG = """test_a (tests.test_x.T.test_a) ... ok
test_b (tests.test_x.T.test_b)
What b is for ... ok
test_c (tests.test_x.T.test_c) ... skipped 'needs ROS, see #12'
"""


def summary(sha, result="PASS", total=10, skipped=1, parsed=True, **over):
    return dict({"schema_version": 1, "result": result, "exit_code": 0 if result == "PASS" else 1, "tests_total": total,
                 "tests_skipped": skipped, "counts_parsed": parsed, "head_sha": sha, "harness_sha": "h" * 40}, **over)


class Names(unittest.TestCase):
    def names(self, log):
        return dict(proof.tests_run(log))

    def test_unittest_with_and_without_a_description(self):
        self.assertEqual(self.names(LOG), {"tests.test_x.T.test_a": 1, "tests.test_x.T.test_b": 1})
        self.assertEqual(self.names("test_a (tests.test_x.T) ... FAIL\n"), {"tests.test_x.T.test_a": 1})

    def test_other_runners(self):
        self.assertEqual(self.names("t/a.py::test_x[1] \x1b[32mPASSED\x1b[0m [ 5%]\nt/a.py::test_y SKIPPED (#1)\n"),
                         {"t/a.py::test_x[1]": 1})
        self.assertEqual(self.names("1/2 Test #1: lint ........   Passed    0.10 sec\n 2/2 Test #2: x ....***Not Run (Disabled)\n"),
                         {"ctest lint": 1})
        self.assertEqual(self.names("1: [       OK ] Stop.Latches (3 ms)\n[  FAILED  ] Stop.Other (1 ms)\n"),
                         {"gtest Stop.Latches": 1, "gtest Stop.Other": 1})


class Compare(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "repo"
        self.root.mkdir()
        git(self.root, "init", "-q", "-b", "main")
        commit(self.root, {"a": "a\n", "b": "b\n"})
        git(self.root, "switch", "-q", "-c", "pr")
        self.head = commit(self.root, {"a": "a2\n"})
        git(self.root, "switch", "-q", "main")
        self.main = commit(self.root, {"b": "b2\n"})
        git(self.root, "merge", "-q", "--no-ff", "-m", "m", "pr")
        self.merged = git(self.root, "rev-parse", "HEAD")

    def compare(self, first=None, second=None, log_before=LOG, log_after=LOG):
        return proof.compare(self.root, self.head, self.main,
                             (first or summary(self.main), proof.tests_run(log_before)),
                             (second or summary(self.merged), proof.tests_run(log_after)))

    def test_a_proof_has_what_the_gate_reads(self):
        out = self.compare()
        self.assertEqual((out["head_sha"], out["default_sha"]), (self.head, self.main))
        self.assertEqual(out["default"], {"result": "PASS", "tests_executed": 9})
        self.assertEqual(out["merged"], {"result": "PASS", "tests_executed": 9})
        self.assertEqual(out["tests_lost"], [])

    def test_results_and_counts_are_reported_as_they_are(self):
        for second, expected in ((summary(self.merged, "FAIL"), {"result": "FAIL", "tests_executed": 9}),
                                 (summary(self.merged, total=5), {"result": "PASS", "tests_executed": 4}),
                                 (summary(self.merged, total=0, skipped=0), {"result": "PASS", "tests_executed": 0}),
                                 (summary(self.merged, total=None, skipped=None, parsed=False),
                                  {"result": "PASS", "tests_executed": None})):
            with self.subTest(expected=expected):
                self.assertEqual(self.compare(second=second)["merged"], expected)

    def test_a_lost_test_is_named_while_the_count_stays_equal(self):
        out = self.compare(log_after=LOG.replace("test_a", "test_new"))
        self.assertEqual(out["default"]["tests_executed"], out["merged"]["tests_executed"])
        self.assertEqual(out["tests_lost"], ["tests.test_x.T.test_a"])
        self.assertEqual(self.compare(log_after=LOG.replace(" ... ok", " ... skipped 'x #1'", 1))["tests_lost"],
                         ["tests.test_x.T.test_a"])
        self.assertEqual(len(self.compare(log_after="")["tests_lost"]), 2)
        self.assertIsNone(self.compare(log_before="", log_after="")["tests_lost"])

    def test_the_wrong_commit_is_no_proof(self):
        extra = commit(self.root, {"a": "changed by hand\n"})
        git(self.root, "checkout", "-q", "--detach", self.main)
        git(self.root, "merge", "-q", "--no-ff", "--no-commit", "pr")
        altered = commit(self.root, {"b": "altered in the merge\n"})
        squashed = git(self.root, "commit-tree", "-p", self.main, "-m", "same files, not the merge", f"{self.merged}^{{tree}}")
        unnamed = dict(harness_sha=None)
        for first, second in ((summary(self.main, **unnamed), summary(self.merged, **unnamed)),
                              (None, summary(squashed)), (summary(self.head), None), (None, summary(self.head)), (None, summary(extra)),
                              (None, summary(altered)), (None, summary(None)),
                              (None, summary(self.merged, harness_sha="other")), (summary(self.main, harness_sha=None), None),
                              (None, summary(self.merged, exit_code=1)), (None, summary(self.merged, schema_version=2))):
            with self.subTest(first=first, second=second), self.assertRaises((proof.NoProof, RuntimeError)):
                self.compare(first, second)

    def test_the_command_reads_run_folders_and_writes_nothing_without_a_proof(self):
        runs = {}
        for name, sha in (("before", self.main), ("after", self.merged), ("wrong", self.head)):
            runs[name] = self.root.parent / name
            runs[name].mkdir()
            (runs[name] / "summary.json").write_text(json.dumps(summary(sha)))
            (runs[name] / "verification.log").write_text(LOG)

        def command(after):
            target = self.root.parent / f"{after}.json"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = proof.main(["compare", "--repo-root", str(self.root), "--head", self.head, "--default-sha", self.main,
                                   "--default-run", str(runs["before"]), "--merged-run", str(runs[after]), "--json", str(target)])
            return code, target.exists()
        self.assertEqual(command("after"), (0, True))
        self.assertEqual(command("wrong"), (2, False))


class Plan(unittest.TestCase):
    ITEM = {"repository": REPO, "kind": "pr", "number": 1, "created_at": ago(20), "labels": [], "files": ["guides/a.py"],
            "files_complete": True, "draft": False, "author": "x", "ai_disclosed": True, "base_ref": "main",
            "default_branch": "main", "reopened_after_steward_close": False, "cycles": 0, "head_sha": HEAD}
    RECORD = {"head_sha": HEAD, "default_sha": "m" * 40, "applies": "clean", "net_change": True}

    def needed(self, item=None, record=None, ready=True):
        item = dict(self.ITEM, **(item or {}))
        rules = copy.deepcopy(policy())
        rules["repositories"][item["repository"]]["proof_ready"] = ready
        contexts = {item["repository"]: {"staleness": {"1": dict(self.RECORD, **(record or {}))}}}
        return proof.plan([{"item": item}], contexts, rules)[0]["needed"]

    def test_every_pull_request_that_merges_cleanly_is_proven(self):
        for change in ({}, {"created_at": ago(1)}, {"files": [".github/workflows/x.yml"]}, {"files": ["LICENSE"]},
                       {"repository": FW}, {"draft": True}, {"files_complete": False}):       # people decide on these, with the result
            with self.subTest(change=change):
                self.assertTrue(self.needed(change))
        for change in ({"base_ref": "dev"},):
            with self.subTest(change=change):
                self.assertFalse(self.needed(change))
        for record in ({"applies": "conflicts"}, {"net_change": False}, {"head_sha": "c" * 40}):
            with self.subTest(record=record):
                self.assertFalse(self.needed(record=record))
        self.assertFalse(self.needed(ready=False))

    def test_an_item_that_was_not_read_is_not_proven(self):
        item = {name: value for name, value in self.ITEM.items() if name != "files"}
        self.assertIn("not fully read", proof.needs_proof(item, self.RECORD, policy())[0])
        self.assertFalse(proof.plan([{"item": self.ITEM}], {}, policy())[0]["needed"])


if __name__ == "__main__":
    unittest.main()
