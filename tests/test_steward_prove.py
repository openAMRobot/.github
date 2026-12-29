"""Tests for tools/steward_prove.py: what runs, in which container, and what is believed afterwards."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import harness_lib as hl  # noqa: E402
import steward_proof as proof  # noqa: E402
import steward_prove as prove  # noqa: E402
import steward_shadow as shadow  # noqa: E402
from test_steward_context import commit, git  # noqa: E402

FLOW = yaml.safe_load((ROOT / ".github" / "workflows" / "steward-bedrock.yml").read_text(encoding="utf-8"))
JOBS = FLOW["jobs"]


class Origin(unittest.TestCase):
    """A repository with a pull request, and a runner that stands in for the container."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.origin = self.tmp / "origin"
        self.origin.mkdir()
        git(self.origin, "init", "-q", "-b", "main")
        commit(self.origin, {"a": "a\n", "b": "b\n"})
        git(self.origin, "switch", "-q", "-c", "pr")
        self.head = commit(self.origin, {"a": "a2\n"})
        git(self.origin, "update-ref", "refs/pull/7/head", self.head)
        git(self.origin, "switch", "-q", "main")
        self.main = commit(self.origin, {"b": "b2\n"})
        self.seen = []

    def runner(self, repo, harness, result="PASS", tests=("a", "b")):
        self.seen.append({path.name: path.read_text() for path in repo.iterdir() if path.is_file()})
        run = repo / ".verification" / "run.x"
        run.mkdir(parents=True)
        (run / "summary.json").write_text(json.dumps({
            "schema_version": 1, "result": result, "exit_code": 0 if result == "PASS" else 1, "tests_total": len(tests),
            "tests_skipped": 0, "counts_parsed": True, "head_sha": git(repo, "rev-parse", "HEAD"), "harness_sha": "h" * 40}))
        (run / "test.log").write_text("".join(f"test_{name} (tests.t.T.test_{name}) ... ok\n" for name in tests))

    def merge(self, runner=None, head=None):
        out = self.tmp / "out"
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as err:
            code = prove.main(["merge", "--repository", ".github", "--number", "7", "--head", head or self.head,
                               "--default-sha", self.main, "--out", str(out)], runner or self.runner, str(self.origin))
        path = out / "proof-.github-7.json"
        return code, json.loads(path.read_text()) if path.exists() else None, err.getvalue()


class Merge(Origin):
    def test_both_sides_run_and_the_second_is_the_merge(self):
        code, found, _ = self.merge()
        self.assertEqual(code, 0)
        self.assertEqual(self.seen, [{"a": "a\n", "b": "b2\n"}, {"a": "a2\n", "b": "b2\n"}])
        self.assertEqual((found["repository"], found["number"], found["head_sha"], found["default_sha"]),
                         (".github", 7, self.head, self.main))
        self.assertEqual((found["default"], found["merged"]), ({"result": "PASS", "tests_executed": 2},) * 2)

    def test_a_failure_and_a_lost_test_are_reported(self):
        def runner(repo, harness):
            broken = bool(self.seen)
            self.runner(repo, harness, *(("FAIL", ("a",)) if broken else ()))
        code, found, _ = self.merge(runner)
        self.assertEqual((code, found["merged"]["result"], found["tests_lost"]), (0, "FAIL", ["tests.t.T.test_b"]))

    def test_no_proof_for_a_conflict_or_a_run_without_evidence(self):
        code, found, err = self.merge(lambda repo, harness: None)
        self.assertEqual((code, found), (3, None), err)
        git(self.origin, "switch", "-q", "pr")
        head = commit(self.origin, {"b": "other\n"})
        git(self.origin, "update-ref", "refs/pull/7/head", head)
        code, found, err = self.merge(head=head)
        self.assertEqual((code, found), (3, None))
        self.assertIn("does not apply cleanly", err)

    def test_a_job_that_cannot_work_is_not_no_proof(self):
        self.assertEqual(self.merge(head="0" * 40)[0], 2)

    def test_the_tests_cannot_reach_the_trusted_clone(self):
        def runner(repo, harness):
            self.assertEqual(git(repo, "remote"), "")
            self.assertFalse((repo / ".git" / "objects" / "info" / "alternates").exists())
            self.runner(repo, harness)
        self.assertEqual(self.merge(runner)[0], 0)


class Evidence(Origin):
    def collect(self, spoil):
        def runner(repo, harness):
            self.runner(repo, harness)
            spoil(repo / ".verification" / "run.x")
        code, found, err = self.merge(runner)
        self.assertEqual((code, found), (3, None))
        return err

    def test_a_link_is_never_followed(self):
        secret = self.tmp / "secret"
        secret.write_text("{}")

        def link(run):
            (run / "summary.json").unlink()
            (run / "summary.json").symlink_to(secret)
        self.assertIn("not a regular file", self.collect(link))

        def folder(run):
            target = run.parent.parent / "moved"
            run.rename(target)
            run.symlink_to(target)
        self.assertIn("not a run folder", self.collect(folder))

    def test_a_pipe_does_not_hang_and_a_second_run_is_refused(self):
        def pipe(run):
            (run / "test.log").unlink()
            os.mkfifo(run / "test.log")
        self.assertIn("not a regular file", self.collect(pipe))

        def second(run):
            (run.parent / "run.y").mkdir()
            (run.parent / "run.y" / "summary.json").write_text("{}")
        self.assertIn("exactly one run folder", self.collect(second))
        self.assertIn("exactly one run folder", self.collect(lambda run: (run / "summary.json").unlink()))

    def test_the_folder_of_a_repositorys_own_verify_script_is_not_read(self):
        def runner(repo, harness):
            self.runner(repo, harness)
            (repo / ".verification" / "run.own").mkdir()
        self.assertEqual(self.merge(runner)[0], 0)

    def test_only_one_copy_of_the_repository_is_on_disk_at_a_time(self):
        def runner(repo, harness):
            self.assertEqual([path.name for path in repo.parent.iterdir() if path != repo], ["trusted.bare"])
            self.runner(repo, harness)
        self.assertEqual(self.merge(runner)[0], 0)

    def test_a_huge_log_is_refused(self):
        with mock.patch.object(prove, "MAX_BYTES", 2000):
            self.assertIn("larger", self.collect(lambda run: (run / "test.log").write_text("x" * 2001)))


class Container(unittest.TestCase):
    def test_no_network_no_rights_and_nothing_from_the_environment(self):
        args = prove.command("n", "/r", "/h")
        text = " ".join(args)
        for part in ("--network none", "--cap-drop ALL", "--security-opt no-new-privileges", "/h:/harness:ro", "--rm"):
            self.assertIn(part, text)
        self.assertIn("--read-only --tmpfs /tmp:rw,exec,nosuid,nodev,size=512m --log-driver none", text)
        self.assertEqual(args.count("-v"), 2)
        self.assertFalse({"-e", "--env", "--env-file", "--privileged"} & set(args))
        self.assertNotIn("docker.sock", text)

    def test_a_run_that_hangs_is_stopped(self):
        calls = []

        def run(args, **kwargs):
            calls.append(args[:2])
            if args[1] == "run":
                raise prove.subprocess.TimeoutExpired(args, 1)
        with mock.patch.object(prove.subprocess, "run", run), self.assertRaises(proof.NoProof):
            prove.contained("/r", "/h")
        self.assertEqual(calls, [["docker", "run"], ["docker", "kill"]])


class Ready(Origin):
    def ready(self, **over):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            code = prove.main(["ready", "--repository", ".github", "--out", str(self.tmp / "ready")],
                              lambda repo, harness: self.runner(repo, harness, **over), str(self.origin))
        return code, json.loads(out.getvalue())

    def test_only_a_pass_with_tests_is_ready(self):
        self.assertEqual(self.ready()[0], 0)

    def test_a_failure_is_not_ready(self):
        code, seen = self.ready(result="FAIL")
        self.assertEqual((code, seen["ready"], seen["default_sha"]), (1, False, self.main))

    def test_zero_tests_are_not_ready(self):
        self.assertEqual(self.ready(tests=())[0], 1)

    def test_only_repositories_with_a_proof_job_are_read_twice(self):
        ready = [name for name, cfg in hl.load_policy(ROOT)["repositories"].items() if cfg.get("proof_ready")]
        with contextlib.redirect_stdout(io.StringIO()) as out:
            prove.main(["repositories", "--repos", ".github,openamrobot-docs,no-such"])
        self.assertEqual(out.getvalue(), "repositories=" + ",".join(n for n in ready if n in (".github", "openamrobot-docs")) + "\n")


class Use(unittest.TestCase):
    """The judging job hands the proof to the models and to the gate."""

    def test_a_proof_counts_for_its_own_head_and_default_branch(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "steward-proof-x-7").mkdir()
            (Path(tmp) / "steward-proof-x-7" / "proof-x-7.json").write_text(
                json.dumps({"repository": "x", "number": 7, "head_sha": "h1", "default_sha": "base1"}))
            run = shadow.Run.__new__(shadow.Run)
            run.proofs = shadow.read_proofs(tmp)
        item = {"repository": "x", "number": 7, "kind": "pr", "head_sha": "h1"}
        run.packs = {"x": {"default_sha": "base1"}}
        self.assertEqual(run.proof(item)["head_sha"], "h1")
        self.assertIsNone(run.proof(dict(item, head_sha="h2")))
        self.assertIsNone(run.proof(dict(item, number=8)))
        run.packs["x"]["default_sha"] = "base2"
        self.assertIsNone(run.proof(item))
        self.assertEqual((shadow.read_proofs(None), shadow.read_proofs("/no/such/folder")), ({}, {}))


class Workflow(unittest.TestCase):
    def test_the_job_that_runs_foreign_code_holds_nothing(self):
        job = JOBS["prove"]
        self.assertEqual(job["permissions"], {"contents": "read"})
        self.assertNotIn("environment", job)
        for word in ("secrets.", "github.token", "vars.", "configure-aws", "id-token"):
            self.assertNotIn(word, json.dumps(job))
        checkout = next(step for step in job["steps"] if "actions/checkout" in step.get("uses", ""))
        self.assertIs(checkout["with"]["persist-credentials"], False)

    def test_the_image_is_built_before_the_tests_and_pinned(self):
        runs = [step.get("run", "") for step in JOBS["prove"]["steps"]]
        self.assertLess(next(i for i, r in enumerate(runs) if "docker build" in r),
                        next(i for i, r in enumerate(runs) if "steward_prove.py merge" in r))
        self.assertRegex((ROOT / "rollout" / "proof" / "Dockerfile").read_text(), r"(?m)^FROM \S+@sha256:[0-9a-f]{64}$")

    def test_no_value_is_pasted_into_a_script(self):
        for name in ("choose", "prove"):
            for step in JOBS[name]["steps"]:
                self.assertNotIn("${{", step.get("run", ""), step.get("name"))

    def test_a_skipped_proof_stops_neither_the_review_nor_the_comments(self):
        self.assertEqual(JOBS["run"]["needs"], ["choose", "prove"])
        self.assertIn("!cancelled()", JOBS["run"]["if"])
        # Without a status function GitHub skips a job when any job before it was skipped.
        self.assertIn("!cancelled() && needs.run.result == 'success'", JOBS["publish"]["if"])
        download = next(step for step in JOBS["run"]["steps"] if step.get("id") == "proofs")
        self.assertTrue(download["continue-on-error"])
        review = next(step for step in JOBS["run"]["steps"] if step.get("name") == "First run or pilot")
        self.assertEqual(review["env"]["PROOF_DOWNLOAD_OUTCOME"], "${{ steps.proofs.outcome }}")
        self.assertIn('if [ "$PROOF_DOWNLOAD_OUTCOME" = success ]; then', review["run"])
        self.assertIn('"${proof_args[@]}"', review["run"])

    def test_host_checkout_is_on_a_bounded_filesystem(self):
        step = next(step for step in JOBS["prove"]["steps"] if "steward_prove.py merge" in step.get("run", ""))
        self.assertIn("sudo mount -t tmpfs", step["run"])
        self.assertIn("size=2g,nr_inodes=200000", step["run"])
        self.assertIn('export TMPDIR="$proof_work"', step["run"])
        self.assertIn('sudo umount "$proof_work"', step["run"])


if __name__ == "__main__":
    unittest.main()
