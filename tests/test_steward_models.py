"""Steward adapters, router, budgeted call path, queue and runner, with a fake
Bedrock client. No network, no model call. Amounts are abstract units."""
import contextlib
import io
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import steward_budget as sb  # noqa: E402
import steward_models as sm  # noqa: E402
import steward_queue as sq  # noqa: E402
import steward_run as sr  # noqa: E402

MODELS = {"kimi": "fixture.kimi-model", "gptoss": "fixture.gptoss-model", "claude": "fixture.claude-model"}
PRICES = {m: {"input_per_mtok": 1.0, "output_per_mtok": 4.0} for m in MODELS.values()}
SHA = "a" * 40


class ClientError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.response = {"Error": {"Code": code}}


def response(text="OK 5", inp=20, out=5, reasoning=None, rid="req-1"):
    content = []
    if reasoning:
        content.append({"reasoningContent": {"reasoningText": {"text": reasoning}}})
    content.append({"text": text})
    return {"output": {"message": {"role": "assistant", "content": content}}, "stopReason": "end_turn",
            "usage": {"inputTokens": inp, "outputTokens": out}, "metrics": {"latencyMs": 10},
            "ResponseMetadata": {"RequestId": rid}}


class FakeBedrock:
    def __init__(self, script=None):
        self.calls, self.script = [], list(script or [])

    def converse(self, **req):
        self.calls.append(req)
        item = self.script.pop(0) if self.script else response()
        if isinstance(item, Exception):
            raise item
        return item


def task(**kw):
    base = {"repo": "openAMRobot/.github", "mission": "review", "role": "review", "head_sha": SHA,
            "prompt": "p", "max_tokens": 50, "author_family": "claude"}
    base.update(kw)
    return base


class StewardModelsTest(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)
        self.out = io.StringIO()

    def tearDown(self):
        self._td.cleanup()

    def steward(self, client, cap=1.0, models=MODELS):
        store = sb.FileStore(self.tmp / "ledger.json")
        if not store.path.exists():
            sb.create(store, 0)
        lg = sb.Ledger(store, cap)
        return sm.Steward(client, lg, PRICES, self.tmp / "evidence.jsonl", models=dict(models), run_id="run1",
                          source_sha=SHA, sleep=lambda s: None)

    def evidence(self):
        return [json.loads(x) for x in (self.tmp / "evidence.jsonl").read_text().splitlines()]

    # ----------------------------------------------------------------- call path
    def test_call_settles_actual_cost_and_records_evidence_without_prompt(self):
        client = FakeBedrock([response(inp=300, out=500, rid="req-xyz")])
        st = self.steward(client)
        out = st.call("claude", "secret-free public prompt", max_tokens=600, purpose="t", head_sha=SHA)
        self.assertEqual(client.calls[0]["modelId"], MODELS["claude"])
        self.assertEqual(client.calls[0]["inferenceConfig"]["maxTokens"], 600)
        self.assertAlmostEqual(out["cost"], (300 * 1 + 500 * 4) / 1e6)
        self.assertGreaterEqual(out["reserved"], out["cost"])
        rec = self.evidence()[0]
        self.assertEqual((rec["request_id"], rec["status"], rec["head_sha"], rec["source_sha"]),
                         ("req-xyz", "ok", SHA, SHA))
        self.assertNotIn("public prompt", json.dumps(rec))
        self.assertEqual(len(rec["prompt_sha256"]), 64)
        led = st.ledger.status()
        self.assertEqual(led["open_reservations"], 0)
        self.assertAlmostEqual(led["settled_actual"], out["cost"], places=6)

    def test_gptoss_reasoning_is_not_the_answer(self):
        out = self.steward(FakeBedrock([response(text="OK 5", reasoning="2+3")])).call("gptoss", "p", max_tokens=100)
        self.assertEqual(out["text"], "OK 5")
        self.assertGreater(out["reasoning_chars"], 0)

    def test_missing_model_id_refuses_before_any_reservation(self):
        client = FakeBedrock()
        st = self.steward(client, models={"claude": MODELS["claude"]})
        with self.assertRaises(sm.ModelConfigError):
            st.call("kimi", "p", max_tokens=10)
        self.assertEqual((client.calls, st.ledger.status()["committed"]), ([], 0))

    def test_missing_price_refuses_call(self):
        client = FakeBedrock()
        st = self.steward(client)
        st.prices = {}
        with self.assertRaises(sb.BudgetConfigError):
            st.call("kimi", "p", max_tokens=10)
        self.assertEqual(client.calls, [])

    def test_budget_refusal_means_provider_is_never_called(self):
        client = FakeBedrock()
        st = self.steward(client, cap=0.0001)  # the 512-token margin alone exceeds it
        with self.assertRaises(sb.BudgetExceeded):
            st.call("claude", "p", max_tokens=1000)
        self.assertEqual(client.calls, [])

    def test_throttling_is_released_and_retried_as_a_new_reservation(self):
        st = self.steward(FakeBedrock([ClientError("ThrottlingException"), response()]))
        st.call("kimi", "p", max_tokens=10)
        recs = self.evidence()
        self.assertEqual([r["status"] for r in recs], ["error", "ok"])
        self.assertEqual((recs[0]["ledger_outcome"], recs[1]["attempt"]), ("released", 2))
        self.assertEqual((st.ledger.status()["calls_released"], st.ledger.status()["calls_settled"]), (1, 1))

    def test_unknown_outcome_keeps_worst_case_reserved(self):
        st = self.steward(FakeBedrock([ClientError("ReadTimeoutError")]))
        with self.assertRaises(ClientError):
            st.call("claude", "p", max_tokens=1000)
        led = st.ledger.status()
        self.assertEqual(led["open_reservations"], 1)
        self.assertGreater(led["committed"], 0)
        self.assertEqual(self.evidence()[0]["ledger_outcome"], "unknown-outcome-kept-at-worst-case")

    def test_an_answer_without_a_usable_token_count_stays_at_worst_case(self):
        for usage in (None, {}, {"inputTokens": 5}, {"inputTokens": 5, "outputTokens": None}, {"inputTokens": -1, "outputTokens": 2},
                      {"inputTokens": True, "outputTokens": 2}, {"inputTokens": "5", "outputTokens": 2},
                      {"inputTokens": 0, "outputTokens": 0}):
            with self.subTest(usage=usage):
                (self.tmp / "ledger.json").unlink(missing_ok=True)
                st = self.steward(FakeBedrock([dict(response(), usage=usage)]))
                out = st.call("claude", "p", max_tokens=1000)
                led = st.ledger.status()
                self.assertEqual((out["text"], out["cost_known"], led["open_reservations"]), ("OK 5", False, 1))
                self.assertAlmostEqual(led["committed"], out["reserved"], places=6)
                self.assertEqual(self.evidence()[-1]["ledger_outcome"], "no-token-count-kept-at-worst-case")

    def test_cached_tokens_are_billed(self):
        usage = {"inputTokens": 10, "outputTokens": 5, "cacheReadInputTokens": 100, "cacheWriteInputTokens": 200}
        out = self.steward(FakeBedrock([dict(response(), usage=usage)])).call("kimi", "p" * 300, max_tokens=10)
        self.assertAlmostEqual(out["cost"], (10 * 1 + 100 * 1 + 200 * 2 + 5 * 4) / 1e6)

    def test_a_ledger_that_fails_after_the_answer_does_not_lose_or_repeat_the_call(self):
        q = self.tmp / "q.jsonl"
        sq.add(q, task())
        client = FakeBedrock()
        st = self.steward(client)

        def broken(*args, **kwargs):
            raise sb.BudgetError("ledger busy")
        st.ledger.settle = broken
        with contextlib.redirect_stdout(self.out):
            sr.pilot(st, q, concurrency=1)
        self.assertEqual([json.loads(x)["state"] for x in q.read_text().splitlines()], ["done"])
        self.assertEqual((len(client.calls), st.ledger.status()["open_reservations"]), (1, 1))

    def test_no_temperature_is_sent_unless_asked(self):
        client = FakeBedrock()
        st = self.steward(client)
        for family in MODELS:
            st.call(family, "p", max_tokens=10)
        self.assertTrue(all("temperature" not in call["inferenceConfig"] for call in client.calls))
        st.call("kimi", "p", max_tokens=10, temperature=0.2)
        self.assertEqual(client.calls[-1]["inferenceConfig"]["temperature"], 0.2)
        with self.assertRaises(sm.ModelConfigError):
            st.call("claude", "p", max_tokens=10, temperature=0.0)

    def test_text_with_a_credential_is_never_sent_or_recorded(self):
        key = "AKIA" + "ABCDEFGHIJKLMNOP"
        client = FakeBedrock()
        st = self.steward(client)
        for over in ({"prompt": f"see {key}"}, {"prompt": "p", "system": key}):
            with self.assertRaises(sm.PromptRefused) as caught:
                st.call("kimi", over["prompt"], system=over.get("system", ""), max_tokens=10)
            self.assertNotIn(key, str(caught.exception))
        self.assertEqual((client.calls, st.ledger.status()["committed"]), ([], 0))

    def test_a_whole_body_is_checked_before_it_is_sent(self):
        class Client:
            def invoke_model(self, **request):
                raise AssertionError("sent")
        st = self.steward(Client())
        st.blocked = ("fixturecorp",)
        key = "AKIA" + "ABCDEFGHIJKLMNOP"
        for text in (f"see {key}", "for Fixture\nCorp", "FIXTURE_CORP"):
            body = {"messages": [{"role": "user", "content": [{"type": "text", "text": text}]}], "max_tokens": 5}
            with self.subTest(text=text), self.assertRaises(sm.PromptRefused):
                st.invoke("kimi", body)
        for limit in (None, 0, -1, "5", True):
            with self.assertRaises(sm.ModelConfigError):
                st.invoke("kimi", {"messages": [], "max_tokens": limit})
        self.assertEqual(st.ledger.status()["committed"], 0)

    def test_confidential_names_come_one_per_line_and_are_not_too_short(self):
        self.assertEqual(sm.blocked_terms({"STEWARD_BLOCKED_TERMS": " Fixture Corp \n\nOther-Name\n"}), ("fixturecorp", "othername"))
        self.assertEqual(sm.blocked_terms({}), ())
        with self.assertRaises(sm.ModelConfigError) as caught:
            sm.blocked_terms({"STEWARD_BLOCKED_TERMS": "Fixture Corp\nQ-Z"})
        self.assertNotIn("Q-Z", str(caught.exception))

    def test_the_aws_library_never_retries_by_itself(self):
        seen = {}
        boto3, config = types.ModuleType("boto3"), types.ModuleType("botocore.config")
        boto3.client = lambda name, **kwargs: seen.update(kwargs)
        config.Config = lambda **kwargs: kwargs
        modules = {"boto3": boto3, "botocore": types.ModuleType("botocore"), "botocore.config": config}
        with mock.patch.dict(sys.modules, modules), mock.patch.dict("os.environ", {"AWS_REGION": "eu-central-1"}):
            sr.bedrock_client()
        # max_attempts counts the retries after the first try; total_max_attempts counts every try.
        self.assertEqual(seen["config"]["retries"], {"total_max_attempts": 1, "mode": "standard"})

    def test_retries_are_bounded(self):
        client = FakeBedrock([ClientError("ThrottlingException")] * 5)
        st = self.steward(client)
        with self.assertRaises(ClientError):
            st.call("kimi", "p", max_tokens=10)
        self.assertEqual(len(client.calls), 3)
        self.assertEqual(st.max_attempts, 3)

    def test_a_busy_provider_gets_time_before_each_retry(self):
        # First run, interfaces#36: three ServiceUnavailableException within 11 seconds (waits of 2 and 4).
        waits = []
        st = self.steward(FakeBedrock([ClientError("ServiceUnavailableException")] * 3))
        st.sleep = waits.append
        with self.assertRaises(ClientError):
            st.call("claude", "p", max_tokens=10)
        self.assertEqual(waits, [15, 45])

    def test_the_default_wait_is_looked_up_when_it_is_used(self):
        st = self.steward(FakeBedrock([ClientError("ThrottlingException"), response()]))
        st.sleep = sm.Steward(None, None, PRICES, self.tmp / "e.jsonl", models={}).sleep
        with mock.patch("time.sleep") as sleep:
            st.call("kimi", "p", max_tokens=10)
        sleep.assert_called_once_with(15)

    # ----------------------------------------------------------------- routing
    def test_review_never_routes_to_the_author_family(self):
        self.assertEqual(sm.route("review", sm.routing({}), author_family="claude"), "gptoss")
        with self.assertRaises(sm.ModelConfigError):
            sm.route("review", sm.routing({"STEWARD_ROUTING": json.dumps({"review": "claude"})}), "claude")
        with self.assertRaises(sm.ModelConfigError):
            sm.routing({"STEWARD_ROUTING": json.dumps({"review": "unknown-family"})})

    def test_model_ids_are_not_hardcoded(self):
        source = (ROOT / "tools" / "steward_models.py").read_text() + (ROOT / "tools" / "steward_run.py").read_text()
        for fragment in ("anthropic.claude", "openai.gpt-oss", "moonshot", "eu.anthropic", "global.anthropic"):
            self.assertNotIn(fragment, source)

    def test_configured_models_reads_only_env(self):
        self.assertEqual(sm.configured_models({"STEWARD_MODEL_KIMI": " k ", "STEWARD_MODEL_CLAUDE": ""}),
                         {"kimi": "k"})

    # ----------------------------------------------------------------- queue
    def test_queue_dedupes_exact_head_and_orders_by_priority(self):
        q = self.tmp / "q.jsonl"
        self.assertTrue(sq.add(q, task(priority=5)))
        self.assertIsNone(sq.add(q, task(priority=5)))  # same repo, head, mission, role
        self.assertTrue(sq.add(q, task(head_sha="b" * 40, priority=1)))
        self.assertEqual(sq.next_tasks(q, 2)[0]["head_sha"], "b" * 40)
        with self.assertRaises(ValueError):
            sq.add(q, task(head_sha="abc1234"))  # a short SHA is not an exact head

    def test_queue_claim_and_mark(self):
        q = self.tmp / "q.jsonl"
        tid = sq.add(q, task())
        self.assertEqual(sq.next_tasks(q, 1, claim=True)[0]["id"], tid)
        self.assertEqual(sq.next_tasks(q, 1), [])
        sq.mark(q, tid, "done", "ref")
        with self.assertRaises(ValueError):
            sq.mark(q, tid, "bogus")

    # ----------------------------------------------------------------- runner
    def test_smoke_calls_each_family_once_and_passes(self):
        client = FakeBedrock()
        with contextlib.redirect_stdout(self.out):
            self.assertEqual(sr.smoke(self.steward(client)), 0)
        self.assertEqual(sorted(c["modelId"] for c in client.calls), sorted(MODELS.values()))
        self.assertEqual(self.out.getvalue().count("PASS"), 3)

    def test_smoke_fails_without_a_token_count(self):
        with contextlib.redirect_stdout(self.out):
            self.assertEqual(sr.smoke(self.steward(FakeBedrock([dict(response(), usage={})]))), 1)

    def test_smoke_fails_when_a_family_is_not_configured(self):
        client = FakeBedrock()
        with contextlib.redirect_stdout(self.out):
            self.assertEqual(sr.smoke(self.steward(client, models={"claude": MODELS["claude"]})), 1)
        self.assertEqual(len(client.calls), 1)

    def test_pilot_stops_at_budget_and_leaves_rest_queued(self):
        q = self.tmp / "q.jsonl"
        for i in range(6):
            sq.add(q, task(head_sha=f"{i:040d}", prompt="x" * 100, max_tokens=100))
        client = FakeBedrock([response(inp=600, out=100) for _ in range(10)])
        # worst case per task (100 + 512) * 1e-6 + 100 * 4e-6 = 0.001012, actual 0.001:
        # two settle (0.002 committed); a third reservation would pass the cap.
        st = self.steward(client, cap=0.0021)
        with contextlib.redirect_stdout(self.out):
            sr.pilot(st, q, concurrency=1)
        states = [json.loads(x)["state"] for x in q.read_text().splitlines()]
        self.assertEqual((states.count("done"), states.count("queued")), (2, 4))
        self.assertLessEqual(st.ledger.status()["committed"], 0.0021)
        self.assertIn("BUDGET STOP", self.out.getvalue())

    def test_an_unexpected_worker_error_is_not_swallowed(self):
        q = self.tmp / "q.jsonl"
        sq.add(q, task())
        with mock.patch.object(sq, "mark", side_effect=OSError("disk")), contextlib.redirect_stdout(self.out), \
                self.assertRaises(OSError):
            sr.pilot(self.steward(FakeBedrock()), q, concurrency=1)

    def test_pilot_review_task_routed_away_from_author(self):
        q = self.tmp / "q.jsonl"
        sq.add(q, task())
        client = FakeBedrock()
        with contextlib.redirect_stdout(self.out):
            sr.pilot(self.steward(client), q, concurrency=2)
        self.assertEqual(client.calls[0]["modelId"], MODELS["gptoss"])


if __name__ == "__main__":
    unittest.main()
