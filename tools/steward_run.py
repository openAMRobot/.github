#!/usr/bin/env python3
"""Run Steward model work under the fail-closed budget.

  steward_run.py smoke --evidence OUT.jsonl
      one bounded call per configured model family, on a fixed synthetic public
      prompt; exit 0 only when every configured family answered.
  steward_run.py pilot QUEUE --evidence OUT.jsonl [--concurrency N] [--max-tasks N]
      drain the queue with N workers; stops cleanly at the first budget refusal.

Reads STEWARD_BUDGET_CAP, STEWARD_PRICES_JSON, STEWARD_MODEL_*, STEWARD_ROUTING,
STEWARD_LEDGER or STEWARD_LEDGER_S3, AWS_REGION. Credentials come only from the
environment (GitHub OIDC role session); this tool never reads or prints them.
"""
import argparse
import json
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import steward_budget as sb  # noqa: E402
import steward_models as sm  # noqa: E402
import steward_queue as sq  # noqa: E402

SMOKE_SYSTEM = "You are a terse test endpoint."
SMOKE_PROMPT = ("Synthetic connectivity check, public text only. Reply with exactly: "
                "OK 5 (the word OK and the sum of 2 and 3).")
SMOKE_MAX_TOKENS = 256  # reasoning models spend part of this on reasoning


def bedrock_client():
    import boto3  # noqa: PLC0415
    from botocore.config import Config  # noqa: PLC0415
    region = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION")
    if not region:
        raise sm.ModelConfigError("AWS_REGION is not set")
    # Retries are done by Steward.call so that each attempt is reserved and recorded. In botocore
    # max_attempts counts the retries after the first try; total_max_attempts counts every try.
    return boto3.client("bedrock-runtime", region_name=region,
                        config=Config(retries={"total_max_attempts": 1, "mode": "standard"}, read_timeout=600))


def build(evidence, client=None):
    ledger = sb.Ledger(sb.store_from_args(os.environ.get("STEWARD_LEDGER"), os.environ.get("STEWARD_LEDGER_S3")),
                       sb.cap_from_env(), monthly_cap=sb.monthly_cap_from_env())
    prices = sb.load_prices()
    return sm.Steward(client or bedrock_client(), ledger, prices, evidence, blocked=sm.blocked_terms())


def smoke(steward):
    if not steward.models:
        print("SMOKE BLOCKED: no STEWARD_MODEL_* configured", file=sys.stderr)
        return 3
    failures = 0
    for family in sm.FAMILIES:
        if family not in steward.models:
            print(f"{family}: NOT CONFIGURED (no model ID); not called")
            failures += 1
            continue
        try:
            out = steward.call(family, SMOKE_PROMPT, system=SMOKE_SYSTEM, max_tokens=SMOKE_MAX_TOKENS,
                               purpose="smoke")
            ok = "OK" in out["text"] and "5" in out["text"] and out["cost_known"]     # no token count: no pass
            print(f"{family}: {'PASS' if ok else 'ANSWERED-UNEXPECTED'} model={out['model_id']} "
                  f"request_id={out['request_id']} in={out['input_tokens']} out={out['output_tokens']} "
                  f"cost={out['cost']:.6f} reserved={out['reserved']:.6f}")
            failures += 0 if ok else 1
        except sb.BudgetError as exc:
            print(f"{family}: BUDGET REFUSED {exc}")
            failures += 1
        except Exception as exc:  # noqa: BLE001
            print(f"{family}: FAIL {sm._code(exc)}")
            failures += 1
    print(json.dumps(steward.ledger.status(), sort_keys=True))
    return 0 if failures == 0 else 1


def pilot(steward, queue, concurrency=1, max_tasks=None):
    table = sm.routing()
    stop = threading.Event()
    done = {"ok": 0, "failed": 0, "refused": 0}
    lock = threading.Lock()
    budget_left = [max_tasks if max_tasks is not None else 10 ** 9]

    def worker():
        while not stop.is_set():
            with lock:
                if budget_left[0] <= 0:
                    return
                budget_left[0] -= 1
            tasks = sq.next_tasks(queue, 1, claim=True)
            if not tasks:
                return
            task = tasks[0]
            try:
                family = sm.route(task["role"], table, task.get("author_family"))
                out = steward.call(family, task["prompt"], system=task.get("system", ""),
                                   max_tokens=int(task["max_tokens"]), purpose=f"{task['mission']}:{task['id']}",
                                   head_sha=task["head_sha"])
                result = Path(steward.evidence_path).with_name(f"result-{task['id']}.md")
                result.write_text(out["text"], encoding="utf-8")
                sq.mark(queue, task["id"], "done", str(result))
                with lock:
                    done["ok"] += 1
            except sb.BudgetError as exc:
                sq.mark(queue, task["id"], "queued")  # not run; stays for the next budget
                print(f"BUDGET STOP at task {task['id']}: {exc}")
                stop.set()
                with lock:
                    done["refused"] += 1
            except Exception as exc:  # noqa: BLE001
                sq.mark(queue, task["id"], "failed", sm._code(exc))
                with lock:
                    done["failed"] += 1

    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        workers = [pool.submit(worker) for _ in range(concurrency)]
    for one in workers:
        one.result()          # an unexpected error ends the run as failed, it is not swallowed
    print(json.dumps({"tasks": done, "ledger": steward.ledger.status()}, sort_keys=True))
    return 0 if done["failed"] == 0 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("smoke")
    s.add_argument("--evidence", required=True)
    p = sub.add_parser("pilot")
    p.add_argument("queue")
    p.add_argument("--evidence", required=True)
    p.add_argument("--concurrency", type=int, default=1)
    p.add_argument("--max-tasks", type=int)
    args = parser.parse_args(argv)
    try:
        steward = build(args.evidence)
    except (sb.BudgetError, sm.ModelConfigError) as exc:
        print(f"REFUSED BEFORE ANY CALL: {exc}", file=sys.stderr)
        return 2
    if args.cmd == "smoke":
        return smoke(steward)
    return pilot(steward, args.queue, args.concurrency, args.max_tasks)


if __name__ == "__main__":
    sys.exit(main())
