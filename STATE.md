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
| Steward 2.0 registry as data (R3, 13 Dec 2026) | steward/r3-registry-import | local commit, not pushed | owner review: harness/engineering (238 rules, 218 metrics, 63 profile parameters, 80 skills, 45 missions, existing 85/96/60, crosswalk), all PROPOSED, 0 armed; location vs harness/steward (OQ-REG-03); `python3 tools/engineering_registry.py validate harness/engineering` |
| PLATFORM-PIN | #74 | pin 131e500fc4e5afc9f648cbd7dbf5b416280761fb (2.0 base, P-03 rev20.1 item 25 D7), validated by openamr-upperbody-sw #21; merged with this PR (2026-11-01) | none; touches decisions.yaml only |
| Steward 2.0 model layer (R3, 13 Dec 2026) | steward/r3-model-adapters-budget | draft PR | owner adopt (ci-owner, steward-owner); AWS role, models and environment autopilot-models exist (13 Dec 2026); still needed: S3 ledger object with access for the role, `STEWARD_PRICES_JSON`, `STEWARD_LEDGER_S3`; then one smoke run |
| Spending limit of the model layer | steward/fix-spending-limit, on top of the branch above | draft PR | a missing ledger, an answer without token counts, cached tokens and hidden library retries no longer escape the limit; first-run and pilot limits on one ledger; tested with a fake provider only | CI owner review; then combine with steward/shadow-mode |

## RC.2 ownership handoff

The 7 December decision recorded in #107 assigns CI, release and QA to `KARTHIKEYAN124`. Watchdog workflow-policy findings and audit prefixes
`CI` and `PR` resolve through `ci-owner` and will route to this account when the updated maintainer map is deployed.

The maintainer map names the electrical owner and platform lead for both
firmware repositories. The repositories' own CODEOWNERS files and effective
GitHub permissions are separate rollout checks.

## Decisions this repository implements

This repository holds the register (decisions.yaml) and its checkers; it implements no robot values.

## Known gaps

- Safety-path register updates (precharge fitted, K1/K2 decision 2 Nov 2026) left to the electrical owner; SAFETY-CHAIN-IO unchanged since 71c439e; SAFETY-PROCUREMENT changes only the second E-stop position (#83, 2026-11-02)
- "Chest E-stop" wording retirement (P-03 rev20.2 item 26) not recorded; it belongs to SAFETY-PROCUREMENT

## Not verified

- Register values against the P-03 rev20.2 source document (held outside any repository), since 2026-11-01
- Scans of consumer repositories against the new patterns, since 2026-11-01
- Register values of 2 Nov 2026 against the owner's decision record and P-03 (not yet entered there), since 2026-11-02
- Steward Bedrock adapters against a live endpoint: no AWS credential in the authoring session (13 Dec 2026); only a fake client was exercised. The S3 ledger was tested with an in-memory conditional-PUT fake, not real S3.
