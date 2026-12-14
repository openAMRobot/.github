#!/usr/bin/env python3
"""The steward's context pack: what happened around the open items of one repository, so that a
reviewer judges an old pull request against today's repository. Deterministic; GET requests and
git only, nothing is written to GitHub and no code of the repository is run.

  steward_context.py --inventory DIR/inventory.json --clones DIR --out DIR [--repos a,b]

Writes OUT/context-<repository>.json with:
  staleness              per open pull request the record of tools/steward_staleness.py
  merged_last_30_days    merged pull requests per top-level path, with their authors
  most_changed_paths     the 20 paths changed most often on the default branch in 30 days
  default_branch_ci      the newest finished run of every active workflow; red when one failed
  open_items_per_path    open pull requests that change a path, open issues that name it
  register               entries of decisions.yaml that apply to the repository
  register_behind_documents   decisions.yaml and harness/baseline.yaml name different revisions
A part that could not be read is left out, with the reason in "errors" and "complete" false.
Clones are bare: no file is checked out, so no hook, filter or script of a pull request runs.
"""
import argparse
import collections
import concurrent.futures
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_decisions  # noqa: E402
import harness_lib as hl  # noqa: E402
import harness_select  # noqa: E402
import steward_gate as gate  # noqa: E402
import steward_inventory as inv  # noqa: E402
import steward_record  # noqa: E402
import steward_staleness as staleness  # noqa: E402

DAYS = 30
HOT_PATHS = 20
MAX_PAGES = 20
FAILED_RUN = {"failure", "timed_out", "startup_failure"}
WORD = re.compile(r"[\w.\-/]+")


def git_fetch(clone, url, numbers):
    """Bring the bare clone up to date: every branch, and the head of each open pull request.
    Public repositories are read without credentials, so a stored login is never used."""
    clone = Path(clone)
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1")

    def git(*args):
        done = subprocess.run(["git", "-c", "credential.helper=", "-C", str(clone), *args],
                              capture_output=True, text=True, env=env)
        if done.returncode:
            raise RuntimeError(f"git {args[0]}: {done.stderr.strip()[-200:]}")

    if not (clone / "HEAD").exists():
        clone.mkdir(parents=True, exist_ok=True)
        git("init", "--quiet", "--bare")
    git("fetch", "--quiet", "--prune", "--no-tags", url, "+refs/heads/*:refs/remotes/origin/*")
    heads = [f"+refs/pull/{number}/head:refs/steward/pr/{number}" for number in numbers]
    for start in range(0, len(heads), 50):
        git("fetch", "--quiet", "--no-tags", url, *heads[start:start + 50])


def merged_rows(gh, base, since):
    """GitHub's own entries of the pull requests merged after `since`, newest update first. The
    list is sorted by the last update, and a pull request is never merged after its last update."""
    out = []
    for page in range(1, MAX_PAGES + 1):
        rows = gh.get(f"{base}/pulls?state=closed&sort=updated&direction=desc&per_page=100&page={page}")
        for row in rows:
            if row.get("merged_at") and gate.parse_time(row["merged_at"]) >= since:
                out.append(row)
        if len(rows) < 100 or gate.parse_time(rows[-1]["updated_at"]) < since:
            return out
    raise RuntimeError(f"more than {MAX_PAGES} pages of closed pull requests")


def merged_pulls(gh, base, since):
    """Pull requests merged after `since`: [{"number", "author", "base_ref", "merged_at"}]."""
    return [{"number": row["number"], "author": (row.get("user") or {}).get("login") or "ghost",
             "base_ref": row["base"]["ref"], "merged_at": row["merged_at"]} for row in merged_rows(gh, base, since)]


def top_level(path):
    return path.split("/", 1)[0] + "/" if "/" in path else path


def merged_per_path(gh, base, since, branch):
    """{top-level path: {"pull_requests", "authors"}} of the merges into the default branch."""
    pulls = [pull for pull in merged_pulls(gh, base, since) if pull["base_ref"] == branch]

    def paths(pull):
        rows = gh.every(f"{base}/pulls/{pull['number']}/files?per_page=100", limit=inv.MAX_FILES)
        return {top_level(name) for row in rows for name in (row["filename"], row.get("previous_filename")) if name}

    groups = collections.defaultdict(lambda: {"pull_requests": [], "authors": set()})
    with concurrent.futures.ThreadPoolExecutor(inv.WORKERS) as pool:
        for pull, names in zip(pulls, pool.map(paths, pulls)):
            for name in names:
                groups[name]["pull_requests"].append(pull["number"])
                groups[name]["authors"].add(pull["author"])
    return {name: {"pull_requests": sorted(group["pull_requests"]), "authors": sorted(group["authors"])}
            for name, group in sorted(groups.items())}


def most_changed(clone, default, since):
    """The paths changed most often, one count per landed change (first parent of the branch)."""
    text = staleness.git(clone, "log", "--first-parent", "-m", "--no-renames", f"--since={since.isoformat()}", "--name-only",
                         "-z", "--format=", default)
    counts = collections.Counter(name.strip("\n") for name in text.split("\0") if name.strip())
    return [{"path": path, "changes": count}
            for path, count in sorted(counts.items(), key=lambda entry: (-entry[1], entry[0]))[:HOT_PATHS]]


def default_branch_ci(gh, base, branch):
    """The newest finished run of every active workflow on the default branch. Runs of pull
    requests are left out: a fork may also call its branch main. Red is null without any run."""
    active = {row["id"]: row["name"] for row in gh.get(f"{base}/actions/workflows?per_page=100")["workflows"]
              if row["state"] == "active"}
    newest = {}
    for run in gh.paged(f"{base}/actions/runs?branch={branch}&status=completed&per_page=100", limit=500):
        if run["workflow_id"] not in active or run["event"].startswith("pull_request"):
            continue
        known = newest.get(run["workflow_id"])
        if known is None or gate.parse_time(run["created_at"]) > gate.parse_time(known["created_at"]):
            newest[run["workflow_id"]] = run
    runs = [{"workflow": active[key], "conclusion": run["conclusion"], "head_sha": run["head_sha"],
             "created_at": run["created_at"], "url": run["html_url"]} for key, run in newest.items()]
    return {"red": any(run["conclusion"] in FAILED_RUN for run in runs) if runs else None,
            "workflows": sorted(runs, key=lambda run: (run["workflow"], run["created_at"]))}


def paths_named(text, known):
    """Paths of the repository that a text names. A bare word such as "docs" does not count."""
    words = {word.strip("./") for word in WORD.findall(text or "")} | {word.rstrip(".") for word in WORD.findall(text or "")}
    return {word for word in words if word in known and ("/" in word or "." in word)}


def open_items_per_path(gh, base, clone, default, items):
    """{path: {"pull_requests", "issues"}} for paths that more than one open item touches."""
    known = {name for name in staleness.git(clone, "ls-tree", "-r", "--name-only", "-z", default).split("\0") if name}
    out = collections.defaultdict(lambda: {"pull_requests": [], "issues": []})
    for item in items:
        for path in (item.get("files") or []) if item["kind"] == "pr" else []:
            out[path]["pull_requests"].append(item["number"])
    for row in gh.every(f"{base}/issues?state=open&per_page=100"):
        if "pull_request" not in row:
            for path in paths_named(f"{row['title']}\n{row.get('body') or ''}", known):
                out[path]["issues"].append(row["number"])
    return {path: {kind: sorted(numbers) for kind, numbers in entry.items()} for path, entry in sorted(out.items())
            if len(entry["pull_requests"]) + len(entry["issues"]) > 1}


def register_entries(root, repo):
    entries = check_decisions.load_decisions(Path(root) / "decisions.yaml")
    return [{"id": entry["id"], "status": entry["status"], "title": entry["title"],
             "decision": check_decisions.short_decision(entry), "files": entry["applies_to"].get("files", [])}
            for entry in entries if check_decisions.repository_matches(entry, repo)]


def staleness_records(clone, items):
    """{number: record}; a pull request that could not be analysed has {"applies": "error"}."""
    out = {}
    for item in items:
        if item["kind"] != "pr" or not item.get("head_sha"):
            continue
        try:
            out[str(item["number"])] = staleness.analyse(clone, item["head_sha"], f"origin/{item['default_branch']}",
                                                         f"origin/{item['base_ref']}")
        except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as exc:
            out[str(item["number"])] = {"applies": "error", "landed": "unknown", "detail": str(exc)[:200]}
    return out


def context(gh, org, repo, items, clone, now, root=hl.ROOT, url=None):
    base, since, errors = f"/repos/{org}/{repo}", now - dt.timedelta(days=DAYS), []
    out = {"repository": repo, "read_at": steward_record.stamp(now)}

    def part(name, read):
        value = inv.attempt(errors, name, read)
        if value is not None:
            out[name] = value

    part("default_branch", lambda: gh.get(base)["default_branch"])
    branch = out.get("default_branch")
    numbers = [item["number"] for item in items if item["kind"] == "pr"]
    cloned = inv.attempt(errors, "clone", lambda: git_fetch(clone, url or f"https://github.com/{org}/{repo}.git", numbers)
                         or True)
    if branch and cloned:
        default = f"origin/{branch}"
        part("default_sha", lambda: staleness.git(clone, "rev-parse", default).strip())
        part("staleness", lambda: staleness_records(clone, items))
        part("most_changed_paths", lambda: most_changed(clone, default, since))
        part("open_items_per_path", lambda: open_items_per_path(gh, base, clone, default, items))
    if branch:
        part("merged_last_30_days", lambda: merged_per_path(gh, base, since, branch))
        part("default_branch_ci", lambda: default_branch_ci(gh, base, branch))
    part("register", lambda: register_entries(root, repo))

    def drift():
        behind, in_force, documents, _ = harness_select.register_drift(Path(root))
        return {"behind": behind, "register": in_force, "documents": documents}
    part("register_behind_documents", drift)
    out.update(errors=errors, complete=not errors)
    return out


def main(argv=None, gh=None, now=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--inventory", required=True)
    parser.add_argument("--clones", required=True, help="directory of bare clones, kept between runs")
    parser.add_argument("--out", required=True)
    parser.add_argument("--org", default=inv.ORG)
    parser.add_argument("--repos", default="", help="comma-separated; default: every repository of the inventory")
    parser.add_argument("--root", default=str(hl.ROOT))
    args = parser.parse_args(argv)
    now, gh = now or dt.datetime.now(dt.timezone.utc), gh or inv.ReadOnly()
    items = collections.defaultdict(list)
    for entry in json.loads(Path(args.inventory).read_text(encoding="utf-8"))["entries"]:
        items[entry["item"]["repository"]].append(entry["item"])
    names = [name.strip() for name in args.repos.split(",") if name.strip()] or sorted(items)
    Path(args.out).mkdir(parents=True, exist_ok=True)
    incomplete = {}
    for repo in names:
        pack = context(gh, args.org, repo, items[repo], Path(args.clones) / f"{repo}.bare", now, args.root)
        (Path(args.out) / f"context-{repo}.json").write_text(json.dumps(pack, indent=2) + "\n", encoding="utf-8")
        if not pack["complete"]:
            incomplete[repo] = pack["errors"]
    print(json.dumps({"repositories": len(names), "incomplete": incomplete, "reads": getattr(gh, "reads", None)}, indent=2))
    return 1 if incomplete else 0


if __name__ == "__main__":
    sys.exit(main())
