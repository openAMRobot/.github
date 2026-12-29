#!/usr/bin/env python3
"""Validate a steward verdict before the action gate sees it (deterministic, standard library).

A verdict is model output, so it is untrusted data. It becomes a decision only when it
  1. matches harness/steward/verdict.schema.json exactly (closed objects, enums, types);
  2. passes the rules a schema cannot express: every finding and every value unit cites
     evidence that exists in the verdict; the action fits the class; a close has a destination
     for every value unit; an unresolved disagreement goes to a person; a merge is impossible
     when the change restores removed code, contradicts a decision or reverses newer work;
  3. matches the snapshot it was made on: same repository, number and head SHA, and every
     quoted piece of evidence really appears in the text the models were given.
Anything else maps to "hand-to-human" (effective()). The gate never repairs a verdict.

  steward_verdict.py --verdict FILE [--snapshot FILE]      exit 0 valid, 1 invalid
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "harness" / "steward" / "verdict.schema.json"

PR_CLASSES = {"current", "drifted-valuable", "already-landed", "harmful", "dependent"}
ISSUE_CLASSES = {"solved-on-main", "duplicate", "obsolete-by-decision", "actionable", "keep-open"}
# Which classes an action may follow. comment-only and hand-to-human fit every class.
ACTION_CLASSES = {
    "merge": {"current"},
    "close": {"already-landed", "harmful"},
    "salvage-then-close": {"drifted-valuable"},
    "keep-open-dependent": {"dependent"},
    "issue-close": {"solved-on-main", "duplicate", "obsolete-by-decision"},
    "issue-to-pr": {"actionable"},
}
PR_ACTIONS = {"comment-only", "merge", "close", "salvage-then-close", "keep-open-dependent", "hand-to-human"}
ISSUE_ACTIONS = {"comment-only", "issue-close", "issue-to-pr", "hand-to-human"}
LIMITS = {"evidence": 60, "findings": 20, "value_units": 30, "disagreements": 20, "string": 4000, "comment": 12000}
SHA = re.compile(r"^[0-9a-f]{40}$")
# Bedrock structured output: what a schema may not use (AWS user guide, structured-output).
BEDROCK_FORBIDDEN = {"minimum", "maximum", "multipleOf", "minLength", "maxLength", "exclusiveMinimum", "exclusiveMaximum"}
BEDROCK_MAX_OPTIONAL = 12
BEDROCK_MAX_NULLABLE = 16


def load_schema(path=SCHEMA_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _type_ok(value, name):
    if name == "string":
        return isinstance(value, str)
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "boolean":
        return isinstance(value, bool)
    if name == "null":
        return value is None
    if name == "array":
        return isinstance(value, list)
    if name == "object":
        return isinstance(value, dict)
    return False


def check_schema(value, schema, where="verdict"):
    """Errors of `value` against the subset of JSON Schema the verdict schema uses."""
    errors = []
    types = schema.get("type")
    types = [types] if isinstance(types, str) else (types or [])
    if types and not any(_type_ok(value, t) for t in types):
        return [f"{where}: expected {' or '.join(types)}"]
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{where}: {value!r} is not one of {schema['enum']}")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{where}: missing {key}")
        for key in value:
            if key not in props:
                if schema.get("additionalProperties") is False:
                    errors.append(f"{where}: unknown property {key}")
            else:
                errors += check_schema(value[key], props[key], f"{where}.{key}")
    if isinstance(value, list) and "items" in schema:
        for index, item in enumerate(value):
            errors += check_schema(item, schema["items"], f"{where}[{index}]")
    return errors


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


def check_rules(v):
    """Errors against the rules the schema cannot express. Call only on a schema-valid verdict."""
    errors = []
    for key in ("evidence", "findings", "value_units", "disagreements"):
        if len(v[key]) > LIMITS[key]:
            errors.append(f"{key}: more than {LIMITS[key]} entries")
    if len(v["comment"]) > LIMITS["comment"]:
        errors.append(f"comment: longer than {LIMITS['comment']} characters")
    if any(len(s) > LIMITS["string"] for key, val in v.items() if key != "comment" for s in _strings(val)):
        errors.append(f"a text field is longer than {LIMITS['string']} characters")
    if not v["comment"].strip():
        errors.append("comment: empty")

    evidence_ids = [e["id"] for e in v["evidence"]]
    for name, ids in (("evidence", evidence_ids), ("findings", [f["id"] for f in v["findings"]]),
                      ("value_units", [u["id"] for u in v["value_units"]])):
        if len(ids) != len(set(ids)):
            errors.append(f"{name}: duplicate id")
    known = set(evidence_ids)
    for e in v["evidence"]:
        if not e["quote"].strip() or not e["ref"].strip():
            errors.append(f"evidence {e['id']}: empty ref or quote")
    for f in v["findings"]:
        if set(f["evidence_ids"]) - known:
            errors.append(f"finding {f['id']}: cites evidence that is not in the verdict")
        if f["status"] == "confirmed" and not f["evidence_ids"]:
            errors.append(f"finding {f['id']}: confirmed without evidence")
        if f["status"] == "rejected" and not f["reason"].strip():
            errors.append(f"finding {f['id']}: rejected without a reason")
    for u in v["value_units"]:
        if set(u["evidence_ids"]) - known or not u["evidence_ids"]:
            errors.append(f"value unit {u['id']}: no evidence, or evidence that is not in the verdict")

    kind, cls, action = v["kind"], v["class"], v["action"]
    if kind == "pr":
        if cls not in PR_CLASSES:
            errors.append(f"class {cls} is not a pull request class")
        if action not in PR_ACTIONS:
            errors.append(f"action {action} is not a pull request action")
        if not isinstance(v["head_sha"], str) or not SHA.match(v["head_sha"]):
            errors.append("head_sha: a pull request verdict needs the full 40-character head SHA")
    else:
        if cls not in ISSUE_CLASSES:
            errors.append(f"class {cls} is not an issue class")
        if action not in ISSUE_ACTIONS:
            errors.append(f"action {action} is not an issue action")
        if v["head_sha"] is not None:
            errors.append("head_sha: must be null for an issue")
    if action in ACTION_CLASSES and cls not in ACTION_CLASSES[action]:
        errors.append(f"action {action} does not fit class {cls}")

    flags = [name for name in ("restores_removed_code", "contradicts_decision", "reverses_newer_work") if v[name]]
    if flags and (action == "merge" or cls == "current"):
        errors.append(f"class current and action merge are impossible with {', '.join(flags)}")
    if action == "merge" and any(f["status"] == "confirmed" and f["severity"] == "blocker" for f in v["findings"]):
        errors.append("action merge with a confirmed blocker finding")
    if action == "merge" and v["required_fixes"]:
        errors.append("action merge with required fixes outstanding")
    if any(not d["resolved"] for d in v["disagreements"]) and action != "hand-to-human":
        errors.append("an unresolved disagreement must go to a person (action hand-to-human)")
    if any(d["resolved"] and not d["resolution"].strip() for d in v["disagreements"]):
        errors.append("a resolved disagreement needs its reason")
    if v["decisions_impact"] in ("change", "unclear") and action in ("merge", "close", "salvage-then-close"):
        errors.append("a register change or an unclear register impact is decided by a person, not merged or closed")
    if (cls == "dependent") != bool(v["depends_on"]):
        errors.append("depends_on must name what a dependent item waits for, and be empty otherwise")
    if action == "hand-to-human" and not (v["human_question"] or "").strip():
        errors.append("hand-to-human needs the one question for the person")

    # Salvage before close: every valuable part has a destination, and the class limits which.
    if action in ("close", "salvage-then-close"):
        for u in v["value_units"]:
            if not u["destination_ref"].strip():
                errors.append(f"value unit {u['id']}: a close needs where it went (destination_ref)")
        if cls == "already-landed" and any(u["destination"] != "on-main" for u in v["value_units"]):
            errors.append("already-landed: every value unit must be on main; otherwise the class is drifted-valuable")
        if cls == "harmful" and any(u["destination"] not in ("retired", "on-main") for u in v["value_units"]):
            errors.append("harmful: a unit worth carrying forward makes the class drifted-valuable")
        if cls == "drifted-valuable" and not v["value_units"]:
            errors.append("drifted-valuable: no value unit listed")
    if action == "issue-close" and not v["evidence"]:
        errors.append("issue-close needs the proof (commit, pull request or test) as evidence")
    if cls == "duplicate" and action == "issue-close":
        named = [u for u in v["value_units"] if u["destination"] == "issue-note" and u["destination_ref"].strip()]
        if len(named) != 1:
            errors.append("duplicate: exactly one value unit names the canonical issue "
                          "(destination issue-note, destination_ref repository#number)")
    return errors


def _squash(text):
    return re.sub(r"\s+", " ", text).strip()


def check_snapshot(v, snapshot):
    """Errors of a verdict against the snapshot the models were given:
    {"repository", "kind", "number", "head_sha", "corpus"}. corpus is all evidence text."""
    errors = []
    for key in ("repository", "kind", "number", "head_sha"):
        if v.get(key) != snapshot.get(key):
            errors.append(f"{key}: verdict says {v.get(key)!r}, the snapshot is {snapshot.get(key)!r}")
    corpus = _squash(snapshot.get("corpus", ""))
    for e in v.get("evidence", []):
        if _squash(e["quote"]) not in corpus:
            errors.append(f"evidence {e['id']}: the quote does not appear in the snapshot")
    return errors


def validate(verdict, snapshot=None, schema=None):
    """All errors; an empty list means the verdict may go to the gate."""
    errors = check_schema(verdict, schema or load_schema())
    if errors:
        return errors
    errors = check_rules(verdict)
    if snapshot is not None:
        errors += check_snapshot(verdict, snapshot)
    return errors


def effective(verdict, errors):
    """What the gate receives. An invalid verdict is never repaired: it becomes a hand-over."""
    if not errors:
        return dict(verdict, valid=True, errors=[])
    safe = verdict if isinstance(verdict, dict) else {}
    return {"valid": False, "errors": errors[:20], "action": "hand-to-human",
            "repository": safe.get("repository"), "kind": safe.get("kind"), "number": safe.get("number"),
            "head_sha": safe.get("head_sha"), "class": None,
            "human_question": "The model verdict was invalid; a person decides this item."}


def bedrock_schema_problems(schema, where="schema", counts=None):
    """Why a schema would be rejected or weakened as a Bedrock structured-output schema."""
    top = counts is None
    counts = counts if counts is not None else {"optional": 0, "nullable": 0}
    problems = [f"{where}: uses {key}" for key in schema if key in BEDROCK_FORBIDDEN]
    types = schema.get("type")
    if isinstance(types, list) and "null" in types:
        counts["nullable"] += 1
    if schema.get("type") == "object" or "properties" in schema:
        if schema.get("additionalProperties") is not False:
            problems.append(f"{where}: additionalProperties must be false")
        props = schema.get("properties", {})
        counts["optional"] += len(set(props) - set(schema.get("required", [])))
        for key, sub in props.items():
            problems += bedrock_schema_problems(sub, f"{where}.{key}", counts)
    if "items" in schema:
        if schema.get("minItems", 0) > 1:
            problems.append(f"{where}: minItems above 1")
        problems += bedrock_schema_problems(schema["items"], f"{where}[]", counts)
    if top:
        if counts["optional"] > BEDROCK_MAX_OPTIONAL:
            problems.append(f"{counts['optional']} optional properties, limit {BEDROCK_MAX_OPTIONAL}")
        if counts["nullable"] > BEDROCK_MAX_NULLABLE:
            problems.append(f"{counts['nullable']} nullable properties, limit {BEDROCK_MAX_NULLABLE}")
    return problems


MENTION = re.compile(r"(?<![\w`])@(?=[A-Za-z0-9])")
CLOSING = re.compile(r"\b(close[sd]?|fix(?:e[sd])?|resolve[sd]?)(\s+)((?:[\w.-]+/[\w.-]+)?#\d+)", re.I)
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)


def safe_comment(text, limit=LIMITS["comment"]):
    """Model text made safe to post: no hidden HTML comments (the steward's own markers are
    HTML comments, and nobody else may write one through it), no live @mentions, no closing
    keywords that would close another item, bounded length."""
    text = HTML_COMMENT.sub("", str(text or "")).replace("<!--", "").replace("-->", "")
    text = MENTION.sub("@\u200b", text)
    text = CLOSING.sub(lambda m: f"{m.group(1)}{m.group(2)}`{m.group(3)}`", text)
    return text if len(text) <= limit else text[:limit - 20].rstrip() + "\n\n[cut by steward]"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--verdict", required=True)
    parser.add_argument("--snapshot")
    args = parser.parse_args(argv)
    try:
        verdict = json.loads(Path(args.verdict).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(json.dumps({"valid": False, "errors": [f"verdict is not readable JSON: {exc}"]}, indent=2))
        return 1
    snapshot = json.loads(Path(args.snapshot).read_text(encoding="utf-8")) if args.snapshot else None
    errors = validate(verdict, snapshot)
    print(json.dumps({"valid": not errors, "errors": errors}, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
