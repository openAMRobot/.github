#!/usr/bin/env python3
"""The steward's three model calls on Amazon Bedrock, on one frozen snapshot of an item.

Order: the reviewer (Kimi K3) reads the whole snapshot; the verifier (gpt-oss-120b) checks every
reviewer finding against an evidence pack built here by code; the judge (Claude Fable 5.2) reads
the snapshot and both answers and writes the verdict. One Region, one transport:
bedrock-runtime InvokeModel with the credentials of the environment (the workflow assumes an
OIDC role). Model IDs, efforts, token limits and the service tier come from
harness/policy.yaml, section steward.models, and from nowhere else.

What this tool does:
  - builds the three request bodies. The stable text comes first so that it can be cached:
    the system rules, then the repository block (context pack and rule card), then the item;
  - asks the budget before every call, retries included, and settles the real cost after;
  - treats every answer as untrusted data: it is parsed, checked against its schema
    (review.schema.json, verification.schema.json) or, for the judge, against
    tools/steward_verdict.py, and asked for once more with the error list when it is invalid;
  - returns a record of the cycle with one receipt per call (tokens, dollars, outcome).

What it never does:
  - it holds no GitHub token and writes nothing to GitHub or to a file; its only output is
    the returned record;
  - it never sends a snapshot that holds a secret-like string (the SECRET pattern of
    tools/harness_guard.py);
  - it never decides with two models: a provider that is down pauses the item;
  - it never repairs an answer and never puts prompt text or answer text into a receipt.

Snapshot text and quotes: the reviewer and the judge read snapshot_text(snapshot). Text fields
are shown as they are and structured fields as plain "key: value" lines with nothing escaped,
so a quote copied from what a model read is found again by the verdict validator when the
snapshot's `corpus` is that same text.

Not verified against the live service (no credentials where this was built; the owner's
access test settles each point):
  - the response body of InvokeModel for the two OpenAI-style models. read_response() expects
    choices[0].message.content and usage.prompt_tokens / completion_tokens, takes
    prompt_tokens_details.cached_tokens as a part of prompt_tokens, and reads no cache-write
    count for these models. Another shape ends as outcome "invalid" with the reason;
  - response_format for the verifier (off unless the policy says structured_output: true) and
    the request field of the judge's effort (sent only with effort_field in the policy);
  - that the endpoints accept "title" and "description" in a schema ("$schema" and "$id" are
    removed before sending);
  - the token estimate of 4 characters per token, used for the pack limit and the reservation.

Standard library plus PyYAML (through harness_guard). boto3 is imported only inside
bedrock_transport(), so the module and its tests load without it.
"""
import copy
import datetime as dt
import hashlib
import json
import math
import re
import sys
import time
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import steward_verdict as sv  # noqa: E402
from harness_guard import SECRET  # noqa: E402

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
CHARS_PER_TOKEN = 4                             # the local estimate; no model here offers a token count call
VERIFIER_PACK_TOKENS = 90000                    # of the verifier's 128K context
SLICE_LINES = 60
REVIEW_MAX_FINDINGS = 15                        # "At most 15 findings" in the reviewer prompt
PACK_RECORDS = ("files", "direction", "staleness", "proof", "checks", "decisions")   # snapshot fields sent whole
PACK_CUT_ORDER = ("direction", "files", "rule_card_checks", "decisions", "checks", "proof", "staleness")
TRANSPORT_RETRIES = 2                           # per role and cycle, for throttling and timeouts only
BACKOFF_SECONDS = (5, 20)
READ_TIMEOUT_SECONDS = 600                      # a new output schema alone can take about 90 seconds
HANDOVER_OUTCOMES = ("invalid", "refusal")
NO_USAGE = {"input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0, "cache_write_tokens": 0}
SECRET_REASON = "secret-like string in the snapshot"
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


def has_secret(snapshot, role_card=""):
    return bool(SECRET.search(json.dumps(snapshot, ensure_ascii=False, default=str))
                or SECRET.search(str(role_card or "")))


def estimate_tokens(value):
    """Tokens of a text or a request body, at 4 characters per token."""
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
        wanted = line if _count(line) else suffix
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
    """The role's entry of steward.models. A missing model ID, token limit or reasoning effort
    is a configuration error and raises: code holds no default for them. The flex service tier
    is accepted for the two OpenAI-style models only (the judge model has the standard tier only)."""
    model = (policy["steward"]["models"].get(role)) or {}
    needed = ["invoke_id", "max_output_tokens"] + ([] if role == "judge" else ["reasoning_effort"])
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
    return model["invoke_id"], body


def build_reviewer_request(snapshot, policy, role_card=""):
    """(model_id, body) of the first review: system rules and repository block, then the item."""
    system = f"{system_prompt('reviewer', role_card)}\n\n{repository_block(snapshot)}"
    return _openai_request(policy, "reviewer", system, item_block(snapshot))


def build_verifier_request(snapshot, review, policy, role_card="", pack=None):
    """(model_id, body) of the verification: system rules, then the reviewer's JSON and the
    evidence pack. `pack` is the result of build_evidence_pack when the caller already has it."""
    pack = pack if pack is not None else build_evidence_pack(snapshot, review)
    return _openai_request(policy, "verifier", system_prompt("verifier", role_card), render_pack(pack))


def build_judge_request(snapshot, review, verification, policy, role_card=""):
    """(model_id, body) of the decision, Anthropic Messages style: two cached system blocks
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
    return model["invoke_id"], body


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

def _count(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


def read_response(response):
    """{"text", "stop", "usage", "shape"} of a model response, in either body style. It never
    raises: `shape` says why the response is not what the adapter expects (then there is no
    answer to validate), and `usage` is None when the token counts are missing.

    OpenAI style: choices[0].message.content, choices[0].finish_reason, usage.prompt_tokens,
    usage.completion_tokens and, when present, usage.prompt_tokens_details.cached_tokens
    (taken as a part of prompt_tokens). Anthropic style: the text blocks of content[],
    stop_reason, usage.input_tokens, output_tokens, cache_read_input_tokens and
    cache_creation_input_tokens. A refusal needs no content."""
    reply = {"text": "", "stop": None, "usage": None, "shape": None}
    if not isinstance(response, dict):
        return dict(reply, shape="the response is not a JSON object")
    usage = response.get("usage") if isinstance(response.get("usage"), dict) else {}
    if "choices" in response:
        choice = response["choices"][0] if isinstance(response["choices"], list) and response["choices"] else None
        message = choice.get("message") if isinstance(choice, dict) else None
        prompt, completion = _count(usage.get("prompt_tokens")), _count(usage.get("completion_tokens"))
        if prompt is not None and completion is not None:
            details = usage.get("prompt_tokens_details")
            cached = min(prompt, _count(details.get("cached_tokens")) or 0) if isinstance(details, dict) else 0
            reply["usage"] = {"input_tokens": prompt - cached, "output_tokens": completion,
                              "cache_read_tokens": cached, "cache_write_tokens": 0}
        if not isinstance(message, dict):
            return dict(reply, shape="the response has no choices[0].message")
        content = message.get("content")
        if isinstance(content, list):
            content = "".join(part["text"] for part in content
                              if isinstance(part, dict) and isinstance(part.get("text"), str))
        reply["text"] = content if isinstance(content, str) else ""
        reply["stop"] = choice.get("finish_reason")
        return reply
    reply["stop"] = response.get("stop_reason")
    sent, made = _count(usage.get("input_tokens")), _count(usage.get("output_tokens"))
    if sent is not None and made is not None:
        reply["usage"] = {"input_tokens": sent, "output_tokens": made,
                          "cache_read_tokens": _count(usage.get("cache_read_input_tokens")) or 0,
                          "cache_write_tokens": _count(usage.get("cache_creation_input_tokens")) or 0}
    content = response.get("content")
    if not isinstance(content, list):
        missing = "the response has no choices and no content list"
        return reply if reply["stop"] == "refusal" else dict(reply, shape=missing)
    reply["text"] = "".join(block["text"] for block in content if isinstance(block, dict)
                            and block.get("type") == "text" and isinstance(block.get("text"), str))
    return reply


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


# Transport ----------------------------------------------------------------------------------

def bedrock_transport(policy, client=None):
    """transport(model_id, body) -> dict for production: bedrock-runtime InvokeModel in the one
    Region of the policy, with the credentials of the environment. The client's own retries are
    off, because every retry must pass the budget first (run_cycle retries itself)."""
    if client is None:
        import boto3  # imported here so that the module loads without it
        from botocore.config import Config
        client = boto3.client("bedrock-runtime", region_name=policy["steward"]["models"]["region"],
                              config=Config(read_timeout=READ_TIMEOUT_SECONDS, connect_timeout=10,
                                            retries={"total_max_attempts": 1}))

    def send(model_id, body):
        response = client.invoke_model(modelId=model_id, body=json.dumps(body), contentType="application/json",
                                       accept="application/json")
        raw = response["body"].read()
        try:
            return json.loads(raw)
        except ValueError:
            return {"not_json": True}
    return send


def failure_name(exc):
    """Class name and, for an AWS client error, the error code. Never the message."""
    response = getattr(exc, "response", None)
    error = response.get("Error") if isinstance(response, dict) else None
    code = error.get("Code") if isinstance(error, dict) else None
    return f"{type(exc).__name__} {code}" if isinstance(code, str) and code else type(exc).__name__


def failure_kind(exc):
    """The kind of a transport failure, from its name: "throttled" or "timeout" (worth a retry)
    or "error" (the provider is down for this run)."""
    name = failure_name(exc).lower()
    if "throttl" in name or "toomanyrequests" in name:
        return "throttled"
    return "timeout" if "timeout" in name or "timedout" in name else "error"


# The cycle ----------------------------------------------------------------------------------

def _receipt(role, model_id, attempt, outcome, usage, usd):
    return dict({"role": role, "model_id": model_id}, **(usage or NO_USAGE), usd=usd, attempt=attempt,
                outcome=outcome)


def _ask(role, model_id, body, check, budget, transport, sleep, calls):
    """One role of the cycle: (outcome, answer, reasons). At most two answers are asked for (the
    second with the error list of the first), and at most two sends are repeated after
    throttling or a timeout. Every send is reserved first and settled after: with the reported
    token counts; with nothing when the request was throttled or failed; with the whole
    reservation when it timed out or no counts came back, because it may have been billed."""
    retries, attempt, errors = TRANSPORT_RETRIES, 0, []
    for _ in range(2):
        request = with_errors(body, errors) if errors else body
        while True:
            attempt += 1
            reservation = budget.reserve(role, estimate_tokens(request), request["max_tokens"])
            if not reservation.get("ok"):
                return "budget", None, [f"{role}: {reservation.get('reason') or 'the budget refused the call'}"]
            try:
                response = transport(model_id, request)
                break
            except Exception as exc:  # noqa: BLE001  any transport failure pauses the item, it never crashes the run
                kind = failure_kind(exc)
                usd = budget.settle(reservation, None if kind == "timeout" else NO_USAGE)
                calls.append(_receipt(role, model_id, attempt, kind, None, usd))
                if kind == "error" or not retries:
                    return "paused", None, [f"{role}: {failure_name(exc)}"]
                sleep(BACKOFF_SECONDS[TRANSPORT_RETRIES - retries])
                retries -= 1
        reply = read_response(response)
        usd = budget.settle(reservation, reply["usage"])
        if reply["shape"]:
            calls.append(_receipt(role, model_id, attempt, "invalid", reply["usage"], usd))
            return "invalid", None, [f"{role}: {reply['shape']}"]
        if role == "judge" and reply["stop"] == "refusal":
            calls.append(_receipt(role, model_id, attempt, "refusal", reply["usage"], usd))
            return "refusal", None, ["judge: the model refused to decide (stop_reason refusal)"]
        answer, error = decode_answer(reply["text"])
        if error and reply["stop"] in ("max_tokens", "length"):
            error += " (it stopped at the token limit)"
        errors = [error] if error else check(answer)
        calls.append(_receipt(role, model_id, attempt, "invalid" if errors else "ok", reply["usage"], usd))
        if not errors:
            return "ok", answer, []
    return "invalid", None, [f"{role}: {error}" for error in errors]


def run_cycle(snapshot, policy, budget, transport, role_card="", now=None, sleep=time.sleep):
    """Reviewer, verifier, judge on one snapshot, in this order, through
    transport(model_id, body) -> dict. Returns

      {"outcome", "reason", "at", "verdict", "review", "verification",
       "panel": {"reviewer": review["action_proposal"], "verifier": verification["action_recommendation"]},
       "calls": [{"role", "model_id", "input_tokens", "output_tokens", "cache_read_tokens",
                  "cache_write_tokens", "usd", "attempt", "outcome"}]}

    outcome and verdict:
      ok        all three answers are valid; verdict is steward_verdict.effective(verdict, []).
      invalid   a secret-like string in the snapshot (nothing is sent), a response of an
                unexpected shape, or an answer that is still invalid after one retry with the
                error list. verdict is the hand-over of steward_verdict.effective: action
                "hand-to-human", valid false, the errors.
      refusal   the judge answered stop_reason "refusal". A normal outcome, never retried.
                verdict is the same hand-over.
      budget    the budget refused a reservation; the call was not made. verdict is None.
      paused    a transport failure that is not throttling or a timeout, or throttling and
                timeouts beyond two retries: a provider is down. verdict is None.
    The choice: invalid and refusal say something about the item, so a person gets it. budget
    and paused say nothing about the item, so there is no verdict and nothing is written; the
    item stays in the queue for the next run. A hand-over carries the identity of the snapshot,
    never the identity an invalid answer claimed.

    A receipt in `calls` holds numbers and names only, never prompt or answer text. Call
    outcomes: ok, invalid, refusal, throttled, timeout, error. `now` stamps the record.
    A policy without a model ID, a token limit or a reasoning effort raises ValueError before
    anything is reserved or sent."""
    now = now or dt.datetime.now(dt.timezone.utc)
    for role in ROLES:
        model_config(policy, role)
    result = {"outcome": "ok", "reason": "", "at": now.isoformat(), "verdict": None, "review": None,
              "verification": None, "panel": {"reviewer": None, "verifier": None}, "calls": []}

    def end(outcome, reasons):
        result.update(outcome=outcome, reason="; ".join(reasons)[:2000])
        if outcome in HANDOVER_OUTCOMES:
            result["verdict"] = sv.effective({key: snapshot.get(key) for key in IDENTITY}, list(reasons))
        return result

    def ask(role, request, check):
        return _ask(role, request[0], request[1], check, budget, transport, sleep, result["calls"])

    if has_secret(snapshot, role_card):
        return end("invalid", [SECRET_REASON])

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
