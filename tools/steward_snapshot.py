#!/usr/bin/env python3
"""The frozen evidence of one item: what the three models read, and nothing else.

Built from the inventory record, the context pack, a bare clone and GET requests. No code of a
pull request is run; changed files are only read as text. All three models judge this one
snapshot, and steward_verdict.check_snapshot accepts only quotes that occur in its `corpus`.

Only a public repository is read into a snapshot (policy steward.models.payload). An item that
changed since the inventory raises Changed: a decision must not mix two states of an item.
What is cut says so in the text, and what is not known says why.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_decisions  # noqa: E402
import harness_lib as hl  # noqa: E402
import steward_context as ctx  # noqa: E402
import steward_gate as gate  # noqa: E402
import steward_inventory as inv  # noqa: E402
import steward_review  # noqa: E402
import steward_staleness as staleness  # noqa: E402

MAX_DIFF = 300_000
MAX_COMMENT = 4_000
MAX_THREAD = 60
MAX_FILE = 20_000
MAX_NAMED_FILES = 5
MAX_LIST = 40
MIN_LINE = 12             # shorter lines ("}", "else:") come and go without a meaning
CONTEXT_PARTS = ("default_sha", "merged_last_30_days", "most_changed_paths", "default_branch_ci", "register",
                 "register_behind_documents", "errors")


class Changed(Exception):
    """The item is not in the state the inventory recorded."""


def git_text(clone, *args):
    """Output of a git command as text; bytes that are not UTF-8 are replaced, not an error."""
    done = subprocess.run(["git", "-C", str(clone), *args], capture_output=True)
    if done.returncode:
        raise RuntimeError(f"git {args[0]} failed with exit code {done.returncode}")
    return done.stdout.decode("utf-8", errors="replace")


def cut(text, limit, what):
    text = text or ""
    return text if len(text) <= limit else f"{text[:limit]}\n[CUT: {what} has {len(text)} characters, {limit} are shown]"


def first(entries, what):
    entries = list(entries)
    return entries if len(entries) <= MAX_LIST else entries[:MAX_LIST] + [f"[CUT: {len(entries)} {what} in all]"]


def own_base(clone, item):
    """The commit the pull request's own change starts from, as GitHub's "files changed" shows it."""
    return staleness.git(clone, "merge-base", f"origin/{item['base_ref']}", item["head_sha"]).strip()


def added_and_removed(diff):
    """({path: added lines}, {path: removed lines}) of a unified diff, short lines left out."""
    added, removed = {}, {}
    for path, sign, text in inv.steward_keywords.changed_lines(diff):
        if len(text.strip()) >= MIN_LINE:
            (added if sign == "+" else removed).setdefault(path, set()).add(text.strip())
    return added, removed


def direction(clone, merge_base, default_sha, files, diff):
    """Does it fight newer work? Later commits on its files, files the default branch deleted
    since, and lines it adds that the default branch removed since and does not have today."""
    span, paths = f"{merge_base}..{default_sha}", [f":(literal){path}" for path in files]
    if not paths:
        return {"later_commits_on_files": [], "deleted_on_default": [], "readded_removed_lines": []}
    log = ("log", "--first-parent", "--format=%h %ad %s", "--date=short")
    later = git_text(clone, *log, span, "--", *paths).splitlines()
    gone = [path for path, fate in staleness.renamed_or_deleted_since(clone, merge_base, default_sha).items()
            if path in files and fate == "deleted"]
    removals = git_text(clone, "diff", "--no-ext-diff", "--no-textconv", "--no-renames", "-U0", span, "--", *paths)
    removed, again = added_and_removed(removals)[1], []
    for path, lines in added_and_removed(diff)[0].items():
        again += [f"{path}: {line}" for line in sorted(lines & removed.get(path, set()))]
    return {"later_commits_on_files": first(later, "commits"), "deleted_on_default": first(gone, "files"),
            "readded_removed_lines": first(again, "lines")}


def plain_path(path):
    """False for a path that could leave the folder it is written to."""
    return not path.startswith("/") and not {"", ".", "..", ".git"} & set(path.split("/")) and "\0" not in path


def register_findings(clone, rev, files, repo, root):
    """Phrases in the changed files that contradict the register, as the register check finds them."""
    entries = check_decisions.load_decisions(Path(root) / "decisions.yaml")
    with tempfile.TemporaryDirectory(prefix="steward-head-") as tmp:
        written = []
        for path in files:
            if plain_path(path) and staleness.exists_at(clone, rev, path):
                target = Path(tmp) / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(git_text(clone, "show", f"{rev}:{path}"), encoding="utf-8")
                written.append(path)
        found, _ = check_decisions.scan(tmp, entries, repo, only=written)
    return [f"{hit['id']}: {hit['file']}:{hit['line']} says {hit['found']}; decided: {hit['decided']}" for hit in found]


def named_entries(register, text):
    """Register entries whose ID the text mentions. The file lists of the register are no help:
    most entries apply to nearly every file, so they would name the whole register."""
    return [entry["id"] for entry in register or []
            if re.search(rf"(?<![\w-]){re.escape(entry['id'])}(?![\w-])", text or "")]


def thread(gh, base, item):
    """The conversation, oldest first; of a long one the newest comments."""
    number, rows = item["number"], []
    for comment in gh.every(f"{base}/issues/{number}/comments?per_page=100"):
        rows.append((comment["created_at"], "comment", comment))
    if item["kind"] == "pr":
        for review in gh.every(f"{base}/pulls/{number}/reviews?per_page=100"):
            if review.get("submitted_at") and (review.get("body") or review["state"] != "COMMENTED"):
                rows.append((review["submitted_at"], f"review {review['state'].lower()}", review))
        for line in gh.every(f"{base}/pulls/{number}/comments?per_page=100"):
            rows.append((line["created_at"], f"comment on {line['path']}", line))
    rows.sort(key=lambda row: row[0])
    out = [{"author": (entry.get("user") or {}).get("login") or "ghost", "author_is_bot": not inv.is_person(entry.get("user")),
            "kind": kind, "created_at": at, "body": cut(entry.get("body"), MAX_COMMENT, "this comment")}
           for at, kind, entry in rows]
    return out if len(out) <= MAX_THREAD else [f"[CUT: {len(out) - MAX_THREAD} older comments]"] + out[-MAX_THREAD:]


def checks(gh, base, sha):
    """{name: state} of every check run and commit status on a commit, in the words the gate
    uses: success, pending or failure. GitHub accepts neutral and skipped runs as passed."""
    out, page, read = {}, 1, 0
    while True:
        answer = gh.get(f"{base}/commits/{sha}/check-runs?per_page=100&page={page}")
        for run in answer["check_runs"]:
            state = "pending" if run["status"] != "completed" else (
                "success" if run["conclusion"] in ("success", "neutral", "skipped") else "failure")
            out[run["name"]] = max(state, out.get(run["name"], state), key=("success", "pending", "failure").index)
        read, page = read + len(answer["check_runs"]), page + 1
        if read >= answer["total_count"]:
            break
        if not answer["check_runs"]:
            raise RuntimeError("the list of check runs is shorter than its count")
    for row in gh.every(f"{base}/commits/{sha}/statuses?per_page=100"):       # newest first
        out.setdefault(row["context"], row["state"] if row["state"] in ("success", "pending") else "failure")
    return out


def related_pulls(pack, item, items):
    """Open pull requests that change the same files, with the files they share."""
    shared = {}
    for path in item.get("files") or []:
        for number in (pack.get("open_items_per_path") or {}).get(path, {}).get("pull_requests", []):
            if number != item["number"]:
                shared.setdefault(number, []).append(path)
    titles = {entry["number"]: entry.get("title") for entry in items}
    return first([{"number": number, "kind": "pr", "state": "open", "title": titles.get(number), "overlap": paths[:10]}
                  for number, paths in sorted(shared.items(), key=lambda entry: (-len(entry[1]), entry[0]))], "pull requests")


def linked_items(gh, base, number):
    """Issues and pull requests that mention this issue, with their state and merge time."""
    out = {}
    for event in gh.every(f"{base}/issues/{number}/timeline?per_page=100"):
        source = (event.get("source") or {}).get("issue") if event.get("event") == "cross-referenced" else None
        if source and not source.get("repository", {}).get("private"):
            pull = source.get("pull_request")
            where = (source.get("repository") or {}).get("name", "")
            out[(where, source["number"])] = {"repository": where, "number": source["number"], "title": source["title"],
                                              "kind": "pr" if pull is not None else "issue", "state": source["state"],
                                              "merged_at": (pull or {}).get("merged_at")}
    return first((out[key] for key in sorted(out)), "items")


def build(gh, org, item, pack, clone, policy, items, now, root=hl.ROOT, proof=None):
    """The snapshot of one queued item. Raises Changed, or an error when a part cannot be read:
    the models are never asked to judge a partial snapshot."""
    repo, base, number = item["repository"], f"/repos/{org}/{item['repository']}", item["number"]
    if gh.get(base)["private"] is not False:
        raise RuntimeError(f"{repo} is not public; its text does not go to a model")
    pull = item["kind"] == "pr"
    row = gh.get(f"{base}/{'pulls' if pull else 'issues'}/{number}")
    text_revision = inv.revision(row["title"], row.get("body"))
    if (row["state"] != "open" or text_revision != item["revision"]
            or (pull and row["head"]["sha"] != item["head_sha"])):
        raise Changed("closed, or changed since the inventory")
    body = row.get("body") or ""
    seconds = gate.age_seconds(item, now)
    tier, reserved = gate.item_tier(item, policy), []
    if pull:
        tier, _, reserved, _ = gate.effective_tier(item, policy, seconds)
    out = {"repository": repo, "kind": item["kind"], "number": number, "head_sha": item["head_sha"] if pull else None,
           "created_at": item["created_at"], "age_days": round(seconds / gate.DAY, 1), "tier": tier,
           "reserved": reserved, "author": item["author"], "labels": item["labels"], "title": row["title"], "body": body}
    record = (pack.get("staleness") or {}).get(str(number)) if pull else None
    if pull:
        if not record or record.get("head_sha") != item["head_sha"] or record.get("applies") == "error":
            raise RuntimeError("no staleness record for this head")
        start = own_base(clone, item)
        changed = staleness.changed_paths(clone, start, item["head_sha"])
        files = [path for _, path in changed]
        diff = git_text(clone, "diff", "--no-ext-diff", "--no-textconv", f"{start}..{item['head_sha']}")
        out.update({"base_ref": item["base_ref"], "default_sha": record["default_sha"], "draft": item["draft"],
                    "fork": item["fork"], "linked_issues": item["linked_issues"], "diff": cut(diff, MAX_DIFF, "the diff"),
                    "files": [{"path": path, "status": status, "tier": hl.tier_of(path, repo, policy)}
                              for status, path in changed]})
        text = f"{row['title']}\n{body}\n{diff}"
    else:
        default = f"origin/{pack['default_branch']}"
        known = {name for name in git_text(clone, "ls-tree", "-r", "--name-only", "-z", default).split("\0") if name}
        files = sorted(ctx.paths_named(f"{row['title']}\n{body}", known))
        out.update({"revision": item["revision"], "default_sha": pack["default_sha"],
                    "files_on_default": [{"path": path, "text": cut(git_text(clone, "show", f"{default}:{path}"), MAX_FILE, path)}
                                         for path in files[:MAX_NAMED_FILES]]})
        text = f"{row['title']}\n{body}"
    out["thread"] = thread(gh, base, item)
    if pull:
        out["checks"] = checks(gh, base, item["head_sha"])
        out["staleness"] = record
        out["direction"] = direction(clone, record["merge_base"], record["default_sha"], files, diff)
        out["proof"] = proof or "null: no proof run for this pull request yet"
        out["related"] = related_pulls(pack, item, items)
    else:
        out["related"] = linked_items(gh, base, number)
    revision = item["head_sha"] if pull else f"origin/{pack['default_branch']}"
    out["decisions"] = {"named": named_entries(pack.get("register"), text),
                        ("findings_on_head" if pull else "findings_on_default"):
                            first(register_findings(clone, revision, files, repo, root), "findings")}
    out["context"] = {name: pack[name] for name in CONTEXT_PARTS if name in pack}
    out["rule_card"] = "null: the rule cards are not files yet (Prompt F)"
    out["corpus"] = steward_review.snapshot_text(out)
    return out
