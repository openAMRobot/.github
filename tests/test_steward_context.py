"""Tests for tools/steward_context.py with a fake GitHub and small local git repositories."""
import contextlib
import datetime as dt
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import steward_context as ctx  # noqa: E402
from test_steward_inventory import FakeGitHub, NOW, ORG, PERSON, REPO, ago, setUpModule  # noqa: E402, F401

BASE = f"/repos/{ORG}/{REPO}"


def git(root, *args, days=1):
    when = (NOW - dt.timedelta(days=days)).isoformat()
    env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@invalid", "GIT_COMMITTER_NAME": "t", "GIT_AUTHOR_DATE": when,
           "GIT_COMMITTER_EMAIL": "t@invalid", "GIT_COMMITTER_DATE": when, "PATH": "/usr/bin:/bin:/opt/homebrew/bin",
           "GIT_CONFIG_GLOBAL": "/dev/null"}
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True, env=env).stdout.strip()


def commit(root, files, message="c", days=1):
    for name, text in files.items():
        path = Path(root) / name
        if text is None:
            path.unlink()
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message, days=days)
    return git(root, "rev-parse", "HEAD")


class Local(unittest.TestCase):
    """A repository with one old pull request (number 1) that edits docs/a.md, which main renamed."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.origin = self.tmp / "origin"
        self.origin.mkdir()
        git(self.origin, "init", "-q", "-b", "main")
        text = "".join(f"line {n}\n" for n in range(30))
        commit(self.origin, {"docs/a.md": text, "b.md": "b"}, days=60)
        git(self.origin, "switch", "-q", "-c", "pr")
        self.head = commit(self.origin, {"docs/a.md": text + "more\n"}, days=50)
        git(self.origin, "update-ref", "refs/pull/1/head", self.head)
        git(self.origin, "switch", "-q", "main")
        commit(self.origin, {"docs/a.md": None, "docs/new.md": text}, days=5)
        self.main = commit(self.origin, {"b.md": "bb"}, days=4)
        self.fake = FakeGitHub()
        self.fake.routes.update({
            BASE: {"default_branch": "main"}, f"{BASE}/pulls": [], f"{BASE}/issues": [], f"{BASE}/actions/runs": [],
            f"{BASE}/actions/workflows": {"workflows": [{"id": 7, "name": "CI", "state": "active"}]}})
        self.item = {"repository": REPO, "kind": "pr", "number": 1, "head_sha": self.head, "base_ref": "main",
                     "default_branch": "main", "files": ["docs/a.md"]}

    def pack(self, items=None):
        return ctx.context(self.fake.client(), ORG, REPO, items or [self.item], self.tmp / "clone.bare", NOW,
                           url=str(self.origin))


class Pack(Local):
    def test_a_whole_pack(self):
        pack = self.pack()
        self.assertEqual((pack["errors"], pack["complete"]), ([], True))
        self.assertEqual(pack["default_sha"], self.main)
        record = pack["staleness"]["1"]
        self.assertEqual(record["renamed_or_deleted_since_base"], {"docs/a.md": "renamed to docs/new.md"})
        self.assertEqual(record["default_sha"], self.main)
        self.assertTrue(all(method == "GET" for method, _ in self.fake.sent))

    def test_the_clone_is_bare_and_follows_the_default_branch(self):
        self.pack()
        self.assertFalse((self.tmp / "clone.bare" / "docs").exists())
        newer = commit(self.origin, {"c.md": "c"})
        self.assertEqual(self.pack()["default_sha"], newer)

    def test_changes_are_counted_in_the_last_30_days_only(self):
        self.assertEqual([entry["path"] for entry in self.pack()["most_changed_paths"]], ["b.md", "docs/a.md", "docs/new.md"])
        commit(self.origin, {"b.md": "bbb"})
        self.assertEqual(self.pack()["most_changed_paths"][0], {"path": "b.md", "changes": 2})

    def test_an_unknown_head_is_an_error_record_not_a_clean_one(self):
        for change in ({"head_sha": "f" * 40}, {"default_branch": "gone"}):
            with self.subTest(change=change):
                self.assertEqual(self.pack([dict(self.item, **change)])["staleness"]["1"]["applies"], "error")

    def test_a_part_that_fails_is_left_out_and_the_rest_stays(self):
        self.fake.routes[f"{BASE}/pulls"] = 500
        pack = self.pack()
        self.assertNotIn("merged_last_30_days", pack)
        self.assertIn("staleness", pack)
        self.assertFalse(pack["complete"])
        self.assertIn("merged_last_30_days", pack["errors"][0])

    def test_a_clone_that_fails_leaves_the_git_parts_out(self):
        pack = ctx.context(self.fake.client(), ORG, REPO, [self.item], self.tmp / "x.bare", NOW, url=str(self.tmp / "none"))
        self.assertFalse({"default_sha", "staleness", "most_changed_paths"} & set(pack))
        self.assertIn("register", pack)

    def test_open_items_that_share_a_path(self):
        commit(self.origin, {"LICENSE": "x"})      # a bare word in a text is not a path
        self.fake.add_issue(5, body="See docs/new.md and b.md, not the LICENSE.")
        self.fake.add_issue(6, body="`docs/new.md` is wrong, LICENSE too")
        git(self.origin, "update-ref", "refs/pull/2/head", self.head)
        pack = self.pack([self.item, dict(self.item, number=2, files=["b.md"])])
        self.assertEqual(pack["open_items_per_path"], {"b.md": {"pull_requests": [2], "issues": [5]},
                                                       "docs/new.md": {"pull_requests": [], "issues": [5, 6]}})

    def test_the_register_names_the_revision_gap(self):
        pack = self.pack()
        self.assertTrue(pack["register"])
        gap = pack["register_behind_documents"]
        self.assertEqual(gap["behind"], gap["register"] != gap["documents"])

    def test_the_command_writes_one_visible_file_per_repository(self):
        inventory = self.tmp / "inventory.json"
        inventory.write_text(json.dumps({"entries": [{"item": dict(self.item, repository=".github")}]}))
        with contextlib.redirect_stdout(io.StringIO()):      # nothing can be read: no route for .github
            original, ctx.git_fetch = ctx.git_fetch, lambda *a: (_ for _ in ()).throw(RuntimeError("no network"))
            try:
                code = ctx.main(["--inventory", str(inventory), "--clones", str(self.tmp), "--out", str(self.tmp / "o")],
                                gh=self.fake.client(), now=NOW)
            finally:
                ctx.git_fetch = original
        self.assertEqual((code, [p.name for p in (self.tmp / "o").iterdir()]), (1, ["context-.github.json"]))


class Merged(unittest.TestCase):
    def closed(self, number, merged, updated, base="main", user=PERSON):
        return {"number": number, "merged_at": merged, "updated_at": updated, "user": user, "base": {"ref": base}}

    def test_merges_of_30_days_into_the_default_branch_by_top_level_path(self):
        fake = FakeGitHub()
        fake.routes[f"{BASE}/pulls"] = [
            self.closed(1, ago(2), ago(1)), self.closed(2, ago(29), ago(3)), self.closed(3, ago(31), ago(4)),
            self.closed(4, None, ago(5)), self.closed(5, ago(6), ago(6), base="dev")]
        fake.routes[f"{BASE}/pulls/1/files"] = [{"filename": "docs/a.md"}, {"filename": "docs/b.md"}]
        fake.routes[f"{BASE}/pulls/2/files"] = [{"filename": "x.md", "previous_filename": "docs/x.md"}]
        got = ctx.merged_per_path(fake.client(), BASE, NOW - dt.timedelta(days=30), "main")
        self.assertEqual(got, {"docs/": {"pull_requests": [1, 2], "authors": ["someone"]},
                               "x.md": {"pull_requests": [2], "authors": ["someone"]}})

    def test_it_reads_further_pages_until_the_window_ends(self):
        fake = FakeGitHub()
        fake.routes[f"{BASE}/pulls"] = ([self.closed(n, ago(1), ago(1)) for n in range(150)]
                                        + [self.closed(900 + n, ago(40), ago(40)) for n in range(200)])
        self.assertEqual(len(ctx.merged_pulls(fake.client(), BASE, NOW - dt.timedelta(days=30))), 150)
        self.assertEqual(len(fake.sent), 2)


class DefaultBranchCi(unittest.TestCase):
    def ci(self, *runs):
        fake = FakeGitHub()
        fake.routes[f"{BASE}/actions/workflows"] = {"workflows": [
            {"id": 1, "name": "CI", "state": "active"}, {"id": 2, "name": "Old", "state": "disabled_manually"}]}
        fake.routes[f"{BASE}/actions/runs"] = [
            {"workflow_id": w, "event": event, "conclusion": c, "created_at": ago(d), "head_sha": "x", "html_url": "u"}
            for w, event, c, d in runs]
        return ctx.default_branch_ci(fake.client(), BASE, "main")

    def test_the_newest_run_of_each_active_workflow_decides(self):
        self.assertIs(self.ci((1, "push", "failure", 1), (1, "push", "success", 2))["red"], True)
        self.assertIs(self.ci((1, "push", "failure", 2), (1, "push", "success", 1))["red"], False)
        self.assertIs(self.ci((1, "push", "timed_out", 1))["red"], True)
        self.assertIs(self.ci((1, "push", "success", 2), (2, "push", "failure", 1))["red"], False)

    def test_a_fork_branch_called_main_does_not_count(self):
        self.assertIs(self.ci((1, "pull_request", "failure", 1), (1, "push", "success", 2))["red"], False)

    def test_no_run_is_unknown_not_green(self):
        self.assertIsNone(self.ci()["red"])


if __name__ == "__main__":
    unittest.main()
