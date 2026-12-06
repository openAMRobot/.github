#!/usr/bin/env python3
"""Find safety logic in the changed lines of a pull request (deterministic, standard library plus PyYAML).

File names are not enough: stop, enable and limit logic also lives in files whose names say
nothing about safety. This tool reads a unified diff and reports every added or removed line
of a code or configuration file that matches a pattern of harness/steward/reserved_keywords.yaml.
Removed lines count: deleting a stop line is the more dangerous edit. Documentation files are
not scanned. A hit never decides what is right; it only moves the pull request to people
(tools/steward_gate.py treats any hit as the reserved safety core). A changed line that is too
long to match is reported as a hit of its own: what was not scanned is not known to be safe.

The file is not called steward_safety.py on purpose: a harness file whose name contains
"safety" would itself match the safety path globs of maintainers.yaml.

  steward_keywords.py --repo-root PATH --base SHA --head SHA [--json FILE]     exit 0 no hit, 1 hits
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
KEYWORDS_PATH = ROOT / "harness" / "steward" / "reserved_keywords.yaml"
MAX_HITS = 50
MAX_LINE_LENGTH = 1000      # long lines make pattern matching slow: they are reported, not matched
NOT_SCANNED = "line-too-long-to-scan"


def load_keywords(path=KEYWORDS_PATH):
    """[(id, compiled pattern)] and the file suffixes that are not scanned."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    keywords = [(entry["id"], re.compile(entry["pattern"], re.I)) for entry in data.get("keywords", [])]
    return keywords, tuple(suffix.lower() for suffix in data.get("skip_suffixes", []))


def changed_lines(diff_text):
    """(path, sign, text) for every added or removed line of a unified diff. A deleted file
    is reported under its old name."""
    def name(text):
        text = text.strip()
        return None if text == "/dev/null" else (text[2:] if text[:2] in ("a/", "b/") else text)

    path = old = None
    for line in (diff_text or "").splitlines():
        if line.startswith("diff --git "):
            path = old = None
        elif line.startswith("--- "):
            old = name(line[4:])
        elif line.startswith("+++ "):
            path = name(line[4:]) or old
        elif line[:1] in "+-" and path:
            yield path, line[0], line[1:]


def hits(diff_text, keywords=None, skip_suffixes=None, limit=MAX_HITS):
    """[{"id", "path", "sign", "text"}] for changed lines that match a safety keyword."""
    if keywords is None:
        keywords, default_skip = load_keywords()
        skip_suffixes = default_skip if skip_suffixes is None else skip_suffixes
    skip_suffixes = tuple(skip_suffixes or ())
    found = []
    for path, sign, text in changed_lines(diff_text):
        if path.lower().endswith(skip_suffixes):
            continue
        if len(text) > MAX_LINE_LENGTH:
            found.append({"id": NOT_SCANNED, "path": path, "sign": sign, "text": text.strip()[:160]})
            if len(found) >= limit:
                break
            continue
        for name, pattern in keywords:
            if pattern.search(text):
                found.append({"id": name, "path": path, "sign": sign, "text": text.strip()[:160]})
                break
        if len(found) >= limit:
            break
    return found


def summary(found):
    """Short strings for the gate's item["safety_hits"], one per keyword and file."""
    return sorted({f"{hit['id']} in {hit['path']}" for hit in found})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo-root", required=True)
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--json")
    args = parser.parse_args(argv)
    diff = subprocess.run(["git", "-C", args.repo_root, "diff", "-U0", "--no-color", f"{args.base}..{args.head}"],
                          capture_output=True, text=True, check=True).stdout
    found = hits(diff)
    text = json.dumps({"hits": found, "summary": summary(found)}, indent=2)
    if args.json:
        Path(args.json).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
