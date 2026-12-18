#!/usr/bin/env python3
"""The live facts of one item, read after the models answered and right before the gate decides
(steward_gate.LIVE_FACTS). GET requests and git only.

A fact that could not be read is left out, and then `complete` is false and the gate waits.
Nothing here trusts the verdict: a place it names is looked up, and counts only when found.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_decisions  # noqa: E402
import harness_lib as hl  # noqa: E402
import harness_select  # noqa: E402
import steward_context as ctx  # noqa: E402
import steward_gate as gate  # noqa: E402
import steward_inventory as inv  # noqa: E402
import steward_record  # noqa: E402
import steward_snapshot as snap  # noqa: E402
import steward_staleness as staleness  # noqa: E402

REFERENCE = re.compile(r"^(?:(?:openAMRobot/)?([\w.-]+))?#(\d+)$")
COMMIT = re.compile(r"\b[0-9a-f]{7,40}\b")


def squash(text):
    return re.sub(r"\s+", " ", text or "").strip()


def quoted_on_default(clone, default_sha, path, quotes):
    """True when a quoted line of the verdict's evidence is in that file on the default branch."""
    path = re.sub(r":\d+(-\d+)?$", "", path.strip())
    if not path or not staleness.exists_at(clone, default_sha, path):
        return False
    text = squash(snap.git_text(clone, "show", f"{default_sha}:{path}"))
    lines = [squash(line.lstrip("+- ")) for quote in quotes for line in (quote or "").splitlines()]
    return any(len(line) >= snap.MIN_LINE and line in text for line in lines)


def look_up(gh, org, repo, reference, kind=None):
    """"open", "closed" or "merged" of repository#number, or None when there is no such item."""
    match = REFERENCE.match(reference.strip())
    if not match:
        return None
    row = gh.get(f"/repos/{org}/{match.group(1) or repo}/issues/{match.group(2)}")
    pull = row.get("pull_request")
    if kind and (kind == "pr") != (pull is not None):
        return None
    return "merged" if pull and pull.get("merged_at") else row["state"]


def destinations(gh, org, clone, default_sha, item, verdict):
    """{destination_ref: state} for every value unit whose home could be found. A note or a
    steward pull request does not exist before the steward makes it, so it is never found here."""
    quotes, out = {e["id"]: e["quote"] for e in verdict.get("evidence") or []}, {}
    for unit in verdict.get("value_units") or []:
        where, ref = unit["destination"], unit["destination_ref"]
        if where == "on-main":
            if quoted_on_default(clone, default_sha, ref, [quotes.get(name) for name in unit["evidence_ids"]]):
                out[ref] = "on-default"
        elif where == "open-pr":
            state = look_up(gh, org, item["repository"], ref, "pr")
            if state:
                out[ref] = state
        elif where == "issue-note" and item["kind"] == "issue":
            state = look_up(gh, org, item["repository"], ref, "issue")       # the canonical issue of a duplicate
            if state:
                out[ref] = state
    return out


def proof_on_default(clone, default_sha, verdict):
    """True when the verdict's evidence names a commit that is on the default branch, or quotes
    a line of a file that is there now."""
    for entry in verdict.get("evidence") or []:
        for commit in COMMIT.findall(entry["ref"]):
            if staleness.run(clone, "merge-base", "--is-ancestor", commit, default_sha)[0] == 0:
                return True
        if entry["source"] == "file" and quoted_on_default(clone, default_sha, entry["ref"], [entry["quote"]]):
            return True
    return False


def disputed_entries(gh, org, policy, root=hl.ROOT):
    """Register entries nothing may merge on (policy steward.register_freeze): every entry while
    the register and the documents name different revisions, otherwise those an open change
    request in openAMRobot/.github names."""
    ids = sorted(entry["id"] for entry in check_decisions.load_decisions(Path(root) / "decisions.yaml"))
    if harness_select.register_drift(Path(root))[0]:
        return ids
    named = set()
    for label in policy["steward"]["register_freeze"]["change_request_labels"]:
        for row in gh.every(f"/repos/{org}/.github/issues?state=open&labels={label}&per_page=100"):
            text = f"{row['title']}\n{row.get('body') or ''}"
            named |= {name for name in ids if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text)}
    return sorted(named)


def branch_rules(gh, base, branch):
    required, owners = set(), False
    for rule in gh.every(f"{base}/rules/branches/{branch}?per_page=100"):
        parameters = rule.get("parameters") or {}
        if rule["type"] == "required_status_checks":
            required |= {check["context"] for check in parameters["required_status_checks"]}
        owners = owners or (rule["type"] == "pull_request" and parameters.get("require_code_owner_review") is True)
    return {"required_status_checks": sorted(required), "requires_code_owner_review": owners}


def review_facts(gh, base, number, head):
    """A person's last word counts. An approval of this head may be a code owner's: that is not
    known here, so code_owner_approved is given only when nobody approved it."""
    last = {}
    for review in gh.every(f"{base}/pulls/{number}/reviews?per_page=100"):
        if review["state"] in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            last[(review.get("user") or {}).get("login") or "ghost"] = review
    out = {"changes_requested": any(review["state"] == "CHANGES_REQUESTED" for review in last.values())}
    if not any(review["state"] == "APPROVED" and review["commit_id"] == head for review in last.values()):
        out["code_owner_approved"] = False
    return out


def people_after(gh, base, item, since):
    """Count human feedback created or edited at or after the snapshot second.
    GitHub timestamps have second precision, so equality cannot establish ordering."""
    start = gate.parse_time(since)
    number, times = item["number"], []
    rows = gh.every(f"{base}/issues/{number}/comments?per_page=100")
    times += [(row.get("updated_at") or row["created_at"]) for row in rows if inv.is_person(row.get("user"))]
    if item["kind"] == "pr":
        rows = gh.every(f"{base}/pulls/{number}/reviews?per_page=100")
        times += [row["submitted_at"] for row in rows if inv.is_person(row.get("user")) and row.get("submitted_at")]
        rows = gh.every(f"{base}/pulls/{number}/comments?per_page=100")
        times += [(row.get("updated_at") or row["created_at"]) for row in rows if inv.is_person(row.get("user"))]
    return {"people_after_snapshot": sum(gate.parse_time(time) >= start for time in times)}


def read(gh, org, item, verdict, clone, policy, items, now, root=hl.ROOT, since=None):
    """The facts for the path the verdict asks for. `items` is the inventory of the repository;
    `since` is when the snapshot was frozen (without it the count of people after it is missing
    and the gate waits)."""
    repo, number = item["repository"], item["number"]
    base, errors, out = f"/repos/{org}/{repo}", [], {}

    def part(what, reading):
        out.update(inv.attempt(errors, what, reading) or {})

    def state():
        row = gh.get(f"{base}/{'pulls' if item['kind'] == 'pr' else 'issues'}/{number}")
        known = {"head_sha": row["head"]["sha"]} if item["kind"] == "pr" else {
            "revision": inv.revision(row["title"], row.get("body"))}
        return dict(known, state=row["state"])

    part("state", state)
    if since:
        part("people", lambda: people_after(gh, base, item, since))
    path = gate.LIVE_PATH.get(verdict.get("action")) if verdict.get("valid") else None
    out["notice"] = item.get("notice")
    if not item.get("notice"):
        out["human_comments_after_notice"] = 0
    elif "human_comments_after_notice" in item:
        out["human_comments_after_notice"] = item["human_comments_after_notice"]
    if path in ("merge", "close"):
        part("default branch", lambda: {"default_sha": gh.get(f"{base}/commits/{item['default_branch']}")["sha"]})
    if path == "merge":
        def head_checks():
            found = snap.checks(gh, base, out["head_sha"])
            return {"statuses": found, "failed_checks": sorted(name for name, value in found.items() if value == "failure")}

        def default_red():
            red = ctx.default_branch_ci(gh, base, item["default_branch"])["red"]
            return {} if red is None else {"default_branch_red": red}
        part("checks", head_checks)
        part("rules", lambda: branch_rules(gh, base, item["default_branch"]))
        part("reviews", lambda: review_facts(gh, base, number, out["head_sha"]))
        part("default branch CI", default_red)
        part("register", lambda: {"disputed_entries": disputed_entries(gh, org, policy, root)})
        out.update(steward_can_bypass=False, author_has_write=item.get("author_has_write"))
    if path == "close":
        part("destinations", lambda: {"destinations": destinations(gh, org, clone, out["default_sha"], item, verdict)})
    if path == "issue-close":
        def issue_facts():
            tip = staleness.git(clone, "rev-parse", f"origin/{gh.get(base)['default_branch']}").strip()
            return {"destinations": destinations(gh, org, clone, tip, item, verdict),
                    "issue_proof_on_default": proof_on_default(clone, tip, verdict)}
        part("issue proof", issue_facts)
    if path == "issue-to-pr":
        names = {f"#{number}", f"{org}/{repo}#{number}"}
        out["open_prs_referencing"] = sum(bool(names & set(other.get("linked_issues") or [])) for other in items
                                          if other["kind"] == "pr")
    out.update(read_at=steward_record.stamp(now), complete=not errors, errors=errors)
    return out


def usage(entries, policy, now):
    """Steward pull requests as the inventory saw them: opened today, and open per repository."""
    own, today = set(policy["steward"]["identities"]["own_authors"]), steward_record.stamp(now)[:10]
    mine = [entry["item"] for entry in entries if entry["item"]["kind"] == "pr" and entry["item"].get("author") in own]
    per = {}
    for item in mine:
        per[item["repository"]] = per.get(item["repository"], 0) + 1
    return {"prs_opened_today": sum(item["created_at"][:10] == today for item in mine), "open_steward_prs": per}
