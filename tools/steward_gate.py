#!/usr/bin/env python3
"""The steward's action gate: turn a validated verdict into the one action that is allowed now.

A pure function of data, with no network and no model. The models propose (the verdict); this
code decides what may be written, from facts the publisher re-reads right before it acts:
tier of every changed path, age from the creation time, the staleness record, the proof on
today's default branch, checks and required statuses on the current head, labels, notice
comments, cycle count, switches and caps.

Who decides what (harness/policy.yaml, section steward):
  - Tier A and B, 14 days old or more: the steward may finish the item.
  - Tier C and D drafts, 21 days old or more: treated as tier B (stale_drafts).
  - The reserved core (safety paths and safety keywords in changed lines, the steward's own
    authority, legal texts, the register): always handed to people, whatever the age.
  - A pull request from outside the organization: reviewed and proven, then a maintainer
    presses merge (legal acceptance of a contribution).
  - The steward's own pull requests: merged only when the two other models both pass them.
Models never hold a write token; the publisher performs only the action this function returns.

Inputs are evidence, and missing evidence is not permission. Every fact the gate needs is
named with its type (ITEM_FACTS, PR_FACTS, ISSUE_FACTS, LIVE_FACTS). A fact that is missing,
of the wrong type, read incompletely or read too long ago makes the gate wait: an empty list
or a zero counts only when the reader put it there and says the read was complete.

Actions:
  none             nothing is written (stopped, not enrolled, no-ai, closed)
  wait             nothing is written now; a condition will change by itself (notice window,
                   red default branch, proof not yet on today's default branch, freeze)
  comment-only     the one review comment for the item
  hand-to-human    the comment, the label steward:human and a line in the digest
  dependent        the comment and the label steward:dependent; the item stays open
  blocked          the comment and the label steward:blocked after the cycle limit
  notice-merge     the 24 hour notice comment and the label steward:merge-notice
  merge            squash merge with the head SHA as guard
  salvage          carry the value units forward (notes, one steward pull request); the source stays open
  notice-close     the 48 hour notice comment and the label steward:close-notice
  close            close with the list of where every valuable part went
  open-steward-pr  one linked draft pull request for an actionable issue
"planned_action" always holds the action the rules allow. With AUTOPILOT_STAGE below 5, or the
comment switch off, "action" is "none" and "dry_run" is true, so that a caller that reads only
"action" can never write in a dry run; the publisher prints "planned_action" to the job summary.

  steward_gate.py --input FILE     FILE holds {"item", "verdict", "staleness", "proof", "live", "switches", "usage", "now"}
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness_lib as hl  # noqa: E402

PROTECTED_ISSUE_LABELS = {"tier:C", "needs-human:safety", "needs-human:contract", "needs-human:hardware",
                          "needs-human:register", "needs-human:decision", "needs-human:security"}
DAY = 86400
UNREADABLE_NOTICE = "the notice time or a time it depends on is missing, unreadable or in the future"
NONE = type(None)
_MISSING = object()

# Facts the gate needs before it decides anything, with their types. The inventory writes the
# item facts; the publisher reads the live facts right before it acts.
ITEM_FACTS = {"repository": str, "kind": str, "created_at": str, "labels": list}
PR_FACTS = {"files": list, "files_complete": bool, "draft": bool, "author": str, "ai_disclosed": bool,
            "base_ref": str, "default_branch": str, "reopened_after_steward_close": bool, "cycles": int}
ISSUE_FACTS = {"reopened_after_steward_close": bool, "hardware_evidence_requested": bool, "cycles": int}
NOTICE_FACTS = {"notice": (dict, NONE), "human_comments_after_notice": int}
LIVE_FACTS = {
    "merge": dict(NOTICE_FACTS, head_sha=str, default_sha=str, failed_checks=list, statuses=dict,
                  required_status_checks=list, changes_requested=bool, default_branch_red=bool,
                  requires_code_owner_review=bool, steward_can_bypass=bool, code_owner_approved=bool,
                  disputed_entries=list, author_has_write=(bool, NONE)),
    "close": dict(NOTICE_FACTS, head_sha=str, default_sha=str, destinations=dict),
    "issue-close": dict(NOTICE_FACTS, revision=str, destinations=dict, issue_proof_on_default=bool),
    "issue-to-pr": {"open_prs_referencing": int},
}
LIVE_PATH = {"merge": "merge", "close": "close", "salvage-then-close": "close",
             "issue-close": "issue-close", "issue-to-pr": "issue-to-pr"}


def parse_time(text):
    return dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))


def fact_gaps(record, facts):
    """Names of the facts that are missing, empty text, or of the wrong type. True is not a number."""
    gaps = []
    for name, kind in facts.items():
        kinds = kind if isinstance(kind, tuple) else (kind,)
        value = (record or {}).get(name, _MISSING)
        wrong = value is _MISSING or not isinstance(value, kinds) or (isinstance(value, bool) and bool not in kinds)
        if wrong or (isinstance(value, str) and not value.strip()):
            gaps.append(name)
    return gaps


def live_gaps(live, path, policy, now):
    """Why the live facts cannot carry a write on this path, or an empty list: a missing or
    mistyped fact, a read that did not finish, or a read older than live_facts.max_age_minutes."""
    gaps = fact_gaps(live, LIVE_FACTS[path])
    if live.get("complete") is not True:
        gaps.append("complete: the reader did not report a finished read of every list")
    limit = (policy["steward"].get("live_facts") or {}).get("max_age_minutes")
    try:
        age = (now - parse_time(live.get("read_at"))).total_seconds()
    except (TypeError, ValueError):
        age = None
    if age is None or not isinstance(limit, (int, float)) or not -60 <= age <= limit * 60:
        gaps.append("read_at: missing, in the future, or older than the allowed age")
    return gaps


def age_seconds(item, now):
    return (now - parse_time(item["created_at"])).total_seconds()


def band(seconds, policy):
    bands = policy["steward"]["age_bands"]
    if seconds < bands["review_only_under_days"] * DAY:
        return "under-14"
    return "14-to-30" if seconds < bands["all_queued_from_days"] * DAY else "30-plus"


def item_tier(item, policy):
    """Highest tier of every path the item touches, old and new paths both. A pull request
    whose file list is missing or cut is unknown, and unknown means protected."""
    repo = item["repository"]
    if item["kind"] == "issue":
        return "C" if set(item.get("labels", [])) & PROTECTED_ISSUE_LABELS else "B"
    files = [f for f in item.get("files") or [] if f]
    if not files or item.get("files_complete") is not True:
        return "unknown"
    return hl.highest([hl.tier_of(path, repo, policy) for path in files])


def reserved_reasons(item, policy):
    """Why a pull request belongs to the reserved core, or an empty list. Reserved paths are
    matched without regard to case; a safety keyword hit in a changed line counts as safety."""
    reserved = policy["steward"].get("reserved") or {}
    repo = item["repository"]
    files = [f.lower() for f in item.get("files") or [] if f]
    reasons = []
    for kind in ("safety", "authority", "legal", "register"):
        globs = list(reserved.get(f"{kind}_paths") or [])
        globs += list((reserved.get(f"{kind}_repository_paths") or {}).get(repo) or [])
        globs = [g.lower() for g in globs]
        found = [path for path in files if hl.matches(path, globs, broad=True)]
        if found:
            reasons.append(f"reserved ({kind}): {', '.join(found[:3])}")
    if item.get("safety_hits") and repo in (reserved.get("keyword_repositories") or []):
        reasons.append("reserved (safety): a changed line matches a safety keyword: "
                       + ", ".join(str(hit) for hit in item["safety_hits"][:3]))
    return reasons


def effective_tier(item, policy, seconds):
    """(tier the gate uses, tier of the paths, reserved reasons, demoted). An old draft whose
    path tier is listed in stale_drafts.demote_tiers is treated as the tier of
    stale_drafts.treat_as; the reserved core never is. An empty or absent demote_tiers list
    demotes nothing (shared rules v3: an agent never merges a tier C or D path)."""
    path_tier = item_tier(item, policy)
    if item["kind"] != "pr":
        return path_tier, path_tier, [], False
    reserved = reserved_reasons(item, policy)
    stale = policy["steward"].get("stale_drafts") or {}
    demote_tiers = stale.get("demote_tiers") or []
    demoted = (not reserved and path_tier in demote_tiers and path_tier in ("C", "D") and bool(item.get("draft"))
               and "min_age_days" in stale and seconds >= stale["min_age_days"] * DAY)
    return (stale.get("treat_as", "B") if demoted else path_tier), path_tier, reserved, demoted


def active_freeze(policy, item, tier, now):
    repo, labels = item["repository"], set(item.get("labels") or [])
    for window in policy["steward"].get("freeze_windows") or []:
        if window.get("repositories") and repo not in window["repositories"]:
            continue
        if repo in (window.get("except_repositories") or []) or labels & set(window.get("allow_labels") or []):
            continue
        if parse_time(window["from"]) <= now <= parse_time(window["to"]) and tier not in window.get("merge_tiers", []):
            return window.get("name", "freeze")
    return None


def zoned_time(text):
    """The time of a GitHub timestamp, or None when it is missing, unreadable or has no time zone."""
    try:
        value = parse_time(text) if isinstance(text, str) else None
    except ValueError:
        return None
    return value if value is not None and value.tzinfo is not None else None


def eligible_from(item, policy, kind, now):
    """The moment from which the steward may announce this action: 14 days after creation, 21 for
    a person's draft (merge) and for a draft whose tier fell with age; later when a label, the
    draft state, the base branch or the head was changed after that. None when a time is unreadable."""
    steward = policy["steward"]
    days = steward["age_bands"]["autonomous_from_days"]
    if effective_tier(item, policy, age_seconds(item, now))[3]:
        days = max(days, steward["stale_drafts"]["min_age_days"])
    own = item.get("author") in steward["identities"]["own_authors"]
    if kind == "merge" and item.get("draft") and not item.get("ai_disclosed") and not own:
        days = max(days, steward["drafts"]["person_authored"]["min_age_days"])
    created = zoned_time(item["created_at"])
    changes = [zoned_time(item[name]) for name in ("labels_changed_at", "eligibility_changed_at")
               if item.get(name) is not None]
    if created is None or None in changes:
        return None
    return max([created + dt.timedelta(days=days)] + changes)


def notice_state(live, kind, head, hours, now, not_before):
    """("none" | "unreadable" | "void" | "running" | "passed", when it ends). A notice counts only
    for the current head (for an issue: its current revision), only when GitHub recorded it at or
    after `not_before` (eligible_from), and only while no person has commented after it. A comment
    count that was not read is treated as a comment; a time that is missing, unreadable or in the
    future proves nothing, so nothing is written on it."""
    notice = live.get("notice") or {}
    if not head or notice.get("kind") != kind or notice.get("head_sha") != head:
        return "none", None
    posted = zoned_time(notice.get("created_at"))
    if posted is None or not_before is None or (posted - now).total_seconds() > 60:
        return "unreadable", None
    if posted < not_before:
        return "none", None
    comments = live.get("human_comments_after_notice")
    if not isinstance(comments, int) or isinstance(comments, bool) or comments > 0:
        return "void", None
    due = posted + dt.timedelta(hours=hours)
    return ("passed" if now >= due else "running"), due.isoformat()


def result(action, reasons, **extra):
    return dict({"action": action, "reasons": list(reasons)}, **extra)


def merge_path(item, verdict, staleness, proof, live, policy, switches, now, tier, seconds):
    steward, rules = policy["steward"], policy["steward"]["merge"]
    hard, waiting = [], []
    notice_hours = steward["notice_hours"]["merge"]
    allowed = {"A": {"A"}, "AB": {"A", "B"}}.get(str(switches.get("merge")), set())
    if tier not in allowed:
        hard.append(f"the merge switch does not allow tier {tier}")
    own = item.get("author") in steward["identities"]["own_authors"]
    if own:
        # The judge wrote this code. It merges only when the two other models both pass it.
        panel = live.get("panel") or {}
        if steward["own_work"]["merge"] != "independent-panel" or not (
                panel.get("reviewer") == "merge" and panel.get("verifier") == "merge"):
            hard.append("a steward or harness pull request merges only when both independent reviewers pass it")
    elif item.get("draft"):
        person = steward["drafts"]["person_authored"]
        if item.get("ai_disclosed"):
            if steward["drafts"]["agent_authored"] != "merge-after-notice":
                hard.append("agent-authored drafts are not merged by policy")
        elif person.get("merge") != "after-notice" or seconds < person["min_age_days"] * DAY:
            hard.append(f"draft by a person, younger than {person.get('min_age_days')} days: the author marks it ready")
        else:
            notice_hours = steward["notice_hours"]["merge_person_draft"]
    files = [f for f in item.get("files") or [] if f]
    if (rules.get("workflow_changes_need_guard") and any(hl.matches(f, [".github/workflows/**"]) for f in files)
            and live.get("workflow_guard") != "pass"):
        hard.append("changes a workflow file and the workflow guard did not pass")
    if (rules.get("contract_changes_need_request") and any(f.endswith((".msg", ".srv", ".action")) for f in files)
            and not live.get("contract_change_request_accepted")):
        hard.append("changes a message, service or action without an accepted contract change request")
    cfg = policy["repositories"][item["repository"]]
    head = live.get("head_sha")
    if staleness.get("head_sha") != head:
        waiting.append("the staleness analysis is for an older head")
    if not live.get("default_sha") or staleness.get("default_sha") != live.get("default_sha"):
        waiting.append("the staleness analysis is not for today's default branch")
    if item.get("base_ref") != item.get("default_branch") or staleness.get("stacked"):
        hard.append("based on another branch: dependent until that branch has landed")
    if staleness.get("applies") != "clean":
        hard.append(f"does not apply cleanly to today's default branch ({staleness.get('applies')})")
    elif not staleness.get("net_change"):
        hard.append("merging it changes nothing: its content is already on the default branch")
    if not cfg.get("proof_ready"):
        hard.append("no proof job for this repository yet (proof_ready is false)")
    elif not proof:
        waiting.append("no proof on today's default branch yet")
    else:
        if proof.get("head_sha") != head or proof.get("default_sha") != live.get("default_sha"):
            waiting.append("the proof is not for the current head on today's default branch")
        before, after = proof.get("default") or {}, proof.get("merged") or {}
        if before.get("result") != "PASS":
            hard.append("verification fails on the default branch before any change")
        if after.get("result") != "PASS":
            hard.append("build or tests fail on the pull request merged onto today's default branch")
        counts = (before.get("tests_executed"), after.get("tests_executed"))
        if not all(isinstance(c, int) and not isinstance(c, bool) for c in counts) or counts[1] <= 0:
            hard.append("no executed test count; an empty or unparsed suite is not evidence")
        elif counts[1] < counts[0]:
            hard.append(f"executed tests fall from {counts[0]} to {counts[1]}")
    if live.get("failed_checks"):
        hard.append(f"a check failed on the head: {', '.join(sorted(live['failed_checks'])[:5])}")
    statuses = live.get("statuses") or {}
    for context in live.get("required_status_checks") or []:
        state = statuses.get(context)
        if state == "success":
            continue
        (waiting if state == "pending" else hard).append(f"required status check {context} is {state or 'missing'} on the head")
    if live.get("changes_requested"):
        hard.append("a reviewer requested changes")
    if live.get("default_branch_red", True):
        waiting.append("the default branch is red or its state was not read; nothing merges onto a red main")
    freeze = active_freeze(policy, item, tier, now)
    if freeze:
        waiting.append(f"release freeze {freeze}")
    disputed = sorted(set(verdict.get("register_entries") or []) & set(live.get("disputed_entries") or []))
    if disputed and rules["block_when_register_entry_disputed"]:
        waiting.append(f"register entries in dispute: {', '.join(disputed)}")
    if hard:
        dependent = any(reason.startswith("based on another branch") for reason in hard)
        return result("dependent" if dependent else "comment-only", hard + waiting)
    if waiting:
        return result("wait", waiting)
    if live.get("requires_code_owner_review", True) and not (live.get("steward_can_bypass") or live.get("code_owner_approved")):
        # The steward has no review exception here: the repository is not qualified for steward
        # merges yet. Everything is proven, so a code owner approves and merges (the canary).
        return result("hand-to-human", ["every merge condition holds; the steward has no review exception in this "
                                        "repository, so a code owner approves and merges"], ready=True)
    # Only positive evidence counts: write access to this repository, read when the action is
    # taken. Denied, unknown and revoked access all go to the accepting maintainer.
    inside = live.get("author_has_write") is True
    if not own and rules.get("external_authors") == "maintainer-accepts" and not inside:
        return result("hand-to-human", ["every merge condition holds; write access of the author to this repository is "
                                        "not confirmed, so a maintainer accepts the contribution and presses merge (IP policy)"],
                      ready=True)
    state, due = notice_state(live, "merge", head, notice_hours, now, eligible_from(item, policy, "merge", now))
    if state == "none":
        return result("notice-merge", [f"every merge condition holds; the {notice_hours} hour notice starts"],
                      notice_hours=notice_hours)
    if state == "unreadable":
        return result("wait", [UNREADABLE_NOTICE])
    if state == "void":
        return result("comment-only", ["a person commented after the merge notice; the notice is void and a new cycle starts"])
    if state == "running":
        return result("wait", ["merge notice running"], due=due)
    return result("merge", ["every merge condition holds and the notice window has passed"],
                  sha=head, method=rules["method"])


def unverified_units(verdict, live):
    """Value units whose destination does not exist yet, as (unit id, destination, why)."""
    seen = live.get("destinations") or {}
    pending = []
    for unit in verdict.get("value_units") or []:
        where, ref = unit["destination"], unit["destination_ref"]
        state = seen.get(ref)
        if where == "retired":
            continue
        if where == "steward-pr" and state != "merged":
            pending.append((unit["id"], where, "the steward pull request that carries it is not merged"))
        elif where == "open-pr" and state not in ("open", "merged"):
            pending.append((unit["id"], where, "the pull request named as its new home is not open"))
        elif where in ("issue-note", "new-issue") and state != "exists":
            pending.append((unit["id"], where, "the note or issue does not exist yet"))
        elif where == "on-main" and state != "on-default":
            pending.append((unit["id"], where, "not verified on the default branch"))
    return pending


def close_path(item, verdict, staleness, proof, live, policy, switches, now, usage):
    steward, rules = policy["steward"], policy["steward"]["close"]
    if switches.get("close") != "true":
        return result("comment-only", ["the close switch is off"])
    if item.get("reopened_after_steward_close") and rules["never_close_again_after_reopen"]:
        return result("hand-to-human", ["a person reopened this item after a steward close; the steward never closes it again"])
    head = live.get("head_sha")
    if staleness.get("head_sha") != head:
        return result("wait", ["the staleness analysis is for an older head"])
    if not live.get("default_sha") or staleness.get("default_sha") != live.get("default_sha"):
        # A revert on the default branch during the notice can undo "already landed".
        return result("wait", ["the staleness analysis is not for today's default branch"])
    cls = verdict.get("class")
    if cls == "already-landed":
        if staleness.get("landed") != "full":
            return result("hand-to-human", ["the verdict says already landed, but merging it would still change the "
                                            "default branch; a person checks what is missing"])
        pending = []
    else:
        if cls == "harmful":
            broken = ((proof or {}).get("merged") or {}).get("result") == "FAIL"
            flagged = any(verdict.get(k) for k in ("restores_removed_code", "contradicts_decision", "reverses_newer_work"))
            if not (broken or flagged or staleness.get("applies") == "conflicts"):
                return result("hand-to-human", ["the verdict says harmful without a failing proof, a conflict or a "
                                                "named decision; a person decides"])
        pending = unverified_units(verdict, live)
    if pending:
        reasons = [f"value unit {uid}: {why}" for uid, _, why in pending]
        if any(where in ("on-main", "open-pr") for _, where, _ in pending):
            # The verdict names a home that the publisher could not find: a person checks, nothing closes.
            return result("hand-to-human", reasons)
        refs = {unit["id"]: unit["destination_ref"] for unit in verdict["value_units"]}
        seen = live.get("destinations") or {}
        needs_pr = any(where == "steward-pr" for _, where, _ in pending)
        if any(where == "steward-pr" and seen.get(refs[uid]) == "open" for uid, where, _ in pending):
            return result("dependent", reasons + ["the source closes only after the steward pull request is merged"])
        if needs_pr:
            if switches.get("salvage_pr") != "true":
                return result("hand-to-human", reasons + ["the salvage switch is off"])
            capped = caps_reached(item["repository"], policy, usage)
            if capped:
                return result("wait", reasons + [capped])
        return result("salvage", reasons, units=[uid for uid, _, _ in pending])
    state, due = notice_state(live, "close", head, steward["notice_hours"]["close"], now,
                              eligible_from(item, policy, "close", now))
    if state == "none":
        return result("notice-close", ["every valuable part has a verified destination; the 48 hour notice starts"])
    if state == "unreadable":
        return result("wait", [UNREADABLE_NOTICE])
    if state == "void":
        return result("comment-only", ["a person commented after the close notice; the notice is void and a new cycle starts"])
    if state == "running":
        return result("wait", ["close notice running"], due=due)
    return result("close", ["every valuable part has a verified destination and the notice window has passed"])


def caps_reached(repo, policy, usage):
    caps = policy["steward"]["caps"]
    if fact_gaps(usage, {"prs_opened_today": int, "open_steward_prs": dict}):
        return "the counters of steward pull requests were not read; no new pull request on an unknown count"
    if usage["prs_opened_today"] >= caps["new_prs_per_day_organization"]:
        return "the daily limit of new steward pull requests is reached"
    if usage["open_steward_prs"].get(repo, 0) >= caps["open_steward_prs_per_repository"]:
        return "the repository already has an open steward pull request"
    return None


def issue_path(item, verdict, live, policy, switches, now, usage):
    steward, rules = policy["steward"], policy["steward"]["close"]
    want, cls = verdict["action"], verdict.get("class")
    if want == "issue-to-pr":
        if switches.get("issue_pr") != "true":
            return result("comment-only", ["the issue-to-PR switch is off"])
        if live.get("open_prs_referencing", 0) > 0:
            return result("dependent", ["an open pull request already works on this issue"])
        capped = caps_reached(item["repository"], policy, usage)
        return result("wait", [capped]) if capped else result("open-steward-pr", ["actionable issue without an implementation"])
    if switches.get("close") != "true":
        return result("comment-only", ["the close switch is off"])
    if item.get("reopened_after_steward_close") and rules["never_close_again_after_reopen"]:
        return result("hand-to-human", ["a person reopened this issue after a steward close; the steward never closes it again"])
    if item.get("hardware_evidence_requested") and rules["issue_with_hardware_evidence_request"] == "never-close":
        return result("hand-to-human", ["the issue asks for hardware evidence; only a person closes it"])
    if cls == "solved-on-main" and not live.get("issue_proof_on_default"):
        return result("hand-to-human", ["the proof named in the verdict was not found on the default branch"])
    if cls == "duplicate":
        # Exactly one value unit names the canonical issue; that issue, and no other, must exist.
        named = [u["destination_ref"] for u in verdict.get("value_units") or [] if u.get("destination") == "issue-note"]
        this = f"{item['repository']}#{item.get('number')}"
        if len(named) != 1 or named[0] == this or (live.get("destinations") or {}).get(named[0]) not in ("open", "exists"):
            return result("hand-to-human", ["the canonical issue named in the verdict was not found"])
    if cls == "obsolete-by-decision" and not verdict.get("register_entries"):
        return result("hand-to-human", ["obsolete by a decision needs the decision reference"])
    # An issue has no head: its notice is bound to the revision (hash of title and body) it was posted for.
    state, due = notice_state(live, "close", live.get("revision"), steward["notice_hours"]["close"], now,
                              eligible_from(item, policy, "close", now))
    if state == "none":
        return result("notice-close", ["the close condition is proven; the 48 hour notice starts"])
    if state == "unreadable":
        return result("wait", [UNREADABLE_NOTICE])
    if state == "void":
        return result("comment-only", ["a person commented after the close notice; the notice is void and a new cycle starts"])
    if state == "running":
        return result("wait", ["close notice running"], due=due)
    return result("close", ["the close condition is proven and the notice window has passed"])


def decide(item, verdict, staleness, proof, live, policy, switches, now, usage=None):
    """The one action allowed for this item now. See the module text for the actions."""
    steward = policy["steward"]
    repo = item.get("repository")
    cfg = policy["repositories"].get(repo)
    if switches.get("master") != "true" or switches.get("enabled") != "true":
        return result("none", ["stopped: HARNESS_ENABLED and AUTOPILOT_ENABLED must both be true"])
    if not cfg or cfg.get("steward") not in ("full", "review"):
        return result("none", ["repository not enrolled for the steward"])
    stopped = {name.strip() for name in str(switches.get("stop_repositories") or "").split(",") if name.strip()}
    if repo in stopped:
        return result("none", ["repository stopped by AUTOPILOT_STOP_REPOS"])
    kind = item.get("kind")
    gaps = fact_gaps(item, dict(ITEM_FACTS, **(PR_FACTS if kind == "pr" else ISSUE_FACTS)))
    if gaps or kind not in ("pr", "issue"):
        # Labels carry the opt-out and the hold; the draft flag and the file list carry the tier.
        return result("wait", ["the inventory record is incomplete (" + ", ".join(gaps or ["kind"])
                               + "); nothing is decided on a partial read"])
    labels = set(item["labels"])
    if "no-ai" in labels:
        return result("none", ["no-ai label"])
    if live.get("state") != "open":
        return result("none", ["the item is not open"])

    seconds = age_seconds(item, now)
    which = band(seconds, policy)
    tier, path_tier, reserved, demoted = effective_tier(item, policy, seconds)
    dry = str(switches.get("stage")) != str(steward["required_stage"]) or switches.get("comment") != "true"

    def done(outcome):
        planned = outcome["action"]
        return dict(outcome, action="none" if dry else planned, planned_action=planned, tier=tier,
                    path_tier=path_tier, demoted=demoted, reserved=bool(reserved),
                    age_days=round(seconds / DAY, 2), band=which, dry_run=dry, proposed=verdict.get("action"))

    if not verdict.get("valid"):
        return done(result("hand-to-human", ["invalid verdict"] + list(verdict.get("errors") or [])[:5]))
    if item["kind"] == "pr" and verdict.get("head_sha") != live.get("head_sha"):
        return done(result("wait", ["the head changed after the verdict; a new cycle is needed"]))
    # openamrobot-ui#116: a review went out five minutes after another person's review of the same
    # head, without reading it. A comment or review by a person after the snapshot is answered in a
    # new cycle; a count that could not be read waits too.
    people = live.get("people_after_snapshot")
    if not isinstance(people, int) or isinstance(people, bool):
        return done(result("wait", ["who commented or reviewed after the snapshot could not be read"]))
    if people:
        return done(result("wait", ["a person commented or reviewed after the snapshot; a new cycle is needed"]))
    # The models judged the title and description of the snapshot (its revision); an edit after it,
    # such as "Safety impact: None" changed to name the E-stop, is judged in a new cycle.
    then, now_text = item.get("revision"), live.get("revision")
    if not isinstance(then, str) or not isinstance(now_text, str) or not then or not now_text:
        return done(result("wait", ["the title and description could not be compared with the snapshot (revision)"]))
    if then != now_text:
        return done(result("wait", ["the title or description changed after the snapshot; a new cycle is needed"]))

    want = verdict["action"]
    review_only = []
    if which == "under-14":
        review_only.append("under 14 days old: review only, the author decides")
    if "hold" in labels:
        review_only.append("hold label")
    protected = list(reserved)
    if not reserved and tier not in steward["autonomous_tiers"]:
        protected.append(f"tier {tier}: the named people decide")
    if cfg["steward"] == "review" or repo in steward["review_only_repositories"]:
        protected.append("review-only repository")
    scanned = (steward.get("reserved") or {}).get("keyword_repositories") or []
    accepted = (steward.get("reserved") or {}).get("safety_map_accepted_repositories") or []
    if repo in scanned and repo not in accepted:
        # Unknown means protected: where file names do not say what is safety logic, the list of
        # reserved paths and keywords counts only once the electrical owner has accepted it.
        protected.append("the safety map of this repository is not accepted yet; until then people decide")

    if want in ("comment-only", "hand-to-human"):
        return done(result(want, ["the verdict asks for it"]))
    if review_only:
        return done(result("comment-only", review_only + protected))
    if want == "keep-open-dependent":
        # A label and a comment only, so it is allowed in every tier: the item is not decidable yet.
        return done(result("dependent", ["waits for: " + ", ".join(verdict.get("depends_on") or [])] + protected))
    if protected:
        stale_days = (steward.get("stale_drafts") or {}).get("min_age_days")
        urgent = bool(reserved) and stale_days is not None and seconds >= stale_days * DAY
        return done(result("hand-to-human", protected, urgent=urgent))
    if item.get("cycles", 0) >= steward["caps"]["cycles_per_episode"] and verdict.get("required_fixes"):
        return done(result("blocked", ["three cycles used and a fix is still required; waiting for new evidence"]))
    gaps = live_gaps(live, LIVE_PATH[want], policy, now) if want in LIVE_PATH else []
    if gaps:
        return done(result("wait", ["live facts incomplete or stale (" + "; ".join(gaps)
                                    + "); nothing is written on a partial read"]))
    if want == "merge":
        return done(merge_path(item, verdict, staleness or {}, proof, live, policy, switches, now, tier, seconds))
    if want in ("close", "salvage-then-close"):
        return done(close_path(item, verdict, staleness or {}, proof, live, policy, switches, now, usage))
    if want in ("issue-close", "issue-to-pr"):
        return done(issue_path(item, verdict, live, policy, switches, now, usage))
    return done(result("hand-to-human", [f"no rule for action {want}"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--input", required=True)
    parser.add_argument("--root", default=str(hl.ROOT))
    args = parser.parse_args(argv)
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    now = parse_time(data["now"]) if data.get("now") else dt.datetime.now(dt.timezone.utc)
    outcome = decide(data["item"], data["verdict"], data.get("staleness"), data.get("proof"), data.get("live") or {},
                     hl.load_policy(Path(args.root)), data.get("switches") or {}, now, data.get("usage"))
    print(json.dumps(outcome, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
