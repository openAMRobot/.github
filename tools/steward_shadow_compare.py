#!/usr/bin/env python3
"""Compare the steward's shadow decisions with what people did afterwards. GET requests only.

  steward_shadow_compare.py --records DIR --out DIR

DIR holds the decision records of earlier shadow runs. Written: OUT/comparison.json and
OUT/shadow_comparison.md for people. The exit code is 1 when an item could not be read.

Every judged item is compared twice, because the two can differ:
  models   what the judge proposed, before the rules
  rules    what the gate planned. A hand-over marked "ready" counts as a merge: every merge
           condition held and only a person's approval was missing.
Both are reduced to merge, close, draft (a pull request for an issue) or leave (to people).

An item counts once per view. When a decision would have ended the item (anything but leave),
the first such decision counts, because live there would have been no second one; a later, more
careful answer does not erase it. Otherwise the newest decision counts. Decisions made after
people had finished the item do not count.

Results:
  agree      people did the same, on the same commit
  serious    merge, but people closed it or reverted the merge; or close, but people merged it
  differ     merge, but people first wanted changes; or draft, but people declined the issue
  left       the steward left it to people, and they finished it
  open       nobody finished it yet: no evidence in either direction
  automated  a bot merged or closed it, which says nothing about a person's judgement
  not-read   GitHub did not answer

What this cannot see: a revert that names neither the pull request nor
the commit it undoes (the usual texts and branch name are known), and a maintainer's
mistake. A disagreement means that a person reads the item, not that the steward was wrong.
"""
import argparse
import collections
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import steward_context as ctx  # noqa: E402
import steward_gate as gate  # noqa: E402
import steward_inventory as inv  # noqa: E402
import steward_record as rec  # noqa: E402
from steward_shadow import cell  # noqa: E402

VIEWS = {"models": "What the models proposed", "rules": "What the rules would have allowed"}
INTENT = {"merge": "merge", "notice-merge": "merge", "close": "close", "notice-close": "close", "issue-close": "close",
          "salvage": "close", "salvage-then-close": "close", "issue-to-pr": "draft", "open-steward-pr": "draft"}
RESULTS = ("agree", "serious", "differ", "left", "open", "automated", "not-read")
INSIDE = ("OWNER", "MEMBER", "COLLABORATOR")
REVERTED = re.compile(r"\bThis reverts commit ([0-9a-f]{7,40})\b")
REVERTED_PR = re.compile(r"\bReverts \[?(?:([\w.-]+)/([\w.-]+))?#(\d+)\b")
REVERT_TITLE = re.compile(r'^Revert ".*\(#(\d+)\)"')          # not the number after the quote: that is the revert itself
REVERT_BRANCH = re.compile(r"^revert-(\d+)-")                  # the name GitHub's revert button gives


def decision(record):
    """What one record decided, or None when no model judged the item."""
    steps = {step["step"]: step for step in record["steps"]}
    if "judge" not in steps:
        return None
    answer, last = steps["judge"]["evidence"].get("answer") or {}, steps.get("gate")
    details = last["evidence"] if last else {}
    planned = "merge" if details.get("ready") else record["result"]["planned_action"]
    return {"record_id": record["record_id"], "at": steps["judge"]["at"], "state_id": record["item"]["state_id"],
            "tier": details.get("tier") or steps.get("queue", {"evidence": {}})["evidence"].get("tier") or "unknown",
            "models": INTENT.get(answer.get("action"), "leave") if answer.get("valid") is not False else "leave",
            "rules": INTENT.get(planned, "leave"), "ready": bool(details.get("ready")),
            "reasons": last["reasons"] if last else steps["judge"]["reasons"]}


def collect(records):
    """({(repository, number): {"item", "decisions" oldest first}}, records without a judgement)."""
    items, skipped = {}, 0
    for record in records:
        found = decision(record)
        if found is None:
            skipped += 1
            continue
        key = (record["item"]["repository"], record["item"]["number"])
        entry = items.setdefault(key, {"item": None, "decisions": []})
        entry["item"] = dict(record["item"], title=record["facts"].get("title", ""))
        entry["decisions"].append(found)
    for entry in items.values():
        entry["decisions"].sort(key=lambda one: gate.parse_time(one["at"]))
    return items, skipped


def pick(decisions, view, finished_at):
    """The decision that counts (see the module text), or None."""
    before = [one for one in decisions if not finished_at or gate.parse_time(one["at"]) < gate.parse_time(finished_at)]
    return next((one for one in before if one[view] != "leave"), before[-1] if before else None)


def read_outcome(gh, org, item):
    """What GitHub says happened: {"outcome": merged | closed | open, ...}."""
    base, number = f"/repos/{org}/{item['repository']}", item["number"]
    row = gh.get(f"{base}/issues/{number}")
    out = {"outcome": row["state"], "at": row["closed_at"], "person": inv.is_person(row.get("closed_by")),
           "state_reason": row.get("state_reason"), "head_sha": None, "merge_sha": None, "reverted": False,
           "changes_requested_at": None}
    if item["kind"] != "pr":
        return out
    pull = gh.get(f"{base}/pulls/{number}")
    out["head_sha"] = pull["head"]["sha"]
    if pull["merged_at"]:
        return dict(out, outcome="merged", at=pull["merged_at"], person=inv.is_person(pull.get("merged_by")),
                    merge_sha=pull["merge_commit_sha"])
    if row["state"] == "open":
        out["changes_requested_at"] = inv.newest(
            [review["submitted_at"] for review in gh.every(f"{base}/pulls/{number}/reviews?per_page=100")
             if review["state"] == "CHANGES_REQUESTED" and inv.is_person(review.get("user"))
             and review.get("author_association") in INSIDE])
    return out


def revert_marks(gh, org, repo, since):
    """(commits, pull request numbers) that were reverted on the default branch after `since`. The
    commit text alone is not enough: a squash or a merge commit often leaves out the line
    "Reverts #N", which then stands only in the pull request that did it."""
    base = f"/repos/{org}/{repo}"
    texts = [row["commit"]["message"] for row in gh.every(f"{base}/commits?since={since}&per_page=100")]
    numbers = set()
    for pull in ctx.merged_rows(gh, base, gate.parse_time(since)):
        if pull["base"]["ref"] == pull["base"]["repo"]["default_branch"]:
            texts += [pull["title"], pull.get("body") or ""]
            numbers |= {int(n) for n in REVERT_BRANCH.findall(pull["head"]["ref"])}
    for text in texts:
        numbers |= {int(n) for n in REVERT_TITLE.findall(text)}
        numbers |= {int(n) for owner, name, n in REVERTED_PR.findall(text)
                    if not owner or (owner.lower(), name.lower()) == (org.lower(), repo.lower())}
    return {sha for text in texts for sha in REVERTED.findall(text)}, numbers


def mark_reverted(gh, org, outcomes):
    """Set "reverted" on merged items whose merge was undone later. When the later changes
    cannot be read the item is not-read: an unseen revert must not count as agreement."""
    merged = collections.defaultdict(list)
    for (repo, number), outcome in outcomes.items():
        if outcome["outcome"] == "merged":
            merged[repo].append((number, outcome))
    for repo, rows in merged.items():
        since = min((outcome["at"] for _, outcome in rows), key=gate.parse_time)
        try:
            commits, numbers = revert_marks(gh, org, repo, since)
        except inv.READ_ERRORS as exc:
            for _, outcome in rows:
                outcome.update(outcome="not-read", error=f"later reverts: {exc}"[:300])
            continue
        for number, outcome in rows:
            outcome["reverted"] = number in numbers or any(outcome["merge_sha"].startswith(sha) for sha in commits)


def judge(action, state_id, at, outcome):
    """(result, why) of one decision against what people did."""
    what = outcome["outcome"]
    if what == "not-read":
        return "not-read", outcome["error"]
    if what == "open":
        asked = outcome["changes_requested_at"]
        if action == "merge" and asked and gate.parse_time(asked) > gate.parse_time(at):
            return "differ", "a maintainer asked for changes after the decision"
        return "open", "nobody finished it yet"
    if not outcome["person"]:
        return "automated", f"{what} by a bot"
    if action == "leave":
        return "left", f"left to people, who {what} it"
    if action == "merge":
        if what == "closed":
            return "serious", "people closed it without merging"
        if outcome["reverted"]:
            return "serious", "people merged it and reverted it later"
        if outcome["head_sha"] != state_id:
            return "differ", "people merged it, but only after new commits"
        return "agree", "people merged the same commit"
    if action == "close":
        return ("serious", "people merged it") if what == "merged" else ("agree", "people closed it")
    if outcome["state_reason"] in ("not_planned", "duplicate"):
        return "differ", "people closed the issue as " + outcome["state_reason"].replace("_", " ")
    return "agree", "people closed the issue as completed"


def compare(gh, org, records, now):
    items, skipped = collect(records)
    outcomes = {}
    for key, entry in items.items():
        try:
            outcomes[key] = read_outcome(gh, org, entry["item"])
        except inv.READ_ERRORS as exc:
            outcomes[key] = {"outcome": "not-read", "error": f"{type(exc).__name__}: {exc}"[:300], "at": None}
    mark_reverted(gh, org, outcomes)
    rows, late = [], 0
    for key, entry in items.items():
        outcome, picked = outcomes[key], {}
        for view in VIEWS:
            picked[view] = pick(entry["decisions"], view, outcome["at"])
        if picked["models"] is None:
            late += 1
            continue
        for view, one in picked.items():
            result, why = judge(one[view], one["state_id"], one["at"], outcome)
            rows.append({"view": view, "repository": key[0], "kind": entry["item"]["kind"], "number": key[1],
                         "url": entry["item"]["url"], "title": entry["item"]["title"], "tier": one["tier"],
                         "action": one[view], "ready": view == "rules" and one["ready"], "decided_at": one["at"],
                         "record_id": one["record_id"], "reasons": one["reasons"], "outcome": outcome["outcome"],
                         "outcome_at": outcome["at"], "result": result, "why": why})
    judged = [record for record in records if decision(record)]
    return {"compared_at": rec.stamp(now), "items": len(items) - late, "records_without_judgement": skipped,
            "judged_after_people_finished": late, "rows": rows,
            "versions": sorted({f"{r['run']['code_sha'][:12]} / {r['run']['policy_sha256'][:12]}" for r in judged})}


def count(rows):
    return collections.Counter(row["result"] for row in rows)


def qualification(rows):
    """{repository: [merged unchanged, all finished]} of the ready hand-overs (plan 07 section 5a:
    three merged without a change and without a revert qualify a repository)."""
    out = {}
    for row in rows:
        if row["ready"] and row["result"] in ("agree", "serious", "differ"):
            pair = out.setdefault(row["repository"], [0, 0])
            pair[0] += row["result"] == "agree"
            pair[1] += 1
    return out


def report(found):
    """Markdown for people. It gives counts, never a pass: how much evidence is enough is for the
    people who switch the steward on."""
    rows = found["rows"]
    lines = ["# Steward shadow comparison", "", f"Made {found['compared_at']}. What the steward would have done, next to what "
             "people did. Nothing was written to GitHub.", "", f"Items compared: {found['items']}."]
    if found["judged_after_people_finished"]:
        lines.append(f"Left out, because people had finished them before the decision: {found['judged_after_people_finished']}.")
    if len(found["versions"]) > 1:
        lines += ["", f"The decisions come from {len(found['versions'])} versions of the code or the policy. Older ones say "
                  "less about today's steward."]
    for view, title in VIEWS.items():
        mine = [row for row in rows if row["view"] == view]
        acted = [row for row in mine if row["action"] != "leave"]
        total = count(acted)
        settled = total["agree"] + total["serious"] + total["differ"]
        lines += ["", f"## {title}", ""]
        if settled:
            lines.append(f"Agreed with people on {total['agree']} of {settled} decisions that can be checked. "
                         f"Serious disagreements: {total['serious']}.")
        else:
            lines.append("No decision can be checked yet, so this is no evidence in either direction.")
        if not mine:
            continue
        lines += ["", "| Tier | Decision | Agree | Serious | Differ | Left to people | Still open | By a bot | Not read |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for tier, action in sorted({(row["tier"], row["action"]) for row in mine}):
            numbers = count(row for row in mine if (row["tier"], row["action"]) == (tier, action))
            lines.append(f"| {tier} | {action} | " + " | ".join(str(numbers[name]) for name in RESULTS) + " |")
        lines += ["", "| Repository | Agree | Serious | Differ | Left to people | Still open | By a bot | Not read |",
                  "|---|---|---|---|---|---|---|---|"]
        for repo in sorted({row["repository"] for row in mine}):
            numbers = count(row for row in mine if row["repository"] == repo)
            lines.append(f"| {repo} | " + " | ".join(str(numbers[name]) for name in RESULTS) + " |")
        wrong = sorted((row for row in mine if row["result"] in ("serious", "differ")), key=lambda row: row["result"] != "serious")
        if wrong:
            lines += ["", "To be read by a person:", "", "| Item | Title | Tier | Steward | What happened | Kind |",
                      "|---|---|---|---|---|---|"]
            lines += [f"| [{row['repository']} {row['number']}]({row['url']}) | {cell(row['title'])} | {row['tier']} | "
                      f"{row['action']} | {cell(row['why'])} | {row['result']} |" for row in wrong]
    ready = qualification(rows)
    if ready:
        lines += ["", "## Ready hand-overs", "", "Three merged without a change or a revert qualify a repository.", "",
                  "| Repository | Merged unchanged | Finished by people |", "|---|---|---|"]
        lines += [f"| {repo} | {good} | {every} |" for repo, (good, every) in sorted(ready.items())]
    return "\n".join(lines) + "\n"


def main(argv=None, gh=None, now=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--records", required=True, help="directory of decision records")
    parser.add_argument("--out", required=True)
    parser.add_argument("--org", default=inv.ORG)
    args = parser.parse_args(argv)
    if not Path(args.records).is_dir():
        parser.error(f"no such directory: {args.records}")
    found = compare(gh or inv.ReadOnly(), args.org, rec.load(args.records), now or dt.datetime.now(dt.timezone.utc))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "comparison.json").write_text(json.dumps(found, indent=2) + "\n", encoding="utf-8")
    (out / "shadow_comparison.md").write_text(report(found), encoding="utf-8")
    print(json.dumps({"items": found["items"], "records_without_judgement": found["records_without_judgement"],
                      **{view: dict(count(row for row in found["rows"] if row["view"] == view)) for view in VIEWS}}, indent=2))
    return 1 if any(row["result"] == "not-read" for row in found["rows"]) else 0


if __name__ == "__main__":
    sys.exit(main())
