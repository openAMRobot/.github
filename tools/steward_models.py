#!/usr/bin/env python3
"""Steward model layer: three adapters (Kimi, GPT-OSS, Claude) on Amazon Bedrock,
a role router, and the one budgeted call path every model request goes through.

All three adapters use the Bedrock Converse API, so request and usage shapes are
the same; they differ in model ID, in how reasoning output is returned and in
which content blocks they accept. Model IDs or inference-profile IDs are never
written here: they come from GitHub variables, read from the Bedrock catalogue
of the account and region actually used (STEWARD_MODEL_KIMI, STEWARD_MODEL_GPTOSS,
STEWARD_MODEL_CLAUDE). A missing ID disables that adapter; it is not guessed.

Every call: reserve worst case (steward_budget) -> Converse -> settle with the
billed usage -> one evidence record (JSON line) with run ID, source SHA, model
ID, request ID, token counts, reserved and actual cost, verdict. The prompt is
recorded only as its SHA-256. A retry is a new reservation. An answer without a usable
token count is kept at its worst case. Text that holds a credential, or a name from the
confidential list (STEWARD_BLOCKED_TERMS, one per line, a secret), is never sent.

`call` sends plain text over Converse. `invoke` sends a whole InvokeModel body, which the
three-model review needs (tools/steward_review.py: answer schema, reasoning effort, prompt
cache). Both share one path for the limit, the retries and the evidence.

Independence rule: the reviewer role never resolves to the author's model family.
"""
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import steward_budget as sb  # noqa: E402
from harness_guard import SECRET  # noqa: E402

FAMILIES = ("kimi", "gptoss", "claude")
ENV_MODEL = {"kimi": "STEWARD_MODEL_KIMI", "gptoss": "STEWARD_MODEL_GPTOSS", "claude": "STEWARD_MODEL_CLAUDE"}

# Default role routing (overridable with STEWARD_ROUTING JSON {"role": "family"}).
# Cheap, high-volume classification on the open-weight models; authoring on
# Claude; review on a different family from the author.
DEFAULT_ROUTING = {"triage": "kimi", "classify": "gptoss", "author": "claude", "repair": "claude",
                   "review": "gptoss", "summarise": "kimi"}

# Errors after which Bedrock has not processed (and not billed) the request.
NOT_PROCESSED = {"ThrottlingException", "AccessDeniedException", "ValidationException",
                 "ResourceNotFoundException", "ServiceQuotaExceededException",
                 "ModelNotReadyException", "UnrecognizedClientException"}
# Seconds before the second and the third try. First run (2026-12-17): the judge was busy three
# times within 11 seconds with waits of 2 and 4; a busy provider needs longer.
RETRY_WAITS = (15, 45)
RETRYABLE = {"ThrottlingException", "ModelNotReadyException", "ServiceUnavailableException",
             "InternalServerException", "ModelTimeoutException"}


class ModelConfigError(RuntimeError):
    pass


class PromptRefused(RuntimeError):
    """The text may not be sent to a model. The message never repeats it."""


def token_count(value):
    """A whole number of tokens, or None: a missing count is not zero."""
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


ACCOUNT = re.compile(r"(?<=:)\d{12}(?=:)")


def public_id(model_id):
    """A model ID for logs and records: the profile ARN without the AWS account number."""
    return ACCOUNT.sub("<account>", model_id)


def squeeze(text):
    """Letters and digits only, in lower case, so that "Acme Corp", "acme-corp" and "ACME_CORP" are one."""
    return "".join(char for char in text.casefold() if char.isalnum())


def blocked_terms(env=None):
    """The confidential names of STEWARD_BLOCKED_TERMS. A name of one to three characters would hit
    ordinary words, so it is a configuration error. The error never repeats the name."""
    raw = (os.environ if env is None else env).get("STEWARD_BLOCKED_TERMS", "")
    terms = [squeeze(line) for line in raw.splitlines() if line.strip()]
    if any(len(term) < 4 for term in terms):
        raise ModelConfigError("STEWARD_BLOCKED_TERMS: every name needs at least 4 letters or digits")
    return tuple(terms)


def strings(value):
    """Every text inside a JSON-like value, keys included."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, entry in value.items():
            yield str(key)
            yield from strings(entry)
    elif isinstance(value, (list, tuple)):
        for entry in value:
            yield from strings(entry)


REASONING = re.compile(r"\A\s*<reasoning>(.*?)(?:</reasoning>\s*|\Z)", re.S)


def split_reasoning(text):
    """(answer, reasoning_chars). GPT-OSS on Bedrock starts message.content with its reasoning in
    <reasoning> tags. Only a block at the very start is reasoning; one cut off by the token limit
    leaves no answer. reasoning_chars is None when there is no such block."""
    found = REASONING.match(text)
    if not found:
        return text, None
    return text[found.end():], len(found.group(1))


def read_response(response):
    """{"text", "stop", "usage", "shape"} of a model response, in either body style. It never
    raises: `shape` says why the response is not what the adapter expects (then there is no
    answer to validate), and `usage` is None when the token counts are missing.

    OpenAI style: choices[0].message.content, choices[0].finish_reason, usage.prompt_tokens,
    usage.completion_tokens and, when present, usage.prompt_tokens_details.cached_tokens
    (taken as a part of prompt_tokens). Anthropic style: the text blocks of content[],
    stop_reason, usage.input_tokens, output_tokens, cache_read_input_tokens and
    cache_creation_input_tokens. A refusal needs no content."""
    reply = {"text": "", "stop": None, "usage": None, "shape": None, "reasoning_chars": None}
    if not isinstance(response, dict):
        return dict(reply, shape="the response is not a JSON object")
    usage = response.get("usage") if isinstance(response.get("usage"), dict) else {}
    if "choices" in response:
        choice = response["choices"][0] if isinstance(response["choices"], list) and response["choices"] else None
        message = choice.get("message") if isinstance(choice, dict) else None
        prompt, completion = token_count(usage.get("prompt_tokens")), token_count(usage.get("completion_tokens"))
        if prompt is not None and completion is not None:
            details = usage.get("prompt_tokens_details")
            cached = min(prompt, token_count(details.get("cached_tokens")) or 0) if isinstance(details, dict) else 0
            reply["usage"] = {"input_tokens": prompt - cached, "output_tokens": completion,
                              "cache_read_tokens": cached, "cache_write_tokens": 0}
        if not isinstance(message, dict):
            return dict(reply, shape="the response has no choices[0].message")
        content = message.get("content")
        if isinstance(content, list):
            content = "".join(part["text"] for part in content
                              if isinstance(part, dict) and isinstance(part.get("text"), str))
        reply["text"], reply["reasoning_chars"] = split_reasoning(content if isinstance(content, str) else "")
        reply["stop"] = choice.get("finish_reason")
        return reply
    reply["stop"] = response.get("stop_reason")
    sent, made = token_count(usage.get("input_tokens")), token_count(usage.get("output_tokens"))
    if sent is not None and made is not None:
        reply["usage"] = {"input_tokens": sent, "output_tokens": made,
                          "cache_read_tokens": token_count(usage.get("cache_read_input_tokens")) or 0,
                          "cache_write_tokens": token_count(usage.get("cache_creation_input_tokens")) or 0}
    content = response.get("content")
    if not isinstance(content, list):
        missing = "the response has no choices and no content list"
        return reply if reply["stop"] == "refusal" else dict(reply, shape=missing)
    reply["text"] = "".join(block["text"] for block in content if isinstance(block, dict)
                            and block.get("type") == "text" and isinstance(block.get("text"), str))
    return reply


def _code(exc):
    response = getattr(exc, "response", None) or {}
    return str((response.get("Error") or {}).get("Code", "")) or type(exc).__name__


class BedrockAdapter:
    """One model family on Bedrock Converse."""

    family = None

    def __init__(self, client, model_id):
        if not model_id:
            raise ModelConfigError(f"no model ID configured for {self.family} ({ENV_MODEL[self.family]})")
        self.client, self.model_id = client, model_id

    def request(self, system, prompt, max_tokens, temperature=None):
        req = {"modelId": self.model_id,
               "messages": [{"role": "user", "content": [{"text": prompt}]}],
               "inferenceConfig": {"maxTokens": int(max_tokens)}}
        if temperature is not None:
            req["inferenceConfig"]["temperature"] = float(temperature)
        if system:
            req["system"] = [{"text": system}]
        return req

    def parse(self, response):
        blocks = (((response.get("output") or {}).get("message") or {}).get("content")) or []
        text = "".join(b.get("text", "") for b in blocks if "text" in b)
        reasoning = "".join(((b.get("reasoningContent") or {}).get("reasoningText") or {}).get("text", "")
                            for b in blocks if "reasoningContent" in b)
        usage = response.get("usage") or {}
        meta = response.get("ResponseMetadata") or {}
        return {"text": text, "reasoning_chars": len(reasoning),
                "input_tokens": token_count(usage.get("inputTokens")),
                "output_tokens": token_count(usage.get("outputTokens")),
                "cache_read_tokens": token_count(usage.get("cacheReadInputTokens", 0)),
                "cache_write_tokens": token_count(usage.get("cacheWriteInputTokens", 0)),
                "stop_reason": response.get("stopReason"),
                "request_id": meta.get("RequestId") or (meta.get("HTTPHeaders") or {}).get("x-amzn-requestid"),
                "latency_ms": (response.get("metrics") or {}).get("latencyMs")}

    def converse(self, system, prompt, max_tokens, temperature=None):
        return self.parse(self.client.converse(**self.request(system, prompt, max_tokens, temperature)))


class KimiAdapter(BedrockAdapter):
    family = "kimi"


class GptOssAdapter(BedrockAdapter):
    """GPT-OSS returns reasoning as reasoningContent blocks; the answer is the text
    blocks only. Reasoning tokens count as output tokens, bounded by maxTokens."""
    family = "gptoss"


class ClaudeAdapter(BedrockAdapter):
    """The model card allows no temperature but the default, so none is accepted here."""
    family = "claude"

    def request(self, system, prompt, max_tokens, temperature=None):
        if temperature is not None:
            raise ModelConfigError("the Claude model takes no temperature; leave it out")
        return super().request(system, prompt, max_tokens)


ADAPTERS = {"kimi": KimiAdapter, "gptoss": GptOssAdapter, "claude": ClaudeAdapter}


def configured_models(env=None):
    env = os.environ if env is None else env
    return {fam: env.get(var, "").strip() for fam, var in ENV_MODEL.items() if env.get(var, "").strip()}


def routing(env=None):
    env = os.environ if env is None else env
    table = dict(DEFAULT_ROUTING)
    raw = env.get("STEWARD_ROUTING", "").strip()
    if raw:
        override = json.loads(raw)
        unknown = {f for f in override.values() if f not in FAMILIES}
        if unknown:
            raise ModelConfigError(f"STEWARD_ROUTING names unknown families: {sorted(unknown)}")
        table.update(override)
    return table


def route(role, table, author_family=None):
    family = table.get(role)
    if family is None:
        raise ModelConfigError(f"no route for role {role!r}")
    if role == "review" and author_family is not None and family == author_family:
        raise ModelConfigError(f"review routed to {family}, the author's own family; independence rule")
    return family


class Steward:
    """The single budgeted call path."""

    def __init__(self, client, ledger, prices, evidence_path, models=None, run_id=None, source_sha=None,
                 max_attempts=3, sleep=None, blocked=()):
        self.client, self.ledger, self.prices = client, ledger, prices
        self.evidence_path = Path(evidence_path)
        self.models = configured_models() if models is None else models
        self.run_id = run_id or os.environ.get("GITHUB_RUN_ID") or uuid.uuid4().hex[:12]
        self.source_sha = source_sha or os.environ.get("GITHUB_SHA", "")
        # time.sleep is looked up when it is used, so a test can replace it.
        self.max_attempts, self.blocked = max_attempts, tuple(blocked)
        self.sleep = sleep or (lambda seconds: time.sleep(seconds))
        self.records = []          # every attempt of this run, as written to the evidence file

    def adapter(self, family):
        return ADAPTERS[family](self.client, self.models.get(family))

    def refuse_text(self, value):
        """Raise when a text may not go to a model. The reason never repeats what was found."""
        for text in strings(value):
            if SECRET.search(text):
                raise PromptRefused("the text holds something that looks like a credential; nothing was sent")
            if self.blocked:
                plain = squeeze(text)
                if any(term in plain for term in self.blocked):
                    raise PromptRefused("the text holds a confidential name; nothing was sent")

    def invoke(self, family, body, *, purpose="", head_sha=""):
        """Send one InvokeModel body. The body names its own max_tokens. The result has the fields
        of `call` plus "shape", which says why the answer is not in a known form, or None."""
        adapter = self.adapter(family)
        max_tokens = token_count(body.get("max_tokens"))
        if not max_tokens:
            raise ModelConfigError("the request body needs max_tokens, a whole number above zero")
        self.refuse_text(body)
        raw = json.dumps(body, ensure_ascii=False)

        def send():
            response = self.client.invoke_model(modelId=adapter.model_id, body=raw.encode("utf-8"),
                                                contentType="application/json", accept="application/json")
            content = response["body"].read()
            try:
                answer = json.loads(content)
            except ValueError:
                answer = None
            reply = read_response(answer)
            usage = reply["usage"] or {}
            return {"text": reply["text"], "shape": reply["shape"], "stop_reason": reply["stop"],
                    "reasoning_chars": reply["reasoning_chars"],
                    "latency_ms": None, "request_id": (response.get("ResponseMetadata") or {}).get("RequestId"),
                    **{key: usage.get(key) for key in ("input_tokens", "output_tokens", "cache_read_tokens",
                                                       "cache_write_tokens")}}
        return self._spend(family, adapter.model_id, send, [raw], max_tokens, purpose, head_sha)

    def call(self, family, prompt, *, max_tokens, system="", purpose="", head_sha="", temperature=None):
        adapter = self.adapter(family)  # raises before any reservation when the ID is missing
        self.refuse_text([system, prompt])
        adapter.request(system, prompt, max_tokens, temperature)     # a bad request costs no reservation
        return self._spend(family, adapter.model_id, lambda: adapter.converse(system, prompt, max_tokens, temperature),
                           [system, prompt], max_tokens, purpose, head_sha)

    def _spend(self, family, model_id, send, texts, max_tokens, purpose, head_sha):
        """Reserve the worst case, send, settle, record: for every request and every retry."""
        price = sb.price_for(self.prices, model_id, family)
        worst = sb.worst_case_cost(price, sb.upper_bound_input_tokens(texts), max_tokens)
        prompt_sha = hashlib.sha256("\0".join(texts).encode()).hexdigest()
        last_error = None
        for attempt in range(1, self.max_attempts + 1):
            rid = self.ledger.reserve(worst, model_id=public_id(model_id), run_id=self.run_id,
                                      purpose=purpose, attempt=attempt)
            started = time.monotonic()
            try:
                out = send()
            except Exception as exc:  # noqa: BLE001 - classify provider errors
                code = _code(exc)
                if code in NOT_PROCESSED:
                    self.ledger.release(rid, f"not processed: {code}")
                    outcome = "released"
                else:
                    outcome = "unknown-outcome-kept-at-worst-case"  # fail closed
                self._record(family, model_id, purpose, head_sha, prompt_sha, attempt, rid,
                             worst, None, status="error", error=code, ledger_outcome=outcome)
                last_error = exc
                if code in RETRYABLE and attempt < self.max_attempts:
                    self.sleep(RETRY_WAITS[min(attempt, len(RETRY_WAITS)) - 1])
                    continue
                raise
            counts = [out[key] for key in ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens")]
            cost, ledger_outcome = worst, "no-token-count-kept-at-worst-case"
            if None not in counts and sum(counts) > 0:
                try:
                    cost = sb.actual_cost(price, *counts)
                    self.ledger.settle(rid, cost, request_id=out["request_id"], input_tokens=counts[0],
                                       output_tokens=counts[1], cache_read_tokens=counts[2], cache_write_tokens=counts[3])
                    ledger_outcome = "settled"
                except sb.BudgetError as exc:
                    # The answer is paid for. Keep it, and leave the reservation open at its worst
                    # case: raising would make the caller ask, and pay, a second time.
                    cost, ledger_outcome = worst, f"not-settled-kept-at-worst-case: {type(exc).__name__}"
            out.update(model_id=public_id(model_id), family=family, cost=cost, reserved=worst, attempt=attempt,
                       cost_known=ledger_outcome == "settled",
                       wall_ms=int((time.monotonic() - started) * 1000))
            self._record(family, model_id, purpose, head_sha, prompt_sha, attempt, rid, worst, out,
                         status="ok", ledger_outcome=ledger_outcome)
            return out
        raise last_error  # pragma: no cover - loop always returns or raises

    def _record(self, family, model_id, purpose, head_sha, prompt_sha, attempt, rid, worst, out, **extra):
        rec = {"ts": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "run_id": self.run_id,
               "source_sha": self.source_sha, "head_sha": head_sha, "purpose": purpose, "family": family,
               "model_id": public_id(model_id), "attempt": attempt, "reservation_id": rid, "reserved": round(worst, 8),
               "prompt_sha256": prompt_sha}
        if out:
            rec.update({k: out[k] for k in ("request_id", "input_tokens", "output_tokens", "cache_read_tokens",
                                            "cache_write_tokens", "cost_known", "stop_reason",
                                            "latency_ms", "reasoning_chars")})
            rec["cost"] = round(out["cost"], 8)
        rec.update(extra)
        self.records.append(rec)
        self.evidence_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.evidence_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
