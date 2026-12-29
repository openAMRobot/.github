"""Fail-closed budget ledger: reservation before call, atomic under concurrency,
unknown outcomes kept at worst case. Amounts are abstract units, not money."""
import contextlib
import io
import json
import multiprocessing
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import steward_budget as sb  # noqa: E402
import steward_run  # noqa: E402

PRICE = {"input_per_mtok": 1_000_000.0, "output_per_mtok": 2_000_000.0}  # 1 unit/token in, 2 out


def _reserve_one(path, results):
    lg = sb.Ledger(sb.FileStore(path), 5.0)
    try:
        lg.reserve(1.0, model_id="m", run_id="p", purpose="race")
        results.put("ok")
    except sb.BudgetExceeded:
        results.put("refused")


class FakeS3:
    """In-memory S3 with conditional PUT semantics; can force interleaving."""

    class Err(Exception):
        def __init__(self, code):
            super().__init__(code)
            self.response = {"Error": {"Code": code}}

    def __init__(self):
        self.body, self.etag, self.version = None, None, 0
        self.lock = threading.Lock()
        self.before_put = None

    def get_object(self, Bucket, Key):
        with self.lock:
            if self.body is None:
                raise self.Err("NoSuchKey")
            return {"ETag": self.etag, "Body": io.BytesIO(self.body)}

    def put_object(self, Bucket, Key, Body, ContentType, IfMatch=None, IfNoneMatch=None):
        if self.before_put:
            hook, self.before_put = self.before_put, None
            hook()
        with self.lock:
            if IfNoneMatch == "*" and self.body is not None:
                raise self.Err("PreconditionFailed")
            if IfMatch is not None and IfMatch != self.etag:
                raise self.Err("PreconditionFailed")
            self.version += 1
            self.body, self.etag = Body, f'"v{self.version}"'


class StewardBudgetTest(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)

    def tearDown(self):
        self._td.cleanup()

    def ledger(self, cap=10.0):
        store = sb.FileStore(self.tmp / "ledger.json")
        if not store.path.exists():
            sb.create(store, 0)
        return sb.Ledger(store, cap)

    @staticmethod
    def s3(s3, cap=5.0):
        if s3.body is None:
            sb.create(sb.S3Store(s3, "b", "k"), 0)
        return sb.Ledger(sb.S3Store(s3, "b", "k"), cap)

    def test_no_cap_refuses_everything(self):
        for cap in (None, 0, -1, float("nan")):
            with self.subTest(cap=cap), self.assertRaises(sb.BudgetConfigError):
                sb.Ledger(sb.FileStore(self.tmp / "l.json"), cap)

    def test_cap_from_env(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("STEWARD_BUDGET_CAP", None)
            self.assertIsNone(sb.cap_from_env())
            os.environ["STEWARD_BUDGET_CAP"] = "abc"
            with self.assertRaises(sb.BudgetConfigError):
                sb.cap_from_env()

    def test_prices_required_and_validated(self):
        for raw in ("", "{", json.dumps({"m": {"input_per_mtok": 1}}),
                    json.dumps({"m": {"input_per_mtok": -1, "output_per_mtok": 1}})):
            with self.subTest(raw=raw), self.assertRaises(sb.BudgetConfigError):
                sb.load_prices(raw)
        prices = sb.load_prices(json.dumps({"_comment": "date", "m": {"input_per_mtok": 1, "output_per_mtok": 2}}))
        self.assertEqual(list(prices), ["m"])
        with self.assertRaises(sb.BudgetConfigError):
            sb.price_for(prices, "other")

    def test_the_monthly_cap_counts_this_month_and_every_open_reservation(self):
        store = sb.FileStore(self.tmp / "month.json")
        sb.create(store, 0)
        lg = sb.Ledger(store, 100, monthly_cap=10)
        with mock.patch.object(sb, "now_iso", return_value="2026-12-31T23:00:00Z"):
            lg.settle(lg.reserve(6, model_id="m", run_id="r", purpose="t"), 6)
            lg.reserve(3, model_id="m", run_id="r", purpose="its outcome is not known")
            with self.assertRaisesRegex(sb.BudgetExceeded, "monthly cap"):
                lg.reserve(2, model_id="m", run_id="r", purpose="t")
        with mock.patch.object(sb, "now_iso", return_value="2027-01-01T00:00:00Z"):
            self.assertEqual(lg.status()["month_committed"], 3)      # the settled 6 stays in December
            with self.assertRaises(sb.BudgetExceeded):
                lg.reserve(8, model_id="m", run_id="r", purpose="t")
            lg.reserve(7, model_id="m", run_id="r", purpose="t")
        undated = {"entries": [{"id": "x", "status": "settled", "reserved": 4, "actual": 4}]}
        self.assertEqual(sb.committed_in_month(undated, "2027-01"), 4)

    def test_the_total_cap_still_holds_next_to_the_monthly_one(self):
        store = sb.FileStore(self.tmp / "both.json")
        sb.create(store, 9)
        with self.assertRaisesRegex(sb.BudgetExceeded, "of cap"):
            sb.Ledger(store, 10, monthly_cap=50).reserve(2, model_id="m", run_id="r", purpose="t")
        for cap in (0, -1, float("nan")):
            with self.assertRaises(sb.BudgetConfigError):
                sb.Ledger(store, 10, monthly_cap=cap)

    def test_a_model_call_gets_the_monthly_cap_of_the_environment(self):
        sb.create(sb.FileStore(self.tmp / "env.json"), 0)
        env = {"STEWARD_LEDGER": str(self.tmp / "env.json"), "STEWARD_LEDGER_S3": "", "STEWARD_BUDGET_CAP": "75",
               "STEWARD_MONTHLY_CAP_USD": "50",
               "STEWARD_PRICES_JSON": json.dumps({"m": {"input_per_mtok": 1, "output_per_mtok": 2}})}
        with mock.patch.dict(os.environ, env):
            self.assertEqual(steward_run.build(self.tmp / "e.jsonl", client=object()).ledger.monthly_cap, 50)

    def test_reservation_refused_when_worst_case_would_exceed_cap(self):
        lg = self.ledger(cap=10)
        lg.reserve(6, model_id="m", run_id="r", purpose="t")
        with self.assertRaises(sb.BudgetExceeded):
            lg.reserve(5, model_id="m", run_id="r", purpose="t")
        lg.reserve(4, model_id="m", run_id="r", purpose="t")  # exactly at the cap is allowed
        with self.assertRaises(sb.BudgetExceeded):
            lg.reserve(0.0001, model_id="m", run_id="r", purpose="t")

    def test_settle_frees_the_unused_part_of_the_reservation(self):
        lg = self.ledger(cap=10)
        rid = lg.reserve(8, model_id="m", run_id="r", purpose="t")
        with self.assertRaises(sb.BudgetExceeded):
            lg.reserve(3, model_id="m", run_id="r", purpose="t")
        lg.settle(rid, 1.5, request_id="req")
        lg.reserve(3, model_id="m", run_id="r", purpose="t")
        st = lg.status()
        self.assertEqual((st["settled_actual"], st["committed"], st["open_reservations"]), (1.5, 4.5, 1))

    def test_unknown_outcome_stays_at_worst_case_across_processes(self):
        self.ledger(cap=10).reserve(7, model_id="m", run_id="r", purpose="t")  # never settled: "crash"
        reopened = self.ledger(cap=10)
        with self.assertRaises(sb.BudgetExceeded):
            reopened.reserve(4, model_id="m", run_id="r2", purpose="t")
        self.assertEqual(reopened.status()["open_reserved"], 7)

    def test_double_settle_and_unknown_id_rejected(self):
        lg = self.ledger()
        rid = lg.reserve(1, model_id="m", run_id="r", purpose="t")
        lg.settle(rid, 0.5)
        with self.assertRaises(sb.LedgerCorrupt):
            lg.settle(rid, 0.5)
        with self.assertRaises(sb.LedgerCorrupt):
            lg.release("nope", "x")

    def test_overrun_is_recorded_and_counted_at_actual(self):
        lg = self.ledger(cap=10)
        rid = lg.reserve(1, model_id="m", run_id="r", purpose="t")
        self.assertTrue(lg.settle(rid, 2)["overrun"])
        self.assertEqual(lg.status()["committed"], 2)

    def test_corrupt_ledger_fails_closed(self):
        cases = ["{not json", json.dumps({"version": 99, "entries": []}),
                 json.dumps({"version": 1, "entries": [{"id": "a", "status": "x", "reserved": 1}]}),
                 json.dumps({"version": 1, "entries": [{"id": "a", "status": "reserved", "reserved": -1}]}),
                 json.dumps({"version": 1, "entries": [{"id": "a", "status": "settled", "reserved": 1}]})]
        for content in cases:
            with self.subTest(content=content):
                (self.tmp / "ledger.json").write_text(content)
                with self.assertRaises(sb.LedgerCorrupt):
                    self.ledger().reserve(1, model_id="m", run_id="r", purpose="t")

    def test_worst_case_bounds_actual_cost(self):
        prompt = "Explain the stale draft rule. " * 50
        upper = sb.upper_bound_input_tokens([prompt])
        self.assertGreaterEqual(upper, len(prompt.encode()))
        self.assertGreaterEqual(sb.worst_case_cost(PRICE, upper, 100), sb.actual_cost(PRICE, len(prompt) // 4, 100))

    def test_concurrent_processes_never_exceed_cap(self):
        path = self.tmp / "ledger.json"
        sb.create(sb.FileStore(path), 0)
        ctx = multiprocessing.get_context("fork")
        results = ctx.Queue()
        procs = [ctx.Process(target=_reserve_one, args=(path, results)) for _ in range(12)]
        for p in procs:
            p.start()
        for p in procs:
            p.join(30)
        outcomes = [results.get(timeout=5) for _ in procs]
        self.assertEqual((outcomes.count("ok"), outcomes.count("refused")), (5, 7))
        self.assertEqual(sb.Ledger(sb.FileStore(path), 5.0).status()["committed"], 5.0)

    def test_s3_compare_and_swap_retries_and_cannot_double_spend(self):
        s3 = FakeS3()
        a, b = self.s3(s3), self.s3(s3)
        a.reserve(3, model_id="m", run_id="a", purpose="t")
        # b reads (committed 3); before b writes, a reserves 2 more. b's If-Match must
        # fail, b re-reads (committed 5) and refuses.
        s3.before_put = lambda: a.reserve(2, model_id="m", run_id="a", purpose="t")
        with self.assertRaises(sb.BudgetExceeded):
            b.reserve(1, model_id="m", run_id="b", purpose="t")
        self.assertEqual(a.status()["committed"], 5)

    def test_s3_create_uses_if_none_match(self):
        s3 = FakeS3()

        def racer():
            s3.body, s3.etag = json.dumps(sb.empty_ledger()).encode(), '"x"'
        s3.before_put = racer
        with self.assertRaises(sb.BudgetError):             # somebody else created it first: theirs stays
            sb.create(sb.S3Store(s3, "b", "k"), 3)
        self.assertEqual(self.s3(s3).status()["committed"], 0)

    # ------------------------------------------------------------ a lost ledger is not a new budget
    def test_a_missing_ledger_refuses_every_call(self):
        for store in (sb.FileStore(self.tmp / "none.json"), sb.S3Store(FakeS3(), "b", "k")):
            lg = sb.Ledger(store, 5.0)
            for use in (lambda: lg.reserve(1, model_id="m", run_id="r", purpose="t"), lg.status):
                with self.subTest(store=type(store).__name__), self.assertRaises(sb.LedgerMissing):
                    use()

    def test_a_ledger_lost_after_spending_does_not_start_again_from_zero(self):
        lg = self.ledger(cap=10)
        lg.reserve(9, model_id="m", run_id="r", purpose="t")
        (self.tmp / "ledger.json").unlink()
        with self.assertRaises(sb.LedgerMissing):
            lg.reserve(9, model_id="m", run_id="r", purpose="t")
        sb.create(sb.FileStore(self.tmp / "ledger.json"), 9)          # a person states what was spent
        with self.assertRaises(sb.BudgetExceeded):
            lg.reserve(2, model_id="m", run_id="r", purpose="t")
        self.assertEqual(lg.status()["committed"], 9)

    def test_create_never_overwrites_and_needs_a_valid_amount(self):
        self.ledger().reserve(4, model_id="m", run_id="r", purpose="t")
        with self.assertRaises(sb.BudgetError):
            sb.create(sb.FileStore(self.tmp / "ledger.json"), 0)
        self.assertEqual(self.ledger().status()["committed"], 4)
        for amount in (None, -1, float("nan")):
            with self.assertRaises(sb.BudgetConfigError):
                sb.create(sb.FileStore(self.tmp / "new.json"), amount)

    def test_the_first_run_limit_and_the_pilot_limit_share_one_ledger(self):
        self.ledger(cap=3).reserve(3, model_id="m", run_id="first", purpose="t")
        with self.assertRaises(sb.BudgetExceeded):
            self.ledger(cap=3).reserve(0.1, model_id="m", run_id="first", purpose="t")
        pilot = self.ledger(cap=10)
        pilot.reserve(7, model_id="m", run_id="pilot", purpose="t")        # 3 + 7: the first run counts
        with self.assertRaises(sb.BudgetExceeded):
            pilot.reserve(0.1, model_id="m", run_id="pilot", purpose="t")

    # ------------------------------------------------------------ prices
    def test_cached_tokens_are_never_free(self):
        price = {"input_per_mtok": 2.0, "output_per_mtok": 8.0}
        self.assertAlmostEqual(sb.actual_cost(price, 1e6, 0, cache_read=1e6, cache_write=1e6), 2 + 2 + 4)
        priced = dict(price, cache_read_per_mtok=0.2, cache_write_per_mtok=2.5)
        self.assertAlmostEqual(sb.actual_cost(priced, 1e6, 0, cache_read=1e6, cache_write=1e6), 2 + 0.2 + 2.5)
        self.assertAlmostEqual(sb.worst_case_cost(priced, 1e6, 0), 2.5)     # all of it may be written to a cache
        with self.assertRaises(sb.BudgetConfigError):
            sb.load_prices(json.dumps({"m": dict(price, cache_read_per_mtok=-1)}))

    def test_a_price_can_be_named_by_model_family(self):
        prices = {"kimi": PRICE, "exact-id": {"input_per_mtok": 5, "output_per_mtok": 5}}
        self.assertIs(sb.price_for(prices, "some-profile", "kimi"), PRICE)
        self.assertEqual(sb.price_for(prices, "exact-id", "kimi")["input_per_mtok"], 5)
        with self.assertRaises(sb.BudgetConfigError):
            sb.price_for(prices, "some-profile", "claude")

    def test_s3_unreadable_ledger_fails_closed(self):
        class Broken(FakeS3):
            def get_object(self, Bucket, Key):
                raise self.Err("AccessDenied")
        with self.assertRaises(sb.BudgetError):
            sb.Ledger(sb.S3Store(Broken(), "b", "k"), 5.0).reserve(1, model_id="m", run_id="r", purpose="t")

    def test_cli_status_and_refusal(self):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            os.environ.pop("STEWARD_BUDGET_CAP", None)
            self.assertEqual(sb.main(["--ledger", str(self.tmp / "l.json"), "status"]), 2)
            os.environ["STEWARD_BUDGET_CAP"] = "3"
            self.assertEqual(sb.main(["--ledger", str(self.tmp / "l.json"), "status"]), 2)     # not created yet
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sb.main(["--ledger", str(self.tmp / "l.json"), "create", "--already-spent", "1"]), 0)
            self.assertEqual(sb.main(["--ledger", str(self.tmp / "l.json"), "status"]), 0)
        self.assertEqual(json.loads(out.getvalue())["headroom"], 2)


if __name__ == "__main__":
    unittest.main()
