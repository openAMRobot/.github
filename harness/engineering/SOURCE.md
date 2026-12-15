# Source of the engineering registry

Source package: OpenAMRobot_Engineering_Steward_2.0_Review_2026-12-13 (private; not in any repository).
MANIFEST.sha256 of the package: sha256 c2c1e0fb79aee791f5853cd00802c3e10738b5402a2dff360ee1edc7bc1c7a45.
Verification: 141 of 141 listed files match their sha256; 0 file(s) present but not listed.
Imported on: 2026-12-13, by `tools/engineering_registry.py import` (regenerate with the same command and `--check` to compare byte for byte; the private redaction file is kept with the source package).

Status: every record is PROPOSED and unarmed (`registry_status: PROPOSED`, `enforcement: unarmed`).
Nothing here is a gate, a schedule, an installed skill or an approved value. decisions.yaml stays the only
register of approved values: a profile parameter that is APPROVED or DECIDED_NOT_SYNCED has `value: null`
and points to its decisions.yaml entry in `value_ref`, or says why in `value_withheld`.

## Counts

| Item | Count |
|---|---|
| existing requirements (Qaa-n) | 85 |
| existing rule-card checks | 96 |
| proposed rules | 238 |
| proposed rules, class hard_gate (unarmed) | 69 |
| proposed rules, class warning (unarmed) | 102 |
| proposed rules, class baseline_only (unarmed) | 55 |
| proposed rules, class research_target (unarmed) | 12 |
| existing indicators (K01 to K60) | 60 |
| proposed metrics | 218 |
| proposed metrics with a review baseline | 119 |
| proposed metrics NOT_MEASURED | 99 |
| profile parameters | 63 |
| profile parameters, APPROVED | 29 |
| profile parameters, DECIDED_NOT_SYNCED | 11 |
| profile parameters, DISPUTED | 4 |
| profile parameters, PROPOSED | 8 |
| profile parameters, UNVERIFIED | 11 |
| profile parameters quarantined | 16 |
| skills | 80 |
| missions | 45 |
| existing areas | 18 |
| records armed | 0 |
| crosswalk rows | 1917 |
| profile values pointing to decisions.yaml | 38 |

## Files

| File | Source file in the package |
|---|---|
| metrics/ai.yaml | metrics/AI.yaml (sha256 d585301d7928) |
| metrics/ci.yaml | metrics/CI.yaml (sha256 d746eb304dc8) |
| metrics/elec.yaml | metrics/ELEC.yaml (sha256 42c19ba7be9c) |
| metrics/existing_indicators.yaml | existing/existing_indicators.yaml (sha256 55945e58c9a1) |
| metrics/fw.yaml | metrics/FW.yaml (sha256 a4436803f0d1) |
| metrics/gt.yaml | metrics/GT.yaml (sha256 2a0c34f3a00b) |
| metrics/mech.yaml | metrics/MECH.yaml (sha256 6988dd0f7c16) |
| metrics/reg.yaml | metrics/REG.yaml (sha256 1d58b5280165) |
| metrics/ros.yaml | metrics/ROS.yaml (sha256 c1af7e1c2308) |
| metrics/std.yaml | metrics/STD.yaml (sha256 a1df561f92cb) |
| metrics/stw.yaml | metrics/STW.yaml (sha256 334dc6775ef5) |
| metrics/ui.yaml | metrics/UI.yaml (sha256 a2e370a723fe) |
| profile/openamrobot_2_0.yaml | profile/GT.yaml (sha256 bfadb7a93638) |
| rules/ai.yaml | rules/AI.yaml (sha256 5373cc935c00) |
| rules/ci.yaml | rules/CI.yaml (sha256 0dc6b0630d1b) |
| rules/elec.yaml | rules/ELEC.yaml (sha256 7c11ff5f745f) |
| rules/existing_areas.yaml | existing/existing_maturity_and_missions.yaml (sha256 e26093bbc094) |
| rules/existing_checks.yaml | existing/existing_checks.yaml (sha256 287b121a753a) |
| rules/existing_requirements.yaml | existing/existing_requirements.yaml (sha256 0a345ee610c9) |
| rules/fw.yaml | rules/FW.yaml (sha256 213c15f03eb8) |
| rules/gt.yaml | rules/GT.yaml (sha256 22d9828332c5) |
| rules/mech.yaml | rules/MECH.yaml (sha256 cd1ee6d18f15) |
| rules/reg.yaml | rules/REG.yaml (sha256 21972b18e3f0) |
| rules/ros.yaml | rules/ROS.yaml (sha256 18c14c8f2d3e) |
| rules/std.yaml | rules/STD.yaml (sha256 6822420ca279) |
| rules/stw.yaml | rules/STW.yaml (sha256 49e5d6513dad) |
| rules/ui.yaml | rules/UI.yaml (sha256 54d0ecd5e4d7) |
| skills_missions/missions.yaml | SKILLS_AND_MISSIONS.md (sha256 39d1368c1952) |
| skills_missions/skills.yaml | SKILLS_AND_MISSIONS.md (sha256 39d1368c1952) |
| crosswalk.csv | crosswalk/CROSSWALK_EXISTING_IDS.csv, crosswalk/CROSSWALK_COMPANION_FILE.csv, crosswalk/RETIRED_IDS.csv |
| schemas/*.schema.json | schemas/ of the package, patched (see below); skill, mission, area and file schemas written by the import |

## Transformations

- Records are copied field for field; IDs, classes, thresholds, baselines and NOT_MEASURED states are unchanged. Two fields are added to every record: `registry_status: PROPOSED` and `enforcement: unarmed`.
- Robot profile: `value` of APPROVED and DECIDED_NOT_SYNCED parameters is replaced by `value_ref` (decisions.yaml entry) and, where no entry holds the value, `value_withheld`. Conflict evidence is kept.
- Profile `applicability` is checked against the `variants` of the profile file, so the tool holds no robot constants.
- Skills and missions are parsed from SKILLS_AND_MISSIONS.md: one record per section, with the index entry and the IDs the section names (`references`).
- 8 imported line(s) quote a value that decisions.yaml contradicts (evidence of a dispute, a superseded issue or a proposal). The text is kept; the line above carries `decision-allow: <ID> <reason>` for the entry's reviewer: profile/openamrobot_2_0.yaml (BOM-ISSUE-IN-FORCE), profile/openamrobot_2_0.yaml (DRIVETRAIN), profile/openamrobot_2_0.yaml (DRIVETRAIN), profile/openamrobot_2_0.yaml (DRIVETRAIN), profile/openamrobot_2_0.yaml (DRIVETRAIN), profile/openamrobot_2_0.yaml (DRIVETRAIN), rules/existing_checks.yaml (BOM-ISSUE-IN-FORCE), skills_missions/skills.yaml (BASE-CONTROLLER-IO).

## Removed for publication

The package was written for a private review. Replaced in every imported string (occurrences):

| Category | Replaced | Replacement |
|---|---|---|
| application_name | 9 | Use_Case_1 |
| credential | 0 | [credential withheld] |
| drive_id | 20 | [ID withheld, private source] |
| email | 0 | [contact withheld] |
| internal_link | 0 | [internal link withheld] |
| local_path | 243 | [private workspace path] |
| person_name | 196 | role in brackets, for example [founder] |
| phone | 0 | [contact withheld] |

Not imported (held in the private package): evidence reports, source ledger, open questions, backlog, companion and ledger fragments, review report and plan. They carry internal document IDs, a chat channel ID, account and team names. Price scan of the imported text: 0 amounts.
