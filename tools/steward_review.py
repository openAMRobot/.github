#!/usr/bin/env python3
"""The steward's three model calls on Amazon Bedrock, on one frozen snapshot of an item.

Order: the reviewer (Kimi K3) reads the whole snapshot; the verifier (gpt-oss-120b) checks every
reviewer finding against an evidence pack built here by code; the judge (Claude Fable 5.2) reads
the snapshot and both answers and writes the verdict. Efforts and token limits come from
harness/policy.yaml, section steward.models. Every call goes through steward_models.Steward.invoke,
which holds the spending limit, the retries, the model IDs and the evidence file; this tool has no
other way to reach a model.

What this tool does:
  - builds the three request bodies. The stable text comes first so that it can be cached:
    the system rules, then the repository block (context pack and rule card), then the item;
  - treats every answer as untrusted data: it is parsed, checked against its schema
    (review.schema.json, verification.schema.json) or, for the judge, against
    tools/steward_verdict.py, and asked for once more with the error list when it is invalid;
  - returns a record of the cycle with one receipt per call (tokens, dollars, outcome).

What it never does:
  - it holds no GitHub token and writes nothing to GitHub or to a file; its only output is
    the returned record;
  - it never sends a snapshot that holds a secret-like string or a confidential name;
  - it never decides with two models: a provider that is down pauses the item;
  - it never repairs an answer and never puts prompt text or answer text into a receipt.

Snapshot text and quotes: the reviewer and the judge read snapshot_text(snapshot). Text fields
are shown as they are and structured fields as plain "key: value" lines with nothing escaped,
so a quote copied from what a model read is found again by the verdict validator when the
snapshot's `corpus` is that same text.

Not verified against the live service (no credentials where this was built; the owner's
access test settles each point):
  - the response body of InvokeModel for the two OpenAI-style models. steward_models.read_response() expects
    choices[0].message.content and usage.prompt_tokens / completion_tokens, takes
    prompt_tokens_details.cached_tokens as a part of prompt_tokens, and reads no cache-write
    count for these models. Another shape ends as outcome "invalid" with the reason;
  - response_format for the verifier (off unless the policy says structured_output: true) and
    the request field of the judge's effort (sent only with effort_field in the policy);
  - that the endpoints accept "title" and "description" in a schema ("$schema" and "$id" are
    removed before sending);
  - the token estimate of 4 characters per token, used for the pack limit only.

Standard library plus PyYAML (through harness_guard).
"""
import copy
import datetime as dt
import hashlib
import json
import math
import re
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import steward_budget as sb  # noqa: E402
import steward_models  # noqa: E402
import steward_verdict as sv  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROMPT_DIR = Path("harness") / "steward" / "prompts"
SCHEMA_PATHS = {"reviewer": ROOT / "harness" / "steward" / "review.schema.json",
                "verifier": ROOT / "harness" / "steward" / "verification.schema.json"}
ROLES = ("reviewer", "verifier", "judge")
COMMON_MARK = "<common block>"
ROLE_CARD_MARK = "{role_card}"
REPOSITORY_FIELDS = ("context", "rule_card")    # the same for every item of a repository
NOT_SENT = ("corpus",)                          # it repeats the other fields
IDENTITY = ("repository", "kind", "number", "head_sha")
EFFORTS = ("low", "medium", "high", "xhigh", "max")
EFFORT_FIELD = "output_config.effort"
CHARS_PER_TOKEN = 2.5                           # the local estimate; no model here offers a token count call.
                                                # The first run measured about 2.85 for code and technical text.
VERIFIER_PACK_TOKENS = 90000                    # of the verifier's 128K context
SLICE_LINES = 60
REVIEW_MAX_FINDINGS = 15                        # "At most 15 findings" in the reviewer prompt
PACK_RECORDS = ("files", "direction", "staleness", "proof", "checks", "decisions")   # snapshot fields sent whole
PACK_CUT_ORDER = ("direction", "files", "rule_card_checks", "decisions", "checks", "proof", "staleness")
HANDOVER_OUTCOMES = ("invalid", "refusal")
DIFF_FILE = re.compile(r"^diff --git a/(.*?) b/(.*)$")
HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")
FENCED = re.compile(r"^```[A-Za-z]*[ \t]*\n(.*?)\n?```$", re.S)


# Prompts ------------------------------------------------------------------------------------

def load_prompts(root=ROOT):
    """{"reviewer", "verifier", "judge"}: each role file with its first line, the common block
    mark, replaced by harness/steward/prompts/common.md. The {role_card} line of the common
    block is still in the text; system_prompt() fills it."""
    folder = Path(root) / PROMPT_DIR
    common = (folder / "common.md").read_text(encoding="utf-8").rstrip("\n")
    if common.count(ROLE_CARD_MARK) != 1 or not common.endswith("\n" + ROLE_CARD_MARK):
        raise ValueError(f"common.md must end with one {ROLE_CARD_MARK} line")
    prompts = {}
    for role in ROLES:
        first, _, rest = (folder / f"{role}.md").read_text(encoding="utf-8").partition("\n")
        if first != COMMON_MARK:
            raise ValueError(f"{role}.md must start with the line {COMMON_MARK}")
        prompts[role] = f"{common}\n{rest}".rstrip("\n")
    return prompts


@lru_cache(maxsize=1)
def _prompts():
    return load_prompts(ROOT)


@lru_cache(maxsize=2)
def _schema(role):
    return json.loads(SCHEMA_PATHS[role].read_text(encoding="utf-8"))


def system_prompt(role, role_card="", prompts=None):
    """The role's system rules. The role card (the expert role chosen for the item) takes the
    place of the {role_card} line; with no card the line is removed and nothing is added."""
    card = str(role_card or "").strip()
    return (prompts or _prompts())[role].replace("\n" + ROLE_CARD_MARK, "\n" + card if card else "", 1)


# Snapshot text ------------------------------------------------------------------------------

def _scalar(value):
    if isinstance(value, str):
        return value
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    return "{}" if value == {} else "[]" if value == [] else str(value)


def _nested(value):
    return isinstance(value, (dict, list)) and bool(value)


def plain(value, depth=0):
    """A snapshot value as readable text with nothing escaped, so that a quote copied from it
    exists character for character (white space aside) in the text the model was given.
    A dictionary becomes "key: value" lines, a list "- value" lines, nested values are indented."""
    pad = "  " * depth

    def entry(label, item):
        if _nested(item):
            return f"{pad}{label}\n{plain(item, depth + 1)}"
        text = _scalar(item)
        if "\n" in text:
            return f"{pad}{label}" + "".join(f"\n{pad}  {line}" for line in text.split("\n"))
        return f"{pad}{label} {text}"

    if _nested(value) and isinstance(value, dict):
        return "\n".join(entry(f"{key}:", item) for key, item in value.items())
    if _nested(value):
        return "\n".join(entry("-", item) for item in value)
    return pad + _scalar(value)


def _field(key, value):
    return f"## snapshot.{key}\n{value if isinstance(value, str) else plain(value)}"


def repository_block(snapshot):
    """Context pack and rule card: the same text for every item of a repository, so the second
    cache checkpoint is reused while items of one repository are judged back to back."""
    return f"REPOSITORY {snapshot.get('repository')}\n\n" + "\n\n".join(
        _field(key, snapshot.get(key)) for key in REPOSITORY_FIELDS)


def item_block(snapshot):
    """Every other field of the snapshot, in the snapshot's own order. `corpus` is not sent."""
    return "ITEM\n\n" + "\n\n".join(_field(key, value) for key, value in snapshot.items()
                                    if key not in REPOSITORY_FIELDS + NOT_SENT)


def snapshot_text(snapshot):
    """Everything the reviewer and the judge read of the snapshot. A snapshot builder that
    stores this text as `corpus` makes every exact quote pass steward_verdict.check_snapshot."""
    return f"{repository_block(snapshot)}\n\n{item_block(snapshot)}"


def estimate_tokens(value):
    """Tokens of a text or a request body, at CHARS_PER_TOKEN characters per token (on the high side)."""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return math.ceil(len(text) / CHARS_PER_TOKEN)


def review_order(snapshot):
    """Which answer the judge reads first, as REVIEW A: ("reviewer", "verifier") or the reverse.
    Decided by the sha256 of repository#number@head_sha, so it is the same every time for one
    item and head, and differs between items."""
    key = f"{snapshot.get('repository')}#{snapshot.get('number')}@{snapshot.get('head_sha') or ''}"
    even = int(hashlib.sha256(key.encode("utf-8")).hexdigest(), 16) % 2 == 0
    return ("reviewer", "verifier") if even else ("verifier", "reviewer")


# The verifier's evidence pack ---------------------------------------------------------------

def diff_sections(diff):
    """(lines, {path: (start, end)}): the part of a unified diff that belongs to each file.
    The old and the new path of a renamed file both lead to its part."""
    lines = str(diff or "").splitlines()
    starts = [index for index, line in enumerate(lines) if line.startswith("diff --git ")]
    sections = {}
    for position, start in enumerate(starts):
        end = starts[position + 1] if position + 1 < len(starts) else len(lines)
        match = DIFF_FILE.match(lines[start])
        for path in match.groups() if match else ():
            sections.setdefault(path, (start, end))
    return lines, sections


def _squash(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _line_position(lines, start, end, wanted):
    """Index of the diff line that is line `wanted` of the new file; when the new side has no
    such line in a hunk, of the old file (a removed line). None when no hunk holds it."""
    old = new = old_hit = None
    for index in range(start, end):
        line = lines[index]
        match = HUNK.match(line)
        if match:
            old, new = int(match.group(1)), int(match.group(2))
        elif new is None or line.startswith("\\"):
            continue
        elif line.startswith("+"):
            if new == wanted:
                return index
            new += 1
        elif line.startswith("-"):
            old_hit = index if old == wanted and old_hit is None else old_hit
            old += 1
        else:
            if new == wanted:
                return index
            old_hit = index if old == wanted and old_hit is None else old_hit
            old, new = old + 1, new + 1
    return old_hit


def _quote_position(lines, start, end, quote):
    """Index of the first line in [start, end) that holds the first line of the quote."""
    needle = next((_squash(part) for part in str(quote or "").splitlines() if part.strip()), "")
    if needle:
        for index in range(start, end):
            if needle in _squash(lines[index]):
                return index
    return None


def _window(lines, start, end, index, centred=True):
    low = max(start, index - SLICE_LINES // 2) if centred else index
    high = min(end, low + SLICE_LINES)
    return "\n".join(lines[max(start, high - SLICE_LINES) if centred else low:high])


def cited_place(snapshot, lines, sections, cited, line, quote):
    """Up to 60 lines around the place a finding or a value unit cites: (text, how, source).
    how is "line" (the line number was found in a hunk of the cited file), "quote" (the quote
    was found in the diff), "first-hunk" (the file is in the diff, the place is not), "field"
    (the cited name is a snapshot field, sliced around the quote), "record" (the cited snapshot
    field is in the pack as a whole) or "none"."""
    cited = str(cited or "").strip()
    bare = cited[2:] if cited.startswith(("a/", "b/", "./")) else cited
    candidates = [(cited, 0), (bare, 0)]
    for name in (cited, bare):
        head, _, tail = name.rpartition(":")                     # "path:12"
        if head and tail.isdigit():
            candidates.append((head, int(tail)))
    path, suffix = next(((name, number) for name, number in candidates if name in sections), (None, 0))
    if path:
        start, end = sections[path]
        wanted = line if steward_models.token_count(line) else suffix
        index = _line_position(lines, start, end, wanted) if wanted else None
        if index is not None:
            return _window(lines, start, end, index), "line", path
        index = _quote_position(lines, start, end, quote)
        if index is not None:
            return _window(lines, start, end, index), "quote", path
        index = next((i for i in range(start, end) if HUNK.match(lines[i])), start)
        return _window(lines, start, end, index, centred=False), "first-hunk", path
    index = _quote_position(lines, 0, len(lines), quote)
    if index is not None:
        path, (start, end) = next(((name, span) for name, span in sections.items() if span[0] <= index < span[1]),
                                  ("diff", (0, len(lines))))
        return _window(lines, start, end, index), "quote", path
    field = re.split(r"[.\[ :]", bare[len("snapshot."):] if bare.startswith("snapshot.") else bare, 1)[0]
    if field in PACK_RECORDS:
        return "", "record", field
    if field and field in snapshot and field not in ("diff",) + NOT_SENT:
        text = snapshot[field] if isinstance(snapshot[field], str) else plain(snapshot[field])
        field_lines = text.splitlines()
        index = _quote_position(field_lines, 0, len(field_lines), quote)
        return _window(field_lines, 0, len(field_lines), index or 0, centred=index is not None), "field", field
    return "", "none", cited


def render_pack(pack):
    """The verifier's user message: the reviewer's JSON, then the evidence pack as plain text."""
    rest = {key: value for key, value in pack.items() if key != "review"}
    return (f"REVIEW (the reviewer's JSON)\n{json.dumps(pack['review'], ensure_ascii=False)}\n\n"
            f"EVIDENCE PACK\n{plain(rest)}")


def build_evidence_pack(snapshot, review, limit_tokens=VERIFIER_PACK_TOKENS):
    """What the verifier gets instead of the whole snapshot (its context is 128K tokens):
    the reviewer's JSON; for every finding and value unit up to 60 lines around the cited
    place of the diff (or of the snapshot field it names); the file list and the direction
    record, which the verifier prompt tells it to check; the staleness record, the proof, the
    check results, the touched register entries and the checks of the rule card.
    The rendered pack is cut to `limit_tokens`: first the slices, from the last entry to the
    first, then whole records in PACK_CUT_ORDER. Everything that was cut is named under "cut"."""
    lines, sections = diff_sections(snapshot.get("diff"))
    evidence = []
    for kind, where, entries in (("finding", "file", review.get("findings")),
                                 ("unit", "ref", review.get("value_units"))):
        for entry in entries or []:
            text, how, source = cited_place(snapshot, lines, sections, entry.get(where), entry.get("line"),
                                            entry.get("quote"))
            evidence.append({"for": entry.get("id"), "kind": kind, "source": source, "match": how, "text": text})
    card = snapshot.get("rule_card")
    pack = {"review": review, "evidence": evidence, **{key: snapshot.get(key) for key in PACK_RECORDS},
            "rule_card_checks": card.get("checks") if isinstance(card, dict) else None, "cut": []}
    limit = limit_tokens * CHARS_PER_TOKEN
    for entry in reversed(evidence):
        if len(render_pack(pack)) <= limit:
            break
        if entry["text"]:
            entry.update(text="", match="cut")
            pack["cut"].append(f"evidence for {entry['kind']} {entry['for']}")
    for key in PACK_CUT_ORDER:
        if len(render_pack(pack)) <= limit:
            break
        if pack[key]:
            pack[key] = "cut"
            pack["cut"].append(key)
    return pack


# Requests -----------------------------------------------------------------------------------

def model_config(policy, role):
    """The role's entry of steward.models. A missing model family, token limit or reasoning effort
    is a configuration error and raises: code holds no default for them. The flex service tier
    is accepted for the two OpenAI-style models only (the judge model has the standard tier only)."""
    model = (policy["steward"]["models"].get(role)) or {}
    needed = ["family", "max_output_tokens"] + ([] if role == "judge" else ["reasoning_effort"])
    missing = [key for key in needed if not model.get(key)]
    if missing:
        raise ValueError(f"policy steward.models.{role}: missing {', '.join(missing)}")
    tiers = (None, "", "standard") if role == "judge" else (None, "", "standard", "flex")
    if model.get("service_tier") not in tiers:
        raise ValueError(f"policy steward.models.{role}: service_tier {model['service_tier']!r} is not supported")
    if role == "judge" and model.get("effort_field") and (
            model["effort_field"] != EFFORT_FIELD or model.get("effort") not in EFFORTS):
        raise ValueError(f"policy steward.models.judge: effort_field must be {EFFORT_FIELD} "
                         f"with effort one of {', '.join(EFFORTS)}")
    return model


def sendable_schema(schema):
    """A copy of the schema without "$schema" and "$id". They describe the file, not the
    answer, and a structured-output endpoint may reject a keyword it does not know."""
    return copy.deepcopy({key: value for key, value in schema.items() if key not in ("$schema", "$id")})


def _openai_request(policy, role, system, user):
    """OpenAI chat style body: the stable text in one system message, the item in the user
    message. The reasoning effort is always sent (the reviewer model's own default is max).
    response_format is sent for the reviewer and, for the verifier, only when the policy says
    structured_output: true, because its support on this endpoint is not verified."""
    model = model_config(policy, role)
    body = {"messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": model["max_output_tokens"], "reasoning_effort": model["reasoning_effort"]}
    if model.get("structured_output", role == "reviewer"):
        name = "steward_review" if role == "reviewer" else "steward_verification"
        body["response_format"] = {"type": "json_schema",
                                   "json_schema": {"name": name, "schema": sendable_schema(_schema(role))}}
    if model.get("service_tier") == "flex":
        body["service_tier"] = "flex"
    return model["family"], body


def build_reviewer_request(snapshot, policy, role_card=""):
    """(family, body) of the first review: system rules and repository block, then the item."""
    system = f"{system_prompt('reviewer', role_card)}\n\n{repository_block(snapshot)}"
    return _openai_request(policy, "reviewer", system, item_block(snapshot))


def build_verifier_request(snapshot, review, policy, role_card="", pack=None):
    """(family, body) of the verification: system rules, then the reviewer's JSON and the
    evidence pack. `pack` is the result of build_evidence_pack when the caller already has it."""
    pack = pack if pack is not None else build_evidence_pack(snapshot, review)
    return _openai_request(policy, "verifier", system_prompt("verifier", role_card), render_pack(pack))


def build_judge_request(snapshot, review, verification, policy, role_card=""):
    """(family, body) of the decision, Anthropic Messages style: two cached system blocks
    (the rules, then the repository block), then the item with the two answers as REVIEW A and
    REVIEW B in the order of review_order(). No temperature, top_p or top_k. The effort is sent
    only when the policy names the request field (effort_field: output_config.effort); the
    field is not verified, and without it the model uses its default."""
    model = model_config(policy, "judge")
    answers = {"reviewer": review, "verifier": verification}
    first, second = review_order(snapshot)
    user = (f"{item_block(snapshot)}\n\nREVIEW A\n{json.dumps(answers[first], ensure_ascii=False)}\n\n"
            f"REVIEW B\n{json.dumps(answers[second], ensure_ascii=False)}")
    output = {"format": {"type": "json_schema", "schema": sendable_schema(sv.load_schema())}}
    if model.get("effort_field"):
        output["effort"] = model["effort"]
    checkpoint = {"type": "ephemeral"}
    body = {"anthropic_version": "bedrock-2023-05-31", "max_tokens": model["max_output_tokens"],
            "system": [{"type": "text", "text": system_prompt("judge", role_card), "cache_control": dict(checkpoint)},
                       {"type": "text", "text": repository_block(snapshot), "cache_control": dict(checkpoint)}],
            "messages": [{"role": "user", "content": [{"type": "text", "text": user}]}],
            "output_config": output}
    return model["family"], body


def with_errors(body, errors):
    """A copy of the request with the validator's error list appended to the user content."""
    note = ("Your previous answer was rejected by the validator. Errors:\n"
            + "\n".join(f"- {str(error)[:300]}" for error in errors[:20])
            + "\nAnswer again with one JSON object that corrects every error.")
    body = copy.deepcopy(body)
    message = body["messages"][-1]
    if isinstance(message["content"], list):
        message["content"].append({"type": "text", "text": note})
    else:
        message["content"] = f"{message['content']}\n\n{note}"
    return body


# Answers ------------------------------------------------------------------------------------

def decode_answer(text):
    """(value, error). The answer must be one JSON object. A Markdown code fence around it, or
    words before and after it, are tolerated, because the verifier answers without a
    structured-output guarantee; the content itself is never changed."""
    text = str(text or "").strip()
    if not text:
        return None, "the answer is empty"
    fenced = FENCED.match(text)
    first, last = text.find("{"), text.rfind("}")
    for candidate in (text, fenced.group(1) if fenced else None, text[first:last + 1] if 0 <= first < last else None):
        if candidate:
            try:
                return json.loads(candidate), None
            except ValueError:
                continue
    return None, "the answer is not JSON"


def answer_problems(role, answer, snapshot=None, pack=None):
    """Errors of a parsed answer; an empty list means it is accepted.
    reviewer: review.schema.json and at most 15 findings. verifier: verification.schema.json,
    and a finding or unit whose evidence was cut from the pack must be answered cannot-verify.
    judge: steward_verdict.validate against the snapshot."""
    if role == "judge":
        return sv.validate(answer, snapshot)
    if role == "verifier":
        _empty_quotes(answer)
    errors = sv.check_schema(answer, _schema(role), "review" if role == "reviewer" else "verification")
    if errors:
        return errors
    if role == "reviewer" and len(answer["findings"]) > REVIEW_MAX_FINDINGS:
        errors.append(f"review.findings: more than {REVIEW_MAX_FINDINGS} entries")
    if role == "verifier" and pack:
        cut = {(entry["kind"], entry["for"]) for entry in pack["evidence"] if entry["match"] == "cut"}
        for kind, key in (("finding", "checked"), ("unit", "units_checked")):
            errors += [f"verification.{key} {entry['id']}: its evidence was cut from the pack, the status must be "
                       "cannot-verify" for entry in answer[key]
                       if (kind, entry["id"]) in cut and entry["status"] != "cannot-verify"]
    return errors


def _empty_quotes(answer):
    """A checked finding the verifier rejects or cannot verify may have nothing to quote: a missing
    quote there is an empty quote. A confirmed finding keeps the schema's rule and needs its quote."""
    checked = answer.get("checked") if isinstance(answer, dict) else None
    if not isinstance(checked, list):
        return
    for entry in checked:
        if isinstance(entry, dict) and "quote" not in entry and entry.get("status") in ("rejected", "cannot-verify"):
            entry["quote"] = ""


def drop_extra_fields(answer, schema):
    """Remove the properties a closed object of the schema does not have, in place, and count
    them: {"units_checked[].quote": 1, "other": 2}. A name the schema uses somewhere is kept as
    its place in the answer; any other name is counted as "other", so a word the model made up is
    never written to the receipt. Missing fields are not added: the schema check reports them."""
    known = set()

    def names(node):
        if isinstance(node, dict):
            known.update(node.get("properties", {}))
            for value in node.values():
                names(value)
        elif isinstance(node, list):
            for value in node:
                names(value)

    names(schema)
    dropped = {}

    def walk(value, node, where):
        if isinstance(value, dict) and node.get("type") == "object":
            properties = node.get("properties", {})
            if node.get("additionalProperties") is False:
                for key in [key for key in value if key not in properties]:
                    label = f"{where}.{key}".lstrip(".") if key in known else "other"
                    dropped[label] = dropped.get(label, 0) + 1
                    del value[key]
            for key, child in properties.items():
                if key in value:
                    walk(value[key], child, f"{where}.{key}")
        elif isinstance(value, list) and node.get("type") == "array" and isinstance(node.get("items"), dict):
            for entry in value:
                walk(entry, node["items"], f"{where}[]")

    walk(answer, schema, "")
    return dropped


# The cycle ----------------------------------------------------------------------------------

LEADING_TAG = re.compile(r"<[A-Za-z_]{1,20}>")


def answer_form(text):
    """The form of an answer that could not be read, for the record: its length, how it begins and
    ends and how many braces it opens and closes. Never its words."""
    text = str(text or "").strip()
    tag = LEADING_TAG.match(text)
    if tag:
        begins = tag.group(0) if tag.group(0) in {"<thinking>", "<reasoning>"} else "tag"
    elif text.startswith(("{", "```")):
        begins = "{" if text.startswith("{") else "```"
    else:
        begins = "other"
    ends = "}" if text.endswith("}") else "```" if text.endswith("```") else "other"
    return {"chars": len(text), "begins": begins, "ends": ends, "braces": [text.count("{"), text.count("}")]}


def receipt(role, record):
    """What one attempt cost and how it ended, from the call layer's own record of it. Numbers and
    names only: no prompt text, no answer text, no provider message."""
    known = record.get("cost_known")
    usd = record["cost"] if known else 0.0 if record["ledger_outcome"] == "released" else record["reserved"]
    out = {"role": role, "family": record["family"], "request_id": record.get("request_id"), "attempt": record["attempt"],
           "usd": usd, "cost_known": bool(known), "outcome": "ok" if record["status"] == "ok" else record["error"]}
    return dict(out, **{key: record.get(key) for key in ("input_tokens", "output_tokens", "cache_read_tokens",
                                                         "cache_write_tokens")})


def _ask(role, family, body, check, caller, purpose, head_sha, calls):
    """One role of the cycle: (outcome, answer, reasons). At most two answers are asked for, the
    second with the error list of the first. Retries after throttling, the spending limit and the
    evidence line of every attempt belong to the call layer (steward_models.Steward.invoke)."""
    errors = []
    for _ in range(2):
        before = len(caller.records)
        try:
            reply = caller.invoke(family, with_errors(body, errors) if errors else body, purpose=purpose, head_sha=head_sha)
        except sb.BudgetError as exc:
            return "budget", None, [f"{role}: {exc}"]
        except steward_models.PromptRefused as exc:
            return "invalid", None, [f"{role}: {exc}"]
        except Exception as exc:  # noqa: BLE001  a provider failure pauses the item, it never crashes the run
            return "paused", None, [f"{role}: {failure_name(exc)}"]
        finally:
            calls += [receipt(role, record) for record in caller.records[before:]]
        if reply["shape"]:
            calls[-1]["outcome"] = "invalid"
            return "invalid", None, [f"{role}: {reply['shape']}"]
        if role == "judge" and reply["stop_reason"] == "refusal":
            calls[-1]["outcome"] = "refusal"
            return "refusal", None, ["judge: the model refused to decide (stop_reason refusal)"]
        answer, error = decode_answer(reply["text"])
        if role == "verifier" and not error:
            dropped = drop_extra_fields(answer, _schema("verifier"))
            if dropped:
                calls[-1]["dropped_fields"] = dropped
        if error and reply["stop_reason"] in ("max_tokens", "length"):
            error += " (it stopped at the token limit)"
        errors = [error] if error else check(answer)
        if not errors:
            return "ok", answer, []
        calls[-1]["outcome"] = "invalid"
        if error:
            calls[-1]["answer_form"] = answer_form(reply["text"])
    return "invalid", None, [f"{role}: {error}" for error in errors]


def failure_name(exc):
    """Class name and, for an AWS client error, the error code. Never the message."""
    code = steward_models._code(exc)
    return type(exc).__name__ if code == type(exc).__name__ else f"{type(exc).__name__} {code}"


def run_cycle(snapshot, policy, caller, role_card="", now=None, purpose="review"):
    """Reviewer, verifier and judge on one snapshot. `caller` is a steward_models.Steward. Returns
    {"outcome", "reason", "at", "verdict", "review", "verification", "panel", "calls"}; outcome is
      ok        the judge's verdict passed the validator;
      invalid   an answer was unusable twice, or the text may not be sent: a person decides;
      refusal   the judge refused: a person decides;
      budget    the spending limit refused a call: no verdict, the item comes back;
      paused    a provider failed: no verdict, the item comes back. Never decided with two models.
    A policy or an environment without a model, a token limit or an effort raises before anything
    is reserved or sent."""
    now = now or dt.datetime.now(dt.timezone.utc)
    families = {role: model_config(policy, role)["family"] for role in ROLES}
    if len(set(families.values())) != len(ROLES):
        raise ValueError("policy steward.models: the three roles need three model families")
    for family in families.values():
        caller.adapter(family)
    result = {"outcome": "ok", "reason": "", "at": now.isoformat(), "verdict": None, "review": None,
              "verification": None, "panel": {"reviewer": None, "verifier": None}, "calls": []}

    def end(outcome, reasons):
        result.update(outcome=outcome, reason="; ".join(reasons)[:2000])
        if outcome in HANDOVER_OUTCOMES:
            result["verdict"] = sv.effective({key: snapshot.get(key) for key in IDENTITY}, list(reasons))
        return result

    def ask(role, request, check):
        return _ask(role, request[0], request[1], check, caller, f"{purpose}:{role}", snapshot.get("head_sha") or "",
                    result["calls"])

    outcome, review, reasons = ask("reviewer", build_reviewer_request(snapshot, policy, role_card),
                                   lambda answer: answer_problems("reviewer", answer))
    if outcome != "ok":
        return end(outcome, reasons)
    result["review"], result["panel"]["reviewer"] = review, review["action_proposal"]

    pack = build_evidence_pack(snapshot, review)
    if estimate_tokens(render_pack(pack)) > VERIFIER_PACK_TOKENS:
        return end("invalid", ["verifier: the review alone is larger than the evidence pack limit"])
    outcome, verification, reasons = ask("verifier", build_verifier_request(snapshot, review, policy, role_card, pack),
                                         lambda answer: answer_problems("verifier", answer, pack=pack))
    if outcome != "ok":
        return end(outcome, reasons)
    result["verification"], result["panel"]["verifier"] = verification, verification["action_recommendation"]

    outcome, verdict, reasons = ask("judge", build_judge_request(snapshot, review, verification, policy, role_card),
                                    lambda answer: answer_problems("judge", answer, snapshot))
    if outcome != "ok":
        return end(outcome, reasons)
    result["verdict"] = sv.effective(verdict, [])
    return result
