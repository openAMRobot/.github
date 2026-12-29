"""Tests for tools/steward_staleness.py: does an old pull request still apply to today's default
branch, has it already landed (also after a squash merge), and which of its files are gone.
Every case builds a small real git repository; nothing is mocked."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import harness_lib as hl  # noqa: E402
import steward_staleness as st  # noqa: E402

ENV = dict(os.environ, GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.com",
           GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.com")


class Repo:
    def __init__(self):
        self.root = Path(tempfile.mkdtemp(prefix="steward-test-"))
        self.git("init", "-q", "-b", "main")
        self.write("README.md", "robot\n")
        self.write("src/a.py", "a = 1\nb = 2\nc = 3\n")
        self.write("src/b.py", "x = 1\n")
        self.commit("base")

    def git(self, *args, date=None):
        env = dict(ENV, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date) if date else ENV
        return subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True, text=True,
                              env=env).stdout.strip()

    def write(self, path, text):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def commit(self, message, date=None):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message, date=date)
        return self.git("rev-parse", "HEAD")

    def branch(self, name, start="main"):
        self.git("switch", "-q", "-c", name, start)

    def main(self):
        self.git("switch", "-q", "main")


class Applies(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()

    def analyse(self, head, **kwargs):
        return st.analyse(self.repo.root, head, default="main", **kwargs)

    def test_clean_change_applies_and_is_not_landed(self):
        self.repo.branch("pr")
        self.repo.write("src/b.py", "x = 2\n")
        head = self.repo.commit("change b")
        self.repo.main()
        self.repo.write("README.md", "robot 2\n")
        self.repo.commit("main moves")
        record = self.analyse(head)
        self.assertEqual(record["applies"], "clean")
        self.assertTrue(record["net_change"])
        self.assertEqual(record["landed"], "none")
        self.assertEqual((record["behind"], record["ahead"]), (1, 1))
        self.assertEqual(record["files"], ["src/b.py"])

    def test_conflict_is_reported_with_its_path_and_never_as_clean(self):
        self.repo.branch("pr")
        self.repo.write("src/a.py", "a = 10\nb = 2\nc = 3\n")
        head = self.repo.commit("pr edits a")
        self.repo.main()
        self.repo.write("src/a.py", "a = 99\nb = 2\nc = 3\n")
        self.repo.commit("main edits the same line")
        record = self.analyse(head)
        self.assertEqual(record["applies"], "conflicts")
        self.assertEqual(record["conflict_paths"], ["src/a.py"])
        self.assertIsNone(record["net_change"])
        self.assertNotEqual(record["landed"], "full")

    def test_head_already_in_default_branch_is_landed(self):
        self.repo.branch("pr")
        self.repo.write("src/b.py", "x = 2\n")
        head = self.repo.commit("change b")
        self.repo.main()
        self.repo.git("merge", "-q", "--no-ff", "pr", "-m", "merge pr")
        record = self.analyse(head)
        self.assertTrue(record["head_in_default"])
        self.assertEqual(record["landed"], "full")
        self.assertFalse(record["net_change"])


class Landed(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.repo.branch("pr")
        self.repo.write("src/b.py", "x = 2\n")
        self.repo.commit("step 1")
        self.repo.write("src/c.py", "new = True\n")
        self.head = self.repo.commit("step 2")
        self.repo.main()

    def test_squash_merge_is_landed_although_no_commit_is_patch_equivalent(self):
        # A squash merge puts both changes on main as one commit with a different patch.
        self.repo.git("merge", "-q", "--squash", "pr")
        self.repo.commit("squash of the pr (#1)")
        self.repo.write("README.md", "later work\n")
        self.repo.commit("later work on main")
        record = st.analyse(self.repo.root, self.head, default="main")
        self.assertEqual(record["commits_patch_equivalent_on_default"], 0)   # what patch-id and cherry see
        self.assertEqual(record["applies"], "clean")
        self.assertFalse(record["net_change"])
        self.assertEqual(record["landed"], "full")                           # what the merged tree shows

    def test_partial_landing_keeps_a_net_change(self):
        self.repo.write("src/b.py", "x = 2\n")          # only the first of the two files reaches main
        self.repo.commit("someone lands half of it")
        record = st.analyse(self.repo.root, self.head, default="main")
        self.assertEqual(record["applies"], "clean")
        self.assertTrue(record["net_change"])
        self.assertEqual(record["landed"], "partial")
        self.assertEqual(record["files_identical_on_default"], 1)
        self.assertEqual(record["files_against_default"], 2)


class GoneAndStacked(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()

    def test_file_deleted_on_default_branch_is_reported_as_gone(self):
        self.repo.branch("pr")
        self.repo.write("src/b.py", "x = 2\n")
        head = self.repo.commit("edit b")
        self.repo.main()
        self.repo.git("rm", "-q", "src/b.py")
        self.repo.commit("b removed on purpose")
        record = st.analyse(self.repo.root, head, default="main")
        self.assertEqual(record["paths_gone_on_default"], ["src/b.py"])
        self.assertEqual(record["renamed_or_deleted_since_base"], {"src/b.py": "deleted"})
        self.assertEqual(record["applies"], "conflicts")       # modify/delete: the PR would restore removed code

    def test_file_renamed_on_default_branch_is_reported_with_its_new_name(self):
        self.repo.branch("pr")
        self.repo.write("src/a.py", "a = 1\nb = 2\nc = 3\nd = 4\n")
        head = self.repo.commit("extend a")
        self.repo.main()
        self.repo.git("mv", "src/a.py", "src/alpha.py")
        self.repo.commit("rename a")
        record = st.analyse(self.repo.root, head, default="main")
        self.assertEqual(record["renamed_or_deleted_since_base"], {"src/a.py": "renamed to src/alpha.py"})
        self.assertEqual(record["paths_gone_on_default"], ["src/a.py"])

    def test_stacked_pull_request_counts_only_its_own_files_and_is_marked(self):
        self.repo.branch("parent")
        self.repo.write(".github/workflows/ci.yml", "on: push\n")
        self.repo.commit("parent adds a workflow")
        self.repo.branch("child", "parent")
        self.repo.write("docs/guide.md", "text\n")
        head = self.repo.commit("child adds a doc")
        self.repo.main()
        policy = hl.load_policy(ROOT)
        tier = lambda path: hl.tier_of(path, "openamrobot-docs", policy)  # noqa: E731
        record = st.analyse(self.repo.root, head, default="main", base="parent", tier_fn=tier)
        self.assertTrue(record["stacked"])
        self.assertFalse(record["base_landed"])
        self.assertEqual(record["files"], ["docs/guide.md"])
        self.assertEqual(record["tier"], "A")
        # Against the default branch the same head also carries the parent's workflow file.
        self.assertEqual(st.analyse(self.repo.root, head, default="main", tier_fn=tier)["tier"], "D")


class Backends(unittest.TestCase):
    def test_worktree_fallback_gives_the_same_answer_and_leaves_no_trace(self):
        repo = Repo()
        repo.branch("clean")
        repo.write("src/b.py", "x = 2\n")
        clean = repo.commit("clean change")
        repo.branch("conflict", "main")
        repo.write("src/a.py", "a = 10\nb = 2\nc = 3\n")
        conflict = repo.commit("conflicting change")
        repo.main()
        repo.write("src/a.py", "a = 99\nb = 2\nc = 3\n")
        repo.commit("main edits a")
        before = repo.git("status", "--porcelain"), repo.git("rev-parse", "HEAD"), repo.git("worktree", "list")
        for head, expected in ((clean, "clean"), (conflict, "conflicts")):
            forced = st.merge_onto(repo.root, "main", head, force_worktree=True)
            auto = st.merge_onto(repo.root, "main", head)
            self.assertEqual(forced["result"], expected)
            self.assertEqual(auto["result"], expected)
            self.assertEqual(forced["tree"], auto["tree"])
            self.assertEqual(forced["conflict_paths"], auto["conflict_paths"])
        after = repo.git("status", "--porcelain"), repo.git("rev-parse", "HEAD"), repo.git("worktree", "list")
        self.assertEqual(before, after)

    def test_backend_follows_the_git_version(self):
        expected = "merge-tree" if st.git_version(ROOT) >= st.MERGE_TREE_MIN else "worktree"
        self.assertEqual(st.backend(ROOT), expected)

    def test_unknown_revision_is_an_error_not_a_verdict(self):
        repo = Repo()
        for forced in (True, False):
            result = st.merge_onto(repo.root, "main", "0" * 40, force_worktree=forced)
            self.assertEqual(result["result"], "error")


class ReplaySnapshot(unittest.TestCase):
    def test_first_parent_before_ignores_a_side_branch_that_landed_later(self):
        repo = Repo()
        first = repo.git("rev-parse", "HEAD")
        repo.branch("side")
        repo.write("src/side.py", "s = 1\n")
        side = repo.commit("side work", date="2026-11-10T12:00:00+00:00")
        repo.main()
        repo.write("README.md", "main work\n")
        on_main = repo.commit("main work", date="2026-11-05T12:00:00+00:00")
        repo.git("merge", "-q", "--no-ff", "side", "-m", "merge side", date="2026-11-20T12:00:00+00:00")
        # On 12 Nov the side commit existed, but main's tip was still the 5 Nov commit.
        self.assertEqual(st.first_parent_before(repo.root, "main", "2026-11-12T00:00:00+00:00"), on_main)
        self.assertNotEqual(st.first_parent_before(repo.root, "main", "2026-11-12T00:00:00+00:00"), side)
        self.assertNotEqual(first, on_main)


if __name__ == "__main__":
    unittest.main()
