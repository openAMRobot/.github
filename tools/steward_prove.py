#!/usr/bin/env python3
"""The steward's proof job: runs a repository's own tests on today's default branch and on the
merge of a pull request onto it, then lets tools/steward_proof.py compare the two runs.

  steward_prove.py repositories --repos a,b
      Those of the named repositories that have a proof job, as "repositories=a" for $GITHUB_OUTPUT.

  steward_prove.py choose --run DIR --limit N
      The pull requests among the first N queued items that need a proof, as "targets=[...]"
      for $GITHUB_OUTPUT, and the reasons for the others on stderr.

  steward_prove.py merge --repository NAME --number N --head SHA --default-sha SHA --out DIR
      Two runs and DIR/proof-NAME-N.json. Exit code 3 and no file when there is no proof, 2 when
      the job itself failed.

  steward_prove.py ready --repository NAME --out DIR
      One run on the default branch: may proof_ready become true? Exit code 0 only for a PASS
      with at least one executed test.

The code of a pull request is not trusted. It runs in a container without network, without
capabilities and with only its own copy of the repository to write to; no token or secret is
passed in. Git commands of this tool run in another clone, which the container never sees. From
the container's folder only two regular files of limited size are read. What stays possible: a
test can print a false result about itself. So a proof is one condition of the gate next to the
tier, the ruleset checks and the notice, and never a reason to merge on its own.
"""
import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness_lib as hl  # noqa: E402
import steward_context as ctx  # noqa: E402
import steward_inventory as inv  # noqa: E402
import steward_proof as proof  # noqa: E402
import steward_staleness as staleness  # noqa: E402

IMAGE = "steward-proof"                 # built from rollout/proof/Dockerfile before any pull request code runs
MINUTES = 20                            # for one run of verify.sh
MAX_BYTES = 20_000_000
WHO = {f"GIT_{role}_{part}": value for role in ("AUTHOR", "COMMITTER")
       for part, value in (("NAME", "steward-proof"), ("EMAIL", "steward-proof@invalid"), ("DATE", "2000-01-01T00:00:00Z"))}


def git(root, *args, env=None):
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, env=dict(os.environ, **(env or {})))
    if done.returncode:
        raise RuntimeError(f"git {args[0]}: {done.stderr.strip()[-300:]}")
    return done.stdout.strip()


def merge_commit(clone, head, default_sha):
    """The merge that GitHub would make, as a commit on no branch."""
    merged = staleness.merge_onto(clone, default_sha, head)
    if merged["result"] == "error":
        raise RuntimeError("git could not merge the pull request")
    if merged["result"] != "clean":
        raise proof.NoProof(f"the pull request does not apply cleanly ({merged['result']})")
    return git(clone, "commit-tree", merged["tree"], "-p", default_sha, "-p", head, "-m", "steward proof", env=WHO)


def checkout(clone, sha, default_sha, target):
    """A repository of its own for one container run; it shares no file with the trusted clone."""
    target.mkdir(parents=True)
    git(target, "init", "--quiet")
    git(clone, "update-ref", "refs/steward/proof", sha)
    git(target, "fetch", "--quiet", "--no-tags", str(Path(clone).resolve()), "refs/steward/proof",
        "+refs/remotes/origin/*:refs/remotes/origin/*")
    git(target, "update-ref", "refs/remotes/origin/main", default_sha)       # verify.sh reads the merge base from it
    git(target, "checkout", "--quiet", "--detach", sha, env={"GIT_LFS_SKIP_SMUDGE": "1"})
    return target


def command(name, repo, harness, image=IMAGE):
    return ["docker", "run", "--rm", "--init", "--name", name, "--network", "none", "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges", "--pids-limit", "2048", "--memory", "6g",
            "--read-only", "--tmpfs", "/tmp:rw,exec,nosuid,nodev,size=512m", "--log-driver", "none",
            "--user", f"{os.getuid()}:{os.getgid()}", "-v", f"{harness}:/harness:ro", "-v", f"{repo}:/repo", "-w", "/repo",
            image, "bash", "/harness/rollout/verify.sh", "/repo"]


def contained(repo, harness, minutes=MINUTES):
    """Run verify.sh on one checkout. Its result is read from the files, never from the exit code."""
    name = f"steward-proof-{uuid.uuid4().hex[:12]}"
    try:
        subprocess.run(command(name, Path(repo).resolve(), Path(harness).resolve()), timeout=minutes * 60, check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True, check=False)
        raise proof.NoProof(f"the tests did not finish in {minutes} minutes") from None


def collect(repo, target):
    """Copy summary.json and the log of the one run. The folder was written by untrusted code: a
    link could point at a file of the runner, so no link is followed. A repository with its own
    tools/verify.sh leaves a second folder, without a summary.json."""
    base = Path(repo) / ".verification"
    if base.is_symlink() or not base.is_dir():
        raise proof.NoProof("verify.sh left no evidence")
    runs = sorted(path for path in base.iterdir() if path.name.startswith("run."))
    if any(path.is_symlink() or not path.is_dir() for path in runs):
        raise proof.NoProof("the evidence is not a run folder")
    runs = [path for path in runs if os.path.lexists(path / "summary.json")]
    if len(runs) != 1:
        raise proof.NoProof("the evidence is not exactly one run folder with a summary.json")
    target.mkdir(parents=True)
    for name in ("summary.json", "test.log", "verification.log"):
        try:
            handle = os.open(runs[0] / name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except FileNotFoundError:
            continue
        except OSError as exc:
            raise proof.NoProof(f"{name} is not a regular file") from exc
        with os.fdopen(handle, "rb") as source:
            if not stat.S_ISREG(os.fstat(handle).st_mode):
                raise proof.NoProof(f"{name} is not a regular file")
            data = source.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise proof.NoProof(f"{name} is larger than {MAX_BYTES} bytes")
        (target / name).write_bytes(data)
    return target


def one_run(clone, sha, default_sha, work, out, name, harness, runner):
    repo = checkout(clone, sha, default_sha, Path(work) / name)
    runner(repo, harness)
    found = proof.read_run(collect(repo, Path(out) / name))
    shutil.rmtree(repo, ignore_errors=True)                  # the workflow gives this job 2 GB of disk
    return found


def prove(clone, head, default_sha, work, out, harness, runner=contained):
    merged = merge_commit(clone, head, default_sha)
    before = one_run(clone, default_sha, default_sha, work, out, "default", harness, runner)
    after = one_run(clone, merged, default_sha, work, out, "merged", harness, runner)
    return proof.compare(clone, head, default_sha, before, after)


def choose(folder, limit, policy, now, stopped=()):
    """[{"repository", "number", "head_sha", "default_sha", "needed", "reasons"}] of the pull
    requests that this run will judge."""
    import steward_shadow                                    # the same selection as the judging job
    folder = Path(folder)
    work = steward_shadow.work_list(json.loads((folder / "queue.json").read_text(encoding="utf-8")), stopped, limit)
    chosen = {(decision["repository"], decision["number"]) for decision in work}
    entries = [entry for entry in json.loads((folder / "inventory.json").read_text(encoding="utf-8"))["entries"]
               if (entry["item"]["repository"], entry["item"]["number"]) in chosen]
    contexts = {pack["repository"]: pack for pack in (json.loads(path.read_text(encoding="utf-8"))
                                                      for path in sorted((folder / "context").glob("context-*.json")))}
    return proof.plan(entries, contexts, policy, now)


def main(argv=None, runner=contained, url=None, now=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    modes = parser.add_subparsers(dest="mode", required=True)
    names = modes.add_parser("repositories")
    names.add_argument("--repos", required=True)
    pick = modes.add_parser("choose")
    pick.add_argument("--run", required=True)
    pick.add_argument("--limit", type=int, required=True)
    for name in ("merge", "ready"):
        one = modes.add_parser(name)
        one.add_argument("--repository", required=True)
        one.add_argument("--out", required=True)
        one.add_argument("--org", default=inv.ORG)
        one.add_argument("--harness", default=str(hl.ROOT), help="checkout of this repository, for rollout/verify.sh")
        if name == "merge":
            one.add_argument("--number", type=int, required=True)
            one.add_argument("--head", required=True)
            one.add_argument("--default-sha", required=True)
    args = parser.parse_args(argv)
    policy = hl.load_policy(hl.ROOT)
    if args.mode == "repositories":
        asked = {name.strip() for name in args.repos.split(",")}
        print("repositories=" + ",".join(name for name, cfg in policy["repositories"].items()
                                          if name in asked and cfg.get("proof_ready")))
        return 0
    if args.mode == "choose":
        import steward_shadow
        stopped = {name.strip() for name in os.environ.get("AUTOPILOT_STOP_REPOS", "").split(",") if name.strip()}
        rows = choose(args.run, args.limit, policy, now or steward_shadow.utc_now(), stopped)
        for row in rows:
            print(f"{row['repository']} {row['number']}: {'; '.join(row['reasons']) or 'needs a proof'}", file=sys.stderr)
        keys = ("repository", "number", "head_sha", "default_sha")
        print("targets=" + json.dumps([{key: row[key] for key in keys} for row in rows if row["needed"]]))
        return 0
    if args.repository not in policy["repositories"]:
        print(f"{args.repository} is not enrolled", file=sys.stderr)
        return 2
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="steward-prove-"))
    try:
        clone = work / "trusted.bare"
        url = url or f"https://github.com/{args.org}/{args.repository}.git"
        ctx.git_fetch(clone, url, [args.number] if args.mode == "merge" else [])
        if args.mode == "ready":
            branch = git(clone, "ls-remote", "--symref", url, "HEAD").split()[1].removeprefix("refs/heads/")
            tip = git(clone, "rev-parse", f"refs/remotes/origin/{branch}")
            seen = proof.side(one_run(clone, tip, tip, work, out, "default", args.harness, runner)[0])
            good = seen["result"] == "PASS" and bool(seen["tests_executed"])
            print(json.dumps({"repository": args.repository, "default_sha": tip, "ready": good, **seen}, indent=2))
            return 0 if good else 1
        found = dict(prove(clone, args.head, args.default_sha, work, out, args.harness, runner),
                     repository=args.repository, number=args.number)
    except proof.NoProof as exc:
        print(f"no proof: {exc}", file=sys.stderr)
        return 3
    except (RuntimeError, OSError, ValueError) as exc:
        print(f"the proof job failed: {exc}", file=sys.stderr)
        return 2
    finally:
        shutil.rmtree(work, ignore_errors=True)
    (out / f"proof-{args.repository}-{args.number}.json").write_text(json.dumps(found, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: found[key] for key in ("repository", "number", "default", "merged", "tests_lost")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
