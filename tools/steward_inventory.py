#!/usr/bin/env python3
"""The steward's inventory and queue: read every open pull request and issue of the enrolled
repositories, and choose which ones the models look at today. Nothing is written to GitHub:
ReadOnly refuses every method but GET, whatever the token would allow.

A fact that could not be read is left out, never filled with a default; tools/steward_gate.py
then waits (its ITEM_FACTS, PR_FACTS and ISSUE_FACTS name what it needs). Two facts say
"unknown" in words the gate already treats as protected: a file list that GitHub cut has
files_complete false, and a firmware or hardware diff that could not be read has the safety hit
"diff-not-read".

The queue (policy steward.queue): reserved items, tiers C and D and repositories without an
accepted safety map go to the hand-over lane, because the gate hands them to people. Oldest
first inside a lane; reserved items of 21 days or more come first in the hand-over lane. An item
that was judged before comes back only after a new push, a person's activity, a label change or
when it crosses 14 or 30 days.

  steward_inventory.py --out DIR [--repos a,b] [--previous DIR]
Writes DIR/inventory.json, DIR/queue.json and one decision record per item below DIR/records.
--previous is a directory of earlier records (the memory of shadow mode). The exit code is 1
when a repository could not be listed.
"""
import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_pr_evidence as evidence  # noqa: E402
import harness_gh  # noqa: E402
import harness_lib as hl  # noqa: E402
import steward_gate as gate  # noqa: E402
import steward_keywords  # noqa: E402
import steward_record  # noqa: E402

ORG = "openAMRobot"
MAX_FILES = 3000          # the pull request files API never returns more
MAX_LIST = 5000
WORKERS = 8               # items read at the same time; one after the other takes over an hour
READ_ERRORS = (RuntimeError, OSError, ValueError, KeyError, TypeError, AttributeError)
DIFF_NOT_READ = "diff-not-read"
REVIEW_MARKER = re.compile(r"<!-- steward-review head=([0-9a-f]{40,64}) class=([\w-]+) cycle=(\d+) -->")
NOTICE_MARKER = re.compile(r"<!-- steward-notice kind=(merge|close) head=([0-9a-f]{40,64}) -->")
LINKED = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+((?:[\w.-]+/[\w.-]+)?#\d+)", re.I)
# After one of these the conditions of an earlier notice may no longer hold; a new notice is needed.
ELIGIBILITY_EVENTS = ("converted_to_draft", "ready_for_review", "reopened", "base_ref_changed", "head_ref_force_pushed")
HARDWARE = re.compile(r"\b(?:bench|HIL|on the robot)\b", re.I)


def steady(read, failed=lambda answer: False, attempts=4, pause=2):
    """Repeat a read that the network or GitHub dropped. Only GET comes here, so a repeat is
    harmless. An HTTP answer such as 404 or 406 is an answer and is not asked for again."""
    for attempt in range(attempts):
        last = attempt == attempts - 1
        try:
            answer = read()
            if last or not failed(answer):
                return answer
        except OSError as exc:
            if last or (isinstance(exc, urllib.error.HTTPError) and exc.code < 500):
                raise
        time.sleep(pause * 2 ** attempt)


class ReadOnly(harness_gh.GitHub):
    """GET only. After the rate limit is used up every later read fails at once, so that a long
    run ends with records marked incomplete instead of sleeping for an hour."""

    def __init__(self, token=None, transport=None):
        super().__init__(token=token, transport=transport)
        self.exhausted, self.reads, send = False, 0, self.transport

        def guarded(method, url, body):
            if method != "GET":
                raise PermissionError(f"shadow mode is read-only: {method} {url}")
            self._check()
            self.reads += 1
            status, headers, data = steady(lambda: send(method, url, body), lambda answer: answer[0] >= 500)
            low = {str(key).lower(): value for key, value in headers.items()}
            if status == 429 or (status == 403 and str(low.get("x-ratelimit-remaining")) == "0"):
                self.exhausted = True
                self._check()
            return status, headers, data
        self.transport = guarded

    def _check(self):
        if self.exhausted:
            raise RuntimeError("GitHub rate limit used up")

    def request(self, method, path, body=None):
        if method != "GET":
            raise PermissionError(f"shadow mode is read-only: {method} {path}")
        return super().request(method, path, body)

    def download(self, url, accept="application/vnd.github+json"):
        self._check()
        self.reads += 1
        fetch = super().download
        return steady(lambda: fetch(url, accept))

    def every(self, path, limit=MAX_LIST):
        """Every entry of a list, or an error: a cut list is never returned as a whole one."""
        rows = self.paged(path, limit=limit)
        if len(rows) >= limit:
            raise RuntimeError(f"GET {path}: the list reached {limit} entries and may be cut")
        return rows


def is_person(user):
    """A deleted account (null) counts as a person."""
    return (user or {}).get("type") != "Bot"


def steward_bot(policy):
    return os.environ.get("STEWARD_BOT_NAME") or policy["steward"]["identities"]["steward_bot_default"]


def revision(title, body):
    return hashlib.sha256(f"{title or ''}\n{body or ''}".encode()).hexdigest()


def ai_disclosed(body):
    text = evidence.find(evidence.sections(body), "AI disclosure")
    return bool(text and text.strip() and not evidence.NONE.match(text))


def hardware_requested(labels, body):
    secs = evidence.sections(body)
    criteria = " ".join(text for name, text in secs.items() if "acceptance criteria" in name)
    return "needs-human:hardware" in labels or bool(HARDWARE.search(criteria))


def comment_facts(comments, bot):
    """What the steward said before. Only a comment by the steward's bot counts as its own."""
    cycles, review, notice = 0, None, None
    for comment in sorted(comments, key=lambda c: c["created_at"]):
        if not hl.is_harness_comment(comment, bot):
            continue
        body = comment.get("body") or ""
        match = REVIEW_MARKER.search(body)
        if match:     # the review comment is edited in place, so its last edit is the review time
            cycles = max(cycles, int(match.group(3)))
            review = {"state_id": match.group(1), "at": comment.get("updated_at") or comment["created_at"]}
        match = NOTICE_MARKER.search(body)
        if match and comment.get("updated_at") in (None, comment["created_at"]):
            # An edited comment could carry a new head under an old time, so it is no notice.
            notice = {"kind": match.group(1), "head_sha": match.group(2), "created_at": comment["created_at"]}
    return {"cycles": cycles, "notice": notice, "last_review": review}


def reopened_after_close(events, bot):
    closed = False
    for event in sorted(events, key=lambda e: e["created_at"]):
        actor = event.get("actor") or {}
        if event["event"] == "closed":
            closed = actor.get("login", "").lower() == bot.lower()
        elif event["event"] == "reopened" and closed and is_person(actor):
            return True
    return False


def newest(times):
    return max(times, key=gate.parse_time, default=None)


def attempt(errors, what, read):
    """The answer of a read, or None with the reason in errors."""
    try:
        return read()
    except READ_ERRORS as exc:
        errors.append(f"{what}: {type(exc).__name__}: {exc}"[:300])
        return None


class Reader:
    """Collects the facts of one item. A read that fails leaves its facts out and says why."""

    def __init__(self, gh, policy, org, bot):
        self.gh, self.policy, self.org, self.bot = gh, policy, org, bot
        self.write_access = {}

    def has_write(self, repo, login):
        """True or False as GitHub says; None when the token may not ask. The gate accepts only True."""
        key = (repo, login)
        if key not in self.write_access:
            try:
                answer = self.gh.get(f"/repos/{self.org}/{repo}/collaborators/{login}/permission")
                self.write_access[key] = answer["permission"] in ("admin", "maintain", "write")
            except READ_ERRORS:
                self.write_access[key] = None
        return self.write_access[key]

    def history(self, item, errors, previous):
        base = f"/repos/{self.org}/{item['repository']}"
        number, times = item["number"], []

        def comments():
            rows = self.gh.every(f"{base}/issues/{number}/comments?per_page=100")
            return comment_facts(rows, self.bot), [c["created_at"] for c in rows if is_person(c.get("user"))]

        def events():
            rows = self.gh.every(f"{base}/issues/{number}/events?per_page=100")
            labels = [e["created_at"] for e in rows if e["event"] in ("labeled", "unlabeled")
                      and (e.get("actor") or {}).get("login", "").lower() != self.bot.lower()]
            changes = [e["created_at"] for e in rows if e["event"] in ELIGIBILITY_EVENTS]
            return {"reopened_after_steward_close": reopened_after_close(rows, self.bot),
                    "labels_changed_at": newest(labels), "eligibility_changed_at": newest(changes)}

        def reviews():
            rows = self.gh.every(f"{base}/pulls/{number}/reviews?per_page=100")
            lines = self.gh.every(f"{base}/pulls/{number}/comments?per_page=100")
            return ([r["submitted_at"] for r in rows if is_person(r.get("user")) and r.get("submitted_at")]
                    + [c["created_at"] for c in lines if is_person(c.get("user"))])

        found = attempt(errors, "comments", comments)
        if found:
            item.update(found[0])
            times += found[1]
        item.update(attempt(errors, "events", events) or {})
        earlier = [r for r in (item.get("last_review"), previous) if r]
        if earlier:
            item["last_review"] = max(earlier, key=lambda r: gate.parse_time(r["at"]))
        if item["kind"] == "pr" and (item.get("last_review") or item.get("notice")):
            more = attempt(errors, "reviews", reviews)     # only needed to see what is new since then
            found = found if more is not None else None
            times += more or []
        if found:
            item["person_active_at"] = newest(times)
            if item.get("notice"):
                start = gate.parse_time(item["notice"]["created_at"])
                item["human_comments_after_notice"] = sum(gate.parse_time(t) > start for t in times)

    def files(self, repo, number, expected):
        rows = self.gh.paged(f"/repos/{self.org}/{repo}/pulls/{number}/files?per_page=100", limit=MAX_FILES)
        paths = {name for row in rows for name in (row["filename"], row.get("previous_filename")) if name}
        return {"files": sorted(paths), "files_complete": len(rows) < MAX_FILES and len(rows) == expected}

    def safety_hits(self, repo, number):
        url = f"{harness_gh.API}/repos/{self.org}/{repo}/pulls/{number}"
        text = self.gh.download(url, accept="application/vnd.github.diff").decode("utf-8", errors="replace")
        return steward_keywords.summary(steward_keywords.hits(text))

    def pull(self, repo, number, previous=None):
        errors, item = [], {"repository": repo, "kind": "pr", "number": number}

        def detail():
            pr = self.gh.get(f"/repos/{self.org}/{repo}/pulls/{number}")
            base, head = pr["base"], pr["head"]
            return {"created_at": pr["created_at"], "labels": [label["name"] for label in pr["labels"]],
                    "title": pr["title"], "url": pr["html_url"], "draft": pr["draft"],
                    "revision": revision(pr["title"], pr.get("body")),
                    "author": (pr.get("user") or {}).get("login") or "ghost",
                    "author_association": pr.get("author_association"), "ai_disclosed": ai_disclosed(pr.get("body")),
                    "head_sha": head["sha"], "base_ref": base["ref"], "default_branch": base["repo"]["default_branch"],
                    "fork": ((head.get("repo") or {}).get("full_name") or "").lower() != base["repo"]["full_name"].lower(),
                    "linked_issues": sorted(set(LINKED.findall(pr.get("body") or "")))}, pr["changed_files"]

        found = attempt(errors, "pull request", detail)
        if found is None:
            return item, errors
        item.update(found[0])
        item.update(attempt(errors, "files", lambda: self.files(repo, number, found[1])) or {})
        item["author_has_write"] = self.has_write(repo, item["author"])
        if repo in (self.policy["steward"]["reserved"].get("keyword_repositories") or []):
            hits = attempt(errors, "diff", lambda: self.safety_hits(repo, number))
            item["safety_hits"] = [DIFF_NOT_READ] if hits is None else hits
        self.history(item, errors, previous)
        return item, errors

    def issue(self, repo, row, previous=None):
        errors, item = [], {"repository": repo, "kind": "issue", "number": row["number"]}

        def detail():
            labels = [label["name"] for label in row["labels"]]
            return {"created_at": row["created_at"], "labels": labels, "title": row["title"], "url": row["html_url"],
                    "author": (row.get("user") or {}).get("login") or "ghost",
                    "revision": revision(row["title"], row.get("body")),
                    "hardware_evidence_requested": hardware_requested(labels, row.get("body"))}
        item.update(attempt(errors, "issue", detail) or {})
        self.history(item, errors, previous)
        return item, errors


def missing_facts(item):
    facts = dict(gate.ITEM_FACTS, **(gate.PR_FACTS if item["kind"] == "pr" else gate.ISSUE_FACTS))
    state = "head_sha" if item["kind"] == "pr" else "revision"
    return gate.fact_gaps(item, dict(facts, **{state: str}))


def inventory(policy, gh, org, now, repositories=None, previous=None):
    """{"read_at", "complete", "failed_repositories", "entries": [{"item", "missing", "errors"}]}"""
    enrolled = [repo for repo, cfg in policy["repositories"].items() if cfg.get("steward") in ("full", "review")]
    unknown = sorted(set(repositories or []) - set(enrolled))
    if unknown:
        raise ValueError(f"not enrolled for the steward: {', '.join(unknown)}")
    reader, previous = Reader(gh, policy, org, steward_bot(policy)), previous or {}
    entries, failed = [], {}
    for repo in repositories or enrolled:
        try:
            # The issues list holds pull requests too; one list means no item falls between two reads.
            rows = gh.every(f"/repos/{org}/{repo}/issues?state=open&sort=created&direction=asc&per_page=100")
        except READ_ERRORS as exc:
            failed[repo] = str(exc)[:300]
            continue

        def entry(row, repo=repo):
            before = previous.get((repo, row["number"]))
            item, errors = (reader.pull(repo, row["number"], before) if "pull_request" in row
                            else reader.issue(repo, row, before))
            return {"item": item, "missing": missing_facts(item), "errors": errors}

        with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
            entries += pool.map(entry, rows)          # keeps the order of the list
    return {"read_at": steward_record.stamp(now), "failed_repositories": failed, "entries": entries,
            "complete": not failed and not any(entry["missing"] or entry["errors"] for entry in entries)}


def held_numbers(policy):
    """{(repository, number)} of steward.queue.hold_lists: [{repository: NAME, numbers: [N, ...]}]."""
    out = set()
    for entry in policy["steward"]["queue"].get("hold_lists") or []:
        if not isinstance(entry, dict) or not entry.get("repository") or not isinstance(entry.get("numbers"), list):
            raise ValueError(f"steward.queue.hold_lists: expected repository and numbers, got {entry!r}")
        out |= {(entry["repository"], int(number)) for number in entry["numbers"]}
    return out


def wake_reasons(item, policy, now):
    """Why an item the models judged before is looked at again, or an empty list. An item that
    was never judged is always looked at."""
    last = item.get("last_review")
    if not last:
        return ["never judged"]
    since, reasons = gate.parse_time(last["at"]), []
    if last["state_id"] != item.get("head_sha" if item["kind"] == "pr" else "revision"):
        reasons.append("new push" if item["kind"] == "pr" else "title or text changed")
    elif item["kind"] == "pr" and last.get("revision") and last["revision"] != item.get("revision"):
        reasons.append("title or text changed")
    for fact, text in (("person_active_at", "a person commented or reviewed"), ("labels_changed_at", "labels changed")):
        if fact not in item:
            reasons.append(f"{fact} could not be read")
        elif item[fact] and gate.parse_time(item[fact]) > since:
            reasons.append(text)
    if gate.band(gate.age_seconds(item, since), policy) != gate.band(gate.age_seconds(item, now), policy):
        reasons.append("crossed an age limit")
    return reasons


def handover_reasons(item, policy, now):
    """Why the gate would hand this pull request to people whatever the models say."""
    steward, repo = policy["steward"], item["repository"]
    tier, _, reserved, _ = gate.effective_tier(item, policy, gate.age_seconds(item, now))
    reasons = list(reserved)
    if tier not in steward["autonomous_tiers"]:
        reasons.append(f"tier {tier}")
    if policy["repositories"][repo]["steward"] == "review" or repo in steward["review_only_repositories"]:
        reasons.append("review-only repository")
    if (repo in (steward["reserved"].get("keyword_repositories") or [])
            and repo not in (steward["reserved"].get("safety_map_accepted_repositories") or [])):
        reasons.append("safety map not accepted yet")
    return tier, bool(reserved), reasons


def classify(item, policy, now):
    """(group, urgent, tier, reasons). The group is a lane name or a name of steward.queue.then."""
    age = gate.age_seconds(item, now)
    if item["kind"] == "issue":
        lane = next(l for l in policy["steward"]["queue"]["lanes"] if l["kind"] == "issue")
        tier = gate.item_tier(item, policy)
        return (lane["name"] if age >= lane["min_age_days"] * gate.DAY else "issue-under-14-days"), False, tier, []
    tier, reserved, reasons = handover_reasons(item, policy, now)
    urgent = reserved and age >= policy["steward"]["stale_drafts"]["min_age_days"] * gate.DAY
    lanes = [l for l in policy["steward"]["queue"]["lanes"] if l["kind"] == "pr"]
    autonomous = set(policy["steward"]["autonomous_tiers"])
    lane = next(l for l in lanes if bool(set(l["tiers"]) & autonomous) == (not reasons))
    if urgent or age >= lane["min_age_days"] * gate.DAY:
        return lane["name"], urgent, tier, reasons
    young = age < policy["steward"]["age_bands"]["review_only_under_days"] * gate.DAY
    return ("pr-under-14-days" if young else "pr-14-to-30-days-c-d"), urgent, tier, reasons


def build_queue(entries, policy, now, stopped=()):
    """One decision per entry, in the order of the entries: {"repository", "number", "kind",
    "outcome": queued | waiting | unchanged | excluded | incomplete, "group", "position", "tier", "reasons"}."""
    queue, held = policy["steward"]["queue"], held_numbers(policy)
    cap = policy["steward"]["caps"]["reviewed_items_per_day"]
    decisions, groups = [], {}
    for entry in entries:
        item = entry["item"]
        decision = {"repository": item["repository"], "number": item["number"], "kind": item["kind"],
                    "outcome": "excluded", "group": None, "position": None, "tier": None, "reasons": []}
        decisions.append(decision)
        if item["repository"] in stopped:
            decision["reasons"] = ["repository stopped by AUTOPILOT_STOP_REPOS"]
        elif (item["repository"], item["number"]) in held:
            decision["reasons"] = ["on a hold list"]
        elif entry["missing"]:
            decision.update(outcome="incomplete", reasons=["not read: " + ", ".join(entry["missing"])])
        elif {"no-ai", "hold"} & set(item["labels"]):
            decision["reasons"] = [f"label {name}" for name in sorted({"no-ai", "hold"} & set(item["labels"]))]
        else:
            wake = wake_reasons(item, policy, now)
            group, urgent, tier, reasons = classify(item, policy, now)
            decision.update(group=group, tier=tier)
            if not wake:
                decision.update(outcome="unchanged", reasons=["judged before and nothing changed since"])
                continue
            decision.update(outcome="waiting", reasons=wake + reasons)
            order = (not urgent, gate.parse_time(item["created_at"]), item["repository"], item["number"])
            groups.setdefault(group, []).append((order, decision))
    for members in groups.values():
        members.sort(key=lambda member: member[0])
    chosen = []

    def take(name, count):
        members = groups.get(name, [])
        count = max(0, min(count, cap - len(chosen)))
        chosen.extend(decision for _, decision in members[:count])
        del members[:count]

    for lane in queue["lanes"]:
        take(lane["name"], lane["share"])
    for name in [lane["name"] for lane in queue["lanes"]] + list(queue["then"]):      # unused shares pass on
        take(name, cap)
    for position, decision in enumerate(chosen, 1):
        decision.update(outcome="queued", position=position)
    for decision in decisions:
        if decision["outcome"] == "waiting":
            decision["reasons"].append(f"today's limit of {cap} items is used")
    return decisions


def records(result, decisions, run, now):
    out = []
    for entry, decision in zip(result["entries"], decisions):
        record = steward_record.new(run, entry["item"], entry["missing"], entry["errors"])
        steward_record.add_step(record, "queue", decision["outcome"], decision["reasons"], now,
                                group=decision["group"], position=decision["position"], tier=decision["tier"])
        out.append(record)
    return out


def main(argv=None, gh=None, now=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True)
    parser.add_argument("--org", default=ORG)
    parser.add_argument("--repos", default="", help="comma-separated; default: every enrolled repository")
    parser.add_argument("--previous", help="directory of earlier decision records")
    parser.add_argument("--root", default=str(hl.ROOT))
    args = parser.parse_args(argv)
    now, gh = now or dt.datetime.now(dt.timezone.utc), gh or ReadOnly()
    policy = hl.load_policy(Path(args.root))
    previous = steward_record.last_judged(steward_record.load(args.previous)) if args.previous else {}
    names = [name.strip() for name in args.repos.split(",") if name.strip()]
    stopped = {name.strip() for name in os.environ.get("AUTOPILOT_STOP_REPOS", "").split(",") if name.strip()}
    result = inventory(policy, gh, args.org, now, names, previous)
    decisions = build_queue(result["entries"], policy, now, stopped)
    run, out = steward_record.run_info(now, root=args.root), Path(args.out)
    for record in records(result, decisions, run, now):
        steward_record.save(record, out / "records")
    (out / "inventory.json").parent.mkdir(parents=True, exist_ok=True)
    (out / "inventory.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    (out / "queue.json").write_text(json.dumps(decisions, indent=2) + "\n", encoding="utf-8")
    counts = {}
    for decision in decisions:
        counts[decision["outcome"]] = counts.get(decision["outcome"], 0) + 1
    print(json.dumps({"run": run["id"], "items": len(decisions), "outcomes": counts, "complete": result["complete"],
                      "failed_repositories": result["failed_repositories"], "reads": getattr(gh, "reads", None)}, indent=2))
    return 1 if result["failed_repositories"] else 0


if __name__ == "__main__":
    sys.exit(main())
