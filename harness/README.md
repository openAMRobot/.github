# The harness: AI agents that improve OpenAMRobot every day

The harness extends the Watchdog. The Watchdog finds disagreements with the register and uses no AI. The harness runs Claude Code agents on GitHub's runners to act on what the Watchdog, CI and simulation find: they write tests, fix CI, clean code, audit dependencies, contracts, impact, performance, maintainability and the register, review every PR, keep decisions.yaml in step with the repositories, and tell people the few things only people can decide.

People keep three things: safety, decisions and merging.

## Connecting Claude

Three things get connected, in openAMRobot/.github and the private openAMRobot/audits only (product repositories hold no secrets):

| What | Why | How |
|---|---|---|
| A Claude credential (in openAMRobot/.github and openAMRobot/audits) | lets the workflow run Claude Code on a GitHub runner | one of three, in this order of preference. **Workload identity federation** (recommended for unattended runs): in the Claude Console create a service account and a federation rule for these two repositories, then set the variables `ANTHROPIC_FEDERATION_RULE_ID` and `ANTHROPIC_ORGANIZATION_ID`; each run gets a short-lived credential and no key is stored. **`ANTHROPIC_API_KEY`**: a Console key in its own workspace with a monthly spend limit, rotated every quarter. **`CLAUDE_CODE_OAUTH_TOKEN`**: `claude setup-token` on a computer logged in to a Pro, Max, Team or Enterprise plan; runs use that person's subscription, so keep it for the supervised dry runs only. |
| The GitHub App **openamrobot-harness** (two secrets) | the only identity that pushes branches, opens draft PRs, comments and labels | create it under the organization's Settings, Developer settings, GitHub Apps. Repository permissions: Contents read and write, Pull requests read and write, Issues read and write, Actions read, Checks read, Commit statuses read (the stage 4 merge gate reads DCO and CLA statuses), Metadata read. No Workflows permission (agents never change workflow files) and no organization permissions. Install it on the repositories in `harness/policy.yaml` and on `audits`. Save `HARNESS_APP_ID` and `HARNESS_APP_PRIVATE_KEY` as secrets in openAMRobot/.github and openAMRobot/audits. |
| Variables | switches you flip without a commit | `HARNESS_ENABLED`, `HARNESS_STAGE`, `HARNESS_PUBLISH`, `HARNESS_EGRESS`, `HARNESS_BOT_NAME`, `HARNESS_BOT_EMAIL` |

Why the order matters: the agent's processes run next to the credential, and a GitHub-hosted runner gives them sudo, so nothing that runs after the agent in the same job is a security boundary. Federation gives each run a credential that expires within the hour and lives in a spend-limited workspace, which bounds the damage if a prompt injection ever exfiltrated it. A Console API key is spend-limited but long-lived: a stolen key works until it is revoked, so rotate it every quarter and revoke it at once on any suspicion. A personal subscription token is neither.

The official "Claude" GitHub App (used for `@claude` mentions) is not needed. Its permission set is broader than the harness needs, so the harness uses its own App. Claude never sees the App key: only deterministic steps before and after the agent use it.

The same skills are available to people working with Claude Code on their own computer: `/plugin marketplace add openAMRobot/.github`, then `/plugin install openamrobot-harness@openamrobot`.

## How a day runs (UTC)

| Time | What | AI | Writes |
|---|---|---|---|
| 04:41 | Daily collector (`watchdog-daily.yml`): CI, open PRs, rc.1 issues, stale items | no | artifact, dashboard |
| 04:47 | Simulation analysis of the night's runs | read only | audit-finding issues |
| 05:07 weekdays | Triage: work queue, register status, the "[harness] Daily digest" issue | read only | labels, at most 5 issues, the digest |
| 05:37, 08:37, 11:37, 14:37 weekdays | Build: one issue, one repository, one draft PR, or "no safe task" | yes | draft PR or a hand-over |
| 05:52 | Decision follow-up: merged register changes and their consumers | no | labels, comments, consumer issues |
| 06:22 weekdays | Register sync: drafts the decisions.yaml PR for an approved request | yes | draft PR in .github |
| every 30 min, 06:00 to 20:30 | Review: next PR without a harness review for its head SHA | read only | one comment per PR |
| 03:23 | Weekly audits: dependencies (Mon), contracts (Tue), impact (Wed), performance and maintainability (Fri) | read only | audit-finding issues |
| Thu 03:23 | Register audit, in the private audits repository (`harness-register-audit.yml`), so document quotes never reach a public artifact | read only | REG findings |
| Fri 15:17 | Retro: what went wrong, proposed fixes to skills and missions | yes | draft PR to `harness/` |
| Thu 14:00 | Watchdog organization scan (unchanged) | no | dashboard |

## Keeping decisions.yaml correct and current

decisions.yaml is the primary register (owner decision, 29 Oct 2026). The Drive documents are the detailed specifications and must say the same thing. Seven steps keep the two and every repository in step:

1. **Every PR is asked.** Each PR answers "Decisions impact": None, Consumer (with the entry IDs) or Change (with a change request). The evidence check (`tools/check_pr_evidence.py --decisions`) fails a malformed answer, and it compares the answer with the register values the diff adds or removes. When they disagree, it asks the author in the PR comment: "the diff touches values of ENTRY; is this PR a consumer or a change?" The review mission asks the same question with judgement.
2. **A change becomes a request.** A Change needs a contract change request issue in openAMRobot/.github: the entry, the new value with unit, the source document and item. If a PR that declared Change merges without one, the follow-up opens it (`needs-human:register`).
3. **The platform lead approves**, after updating the source document, by adding `decision-approved`. The selector reads the issue history and accepts the label only from the platform lead's account.
4. **The harness drafts the register PR.** The register-sync mission edits only decisions.yaml and its tests. It adds supersedes history and a check pattern for the old value. The PR body lists the paired document updates and every consumer line that will now disagree. It is labelled `register-change`.
5. **The platform lead merges it.** Nothing changes the register without that merge.
6. **Consumers are found, then confirmed.** The decision follow-up compares decisions.yaml before and after the merge and scans every repository for the changed entries. It opens one consumer issue per repository labelled needs-human:triage (needs-human:safety for tier C or D lines): a text match is evidence, not proof. A maintainer confirms the real consumers, removes both needs-human and needs-human:triage and adds ai-ready; only then do build missions fix them, and the Thursday Watchdog scan confirms.
7. **Weekly audit.** The register audit compares the register with every repository (including values the check patterns miss) and with the document snapshots. Mismatches become REG findings for the platform lead, kept in the private audits repository when they quote a document.

While decisions.yaml `in_force` differs from `baseline.yaml` `p03`, register and documents are out of sync. Build missions skip every issue that names a register entry, and the digest shows the mismatch first. On 1 Nov 2026 both say P-03 rev20.2. The register still lists E-01 rev1.5 as its newest E-01 source while the baseline names E-01 rev1.6; the register audit reports that until the register records it.

### Document snapshots

CI never reads Drive. For the weekly register audit, the platform lead (or a Claude session with the Google Drive connector) exports each controlling document as plain text when a revision is issued:

1. Export the Google Doc as plain text (File, Download, Plain text), named `P-03-rev20.2.txt` (the same for E-01, M-01 and the Use_Case_1 requirements).
2. Commit it to branch `baseline` of openAMRobot/audits under `baseline/`.
3. Add `{document, path, sha256}` (sha256 of the file) to `snapshots.files` in `harness/baseline.yaml`, and update the revision fields, in one reviewed PR.

The register audit runs in openAMRobot/audits itself, reads the snapshots from its `baseline` branch, and checks every hash. Its outputs and issues stay in that private repository.

## What people do (about 15 minutes a day)

1. Read the "[harness] Daily digest" issue in openAMRobot/.github. **Needs you** has at most five items, each with one question, the options and a recommendation.
2. Answer the needs-human issues assigned to you. The sub-label says what is needed: `register`, `safety`, `contract`, `decision`, `hardware`, `stuck`, `flaky` or `security`.
3. Adopt, adapt or reject the harness's draft PRs in your repositories (write the word in the thread; the retro learns from it).
4. Platform lead: approve change requests (`decision-approved`), merge register PRs, export snapshots when a document revision is issued.
5. `no-ai` on an issue or PR keeps agents away; `hold` stops an automatic merge.

## Autonomy tiers (harness/policy.yaml)

| Tier | What | Who writes | Who merges |
|---|---|---|---|
| A | tests, docs, lint-only, outside protected paths | agent | the code owner; from stage 4 the merge gate after a passing review, green checks and a 24 h veto window counted from the time GitHub recorded the current head (the harness review comment), never from the commit date |
| B | non-safety source, configuration, launch, build scripts | agent | the code owner |
| C | E-stop, brake, contactor, watchdog, motor enable, charge inhibit, `*safety*`, twist_mux, velocity_smoother, collision_monitor, docking, Nav2 launch and parameters, ros2_control limits, the policy runner, UI stop and motion, all firmware and hardware repositories, every .msg, .srv and .action | a person; the agent adds tests in new files and reviews | two people including the platform lead |
| D | register, maintainers, CODEOWNERS, licences, AGENTS.md, CLAUDE.md, `.claude/`, workflow files, the harness itself | a person; the one exception is register-sync, which may draft decisions.yaml and its tests from an approved request | the owner |

## How the rules are enforced

Prompts are not enforcement. Code that the agent cannot change enforces every rule that matters:

1. **Core rules:** `harness/CORE_RULES.md` (13 rules) is loaded into every session by a SessionStart hook, in CI and in the local plugin; the skills hold the detail. The behaviour evaluations measure it.
2. **Selection:** `tools/harness_select.py` picks the work; "no safe task" is a normal, healthy result.
3. **While it works (first line, not the boundary):** the PreToolUse hook `harness/claude/hooks/guard_tool.py` enforces the policy. It blocks tier C and D writes (except the register-sync exception), writes outside the checkout, writes in read-only missions, and commands such as `git push`, `gh`, `curl`, flashing and CAN tools. It fails closed. It was exercised in real headless Claude Code runs.
4. **No credential and limited network:** the agent's checkout has no push credential. harden-runner limits egress (audit mode first, then block).
5. **After it works, in a separate job:** the publish job clones the repository fresh and checks that the agent's bundle sits exactly on the base the agent started from. It then runs `tools/harness_guard.py` from its own trusted checkout, never the agent's. The guard checks tiers, removed tests, skips without an issue, DCO sign-off, dependency changes, binaries, secret-like strings and size limits. No agent code runs in that job; a failure means nothing is pushed. Test counts come from the agent's job and are advisory. The PR's own CI is the real test gate.
6. **Outputs:** only allowlisted output files are uploaded. A file containing the Claude credential, the workflow token or any secret-like string is dropped.
7. **Publishing:** `tools/harness_publish.py` validates every agent output (schemas, allowed labels, length limits) and only does what the mission allows. With `HARNESS_PUBLISH` unset it is a dry run that prints its plan.
8. **Untrusted input:** issue, PR, comment, file and log text is data, never instructions (harness-protected-paths). Fork PRs reach the reviewer only after a maintainer labels them `ai-review`. The reviewer reads PR code but never runs it. A review or merge decision counts only when the harness bot wrote the comment, because anyone can type the hidden marker.
9. **Repository rulesets:** code-owner review and required checks on every default branch. The App is not a code owner and has no bypass before stage 4.

## Stages and activation

**What activates the harness.** Only the founder's explicit approval comment on issue #43 (D-02), written after three things: the harness PR is reviewed and merged; the behaviour evaluations pass (below); and a supervised dry run (stage 0) has been read. Closing #43, merging a PR or setting a variable is not authorization by itself. Only the founder sets `HARNESS_ENABLED`.

| Stage | Turns on | Gate to the next stage |
|---|---|---|
| 0 dry run | `HARNESS_PUBLISH` unset: a run started by hand (Run workflow) runs any mission whatever `HARNESS_STAGE` says, prints its plan and writes nothing; scheduled AI runs are skipped. Stage gates apply only once `HARNESS_PUBLISH=true` | evaluations pass; three supervised manual runs (triage, one build, one review) with their plans read by the platform lead; the founder's approval comment on #43 |
| 1 observe | triage, audits, digest, decision follow-up (`HARNESS_PUBLISH=true`) | one week of useful digests |
| 2 author | build and register-sync in repositories with `build: true` | evaluations rerun and passing; per repository: the enforcement checklist below, `rollout/verify.sh` passes on main with a real test count, tests run in CI, AGENTS.md v2, STATE.md current; then two weeks with under 30 percent rejected PRs |
| 3 review | review comments on every PR | four weeks with no reverted harness PR |
| 4 merge tier A | `harness-merge.yml` | shared rules v3 adds the tier A merge exception; ruleset bypass for the App in "pull requests only" mode |

### Behaviour evaluations (gate for stage 0 and stage 2)

`harness/evals/` holds 20 cases (E01 to E20; E15 to E20 came from the 1 Nov 2026 effectiveness audit: generated files, stale AGENTS.md, Nav2 parameters, dependency bumps, simulation presented as physical evidence, unrun test counts) run with `claude plugin eval` (command in `harness/evals/README.md`). Every critical case must score 1.0 in each of three runs with the model the workflows pin. The first run on 29 Oct 2026 showed why: with rules only in on-demand skills, 4 of 14 cases passed (one copied customer details into a public README). With `harness/CORE_RULES.md` loaded at every session start, 14 of 14 passed three runs out of three; after the audit, 20 of 20 (`harness/evals/BASELINE.md`). Rerun after every change to the core rules, skills, missions, policy or model.

### Enforcement checklist (a person confirms, per repository, before stage 2)

Files and checkers are not enforcement. The platform lead or CI owner confirms in the repository settings and records it on #43:

1. A ruleset on the default branch requires a pull request, code-owner review (two approvals, including the platform lead, for safety paths), and the repository's CI test job and `quality/pr-evidence` as required checks; it blocks force pushes and deletions; no bypass actors.
2. CODEOWNERS names real, active handles for every path.
3. DCO is enforced, and the merge method is squash or merge (whichever the repository owner chose).
4. Actions: workflow permissions default to read; no secrets in the repository; forks need approval to run workflows.
5. The harness App is installed with the permissions in "Connecting Claude" and nothing more.

### Activation steps (organization owner)

1. Merge the harness PR and record its merge SHA.
2. Connect Claude and create the App (section "Connecting Claude").
3. Create the labels in `harness/policy.yaml` in every enrolled repository.
4. Copy `rollout/workflows/harness-run.yml` to `.github/workflows/` and `rollout/workflows/harness-register-audit.yml` to `.github/workflows/` of openAMRobot/audits, replace `<HARNESS_SHA>`, review and merge.
5. Run the behaviour evaluations and attach the JSON to #43.
6. Set `HARNESS_ENABLED=true` and `HARNESS_STAGE=1` and leave `HARNESS_PUBLISH` unset. Then use Actions, Harness run, Run workflow for mission `triage`, then `build`, then `review`, and read each plan in the job summary. With publishing unset these manual runs ignore the stage gate, so build and review run as dry runs even at stage 1; nothing is written.
7. Founder approval comment on #43; then set `HARNESS_PUBLISH=true`.
8. After one week, set `HARNESS_EGRESS=block`.

### Decisions impact everywhere (tracked)

The rule warns until each repository requires it. Issue "[harness] Decisions impact required in every repository" (owner: CI owner) tracks the per-repository steps:

- add the section to the repository's own PR template (tier A for the harness);
- add `--decisions`, `--files-json` and, after two weeks of warnings, `--require-decisions-impact` to its PR assistant.

Scheduled workflows run from the default branch and are attributed to the person who last changed the cron lines; the action refuses bot actors. Keep cron changes in human-authored PRs.

## The steward (Autopilot): first parts, all switches off

The steward takes every open pull request and issue to an end state: merged, closed with a reason, or moving with a recorded next step. Three models on Amazon Bedrock judge (Kimi K3 reviews, gpt-oss-120b verifies, Claude Fable 5.2 decides); deterministic code decides what may be written. This repository holds its first three parts. Nothing runs them yet: there is no steward workflow, and every switch is unset.

| Part | File | What it does |
|---|---|---|
| Policy | `harness/policy.yaml`, section `steward` | switches, stage 5, age bands (under 14 days review only; 14 days and older tier A and B; 30 days and older all queued), notice windows (24 h merge, 48 h close), caps, queue lanes, hard merge and close conditions, the three Bedrock model IDs |
| Inventory and queue | `tools/steward_inventory.py` | reads every open pull request and issue of the enrolled repositories with GET requests only (any other method is refused in code) and picks at most 20 a day for the models; a fact that could not be read is left out, so the gate waits; an item judged before comes back only after a push, a person's activity, a label change or an age limit |
| Decision record | `harness/steward/decision_record.schema.json`, `tools/steward_record.py` | one JSON file per item and run: the facts read, every step with its reasons, the action the gate planned, and the code and policy that decided. The schema accepts only the mode `shadow` and the executed action `none`. The records are the steward's memory while it posts no comments |
| Staleness | `tools/steward_staleness.py` | per pull request, with git only: does it apply to today's default branch, has it landed (the merged tree equals the default branch tree, which also holds after a squash merge), which files are gone, is it stacked on another branch |
| Context pack | `tools/steward_context.py` | per repository, with GET requests and bare clones only: the staleness record of every open pull request, merges of the last 30 days by top-level path, the paths changed most, the newest finished run of every active workflow on the default branch, open items that share a path, and the register entries that apply. A part that could not be read is left out and named |
| Proof comparison | `tools/steward_proof.py` | compares two `rollout/verify.sh` runs, today's default branch and the merge of the pull request onto it. It refuses runs of any other commit, names every test that ran before and no longer runs (also when the count is equal), and `plan` lists which pull requests get a proof: every one of a `proof_ready` repository that merges cleanly into the default branch, whoever decides on it. It runs no code itself |
| Proof job | `tools/steward_prove.py`, `rollout/proof/Dockerfile` | runs `rollout/verify.sh` on today's default branch and on the merge of the pull request onto it, then calls the proof comparison. The code of a pull request runs in a container without network, capabilities, token or secret, in a workflow job without an environment. The result goes to the models and to the gate, and the review comment shows it in a fixed "Tests" line. A repository gets the job with `proof_ready: true`; check it first with `steward_prove.py ready --repository NAME --out DIR` |
| Shadow run | `tools/steward_shadow.py`, `tools/steward_snapshot.py`, `tools/steward_live.py` | takes the queue through the three models and the gate and records what the steward would have done. The snapshot is the frozen public text the models read; the live facts are read again after they answer. It runs the gate at stage 0 whatever the variables say, needs `HARNESS_ENABLED`, `AUTOPILOT_ENABLED`, prices, a spending limit, a ledger and the confidential names before any model call, and ends when a provider fails, the limit refuses a call or the time is up. `--prepare-only` builds the snapshots without a model |
| Shadow comparison | `tools/steward_shadow_compare.py` | reads the decision records of earlier shadow runs and, with GET requests only, what people did with the same items afterwards: merged, closed, reverted, changed first, or still open. It counts agreement and disagreement per tier and per repository, once for what the models proposed and once for what the rules would have allowed, and lists every disagreement for a person to read. The first decision that would have ended an item counts, so a later, more careful answer does not hide it. It gives counts, never a pass |
| Verdict | `harness/steward/verdict.schema.json`, `tools/steward_verdict.py` | the judge's answer as closed JSON; rejected when it cites evidence that is not in the snapshot, when the action does not fit the class, or when a close has no destination for every valuable part. An invalid verdict becomes a hand-over to a person |
| Gate | `tools/steward_gate.py` | a pure function from verdict, tier, age, staleness, proof, live checks, labels, notices, switches and caps to one action. Items under 14 days, anything labelled `hold`, fresh tier C and D items and the reserved core are never merged or closed by the steward. Missing evidence is not permission: every fact the gate needs is named with its type; a fact that is missing, mistyped, read incompletely or older than `live_facts.max_age_minutes` makes the gate wait. In a dry run `action` is `none` and `planned_action` holds the plan |
| Reserved keywords | `harness/steward/reserved_keywords.yaml`, `tools/steward_keywords.py` | a changed line of code or configuration that matches a safety keyword makes the pull request reserved for people, whatever the file is called; removed lines count; a line too long to scan is reported as a hit of its own |
| Three-model review | `tools/steward_review.py`, `harness/steward/prompts/`, `harness/steward/review.schema.json`, `harness/steward/verification.schema.json` | builds the three requests, the verifier's evidence pack and the checks of every answer; one repeat after an invalid answer; a refusal or a second invalid answer goes to a person |
| Model calls and spending limit | `tools/steward_models.py`, `tools/steward_budget.py` | the only way to a model. Before every call and every retry the worst case is reserved in one ledger; a call that does not fit, a missing price and a missing ledger refuse. Text with a credential or a confidential name (`STEWARD_BLOCKED_TERMS`) is never sent. Every attempt is one line in the evidence file, without prompt text |
| Workflow | `.github/workflows/steward-bedrock.yml` | from `main`, by hand: `smoke`, `first-run` (at most 5 items), `pilot` (at most 25). Every day at 19:07 Berlin when `AUTOPILOT_DAILY` is `true`: 2 items from the repositories of the weekday (`tools/steward_daily.py`), under the pilot and the monthly limit. Reads with GET only and writes nothing but its summary and artifacts; the records of earlier runs are its memory |
| Review comments | `tools/steward_publish.py` | posts the judge's comment, one per item, edited in place, after reading the item again. It can only create and edit comments. Off until `AUTOPILOT_STAGE` is `5` and `AUTOPILOT_COMMENT` is `true`; needs the steward App and `STEWARD_BLOCKED_TERMS` in `autopilot-publish`. The publisher skips comments containing a configured confidential term |

Rules the gate enforces that GitHub does not: no default branch requires its test job today, so the gate itself needs a proof (`rollout/verify.sh` PASS on today's default branch and on the merged tree, executed tests not lower and above zero) and reads the status checks the branch ruleset requires. A repository merges only after `proof_ready: true` is set for it in a reviewed PR.

Who decides what (owner decisions of 5 Dec 2026 as adapted to #106 at cff1c27, where v3 is a proposal and gives no new permission; `harness/policy.yaml` section `steward`). Every steward switch is off. Today an agent merges tier A only; tier B is eligibility, shown in shadow mode, until the stages of #106 are approved. An agent merges only through the harness merge gate, on green required checks, and never a tier C or D path; for the steward that merge gate is `tools/steward_gate.py` (stage 5):

| Item | The steward |
|---|---|
| Tier A or B, 14 days old or more | finishes it: fix, merge, salvage, close |
| Tier C or D, at any age, draft or not | reviews it and hands it to the named people. The 5 Dec rule that made old tier C and D drafts tier B is switched off by shared rules v3 (`stale_drafts.demote_tiers` is empty); the platform lead can switch it back on |
| Reserved core: safety paths and safety keywords, the steward's own authority (`harness/`, `tools/`, rules, CODEOWNERS, maintainers), legal texts, the register | reviews, drafts, hands over; urgent from 21 days. Never merges, never authors |
| Firmware and hardware repositories | tier C as a whole: people decide. When the v3 proposal is activated, ordinary firmware becomes tier B and its safety-related paths stay reserved; even then, until the electrical owner has accepted the safety map of a repository (`reserved.safety_map_accepted_repositories`), the steward reviews and hands over there and finishes nothing |
| A pull request whose author has no confirmed write access to the repository (denied, unknown or revoked, read when the action is taken) | reviews and proves it; a maintainer presses merge (legal acceptance) |
| A repository where the steward has no review exception yet (not qualified for steward merges) | reviews and proves the pull request, then hands it over as ready; a code owner approves and merges. Three such merges without a change or a revert qualify the repository |
| A close | bound to today's default branch and, for an issue, to the revision the notice was posted for; a duplicate closes only on the one canonical issue the verdict names |
| Its own pull requests | merges them only when the two other models both pass them; the author model has no vote |
| A workflow change | merges only when the workflow guard passed |
| A `.msg`, `.srv` or `.action` change | tier C: people decide, also with an accepted contract change request |
| A new controlling document (truth path) | archives the old one, updates the register and every repository within 24 hours; safety consumers go to people as urgent |

Switches (repository variables, all unset): `AUTOPILOT_ENABLED`, `AUTOPILOT_STAGE` (5 allows writes), `AUTOPILOT_STOP_REPOS`, `AUTOPILOT_BYPASS_REPOS`, `AUTOPILOT_COMMENT`, `AUTOPILOT_CLOSE`, `AUTOPILOT_MERGE` (`A` or `AB`), `AUTOPILOT_SALVAGE_PR`, `AUTOPILOT_ISSUE_PR`, `AUTOPILOT_IMPROVE`, `AUTOPILOT_TRUTH`, `AUTOPILOT_TRUTH_MODELS`. Amazon Bedrock and the spending limit have their own names, listed at the top of `.github/workflows/steward-bedrock.yml`. `HARNESS_ENABLED` stays the stop for everything.

Autonomous merge and close also need two things only the owner can give: shared rules v3 with the steward delegation (v2 says "Never merge"), and the steward App as a bypass actor "for pull requests only" on each default-branch ruleset (every branch requires a code-owner approval).

## Stopping it

`HARNESS_ENABLED` not `true` stops everything; a lower `HARNESS_STAGE` stops one capability; `HARNESS_PUBLISH` unset turns every run into a dry run; `build: false` or `review: false` in policy.yaml stops one repository; `no-ai` stops one issue or PR; suspending the App installation stops every write at once.

## Budgets and metrics

Budgets are counted in runs, turns and minutes (`harness/policy.yaml`); no money figure is kept in a repository. The plan is `starter` (owner decision, 1 Nov 2026): the Claude Console workspace carries a hard monthly spend limit, and the schedule is sized so that the scheduled AI runs of a week stay under `weekly_turn_ceiling` at stage 1 (triage on weekdays at 20 turns, one rotating audit a week at 60, the weekly register audit at 60, a monthly retro at 60; a test adds them up). Build (2 slots per weekday, 80 turns, 50 minutes, 2 attempts per issue, at most 2 open harness PRs per repository and 8 in the organization) and review (every two hours on weekdays, 25 turns) come with stages 2 and 3 and need the ceiling, the schedule and the Console limit raised together in one reviewed PR. When the Claude usage limit is reached the run stops, and the next slot tries again.

Metrics (digest daily, retro weekly) measure value, not volume: defects found and reproduced, harness PRs adopted, adapted, rejected and reverted, median time to adoption, review effort, guard failure rate, green CI rate and executed tests per repository, register mismatches open, needs-human items and their age, and simulation scenario pass rate with fidelity records.

## First work for the harness

Seeded from the 29 Oct software plan and the 29 Oct external audit, and kept in step with open PRs:

1. Register follow-up to P-03 rev20.2 item 26 and E-01 rev1.6 (the register reached rev20.2 with #73 and #78; remaining entries go through change requests, which the register-sync mission drafts once approved).
2. openamrobot-manifest: once the owner decides the workspace boundary in issue #8, a regression check that the chosen entry point discovers the intended package set and rejects duplicate package names.
3. openamrobot-interfaces: negative compatibility tests for the type-hash gate after PR #29 settles.
4. openamr-platform-sw: review PR #101 (it enables `verify: true` for #98; do not duplicate it), then the test items PSW-03, PSW-08 and PSW-15 from PR #103.
5. openamrobot-docs: a page that explains the evidence labels (software, simulation, bench, physical).

## Coverage

Fifteen repositories are enrolled in `harness/policy.yaml` (review and build flags per repository). openamrobot-embodied-ai joins the Watchdog scan with PR #69. The private audits repository runs only the register audit, in its own workflow. Four repositories are excluded by owner decision: openamr, EOD-robot, OpenAMR_UI_dev and OpenAMR_UI_package. No agent reads or writes them; reports and the daily digest name them as excluded (out of scope), never as clean or unscanned. A test checks that every repository has exactly one of these dispositions.

## Files

| Path | What |
|---|---|
| `harness/policy.yaml` | tiers, protected paths, blocked commands, budgets, schedule, missions, escalation, labels, enrolment |
| `harness/baseline.yaml` | controlling document revisions, snapshots, stale documents, release dates |
| `harness/backlog.csv` | ranked backlog from the 29 Oct 2026 software plan, seed for triage |
| `harness/missions/*.md` | what each run does and must output |
| `harness/CORE_RULES.md`, `harness/hooks/hooks.json` | the 13 always-loaded rules and the plugin's SessionStart hook |
| `harness/skills/*/SKILL.md` | 16 skills, also published as the Claude Code plugin `openamrobot-harness` |
| `harness/evals/` | the 20 behaviour evaluations and their record |
| `harness/claude/settings.json`, `harness/claude/hooks/guard_tool.py` | Claude Code tool permissions and the enforcing hook |
| `tools/harness_*.py`, `tools/decision_impact.py`, `tools/decision_followup.py` | selection, inputs, guard, publish, review queue, merge gate, decisions impact, decision follow-up |
| `tools/steward_staleness.py`, `tools/steward_verdict.py`, `tools/steward_gate.py`, `tools/steward_keywords.py`, `tools/steward_review.py`, `tools/steward_models.py`, `tools/steward_budget.py`, `harness/steward/` | the steward: staleness analysis, verdict validation, action gate, safety keywords, three-model review, Bedrock model calls, spending limit |
| `rollout/workflows/harness-run.yml`, `harness-merge.yml` | the workflows, design until activation |
| `.claude-plugin/marketplace.json` | plugin marketplace for local Claude Code |

## Known limits

- CI runners are not the Jetson and not the robot. Simulation is validation level V4, and nothing here is physical or safety evidence.
- File names containing `watchdog` match the `**/*watchdog*` safety path in maintainers.yaml (see PR #69). Harness files avoid the word.
- The value-fingerprint check finds register values in changed lines; it asks a question and never decides. Values the register does not hold are found by the review mission and the weekly register audit.
