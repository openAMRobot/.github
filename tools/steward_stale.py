#!/usr/bin/env python3
"""Plan stale draft handling for draft PRs (owner decisions OD-1 and OD-2): report only.

Status: proposed, inactive until the CI owner and platform lead land it via policy. No
workflow runs this tool, it performs no GitHub write and it changes no tier. It reads a
JSON list of PRs and prints, per PR, the actions a person or a later, approved harness
step could take:

  notice_agent          an agent-authored draft is 14 days old: post a 24 h notice
  notice_human          a person's draft is 21 days old: post a 48 h notice
  eligible_takeover     the notice for the current head has run out with no human reply:
                        the draft counts as tier B and may be finished or salvaged
  require_disposition   30 days old: an owner picks finish, salvage, supersede,
                        close-with-evidence or reserved-core-handover
  hold_reserved_core    a changed path is tier C or D (safety, firmware, hardware,
                        contracts, governance, harness): never demoted, never taken over,
                        only reported (urgent from day 21)
  stop_human_commented  a person commented after a notice: no automatic action

Tiers come from harness/policy.yaml through tools/harness_lib.py (tier_of, with
maintainers.yaml safety_paths merged into tier C and tiers.C.repositories); this tool
has no tier rules of its own. The OD-2 path-only tier (firmware and hardware repositories
tiered by path, without tiers.C.repositories) is reported beside the tier in force for
information; every decision uses the tier in force, which is never lower.

Age basis. Time counts from when GitHub recorded the current head, the convention of
tools/harness_merge_gate.py: head_recorded_at (a GitHub-set timestamp, for example the
push event or the harness review comment for that head SHA). The commit's own date
(last_commit_at) is author-controlled and only ever makes the age shorter: the basis is
the latest of created_at, last_commit_at and head_recorded_at. Without head_recorded_at
notices may still be planned, but no takeover. A new head SHA therefore restarts every
clock, and a notice counts only when its head_sha equals the current head SHA exactly.

Input fields per PR: number, repo, draft, created_at, updated_at, last_commit_at,
head_recorded_at (optional), head_sha, author_type (human or bot; default: bot when the
ai-generated label is present), files (paths or {"filename": path}), labels, comments
[{author_type, created_at}], notices [{kind: agent or human, head_sha, posted_at}],
linked [{kind: pr or issue, repo, number, relation, state}] and replacement (optional).
A linked item with relation superseded_by or kept_by names the replacement or the issue
that keeps the work; any other open linked item is a dependency.

  steward_stale.py --prs prs.json [--now 2026-12-13T00:00:00Z] [--config tools/steward_stale.yaml]
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness_lib as hl  # noqa: E402

CONFIG = Path(__file__).resolve().with_name("steward_stale.yaml")
STATUS = "proposed, inactive until the CI owner and platform lead land it via policy"
REPLACEMENT_RELATIONS = {"superseded_by", "kept_by"}
ACTIONS = ("notice_agent", "notice_human", "eligible_takeover", "require_disposition",
           "hold_reserved_core", "stop_human_commented")


def load_config(path=CONFIG, policy=None):
    cfg = hl.load_yaml(path)
    if cfg.get("status") != STATUS:
        raise ValueError(f"{path}: status must read '{STATUS}'")
    policy = policy if policy is not None else hl.load_policy()
    switches = policy.get("switches", {})
    cfg["policy"] = policy
    cfg["pause_label"] = switches.get("pause_label", "no-ai")
    cfg["hold_label"] = switches.get("hold_label", "hold")
    return cfg


def parse_time(text):
    if not text:
        return None
    value = dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    return value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)


def stamp(value):
    return value.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if value else None


def label_names(pr):
    return {(l["name"] if isinstance(l, dict) else l) for l in pr.get("labels") or []}


def file_names(pr):
    return [f["filename"] if isinstance(f, dict) else f for f in pr.get("files") or []]


def classify(files, repository, policy):
    """Tier in force (harness_lib.tier_of, highest over the paths) and the OD-2 path-only tier
    (the same rules without tiers.C.repositories). Each file is listed with both."""
    path_only = dict(policy, tiers=dict(policy["tiers"], C=dict(policy["tiers"]["C"], repositories=[])))
    per_file = [{"path": f, "tier": hl.tier_of(f, repository, policy),
                 "tier_path_only": hl.tier_of(f, repository, path_only)} for f in files]
    return {"tier": hl.highest([p["tier"] for p in per_file]),
            "tier_path_only": hl.highest([p["tier_path_only"] for p in per_file]),
            "files": per_file}


def author_kind(pr, labels):
    kind = pr.get("author_type")
    if kind in ("human", "bot"):
        return "agent" if kind == "bot" else "human"
    return "agent" if "ai-generated" in labels else "human"


def dependencies(pr):
    """Open linked items other than the replacement, and the replacement if one is named."""
    linked = pr.get("linked") or []
    deps = [l for l in linked if l.get("relation") not in REPLACEMENT_RELATIONS and l.get("state", "open") == "open"]
    replacement = pr.get("replacement") or next((l for l in linked if l.get("relation") in REPLACEMENT_RELATIONS), None)
    return deps, replacement


def plan(pr, now, cfg):
    """The plan for one PR. Pure: reads only its arguments."""
    policy = cfg["policy"]
    labels = label_names(pr)
    head = pr.get("head_sha") or ""
    out = {"number": pr.get("number"), "repo": pr.get("repo"), "head_sha": head, "status": STATUS,
           "actions": [], "reasons": []}
    reasons = out["reasons"]
    if not pr.get("draft"):
        out["state"] = "not_draft"
        reasons.append("not a draft: stale draft handling does not apply")
        return out
    for label in (cfg["pause_label"], cfg["hold_label"]):
        if label in labels:
            out["state"] = "paused"
            reasons.append(f"label {label}: agents leave this PR alone")
            return out

    files = file_names(pr)
    tiers = classify(files, pr.get("repo") or "", policy) if files else {"tier": None, "tier_path_only": None, "files": []}
    out.update(tier=tiers["tier"], tier_path_only=tiers["tier_path_only"], files=tiers["files"])
    created = parse_time(pr.get("created_at"))
    recorded = parse_time(pr.get("head_recorded_at"))
    basis = max(t for t in (created, parse_time(pr.get("last_commit_at")), recorded) if t)
    age = now - basis
    out.update(age_basis=stamp(basis), age_days=round(age.total_seconds() / 86400, 3),
               age_basis_source="head_recorded_at" if recorded and basis == recorded else "commit or creation time")
    kind = author_kind(pr, labels)
    out["author"] = kind
    days = dt.timedelta(days=1)

    reserved = set(cfg["reserved_tiers"])
    label_tiers = {l.split(":", 1)[1] for l in labels if l.startswith("tier:")}
    if not files or tiers["tier"] in reserved or label_tiers & reserved:
        out["state"] = "reserved_core"
        out["actions"].append("hold_reserved_core")
        reasons.append("changed files unknown: treated as reserved core" if not files else
                       f"tier {tiers['tier'] if tiers['tier'] in reserved else sorted(label_tiers & reserved)[-1]}"
                       " is reserved core: never demoted or taken over by age, report only")
        out["urgent"] = age >= cfg["human_notice_from_days"] * days
        if age >= cfg["disposition_days"] * days:
            out["disposition_options"] = ["reserved-core-handover"]
        return out

    notices = [n for n in pr.get("notices") or [] if parse_time(n.get("posted_at"))]
    first_notice = min((parse_time(n["posted_at"]) for n in notices), default=None)
    human_after = [c for c in pr.get("comments") or []
                   if c.get("author_type") == "human" and first_notice and parse_time(c.get("created_at"))
                   and parse_time(c["created_at"]) > first_notice]
    if human_after:
        out["state"] = "human_commented"
        out["actions"].append("stop_human_commented")
        reasons.append(f"a person commented after the notice of {stamp(first_notice)}: no automatic action")
        return out

    notice_kind = "agent" if kind == "agent" else "human"
    from_days = cfg[f"{notice_kind}_notice_from_days"]
    window = dt.timedelta(hours=cfg[f"{notice_kind}_notice_hours"])
    current = [parse_time(n["posted_at"]) for n in notices if n.get("head_sha") == head and head
               and n.get("kind") == notice_kind]
    out["state"] = "fresh"
    if age >= from_days * days:
        if not current:
            out["state"] = "notice_due"
            out["actions"].append(f"notice_{notice_kind}")
            reasons.append(f"{kind} draft {from_days} days or older with no {notice_kind} notice for head {head[:12]}")
        else:
            ends = min(current) + window
            out["notice_ends"] = stamp(ends)
            if now < ends:
                out["state"] = "notice_running"
                reasons.append(f"{notice_kind} notice runs until {stamp(ends)}")
            elif not recorded:
                out["state"] = "notice_ended"
                reasons.append("no GitHub-recorded time for the current head: no takeover on the commit date alone")
            else:
                out["state"] = "eligible"
                out["actions"].append("eligible_takeover")
                reasons.append(f"{notice_kind} notice ended {stamp(ends)} with no human reply: treated as tier B")
    if age >= cfg["disposition_days"] * days:
        deps, replacement = dependencies(pr)
        options = [d for d in cfg["dispositions"] if d != "reserved-core-handover"]
        if deps or not replacement:
            options.remove("close-with-evidence")
            if deps:
                reasons.append("close blocked: open dependencies " +
                               ", ".join(f"{d.get('repo', pr.get('repo'))}#{d.get('number')} ({d.get('relation')})"
                                         for d in deps))
            if not replacement:
                reasons.append("close blocked: no replacement or issue that keeps the work is named")
        out["actions"].append("require_disposition")
        out["disposition_options"] = options
        out["dependencies"] = deps
        out["replacement"] = replacement
        if out["state"] in ("fresh", "notice_running", "notice_ended"):
            out["state"] = "disposition_due"
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--prs", required=True, help="JSON list of PRs")
    parser.add_argument("--now", help="ISO time, default: the current UTC time")
    parser.add_argument("--config", default=str(CONFIG))
    args = parser.parse_args(argv)
    cfg = load_config(Path(args.config))
    now = parse_time(args.now) if args.now else dt.datetime.now(dt.timezone.utc)
    prs = json.loads(Path(args.prs).read_text(encoding="utf-8"))
    result = {"status": STATUS, "now": stamp(now), "writes": "none", "plans": [plan(p, now, cfg) for p in prs]}
    json.dump(result, sys.stdout, indent=2)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
