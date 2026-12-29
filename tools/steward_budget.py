#!/usr/bin/env python3
"""Fail-closed spend ledger for Steward model calls: atomic worst-case reservation
before every request, settlement with the billed usage afterwards.

Why reservations: a cap checked after a call has already been spent. Every call
(and every retry, which is a new call) first reserves its worst-case cost: the
prompt's upper-bound token count times the input price plus max_tokens times the
output price. The reservation succeeds only if

    settled actual cost + open reservations + this worst case <= cap

and it is written in the same compare-and-swap as the check, so concurrent
callers on one machine (file backend, fcntl lock) or on many runners (S3 backend,
conditional PUT with If-Match) can never overshoot the cap together.

Fail closed, always:
  - a monthly cap (STEWARD_MONTHLY_CAP_USD) counts next to the total cap: what was reserved in
    this calendar month (UTC) plus every reservation that is still open, whatever its month;
  - no cap configured, no price for a model, an unreadable or corrupt ledger: refuse;
  - no ledger: refuse. A ledger is made once, by hand, with `create`, which asks what was
    already spent. A lost ledger would otherwise hand out the whole cap a second time;
  - an answer without a usable token count: the reservation stays open, like the next point;
  - an outcome that is not known (timeout, dropped connection, crash before
    settle): the reservation stays open and counts at its worst case forever,
    until a person settles it from the provider's bill (`settle-manual`);
  - only an error the provider documents as "request not processed" (throttling,
    access denied, validation) releases the reservation.

No money figure lives in the repository (harness/policy.yaml budgets): the cap and
prices come from the environment (STEWARD_BUDGET_CAP, which the workflow fills from the
first-run or the pilot limit, and STEWARD_PRICES_JSON). Both limits count against one
ledger, so what the first run spent is part of the pilot's total. Amounts are in the cap's currency unit (the pilot uses USD).

  steward_budget.py status  [--ledger PATH | --s3 s3://bucket/key]
  steward_budget.py create --already-spent AMOUNT   (once; never overwrites a ledger)
  steward_budget.py settle-manual RESERVATION_ID ACTUAL --note TEXT
"""
import argparse
import contextlib
import datetime as dt
import fcntl
import json
import math
import os
import sys
import time
import uuid
from pathlib import Path

LEDGER_VERSION = 1
# Bytes of UTF-8 are an upper bound on BPE token counts for every tokenizer we
# route to (each token covers at least one byte); the margin covers the chat
# template and message framing the provider adds around the prompt.
TEMPLATE_TOKEN_MARGIN = 512


class BudgetError(RuntimeError):
    """Base class: every subclass means "do not make the call"."""


class BudgetExceeded(BudgetError):
    pass


class BudgetConfigError(BudgetError):
    pass


class LedgerCorrupt(BudgetError):
    pass


class LedgerMissing(BudgetError):
    pass


class CasConflict(Exception):
    """Another writer changed the ledger between read and write; retry."""


def now_iso():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def empty_ledger():
    return {"version": LEDGER_VERSION, "entries": []}


CREATE_HINT = "refusing every call (a person makes it with `create --already-spent AMOUNT`)"


def create(store, already_spent):
    """Make the one ledger of a pilot. What was spent before, zero included, must be stated."""
    if not _finite_nonneg(already_spent):
        raise BudgetConfigError(f"the amount already spent must be a number, zero or above, got {already_spent!r}")
    state = empty_ledger()
    if already_spent:
        state["entries"].append({"id": uuid.uuid4().hex, "status": "settled", "reserved": float(already_spent),
                                 "actual": float(already_spent), "purpose": "spent before this ledger",
                                 "settled_at": now_iso()})
    store.create(state)


def validate_ledger(state):
    if not isinstance(state, dict) or state.get("version") != LEDGER_VERSION:
        raise LedgerCorrupt("ledger has no supported version field")
    entries = state.get("entries")
    if not isinstance(entries, list):
        raise LedgerCorrupt("ledger entries is not a list")
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("status") not in {"reserved", "settled", "released"}:
            raise LedgerCorrupt(f"ledger entry has no valid status: {entry!r}")
        for key in ("id", "reserved"):
            if key not in entry:
                raise LedgerCorrupt(f"ledger entry lacks {key}: {entry!r}")
        if not _finite_nonneg(entry["reserved"]):
            raise LedgerCorrupt(f"ledger entry has an invalid reserved amount: {entry!r}")
        if entry["status"] == "settled" and not _finite_nonneg(entry.get("actual")):
            raise LedgerCorrupt(f"settled entry has no valid actual amount: {entry!r}")
    return state


def _finite_nonneg(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0


def committed(state):
    """Money that is spent or may be spent: settled actuals plus open worst cases."""
    total = 0.0
    for entry in state["entries"]:
        if entry["status"] == "settled":
            total += float(entry["actual"])
        elif entry["status"] == "reserved":
            total += float(entry["reserved"])
    return total


def committed_in_month(state, month):
    """The part of committed() that counts against the calendar month (UTC), "YYYY-MM": entries
    reserved in it, and every open reservation. An entry without a readable date counts too."""
    entries = []
    for entry in state["entries"]:
        at = entry.get("reserved_at") or entry.get("settled_at")
        dated = isinstance(at, str) and len(at) >= 7 and at[4] == "-"
        if entry["status"] == "reserved" or not dated or at[:7] == month:
            entries.append(entry)
    return committed({"entries": entries})


def summary(state, cap=None, monthly_cap=None):
    settled = [e for e in state["entries"] if e["status"] == "settled"]
    open_ = [e for e in state["entries"] if e["status"] == "reserved"]
    out = {
        "committed": round(committed(state), 6),
        "settled_actual": round(sum(float(e["actual"]) for e in settled), 6),
        "open_reservations": len(open_),
        "open_reserved": round(sum(float(e["reserved"]) for e in open_), 6),
        "calls_settled": len(settled),
        "calls_released": sum(1 for e in state["entries"] if e["status"] == "released"),
    }
    if cap is not None:
        out["cap"] = cap
        out["headroom"] = round(cap - committed(state), 6)
    if monthly_cap is not None:
        spent = committed_in_month(state, now_iso()[:7])
        out.update(monthly_cap=monthly_cap, month_committed=round(spent, 6), month_headroom=round(monthly_cap - spent, 6))
    return out


# ----------------------------------------------------------------------------- stores
class FileStore:
    """One JSON file; a sibling .lock file serialises read-modify-write on one host."""

    def __init__(self, path):
        self.path = Path(path)
        self.lock_path = self.path.with_name(self.path.name + ".lock")

    @contextlib.contextmanager
    def transaction(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.lock_path, "a+") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                state = self._read()
                box = {"state": state}
                yield box
                if box.get("write"):
                    tmp = self.path.with_name(f".{self.path.name}.{uuid.uuid4().hex}.tmp")
                    tmp.write_text(json.dumps(box["state"], indent=1, sort_keys=True), encoding="utf-8")
                    os.replace(tmp, self.path)
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    def create(self, state):
        """Write the first ledger; an existing file is never touched."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(f".{self.path.name}.{uuid.uuid4().hex}.tmp")
        tmp.write_text(json.dumps(state, indent=1, sort_keys=True), encoding="utf-8")
        try:
            os.link(tmp, self.path)          # fails when the name exists, so two creators cannot both win
        except FileExistsError as exc:
            raise BudgetError(f"{self.path} exists already; nothing was changed") from exc
        finally:
            tmp.unlink()

    def _read(self):
        if not self.path.exists():
            raise LedgerMissing(f"no ledger at {self.path}; {CREATE_HINT}")
        try:
            return validate_ledger(json.loads(self.path.read_text(encoding="utf-8")))
        except json.JSONDecodeError as exc:
            raise LedgerCorrupt(f"{self.path}: {exc}") from exc


class S3Store:
    """One S3 object; compare-and-swap with conditional PUT (If-Match / If-None-Match).
    Safe across concurrent GitHub runners. The client is a boto3 S3 client."""

    def __init__(self, client, bucket, key):
        self.client, self.bucket, self.key = client, bucket, key

    @contextlib.contextmanager
    def transaction(self):
        etag = None
        try:
            obj = self.client.get_object(Bucket=self.bucket, Key=self.key)
            etag = obj["ETag"]
            try:
                state = validate_ledger(json.loads(obj["Body"].read()))
            except json.JSONDecodeError as exc:
                raise LedgerCorrupt(f"s3://{self.bucket}/{self.key}: {exc}") from exc
        except Exception as exc:  # noqa: BLE001 - classify below
            if isinstance(exc, LedgerCorrupt):
                raise
            if _error_code(exc) not in {"NoSuchKey", "404"}:
                raise BudgetError(f"ledger unreadable: {exc}") from exc
            raise LedgerMissing(f"no ledger at s3://{self.bucket}/{self.key}; {CREATE_HINT}") from exc
        box = {"state": state}
        yield box
        if box.get("write"):
            body = json.dumps(box["state"], indent=1, sort_keys=True).encode()
            try:
                self.client.put_object(Bucket=self.bucket, Key=self.key, Body=body,
                                       ContentType="application/json", IfMatch=etag)
            except Exception as exc:  # noqa: BLE001
                if _error_code(exc) in {"PreconditionFailed", "412", "ConditionalRequestConflict", "409"}:
                    raise CasConflict() from exc
                raise BudgetError(f"ledger write failed: {exc}") from exc


    def create(self, state):
        """Write the first ledger; an existing object is never touched."""
        try:
            self.client.put_object(Bucket=self.bucket, Key=self.key, ContentType="application/json", IfNoneMatch="*",
                                   Body=json.dumps(state, indent=1, sort_keys=True).encode())
        except Exception as exc:  # noqa: BLE001
            raise BudgetError(f"s3://{self.bucket}/{self.key} was not created: {_error_code(exc) or exc}") from exc


def _error_code(exc):
    response = getattr(exc, "response", None) or {}
    return str((response.get("Error") or {}).get("Code", ""))


# ----------------------------------------------------------------------------- ledger
class Ledger:
    def __init__(self, store, cap, max_cas_attempts=20, monthly_cap=None):
        if cap is None or not _finite_nonneg(cap) or cap <= 0:
            raise BudgetConfigError("no positive spend cap configured (STEWARD_BUDGET_CAP); refusing every call")
        if monthly_cap is not None and (not _finite_nonneg(monthly_cap) or monthly_cap <= 0):
            raise BudgetConfigError("the monthly cap (STEWARD_MONTHLY_CAP_USD) is not a positive number; refusing every call")
        self.store, self.cap, self.max_cas_attempts = store, float(cap), max_cas_attempts
        self.monthly_cap = None if monthly_cap is None else float(monthly_cap)

    def _mutate(self, fn):
        for attempt in range(self.max_cas_attempts):
            try:
                with self.store.transaction() as box:
                    result = fn(box["state"])
                    box["write"] = True
                return result
            except CasConflict:
                time.sleep(min(0.05 * (2 ** attempt), 1.0))
        raise BudgetError("ledger busy: compare-and-swap did not succeed; refusing the call")

    def reserve(self, worst_case, *, model_id, run_id, purpose, attempt=1):
        if not _finite_nonneg(worst_case) or worst_case <= 0:
            raise BudgetConfigError(f"worst-case cost must be positive, got {worst_case!r}")

        def fn(state):
            spent = committed(state)
            if spent + worst_case > self.cap + 1e-12:
                raise BudgetExceeded(
                    f"reservation of {worst_case:.6f} refused: committed {spent:.6f} of cap {self.cap:.6f}")
            if self.monthly_cap is not None:
                month = committed_in_month(state, now_iso()[:7])
                if month + worst_case > self.monthly_cap + 1e-12:
                    raise BudgetExceeded(f"reservation of {worst_case:.6f} refused: committed {month:.6f} "
                                         f"of the monthly cap {self.monthly_cap:.6f}")
            entry = {"id": uuid.uuid4().hex, "status": "reserved", "reserved": float(worst_case),
                     "model_id": model_id, "run_id": run_id, "purpose": purpose, "attempt": attempt,
                     "reserved_at": now_iso()}
            state["entries"].append(entry)
            return entry["id"]

        return self._mutate(fn)

    def settle(self, reservation_id, actual, **details):
        if not _finite_nonneg(actual):
            raise LedgerCorrupt(f"actual cost must be a finite non-negative number, got {actual!r}")

        def fn(state):
            entry = _find_open(state, reservation_id)
            entry.update(status="settled", actual=round(float(actual), 8), settled_at=now_iso(), **details)
            if actual > entry["reserved"] + 1e-9:
                entry["overrun"] = True  # counted at actual; the estimator needs a fix
            return entry

        return self._mutate(fn)

    def release(self, reservation_id, reason):
        def fn(state):
            entry = _find_open(state, reservation_id)
            entry.update(status="released", released_at=now_iso(), reason=reason)
            return entry

        return self._mutate(fn)

    def status(self):
        with self.store.transaction() as box:
            return summary(box["state"], self.cap, self.monthly_cap)


def _find_open(state, reservation_id):
    for entry in state["entries"]:
        if entry["id"] == reservation_id:
            if entry["status"] != "reserved":
                raise LedgerCorrupt(f"reservation {reservation_id} is already {entry['status']}")
            return entry
    raise LedgerCorrupt(f"no reservation {reservation_id}")


# ----------------------------------------------------------------------------- prices
def load_prices(raw=None):
    """{"<model id>": {"input_per_mtok": x, "output_per_mtok": y}} from STEWARD_PRICES_JSON.
    Prices are per million tokens, in the cap's currency, taken from the provider's
    published price list for the region actually used; a person records the date.
    A key is a model ID, or a family name (kimi, gptoss, claude) for IDs that should not be
    repeated. cache_read_per_mtok and cache_write_per_mtok are optional."""
    raw = os.environ.get("STEWARD_PRICES_JSON", "") if raw is None else raw
    if not raw.strip():
        raise BudgetConfigError("no prices configured (STEWARD_PRICES_JSON); refusing every call")
    try:
        prices = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise BudgetConfigError(f"STEWARD_PRICES_JSON is not JSON: {exc}") from exc
    for model, price in prices.items():
        if not model.strip() or model.startswith("_"):
            continue
        for key in ("input_per_mtok", "output_per_mtok"):
            if not _finite_nonneg((price or {}).get(key)):
                raise BudgetConfigError(f"price {key} for {model} missing or invalid")
        for key in ("cache_read_per_mtok", "cache_write_per_mtok"):
            if key in price and not _finite_nonneg(price[key]):
                raise BudgetConfigError(f"price {key} for {model} invalid")
    return {m: p for m, p in prices.items() if m.strip() and not m.startswith("_")}


def price_for(prices, model_id, family=None):
    for name in (model_id, family):
        if name in prices:
            return prices[name]
    raise BudgetConfigError(f"no price for model {model_id}; refusing the call")


def cache_prices(price):
    """(read, write) per million tokens. Without a published price a cached token is never
    cheaper than a normal one: reading costs the input price, writing twice that."""
    return (price.get("cache_read_per_mtok", price["input_per_mtok"]),
            price.get("cache_write_per_mtok", 2 * price["input_per_mtok"]))


def upper_bound_input_tokens(texts):
    return sum(len(t.encode("utf-8")) for t in texts) + TEMPLATE_TOKEN_MARGIN


def worst_case_cost(price, input_tokens_upper, max_output_tokens):
    """Every allowed output token is used, and the input costs the most it can: a model that
    caches by itself bills input at the cache-write price."""
    dearest = max(price["input_per_mtok"], price.get("cache_write_per_mtok", 0))
    return (input_tokens_upper * dearest + max_output_tokens * price["output_per_mtok"]) / 1e6


def actual_cost(price, input_tokens, output_tokens, cache_read=0, cache_write=0):
    read, write = cache_prices(price)
    return (input_tokens * price["input_per_mtok"] + output_tokens * price["output_per_mtok"]
            + cache_read * read + cache_write * write) / 1e6


def cap_from_env(name="STEWARD_BUDGET_CAP", *, required=False):
    raw = os.environ.get(name, "").strip()
    if not raw and not required:
        return None
    try:
        value = float(raw)
    except ValueError as exc:
        raise BudgetConfigError(f"{name} must be a finite positive number") from exc
    if not math.isfinite(value) or value <= 0:
        raise BudgetConfigError(f"{name} must be a finite positive number")
    return value


def monthly_cap_from_env():
    return cap_from_env("STEWARD_MONTHLY_CAP_USD", required=os.environ.get("EVENT") == "schedule")


def store_from_args(ledger=None, s3=None):
    if s3:
        if not s3.startswith("s3://") or "/" not in s3[5:]:
            raise BudgetConfigError(f"--s3 must be s3://bucket/key, got {s3!r}")
        bucket, key = s3[5:].split("/", 1)
        import boto3  # noqa: PLC0415 - only when the S3 backend is used
        return S3Store(boto3.client("s3"), bucket, key)
    path = ledger or os.environ.get("STEWARD_LEDGER")
    if not path:
        raise BudgetConfigError("no ledger location (STEWARD_LEDGER, --ledger or --s3)")
    return FileStore(path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger")
    parser.add_argument("--s3", default=os.environ.get("STEWARD_LEDGER_S3"))
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    new = sub.add_parser("create", help="make the ledger, once; never overwrites one")
    new.add_argument("--already-spent", type=float, required=True, help="0 for a new pilot")
    manual = sub.add_parser("settle-manual", help="settle an unknown-outcome reservation from the bill")
    manual.add_argument("reservation_id")
    manual.add_argument("actual", type=float)
    manual.add_argument("--note", required=True)
    args = parser.parse_args(argv)
    try:
        store = store_from_args(args.ledger, args.s3)
        ledger = Ledger(store, cap_from_env(), monthly_cap=monthly_cap_from_env())
        if args.cmd == "create":
            create(store, args.already_spent)
        if args.cmd in ("create", "status"):
            print(json.dumps(ledger.status(), indent=1, sort_keys=True))
            return 0
        ledger.settle(args.reservation_id, args.actual, note=args.note, settled_by="manual")
        print(json.dumps(ledger.status(), indent=1, sort_keys=True))
    except BudgetError as exc:
        print(f"BUDGET REFUSED: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
