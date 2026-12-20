#!/usr/bin/env python3
"""The steward's decision record: one JSON file per item and run that says what was read, what
each step concluded and why, and which action the gate would have taken.

Only shadow mode exists: harness/steward/decision_record.schema.json accepts the mode "shadow"
and the executed action "none", so a record that claims a write cannot be saved. Allowing
anything else is a reviewed change of that schema. A saved record is never overwritten.

The records are also the steward's memory in shadow mode. No comment is posted, so nothing on
GitHub says that an item was judged; last_judged() reads it from the earlier records.

  steward_record.py DIR        validate every record below DIR and print a count per planned action
"""
import argparse
import collections
import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import steward_verdict  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "harness" / "steward" / "decision_record.schema.json"


def stamp(now):
    return now.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_info(now, run_id=None, root=ROOT):
    """Identity of a run: which code and which policy decided. Uncommitted code is marked."""
    def git(*args):
        done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
        return done.stdout.strip() if done.returncode == 0 else None

    sha, dirty = git("rev-parse", "HEAD"), git("status", "--porcelain")
    policy = (Path(root) / "harness" / "policy.yaml").read_bytes()
    return {"id": run_id or now.astimezone(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ"), "started_at": stamp(now),
            "code_sha": (sha or "unknown") + ("-dirty" if dirty else ""),
            "policy_sha256": hashlib.sha256(policy).hexdigest()}


def new(run, item, missing=(), errors=()):
    """state_id is what a decision is bound to: the head SHA, or for an issue its revision."""
    state = item.get("head_sha") if item["kind"] == "pr" else item.get("revision")
    return {"schema_version": 1, "record_id": f"{run['id']}/{item['repository']}#{item['number']}",
            "run": dict(run), "mode": "shadow",
            "item": {"repository": item["repository"], "kind": item["kind"], "number": item["number"],
                     "state_id": state, "url": item.get("url", "")},
            "facts": dict(item), "facts_missing": list(missing), "read_errors": list(errors), "steps": [],
            "result": {"planned_action": None, "executed_action": "none"}}


def add_step(record, step, outcome, reasons, now, **evidence):
    record["steps"].append({"step": step, "at": stamp(now), "outcome": outcome,
                            "reasons": [str(reason) for reason in reasons], "evidence": evidence})
    return record


def add_gate(record, outcome, now):
    """The gate's answer (steward_gate.decide). An action that would write refuses the record."""
    if outcome["action"] not in ("none", "wait"):
        raise ValueError(f"shadow mode, but the gate allows {outcome['action']}: check AUTOPILOT_STAGE")
    planned = outcome.get("planned_action", outcome["action"])
    details = {key: value for key, value in outcome.items() if key not in ("action", "planned_action", "reasons")}
    add_step(record, "gate", planned, outcome["reasons"], now, **details)
    record["result"]["planned_action"] = planned
    return record


def problems(record):
    return steward_verdict.check_schema(record, json.loads(SCHEMA_PATH.read_text(encoding="utf-8")), "record")


def save(record, directory):
    """Write the record once. The name starts with the kind: repository .github would otherwise
    give a hidden file, which the artifact upload leaves out."""
    errors = problems(record)
    if errors:
        raise ValueError("; ".join(errors))
    item = record["item"]
    path = Path(directory) / record["run"]["id"] / f"{item['kind']}-{item['repository']}-{item['number']}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "x", encoding="utf-8") as handle:
        handle.write(json.dumps(record, indent=2, sort_keys=True) + "\n")
    return path


def load(directory):
    """Every record below the directory, oldest run first. An invalid file is an error: a gap in
    the history must not look like an item that was never judged."""
    out = []
    for path in sorted(Path(directory).rglob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        errors = problems(record)
        if errors:
            raise ValueError(f"{path}: {'; '.join(errors[:5])}")
        out.append(record)
    return sorted(out, key=lambda record: (record["run"]["started_at"], record["record_id"]))


# A judge step with one of these outcomes decided nothing: the item comes back (steward_review.run_cycle).
NOT_JUDGED = {"paused", "budget"}


def last_judged(records):
    """{(repository, number): {"state_id", "at"}} of the newest record in which the models judged.
    A judge step that was paused (the provider failed) or stopped by the spending limit is no judgement."""
    out = {}
    for record in records:
        for step in record["steps"]:
            if step["step"] == "judge" and step.get("outcome") not in NOT_JUDGED:
                item = record["item"]
                # The facts were read at the start of the run; what happened after that was not judged.
                out[(item["repository"], item["number"])] = dict(
                    {"state_id": item["state_id"], "at": record["run"]["started_at"]},
                    **({"revision": record["facts"]["revision"]} if record.get("facts", {}).get("revision") else {}))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("directory")
    args = parser.parse_args(argv)
    records = load(args.directory)
    counts = collections.Counter(record["result"]["planned_action"] or "not judged" for record in records)
    print(json.dumps({"records": len(records), "planned_actions": dict(sorted(counts.items()))}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
