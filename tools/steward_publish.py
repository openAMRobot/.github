#!/usr/bin/env python3
"""Post the steward's review comments: one per item, edited in place. Nothing else.

  steward_publish.py --records DIR --out DIR --run-url URL [--bot LOGIN] [--apply]

Reads the decision records of one run (tools/steward_shadow.py) and posts the judge's comment
where the gate planned an action. It never merges, closes, labels, approves or pushes: the
client that writes refuses every request except creating and editing an issue comment.

Right before each comment the item is read again. Nothing is posted when it is closed, when its
head, title or description changed, when a person commented or reviewed after the snapshot, when
a fact could not be read, or when the repository is stopped or not public.

It writes only with --apply and with HARNESS_ENABLED "true", AUTOPILOT_ENABLED "true",
AUTOPILOT_STAGE "5" and AUTOPILOT_COMMENT "true". Otherwise it prints the plan and sends nothing.
Every item gives one receipt in receipts.json. A failed write is recorded and never tried again
in the same run. Exit status: 0, or 1 when a write failed, or 2 for a wrong setup.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness_gh  # noqa: E402
import harness_lib as hl  # noqa: E402
import steward_inventory as inv  # noqa: E402
import steward_live  # noqa: E402
import steward_models  # noqa: E402
import steward_record  # noqa: E402
import steward_verdict  # noqa: E402

MARKER = "<!-- steward-review head={head} class={cls} cycle={cycle} -->"
SWITCHES = {"HARNESS_ENABLED": "true", "AUTOPILOT_ENABLED": "true", "AUTOPILOT_STAGE": "5", "AUTOPILOT_COMMENT": "true"}
NO_COMMENT = ("none", "wait")          # everything else the gate plans carries the judge's comment
COMMENT_PATHS = {"POST": re.compile(r"/repos/[\w.-]+/[\w.-]+/issues/\d+/comments"),
                 "PATCH": re.compile(r"/repos/[\w.-]+/[\w.-]+/issues/comments/\d+")}
FOOTER = ("\n\n---\nReview by the openAMRobot Steward (three AI models), [run]({run}), of {state}. It can be wrong. "
          "It did not merge, close or change anything: people decide. To get a new review, push a commit or comment.")


TEST_SETUP = (".openamrobot/verify.env", "tools/verify.sh")       # a pull request decides here how its tests run


class CommentsOnly(harness_gh.GitHub):
    """The writing client. The App token could do more; this client cannot."""

    def request(self, method, path, body=None):
        allowed = COMMENT_PATHS.get(method)
        if not allowed or not allowed.fullmatch(path) or set(body or {}) != {"body"}:
            raise PermissionError(f"only issue comments may be written: {method} {path}")
        return super().request(method, path, body)


def step(record, name):
    return next((entry for entry in reversed(record["steps"]) if entry["step"] == name), None)


def tests_line(record):
    """The measured test result, in fixed words: the models do not write it, and no text of a test
    is in it. A failed run gets no count, because a failure can print other counts."""
    if record["item"]["kind"] != "pr":
        return ""
    ran = step(record, "proof")
    if not ran:
        return "\n\n**Tests:** NOT RUN by the Steward for the current merge."
    found = ran["evidence"]["result"]

    def side(name):
        good = found[name]["result"] == "PASS"
        return f"PASS ({found[name]['tests_executed']} tests)" if good else "FAIL"
    text = f"\n\n**Tests**, run by the Steward: default branch {side('default')}, with this pull request merged {side('merged')}."
    default_sha = found.get("default_sha", "")
    if re.fullmatch(r"[0-9a-f]{40}", default_sha):
        text += f" Tested base: `{default_sha[:9]}`."
    if found["merged"]["result"] == "PASS" and found.get("tests_lost"):
        text += f" Tests that ran before and no longer run: {len(found['tests_lost'])}."
    if set(TEST_SETUP) & set(record["facts"].get("files") or []) or record["facts"].get("files_complete") is False:
        text += " This pull request can change how the tests are run, so check that change first."
    return text


def comment_body(record, run_url, blocked=()):
    """The comment, or None with the reason there is none."""
    judge, gate = step(record, "judge"), step(record, "gate")
    if not judge or not gate:
        return None, "not decided in this run"
    if gate["outcome"] in NO_COMMENT:
        return None, f"the gate planned {gate['outcome']}: {'; '.join(gate['reasons'][:2])}"
    answer = judge["evidence"].get("answer") or {}
    text = steward_verdict.safe_comment(answer.get("comment")).strip()
    if not text:
        return None, "the judge gave no comment"
    if steward_models.SECRET.search(text):
        return None, "the comment holds something that looks like a credential"
    state = record["item"]["state_id"]
    marker = MARKER.format(head=state, cls=answer.get("class"), cycle=int(record["facts"].get("cycles") or 0) + 1)
    if not inv.REVIEW_MARKER.fullmatch(marker):
        return None, "the head or the class does not fit the marker"
    what = f"commit {state[:9]}" if record["item"]["kind"] == "pr" else "the issue text at that time"
    body = f"{marker}\n{text}{tests_line(record)}{FOOTER.format(run=run_url, state=what)}"
    normalized = steward_models.squeeze(body)
    if any(term in normalized for term in blocked):
        return None, "the comment contains a confidential term"
    return body, ""


def not_current(gh, org, record):
    """Why the decision may not be posted any more, or an empty string."""
    item, facts = record["item"], record["facts"]
    base = f"/repos/{org}/{item['repository']}"
    if gh.get(base).get("private") is not False:
        return "the repository is not public"
    row = gh.get(f"{base}/{'pulls' if item['kind'] == 'pr' else 'issues'}/{item['number']}")
    if row["state"] != "open":
        return "it is closed"
    if item["kind"] == "pr" and row["head"]["sha"] != item["state_id"]:
        return "the head changed"
    if not facts.get("revision") or inv.revision(row["title"], row.get("body")) != facts["revision"]:
        return "the title or description changed"
    since = step(record, "queue")["at"]           # written just before the snapshot was read
    if steward_live.people_after(gh, base, item, since)["people_after_snapshot"]:
        return "a person commented or reviewed after the snapshot"
    return ""


def publish(record, gh, writer, org, policy, bot, run_url, apply, stopped=(), blocked=()):
    """One item: its receipt."""
    item = record["item"]
    receipt = {"repository": item["repository"], "kind": item["kind"], "number": item["number"], "url": item["url"],
               "state_id": item["state_id"], "result": "skipped", "reason": "", "comment_url": None}
    body, reason = comment_body(record, run_url, blocked)
    if body is None:
        return dict(receipt, reason=reason)
    if item["repository"] not in policy["repositories"] or item["repository"] in stopped:
        return dict(receipt, reason="the repository is stopped or not enrolled")
    base = f"/repos/{org}/{item['repository']}"
    try:
        mine = [comment for comment in gh.every(f"{base}/issues/{item['number']}/comments?per_page=100")
                if hl.is_harness_comment(comment, bot) and inv.REVIEW_MARKER.match(comment.get("body") or "")]
        reason = not_current(gh, org, record)
        if reason:
            return dict(receipt, reason=reason)
    except inv.READ_ERRORS as exc:
        return dict(receipt, reason=f"not read: {type(exc).__name__}")
    receipt.update(action="edit" if mine else "create", body=body)
    if not apply:
        return dict(receipt, result="planned")
    try:
        if mine:
            answer = writer.patch(f"{base}/issues/comments/{mine[-1]['id']}", {"body": body})
        else:
            answer = writer.post(f"{base}/issues/{item['number']}/comments", {"body": body})
    except (RuntimeError, OSError) as exc:
        return dict(receipt, result="failed", reason=f"{type(exc).__name__}: {exc}"[:300])
    return dict(receipt, result="posted", comment_url=answer.get("html_url"))


def summary(receipts, apply):
    lines = ["# Steward review comments", "", "Posted to GitHub." if apply else "Dry run: nothing was written to GitHub.", "",
             "| Item | Result | Why or where |", "|---|---|---|"]
    for row in receipts:
        why = row["comment_url"] or row["reason"] or row.get("action", "")
        lines.append(f"| [{row['repository']} {row['number']}]({row['url']}) | {row['result']} | "
                     f"{steward_verdict.safe_comment(why, 300).replace('|', '/')} |")
    return "\n".join(lines) + "\n"


def main(argv=None, gh=None, writer=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--records", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--run-url", required=True)
    parser.add_argument("--org", default=inv.ORG)
    parser.add_argument("--bot", help="login of the App that posts; it must be the one the inventory looks for")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    policy = hl.load_policy(hl.ROOT)
    bot, off = inv.steward_bot(policy), [name for name, value in SWITCHES.items() if os.environ.get(name) != value]
    apply = args.apply and not off
    if apply and (args.bot or "").lower() != bot.lower():
        # Another login would not find its own comment again and would post a second one.
        print(f"the App posts as {args.bot}, but STEWARD_BOT_NAME is {bot}; nothing was written", file=sys.stderr)
        return 2
    if args.apply and off:
        print(f"dry run, not switched on: {', '.join(off)}", file=sys.stderr)
    try:
        blocked = steward_models.blocked_terms()
    except steward_models.ModelConfigError as exc:
        print(exc, file=sys.stderr)
        return 2
    if apply and not blocked:
        print("STEWARD_BLOCKED_TERMS must be configured before posting", file=sys.stderr)
        return 2
    stopped = {name.strip() for name in os.environ.get("AUTOPILOT_STOP_REPOS", "").split(",") if name.strip()}
    gh, writer = gh or inv.ReadOnly(), writer or (CommentsOnly() if apply else None)
    records = [record for record in steward_record.load(args.records) if step(record, "snapshot")]
    receipts = [publish(record, gh, writer, args.org, policy, bot, args.run_url, apply, stopped, blocked) for record in records]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "receipts.json").write_text(json.dumps(receipts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(summary(receipts, apply))
    return 1 if any(row["result"] == "failed" for row in receipts) else 0


if __name__ == "__main__":
    sys.exit(main())
