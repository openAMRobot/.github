"""Tests for tools/steward_models.py: the three model calls on Amazon Bedrock (reviewer, verifier,
judge) on one frozen snapshot. Nothing is called for real: the transport is a scripted fake and
the answers come from tests/fixtures/steward_models/. The tests pin the request bodies (model IDs
from the committed policy, effort, schemas, cache checkpoints), the verifier's evidence pack and
its cut, and every way a cycle can end: ok, invalid, refusal, budget, paused.

The snapshot fixture has no `corpus`; snapshot() sets it to steward_models.snapshot_text(), the
text the models read, which is how a snapshot builder makes exact quotes pass the validator."""
import copy
import datetime as dt
import json
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import harness_lib as hl  # noqa: E402
import steward_budget as sb  # noqa: E402
import steward_models as sm  # noqa: E402
import steward_verdict as sv  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "steward_models"
NOW = dt.datetime(2026, 12, 10, 18, 7, tzinfo=dt.timezone.utc)
COMMITTED = hl.load_policy(ROOT)
IDS = {"reviewer": "global.moonshotai.kimi-k3", "verifier": "openai.gpt-oss-120b-1:0",
       "judge": "global.anthropic.claude-fable-5-2"}
ROLE_OF = {model_id: role for role, model_id in IDS.items()}
SHARES = {"review": 0.60, "fix": 0.25, "truth": 0.10, "reserve": 0.05}
# Synthetic prices per million tokens, built in memory. Not the price of any model.
PRICES = {"reviewer": {"in": 2.0, "out": 10.0, "cache_read": 0.2, "cache_write": 2.5},
          "verifier": {"in": 1.0, "out": 4.0},
          "judge": {"in": 4.0, "out": 20.0, "cache_read": 0.4, "cache_write": 5.0}}
RECEIPT_KEYS = {"role", "model_id", "input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens",
                "usd", "attempt", "outcome"}


def fixture(name):
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


REVIEW, VERIFICATION, VERDICT = fixture("review"), fixture("verification"), fixture("verdict")


def policy(**models):
    """The committed policy plus the keys that are not committed yet (steward.budget.shares and
    steward.budget.monthly_usd_variable). A keyword changes one role's model entry, for example
    policy(judge={"effort_field": "output_config.effort"})."""
    data = copy.deepcopy(COMMITTED)
    for entry in data["steward"]["models"].values():      # the tests set the service tier themselves
        if isinstance(entry, dict):
            entry.pop("service_tier", None)
    data["steward"]["budget"]["shares"] = dict(SHARES)
    data["steward"]["budget"]["monthly_usd_variable"] = "AUTOPILOT_MONTHLY_USD"
    for role, changes in models.items():
        data["steward"]["models"][role].update(changes)
    return data


def snapshot(**changes):
    data = fixture("snapshot")
    data.update(changes)
    data["corpus"] = sm.snapshot_text(data)
    return data


def openai(answer):
    response = fixture("response_openai")
    response["choices"][0]["message"]["content"] = answer if isinstance(answer, str) else json.dumps(answer)
    return response


def anthropic(answer):
    response = fixture("response_anthropic")
    response["content"][-1]["text"] = answer if isinstance(answer, str) else json.dumps(answer)
    return response


class ThrottlingException(Exception):
    pass


class ReadTimeoutError(Exception):
    pass


class ClientError(Exception):
    """Shaped like the AWS SDK's client error: the error code is in .response."""

    def __init__(self, code):
        super().__init__(f"An error occurred ({code}): PROVIDER-MESSAGE-TEXT")
        self.response = {"Error": {"Code": code, "Message": "PROVIDER-MESSAGE-TEXT"}}


class Bedrock:
    """Scripted transport. Per role the steps in order: an exception is raised, a dict is returned."""

    def __init__(self, **script):
        self.script = {IDS[role]: list(steps) for role, steps in script.items()}
        self.sent = []

    def __call__(self, model_id, body):
        self.sent.append((model_id, copy.deepcopy(body)))
        step = self.script[model_id].pop(0)
        if isinstance(step, BaseException):
            raise step
        return step

    def roles(self):
        return [ROLE_OF[model_id] for model_id, _ in self.sent]

    def bodies(self, role):
        return [body for model_id, body in self.sent if model_id == IDS[role]]


def good(**override):
    script = {"reviewer": [openai(REVIEW)], "verifier": [openai(VERIFICATION)], "judge": [anthropic(VERDICT)]}
    script.update(override)
    return Bedrock(**script)


class Ledger(sb.Budget):
    """A real budget with room for a cycle. It records every reservation asked for and can refuse
    from the nth one on."""

    def __init__(self, refuse_from=None):
        values = {"AUTOPILOT_MONTHLY_USD": "3100", "AUTOPILOT_PRICES": json.dumps(PRICES)}
        super().__init__(values, 0, 0, NOW.date(), policy())
        self.asked, self.refuse_from = [], refuse_from

    def reserve(self, role, input_tokens, max_output_tokens, purpose="review"):
        if self.refuse_from is not None and len(self.asked) + 1 >= self.refuse_from:
            reservation = {"ok": False, "reason": "refused by the test"}
        else:
            reservation = super().reserve(role, input_tokens, max_output_tokens, purpose)
        self.asked.append({"role": role, "input_tokens": input_tokens, "max_output_tokens": max_output_tokens,
                           "purpose": purpose, "ok": reservation["ok"], "usd": reservation.get("usd")})
        return reservation

    def roles(self):
        return [entry["role"] for entry in self.asked]


def run(transport, budget=None, snap=None, policy_=None, role_card=""):
    sleeps = []
    budget = budget if budget is not None else Ledger()
    result = sm.run_cycle(snap or snapshot(), policy_ or policy(), budget, transport, role_card, NOW,
                          sleep=sleeps.append)
    return result, budget, sleeps


def long_diff(files=15, lines=60, width=2000):
    """`files` new files of `lines` added lines each; every line names its file and its number."""
    parts = []
    for number in range(1, files + 1):
        parts += [f"diff --git a/src/f{number}.py b/src/f{number}.py", "new file mode 100644", "--- /dev/null",
                  f"+++ b/src/f{number}.py", f"@@ -0,0 +1,{lines} @@"]
        parts += [f"+f{number} line {index:03d} " + "x" * width for index in range(1, lines + 1)]
    return "\n".join(parts) + "\n"


def finding(number, file, line=0, quote="", severity="minor"):
    return {"id": f"K{number}", "severity": severity, "file": file, "line": line, "claim": "claim", "quote": quote,
            "why_it_matters": "it matters", "fix_or_test": "a test"}


def review_with(findings, units=()):
    return dict(REVIEW, findings=list(findings), value_units=list(units))


class Prompts(unittest.TestCase):
    FOLDER = ROOT / "harness" / "steward" / "prompts"

    def test_role_files_start_with_the_common_block_mark_and_common_ends_with_the_role_card_line(self):
        common = (self.FOLDER / "common.md").read_text(encoding="utf-8")
        self.assertTrue(common.startswith("You are one of three independent reviewers for OpenAMRobot"))
        self.assertTrue(common.endswith("8. Plain English. No praise. No restating the diff. No em dashes.\n{role_card}\n"))
        self.assertEqual(common.count("{role_card}"), 1)
        anchors = {"reviewer": ("Your role: first reviewer.", "At most 15 findings, the most important first."),
                   "verifier": ("Your role: verifier.", "Never confirm from plausibility."),
                   "judge": ("Your role: judge. You decide.",
                             "Answer with one JSON object that matches the verdict schema exactly.")}
        for role, (opening, closing) in anchors.items():
            text = (self.FOLDER / f"{role}.md").read_text(encoding="utf-8")
            self.assertTrue(text.startswith("<common block>\n\n" + opening), role)
            self.assertIn(closing, text)
            self.assertNotIn("{role_card}", text)
            self.assertNotRegex(text + common, "[\u2013\u2014]")

    def test_load_prompts_puts_the_common_block_in_place_of_the_first_line(self):
        prompts = sm.load_prompts(ROOT)
        self.assertEqual(set(prompts), {"reviewer", "verifier", "judge"})
        common = (self.FOLDER / "common.md").read_text(encoding="utf-8").rstrip("\n")
        for role, text in prompts.items():
            rest = (self.FOLDER / f"{role}.md").read_text(encoding="utf-8").split("\n", 1)[1].rstrip("\n")
            self.assertEqual(text, common + "\n" + rest)
            self.assertNotIn("<common block>", text)

    def test_role_card_fills_its_line_and_an_empty_card_adds_nothing(self):
        for role in sm.ROLES:
            bare = sm.system_prompt(role)
            self.assertNotIn("{role_card}", bare)
            self.assertIn("No em dashes.\n\nYour role: ", bare)          # the text of the plan, nothing added
            with_card = sm.system_prompt(role, "You answer as the documentation expert.")
            self.assertIn("No em dashes.\nYou answer as the documentation expert.\n\nYour role: ", with_card)
            self.assertEqual(with_card.replace("You answer as the documentation expert.\n", ""), bare)

    def test_broken_prompt_files_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "harness" / "steward" / "prompts"
            folder.mkdir(parents=True)
            for name in ("common", "reviewer", "verifier", "judge"):
                (folder / f"{name}.md").write_text((self.FOLDER / f"{name}.md").read_text(encoding="utf-8"),
                                                   encoding="utf-8")
            self.assertEqual(sm.load_prompts(tmp), sm.load_prompts(ROOT))
            (folder / "judge.md").write_text("Your role: judge.\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                sm.load_prompts(tmp)
            (folder / "judge.md").write_text("<common block>\n\nYour role: judge.\n", encoding="utf-8")
            (folder / "common.md").write_text("Rules without the placeholder line.\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                sm.load_prompts(tmp)


class Schemas(unittest.TestCase):
    NAMES = {"reviewer": "review", "verifier": "verification"}

    def load(self, role):
        return json.loads((ROOT / "harness" / "steward" / f"{self.NAMES[role]}.schema.json").read_text(encoding="utf-8"))

    def walk(self, schema):
        yield schema
        for sub in schema.get("properties", {}).values():
            yield from self.walk(sub)
        if "items" in schema:
            yield from self.walk(schema["items"])

    def test_both_new_schemas_fit_bedrock_structured_output(self):
        for role in self.NAMES:
            self.assertEqual(sv.bedrock_schema_problems(self.load(role)), [], role)

    def test_objects_are_closed_every_property_is_required_and_no_numeric_or_length_keyword_is_used(self):
        banned = {"minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf", "minLength", "maxLength",
                  "minItems", "maxItems", "pattern", "minProperties", "maxProperties"}
        for role in self.NAMES:
            for node in self.walk(self.load(role)):
                self.assertFalse(banned & set(node), (role, node))
                if node.get("type") == "object":
                    self.assertIs(node["additionalProperties"], False)
                    self.assertEqual(node["required"], list(node["properties"]))

    def test_enums_hold_the_values_the_prompts_list(self):
        review, verification = self.load("reviewer")["properties"], self.load("verifier")["properties"]
        self.assertEqual(review["findings"]["items"]["properties"]["severity"]["enum"], ["blocker", "major", "minor"])
        unit = review["value_units"]["items"]["properties"]
        self.assertEqual(unit["kind"]["enum"], ["fix", "test", "refactor", "documentation", "idea"])
        self.assertEqual(unit["where_now"]["enum"], ["on-main", "open-pr", "only-here"])
        self.assertEqual(review["action_proposal"]["enum"], sv.load_schema()["properties"]["action"]["enum"])
        for key in ("checked", "units_checked"):
            self.assertEqual(verification[key]["items"]["properties"]["status"]["enum"],
                             ["confirmed", "rejected", "cannot-verify"])
        self.assertEqual(verification["missed"]["items"]["properties"]["severity"]["enum"], ["blocker", "major", "minor"])

    def test_fixture_answers_are_valid_and_wrong_answers_are_not(self):
        self.assertEqual(sm.answer_problems("reviewer", REVIEW), [])
        self.assertEqual(sm.answer_problems("verifier", VERIFICATION), [])
        self.assertEqual(sm.answer_problems("judge", VERDICT, snapshot()), [])
        self.assertTrue(any("unknown property" in e for e in sm.answer_problems("reviewer", dict(REVIEW, merge_now=True))))
        self.assertTrue(any("not one of" in e for e in sm.answer_problems("reviewer", dict(REVIEW, action_proposal="ship"))))
        missing = dict(VERIFICATION)
        del missing["missed_units"]
        self.assertTrue(any("missing missed_units" in e for e in sm.answer_problems("verifier", missing)))
        wrong_status = copy.deepcopy(VERIFICATION)
        wrong_status["checked"][0]["status"] = "plausible"
        self.assertTrue(any("not one of" in e for e in sm.answer_problems("verifier", wrong_status)))
        self.assertTrue(sm.answer_problems("reviewer", ["not", "an", "object"]))

    def test_more_than_fifteen_findings_is_an_invalid_review(self):
        fifteen = review_with([finding(n, "docs/quickstart.md") for n in range(1, 16)])
        self.assertEqual(sm.answer_problems("reviewer", fifteen), [])
        sixteen = review_with([finding(n, "docs/quickstart.md") for n in range(1, 17)])
        self.assertEqual(sm.answer_problems("reviewer", sixteen), ["review.findings: more than 15 entries"])


class Requests(unittest.TestCase):
    def test_model_ids_come_from_the_committed_policy(self):
        models = COMMITTED["steward"]["models"]
        self.assertEqual({role: models[role]["invoke_id"] for role in sm.ROLES}, IDS)
        snap = snapshot()
        self.assertEqual(sm.build_reviewer_request(snap, COMMITTED, "")[0], "global.moonshotai.kimi-k3")
        self.assertEqual(sm.build_verifier_request(snap, REVIEW, COMMITTED, "")[0], "openai.gpt-oss-120b-1:0")
        self.assertEqual(sm.build_judge_request(snap, REVIEW, VERIFICATION, COMMITTED, "")[0],
                         "global.anthropic.claude-fable-5-2")
        moved = policy(reviewer={"invoke_id": "another.reviewer-id"})
        self.assertEqual(sm.build_reviewer_request(snap, moved)[0], "another.reviewer-id")

    def test_reviewer_body_always_carries_a_reasoning_effort(self):
        _, body = sm.build_reviewer_request(snapshot(), policy())
        self.assertEqual(body["reasoning_effort"], COMMITTED["steward"]["models"]["reviewer"]["reasoning_effort"])
        self.assertEqual(body["reasoning_effort"], "high")
        self.assertEqual(sm.build_reviewer_request(snapshot(), policy(reviewer={"reasoning_effort": "low"}))[1]
                         ["reasoning_effort"], "low")
        for missing in (None, ""):
            with self.assertRaises(ValueError):          # never sent without one: the model's default is max
                sm.build_reviewer_request(snapshot(), policy(reviewer={"reasoning_effort": missing}))
        transport = good()
        with self.assertRaises(ValueError):
            run(transport, policy_=policy(reviewer={"reasoning_effort": None}))
        self.assertEqual(transport.sent, [])

    def test_reviewer_body_is_openai_chat_style_with_the_review_schema(self):
        _, body = sm.build_reviewer_request(snapshot(), policy())
        self.assertEqual(set(body), {"messages", "max_tokens", "reasoning_effort", "response_format"})
        self.assertEqual(body["max_tokens"], COMMITTED["steward"]["models"]["reviewer"]["max_output_tokens"])
        self.assertEqual([m["role"] for m in body["messages"]], ["system", "user"])
        form = body["response_format"]
        self.assertEqual((form["type"], form["json_schema"]["name"]), ("json_schema", "steward_review"))
        on_disk = json.loads((ROOT / "harness" / "steward" / "review.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(form["json_schema"]["schema"]["properties"], on_disk["properties"])
        self.assertEqual(form["json_schema"]["schema"]["required"], on_disk["required"])
        self.assertNotIn("$schema", form["json_schema"]["schema"])
        self.assertNotIn("$id", form["json_schema"]["schema"])
        without = sm.build_reviewer_request(snapshot(), policy(reviewer={"structured_output": False}))[1]
        self.assertNotIn("response_format", without)

    def test_service_tier_is_sent_only_when_the_policy_sets_flex(self):
        snap = snapshot()
        self.assertNotIn("service_tier", sm.build_reviewer_request(snap, policy())[1])
        self.assertNotIn("service_tier", sm.build_verifier_request(snap, REVIEW, policy())[1])
        flex = policy(reviewer={"service_tier": "flex"}, verifier={"service_tier": "flex"})
        self.assertEqual(sm.build_reviewer_request(snap, flex)[1]["service_tier"], "flex")
        self.assertEqual(sm.build_verifier_request(snap, REVIEW, flex)[1]["service_tier"], "flex")
        self.assertNotIn("service_tier", sm.build_reviewer_request(snap, policy(reviewer={"service_tier": "standard"}))[1])
        with self.assertRaises(ValueError):
            sm.build_reviewer_request(snap, policy(reviewer={"service_tier": "turbo"}))
        with self.assertRaises(ValueError):                       # the judge model has the standard tier only
            sm.build_judge_request(snap, REVIEW, VERIFICATION, policy(judge={"service_tier": "flex"}))

    def test_verifier_body_sends_no_response_format_unless_the_policy_says_so(self):
        _, body = sm.build_verifier_request(snapshot(), REVIEW, policy())
        self.assertEqual(set(body), {"messages", "max_tokens", "reasoning_effort"})
        self.assertEqual((body["max_tokens"], body["reasoning_effort"]), (8000, "high"))
        system, user = body["messages"][0]["content"], body["messages"][1]["content"]
        self.assertEqual(system, sm.system_prompt("verifier"))
        self.assertIn("EVIDENCE PACK", user)
        self.assertIn(json.dumps(REVIEW, ensure_ascii=False), user)
        self.assertNotIn("merged_last_30_days", system + user)       # the context pack is not for the verifier
        _, structured = sm.build_verifier_request(snapshot(), REVIEW, policy(verifier={"structured_output": True}))
        self.assertEqual(structured["response_format"]["json_schema"]["name"], "steward_verification")
        self.assertEqual(sv.bedrock_schema_problems(structured["response_format"]["json_schema"]["schema"]), [])

    def test_judge_body_has_no_temperature_the_verdict_schema_and_two_cache_checkpoints(self):
        _, body = sm.build_judge_request(snapshot(), REVIEW, VERIFICATION, policy())
        self.assertEqual(set(body), {"anthropic_version", "max_tokens", "system", "messages", "output_config"})
        self.assertEqual((body["anthropic_version"], body["max_tokens"]), ("bedrock-2023-05-31", 16000))
        text = json.dumps(body)
        for banned in ("temperature", "top_p", "top_k"):
            self.assertNotIn(f'"{banned}"', text)
        self.assertEqual(body["output_config"], {"format": {"type": "json_schema",
                                                            "schema": sm.sendable_schema(sv.load_schema())}})
        schema = body["output_config"]["format"]["schema"]
        self.assertEqual((schema["properties"], schema["required"]),
                         (sv.load_schema()["properties"], sv.load_schema()["required"]))
        self.assertEqual(sv.bedrock_schema_problems(schema), [])
        self.assertEqual(text.count('"cache_control"'), 2)
        self.assertEqual([block.get("cache_control") for block in body["system"]], [{"type": "ephemeral"}] * 2)
        self.assertEqual(body["system"][0]["text"], sm.system_prompt("judge"))
        self.assertEqual(body["system"][1]["text"], sm.repository_block(snapshot()))
        self.assertEqual([m["role"] for m in body["messages"]], ["user"])
        self.assertNotIn("cache_control", body["messages"][0]["content"][0])

    def test_judge_effort_is_sent_only_when_the_policy_names_the_field(self):
        snap = snapshot()
        self.assertNotIn("effort", sm.build_judge_request(snap, REVIEW, VERIFICATION, policy())[1]["output_config"])
        named = policy(judge={"effort_field": "output_config.effort"})
        self.assertEqual(sm.build_judge_request(snap, REVIEW, VERIFICATION, named)[1]["output_config"]["effort"],
                         COMMITTED["steward"]["models"]["judge"]["effort"])
        for wrong in ({"effort_field": "thinking.effort"}, {"effort_field": "output_config.effort", "effort": "extreme"}):
            with self.assertRaises(ValueError):
                sm.build_judge_request(snap, REVIEW, VERIFICATION, policy(judge=wrong))
            transport = good()
            with self.assertRaises(ValueError):                   # found before the reviewer is paid for
                run(transport, policy_=policy(judge=wrong))
            self.assertEqual(transport.sent, [])

    def test_stable_text_comes_first_and_is_identical_for_two_items_of_a_repository(self):
        one = snapshot()
        two = snapshot(number=13, head_sha="b" * 40, title="Another change", diff=long_diff(1, 3, 10))
        r1, r2 = (sm.build_reviewer_request(snap, policy())[1] for snap in (one, two))
        self.assertEqual(r1["messages"][0]["content"], r2["messages"][0]["content"])
        self.assertNotEqual(r1["messages"][1]["content"], r2["messages"][1]["content"])
        system = r1["messages"][0]["content"]
        self.assertTrue(system.startswith(sm.system_prompt("reviewer")))
        self.assertTrue(system.endswith(sm.repository_block(one)))
        self.assertIn("## snapshot.rule_card", system)
        self.assertIn("merged_last_30_days", system)
        for item_text in ("## snapshot.title", "## snapshot.diff", one["body"], "ITEM"):
            self.assertNotIn(item_text, system)
        self.assertIn("## snapshot.title\n" + one["title"], r1["messages"][1]["content"])
        self.assertIn(one["diff"], r1["messages"][1]["content"])              # the diff is sent as it is
        j1, j2 = (sm.build_judge_request(snap, REVIEW, VERIFICATION, policy())[1] for snap in (one, two))
        self.assertEqual(j1["system"], j2["system"])
        self.assertNotEqual(j1["messages"], j2["messages"])
        other_repository = snapshot(repository="openamrobot-ui", context={"active_areas": ["web/"]})
        j3 = sm.build_judge_request(other_repository, REVIEW, VERIFICATION, policy())[1]
        self.assertEqual(j3["system"][0], j1["system"][0])
        self.assertNotEqual(j3["system"][1], j1["system"][1])

    def test_corpus_is_not_sent_and_the_role_card_reaches_all_three_system_prompts(self):
        snap = snapshot()
        snap["corpus"] = "ONLY-IN-THE-CORPUS"
        card = "You answer as the documentation expert."
        bodies = [sm.build_reviewer_request(snap, policy(), card)[1], sm.build_verifier_request(snap, REVIEW, policy(), card)[1],
                  sm.build_judge_request(snap, REVIEW, VERIFICATION, policy(), card)[1]]
        for body in bodies:
            self.assertNotIn("ONLY-IN-THE-CORPUS", json.dumps(body))
        self.assertIn(card, bodies[0]["messages"][0]["content"])
        self.assertIn(card, bodies[1]["messages"][0]["content"])
        self.assertIn(card, bodies[2]["system"][0]["text"])

    def test_every_quote_from_the_text_the_models_read_passes_the_validator(self):
        snap = snapshot()
        self.assertEqual(snap["corpus"], sm.repository_block(snap) + "\n\n" + sm.item_block(snap))
        self.assertEqual(sv.validate(VERDICT, snap), [])
        nested = "Please add a test that fails when a named script is missing."     # a comment body, not escaped
        self.assertIn(nested, snap["corpus"])


class JudgeOrder(unittest.TestCase):
    def user(self, snap):
        return sm.build_judge_request(snap, REVIEW, VERIFICATION, policy())[1]["messages"][0]["content"][0]["text"]

    def test_review_a_and_b_order_is_stable_per_item_and_differs_between_items(self):
        orders = {number: sm.review_order(snapshot(number=number)) for number in range(1, 41)}
        self.assertEqual(set(orders.values()), {("reviewer", "verifier"), ("verifier", "reviewer")})
        for number, order in orders.items():
            self.assertEqual(sm.review_order(snapshot(number=number)), order)
        reviewer_first = next(n for n, order in orders.items() if order[0] == "reviewer")
        verifier_first = next(n for n, order in orders.items() if order[0] == "verifier")
        review, verification = json.dumps(REVIEW, ensure_ascii=False), json.dumps(VERIFICATION, ensure_ascii=False)
        text = self.user(snapshot(number=reviewer_first))
        self.assertTrue(text.endswith(f"REVIEW A\n{review}\n\nREVIEW B\n{verification}"))
        self.assertEqual(text, self.user(snapshot(number=reviewer_first)))
        text = self.user(snapshot(number=verifier_first))
        self.assertTrue(text.endswith(f"REVIEW A\n{verification}\n\nREVIEW B\n{review}"))
        self.assertTrue(text.startswith(sm.item_block(snapshot(number=verifier_first))))

    def test_order_depends_on_repository_number_and_head(self):
        import hashlib
        snap = snapshot()
        key = f"{snap['repository']}#{snap['number']}@{snap['head_sha']}"
        even = int(hashlib.sha256(key.encode()).hexdigest(), 16) % 2 == 0
        self.assertEqual(sm.review_order(snap), ("reviewer", "verifier") if even else ("verifier", "reviewer"))
        heads = {sm.review_order(snapshot(head_sha=f"{n:040x}")) for n in range(40)}
        self.assertEqual(len(heads), 2)
        issue = snapshot(kind="issue", head_sha=None)
        self.assertEqual(sm.review_order(issue), sm.review_order(issue))


class EvidencePack(unittest.TestCase):
    def test_pack_holds_the_review_the_slices_and_the_records(self):
        snap = snapshot()
        pack = sm.build_evidence_pack(snap, REVIEW)
        self.assertEqual(pack["review"], REVIEW)
        for key in ("staleness", "proof", "checks", "decisions", "files", "direction"):
            self.assertEqual(pack[key], snap[key], key)
        self.assertEqual(pack["rule_card_checks"], snap["rule_card"]["checks"])
        self.assertEqual(pack["cut"], [])
        self.assertEqual([(e["for"], e["kind"], e["match"]) for e in pack["evidence"]],
                         [("K1", "finding", "line"), ("U1", "unit", "quote"), ("U2", "unit", "quote")])
        self.assertIn('(ROOT / "docs" / "quickstart.md").read_text()', pack["evidence"][0]["text"])
        self.assertNotIn("Build the site", pack["evidence"][0]["text"])           # another file's part of the diff
        self.assertIn("+Run `python3 tools/build_site.py`", pack["evidence"][1]["text"])
        text = sm.render_pack(pack)
        self.assertIn("applies: clean", text)
        self.assertIn("tests_executed: 41", text)
        self.assertIn("every documented command runs", text)
        self.assertIn("deleted_on_default", text)

    def test_slice_is_at_most_sixty_lines_around_the_cited_line(self):
        snap = snapshot(diff=long_diff(files=2, lines=300, width=10))
        pack = sm.build_evidence_pack(snap, review_with([finding(1, "src/f2.py", 200)]))
        entry = pack["evidence"][0]
        lines = entry["text"].splitlines()
        self.assertEqual((entry["match"], entry["source"], len(lines)), ("line", "src/f2.py", 60))
        self.assertTrue(any(line.startswith("+f2 line 200 ") for line in lines))
        self.assertTrue(lines[0].startswith("+f2 line 170 ") and lines[-1].startswith("+f2 line 229 "))
        self.assertFalse(any("f1 line" in line for line in lines))

    def test_cited_place_is_found_by_line_by_quote_or_falls_back_to_the_first_hunk(self):
        diff = long_diff(files=3, lines=200, width=10)
        snap = snapshot(diff=diff)
        cases = [(finding(1, "src/f3.py", 9999, "not in the diff"), "first-hunk", "@@ -0,0 +1,200 @@"),
                 (finding(2, "src/f3.py", 0, "f3 line 150 "), "quote", "+f3 line 150 "),
                 (finding(3, "b/src/f2.py", 7), "line", "+f2 line 007 "),
                 (finding(4, "src/f2.py:120"), "line", "+f2 line 120 "),
                 (finding(5, "unknown/file.py", 3, "f1 line 042 "), "quote", "+f1 line 042 "),
                 (finding(6, "unknown/file.py", 3, "nowhere"), "none", ""),
                 (finding(7, "thread", 0, "Please add a test"), "field", "Please add a test that fails"),
                 (finding(8, "snapshot.staleness.applies", 0, "applies: clean"), "record", ""),
                 (finding(9, "snapshot.title"), "field", "Quick start: name the script that exists")]
        pack = sm.build_evidence_pack(snap, review_with([case[0] for case in cases]))
        for entry, (cited, how, fragment) in zip(pack["evidence"], cases):
            with self.subTest(cited=cited["file"]):
                self.assertEqual(entry["match"], how)
                self.assertIn(fragment, entry["text"])
                self.assertLessEqual(len(entry["text"].splitlines()), 60)
        first_hunk = pack["evidence"][0]["text"].splitlines()
        self.assertEqual((first_hunk[0], len(first_hunk)), ("@@ -0,0 +1,200 @@", 60))
        self.assertEqual(pack["evidence"][5]["text"], "")

    def test_a_removed_line_is_found_by_its_old_line_number(self):
        diff = ("diff --git a/src/a.py b/src/a.py\n--- a/src/a.py\n+++ b/src/a.py\n@@ -40,4 +40,3 @@ def f():\n"
                " keep 40\n-drop 41\n keep 42\n keep 43\n")
        pack = sm.build_evidence_pack(snapshot(diff=diff), review_with([finding(1, "src/a.py", 41),
                                                                        finding(2, "src/a.py", 42)]))
        self.assertEqual([e["match"] for e in pack["evidence"]], ["line", "line"])
        lines, sections = sm.diff_sections(diff)
        self.assertEqual(lines[sm._line_position(lines, *sections["src/a.py"], 41)], " keep 42")   # new side first
        self.assertEqual(lines[sm._line_position(lines, *sections["src/a.py"], 43)], " keep 43")   # old side only
        self.assertIsNone(sm._line_position(lines, *sections["src/a.py"], 99))

    def test_value_unit_is_located_by_its_ref_or_its_quote(self):
        units = [dict(REVIEW["value_units"][0], id="U1", ref="src/f2.py:30", quote=""),
                 dict(REVIEW["value_units"][0], id="U2", ref="commit 1234abc", quote="f1 line 010 "),
                 dict(REVIEW["value_units"][0], id="U3", ref="commit 1234abc", quote="only on the default branch")]
        pack = sm.build_evidence_pack(snapshot(diff=long_diff(2, 100, 10)), review_with([], units))
        self.assertEqual([(e["for"], e["kind"], e["match"]) for e in pack["evidence"]],
                         [("U1", "unit", "line"), ("U2", "unit", "quote"), ("U3", "unit", "none")])
        self.assertIn("+f2 line 030 ", pack["evidence"][0]["text"])

    def test_pack_is_cut_to_the_token_limit_and_lists_what_was_cut(self):
        snap = snapshot(diff=long_diff(files=15, lines=60, width=2000))          # 15 slices of about 30 000 tokens
        review = review_with([finding(n, f"src/f{n}.py", 30) for n in range(1, 16)])
        pack = sm.build_evidence_pack(snap, review)
        self.assertLessEqual(sm.estimate_tokens(sm.render_pack(pack)), 90000)
        self.assertLessEqual(len(sm.render_pack(pack)), 90000 * 4)
        self.assertTrue(pack["cut"])
        self.assertEqual(pack["cut"][0], "evidence for finding K15")             # the last entries go first
        self.assertNotIn("evidence for finding K1", pack["cut"])
        kept = [e for e in pack["evidence"] if e["match"] != "cut"]
        cut = [e for e in pack["evidence"] if e["match"] == "cut"]
        self.assertEqual(len(kept) + len(cut), 15)
        self.assertEqual([f"evidence for finding {e['for']}" for e in reversed(cut)], pack["cut"])
        self.assertTrue(all(e["text"] == "" for e in cut))
        self.assertIn("+f1 line 030 ", kept[0]["text"])
        self.assertEqual(pack["review"], review)                                  # the review itself is never cut
        self.assertEqual(pack["staleness"], snap["staleness"])
        _, body = sm.build_verifier_request(snap, review, policy())
        user = body["messages"][1]["content"]
        self.assertIn("cut:\n  - evidence for finding K15", user)
        self.assertLessEqual(sm.estimate_tokens(user), 90000)
        uncut = sm.build_evidence_pack(snapshot(diff=long_diff(15, 60, 20)), review)
        self.assertEqual(uncut["cut"], [])

    def test_pack_limit_output_and_system_rules_fit_the_verifier_context(self):
        verifier = COMMITTED["steward"]["models"]["verifier"]
        needed = sm.VERIFIER_PACK_TOKENS + verifier["max_output_tokens"] + sm.estimate_tokens(sm.system_prompt("verifier"))
        self.assertEqual(sm.VERIFIER_PACK_TOKENS, 90000)
        self.assertLessEqual(needed, verifier["context_tokens"])

    def test_records_are_cut_after_the_slices_when_the_limit_is_very_small(self):
        review = review_with([finding(1, "docs/quickstart.md", 13)])
        size = sm.estimate_tokens(sm.render_pack(sm.build_evidence_pack(snapshot(), review)))
        pack = sm.build_evidence_pack(snapshot(), review, limit_tokens=size - 150)
        self.assertEqual(pack["cut"][0], "evidence for finding K1")
        self.assertEqual(pack["cut"][1:3], ["direction", "files"])
        self.assertEqual(pack["direction"], "cut")
        self.assertEqual(pack["review"], review)

    def test_a_finding_whose_evidence_was_cut_must_be_answered_cannot_verify(self):
        snap = snapshot(diff=long_diff(files=15, lines=60, width=2000))
        review = review_with([finding(n, f"src/f{n}.py", 30) for n in range(1, 16)])
        pack = sm.build_evidence_pack(snap, review)
        answer = dict(VERIFICATION, units_checked=[], checked=[
            {"id": "K1", "status": "confirmed", "quote": "f1 line 030", "reason": "in the pack"},
            {"id": "K15", "status": "confirmed", "quote": "f15 line 030", "reason": "plausible"}])
        errors = sm.answer_problems("verifier", answer, pack=pack)
        self.assertEqual(len(errors), 1)
        self.assertIn("K15: its evidence was cut from the pack, the status must be cannot-verify", errors[0])
        answer["checked"][1]["status"] = "cannot-verify"
        self.assertEqual(sm.answer_problems("verifier", answer, pack=pack), [])


class Responses(unittest.TestCase):
    def test_openai_style_answer_and_usage(self):
        reply = sm.read_response(openai(REVIEW))
        self.assertEqual((json.loads(reply["text"]), reply["stop"], reply["shape"]), (REVIEW, "stop", None))
        self.assertEqual(reply["usage"], {"input_tokens": 4000, "output_tokens": 900, "cache_read_tokens": 1200,
                                          "cache_write_tokens": 0})
        plain_usage = openai(REVIEW)
        del plain_usage["usage"]["prompt_tokens_details"]
        self.assertEqual(sm.read_response(plain_usage)["usage"]["input_tokens"], 5200)
        parts = openai(REVIEW)
        parts["choices"][0]["message"]["content"] = [{"type": "text", "text": '{"a":'}, {"type": "text", "text": " 1}"}]
        self.assertEqual(sm.read_response(parts)["text"], '{"a": 1}')

    def test_anthropic_style_answer_usage_and_refusal(self):
        reply = sm.read_response(anthropic(VERDICT))
        self.assertEqual((json.loads(reply["text"]), reply["stop"], reply["shape"]), (VERDICT, "end_turn", None))
        self.assertEqual(reply["usage"], {"input_tokens": 2100, "output_tokens": 1500, "cache_read_tokens": 3000,
                                          "cache_write_tokens": 400})
        refusal = sm.read_response(fixture("response_refusal"))
        self.assertEqual((refusal["stop"], refusal["shape"], refusal["text"]), ("refusal", None, ""))
        self.assertEqual(refusal["usage"]["input_tokens"], 5500)
        self.assertEqual(sm.read_response({"stop_reason": "refusal"})["shape"], None)

    def test_an_unexpected_shape_is_reported_and_never_raises(self):
        odd = [None, [], "text", 7, {}, {"not_json": True}, {"choices": []}, {"choices": "x"}, {"choices": [None]},
               {"choices": [{}]}, {"choices": [{"message": "text"}]}, {"content": "text"}, {"content": None},
               {"output": {"message": {"content": [{"text": "{}"}]}}}, {"usage": "many", "choices": [{"message": None}]}]
        for response in odd:
            with self.subTest(response=response):
                reply = sm.read_response(response)
                self.assertTrue(reply["shape"])
                self.assertEqual(reply["text"], "")
        tolerated = [{"choices": [{"message": {"content": None}}]}, {"content": [None, {"type": "tool_use"}, 3]},
                     {"choices": [{"message": {"content": "x"}}], "usage": {"prompt_tokens": "5", "completion_tokens": -1}}]
        for response in tolerated:
            with self.subTest(response=response):
                reply = sm.read_response(response)
                self.assertIsNone(reply["shape"])
                self.assertIsNone(reply["usage"])

    def test_answer_decoding_tolerates_a_code_fence_and_words_around_the_object(self):
        self.assertEqual(sm.decode_answer('{"a": 1}'), ({"a": 1}, None))
        self.assertEqual(sm.decode_answer('```json\n{"a": 1}\n```'), ({"a": 1}, None))
        self.assertEqual(sm.decode_answer('```\n{"a": 1}\n```\n'), ({"a": 1}, None))
        self.assertEqual(sm.decode_answer('Here is the answer:\n{"a": {"b": 2}}\nDone.'), ({"a": {"b": 2}}, None))
        self.assertEqual(sm.decode_answer(""), (None, "the answer is empty"))
        self.assertEqual(sm.decode_answer(None), (None, "the answer is empty"))
        self.assertEqual(sm.decode_answer("I cannot answer that."), (None, "the answer is not JSON"))
        self.assertEqual(sm.decode_answer('{"a": 1'), (None, "the answer is not JSON"))


class Cycle(unittest.TestCase):
    def test_a_good_cycle_returns_the_verdict_the_panel_and_one_receipt_per_call(self):
        transport = good()
        result, budget, sleeps = run(transport)
        self.assertEqual((result["outcome"], result["reason"], result["at"]), ("ok", "", NOW.isoformat()))
        self.assertEqual(transport.roles(), ["reviewer", "verifier", "judge"])
        self.assertEqual([model_id for model_id, _ in transport.sent], [IDS["reviewer"], IDS["verifier"], IDS["judge"]])
        self.assertEqual(result["verdict"], dict(VERDICT, valid=True, errors=[]))
        self.assertEqual((result["review"], result["verification"]), (REVIEW, VERIFICATION))
        self.assertEqual(result["panel"], {"reviewer": "merge", "verifier": "merge"})
        self.assertEqual([(c["role"], c["model_id"], c["attempt"], c["outcome"]) for c in result["calls"]],
                         [("reviewer", IDS["reviewer"], 1, "ok"), ("verifier", IDS["verifier"], 1, "ok"),
                          ("judge", IDS["judge"], 1, "ok")])
        self.assertEqual({key: result["calls"][2][key] for key in ("input_tokens", "output_tokens", "cache_read_tokens",
                                                                   "cache_write_tokens")},
                         {"input_tokens": 2100, "output_tokens": 1500, "cache_read_tokens": 3000, "cache_write_tokens": 400})
        self.assertEqual(result["calls"][0]["input_tokens"], 4000)
        self.assertEqual(sleeps, [])
        models = COMMITTED["steward"]["models"]
        self.assertEqual([(a["role"], a["max_output_tokens"], a["purpose"], a["ok"]) for a in budget.asked],
                         [(role, models[role]["max_output_tokens"], "review", True) for role in sm.ROLES])
        for asked, (_, body) in zip(budget.asked, transport.sent):
            self.assertEqual(asked["input_tokens"], sm.estimate_tokens(body))

    def test_settlement_lowers_the_spend_below_the_reservations(self):
        result, budget, _ = run(good())
        report = budget.report()["purposes"]["review"]
        reserved = sum(entry["usd"] for entry in budget.asked)
        self.assertEqual(report["reserved_usd"], 0.0)
        self.assertAlmostEqual(report["spent_usd"], sum(call["usd"] for call in result["calls"]), places=6)
        self.assertLess(report["spent_usd"], reserved)
        # reviewer: 4000 in, 1200 cache read, 900 out; judge: 2100 in, 3000 read, 400 written, 1500 out
        self.assertAlmostEqual(result["calls"][0]["usd"], (4000 * 2.0 + 1200 * 0.2 + 900 * 10.0) / 1e6)
        self.assertAlmostEqual(result["calls"][2]["usd"], (2100 * 4.0 + 3000 * 0.4 + 400 * 5.0 + 1500 * 20.0) / 1e6)

    def test_judge_refusal_is_a_normal_outcome_and_is_never_retried(self):
        transport = good(judge=[fixture("response_refusal"), anthropic(VERDICT)])
        result, budget, _ = run(transport)
        self.assertEqual(result["outcome"], "refusal")
        self.assertEqual(transport.roles(), ["reviewer", "verifier", "judge"])
        self.assertEqual(result["calls"][-1]["outcome"], "refusal")
        verdict = result["verdict"]
        self.assertEqual((verdict["valid"], verdict["action"], verdict["class"]), (False, "hand-to-human", None))
        self.assertEqual((verdict["repository"], verdict["number"], verdict["head_sha"]),
                         ("openamrobot-docs", 12, fixture("snapshot")["head_sha"]))
        self.assertIn("refused", result["reason"])
        self.assertEqual(result["panel"], {"reviewer": "merge", "verifier": "merge"})
        self.assertEqual((result["review"], result["verification"]), (REVIEW, VERIFICATION))
        self.assertEqual(budget.report()["purposes"]["review"]["reserved_usd"], 0.0)

    def test_invalid_then_valid_judge_answer_is_retried_once_with_the_error_list(self):
        bad = copy.deepcopy(VERDICT)
        bad["evidence"][0]["quote"] = "+Run `python3 tools/other.py` from the repository root."
        transport = good(judge=[anthropic(bad), anthropic(VERDICT)])
        result, budget, _ = run(transport)
        self.assertEqual(result["outcome"], "ok")
        self.assertEqual(result["verdict"]["action"], "merge")
        self.assertEqual([(c["role"], c["attempt"], c["outcome"]) for c in result["calls"]],
                         [("reviewer", 1, "ok"), ("verifier", 1, "ok"), ("judge", 1, "invalid"), ("judge", 2, "ok")])
        self.assertEqual(budget.roles(), ["reviewer", "verifier", "judge", "judge"])
        first, second = transport.bodies("judge")
        self.assertEqual(first["system"], second["system"])                       # the cached prefix is unchanged
        self.assertEqual(second["messages"][0]["content"][0], first["messages"][0]["content"][0])
        note = second["messages"][0]["content"][1]["text"]
        self.assertEqual(len(second["messages"][0]["content"]), 2)
        self.assertIn("evidence E1: the quote does not appear in the snapshot", note)
        self.assertNotIn("rejected by the validator", json.dumps(first))

    def test_invalid_then_valid_reviewer_and_verifier_answers(self):
        fenced = "```json\n" + json.dumps(VERIFICATION) + "\n```"
        transport = good(reviewer=[openai("I think this is fine."), openai(REVIEW)],
                         verifier=[openai(dict(VERIFICATION, verdict="merge")), openai(fenced)])
        result, _, _ = run(transport)
        self.assertEqual(result["outcome"], "ok")
        self.assertEqual([(c["role"], c["attempt"], c["outcome"]) for c in result["calls"]],
                         [("reviewer", 1, "invalid"), ("reviewer", 2, "ok"), ("verifier", 1, "invalid"),
                          ("verifier", 2, "ok"), ("judge", 1, "ok")])
        first, second = transport.bodies("reviewer")
        self.assertEqual(first["messages"][0], second["messages"][0])
        self.assertTrue(second["messages"][1]["content"].startswith(first["messages"][1]["content"]))
        self.assertIn("- the answer is not JSON", second["messages"][1]["content"])
        self.assertIn("- verification: unknown property verdict", transport.bodies("verifier")[1]["messages"][1]["content"])

    def test_invalid_twice_is_a_hand_over_with_the_identity_of_the_snapshot(self):
        bad = dict(VERDICT, number=99, action="force-merge")
        transport = good(judge=[anthropic(bad), anthropic(bad), anthropic(VERDICT)])
        result, budget, _ = run(transport)
        self.assertEqual(result["outcome"], "invalid")
        self.assertEqual(transport.roles(), ["reviewer", "verifier", "judge", "judge"])
        self.assertEqual([c["outcome"] for c in result["calls"]], ["ok", "ok", "invalid", "invalid"])
        verdict = result["verdict"]
        self.assertEqual((verdict["valid"], verdict["action"], verdict["number"]), (False, "hand-to-human", 12))
        self.assertTrue(any("force-merge" in error for error in verdict["errors"]))
        self.assertIn("judge:", result["reason"])
        self.assertEqual(result["panel"], {"reviewer": "merge", "verifier": "merge"})
        self.assertEqual(budget.report()["purposes"]["review"]["reserved_usd"], 0.0)

    def test_reviewer_invalid_twice_ends_the_cycle_before_the_verifier(self):
        transport = good(reviewer=[openai("no"), openai({"intent": "x"})])
        result, _, _ = run(transport)
        self.assertEqual(result["outcome"], "invalid")
        self.assertEqual(transport.roles(), ["reviewer", "reviewer"])
        self.assertEqual(result["verdict"]["action"], "hand-to-human")
        self.assertEqual((result["review"], result["verification"]), (None, None))
        self.assertEqual(result["panel"], {"reviewer": None, "verifier": None})
        self.assertIn("review: missing scope_ok", result["reason"])

    def test_a_response_of_another_shape_is_invalid_and_is_not_asked_for_again(self):
        for role, response in (("reviewer", {"output": {"text": "{}"}}), ("verifier", ["a", "list"]),
                               ("judge", {"not_json": True})):
            with self.subTest(role=role):
                transport = good(**{role: [response]})
                result, budget, _ = run(transport)
                self.assertEqual(result["outcome"], "invalid")
                self.assertEqual(transport.roles().count(role), 1)
                self.assertEqual(result["calls"][-1]["outcome"], "invalid")
                self.assertEqual(result["verdict"]["action"], "hand-to-human")
                self.assertIn(f"{role}: the response", result["reason"])
                # No token counts came back, so the whole reservation stays as spend.
                self.assertEqual(result["calls"][-1]["usd"], budget.asked[-1]["usd"])

    def test_throttling_then_success_makes_three_reservations(self):
        transport = good(reviewer=[ThrottlingException("slow down"), ClientError("ThrottlingException"), openai(REVIEW)])
        result, budget, sleeps = run(transport)
        self.assertEqual(result["outcome"], "ok")
        self.assertEqual(budget.roles().count("reviewer"), 3)
        self.assertEqual(budget.roles(), ["reviewer", "reviewer", "reviewer", "verifier", "judge"])
        self.assertEqual(sleeps, [5, 20])
        self.assertEqual([(c["attempt"], c["outcome"], c["usd"]) for c in result["calls"][:2]],
                         [(1, "throttled", 0.0), (2, "throttled", 0.0)])
        self.assertEqual((result["calls"][2]["attempt"], result["calls"][2]["outcome"]), (3, "ok"))
        self.assertEqual(budget.report()["purposes"]["review"]["reserved_usd"], 0.0)

    def test_throttling_beyond_two_retries_pauses_the_item(self):
        transport = good(reviewer=[ThrottlingException()] * 4)
        result, budget, sleeps = run(transport)
        self.assertEqual((result["outcome"], result["verdict"]), ("paused", None))
        self.assertEqual(transport.roles(), ["reviewer"] * 3)
        self.assertEqual(sleeps, [5, 20])
        self.assertEqual(result["reason"], "reviewer: ThrottlingException")
        self.assertEqual(budget.report()["purposes"]["review"]["spent_usd"], 0.0)

    def test_timeout_is_retried_and_its_reservation_stays_as_spend(self):
        transport = good(judge=[ReadTimeoutError("read timed out"), anthropic(VERDICT)])
        result, budget, sleeps = run(transport)
        self.assertEqual(result["outcome"], "ok")
        self.assertEqual(sleeps, [5])
        timed_out = result["calls"][2]
        self.assertEqual((timed_out["role"], timed_out["outcome"], timed_out["attempt"]), ("judge", "timeout", 1))
        self.assertEqual(timed_out["usd"], budget.asked[2]["usd"])                # it may have been billed
        self.assertGreater(timed_out["usd"], 0)
        self.assertEqual(result["calls"][3]["attempt"], 2)

    def test_provider_down_pauses_the_item_and_the_judge_is_not_called(self):
        transport = good(verifier=[ClientError("ServiceUnavailableException"), openai(VERIFICATION)])
        result, budget, sleeps = run(transport)
        self.assertEqual(result["outcome"], "paused")
        self.assertIsNone(result["verdict"])                                      # never decide with two models
        self.assertEqual(transport.roles(), ["reviewer", "verifier"])             # no retry, no judge
        self.assertEqual(sleeps, [])
        self.assertEqual(result["reason"], "verifier: ClientError ServiceUnavailableException")
        self.assertEqual(result["calls"][-1]["outcome"], "error")
        self.assertEqual(result["calls"][-1]["usd"], 0.0)
        self.assertEqual(result["review"], REVIEW)
        self.assertIsNone(result["verification"])
        self.assertEqual(result["panel"], {"reviewer": "merge", "verifier": None})
        for other in (RuntimeError("connection reset"), ClientError("AccessDeniedException"), KeyError("body")):
            down = good(reviewer=[other])
            self.assertEqual(run(down)[0]["outcome"], "paused")
            self.assertEqual(down.roles(), ["reviewer"])

    def test_budget_refusal_before_the_first_call_makes_no_transport_call(self):
        transport = good()
        unpriced = sb.Budget({"AUTOPILOT_MONTHLY_USD": "3100"}, 0, 0, NOW.date(), policy())
        result, _, _ = run(transport, budget=unpriced)
        self.assertEqual((result["outcome"], result["verdict"], result["calls"]), ("budget", None, []))
        self.assertEqual(transport.sent, [])
        self.assertIn("AUTOPILOT_PRICES is not set", result["reason"])
        no_cap = sb.Budget({"AUTOPILOT_PRICES": json.dumps(PRICES)}, 0, 0, NOW.date(), policy())
        result, _, _ = run(transport, budget=no_cap)
        self.assertEqual(result["outcome"], "budget")
        self.assertEqual(transport.sent, [])
        tiny = sb.Budget({"AUTOPILOT_MONTHLY_USD": "0.001", "AUTOPILOT_PRICES": json.dumps(PRICES)}, 0, 0, NOW.date(),
                         policy())
        result, _, _ = run(transport, budget=tiny)
        self.assertEqual(result["outcome"], "budget")
        self.assertIn("review share", result["reason"])
        self.assertEqual(transport.sent, [])

    def test_budget_refusal_on_a_retry_ends_the_cycle(self):
        transport = good(reviewer=[ThrottlingException(), openai(REVIEW)])
        result, budget, _ = run(transport, budget=Ledger(refuse_from=2))
        self.assertEqual((result["outcome"], result["verdict"]), ("budget", None))
        self.assertEqual(transport.roles(), ["reviewer"])                         # the retry was not sent
        self.assertEqual([c["outcome"] for c in result["calls"]], ["throttled"])
        self.assertEqual([entry["ok"] for entry in budget.asked], [True, False])
        self.assertIn("refused by the test", result["reason"])

    def test_budget_refusal_on_the_retry_after_an_invalid_answer_and_between_roles(self):
        transport = good(judge=[anthropic(dict(VERDICT, action="force-merge")), anthropic(VERDICT)])
        result, budget, _ = run(transport, budget=Ledger(refuse_from=4))
        self.assertEqual(result["outcome"], "budget")
        self.assertEqual(transport.roles(), ["reviewer", "verifier", "judge"])
        self.assertIsNone(result["verdict"])
        transport = good()
        result, _, _ = run(transport, budget=Ledger(refuse_from=2))
        self.assertEqual((result["outcome"], transport.roles()), ("budget", ["reviewer"]))
        self.assertEqual(result["review"], REVIEW)

    def test_snapshot_with_a_token_like_string_is_refused_and_nothing_is_sent(self):
        token = "gh" + "p_" + "A1b2C3d4E5" * 4                    # built here so the file holds no token-like string
        key_header = "-----BEGIN " + "RSA PRIVATE KEY-----"
        cases = [snapshot(body=f"use {token} to push"), snapshot(diff=f"+TOKEN = '{token}'\n"),
                 snapshot(thread=[{"author": "x", "author_is_bot": False, "created_at": "", "body": key_header}]),
                 snapshot(context={"note": "AKIA" + "ABCDEFGHIJKLMNOP"})]
        for snap in cases:
            transport = good()
            result, budget, _ = run(transport, snap=snap)
            self.assertEqual((result["outcome"], result["reason"]), ("invalid", "secret-like string in the snapshot"))
            self.assertEqual((transport.sent, budget.asked, result["calls"]), ([], [], []))
            self.assertEqual(result["verdict"]["action"], "hand-to-human")
            self.assertNotIn(token, json.dumps(result))
        transport = good()
        result, _, _ = run(transport, role_card=f"expert with {token}")
        self.assertEqual((result["outcome"], transport.sent), ("invalid", []))
        self.assertEqual(run(good())[0]["outcome"], "ok")

    def test_calls_never_contain_prompt_or_answer_text(self):
        bad = dict(VERDICT, action="force-merge")
        cycles = [run(good()), run(good(judge=[anthropic(bad), anthropic(bad)])),
                  run(good(judge=[fixture("response_refusal")])),
                  run(good(verifier=[ClientError("ServiceUnavailableException")]))]
        for result, _, _ in cycles:
            self.assertTrue(result["calls"])
            for call in result["calls"]:
                self.assertEqual(set(call), RECEIPT_KEYS)
                self.assertEqual({key for key, value in call.items() if isinstance(value, str)},
                                 {"role", "model_id", "outcome"})
                self.assertIn(call["outcome"], {"ok", "invalid", "refusal", "throttled", "timeout", "error"})
                self.assertIn(call["model_id"], IDS.values())
            text = json.dumps(result["calls"])
            for fragment in ("Your role", "independent reviewers", "quickstart", "build_site", "force-merge",
                             "Current: applies", "encoding", "PROVIDER-MESSAGE-TEXT", "snapshot."):
                self.assertNotIn(fragment, text)
        self.assertNotIn("PROVIDER-MESSAGE-TEXT", json.dumps(cycles[3][0]))

    def test_a_review_too_large_for_the_pack_ends_as_invalid(self):
        huge = dict(REVIEW, intent="x" * (sm.VERIFIER_PACK_TOKENS * sm.CHARS_PER_TOKEN + 1))
        transport = good(reviewer=[openai(huge)])
        result, _, _ = run(transport)
        self.assertEqual((result["outcome"], transport.roles()), ("invalid", ["reviewer"]))
        self.assertIn("larger than the evidence pack limit", result["reason"])


class Transport(unittest.TestCase):
    def test_module_loads_without_boto3(self):
        code = ("import sys; sys.modules['boto3'] = None; sys.modules['botocore'] = None\n"
                "import steward_models as sm\n"
                "try:\n    sm.bedrock_transport({'steward': {'models': {'region': 'eu-central-1'}}})\n"
                "except ImportError:\n    print('lazy')\n")
        done = subprocess.run([sys.executable, "-c", code], cwd=ROOT / "tools", capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "lazy"), done.stderr)

    def test_bedrock_transport_calls_invoke_model_in_the_policy_region_without_sdk_retries(self):
        made = {}

        class Body:
            def __init__(self, raw):
                self.raw = raw

            def read(self):
                return self.raw

        class Client:
            def invoke_model(self, **kwargs):
                made["invoke"] = kwargs
                return {"body": Body(made.get("raw", b'{"choices": []}'))}

        boto3 = types.ModuleType("boto3")
        boto3.client = lambda service, **kwargs: made.update(service=service, client=kwargs) or Client()
        botocore, config = types.ModuleType("botocore"), types.ModuleType("botocore.config")
        config.Config = lambda **kwargs: kwargs
        with mock.patch.dict(sys.modules, {"boto3": boto3, "botocore": botocore, "botocore.config": config}):
            send = sm.bedrock_transport(COMMITTED)
        self.assertEqual((made["service"], made["client"]["region_name"]), ("bedrock-runtime", "eu-central-1"))
        self.assertEqual(made["client"]["config"]["retries"], {"total_max_attempts": 1})
        self.assertGreaterEqual(made["client"]["config"]["read_timeout"], 120)
        body = {"messages": [{"role": "user", "content": "x"}], "max_tokens": 5}
        self.assertEqual(send("openai.gpt-oss-120b-1:0", body), {"choices": []})
        self.assertEqual(made["invoke"]["modelId"], "openai.gpt-oss-120b-1:0")
        self.assertEqual(json.loads(made["invoke"]["body"]), body)
        self.assertEqual((made["invoke"]["contentType"], made["invoke"]["accept"]), ("application/json",) * 2)
        made["raw"] = b"<html>not json</html>"
        self.assertTrue(sm.read_response(send("openai.gpt-oss-120b-1:0", body))["shape"])
        given = sm.bedrock_transport(COMMITTED, client=Client())               # an injected client needs no boto3
        self.assertEqual(given("x", {})["not_json"], True)

    def test_failures_are_classified_by_name_and_never_by_message(self):
        class ModelTimeoutException(Exception):
            pass

        cases = [(ThrottlingException(), "throttled"), (ClientError("ThrottlingException"), "throttled"),
                 (ClientError("TooManyRequestsException"), "throttled"), (ReadTimeoutError(), "timeout"),
                 (TimeoutError(), "timeout"), (ModelTimeoutException(), "timeout"),
                 (ClientError("ModelTimeoutException"), "timeout"), (ClientError("ValidationException"), "error"),
                 (ClientError("ServiceUnavailableException"), "error"), (RuntimeError("throttling timeout"), "error")]
        for exc, kind in cases:
            self.assertEqual(sm.failure_kind(exc), kind, repr(exc))
        self.assertEqual(sm.failure_name(ClientError("ValidationException")), "ClientError ValidationException")
        self.assertEqual(sm.failure_name(RuntimeError("secret text")), "RuntimeError")


if __name__ == "__main__":
    unittest.main()
