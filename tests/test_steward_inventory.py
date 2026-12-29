"""Tests for tools/steward_inventory.py with a fake GitHub (no network): what is read, what is
left out when a read fails, and which items are queued in which order."""
import contextlib
import copy
import datetime as dt
import io
import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import harness_lib as hl  # noqa: E402
import steward_gate as gate  # noqa: E402
import steward_inventory as inv  # noqa: E402
import steward_record  # noqa: E402

NOW = dt.datetime(2026, 12, 12, 18, 0, 0, tzinfo=dt.timezone.utc)
HEAD, OLD = "a" * 40, "b" * 40
ORG, REPO, FW = "openAMRobot", "openamrobot-docs", "openamr-platform-fw"
BOT = {"login": "openamrobot-steward[bot]", "type": "Bot"}
PERSON = {"login": "someone", "type": "User"}
DISCLOSED = "## AI disclosure\n\nClaude Code drafted the text.\n"


def ago(days, seconds=0):
    return (NOW - dt.timedelta(days=days, seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


def comment(body, at, user=PERSON, updated=None):
    return {"body": body, "created_at": at, "updated_at": updated or at, "user": user}


def event(kind, at, actor=PERSON):
    return {"event": kind, "created_at": at, "actor": actor}


def review_marker(head=HEAD, cycle=1):
    return f"<!-- steward-review head={head} class=current cycle={cycle} -->\nReview"


def setUpModule():
    patcher = mock.patch.object(inv.time, "sleep")        # no waiting between repeated reads
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)


class FakeGitHub:
    """Answers by URL path. A value that is an int is an HTTP error status. Lists longer than
    100 entries are served in pages with a Link header, as GitHub does."""

    def __init__(self):
        self.routes, self.diffs, self.sent = {}, {}, []

    def add_pr(self, number, repo=REPO, files=None, days=20, **over):
        base = f"/repos/{ORG}/{repo}"
        files = [{"filename": "guides/a.md"}] if files is None else files
        pr = {"number": number, "created_at": ago(days), "labels": [], "title": "T", "draft": False, "user": PERSON,
              "html_url": f"https://github.com{base}/pull/{number}", "author_association": "MEMBER", "body": DISCLOSED,
              "head": {"sha": HEAD, "repo": {"full_name": f"{ORG}/{repo}"}},
              "base": {"ref": "main", "repo": {"default_branch": "main", "full_name": f"{ORG}/{repo}"}},
              "changed_files": len(files)}
        pr.update(over)
        self.routes.setdefault(f"{base}/issues", []).append(dict(pr, pull_request={}))
        self.routes[f"{base}/pulls/{number}"] = pr
        self.routes[f"{base}/pulls/{number}/files"] = files
        self.routes[f"{base}/pulls/{number}/reviews"] = []
        self.routes[f"{base}/pulls/{number}/comments"] = []
        self.routes[f"{base}/collaborators/{(pr['user'] or {}).get('login', 'ghost')}/permission"] = {"permission": "write"}
        self.history(number, repo)
        return pr

    def add_issue(self, number, repo=REPO, days=20, **over):
        row = {"number": number, "created_at": ago(days), "labels": [], "title": "T", "body": "B", "user": PERSON,
               "html_url": f"https://github.com/{ORG}/{repo}/issues/{number}"}
        row.update(over)
        self.routes.setdefault(f"/repos/{ORG}/{repo}/issues", []).append(row)
        self.history(number, repo)

    def history(self, number, repo=REPO, comments=(), events=()):
        self.routes[f"/repos/{ORG}/{repo}/issues/{number}/comments"] = list(comments)
        self.routes[f"/repos/{ORG}/{repo}/issues/{number}/events"] = list(events)

    def transport(self, method, url, body):
        self.sent.append((method, url))
        path, _, query = url.replace("https://api.github.com", "").partition("?")
        answer = self.routes.get(path, 404)
        if isinstance(answer, int):
            return answer, {}, {"message": "refused"}
        if isinstance(answer, dict):
            return 200, {}, answer
        page = int(dict(p.split("=") for p in query.split("&") if p).get("page", 1))
        rows, headers = answer[(page - 1) * 100:page * 100], {}
        if len(answer) > page * 100:
            headers["Link"] = f'<https://api.github.com{path}?page={page + 1}>; rel="next"'
        return 200, headers, rows

    def client(self):
        gh = inv.ReadOnly(token="", transport=self.transport)

        def download(url):
            if url not in self.diffs:
                raise OSError("HTTP Error 406")
            return self.diffs[url].encode()
        gh.fake_download = download
        return gh


def policy(**queue):
    out = copy.deepcopy(hl.load_policy(ROOT))
    out["steward"]["queue"].update(queue)
    return out


def read(fake, repos=(REPO,), previous=None, rules=None):
    return inv.inventory(rules or policy(), fake.client(), ORG, NOW, list(repos), previous)


def one(fake, **kwargs):
    entries = read(fake, **kwargs)["entries"]
    assert len(entries) == 1, entries
    return entries[0]


def queue(fake, repos=(REPO,), rules=None, previous=None, stopped=()):
    rules = rules or policy()
    return inv.build_queue(read(fake, repos, previous, rules)["entries"], rules, NOW, stopped)


class ReadOnlyClient(unittest.TestCase):
    def test_every_writing_method_is_refused_before_anything_is_sent(self):
        fake = FakeGitHub()
        gh = fake.client()
        for call in (lambda: gh.post("/x", {}), lambda: gh.patch("/x", {}), lambda: gh.delete("/x"),
                     lambda: gh.request("PUT", "/x", {}), lambda: gh.transport("POST", "/x", {})):
            with self.assertRaises(PermissionError):
                call()
        self.assertEqual(fake.sent, [])

    def test_a_used_up_rate_limit_ends_the_reads_at_once(self):
        sent = []

        def limited(method, url, body):
            sent.append(url)
            return 403, {"x-ratelimit-remaining": "0"}, {"message": "limit"}
        gh = inv.ReadOnly(token="", transport=limited)
        for _ in range(3):
            with self.assertRaises(RuntimeError):
                gh.get("/x")
        self.assertEqual(len(sent), 1)

    def test_a_dropped_read_is_repeated_and_a_refusal_is_not(self):
        for answers, expected, asked in (([OSError("timed out"), 502, 200], {"ok": 1}, 3), ([404], None, 1),
                                         ([OSError("timed out")] * 9, None, 4)):
            with self.subTest(answers=answers):
                left, sent = list(answers), []

                def flaky(method, url, body):
                    sent.append(url)
                    answer = left.pop(0)
                    if isinstance(answer, OSError):
                        raise answer
                    return answer, {}, {"ok": 1}
                gh = inv.ReadOnly(token="", transport=flaky)
                if expected:
                    self.assertEqual(gh.get("/x"), expected)
                else:
                    with self.assertRaises((RuntimeError, OSError)):
                        gh.get("/x")
                self.assertEqual(len(sent), asked)

    def test_a_refused_diff_is_asked_for_once(self):
        asked = []

        def refuse(url):
            asked.append(url)
            raise urllib.error.HTTPError(url, 406, "Not Acceptable", {}, None)
        gh = inv.ReadOnly(token="", transport=None)
        gh.fake_download = refuse
        with self.assertRaises(OSError):
            gh.download("u")
        self.assertEqual(len(asked), 1)

    def test_a_list_that_reaches_the_limit_is_an_error(self):
        fake = FakeGitHub()
        fake.routes["/x"] = [{}] * 150
        self.assertEqual(len(fake.client().every("/x")), 150)
        with self.assertRaises(RuntimeError):
            fake.client().every("/x", limit=150)


class PullRequestFacts(unittest.TestCase):
    def test_a_whole_read_gives_every_fact_the_gate_needs(self):
        fake = FakeGitHub()
        fake.add_pr(1)
        entry = one(fake)
        self.assertEqual((entry["missing"], entry["errors"]), ([], []))
        self.assertEqual(gate.fact_gaps(entry["item"], dict(gate.ITEM_FACTS, **gate.PR_FACTS)), [])
        self.assertTrue(entry["item"]["files_complete"] and entry["item"]["ai_disclosed"])
        self.assertIs(entry["item"]["author_has_write"], True)
        self.assertTrue(all(method == "GET" for method, _ in fake.sent))

    def test_a_rename_counts_with_both_paths(self):
        fake = FakeGitHub()
        fake.add_pr(1, files=[{"filename": "new.md", "previous_filename": "old.md"}])
        self.assertEqual(one(fake)["item"]["files"], ["new.md", "old.md"])

    def test_files_are_read_to_the_last_page(self):
        fake = FakeGitHub()
        fake.add_pr(1, files=[{"filename": f"f{n}.md"} for n in range(250)])
        item = one(fake)["item"]
        self.assertEqual((len(item["files"]), item["files_complete"]), (250, True))

    def test_a_cut_file_list_is_marked_and_goes_to_people(self):
        fake = FakeGitHub()
        fake.add_pr(1, days=40, files=[{"filename": f"f{n}.md"} for n in range(3000)], changed_files=3200)
        self.assertIs(one(fake)["item"]["files_complete"], False)
        self.assertEqual((queue(fake)[0]["group"], queue(fake)[0]["tier"]), ("handover-prs", "unknown"))

    def test_fewer_files_than_github_counts_is_not_complete(self):
        fake = FakeGitHub()
        fake.add_pr(1, changed_files=2)
        self.assertIs(one(fake)["item"]["files_complete"], False)

    def test_failed_reads_leave_the_facts_out_and_the_item_is_not_queued(self):
        for path, facts in (("pulls/1/files", {"files", "files_complete"}), ("issues/1/comments", {"cycles"}),
                            ("issues/1/events", {"reopened_after_steward_close"})):
            with self.subTest(path=path):
                fake = FakeGitHub()
                fake.add_pr(1)
                fake.routes[f"/repos/{ORG}/{REPO}/{path}"] = 502
                entry = one(fake)
                self.assertEqual(set(entry["missing"]), facts)
                self.assertFalse(facts & set(entry["item"]))
                self.assertEqual(len(entry["errors"]), 1)
                self.assertEqual(queue(fake)[0]["outcome"], "incomplete")

    def test_a_failed_second_page_is_a_failed_list(self):
        fake = FakeGitHub()
        fake.add_pr(1, files=[{"filename": f"f{n}.md"} for n in range(150)])
        send = fake.transport
        fake.transport = lambda m, url, b: (502, {}, {}) if "files?page=2" in url else send(m, url, b)
        self.assertIn("files", one(fake)["missing"])

    def test_an_absent_label_list_is_missing_not_empty(self):
        fake = FakeGitHub()
        del fake.add_pr(1)["labels"]
        entry = one(fake)
        self.assertIn("labels", entry["missing"])
        self.assertNotIn("labels", entry["item"])

    def test_ai_disclosure(self):
        for body, expected in ((DISCLOSED, True), ("## AI disclosure\nNone", False), ("## AI disclosure\n\n", False),
                               (None, False), ("## AI disclosure\n<!-- name the tool -->\n", False)):
            with self.subTest(body=body):
                self.assertIs(inv.ai_disclosed(body), expected)

    def test_write_access_is_unknown_when_the_token_may_not_ask(self):
        for answer, expected in (({"permission": "read"}, False), ({"permission": "admin"}, True), (403, None)):
            with self.subTest(answer=answer):
                fake = FakeGitHub()
                fake.add_pr(1)
                fake.routes[f"/repos/{ORG}/{REPO}/collaborators/someone/permission"] = answer
                entry = one(fake)
                self.assertIs(entry["item"]["author_has_write"], expected)
                self.assertEqual(entry["missing"], [])

    def test_a_deleted_fork_and_a_deleted_author(self):
        fake = FakeGitHub()
        fake.add_pr(1, user=None, head={"sha": HEAD, "repo": None})
        item = one(fake)["item"]
        self.assertEqual((item["fork"], item["author"]), (True, "ghost"))

    def test_linked_issues(self):
        fake = FakeGitHub()
        fake.add_pr(1, body="Closes #4, fixes openAMRobot/openamrobot-ui#7. See #9.")
        self.assertEqual(one(fake)["item"]["linked_issues"], ["#4", "openAMRobot/openamrobot-ui#7"])


class SafetyDiff(unittest.TestCase):
    URL = f"https://api.github.com/repos/{ORG}/{FW}/pulls/1"

    def hits(self, diff):
        fake = FakeGitHub()
        fake.add_pr(1, repo=FW, files=[{"filename": "docs_tool.c"}])
        if diff is not None:
            fake.diffs[self.URL] = "diff --git a/docs_tool.c b/docs_tool.c\n--- a/docs_tool.c\n+++ b/docs_tool.c\n" + diff
        return one(fake, repos=[FW])

    def test_a_keyword_counts_in_a_changed_line_only(self):
        self.assertTrue(self.hits("@@ -1 +1 @@\n+  emergency_stop();\n")["item"]["safety_hits"])
        self.assertEqual(self.hits("@@ -1,2 +1,2 @@\n   emergency_stop();\n+  puts(x);\n")["item"]["safety_hits"], [])

    def test_a_diff_that_cannot_be_read_is_reserved(self):
        entry = self.hits(None)
        self.assertEqual(entry["item"]["safety_hits"], [inv.DIFF_NOT_READ])
        self.assertTrue(gate.reserved_reasons(entry["item"], policy()))
        self.assertTrue(entry["errors"])


class History(unittest.TestCase):
    def item(self, comments=(), events=(), **pr):
        fake = FakeGitHub()
        fake.add_pr(1, **pr)
        fake.history(1, comments=comments, events=events)
        return one(fake)["item"]

    def test_markers_count_only_from_the_steward_bot(self):
        notice = f"<!-- steward-notice kind=merge head={HEAD} -->"
        typed = self.item([comment(review_marker(cycle=2), ago(3)), comment(notice, ago(2))])
        self.assertEqual((typed["cycles"], typed["notice"], typed["last_review"]), (0, None, None))
        other = self.item([comment(review_marker(), ago(3), {"login": "other[bot]", "type": "Bot"})])
        self.assertEqual(other["cycles"], 0)
        real = self.item([comment(review_marker(cycle=2), ago(3), BOT), comment(notice, ago(2), BOT),
                          comment("wait", ago(1))])
        self.assertEqual((real["cycles"], real["notice"]["kind"], real["notice"]["created_at"]), (2, "merge", ago(2)))
        self.assertEqual(real["human_comments_after_notice"], 1)

    def test_an_edited_notice_is_no_notice(self):
        """An edit could put a new head under an old creation time."""
        notice = f"<!-- steward-notice kind=merge head={HEAD} -->"
        self.assertIsNone(self.item([comment(notice, ago(2), BOT, updated=ago(1))])["notice"])

    def test_the_newest_change_of_eligibility_is_read(self):
        for kind in ("converted_to_draft", "ready_for_review", "reopened", "base_ref_changed", "head_ref_force_pushed"):
            item = self.item([], [event(kind, ago(5)), event(kind, ago(3)), event("assigned", ago(1))])
            self.assertEqual(item["eligibility_changed_at"], ago(3), kind)
        self.assertIsNone(self.item([], [event("assigned", ago(1))])["eligibility_changed_at"])

    def test_a_review_after_the_notice_counts_as_a_comment(self):
        fake, notice = FakeGitHub(), f"<!-- steward-notice kind=merge head={HEAD} -->"
        fake.add_pr(1)
        fake.history(1, comments=[comment(notice, ago(2), BOT)])
        fake.routes[f"/repos/{ORG}/{REPO}/pulls/1/reviews"] = [{"user": PERSON, "submitted_at": ago(1), "state": "COMMENTED"}]
        self.assertEqual(one(fake)["item"]["human_comments_after_notice"], 1)

    def test_reopened_only_by_a_person_after_a_steward_close(self):
        for events, expected in (
                ([event("closed", ago(3), BOT), event("reopened", ago(2))], True),
                ([event("closed", ago(3)), event("reopened", ago(2))], False),
                ([event("closed", ago(3), BOT), event("reopened", ago(2), BOT)], False),
                ([event("closed", ago(5), BOT), event("closed", ago(3)), event("reopened", ago(2))], False)):
            with self.subTest(events=events):
                self.assertIs(self.item(events=events)["reopened_after_steward_close"], expected)

    def test_activity_does_not_change_the_age(self):
        quiet = self.item()
        busy = self.item([comment("hi", ago(1))], [event("labeled", ago(1))])
        self.assertEqual(gate.age_seconds(quiet, NOW), gate.age_seconds(busy, NOW))


class IssueFacts(unittest.TestCase):
    def test_hardware_evidence(self):
        label = [{"name": "needs-human:hardware"}]
        for labels, body, expected in ((label, "", True), ([], "## Acceptance criteria\nPasses on the robot", True),
                                       ([], "The bench is nice", False), ([], "### Acceptance criteria\nDocs build", False)):
            with self.subTest(body=body):
                fake = FakeGitHub()
                fake.add_issue(1, labels=labels, body=body)
                entry = one(fake)
                self.assertIs(entry["item"]["hardware_evidence_requested"], expected)
                self.assertEqual(entry["missing"], [])

    def test_the_revision_follows_title_and_body(self):
        self.assertEqual(inv.revision("a", "b"), inv.revision("a", "b"))
        self.assertNotEqual(inv.revision("a", "b"), inv.revision("a", "c"))


class Queue(unittest.TestCase):
    def test_both_age_limits_to_the_second(self):
        for days, early, group in ((14, 1, "pr-under-14-days"), (14, 0, "actionable-prs")):
            fake = FakeGitHub()
            fake.add_pr(1, created_at=ago(days, -early))
            self.assertEqual(queue(fake)[0]["group"], group)
        for days, early, group in ((30, 1, "pr-14-to-30-days-c-d"), (30, 0, "handover-prs")):
            fake = FakeGitHub()
            fake.add_pr(1, files=[{"filename": ".github/workflows/x.yml"}], created_at=ago(days, -early))
            self.assertEqual(queue(fake)[0]["group"], group)

    def test_shares_the_cap_and_oldest_first(self):
        fake = FakeGitHub()
        for n in range(1, 16):
            fake.add_pr(n, days=15 + n)
            fake.add_pr(100 + n, days=40 + n, files=[{"filename": ".github/workflows/x.yml"}])
            fake.add_issue(200 + n, days=15 + n)
        chosen = sorted((d for d in queue(fake) if d["outcome"] == "queued"), key=lambda d: d["position"])
        self.assertEqual([d["number"] for d in chosen],
                         list(range(15, 5, -1)) + list(range(115, 110, -1)) + list(range(215, 210, -1)))

    def test_an_unused_share_passes_on(self):
        fake = FakeGitHub()
        for n in range(1, 31):
            fake.add_issue(n)
        fake.add_pr(50, days=2)
        outcomes = {d["number"]: d["outcome"] for d in queue(fake)}
        self.assertEqual(sum(o == "queued" for o in outcomes.values()), 20)
        self.assertEqual(outcomes[50], "waiting")
        few = FakeGitHub()
        few.add_pr(50, days=2)
        few.add_issue(51, days=2)
        self.assertEqual([d["outcome"] for d in queue(few)], ["queued", "queued"])

    def test_every_group_is_named_in_the_policy(self):
        names = {lane["name"] for lane in policy()["steward"]["queue"]["lanes"]} | set(policy()["steward"]["queue"]["then"])
        self.assertEqual(names, {"actionable-prs", "handover-prs", "issues", "pr-14-to-30-days-c-d",
                                 "pr-under-14-days", "issue-under-14-days"})

    def test_old_reserved_items_come_first_in_the_handover_lane(self):
        fake = FakeGitHub()
        fake.add_pr(1, days=60, files=[{"filename": ".github/workflows/x.yml"}])
        fake.add_pr(2, days=22, files=[{"filename": "LICENSE"}])
        fake.add_pr(3, days=20, files=[{"filename": "LICENSE"}])
        got = {d["number"]: (d["group"], d["position"]) for d in queue(fake)}
        self.assertEqual(got, {2: ("handover-prs", 1), 1: ("handover-prs", 2), 3: ("pr-14-to-30-days-c-d", 3)})

    def test_an_unaccepted_safety_map_means_the_handover_lane(self):
        fake = FakeGitHub()
        fake.add_pr(1, repo=FW, days=40, files=[{"filename": "README.md"}])
        fake.diffs[f"https://api.github.com/repos/{ORG}/{FW}/pulls/1"] = ""
        self.assertEqual(queue(fake, [FW])[0]["group"], "handover-prs")
        accepted = policy()
        accepted["steward"]["reserved"]["safety_map_accepted_repositories"] = [FW]
        self.assertEqual(queue(fake, [FW], accepted)[0]["group"], "handover-prs")      # still tier C (#106, stage 1)
        accepted["tiers"]["C"]["repositories"].remove(FW)
        self.assertEqual(queue(fake, [FW], accepted)[0]["group"], "actionable-prs")

    def test_held_stopped_and_opted_out_items_are_never_queued(self):
        fake = FakeGitHub()
        fake.add_pr(1)
        fake.add_pr(2, labels=[{"name": "no-ai"}])
        fake.add_pr(3, labels=[{"name": "hold"}])
        held = policy(hold_lists=[{"repository": REPO, "numbers": [1]}])
        self.assertEqual({d["outcome"] for d in queue(fake, rules=held)}, {"excluded"})
        self.assertEqual({d["outcome"] for d in queue(fake, stopped={REPO})}, {"excluded"})
        with self.assertRaises(ValueError):
            queue(fake, rules=policy(hold_lists=["12"]))

    def outcome(self, days=20, judged=2, state=HEAD, comments=(), events=(), reviews=()):
        fake = FakeGitHub()
        fake.add_pr(1, days=days)
        fake.history(1, comments=comments, events=events)
        fake.routes[f"/repos/{ORG}/{REPO}/pulls/1/reviews"] = list(reviews)
        previous = {(REPO, 1): {"state_id": state, "at": ago(judged)}}
        return queue(fake, previous=previous)[0]["outcome"]

    def test_a_judged_item_waits_for_a_change(self):
        self.assertEqual(self.outcome(), "unchanged")
        self.assertEqual(self.outcome(comments=[comment("old", ago(3)), comment("bot", ago(1), BOT)]), "unchanged")
        self.assertEqual(self.outcome(events=[event("labeled", ago(1), BOT)]), "unchanged")
        self.assertEqual(self.outcome(state=OLD), "queued")
        self.assertEqual(self.outcome(comments=[comment("new", ago(1))]), "queued")
        self.assertEqual(self.outcome(events=[event("unlabeled", ago(1))]), "queued")
        self.assertEqual(self.outcome(reviews=[{"submitted_at": ago(1), "user": PERSON}]), "queued")
        self.assertEqual(self.outcome(days=15, judged=2), "queued")      # crossed 14 days
        self.assertEqual(self.outcome(days=31, judged=2), "queued")      # crossed 30 days


class Run(unittest.TestCase):
    def test_enrolment_and_a_repository_that_cannot_be_listed(self):
        with self.assertRaises(ValueError):
            read(FakeGitHub(), ["EOD-robot"])
        fake = FakeGitHub()
        fake.add_pr(1)
        result = read(fake, [REPO, FW])
        self.assertEqual((list(result["failed_repositories"]), len(result["entries"])), ([FW], 1))
        self.assertIs(result["complete"], False)

    def test_one_record_per_item_and_the_records_are_the_memory(self):
        fake = FakeGitHub()
        fake.add_pr(1)
        fake.add_issue(2)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict("os.environ", {"AUTOPILOT_STOP_REPOS": ""}):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(inv.main(["--out", tmp, "--repos", REPO], gh=fake.client(), now=NOW), 0)
            saved = steward_record.load(Path(tmp) / "records")
            self.assertEqual([r["steps"][0]["outcome"] for r in saved], ["queued", "queued"])
            self.assertEqual({r["result"]["executed_action"] for r in saved}, {"none"})
            self.assertEqual(len(json.loads((Path(tmp) / "queue.json").read_text())), 2)
            # Queued is not judged: without a judge step the item is looked at again.
            self.assertEqual(steward_record.last_judged(saved), {})
            steward_record.add_step(saved[0], "judge", "merge", [], NOW)
            judged = steward_record.last_judged(saved)
            self.assertEqual(judged[(REPO, 1)]["state_id"], HEAD)
            self.assertEqual(judged[(REPO, 1)]["at"], ago(0))
            self.assertEqual(judged[(REPO, 1)]["revision"], saved[0]["facts"]["revision"])

    def test_a_pull_request_whose_description_was_edited_is_looked_at_again(self):
        policy = hl.load_policy(ROOT)
        item = {"kind": "pr", "head_sha": HEAD, "revision": "rev-2", "created_at": ago(20),
                "person_active_at": None, "labels_changed_at": None,
                "last_review": {"state_id": HEAD, "at": ago(1), "revision": "rev-1"}}
        self.assertEqual(inv.wake_reasons(item, policy, NOW), ["title or text changed"])
        item["last_review"]["revision"] = "rev-2"
        self.assertEqual(inv.wake_reasons(item, policy, NOW), [])
        del item["last_review"]["revision"]               # a review read from GitHub has no revision
        self.assertEqual(inv.wake_reasons(item, policy, NOW), [])


if __name__ == "__main__":
    unittest.main()
