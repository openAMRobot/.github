"""Tests for tools/steward_budget.py: the worst case of every model call is reserved before the
call and replaced by the real cost after it, inside a monthly cap, a daily allowance and a share
per purpose. A missing or invalid cap, price table or share refuses every call.

No money figure lives in the repository: the caps and prices below are synthetic test numbers
built in memory, not the price of any model."""
import copy
import datetime as dt
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import harness_lib as hl  # noqa: E402
import steward_budget as sb  # noqa: E402

COMMITTED = hl.load_policy(ROOT)
SHARES = {"review": 0.60, "fix": 0.25, "truth": 0.10, "reserve": 0.05}
PRICES = {"reviewer": {"in": 2.0, "out": 10.0, "cache_read": 0.2, "cache_write": 2.5},
          "verifier": {"in": 1.0, "out": 4.0},
          "judge": {"in": 4.0, "out": 20.0, "cache_read": 0.4, "cache_write": 5.0}}
FIRST, LAST = dt.date(2026, 12, 1), dt.date(2026, 12, 31)


def policy(shares=SHARES, **budget_keys):
    """The committed policy plus the keys the budget needs that are not committed yet:
    steward.budget.shares and steward.budget.monthly_usd_variable."""
    data = copy.deepcopy(COMMITTED)
    for entry in data["steward"]["models"].values():      # the tests set the service tier themselves
        if isinstance(entry, dict):
            entry.pop("service_tier", None)
    data["steward"]["budget"]["monthly_usd_variable"] = "AUTOPILOT_MONTHLY_USD"
    data["steward"]["budget"].update(budget_keys)
    if shares is None:
        data["steward"]["budget"].pop("shares", None)
    else:
        data["steward"]["budget"]["shares"] = dict(shares)
    return data


def env(monthly="310", daily=None, prices=PRICES):
    values = {"AUTOPILOT_MONTHLY_USD": monthly, "AUTOPILOT_DAILY_USD": daily,
              "AUTOPILOT_PRICES": prices if isinstance(prices, str) or prices is None else json.dumps(prices)}
    return {key: value for key, value in values.items() if value is not None}


def budget(monthly="310", daily=None, prices=PRICES, spent_month=0, spent_today=0, today=FIRST, policy_=None):
    return sb.Budget(env(monthly, daily, prices), spent_month, spent_today, today, policy_ or policy())


class Configuration(unittest.TestCase):
    def assertRefusesEverything(self, b, fragment):
        for role in sb.ROLES:
            for purpose in SHARES:
                reservation = b.reserve(role, 1, 1, purpose)
                self.assertFalse(reservation["ok"], (role, purpose))
                self.assertIn("budget configuration", reservation["reason"])
                self.assertIn(fragment, reservation["reason"])
        self.assertFalse(b.report()["valid"])

    def test_missing_or_invalid_monthly_cap_refuses_everything(self):
        self.assertRefusesEverything(budget(monthly=None), "AUTOPILOT_MONTHLY_USD")
        for bad in ("", "0", "-5", "abc", "nan", "inf", True):
            with self.subTest(monthly=bad):
                self.assertRefusesEverything(budget(monthly=bad), "AUTOPILOT_MONTHLY_USD must be a number above zero")

    def test_missing_or_invalid_prices_refuse_everything(self):
        self.assertRefusesEverything(budget(prices=None), "AUTOPILOT_PRICES is not set")
        self.assertRefusesEverything(budget(prices=""), "AUTOPILOT_PRICES is not set")
        self.assertRefusesEverything(budget(prices="{not json"), "prices: not a JSON object")
        self.assertRefusesEverything(budget(prices="[1, 2]"), "prices: not a JSON object")
        no_judge = {role: PRICES[role] for role in ("reviewer", "verifier")}
        self.assertRefusesEverything(budget(prices=no_judge), "no entry for judge")
        for key, bad in (("in", 0), ("out", -1), ("in", "cheap"), ("out", None), ("in", True),
                         ("cache_read", 0), ("cache_write", "x"), ("flex_factor", 1.5), ("flex_factor", 0)):
            with self.subTest(key=key, bad=bad):
                prices = copy.deepcopy(PRICES)
                prices["reviewer"][key] = bad
                self.assertRefusesEverything(budget(prices=prices), f"reviewer.{key}")
        missing = copy.deepcopy(PRICES)
        del missing["verifier"]["out"]
        self.assertRefusesEverything(budget(prices=missing), "verifier.out")

    def test_missing_or_invalid_shares_daily_cap_day_and_spend_refuse_everything(self):
        self.assertRefusesEverything(budget(policy_=policy(shares=None)), "steward.budget.shares is missing")
        self.assertRefusesEverything(budget(policy_=policy(shares={"review": 0.8, "fix": 0.3})), "more than 1")
        self.assertRefusesEverything(budget(policy_=policy(shares={"review": 0})), "share of review")
        self.assertRefusesEverything(budget(daily="soon"), "AUTOPILOT_DAILY_USD must be a number above zero")
        self.assertRefusesEverything(budget(daily="0"), "AUTOPILOT_DAILY_USD")
        self.assertRefusesEverything(budget(today="tomorrow"), "today is not a date")
        self.assertRefusesEverything(budget(spent_month=-1), "spent_month_usd")
        self.assertRefusesEverything(budget(spent_today="much"), "spent_today_usd")

    def test_valid_configuration_reserves_and_an_unset_daily_cap_is_fine(self):
        for daily in (None, "", "  "):
            b = budget(daily=daily)
            self.assertEqual(b.problems, [])
            self.assertTrue(b.reserve("reviewer", 1000, 100)["ok"])
            self.assertTrue(b.report()["valid"])

    def test_variable_names_come_from_the_policy(self):
        renamed = policy(monthly_usd_variable="STEWARD_MONTH", prices_variable="STEWARD_PRICES")
        values = {"STEWARD_MONTH": "310", "STEWARD_PRICES": json.dumps(PRICES)}
        self.assertTrue(sb.Budget(values, 0, 0, FIRST, renamed).reserve("judge", 1000, 100)["ok"])
        self.assertFalse(sb.Budget(env(), 0, 0, FIRST, renamed).reserve("judge", 1000, 100)["ok"])

    def test_without_a_policy_argument_the_committed_policy_is_read(self):
        b = sb.Budget(env(), 0, 0, FIRST)
        self.assertEqual(b.problems, sb.share_problems(COMMITTED["steward"]["budget"].get("shares")))
        self.assertEqual(COMMITTED["steward"]["budget"]["on_missing_or_invalid"], "no-model-call")


class DailyAllowance(unittest.TestCase):
    def test_first_day_of_a_month_divides_the_cap_by_every_day(self):
        self.assertAlmostEqual(budget(monthly="310", today=FIRST).allowance, 10.0)                 # 31 days
        self.assertAlmostEqual(budget(monthly="280", today=dt.date(2027, 2, 1)).allowance, 10.0)   # 28 days
        self.assertAlmostEqual(budget(monthly="290", today=dt.date(2028, 2, 1)).allowance, 10.0)   # leap year
        self.assertEqual(sb.days_left_in_month(FIRST), 31)

    def test_last_day_of_a_month_may_use_the_whole_remainder(self):
        self.assertEqual(sb.days_left_in_month(LAST), 1)
        self.assertAlmostEqual(budget(monthly="310", spent_month=250, today=LAST).allowance, 60.0)
        self.assertAlmostEqual(budget(monthly="310", spent_month=250, today=dt.date(2026, 12, 30)).allowance, 30.0)
        self.assertAlmostEqual(budget(monthly="310", spent_month=310, today=LAST).allowance, 0.0)
        spent_up = budget(monthly="310", spent_month=400, today=LAST)
        self.assertEqual(spent_up.allowance, 0.0)
        self.assertFalse(spent_up.reserve("verifier", 1, 1)["ok"])

    def test_mid_month_uses_the_remainder_and_the_days_left_today_included(self):
        self.assertAlmostEqual(budget(monthly="310", spent_month=90, today=dt.date(2026, 12, 10)).allowance, 10.0)
        self.assertAlmostEqual(budget(monthly="310", spent_month=90, today="2026-12-10").allowance, 10.0)
        now = dt.datetime(2026, 12, 10, 18, 7, tzinfo=dt.timezone.utc)
        self.assertAlmostEqual(budget(monthly="310", spent_month=90, today=now).allowance, 10.0)

    def test_the_smaller_of_the_daily_cap_and_the_monthly_share_wins(self):
        self.assertAlmostEqual(budget(monthly="310", daily="4").allowance, 4.0)
        self.assertAlmostEqual(budget(monthly="310", daily="50").allowance, 10.0)
        self.assertAlmostEqual(budget(monthly="310", daily="50", spent_month=250, today=LAST).allowance, 50.0)


class Reservations(unittest.TestCase):
    def test_worst_case_price_input_at_the_cache_write_price_output_in_full(self):
        b = budget()
        self.assertAlmostEqual(b.reserve("reviewer", 100_000, 8_000)["usd"], 0.25 + 0.08)    # cache_write given
        self.assertAlmostEqual(b.reserve("verifier", 100_000, 8_000)["usd"], 0.10 + 0.032)   # no cache price: "in"
        self.assertAlmostEqual(b.reserve("judge", 100_000, 16_000)["usd"], 0.50 + 0.32)

    def test_purpose_shares_split_the_daily_allowance(self):
        b = budget()                                         # allowance 10: review 6, fix 2.5, truth 1, reserve 0.5
        report = b.report()["purposes"]
        self.assertEqual({purpose: entry["allowance_usd"] for purpose, entry in report.items()},
                         {"review": 6.0, "fix": 2.5, "truth": 1.0, "reserve": 0.5})
        first = b.reserve("judge", 1_000_000, 16_000)        # 5.32 of the review share
        self.assertTrue(first["ok"])
        second = b.reserve("judge", 1_000_000, 16_000)
        self.assertFalse(second["ok"])
        self.assertIn("review share", second["reason"])
        self.assertTrue(b.reserve("verifier", 1_000_000, 8_000, purpose="fix")["ok"])     # 1.032 of 2.5
        self.assertFalse(b.reserve("verifier", 2_000_000, 8_000, purpose="fix")["ok"])
        self.assertFalse(b.reserve("verifier", 600_000, 0, purpose="reserve")["ok"])      # 0.6 against 0.5
        self.assertTrue(b.reserve("verifier", 400_000, 0, purpose="reserve")["ok"])
        unknown = b.reserve("verifier", 1, 1, purpose="party")
        self.assertEqual((unknown["ok"], unknown["reason"]), (False, "no share for purpose party"))
        self.assertFalse(b.reserve("editor", 1, 1)["ok"])
        self.assertFalse(b.reserve("verifier", -1, 1)["ok"])
        self.assertFalse(b.reserve("verifier", 1.5, 1)["ok"])

    def test_a_reservation_that_fits_exactly_is_allowed_and_one_token_more_is_not(self):
        b = budget(monthly="31")                             # allowance 1, truth share 0.1
        self.assertTrue(b.reserve("verifier", 100_000, 0, purpose="truth")["ok"])
        b = budget(monthly="31")
        self.assertFalse(b.reserve("verifier", 100_001, 0, purpose="truth")["ok"])

    def test_open_reservations_count_until_they_are_settled(self):
        b = budget(monthly="31")                             # review share 0.6
        one = b.reserve("verifier", 250_000, 0)
        two = b.reserve("verifier", 250_000, 0)
        self.assertTrue(one["ok"] and two["ok"])
        self.assertFalse(b.reserve("verifier", 250_000, 0)["ok"])
        self.assertEqual(b.report()["purposes"]["review"]["reserved_usd"], 0.5)
        b.settle(one, {"input_tokens": 10_000, "output_tokens": 0})
        self.assertTrue(b.reserve("verifier", 250_000, 0)["ok"])

    def test_earlier_spend_of_today_counts_against_every_purpose_unless_it_names_one(self):
        unknown_purpose = budget(monthly="3100", daily="10", spent_month=0.8, spent_today=0.8)
        self.assertTrue(unknown_purpose.reserve("verifier", 100_000, 0, purpose="truth")["ok"])
        self.assertFalse(unknown_purpose.reserve("verifier", 250_000, 0, purpose="truth")["ok"])   # 0.8 of 1.0 is gone
        named = budget(monthly="3100", daily="10", spent_month=0.8, spent_today={"review": 0.8})
        self.assertTrue(named.reserve("verifier", 950_000, 0, purpose="truth")["ok"])
        self.assertEqual(named.report()["purposes"]["review"]["spent_usd"], 0.8)
        self.assertEqual(named.report()["purposes"]["truth"]["spent_usd"], 0.0)

    def test_the_month_remainder_is_a_second_limit(self):
        b = budget(monthly="310", spent_month=300, today=LAST)        # allowance 10 on the last day
        small = b.reserve("reviewer", 1_000, 100)
        b.settle(small, {"input_tokens": 0, "output_tokens": 1_000_000})   # the call cost far more than reserved
        refused = b.reserve("verifier", 100_000, 0, purpose="fix")         # the fix share itself is untouched
        self.assertFalse(refused["ok"])
        self.assertIn("the month has", refused["reason"])
        self.assertEqual(b.report()["month_remaining_usd"], 0.0)

    def test_flex_factor_applies_only_when_the_policy_sets_the_flex_tier_for_the_role(self):
        prices = copy.deepcopy(PRICES)
        prices["reviewer"]["flex_factor"] = 0.5
        flex = policy()
        flex["steward"]["models"]["reviewer"]["service_tier"] = "flex"
        self.assertAlmostEqual(budget(prices=prices, policy_=flex).reserve("reviewer", 100_000, 8_000)["usd"], 0.165)
        self.assertAlmostEqual(budget(prices=prices).reserve("reviewer", 100_000, 8_000)["usd"], 0.33)
        self.assertAlmostEqual(budget(policy_=flex).reserve("reviewer", 100_000, 8_000)["usd"], 0.33)   # no factor given
        b = budget(prices=prices, policy_=flex)
        self.assertAlmostEqual(b.settle(b.reserve("reviewer", 100_000, 8_000),
                                        {"input_tokens": 100_000, "output_tokens": 0}), 0.1)


class Settlement(unittest.TestCase):
    def test_settlement_replaces_the_reservation_with_the_real_cost_and_lowers_the_spend(self):
        b = budget()
        reservation = b.reserve("reviewer", 100_000, 8_000)
        before = b.report()["purposes"]["review"]
        self.assertEqual((before["spent_usd"], before["reserved_usd"], before["remaining_usd"]), (0.0, 0.33, 5.67))
        cost = b.settle(reservation, {"input_tokens": 20_000, "output_tokens": 1_000, "cache_read_tokens": 80_000,
                                      "cache_write_tokens": 0})
        self.assertAlmostEqual(cost, 0.04 + 0.01 + 0.016)            # cache read tokens at the cache_read price
        self.assertLess(cost, reservation["usd"])
        after = b.report()
        self.assertEqual(after["purposes"]["review"], {"spent_usd": 0.066, "reserved_usd": 0.0,
                                                       "allowance_usd": 6.0, "remaining_usd": 5.934})
        self.assertEqual(after["spent_month_usd"], 0.066)
        self.assertEqual(after["month_remaining_usd"], 309.934)

    def test_cache_write_tokens_and_roles_without_cache_prices(self):
        b = budget()
        self.assertAlmostEqual(b.settle(b.reserve("reviewer", 100_000, 0), {"cache_write_tokens": 100_000}), 0.25)
        self.assertAlmostEqual(b.settle(b.reserve("verifier", 100_000, 0),
                                        {"cache_read_tokens": 50_000, "cache_write_tokens": 50_000}), 0.1)
        self.assertEqual(b.settle(b.reserve("judge", 100_000, 16_000), sb.NO_USAGE), 0.0)

    def test_unknown_real_cost_keeps_the_reserved_amount_as_spend(self):
        b = budget()
        reservation = b.reserve("judge", 100_000, 16_000)
        self.assertEqual(b.settle(reservation, None), reservation["usd"])
        self.assertEqual(b.report()["purposes"]["review"]["spent_usd"], reservation["usd"])

    def test_a_reservation_is_settled_once(self):
        b = budget()
        reservation = b.reserve("verifier", 1_000, 100)
        b.settle(reservation, sb.NO_USAGE)
        with self.assertRaises(ValueError):
            b.settle(reservation, sb.NO_USAGE)
        with self.assertRaises(ValueError):
            b.settle(b.reserve("verifier", 1, 1, purpose="party"), sb.NO_USAGE)      # a refusal is not a reservation

    def test_report_lists_spent_reserved_allowance_and_remaining_per_purpose(self):
        b = budget()
        b.reserve("verifier", 1_000_000, 0, purpose="fix")
        report = b.report()
        self.assertEqual(set(report["purposes"]), set(SHARES))
        for entry in report["purposes"].values():
            self.assertEqual(set(entry), {"spent_usd", "reserved_usd", "allowance_usd", "remaining_usd"})
        self.assertEqual(report["purposes"]["fix"], {"spent_usd": 0.0, "reserved_usd": 1.0, "allowance_usd": 2.5,
                                                     "remaining_usd": 1.5})
        self.assertEqual((report["today"], report["monthly_usd"], report["daily_allowance_usd"]),
                         ("2026-12-01", 310.0, 10.0))


class NoMoneyInTheRepository(unittest.TestCase):
    def test_new_steward_files_hold_no_money_figure(self):
        files = [ROOT / "tools" / "steward_budget.py", ROOT / "tools" / "steward_models.py",
                 *sorted((ROOT / "harness" / "steward").rglob("*.*")),
                 *sorted((ROOT / "tests" / "fixtures" / "steward_models").glob("*.json"))]
        self.assertGreaterEqual(len(files), 15)
        for path in files:
            with self.subTest(file=path.name):
                text = path.read_text(encoding="utf-8")
                self.assertIsNone(re.search(r"(\$|USD|EUR|€)\s?\d|\d\s?(USD|EUR|€)", text))


if __name__ == "__main__":
    unittest.main()
