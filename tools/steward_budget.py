#!/usr/bin/env python3
"""The steward's money budget: reserve the worst case before every model call, settle the real cost after.

No money figure is kept in the repository. The caps and the price table come from repository
variables, read from the environment mapping given to Budget:
  AUTOPILOT_MONTHLY_USD   required, a number above zero: the cap for the calendar month
  AUTOPILOT_DAILY_USD     optional, a number above zero: a lower cap for one day
  AUTOPILOT_PRICES        required, JSON, US dollars per million tokens for each role:
                          {"reviewer": {"in": x, "out": y, "cache_read": z, "cache_write": w,
                           "flex_factor": f}, "verifier": {...}, "judge": {...}}
                          "in" and "out" are required. "flex_factor" is used only when the policy
                          sets service_tier flex for that role.
The variable names can be changed in harness/policy.yaml (steward.budget.monthly_usd_variable,
daily_usd_variable, prices_variable). The shares of the day by purpose come from
steward.budget.shares, for example {review: 0.60, fix: 0.25, truth: 0.10, reserve: 0.05}.

Rules:
  - Daily allowance: the smaller of AUTOPILOT_DAILY_USD (when set) and
    (monthly cap - spent this month) / days left in the month, today included.
  - reserve() prices the input at the cache-write price when one is given, else at "in", and
    the output at "out" for max_output_tokens. It refuses when the purpose's spend of today
    plus its open reservations plus this one would pass the purpose's share of the daily
    allowance, or when the month's remainder would be passed.
  - settle() replaces a reservation with the real cost from the token counts. With no usage
    (the call may have been billed, but no count came back) the reserved amount is kept as spend.
  - Missing or invalid configuration refuses every reservation and says why. This tool never
    guesses a price, a cap or a share.

It never calls a model, never reads the network and never writes a file. Standard library
plus PyYAML (through harness_lib, only when no policy is passed in).
"""
import calendar
import datetime as dt
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROLES = ("reviewer", "verifier", "judge")
MILLION = 1_000_000
EPSILON = 1e-9
DEFAULT_VARIABLES = {"monthly_usd_variable": "AUTOPILOT_MONTHLY_USD", "daily_usd_variable": "AUTOPILOT_DAILY_USD",
                     "prices_variable": "AUTOPILOT_PRICES"}
PRICE_KEYS = ("in", "out", "cache_read", "cache_write", "flex_factor")
NO_USAGE = {"input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0, "cache_write_tokens": 0}


def _number(value):
    """A finite float, or None. Booleans and empty text are not numbers."""
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(str(value).strip())
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _tokens(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


def parse_day(today):
    """A date from a date, a datetime or ISO text; None when it is none of these."""
    if isinstance(today, dt.datetime):
        return today.date()
    if isinstance(today, dt.date):
        return today
    try:
        return dt.date.fromisoformat(str(today)[:10])
    except ValueError:
        return None


def days_left_in_month(day):
    """Days from `day` to the end of its month, `day` included."""
    return calendar.monthrange(day.year, day.month)[1] - day.day + 1


def price_problems(prices):
    """Why a decoded AUTOPILOT_PRICES value cannot be used; an empty list means it can."""
    if not isinstance(prices, dict):
        return ["prices: not a JSON object"]
    problems = []
    for role in ROLES:
        entry = prices.get(role)
        if not isinstance(entry, dict):
            problems.append(f"prices: no entry for {role}")
            continue
        for key in ("in", "out"):
            number = _number(entry.get(key))
            if number is None or number <= 0:
                problems.append(f"prices: {role}.{key} must be a number above zero")
        for key in ("cache_read", "cache_write"):
            if key in entry and (_number(entry[key]) is None or _number(entry[key]) <= 0):
                problems.append(f"prices: {role}.{key} must be a number above zero when given")
        if "flex_factor" in entry:
            factor = _number(entry["flex_factor"])
            if factor is None or not 0 < factor <= 1:
                problems.append(f"prices: {role}.flex_factor must be above zero and at most 1")
    return problems


def share_problems(shares):
    """Why steward.budget.shares cannot be used; an empty list means it can."""
    if not isinstance(shares, dict) or not shares:
        return ["policy: steward.budget.shares is missing"]
    problems = [f"policy: the share of {purpose} must be above zero and at most 1"
                for purpose, share in shares.items() if _number(share) is None or not 0 < _number(share) <= 1]
    if not problems and sum(_number(share) for share in shares.values()) > 1 + EPSILON:
        problems.append("policy: steward.budget.shares add up to more than 1")
    return problems


class Budget:
    """The money state of one steward run.

    env                 mapping with the repository variables (os.environ in the workflow)
    spent_month_usd     what this calendar month has cost before this run, today's earlier
                        spend included
    spent_today_usd     what today has cost before this run: one number (counted against every
                        purpose, because its purpose is not known) or a mapping by purpose
    today               the UTC day of the run: a date, a datetime or ISO text
    policy              the loaded harness policy; read from the repository when left out
    """

    def __init__(self, env, spent_month_usd, spent_today_usd, today, policy=None):
        if policy is None:
            import harness_lib as hl
            policy = hl.load_policy()
        steward = (policy or {}).get("steward") or {}
        config = steward.get("budget") or {}
        names = {key: config.get(key) or default for key, default in DEFAULT_VARIABLES.items()}
        env = env or {}
        self.problems = []
        self.models = steward.get("models") or {}

        self.monthly = _number(env.get(names["monthly_usd_variable"]))
        if self.monthly is None or self.monthly <= 0:
            self.problems.append(f"{names['monthly_usd_variable']} must be a number above zero")
            self.monthly = 0.0
        raw_daily = str(env.get(names["daily_usd_variable"]) or "").strip()
        self.daily = _number(raw_daily) if raw_daily else None
        if raw_daily and (self.daily is None or self.daily <= 0):
            self.problems.append(f"{names['daily_usd_variable']} must be a number above zero when set")
            self.daily = None

        raw_prices = str(env.get(names["prices_variable"]) or "").strip()
        self.prices = {}
        if not raw_prices:
            self.problems.append(f"{names['prices_variable']} is not set")
        else:
            try:
                prices = json.loads(raw_prices)
            except ValueError:
                prices = None
            problems = price_problems(prices)
            self.problems += problems
            if not problems:
                self.prices = {role: {key: _number(prices[role][key]) for key in PRICE_KEYS if key in prices[role]}
                               for role in ROLES}

        shares = config.get("shares")
        problems = share_problems(shares)
        self.problems += problems
        self.shares = {} if problems else {str(purpose): _number(share) for purpose, share in shares.items()}

        self.today = parse_day(today)
        if self.today is None:
            self.problems.append("today is not a date")
        month = _number(spent_month_usd)
        if month is None or month < 0:
            self.problems.append("spent_month_usd must be a number, zero or above")
            month = 0.0
        self._month_spent = month
        self._spent = {purpose: 0.0 for purpose in self.shares}
        self._unattributed = 0.0
        earlier = spent_today_usd if isinstance(spent_today_usd, dict) else {None: spent_today_usd}
        for purpose, amount in earlier.items():
            amount = _number(amount)
            if amount is None or amount < 0:
                self.problems.append("spent_today_usd must be a number, zero or above")
            elif purpose in self._spent:
                self._spent[purpose] += amount
            else:
                self._unattributed += amount

        left = days_left_in_month(self.today) if self.today else 1
        self.allowance = max(0.0, self.monthly - self._month_spent) / left
        if self.daily is not None:
            self.allowance = min(self.allowance, self.daily)
        self._open = {}
        self._next_id = 1

    # Prices

    def _factor(self, role):
        flex = (self.models.get(role) or {}).get("service_tier") == "flex"
        return self.prices[role].get("flex_factor", 1.0) if flex else 1.0

    def worst_case(self, role, input_tokens, max_output_tokens):
        """Dollars to reserve: the input at the cache-write price when given, the output in full."""
        price = self.prices[role]
        dollars = input_tokens * price.get("cache_write", price["in"]) + max_output_tokens * price["out"]
        return dollars * self._factor(role) / MILLION

    def cost(self, role, usage):
        """Dollars for real token counts. input_tokens is the part of the input that was neither
        read from the cache nor written to it."""
        price = self.prices[role]
        count = {key: _tokens((usage or {}).get(key)) or 0 for key in NO_USAGE}
        dollars = (count["input_tokens"] * price["in"] + count["output_tokens"] * price["out"]
                   + count["cache_read_tokens"] * price.get("cache_read", price["in"])
                   + count["cache_write_tokens"] * price.get("cache_write", price["in"]))
        return dollars * self._factor(role) / MILLION

    # Reservations

    def _reserved(self, purpose=None):
        return sum(entry["usd"] for entry in self._open.values() if purpose in (None, entry["purpose"]))

    @staticmethod
    def _refuse(role, purpose, reason, usd=0.0):
        return {"ok": False, "role": role, "purpose": purpose, "usd": round(usd, 6), "reason": reason}

    def reserve(self, role, input_tokens, max_output_tokens, purpose="review"):
        """Reserve the worst-case cost of one call. Returns {"ok": True, "id", "role", "purpose",
        "usd"} or {"ok": False, "reason", ...}. A refused call must not be made."""
        if self.problems:
            return self._refuse(role, purpose, "budget configuration: " + "; ".join(self.problems))
        if role not in self.prices:
            return self._refuse(role, purpose, f"no price for role {role}")
        if purpose not in self.shares:
            return self._refuse(role, purpose, f"no share for purpose {purpose}")
        if _tokens(input_tokens) is None or _tokens(max_output_tokens) is None:
            return self._refuse(role, purpose, "token counts must be whole numbers, zero or above")
        usd = self.worst_case(role, input_tokens, max_output_tokens)
        day_left = (self.shares[purpose] * self.allowance - self._spent[purpose] - self._unattributed
                    - self._reserved(purpose))
        if usd > day_left + EPSILON:
            return self._refuse(role, purpose, f"the {purpose} share of today's allowance has "
                                               f"{max(0.0, day_left):.4f} left, this call needs {usd:.4f}", usd)
        month_left = self.monthly - self._month_spent - self._reserved()
        if usd > month_left + EPSILON:
            return self._refuse(role, purpose, f"the month has {max(0.0, month_left):.4f} left, "
                                               f"this call needs {usd:.4f}", usd)
        entry = {"ok": True, "id": self._next_id, "role": role, "purpose": purpose, "usd": usd}
        self._open[entry["id"]] = entry
        self._next_id += 1
        return dict(entry, usd=round(usd, 6))

    def settle(self, reservation, usage):
        """Replace an open reservation with the real cost and return that cost in dollars.
        usage: {"input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens"};
        None keeps the reserved amount as spend (the real cost is not known)."""
        entry = self._open.pop((reservation or {}).get("id"), None)
        if entry is None:
            raise ValueError("settle: not an open reservation")
        usd = entry["usd"] if usage is None else self.cost(entry["role"], usage)
        self._spent[entry["purpose"]] += usd
        self._month_spent += usd
        return round(usd, 6)

    def report(self):
        """Spent, reserved, allowance and remaining per purpose, for the job summary."""
        purposes = {}
        for purpose, share in self.shares.items():
            allowance = share * self.allowance
            spent, reserved = self._spent[purpose] + self._unattributed, self._reserved(purpose)
            purposes[purpose] = {"spent_usd": round(spent, 6), "reserved_usd": round(reserved, 6),
                                 "allowance_usd": round(allowance, 6),
                                 "remaining_usd": round(max(0.0, allowance - spent - reserved), 6)}
        return {"valid": not self.problems, "problems": list(self.problems),
                "today": self.today.isoformat() if self.today else None,
                "monthly_usd": round(self.monthly, 6), "spent_month_usd": round(self._month_spent, 6),
                "month_remaining_usd": round(max(0.0, self.monthly - self._month_spent - self._reserved()), 6),
                "daily_allowance_usd": round(self.allowance, 6), "purposes": purposes}
