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
token count is kept at its worst case. Text that holds a credential is never sent.

Independence rule: the reviewer role never resolves to the author's model family.
"""
import datetime as dt
import hashlib
import json
import os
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
RETRYABLE = {"ThrottlingException", "ModelNotReadyException", "ServiceUnavailableException",
             "InternalServerException", "ModelTimeoutException"}


class ModelConfigError(RuntimeError):
    pass


class PromptRefused(RuntimeError):
    """The text may not be sent to a model. The message never repeats it."""


def token_count(value):
    """A whole number of tokens, or None: a missing count is not zero."""
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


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
                 max_attempts=3, sleep=time.sleep):
        self.client, self.ledger, self.prices = client, ledger, prices
        self.evidence_path = Path(evidence_path)
        self.models = configured_models() if models is None else models
        self.run_id = run_id or os.environ.get("GITHUB_RUN_ID") or uuid.uuid4().hex[:12]
        self.source_sha = source_sha or os.environ.get("GITHUB_SHA", "")
        self.max_attempts, self.sleep = max_attempts, sleep

    def adapter(self, family):
        return ADAPTERS[family](self.client, self.models.get(family))

    def call(self, family, prompt, *, max_tokens, system="", purpose="", head_sha="", temperature=None):
        adapter = self.adapter(family)  # raises before any reservation when the ID is missing
        if SECRET.search(system) or SECRET.search(prompt):
            raise PromptRefused("the text holds something that looks like a credential; nothing was sent")
        adapter.request(system, prompt, max_tokens, temperature)     # a bad request costs no reservation
        price = sb.price_for(self.prices, adapter.model_id, family)
        worst = sb.worst_case_cost(price, sb.upper_bound_input_tokens([system, prompt]), max_tokens)
        prompt_sha = hashlib.sha256((system + "\0" + prompt).encode()).hexdigest()
        last_error = None
        for attempt in range(1, self.max_attempts + 1):
            rid = self.ledger.reserve(worst, model_id=adapter.model_id, run_id=self.run_id,
                                      purpose=purpose, attempt=attempt)
            started = time.monotonic()
            try:
                out = adapter.converse(system, prompt, max_tokens, temperature)
            except Exception as exc:  # noqa: BLE001 - classify provider errors
                code = _code(exc)
                if code in NOT_PROCESSED:
                    self.ledger.release(rid, f"not processed: {code}")
                    outcome = "released"
                else:
                    outcome = "unknown-outcome-kept-at-worst-case"  # fail closed
                self._record(family, adapter.model_id, purpose, head_sha, prompt_sha, attempt, rid,
                             worst, None, status="error", error=code, ledger_outcome=outcome)
                last_error = exc
                if code in RETRYABLE and attempt < self.max_attempts:
                    self.sleep(min(2 ** attempt, 20))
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
            out.update(model_id=adapter.model_id, family=family, cost=cost, reserved=worst, attempt=attempt,
                       cost_known=ledger_outcome == "settled",
                       wall_ms=int((time.monotonic() - started) * 1000))
            self._record(family, adapter.model_id, purpose, head_sha, prompt_sha, attempt, rid, worst, out,
                         status="ok", ledger_outcome=ledger_outcome)
            return out
        raise last_error  # pragma: no cover - loop always returns or raises

    def _record(self, family, model_id, purpose, head_sha, prompt_sha, attempt, rid, worst, out, **extra):
        rec = {"ts": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "run_id": self.run_id,
               "source_sha": self.source_sha, "head_sha": head_sha, "purpose": purpose, "family": family,
               "model_id": model_id, "attempt": attempt, "reservation_id": rid, "reserved": round(worst, 8),
               "prompt_sha256": prompt_sha}
        if out:
            rec.update({k: out[k] for k in ("request_id", "input_tokens", "output_tokens", "cache_read_tokens",
                                            "cache_write_tokens", "cost_known", "stop_reason",
                                            "latency_ms", "reasoning_chars")})
            rec["cost"] = round(out["cost"], 8)
        rec.update(extra)
        self.evidence_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.evidence_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
