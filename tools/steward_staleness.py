#!/usr/bin/env python3
"""Staleness analysis of one pull request against today's default branch (deterministic, git only).

Answers, before any model is asked:
  applies   does the head merge cleanly onto the default branch as it is now?
  landed    are its changes already on the default branch? "full" when merging it changes
            nothing (the merged tree equals the default branch tree). This also holds after a
            squash merge, which git patch-id and git cherry cannot see because the squash
            commit has a different patch than each original commit. "partial" and "none" come
            from a per-file comparison; git cherry is reported as supporting evidence only.
  gone      which files it modifies or deletes no longer exist on the default branch, and
            which were renamed or deleted there since the merge base.
  stacked   is it based on a branch other than the default branch (then it is Dependent
            until that branch has landed)?
The result is evidence for the reviewers and a hard input of tools/steward_gate.py: a close
as "already landed" needs landed == "full", a merge needs applies == "clean" with a net change.

  steward_staleness.py --repo-root PATH --head SHA [--default origin/main] [--base origin/BRANCH]
                       [--repository NAME] [--json FILE]

Uses `git merge-tree --write-tree` (git 2.38 or newer). With an older git it merges in a
temporary detached worktree instead; both give the same answer (tests compare them).
Standard library only. Never writes to the repository's branches or its main worktree.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

MERGE_TREE_MIN = (2, 38)
IDENT = {"GIT_AUTHOR_NAME": "steward", "GIT_AUTHOR_EMAIL": "steward@invalid",
         "GIT_COMMITTER_NAME": "steward", "GIT_COMMITTER_EMAIL": "steward@invalid"}


def run(root, *args, env=None):
    """(exit code, stdout) of one git command; never raises on a non-zero exit."""
    full = dict(os.environ, **(env or {}))
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, env=full)
    return done.returncode, done.stdout


def git(root, *args):
    code, out = run(root, *args)
    if code != 0:
        raise RuntimeError(f"git {' '.join(args)} failed with exit code {code}")
    return out


def git_version(root="."):
    match = re.search(r"(\d+)\.(\d+)", git(root, "version"))
    return (int(match.group(1)), int(match.group(2))) if match else (0, 0)


def backend(root="."):
    return "merge-tree" if git_version(root) >= MERGE_TREE_MIN else "worktree"


def tree_of(root, rev):
    return git(root, "rev-parse", f"{rev}^{{tree}}").strip()


def _merge_tree(root, ours, theirs):
    # Exit status: 0 clean, 1 conflicts, anything else is an error (git-merge-tree manual).
    code, out = run(root, "merge-tree", "--write-tree", "--name-only", "--no-messages", ours, theirs)
    lines = out.splitlines()
    if code == 0 and lines:
        return {"result": "clean", "tree": lines[0].strip(), "conflict_paths": []}
    if code == 1 and lines:
        return {"result": "conflicts", "tree": None, "conflict_paths": sorted({l for l in lines[1:] if l.strip()})}
    return {"result": "error", "tree": None, "conflict_paths": [], "detail": f"merge-tree exit code {code}"}


def _merge_worktree(root, ours, theirs):
    with tempfile.TemporaryDirectory(prefix="steward-merge-") as tmp:
        work = Path(tmp) / "w"
        code, _ = run(root, "worktree", "add", "--quiet", "--detach", str(work), ours)
        if code != 0:
            return {"result": "error", "tree": None, "conflict_paths": [], "detail": "worktree add failed"}
        try:
            code, _ = run(work, "merge", "--no-commit", "--no-ff", "--quiet", theirs, env=IDENT)
            if code == 0:
                return {"result": "clean", "tree": git(work, "write-tree").strip(), "conflict_paths": []}
            _, names = run(work, "diff", "--name-only", "--diff-filter=U")
            paths = sorted({n for n in names.splitlines() if n.strip()})
            if not paths:
                return {"result": "error", "tree": None, "conflict_paths": [], "detail": f"merge exit code {code}"}
            return {"result": "conflicts", "tree": None, "conflict_paths": paths}
        finally:
            run(work, "merge", "--abort")
            run(root, "worktree", "remove", "--force", str(work))
            run(root, "worktree", "prune")


def merge_onto(root, ours, theirs, force_worktree=False):
    """Three-way merge of `theirs` into `ours` without touching any branch.
    Returns {"result": "clean" | "conflicts" | "error", "tree", "conflict_paths"}.
    An error is never read as clean and never as a conflict."""
    if not force_worktree and backend(root) == "merge-tree":
        return _merge_tree(root, ours, theirs)
    return _merge_worktree(root, ours, theirs)


def changed_paths(root, base, head):
    """[(status, path)] with real paths; renames are reported as a delete and an add so the
    old and the new path both count for the tier."""
    done = subprocess.run(["git", "-C", str(root), "diff", "--name-status", "-z", "--no-renames", f"{base}..{head}"],
                          capture_output=True, check=True)
    fields = done.stdout.split(b"\0")[:-1]
    return [(fields[i].decode(), fields[i + 1].decode("utf-8", errors="replace")) for i in range(0, len(fields) - 1, 2)]


def exists_at(root, rev, path):
    return run(root, "cat-file", "-e", f"{rev}:{path}")[0] == 0


def blob_at(root, rev, path):
    code, out = run(root, "rev-parse", "--verify", "--quiet", f"{rev}:{path}")
    return out.strip() if code == 0 else None


def renamed_or_deleted_since(root, merge_base, default):
    """{old path: "deleted" | "renamed to <new>"} on the default branch since the merge base."""
    done = subprocess.run(["git", "-C", str(root), "diff", "--name-status", "-z", "-M", "--diff-filter=RD",
                           f"{merge_base}..{default}"], capture_output=True, check=True)
    fields = [f.decode("utf-8", errors="replace") for f in done.stdout.split(b"\0")[:-1]]
    out, i = {}, 0
    while i < len(fields):
        status = fields[i]
        if status.startswith("R") and i + 2 < len(fields):
            out[fields[i + 1]] = f"renamed to {fields[i + 2]}"
            i += 3
        else:
            out[fields[i + 1]] = "deleted"
            i += 2
    return out


def first_parent_before(root, ref, when):
    """The commit that was the tip of `ref` at time `when` (ISO 8601), for the historical replay.
    --first-parent matters: without it git can return a commit that reached the branch only
    later through a merge."""
    return git(root, "rev-list", "-1", "--first-parent", f"--before={when}", ref).strip() or None


def analyse(root, head, default="origin/main", base=None, tier_fn=None, force_worktree=False):
    """The staleness record of one pull request head. `base` is the pull request's base ref
    (default: the default branch). `tier_fn(path)` returns A, B, C or D for one path."""
    base = base or default
    default_sha = git(root, "rev-parse", default).strip()
    head_sha = git(root, "rev-parse", head).strip()
    record = {"head_sha": head_sha, "default_ref": default, "default_sha": default_sha, "base_ref": base,
              "stacked": base != default, "backend": "worktree" if force_worktree else backend(root)}
    code, merge_base = run(root, "merge-base", default_sha, head_sha)
    if code != 0 or not merge_base.strip():
        record.update({"applies": "error", "landed": "unknown", "detail": "no merge base with the default branch"})
        return record
    merge_base = merge_base.strip()
    behind, ahead = git(root, "rev-list", "--left-right", "--count", f"{default_sha}...{head_sha}").split()
    record.update({"merge_base": merge_base, "behind": int(behind), "ahead": int(ahead),
                   "head_in_default": int(ahead) == 0})

    # The pull request's own change: against its base ref, as GitHub's "files changed" does.
    _, own_base = run(root, "merge-base", base, head_sha)
    own_base = own_base.strip() or merge_base
    own = changed_paths(root, own_base, head_sha)
    record["files"] = [path for _, path in own]
    record["base_landed"] = run(root, "merge-base", "--is-ancestor", own_base, default_sha)[0] == 0
    if tier_fn:
        tiers = sorted({tier_fn(path) for _, path in own})
        record["tiers"] = tiers
        record["tier"] = max(tiers, key="ABCD".index) if tiers else "unknown"

    # Against today's default branch.
    against = changed_paths(root, merge_base, head_sha)
    identical = sum(1 for _, path in against if blob_at(root, head_sha, path) == blob_at(root, default_sha, path))
    record["files_against_default"] = len(against)
    record["files_identical_on_default"] = identical
    record["paths_gone_on_default"] = sorted(path for status, path in against
                                             if status in ("M", "D") and not exists_at(root, default_sha, path))
    moved = renamed_or_deleted_since(root, merge_base, default_sha)
    record["renamed_or_deleted_since_base"] = {p: moved[p] for _, p in against if p in moved}
    cherry = [line[0] for line in git(root, "cherry", default_sha, head_sha).splitlines() if line]
    record["commits"] = len(cherry)
    record["commits_patch_equivalent_on_default"] = cherry.count("-")

    if record["head_in_default"]:
        record.update({"applies": "clean", "conflict_paths": [], "net_change": False, "landed": "full"})
        return record
    merged = merge_onto(root, default_sha, head_sha, force_worktree=force_worktree)
    record["applies"] = merged["result"]
    record["conflict_paths"] = merged["conflict_paths"]
    if merged["result"] == "clean":
        record["net_change"] = merged["tree"] != tree_of(root, default_sha)
        record["landed"] = "full" if not record["net_change"] else ("partial" if identical else "none")
    elif merged["result"] == "conflicts":
        record["net_change"] = None
        # A conflict does not prove the content is missing: a squash-merged replacement
        # conflicts with its own source. Only the per-file comparison is reported.
        record["landed"] = "partial" if identical else "none"
    else:
        record["net_change"] = None
        record["landed"] = "unknown"
        record["detail"] = merged.get("detail", "")
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo-root", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--default", default="origin/main")
    parser.add_argument("--base")
    parser.add_argument("--repository", help="repository name; with it the tier of every path is computed from policy")
    parser.add_argument("--json")
    args = parser.parse_args(argv)
    tier_fn = None
    if args.repository:
        import harness_lib as hl
        policy = hl.load_policy(hl.ROOT)
        tier_fn = lambda path: hl.tier_of(path, args.repository, policy)  # noqa: E731
    record = analyse(Path(args.repo_root), args.head, args.default, args.base, tier_fn)
    text = json.dumps(record, indent=2)
    if args.json:
        Path(args.json).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if record.get("applies") != "error" else 2


if __name__ == "__main__":
    sys.exit(main())
