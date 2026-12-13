#!/usr/bin/env python3
"""Steward work queue: a JSON-lines file of tasks, deduplicated by
(repository, head SHA, mission, role) so the same exact head is never paid for
twice, ordered by priority then age. Deterministic; no network, no model call.

Task fields: id, repo, mission, role, head_sha, priority (0 = most urgent),
created_at, max_tokens, prompt (public technical text only), state
(queued | running | done | failed | skipped), result_ref.

  steward_queue.py add QUEUE TASK.json      add one task unless an equal key exists
  steward_queue.py next QUEUE [--n N]       print the next N queued tasks
  steward_queue.py mark QUEUE ID STATE [--result REF]
"""
import argparse
import datetime as dt
import fcntl
import json
import os
import sys
import uuid
from contextlib import contextmanager
from pathlib import Path

STATES = {"queued", "running", "done", "failed", "skipped"}
REQUIRED = ("repo", "mission", "role", "head_sha", "prompt", "max_tokens")


def key(task):
    return (task["repo"], task["head_sha"], task["mission"], task["role"])


@contextmanager
def locked(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.with_name(path.name + ".lock"), "a+") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            tasks = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
                     if line.strip()] if path.exists() else []
            box = {"tasks": tasks}
            yield box
            if box.get("write"):
                tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
                tmp.write_text("".join(json.dumps(t, sort_keys=True) + "\n" for t in box["tasks"]),
                               encoding="utf-8")
                os.replace(tmp, path)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def validate(task):
    missing = [f for f in REQUIRED if task.get(f) in (None, "")]
    if missing:
        raise ValueError(f"task lacks {missing}")
    if len(str(task["head_sha"])) != 40:
        raise ValueError("head_sha must be the full 40-character SHA (exact-head rule)")
    if int(task["max_tokens"]) <= 0:
        raise ValueError("max_tokens must be positive")


def add(path, task):
    validate(task)
    with locked(path) as box:
        for existing in box["tasks"]:
            if key(existing) == key(task) and existing.get("state") != "failed":
                return None
        task = dict(task)
        task.setdefault("id", uuid.uuid4().hex[:12])
        task.setdefault("priority", 5)
        task.setdefault("created_at", dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        task["state"] = "queued"
        box["tasks"].append(task)
        box["write"] = True
        return task["id"]


def next_tasks(path, n=1, claim=False):
    with locked(path) as box:
        queued = sorted((t for t in box["tasks"] if t.get("state") == "queued"),
                        key=lambda t: (int(t.get("priority", 5)), t.get("created_at", "")))[:n]
        if claim and queued:
            for t in queued:
                t["state"] = "running"
            box["write"] = True
        return [dict(t) for t in queued]


def mark(path, task_id, state, result=None):
    if state not in STATES:
        raise ValueError(f"unknown state {state}")
    with locked(path) as box:
        for t in box["tasks"]:
            if t.get("id") == task_id:
                t["state"] = state
                if result is not None:
                    t["result_ref"] = result
                box["write"] = True
                return t
    raise KeyError(task_id)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("queue")
    a.add_argument("task")
    n = sub.add_parser("next")
    n.add_argument("queue")
    n.add_argument("--n", type=int, default=1)
    m = sub.add_parser("mark")
    m.add_argument("queue")
    m.add_argument("id")
    m.add_argument("state")
    m.add_argument("--result")
    args = parser.parse_args(argv)
    if args.cmd == "add":
        print(add(args.queue, json.loads(Path(args.task).read_text(encoding="utf-8"))) or "duplicate")
    elif args.cmd == "next":
        print(json.dumps(next_tasks(args.queue, args.n), indent=1))
    else:
        print(json.dumps(mark(args.queue, args.id, args.state, args.result)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
