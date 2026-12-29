#!/usr/bin/env python3
"""The shadow run: take today's queue through the three models and the gate, write down what the
steward would have done, and do nothing.

  steward_shadow.py --run DIR --clones DIR [--previous DIR] [--limit N]
                    [--minutes N] [--prepare-only]

DIR is the folder that steward_inventory.py and steward_context.py filled (inventory.json,
queue.json, context/). For each queued item: the frozen snapshot (steward_snapshot), the models
(steward_review.run_cycle), the live facts (steward_live), the gate (steward_gate.decide), and one
decision record, saved before the next item starts. Also written: DIR/snapshots/ with the exact
text the models read, and DIR/shadow_report.md for people.

--prepare-only builds the snapshots and says how large they are. No model is called and no
decision is recorded.

Nothing is written to GitHub, whatever the variables say: the client refuses every method but GET,
the gate runs at stage 0, and a record with an executed action cannot be saved. The action
switches are all on for the gate, so that "planned" shows what the rules would allow, tiers A
and B included. The stops are real. No model is called without HARNESS_ENABLED and
AUTOPILOT_ENABLED both "true", without a spending limit, prices and a ledger
(tools/steward_budget.py), or without the list of confidential names (STEWARD_BLOCKED_TERMS).
Repositories in AUTOPILOT_STOP_REPOS are left alone.

The run ends when a model provider is down, when the spending limit refuses a call, or when
--minutes have passed (an item that has started is finished). What was not reached comes back with
the next queue.
"""
import argparse
import collections
import datetime as dt
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness_lib as hl  # noqa: E402
import steward_budget  # noqa: E402
import steward_gate as gate  # noqa: E402
import steward_inventory as inv  # noqa: E402
import steward_live  # noqa: E402
import steward_models  # noqa: E402
import steward_record as rec  # noqa: E402
import steward_review as review  # noqa: E402
import steward_run  # noqa: E402
import steward_snapshot as snap  # noqa: E402
import steward_verdict  # noqa: E402

SHADOW = {"master": "true", "enabled": "true", "stage": "0", "comment": "true", "close": "true", "merge": "AB",
          "salvage_pr": "true", "issue_pr": "true"}
ENDS = {"paused": "a model provider failed", "budget": "the spending limit refused a call"}
STEPS = {"reviewer": "review", "verifier": "verify", "judge": "judge"}


def utc_now():
    return dt.datetime.now(dt.timezone.utc)


def work_list(decisions, stopped=(), limit=None):
    """The queued items, with a limit the first ones of the queue. Items of one repository follow each other, because the models cache the
    repository's text; repositories keep the order of their first item in the queue."""
    queued = sorted((d for d in decisions if d["outcome"] == "queued" and d["repository"] not in stopped),
                    key=lambda decision: decision["position"])[:limit]
    order = {}
    for decision in queued:
        order.setdefault(decision["repository"], len(order))
    return sorted(queued, key=lambda decision: (order[decision["repository"]], decision["position"]))


def read_proofs(folder):
    """{(repository, number): proof} from the files of the proof job (tools/steward_prove.py)."""
    found = {}
    for path in sorted(Path(folder).rglob("proof-*.json")) if folder else []:
        proof = json.loads(path.read_text(encoding="utf-8"))
        found[proof["repository"], proof["number"]] = proof
    return found


def add_models(record, cycle, now):
    """One step per model that was asked, with its answer and its receipts. The last step carries
    the outcome of the cycle. A hand-over without a judge's answer (an invalid answer, a refusal)
    is still a judgement: the item is not asked about again until it changes."""
    answers = {"reviewer": cycle["review"], "verifier": cycle["verification"], "judge": cycle["verdict"]}
    for role, step in STEPS.items():
        calls = [call for call in cycle["calls"] if call["role"] == role]
        if calls or (role == "judge" and cycle["verdict"]):
            good = role != "judge" and answers[role] is not None
            rec.add_step(record, step, "ok" if good else cycle["outcome"],
                         [] if good or not cycle["reason"] else [cycle["reason"]], now, answer=answers[role], calls=calls)
    if not cycle["calls"] and not cycle["verdict"]:
        rec.add_step(record, "review", cycle["outcome"], [cycle["reason"]], now)


class Run:
    def __init__(self, gh, org, policy, folder, clones, caller, now, clock=utc_now, root=hl.ROOT, proofs=None):
        self.gh, self.org, self.policy, self.folder, self.clones = gh, org, policy, Path(folder), Path(clones)
        self.caller, self.clock, self.root = caller, clock, root
        self.entries = json.loads((self.folder / "inventory.json").read_text(encoding="utf-8"))["entries"]
        self.info = rec.run_info(now, f"{now.strftime('%Y%m%dT%H%M%SZ')}-shadow", root)
        self.packs, self.proofs = {}, read_proofs(proofs)

    def items(self, repo):
        return [entry["item"] for entry in self.entries if entry["item"]["repository"] == repo]

    def pack(self, repo):
        if repo not in self.packs:
            path = self.folder / "context" / f"context-{repo}.json"
            self.packs[repo] = json.loads(path.read_text(encoding="utf-8"))
        return self.packs[repo]

    def clone(self, repo):
        return self.clones / f"{repo}.bare"

    def proof(self, item):
        """Only report evidence for the head and default branch fetched by this review."""
        found = self.proofs.get((item["repository"], item["number"]))
        if not found or item["kind"] != "pr" or found["head_sha"] != item["head_sha"]:
            return None
        default_sha = self.pack(item["repository"]).get("default_sha")
        return found if default_sha and found.get("default_sha") == default_sha else None

    def start(self, decision):
        entry = next(entry for entry in self.entries if entry["item"]["repository"] == decision["repository"]
                     and entry["item"]["number"] == decision["number"])
        record = rec.new(self.info, entry["item"], entry["missing"], entry["errors"])
        rec.add_step(record, "queue", decision["outcome"], decision["reasons"], self.clock(), group=decision["group"],
                     position=decision["position"], tier=decision["tier"])
        return entry["item"], record

    def snapshot(self, item, record):
        """The snapshot, or None with the reason in the record."""
        try:
            found = snap.build(self.gh, self.org, item, self.pack(item["repository"]), self.clone(item["repository"]),
                               self.policy, self.items(item["repository"]), self.clock(), self.root, proof=self.proof(item))
        except snap.Changed as exc:
            rec.add_step(record, "snapshot", "changed", [exc], self.clock())
            return None
        except inv.READ_ERRORS as exc:
            rec.add_step(record, "snapshot", "not-read", [f"{type(exc).__name__}: {exc}"[:300]], self.clock())
            return None
        text = json.dumps(found, indent=2, ensure_ascii=False) + "\n"
        path = self.folder / "snapshots" / self.info["id"] / f"{item['kind']}-{item['repository']}-{item['number']}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        rec.add_step(record, "snapshot", "frozen", [], self.clock(), sha256=hashlib.sha256(text.encode()).hexdigest(),
                     estimated_tokens=review.estimate_tokens(found["corpus"]), file=str(path.relative_to(self.folder)))
        return found

    def decide(self, item, cycle, record, frozen=None):
        """Live facts and gate. A failed read plans nothing; the models' answers stay recorded.
        `frozen` is when the snapshot was read: a person's comment or review after it makes the gate wait."""
        repo, verdict, now = item["repository"], cycle["verdict"], self.clock()
        live = steward_live.read(self.gh, self.org, item, verdict, self.clone(repo), self.policy, self.items(repo), now,
                                 self.root, since=frozen)
        live["panel"] = cycle["panel"]
        if "state" not in live:
            outcome = {"action": "none", "planned_action": "wait", "reasons": ["the state of the item could not be read"]}
        else:
            switches = dict(SHADOW, stop_repositories=os.environ.get("AUTOPILOT_STOP_REPOS", ""))
            staleness = (self.pack(repo).get("staleness") or {}).get(str(item["number"]))
            outcome = gate.decide(item, verdict, staleness, self.proof(item), live, self.policy, switches, now,
                                  steward_live.usage(self.entries, self.policy, now))
        rec.add_gate(record, dict(outcome, live=live), now)

    def judge(self, decision):
        """One item from snapshot to saved record: (record, cycle outcome or None)."""
        item, record = self.start(decision)
        found = self.proof(item)
        if found:
            rec.add_step(record, "proof", "ran", [], self.clock(), result=found)
        frozen = rec.stamp(self.clock())
        snapshot, cycle = self.snapshot(item, record), None
        if snapshot is not None:
            cycle = review.run_cycle(snapshot, self.policy, self.caller,
                                     purpose=f"shadow:{item['repository']}#{item['number']}")
            add_models(record, cycle, self.clock())
            if cycle["verdict"] is not None:
                self.decide(item, cycle, record, frozen)
        rec.save(record, self.folder / "records")
        return record, cycle["outcome"] if cycle else None


def proposal(record):
    """What the judge asked for, before the gate."""
    for step in record["steps"]:
        if step["step"] == "judge":
            return (step["evidence"]["answer"] or {}).get("action", "none")
    return "not judged"


def cell(text):
    """Text from outside, made safe for a table cell: no mention, no markup, one line."""
    text = steward_verdict.safe_comment(str(text), 400).replace("|", "/").replace("<", "(").replace(">", ")")
    return " ".join(text.split())


def report(records, left, stopped=None):
    """Markdown for people. Titles and reasons come from outside, so they cannot mention or format."""
    planned = collections.Counter(record["result"]["planned_action"] or "not judged" for record in records)
    cost = sum(call["usd"] for record in records for step in record["steps"] for call in step["evidence"].get("calls", []))
    lines = ["# Steward shadow run", "", "Nothing was written to GitHub. This is what the steward would have done.", "",
             f"Items: {len(records)}. Model cost: {cost:.2f} USD. " + ", ".join(f"{name}: {count}" for name, count in
                                                                                sorted(planned.items())), ""]
    if left:
        lines += [f"Stopped early ({cell(stopped or 'unknown reason')}): {left} queued items were not reached.", ""]
    lines += ["| Item | Title | Models propose | Rules would allow | Why |", "|---|---|---|---|---|"]
    for record in records:
        item, last = record["item"], record["steps"][-1]
        lines.append(f"| [{item['repository']} {item['number']}]({item['url']}) | {cell(record['facts'].get('title', ''))} | "
                     f"{proposal(record)} | {record['result']['planned_action'] or 'nothing'} | {cell('; '.join(last['reasons'][:3]))} |")
    return "\n".join(lines) + "\n"


def main(argv=None, gh=None, client=None, clock=utc_now):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True)
    parser.add_argument("--clones", required=True)
    parser.add_argument("--proofs", help="folder with the proof-*.json files of the proof job")
    parser.add_argument("--limit", type=int, help="judge at most this many items")
    parser.add_argument("--minutes", type=float, help="start no new item after this many minutes")
    parser.add_argument("--org", default=inv.ORG)
    parser.add_argument("--root", default=str(hl.ROOT))
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args(argv)
    now, policy, gh = clock(), hl.load_policy(Path(args.root)), gh or inv.ReadOnly()
    stopped = {name.strip() for name in os.environ.get("AUTOPILOT_STOP_REPOS", "").split(",") if name.strip()}
    work = work_list(json.loads((Path(args.run) / "queue.json").read_text(encoding="utf-8")), stopped, args.limit)
    if args.prepare_only:
        run = Run(gh, args.org, policy, args.run, args.clones, None, now, clock, args.root, args.proofs)
        sizes = []
        for decision in work:
            item, record = run.start(decision)
            run.snapshot(item, record)
            step = record["steps"][-1]
            sizes.append({"repository": item["repository"], "kind": item["kind"], "number": item["number"],
                          "outcome": step["outcome"], "reasons": step["reasons"],
                          "estimated_tokens": step["evidence"].get("estimated_tokens")})
        print(json.dumps({"prepared": sizes}, indent=2))
        return 0 if all(size["outcome"] != "not-read" for size in sizes) else 1
    if os.environ.get("HARNESS_ENABLED") != "true" or os.environ.get("AUTOPILOT_ENABLED") != "true":
        print("stopped: HARNESS_ENABLED and AUTOPILOT_ENABLED must both be true; no model was called", file=sys.stderr)
        return 3
    try:
        blocked = steward_models.blocked_terms()
        if not blocked:
            raise steward_models.ModelConfigError("STEWARD_BLOCKED_TERMS is empty: the confidential names are not known")
        region = policy["steward"]["models"]["region"]
        if os.environ.get("AWS_REGION") != region:
            raise steward_models.ModelConfigError(f"AWS_REGION must be {region}")
        caller = steward_run.build(Path(args.run) / "evidence.jsonl", client)
        caller.ledger.status()                         # a missing or unreadable ledger stops here
    except (steward_budget.BudgetError, steward_models.ModelConfigError) as exc:
        print(f"no model was called; {exc}", file=sys.stderr)
        return 3
    run = Run(gh, args.org, policy, args.run, args.clones, caller, now, clock, args.root, args.proofs)
    done, left, stopped = [], 0, None
    for position, decision in enumerate(work):
        if args.minutes and (clock() - now).total_seconds() >= args.minutes * 60:
            left, stopped = len(work) - position, "time is up"
            break
        record, outcome = run.judge(decision)
        done.append(record)
        if outcome in ENDS:
            left, stopped = len(work) - position - 1, ENDS[outcome]
            break
    (Path(args.run) / "shadow_report.md").write_text(report(done, left, stopped), encoding="utf-8")
    print(json.dumps({"run": run.info["id"], "items": len(done), "not_reached": left, "stopped": stopped,
                      "ledger": caller.ledger.status(),
                      "planned": dict(collections.Counter(r["result"]["planned_action"] or "not judged" for r in done))},
                     indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
