#!/usr/bin/env python3
"""The steward's proof comparison: does the repository still pass, with no test lost, when a pull
request is merged onto today's default branch? Compares two runs of rollout/verify.sh; it runs
nothing itself.

  steward_proof.py compare --repo-root PATH --head SHA --default-sha SHA
                           --default-run DIR --merged-run DIR [--json FILE]
      DIR is the .verification/run.* folder of one run (summary.json and its logs). The merged
      run must be of a commit whose parents are exactly the default branch commit and the head,
      and whose files are what git makes of that merge. Anything else is no proof: exit code 2,
      no file, and the gate waits.

  steward_proof.py plan --inventory FILE --contexts DIR
      Which pull requests need a proof run, and why the others do not.

The result is what tools/steward_gate.py reads as "proof": {"head_sha", "default_sha", "default":
{"result", "tests_executed"}, "merged": {...}}. tests_executed is null when verify.sh could not
read a count. "tests_lost" names each test that ran on the default branch and not on the merged
files, also when the number of tests stayed the same; it is null when the logs name no tests.
"""
import argparse
import collections
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness_lib as hl  # noqa: E402
import steward_gate as gate  # noqa: E402
import steward_inventory as inv  # noqa: E402
import steward_staleness as staleness  # noqa: E402

ANSI = re.compile(r"\x1b\[[0-9;]*m")
UNITTEST = re.compile(r"^(\w+) \(([\w.]+)\)(?:\n(?!\w+ \([\w.]+\)).*?)? \.\.\. ?(.*)$", re.M)
PYTEST = re.compile(r"^(\S+::\S.*?) (PASSED|FAILED|ERROR|XFAIL|XPASS|SKIPPED)\b", re.M)
CTEST = re.compile(r"^(?:\d+: )?\s*\d+/\d+ Test\s+#\d+: (\S+) \.+ *(.*)$", re.M)
GTEST = re.compile(r"^(?:\d+: )?\[\s+(OK|FAILED)\s+\] (\w[\w/]*\.[\w/]+)(?: \(\d+ ms\))", re.M)


class NoProof(ValueError):
    """The two runs do not prove this merge."""


def tests_run(log):
    """Counter of the tests a log names as executed. Skipped tests do not count. Two packages may
    use the same name, so the number of times counts too."""
    log = ANSI.sub("", log.replace("\r\n", "\n"))
    found = collections.Counter()
    for name, where, outcome in UNITTEST.findall(log):
        if not outcome.startswith("skipped"):
            found[where if where.split(".")[-1] == name else f"{where}.{name}"] += 1
    for name, outcome in PYTEST.findall(log):
        if outcome != "SKIPPED":
            found[name] += 1
    for name, outcome in CTEST.findall(log):
        if "Not Run" not in outcome and "Skipped" not in outcome:
            found[f"ctest {name}"] += 1
    for _, name in GTEST.findall(log):
        found[f"gtest {name}"] += 1
    return found


def read_run(directory):
    """(summary, tests named in the log) of one verify.sh run folder."""
    directory = Path(directory)
    summary = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
    log = directory / "test.log"                      # a delegated run has only verification.log
    log = log if log.exists() else directory / "verification.log"
    return summary, tests_run(log.read_text(encoding="utf-8", errors="replace")) if log.exists() else collections.Counter()


def side(summary):
    """{"result", "tests_executed"} as the gate reads it."""
    if summary.get("schema_version") != 1 or summary.get("result") not in ("PASS", "FAIL"):
        raise NoProof("summary.json is not a verify.sh summary of schema version 1")
    if (summary["result"] == "PASS") != (summary.get("exit_code") == 0):
        raise NoProof("summary.json contradicts itself: result and exit code")
    counts = (summary.get("tests_total"), summary.get("tests_skipped"))
    known = summary.get("counts_parsed") is True and all(type(count) is int for count in counts)
    return {"result": summary["result"], "tests_executed": counts[0] - counts[1] if known else None}


def check_merge(root, commit, head, default_sha):
    """Refuse a merged run that is not exactly this head on this default branch commit."""
    parents = staleness.git(root, "rev-list", "--parents", "-n", "1", commit).split()[1:]
    if parents != [default_sha, head]:
        raise NoProof("the merged run is not a merge of this head onto this default branch commit")
    merged = staleness.merge_onto(root, default_sha, head)
    if merged["result"] != "clean" or merged["tree"] != staleness.tree_of(root, commit):
        raise NoProof("the files of the merged run are not what git makes of this merge")


def compare(root, head, default_sha, before, after):
    """The proof record. before and after are (summary, tests) as read_run returns them."""
    (first, ran_before), (second, ran_after) = before, after
    if first.get("head_sha") != default_sha:
        raise NoProof("the first run is not of this default branch commit")
    if not first.get("harness_sha") or first["harness_sha"] != second.get("harness_sha"):
        raise NoProof("the two runs did not use the same version of verify.sh")
    check_merge(root, second.get("head_sha") or "missing", head, default_sha)
    named = bool(ran_before)
    return {"head_sha": head, "default_sha": default_sha, "default": side(first), "merged": side(second),
            "tests_lost": sorted((ran_before - ran_after).elements()) if named else None,
            "harness_sha": first["harness_sha"], "merged_sha": second["head_sha"]}


def needs_proof(item, record, policy, now):
    """Reasons why a proof run would be wasted on this pull request; an empty list means run it."""
    cfg, steward, reasons = policy["repositories"][item["repository"]], policy["steward"], []
    missing = inv.missing_facts(item)
    if missing:
        return ["not fully read: " + ", ".join(missing)]
    if not cfg.get("proof_ready"):
        reasons.append("the repository has no proof job yet (proof_ready)")
    reasons += inv.handover_reasons(item, policy, now)[2]
    if gate.age_seconds(item, now) < steward["age_bands"]["autonomous_from_days"] * gate.DAY:
        reasons.append("too young: the author decides")
    if item["base_ref"] != item["default_branch"]:
        reasons.append("based on another branch")
    if not record or record.get("head_sha") != item["head_sha"]:
        reasons.append("no staleness record for this head")
    elif record.get("applies") != "clean":
        reasons.append(f"does not apply cleanly ({record.get('applies')})")
    elif not record.get("net_change"):
        reasons.append("already on the default branch")
    return reasons


def plan(entries, contexts, policy, now):
    out = []
    for item in (entry["item"] for entry in entries if entry["item"]["kind"] == "pr"):
        record = ((contexts.get(item["repository"]) or {}).get("staleness") or {}).get(str(item["number"]))
        reasons = needs_proof(item, record, policy, now)
        out.append({"repository": item["repository"], "number": item["number"], "head_sha": item.get("head_sha"),
                    "default_sha": (record or {}).get("default_sha"), "needed": not reasons, "reasons": reasons})
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    modes = parser.add_subparsers(dest="mode", required=True)
    one = modes.add_parser("compare")
    for name in ("--repo-root", "--head", "--default-sha", "--default-run", "--merged-run"):
        one.add_argument(name, required=True)
    one.add_argument("--json")
    many = modes.add_parser("plan")
    many.add_argument("--inventory", required=True)
    many.add_argument("--contexts", required=True)
    many.add_argument("--root", default=str(hl.ROOT))
    args = parser.parse_args(argv)
    if args.mode == "plan":
        contexts = {}
        for path in sorted(Path(args.contexts).glob("context-*.json")):
            pack = json.loads(path.read_text(encoding="utf-8"))
            contexts[pack["repository"]] = pack
        entries = json.loads(Path(args.inventory).read_text(encoding="utf-8"))["entries"]
        print(json.dumps(plan(entries, contexts, hl.load_policy(Path(args.root)), dt.datetime.now(dt.timezone.utc)), indent=2))
        return 0
    try:
        proof = compare(args.repo_root, args.head, args.default_sha, read_run(args.default_run), read_run(args.merged_run))
    except (NoProof, RuntimeError, OSError, ValueError) as exc:
        print(f"no proof: {exc}", file=sys.stderr)
        return 2
    text = json.dumps(proof, indent=2)
    if args.json:
        Path(args.json).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
