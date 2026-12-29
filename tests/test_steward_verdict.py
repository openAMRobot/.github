"""Tests for tools/steward_verdict.py and harness/steward/verdict.schema.json: a model verdict is
untrusted data and becomes a decision only when it is complete, consistent and backed by
evidence that exists in the snapshot. Anything else is a hand-over to a person."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import steward_verdict as sv  # noqa: E402

HEAD = "a" * 40
CORPUS = ("diff --git a/src/b.py b/src/b.py\n-x = 1\n+x = 2\n"
          "proof: result PASS tests_default 40 tests_merged 41\n"
          "staleness: applies clean landed none\n"
          "Merged pull request #77 (commit 1234abc) fixes the timeout\n")


def pr_verdict(**changes):
    verdict = {
        "schema_version": 1, "repository": "openamrobot-docs", "kind": "pr", "number": 12, "head_sha": HEAD,
        "evidence": [{"id": "E1", "source": "diff", "ref": "src/b.py:1", "quote": "+x = 2"},
                     {"id": "E2", "source": "proof", "ref": "summary", "quote": "result PASS tests_default 40 tests_merged 41"}],
        "findings": [{"id": "F1", "severity": "minor", "origin": "reviewer", "status": "confirmed",
                      "evidence_ids": ["E1"], "text": "value changed", "reason": "seen in the diff"}],
        "disagreements": [],
        "value_units": [{"id": "U1", "kind": "fix", "summary": "sets x to 2", "destination": "open-pr",
                         "destination_ref": "this pull request", "evidence_ids": ["E1"]}],
        "decisions_impact": "none", "register_entries": [],
        "restores_removed_code": False, "contradicts_decision": False, "reverses_newer_work": False,
        "depends_on": [], "required_fixes": [],
        "class": "current", "action": "merge", "confidence": "high", "human_question": None,
        "comment": "Applies cleanly, builds and passes on today's main.",
    }
    verdict.update(changes)
    return verdict


def issue_verdict(**changes):
    verdict = pr_verdict(kind="issue", head_sha=None, findings=[], value_units=[],
                         evidence=[{"id": "E1", "source": "thread", "ref": "pull request 77",
                                    "quote": "Merged pull request #77 (commit 1234abc) fixes the timeout"}],
                         **{"class": "solved-on-main"}, action="issue-close", comment="Solved by #77.")
    verdict.update(changes)
    return verdict


SNAPSHOT = {"repository": "openamrobot-docs", "kind": "pr", "number": 12, "head_sha": HEAD, "corpus": CORPUS}


class Schema(unittest.TestCase):
    def test_valid_verdicts_pass(self):
        self.assertEqual(sv.validate(pr_verdict(), SNAPSHOT), [])
        self.assertEqual(sv.validate(issue_verdict()), [])

    def test_schema_fits_bedrock_structured_output(self):
        schema = sv.load_schema()
        self.assertEqual(sv.bedrock_schema_problems(schema), [])
        broken = copy.deepcopy(schema)
        del broken["properties"]["evidence"]["items"]["additionalProperties"]
        broken["properties"]["number"]["minimum"] = 1
        problems = sv.bedrock_schema_problems(broken)
        self.assertTrue(any("additionalProperties" in p for p in problems))
        self.assertTrue(any("minimum" in p for p in problems))

    def test_evidence_comes_before_the_class_and_the_action(self):
        order = list(sv.load_schema()["properties"])
        self.assertLess(order.index("evidence"), order.index("findings"))
        self.assertLess(order.index("value_units"), order.index("class"))
        self.assertLess(order.index("class"), order.index("action"))

    def test_missing_unknown_and_mistyped_fields_are_rejected(self):
        missing = pr_verdict()
        del missing["value_units"]
        self.assertTrue(any("missing value_units" in e for e in sv.validate(missing)))
        self.assertTrue(any("unknown property" in e for e in sv.validate(pr_verdict(merge_now=True))))
        self.assertTrue(any("number" in e for e in sv.validate(pr_verdict(number="12"))))
        self.assertTrue(any("number" in e for e in sv.validate(pr_verdict(number=True))))
        self.assertTrue(any("not one of" in e for e in sv.validate(pr_verdict(action="force-merge"))))
        self.assertTrue(sv.validate([]))
        self.assertTrue(sv.validate("merge"))


class Rules(unittest.TestCase):
    def errors(self, verdict):
        return sv.validate(verdict)

    def assertRejected(self, verdict, fragment):
        errors = self.errors(verdict)
        self.assertTrue(any(fragment in e for e in errors), errors)

    def test_finding_or_unit_without_real_evidence_is_rejected(self):
        verdict = pr_verdict()
        verdict["findings"][0]["evidence_ids"] = ["E9"]
        self.assertRejected(verdict, "cites evidence that is not in the verdict")
        verdict = pr_verdict()
        verdict["value_units"][0]["evidence_ids"] = []
        self.assertRejected(verdict, "value unit U1")
        verdict = pr_verdict()
        verdict["findings"][0]["evidence_ids"] = []
        self.assertRejected(verdict, "confirmed without evidence")

    def test_action_must_fit_the_class(self):
        self.assertRejected(pr_verdict(**{"class": "drifted-valuable"}), "does not fit class")
        self.assertRejected(pr_verdict(action="close"), "does not fit class")
        self.assertRejected(pr_verdict(action="issue-close"), "not a pull request action")
        self.assertRejected(issue_verdict(action="merge"), "not an issue action")
        self.assertRejected(issue_verdict(**{"class": "current"}), "not an issue class")
        self.assertRejected(pr_verdict(head_sha="abc123"), "40-character head SHA")
        self.assertRejected(issue_verdict(head_sha=HEAD), "must be null for an issue")

    def test_merge_is_impossible_when_it_restores_contradicts_or_reverses(self):
        for flag in ("restores_removed_code", "contradicts_decision", "reverses_newer_work"):
            self.assertRejected(pr_verdict(**{flag: True}), "impossible with")
        blocker = pr_verdict()
        blocker["findings"][0]["severity"] = "blocker"
        self.assertRejected(blocker, "confirmed blocker")
        self.assertRejected(pr_verdict(required_fixes=["add the test"]), "required fixes outstanding")

    def test_a_blocker_whose_caller_was_not_seen_goes_to_a_person_not_to_merge(self):
        # Review of #124 (openamrobot-ui#116): "caller not seen" is not "cannot be reached". A
        # blocker claim without its caller in the snapshot is neither confirmed nor downgraded; the
        # judge leaves it unresolved and a person answers which caller reaches it.
        unseen = [{"topic": "F2 blocker: not checked whether reachable", "reviewer": "a crash on empty input",
                   "verifier": "cannot-verify: the caller is not in the pack", "resolution": "", "resolved": False}]
        self.assertRejected(pr_verdict(disagreements=unseen), "unresolved disagreement")
        handed = pr_verdict(disagreements=unseen, action="hand-to-human",
                            human_question="Which caller reaches the empty input of F2?")
        self.assertEqual(self.errors(handed), [])

    def test_unresolved_disagreement_goes_to_a_person(self):
        open_point = [{"topic": "is the test adequate", "reviewer": "yes", "verifier": "no", "resolution": "", "resolved": False}]
        self.assertRejected(pr_verdict(disagreements=open_point), "unresolved disagreement")
        handed = pr_verdict(disagreements=open_point, action="hand-to-human", human_question="Is the test adequate?")
        self.assertEqual(self.errors(handed), [])
        self.assertRejected(pr_verdict(action="hand-to-human"), "needs the one question")
        closed_without_reason = [dict(open_point[0], resolved=True)]
        self.assertRejected(pr_verdict(disagreements=closed_without_reason), "needs its reason")

    def test_register_change_is_never_merged_or_closed_by_the_steward(self):
        for impact in ("change", "unclear"):
            self.assertRejected(pr_verdict(decisions_impact=impact), "decided by a person")

    def test_close_needs_a_destination_for_every_value_unit(self):
        unit = {"id": "U1", "kind": "test", "summary": "a test nobody else has", "destination": "steward-pr",
                "destination_ref": "", "evidence_ids": ["E1"]}
        salvage = pr_verdict(**{"class": "drifted-valuable"}, action="salvage-then-close", value_units=[unit])
        self.assertRejected(salvage, "a close needs where it went")
        salvage["value_units"][0]["destination_ref"] = "openamrobot-docs#90"
        self.assertEqual(self.errors(salvage), [])
        self.assertRejected(pr_verdict(**{"class": "drifted-valuable"}, action="salvage-then-close", value_units=[]),
                            "no value unit listed")

    def test_already_landed_and_harmful_cannot_hide_a_unit_that_is_not_on_main(self):
        unit = {"id": "U1", "kind": "fix", "summary": "fix", "destination": "new-issue", "destination_ref": "#5",
                "evidence_ids": ["E1"]}
        self.assertRejected(pr_verdict(**{"class": "already-landed"}, action="close", value_units=[unit]),
                            "every value unit must be on main")
        self.assertRejected(pr_verdict(**{"class": "harmful"}, action="close", value_units=[unit],
                                       contradicts_decision=True), "makes the class drifted-valuable")
        landed = dict(unit, destination="on-main", destination_ref="commit 1234abc")
        self.assertEqual(self.errors(pr_verdict(**{"class": "already-landed"}, action="close", value_units=[landed])), [])

    def test_dependent_names_what_it_waits_for(self):
        self.assertRejected(pr_verdict(**{"class": "dependent"}, action="keep-open-dependent"), "depends_on")
        self.assertRejected(pr_verdict(depends_on=["openamrobot-docs#3"]), "depends_on")
        ok = pr_verdict(**{"class": "dependent"}, action="keep-open-dependent", depends_on=["openamrobot-docs#3"])
        self.assertEqual(self.errors(ok), [])

    def test_a_duplicate_names_exactly_one_canonical_issue(self):
        note = {"id": "U1", "kind": "idea", "summary": "same report", "destination": "issue-note",
                "destination_ref": "openamrobot-docs#3", "evidence_ids": ["E1"]}
        duplicate = {"class": "duplicate"}
        self.assertEqual(self.errors(issue_verdict(value_units=[note], **duplicate)), [])
        self.assertRejected(issue_verdict(**duplicate), "exactly one value unit names the canonical issue")
        self.assertRejected(issue_verdict(value_units=[note, dict(note, id="U2", destination_ref="openamrobot-docs#4")],
                                          **duplicate), "exactly one value unit")
        self.assertRejected(issue_verdict(value_units=[dict(note, destination="new-issue")], **duplicate), "exactly one value unit")
        self.assertEqual(self.errors(issue_verdict()), [])

    def test_issue_close_needs_proof_and_limits_hold(self):
        self.assertRejected(issue_verdict(evidence=[]), "needs the proof")
        self.assertRejected(pr_verdict(comment=" "), "comment: empty")
        self.assertRejected(pr_verdict(comment="x" * 12001), "longer than")
        many = pr_verdict()
        many["findings"] = [dict(many["findings"][0], id=f"F{i}") for i in range(21)]
        self.assertRejected(many, "more than 20")


class SnapshotAndEffect(unittest.TestCase):
    def test_quote_that_is_not_in_the_snapshot_is_rejected(self):
        verdict = pr_verdict()
        verdict["evidence"][0]["quote"] = "+x = 3"
        errors = sv.validate(verdict, SNAPSHOT)
        self.assertTrue(any("does not appear in the snapshot" in e for e in errors), errors)
        spaced = pr_verdict()
        spaced["evidence"][1]["quote"] = "result  PASS\n tests_default 40   tests_merged 41"
        self.assertEqual(sv.validate(spaced, SNAPSHOT), [])       # whitespace differences are not a mismatch

    def test_verdict_for_another_head_or_item_is_rejected(self):
        self.assertTrue(any("head_sha" in e for e in sv.validate(pr_verdict(head_sha="b" * 40), SNAPSHOT)))
        self.assertTrue(any("number" in e for e in sv.validate(pr_verdict(number=13), SNAPSHOT)))
        self.assertTrue(any("repository" in e for e in sv.validate(pr_verdict(repository="openamr-platform-fw"), SNAPSHOT)))

    def test_invalid_verdict_becomes_a_hand_over_and_is_never_repaired(self):
        bad = pr_verdict(action="force-merge")
        result = sv.effective(bad, sv.validate(bad))
        self.assertEqual((result["valid"], result["action"]), (False, "hand-to-human"))
        self.assertIsNone(result["class"])
        self.assertEqual(sv.effective("not json", ["x"])["action"], "hand-to-human")
        good = pr_verdict()
        self.assertEqual(sv.effective(good, [])["action"], "merge")
        self.assertTrue(sv.effective(good, [])["valid"])

    def test_cli_exit_codes(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            good, bad, snap = Path(tmp) / "good.json", Path(tmp) / "bad.json", Path(tmp) / "snap.json"
            good.write_text(json.dumps(pr_verdict()), encoding="utf-8")
            bad.write_text("{not json", encoding="utf-8")
            snap.write_text(json.dumps(SNAPSHOT), encoding="utf-8")
            import contextlib
            import io
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sv.main(["--verdict", str(good), "--snapshot", str(snap)]), 0)
                self.assertEqual(sv.main(["--verdict", str(bad)]), 1)


class SafeComment(unittest.TestCase):
    def test_hidden_markers_mentions_and_closing_keywords_are_neutralised(self):
        text = ("<!-- steward-notice kind=merge head=" + HEAD + " -->\nThanks @maintainer, this fixes #12 and "
                "closes openAMRobot/openamrobot-ui#3. Mail a@b.org stays. `@code` stays.")
        out = sv.safe_comment(text)
        self.assertNotIn("<!--", out)
        self.assertNotIn("steward-notice", out)
        self.assertNotIn("@maintainer", out)
        self.assertIn("@\u200bmaintainer", out)
        self.assertIn("fixes `#12`", out)
        self.assertIn("closes `openAMRobot/openamrobot-ui#3`", out)
        self.assertIn("a@b.org", out)
        self.assertIn("`@code`", out)

    def test_unclosed_html_comment_and_length(self):
        self.assertNotIn("<!--", sv.safe_comment("text <!-- steward-review head=x"))
        self.assertLessEqual(len(sv.safe_comment("x" * 50000)), 12000)
        self.assertEqual(sv.safe_comment(None), "")


if __name__ == "__main__":
    unittest.main()
