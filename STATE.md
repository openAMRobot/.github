# STATE

Read this file before any work in this repository and update it in the same PR as the work.
The PR evidence check fails when STATE.md exists and a PR neither updates it nor says
"no change" with a reason. Keep it under 60 lines; facts only, each with a date or SHA.

## Repository

- Type and lifecycle: governance, active
- Readiness: not recorded
- Owner role: platform-lead (decisions.yaml); ci-owner (tools/, workflows)
- Verification: `bash rollout/verify.sh`, `python3 tools/check_decisions.py --decisions decisions.yaml --maintainers maintainers.yaml --validate-only`, `python3 tools/check_agent_rules.py --canonical agent-rules/SHARED_RULES.md --file AGENTS.md`; last PASS on main not recorded here (file added 2026-11-01; branch rebased on ed98001)

## Register in force

- `in_force`: P-03-rev20.6, 2026-11-08 (branch decisions/2026-11-08-owner-decisions); P-03 rev20.6 item 30 records the Build 1 decision baseline of 8 Nov 2026 (D-01 to D-34); rev20.4 item 28 and rev20.5 item 29 enter the owner decisions of 2, 3 and 8 Nov 2026. P-03-rev20.2 was in force from 2026-11-01 (change request #77, merged 1678735)
- Canonical BOM: Issue 7.14 (BOM-ISSUE-IN-FORCE), from 2026-11-01; Issue 7.15 is the source of the public roadmap parts extract (openamrobot-docs #84), not canonical until the BOM owner confirms it (2026-11-10)

## Current work

| Work package | Branch or PR | Status | Next step |
|---|---|---|---|
| #77 | #78 (claude/optimistic-sagan-oqc2lu) | draft, rebased on ed98001 | owner review of the P-03 rev20.2 item 26 values and the OPERATOR-PANEL portrait change |
| P-03 rev20.1 | #73 | merged as ed98001 (2026-11-01) | none; its OPERATOR-PANEL portrait check is narrowed in #78 |
| harness activation | this PR | run workflow copied, pinned to 7175860 | founder approval on #43 |
| Profile 2.0 block | #81 | merged as d99264a (2026-11-04) | none; the LIFT register wording was already updated in #84 |
| Decisions of 3 Nov 2026 | #85 | merged as dafab0e (2026-11-04) | owner review: K1/K2 GX11CAC decided, rear power module, BMS side gap, FB-A/FB-B, receiver 15 mm gap, flag rod guide |
| P-03 rev20.4 (decisions of 8 Nov 2026) | decisions/2026-11-08-owner-decisions | open for owner review (2026-11-08) | owner review: in_force P-03-rev20.4, ZX80 55 mm lower, head camera 60 mm, receiver frame (no metal within 20 mm of the sides, 15 mm above), DOLD CAD, arch backing plate, new WIRING-ROUTING (slot defined, two lift cable openings, scoped check after review), P-03 rev20.6 item 30: LIFT fixing through the foot tabs 260 x 30 mm (D-20) and backing plate (D-21), COMPUTE Orin NX 8 GB on the Robotics 104 (D-01); review of 9 Nov 2026 (2026-11-10): one P-03-rev20.6 source, duplicate YAML keys rejected by the loader, WIRING-ROUTING cover-slot matcher narrowed (unless read per sentence), slot geometry enforced by openamrobot-docs slot_rule.py, BOM 7.15 recorded as the roadmap extract source, ROADMAP.md compute |
| #83 | #84 | merged as 5ed600e (2026-11-02) | none; the 2 Nov 2026 values are in force |
| Contributor agreement 2.0 | #95, #96 merged (2026-11-22) | activated 2026-11-22 18:05 UTC; CLA Assistant presents 2.0; evidence in CLA.md | each contributor accepts 2.0 on the next pull request; guardian consent for contributors under 18 |
| Profile robot prices (6 Dec 2026) | claude/profile-prices-2026-12-06 | draft PR | owner adopt; list plus 500 (NVIDIA cost), December founder price 20% off the new list |
| Contributor recruitment (6 Dec 2026) | claude/contributors-2026-12-06 | draft PR | owner adopt; profile Join the team section, compact support block, CONTRIBUTING start-here and full area table |
| Stale drafts OD-1/OD-2 plan (directive R3, 13 Dec 2026) | steward/r3-stale-draft-od1 | tools/steward_stale.py, tools/steward_stale.yaml, tests/test_steward_stale.py; report and plan only, proposed and inactive, no GitHub write, no policy or tier change | CI owner and platform lead decide whether to land the parameters in harness/policy.yaml and add a workflow |
| Steward (Autopilot), launch 1 | branch autopilot/launch-1 | draft: steward policy section, staleness analysis, verdict schema and validator, action gate, 76 new tests; no workflow, every switch unset (2026-12-05, base 5ce3f91) | owner review; then model adapters, proof job, publisher and the steward workflow |
| Steward, launch 2 (owner decisions of 5 Dec 2026) | branch autopilot/launch-2, on top of launch-1 | draft: firmware and hardware tiered by path, drafts of 21 days treated as tier B, reserved core, safety keyword guard, own-work and outside-author rules, rc.2 freeze, monthly budget, Bedrock model calls with mocked transport (2026-12-05) | owner review of `harness/policy.yaml` section steward; first real model call in the access test |
| Steward, launch 3 (outside final check of 6 Dec 2026) | branch autopilot/launch-3, on top of launch-2 | draft: the gate waits on missing, mistyped, incomplete or stale facts; write access only on positive evidence read at action time; merge and close bound to today's default branch; issue notice bound to the issue revision; a duplicate bound to the named canonical issue; a dry run returns action none; a line too long to scan is reserved; firmware and hardware are handed over until their safety map is accepted (2026-12-06) | review by the CI owner and the electrical owner |
| Steward, adapted to shared rules v3 (#106, 7 Dec 2026) | local branch steward/v3-adapted, on top of #106 | draft: no tier C or D draft is demoted (agents never merge tier C or D); hardware repositories tier C as a whole; ordinary firmware, robot model, launch and contracts tier B, contracts still only with an accepted change request; UI motion code and Nav2 command-path nodes tier B for agents but reserved for the steward; the seven new safety paths of maintainers.yaml reserved (2026-12-11) | #106 merged first; then the three steward pull requests are rebased onto main |
| Steward part A: inventory, queue, decision record, context pack, proof comparison (shadow mode) | local branch steward/part-a, on top of steward/v3-adapted | draft: 63 new tests; inventory and context pack read all 15 repositories (2026-12-12), proof comparison tried on one local merge of this repository. Not verified: verify.sh on the 15 default branches, so proof_ready is true only for this repository | proof runs on the 15 default branches in a clean Linux runner; then the shadow run that calls the models and the gate |
| Steward shadow run | local branch steward/part-a | draft: snapshot, live facts, orchestration and report, tested with invented model answers; the 20 items of the 2026-12-12 queue were prepared from live data (about 335,000 tokens). Tier text of the model prompts brought to shared rules v3. Not verified: any real model call, the judgement of the models, rule cards (Prompt F, not built), a proof inside the run | AWS access test; then the first real shadow run |
| Steward shadow comparison | local branch steward/part-a | draft: compares shadow decisions with what people did; tested on a fake history, and the reading of outcomes checked on 8 finished items of the live repositories with invented decisions (2026-12-12). Not verified: any real decision, because no model has judged yet. No threshold for "good enough" is set | the first real shadow run; then the owner sets how much evidence switches tier A on |
| Steward, synced to #106 at cff1c27 (v3 as a proposal) | local branch steward/on-106-cff1c27 | draft: effective tiers of #106 taken over: firmware repositories, launch files, robot model, docking and contracts are tier C again, so the steward hands them to people; the model prompt lists the same tiers; tests show the steward guards also hold when v3 is activated (2026-12-13) | #106 merged first |
| Steward, three-model review connected to the model calls on main | steward/connect-review | draft PR: the content of steward/shadow-mode on top of main, without #106; the review goes through the one call path with the spending ledger; the workflow runs the shadow review; rehearsed on live items with invented model answers (2026-12-14). Not verified: any real model answer, OIDC, S3 | CI owner review; then S3 ledger, prices, confidential names and `AUTOPILOT_ENABLED`; then smoke and first-run |
| Release milestones (owner plan of 30 Nov 2026) | register/2026-11-30-release-milestones | draft PR (2026-12-28, base d40ea23): RELEASE-MILESTONES with M1 8 Jan 2027, M2 15 Jan 2027, v2.0.0 target 22 Jan 2027 (at the latest 29 Jan 2027); source owner-plan-2026-11-30; new check for v2.0.0 tied to the replaced December date; quality standard and profile dates follow | platform lead approves; overlaps #105 (RELEASE-MILESTONES) |
| COLOUR-SCHEME (Product Owner decision of 14 Dec 2026) | claude/eloquent-archimedes-v1fmlf | draft PR: decisions.yaml entry and source PO-decision-2026-12-14, pattern test; decided, enters the hardware package with the next run (rev23 drawings and BOM keep the old finishes) | platform lead adopt; consumers: openamrobot-docs finish.json, platform-sw and upperbody-sw visual materials (same branch) |
| rev23 decisions of 13 Dec 2026 (change request #116) | #115 (claude/eloquent-archimedes-v1fmlf) | draft: COMPUTE variants A/B, NAV-LIDAR mount to history, 7 new recorded and 5 open entries, source rev23-issue2-2026-12-13, tests (2026-12-14) | platform lead and electrical owner adopt; consumers docs #139, platform-sw #246, upperbody-sw hardware/rev23-frames |
| Manual charging only (owner rulings of 27 Dec 2026) | register/2026-12-27-manual-charging | draft PR (2026-12-28, base d40ea23): CHARGING, DOCK-NO-CONTACTS, SHARED-BASE, BATTERY-PLACEMENT; source owner-decisions-2026-12-27; new check for wireless charging or WCM-500 presented as current; PWR-019 is the SB50 inlet and no longer flagged; public package offer aligned with the manual-only ruling and covered by a regression test; branch refreshed from main 23eba01 on 29 Dec; KCHG, start and fault lines and PNOZ supply lines unchanged | electrical owner approves CHARGING and rules on the KCHG lines; platform lead approves the others; merge after openamr-platform-hw #56 and openamrobot-docs #155; overlaps #105 (CHARGING) |
| PLATFORM-PIN | #74 | pin 131e500fc4e5afc9f648cbd7dbf5b416280761fb (2.0 base, P-03 rev20.1 item 25 D7), validated by openamr-upperbody-sw #21; merged with this PR (2026-11-01) | none; touches decisions.yaml only |

## RC.2 ownership handoff

The 7 December decision recorded in #107 assigns CI, release and QA to
`KARTHIKEYAN124`. Watchdog workflow-policy findings and audit prefixes
`CI` and `PR` resolve through `ci-owner` and will route to this account
when the updated maintainer map is deployed.

The maintainer map names the electrical owner and platform lead for both
firmware repositories. The repositories' own CODEOWNERS files and effective
GitHub permissions are separate rollout checks.

## Decisions this repository implements

This repository holds the register (decisions.yaml) and its checkers; it implements no robot values.

Steward parse-failure receipts use fixed labels for known wrappers and a generic label for other tags.

Steward normalizes omitted quotes on rejected or unverifiable findings and sends malformed checked values to schema validation.

Steward retries busy model providers after 15 and 45 seconds. Paused and over-budget
judge steps leave the item eligible. Verifier structured output remains opt-in pending
a live Bedrock schema check.

The Steward gate waits on human feedback at or after the snapshot second,
including edits to issue and inline comments.

Steward prompts hand major and blocker correctness claims to a person when
caller or input evidence is missing. Safety, motion and contract findings are
outside that reachability rule.

The Steward checks title and description revisions from inventory through
snapshot and live gating, including same-head pull request edits.

The scheduled Steward validates a positive monthly cap and the pilot cap before
AWS credentials are requested. Manual pilot runs also require their own cap.

The opt-in Steward publisher filters rendered comments against the confidential-term
list and checks item freshness after resolving the comment to edit.

Hosted Steward proof runs cap checkout and temporary storage. A failed proof download
leaves the review running without proof.

Steward reports proof results only when the proof matches the reviewed head and fetched
default branch. Otherwise the comment reports NOT RUN for the current merge.

## Known gaps

- Safety-path register updates (precharge fitted, K1/K2 decision 2 Nov 2026) left to the electrical owner; SAFETY-CHAIN-IO unchanged since 71c439e; SAFETY-PROCUREMENT changes only the second E-stop position (#83, 2026-11-02)
- "Chest E-stop" wording retirement (P-03 rev20.2 item 26) not recorded; it belongs to SAFETY-PROCUREMENT

## Not verified

- Register values of 27 Dec 2026 against the owner's decision record (held outside any repository; not entered in P-03), since 2026-12-28
- Register values against the P-03 rev20.2 source document (held outside any repository), since 2026-11-01
- Scans of consumer repositories against the new patterns, since 2026-11-01
- Register values of 2 Nov 2026 against the owner's decision record and P-03 (not yet entered there), since 2026-11-02
- Milestones against the owner plan of 30 Nov 2026 (held outside any repository; not entered in P-03), since 2026-12-28
- tools/steward_stale.py against live PR data (fixtures only), since 2026-12-13
