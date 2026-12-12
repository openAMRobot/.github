# Governance, licensing and IP audit of github.com/openAMRobot

Audit date: 12 December 2026. Read-only audit. Nothing was changed in any repository, no pull request, issue, comment or review was created, and no setting was changed. The only write is this branch.

How it was done: all repositories were listed through the GitHub API with the owner account BotshareAI; the 15 public in-scope repositories were shallow-cloned (default branch, history since 12 September 2026); the private repository audits was read file by file through the API. Settings, rulesets, collaborators, the last 20 pull requests of each repository with their checks, and the default-branch commits since 13 September 2026 were read through the API. File checks were run by scripts on the clones; each finding below was checked against the file it names.

What this public copy leaves out on purpose: this report sits in a public repository. Three Blocker findings (CNF-001 to CNF-003) describe confidential material that can still be reached from public repositories; their text is withheld here until the owner has contained them. For one history finding and for the list of accounts without two-factor authentication, the files, commits and handles are withheld. All of it was handed to the owner in a private annex on the same day. The Use Case 1 partner name and secret values are never written.

## 1. Executive summary

**Verdict: the licence base is sound, but the organization is not yet in a state that protects the IP position. Four Blockers must be closed before anything else.**

What is sound. All 15 public LICENSE files carry the canonical MIT, CERN-OHL-P-2.0 or CC BY 4.0 text. The contributor agreement texts of version 2.0 (individual, corporate, guardian consent) are complete and match the agreed model. DCO and the agreement check are required checks on every public repository. No secret was found in the trees or in the history since 12 September 2026. No GPL, AGPL, share-alike or non-commercial material is committed. OpenArm software is used as a pinned, unmodified dependency.

What is not. (1) Confidentiality: three Blockers; confidential material can be reached from public repositories (text withheld from this copy, see the note above). (2) One modified LGPL file sits inside an MIT package and went out with rc.1. (3) Access: a second owner and four more accounts hold admin or maintain rights, two-factor authentication is not required and half of the members have none, and the owner account bypassed review on 100 of 176 sampled merges. (4) The safety-path rule is worded in contradictory ways and enforced nowhere: no CODEOWNERS file has a safety-path rule, and an agent pipeline produced safety firmware on a public branch under a human identity. (5) The governance documents do not yet say who owns what, how maintainers change, which licences and dependencies are allowed, or that the Botshare name is protected.

Counts by severity:

| Severity | Count |
|---|---:|
| Blocker | 4 |
| High | 27 |
| Medium | 83 |
| Low | 72 |
| Total | 186 |

Top 10 issues:

| # | Findings | Severity | Issue |
|---:|---|---|---|
| 1 | CNF-001, CNF-002, CNF-003 | Blocker | Three findings on confidential material that can be reached from public repositories. Withheld from this public copy until contained; the owner has the full text. |
| 2 | TPD-001 | Blocker | A modified copy of a slam_toolbox launch file (LGPL-2.1) sits in an MIT package of openamr-platform-sw without notice and is part of the commit pinned for rc.1. The approved exception covers slam_toolbox only as a separate, unmodified package. |
| 3 | ORG-001, ORG-002, ORG-003 | High | Access is wider than the rule: a second organization owner who is not a maintainer, admin or maintain rights for four more accounts, no two-factor requirement, and 15 of 30 members without two-factor authentication. |
| 4 | SEC-001, CON-001, ORG-004 | High | Review and DCO can be bypassed and are bypassed: 100 of 176 sampled merges had no independent approval, 16 had a failing DCO check, 20 commits on public default branches have no sign-off, and Actions may approve pull requests with a write token. |
| 5 | SEC-003, CON-004, CON-003 | High | AI agents and the safety rule: an agent pipeline with a "safety draft" switch produced safety firmware on a public branch, agent commits are signed off under a human identity, and 36 commits on default branches carry a DCO sign-off from an AI or bot identity. |
| 6 | ORG-007, SEC-004, SEC-005, SEC-006, SEC-007, SEC-008, SEC-010, SEC-002 | High | The safety-path rule is written in contradictory ways and is not enforced: no CODEOWNERS file in any repository has a safety-path rule, the firmware and safety owner is named in one catch-all rule only, and the workflow that would check it is installed nowhere. |
| 7 | ORG-008, ORG-006, ORG-005, ORG-009 | High | Org-level documents: GOVERNANCE.md has no roles per area, no procedure for maintainers, no licence or dependency policy and no release model; the trademark policy does not name Botshare; SECURITY.md gives no private channel; one wildcard CODEOWNERS line lets two non-maintainers approve changes to the agreement texts and LICENSE. |
| 8 | TPD-003, TPD-002, TPD-005, TPD-004 | High | Third-party material without the required notices: OpenArm meshes (Apache-2.0) are redistributed in openamrobot-docs with no licence text or copyright notice, the legacy Teensy build links LGPL code statically, and supplier CAD models are published inside the CERN-OHL-P-2.0 assembly without source or terms. |
| 9 | CNF-004, SEC-018, SEC-020, ORG-011 | High | The private repository audits: it holds the Use Case 1 partner name in a deny-list that all 30 members can read, and it runs agent workflows with an AI provider key and the harness App key without branch protection or CODEOWNERS. |
| 10 | CON-005, LIC-001, LIC-002, LIC-003, LIC-012, CON-002 | High | Licence and process hygiene: openamr-platform-hw tells contributors their work is MIT although the repository is CERN-OHL-P-2.0, the copyright line has seven forms, no repository has a REUSE mapping, SPDX headers are at 0 percent in seven repositories, and 185 of 208 recent pull requests came from branches inside the organization instead of forks. |

## 2. Scope

The organization has 20 repositories (19 public, 1 private), listed through the API on 12 December 2026 at 01:58 UTC. 16 are in scope.

| Repository | Visibility | Default branch | HEAD audited | GitHub-detected licence | Size (kB) | Last push |
|---|---|---|---|---|---:|---|
| .github | public | main | b3002a1 | CC-BY-4.0 | 1344 | 2026-12-11 |
| audits | private | audit/2026-09-28 | tree of 12 Dec 2026 | none | 183355 | 2026-12-04 |
| openamr-platform-fw | public | main | bb03151 | MIT | 3752 | 2026-12-11 |
| openamr-platform-hw | public | main | 54ebd60 | CERN-OHL-P-2.0 | 188243 | 2026-12-06 |
| openamr-platform-sw | public | main | d9fa32d | MIT | 21934 | 2026-12-10 |
| openamr-upperbody-fw | public | main | 8f60a4e | MIT | 295 | 2026-12-07 |
| openamr-upperbody-hw | public | main | 464e3bc | CERN-OHL-P-2.0 | 1061 | 2026-12-06 |
| openamr-upperbody-sw | public | main | 59fa067 | MIT | 58558 | 2026-12-11 |
| openamrobot-comm | public | main | a332dcc | MIT | 30 | 2026-11-29 |
| openamrobot-docs | public | main | 4121277 | CC-BY-4.0 | 312654 | 2026-12-11 |
| openamrobot-embodied-ai | public | main | 5a08ccd | MIT | 1789 | 2026-12-12 |
| openamrobot-interfaces | public | main | 3e2bee2 | MIT | 338 | 2026-12-07 |
| openamrobot-manifest | public | main | 9681daf | MIT | 134 | 2026-12-10 |
| openamrobot-manipulation | public | main | 13565a5 | MIT | 177 | 2026-12-06 |
| openamrobot-release | public | main | b1bbe45 | NOASSERTION | 221 | 2026-12-09 |
| openamrobot-ui | public | main | e3fe82f | MIT | 108669 | 2026-12-11 |

Excluded:

| Repository | Reason |
|---|---|
| openamr | Named in the exclusion list; topic "legacy"; description says legacy monorepo |
| EOD-robot | Archived; named in the exclusion list; description says legacy |
| OpenAMR_UI_dev | Archived; named in the exclusion list |
| OpenAMR_UI_package | Archived; named in the exclusion list |

Limits of the scope: default branches only (other branches were looked at only where a finding needed it); history since 12 September 2026; the last 20 pull requests per repository for merge checks and all pull requests since 22 November 2026 for agreement status. For the private repository audits the tree and the commit patches since 13 September 2026 were read; findings on it are worded without quoting its content.

## 3. Repo matrix

OK means the check was run and passed. An ID means at least that finding applies; "+n" means n more. n/a means the check does not apply. SPDX coverage is the share of project-authored code and config files with an SPDX-License-Identifier header. README score is 0 to 5 (5 minus half a point per missing or wrong item out of nine, rounded down).

| Repo | LICENSE correct | Licence fits content | SPDX coverage | CONTRIBUTING consistent | PR template complete | CLA enforced | DCO enforced | CODEOWNERS | Branch protection | SECURITY | Confidentiality clean | Third-party clean | README score | About and topics |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| .github | OK | ORG-031 | 0% (LIC-003) | ORG-007 | ORG-019 | OK | CON-001, CON-003, CON-007 | ORG-009 | SEC-001, SEC-011 | ORG-005 | CNF-005, ORG-037, CNF-011 | ORG-025 | 3 (PRE-011, ORG-034) | OK |
| audits (private) | LIC-014 | n/a | 14% | n/a | n/a | CON-010 | CON-010 | SEC-018 | SEC-020 | n/a | CNF-004, CNF-013 | OK | 0 (LIC-014) | PRE-018 |
| openamr-platform-fw | OK | LIC-004, LIC-005, LIC-006 | 0% (LIC-003) | CON-011 | CON-008 | OK | CON-001, CON-003, CON-007 | SEC-004, SEC-017 | SEC-001, SEC-011 | ORG-005, CNF-006 | CNF-006, CNF-008, CNF-011 | TPD-002, TPD-014 | 3 (PRE-019) | OK |
| openamr-platform-hw | OK | LIC-007, CON-005 | 0% (LIC-003) | CON-005 | CON-008 | OK | CON-001, CON-003, CON-007 | SEC-005, SEC-017 | SEC-001, SEC-011 | ORG-005, CNF-006 | CNF-007, CNF-008, CNF-015 +2 | TPD-004, TPD-005, TPD-006 +1 | 3 (PRE-020, PRE-002) | OK |
| openamr-platform-sw | OK | LIC-008, LIC-009 | 29% (LIC-003) | CON-012 | ORG-019 | OK | CON-003, CON-007 | SEC-006, SEC-017 | SEC-001, SEC-011 | ORG-005, CNF-006 | CNF-006, CNF-011 | TPD-001, TPD-008, TPD-009 +5 | 3 (PRE-003, PRE-022) | OK |
| openamr-upperbody-fw | OK | OK | n/a (no code yet) | OK | CON-008 | OK | CON-001, CON-003, CON-007 | SEC-021 | SEC-001, SEC-011 | ORG-005 | CNF-011 | OK | 4 | PRE-014, PRE-013 |
| openamr-upperbody-hw | OK | OK | n/a (no code yet) | OK | CON-008 | OK | CON-003, CON-007 | OK | SEC-001, SEC-011 | ORG-005 | CNF-011 | TPD-012 | 4 | PRE-014 |
| openamr-upperbody-sw | OK | OK | 95% | OK | CON-008 | OK | CON-001, CON-003, CON-007 | SEC-007, SEC-017 | SEC-001, SEC-011 | ORG-005 | CNF-018, PRE-026, CNF-011 | TPD-017, TPD-018, TPD-019 | 4 (PRE-004) | PRE-013, PRE-014 |
| openamrobot-comm | OK | OK | n/a (no code yet) | OK | CON-008 | OK | CON-001, CON-007 | OK | SEC-001, SEC-011 | SEC-022 | CNF-011 | OK | 3 | PRE-014 |
| openamrobot-docs | OK | TPD-003, LIC-002 | 18% (LIC-003) | ORG-043, CON-014 | CON-008 | OK | CON-001, CON-003, CON-007 | SEC-017 | SEC-001, SEC-011 | SEC-022 | CNF-019, CNF-011 | TPD-003, TPD-020, TPD-021 | 3 (PRE-028) | OK |
| openamrobot-embodied-ai | OK | LIC-010, LIC-011 | 0% (LIC-003) | OK | CON-008 | OK | CON-001, CON-003, CON-007 +1 | SEC-008, SEC-017 | SEC-001, SEC-024, SEC-011 | ORG-005 | CNF-011 | LIC-011, TPD-022 | 4 (PRE-005) | PRE-013 |
| openamrobot-interfaces | OK | OK | 0% (LIC-003) | OK | ORG-019 | OK | CON-001, CON-003, CON-007 | SEC-017 | SEC-001, SEC-011 | SEC-022 | CNF-009, CNF-011 | OK | 4 (PRE-006) | OK |
| openamrobot-manifest | OK | OK | 0% (LIC-003) | OK | CON-008 | OK | CON-003, CON-007 | SEC-017 | SEC-001, SEC-011 | ORG-005 | CNF-011 | TPD-023, TPD-024 | 3 (PRE-034) | OK |
| openamrobot-manipulation | OK | OK | 79% (LIC-003) | OK | CON-008 | OK | CON-001, CON-003, CON-007 | SEC-017 | SEC-001, SEC-011 | ORG-005 | CNF-011 | OK | 3 (PRE-007) | PRE-013, PRE-014 |
| openamrobot-release | LIC-012 | LIC-017 | 4% (LIC-003) | OK | CON-008 | OK | CON-001, CON-003, CON-007 | SEC-017 | SEC-001, SEC-024, SEC-011 | ORG-005 | CNF-020, CNF-011 | TPD-025 | 4 (PRE-008) | PRE-013 |
| openamrobot-ui | OK | LIC-013 | 0% (LIC-003) | CON-011 | CON-008 | OK | CON-003, CON-007 | SEC-010 | SEC-001, SEC-011 | ORG-005 | CNF-010, CNF-011 | TPD-013, TPD-026, LIC-013 | 3 | OK |

Notes to the matrix. CLA enforced: the status license/cla is required and present on every sampled pull request of the 15 public repositories since the activation date; the organization-level gaps are in CON-006 and the bypass in SEC-001. Branch protection: every public repository has required review, code-owner review, DCO and license/cla, no force push and no deletion; the findings are about the admin bypass and the double configuration. SECURITY: repositories without their own file inherit the org file, so its gap (ORG-005) applies to them. Confidentiality: CNF-011 (session links in commit messages) applies to all 15 public repositories; the three withheld Blockers CNF-001 to CNF-003 are not placed in the matrix. The copyright line (LIC-001) and the missing REUSE mapping (LIC-002) are organization-wide and not repeated per row.

## 4. Findings

Each finding: ID, severity, repository, place, evidence, why it matters, proposed fix, work package (see section 8).

### A. Organization level

Passed: the version 2.0 agreement texts are complete, consistent with each other and with the model (licence, not assignment; patent licence; moral rights; guardian consent for minors; third-party declaration; Botshare LTD with registration details; versioned and dated). The gist that CLA Assistant points to is identical to the version 2.0 individual agreement on main. No Patreon link, no grant wording, no humanoid product line in the org documents. Base permission is read; there are no org webhooks visible and no self-hosted runners on any repository.

#### ORG-001 (High) (organization)

- Where: [(organization)](https://github.com/orgs/openAMRobot/people?query=role%3Aowner)
- Evidence: Organization owners are BotshareAI and TaniaGirish12 (API: members with role admin, 12 Dec 2026). TaniaGirish12 is not one of the two maintainers; the owner role gives her admin on all 16 repos, and she is team maintainer of five of the seven teams. The second maintainer, panthera-momagdii, is an ordinary member with admin on openamr-upperbody-sw only and write elsewhere.
- Why it matters: Owners can change every setting, ruleset, secret and licence file and can bypass the main-protection rulesets. The rule allows only the two maintainers at this level.
- Fix: Make panthera-momagdii an owner and change TaniaGirish12 to member, or record her owner role as a named exception in MAINTAINERS.md with the reason.
- Work package: WP3

#### ORG-002 (High) (organization)

- Where: [(organization)](https://github.com/orgs/openAMRobot/people)
- Evidence: Admin or maintain rights held by accounts other than the two maintainers (API collaborators with permissions, 12 Dec 2026): KARTHIKEYAN124 is a direct admin on 12 repos (.github, openamr-platform-fw, openamr-platform-sw, openamr-upperbody-fw, openamr-upperbody-sw, openamrobot-docs, openamrobot-embodied-ai, openamrobot-interfaces, openamrobot-manifest, openamrobot-manipulation, openamrobot-release, openamrobot-ui). Evans-Kwashie is admin on openamr-platform-fw and openamr-upperbody-fw and has maintain on openamr-platform-hw and openamr-upperbody-hw. sudongtan has maintain on all 16 repos (the source of this role is not visible to this session) and admin on openamrobot-embodied-ai. Merilynn-24, an outside collaborator, has maintain on openamrobot-docs. maintainers.yaml names KARTHIKEYAN124 as CI owner and Evans-Kwashie as electrical owner, but no org document grants them admin.
- Why it matters: Admin on a repo includes branch protection, secrets, collaborators and deletion. Code-owner duties need write, not admin.
- Fix: Reduce these accounts to write (plus a ruleset bypass or a custom role where CI work needs it), remove maintain from the outside collaborator, and write any exception that stays into MAINTAINERS.md with its scope.
- Work package: WP3

#### ORG-003 (High) (organization)

- Where: [(organization)](https://github.com/organizations/openAMRobot/settings/security)
- Evidence: Two-factor authentication is not required (API field two_factor_requirement_enabled is false). 15 of the 30 members have no two-factor authentication. Among them are 6 of the 15 members of team openamrobot2-0_leads, which has write on 14 repos, and five accounts named in CODEOWNERS files. Handles are in the private annex, not in this public report.
- Why it matters: One phished password of an account with write access is enough to push to branches that carry the licence, agreement and firmware files, or to approve a pull request as code owner.
- Fix: Require two-factor authentication for the organization. Announce a date first, because members without it lose access until they enable it.
- Work package: WP3

#### ORG-004 (High) (organization)

- Where: [(organization)](https://github.com/organizations/openAMRobot/settings/actions)
- Evidence: On all 16 repos the default GITHUB_TOKEN permission is read and write and "Allow GitHub Actions to create and approve pull requests" is on (API actions/permissions/workflow: default_workflow_permissions write, can_approve_pull_request_reviews true). Allowed actions are "all" and SHA pinning is not required. The org-level values could not be read with this session.
- Why it matters: A workflow without a permissions block gets a write token, and a workflow can give the one approving review that the rulesets require. With agent workflows in the org this removes the human gate.
- Fix: Set the org default to read-only, switch off approval of pull requests by Actions, and restrict allowed actions to GitHub-owned actions plus a named list.
- Work package: WP3

#### ORG-005 (High) .github

- Where: [.github, `SECURITY.md` line 15](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/SECURITY.md#L15)
- Evidence: The only reporting instructions are "open a private security advisory if available" and "contact maintainers through appropriate channels". No email address, no link. Private vulnerability reporting is disabled on every repo (API). Private vulnerability reporting is disabled on all 15 public repos (API field private-vulnerability-reporting, 12 Dec 2026). Scope: Cross-check of same-named files: SECURITY.md is an empty file (0 bytes) in openamrobot-comm, openamrobot-docs and openamrobot-interfaces, which also blocks inheritance of the org default; openamr-platform-fw, -hw and -sw give a gmail.com organisation address instead of the botshare.ai contact; openamrobot-ui points to private vulnerability reporting, which is disabled; openamrobot-embodied-ai has the same generic wording ("open a private security advisory if available"). The issue-template contact link "Security vulnerability" (.github/ISSUE_TEMPLATE/config.yml line 4) leads to this policy.
- Why it matters: A reporter has no private route, so a vulnerability in robot motion or safety code is likely to be posted in a public issue or not reported.
- Fix: Name one channel in SECURITY.md: enable GitHub private vulnerability reporting on all repos and link it, and give a monitored address on the botshare.ai domain as fallback with a response time.
- Work package: WP1

#### ORG-006 (High) .github

- Where: [.github, `TRADEMARK_POLICY.md` line 5](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/TRADEMARK_POLICY.md#L5)
- Evidence: Protected assets are listed as "OpenAMRobot, OpenAMR, associated logos, official visual identity, official robot names". The name "Botshare" and the Botshare logo are not listed in this file, LICENSING.md line 22 or NOTICE.md line 18. Scope: The same brand sentence without "Botshare" is copied into LICENSING.md of 13 repos (line 22; openamrobot-release line 33). The policy is not linked from GOVERNANCE.md or profile/README.md. Fork rule today is only "identify themselves as unofficial ... avoid confusing branding" (line 33).
- Why it matters: The company name and logo are not covered by any trademark statement, so the licences are not expressly limited for them.
- Fix: Reword the scope to "the names Botshare and OpenAMRobot and their logos", state that MIT, CERN-OHL-P-2.0 and CC BY 4.0 grant no rights in them, and add a concrete fork naming rule (see section 6, item 9).
- Work package: WP1

#### ORG-007 (High) .github

- Where: [.github, `CONTRIBUTING.md` line 75](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/CONTRIBUTING.md#L75)
- Evidence: CONTRIBUTING: "Do not change E-stop, brake, contactor, watchdog, motor-enable or charge-inhibit logic unless the platform lead has agreed it in the issue". AGENTS.md line 53: "No agent authors or modifies" this logic. AI_CONTRIBUTION_POLICY.md has no safety exclusion. CONTRIBUTING.md line 120 gives firmware review to the platform lead and line 125 gives safety paths to two human approvals including the platform lead; no org document names the firmware and safety owner as the author of safety-path logic. Scope: harness/CORE_RULES.md line 11 says "the platform lead owns them ... A person writes it"; maintainers.yaml line 14 gives "safety chain" to platform-lead and line 29 "safety chain implementation" to electrical-owner; the CODEOWNERS proposal in rollout/README.md (lines 125 to 162) has no safety-path line for the firmware and safety owner.
- Why it matters: The guide that applies to contributions "written by a person or with an AI tool" allows what the agent rules forbid, and no document names the firmware and safety owner as the author of safety-path logic.
- Fix: State one rule in GOVERNANCE.md, CONTRIBUTING.md, AI_CONTRIBUTION_POLICY.md, AGENTS.md and harness/CORE_RULES.md: AI tools never author or modify safety-path logic; the firmware and safety owner writes it; two human approvals including the platform lead.
- Work package: WP1

#### ORG-008 (High) .github

- Where: [.github, `GOVERNANCE.md` line 9](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/GOVERNANCE.md#L9)
- Evidence: GOVERNANCE.md (61 lines) names no person or role per area, gives no procedure to add or remove maintainers, and does not mention or link the licence table, the dependency licence policy, the AI policy, the safety-path rule, the release model or the Trademark Policy. Scope: MAINTAINERS.md lines 74 to 90 say maintainers "may emerge" and are selected "typically based on trust"; who decides and how a maintainer is removed is not stated. TECHNICAL_STEERING.md is empty.
- Why it matters: The document contributors are sent to for governance does not state the rules the project relies on, so those rules are spread over nine files and partly contradict each other.
- Fix: Extend GOVERNANCE.md with the texts of section 6, each two to four sentences with a link to the detailed policy.
- Work package: WP1

#### ORG-009 (High) .github

- Where: [.github, `.github/CODEOWNERS` line 1](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/.github/CODEOWNERS#L1)
- Evidence: The whole file is one line: "* @wikki26 @BotshareAI @panthera-momagdii @KARTHIKEYAN124". There are no path rules for LICENSE, the agreement texts, GOVERNANCE.md, maintainers.yaml or workflows. The main-protection ruleset of this repo requires code-owner review, so any one of the four accounts can give the approval that protects the agreement texts, LICENSE, IP_POLICY.md, TRADEMARK_POLICY.md, GOVERNANCE.md, decisions.yaml, maintainers.yaml, harness/policy.yaml and the workflows. Two of the four accounts are not maintainers. Scope: @wikki26 has no role in maintainers.yaml since commit b3002a1 (11 Dec 2026, CI ownership moved to KARTHIKEYAN124) but stays a code owner; @KARTHIKEYAN124 is CI and release owner, not a maintainer. maintainers.yaml line 6 repeats the four handles.
- Why it matters: An approval from any one listed account satisfies code-owner review, so a change to the licence or governance texts can be approved without either maintainer; GOVERNANCE.md line 61 requires review by an authorized Botshare LTD representative.
- Fix: Keep the wildcard for the two maintainers only, then add path lines: legal and governance files to @BotshareAI and @panthera-momagdii; /.github/workflows/, /tools/ and /rollout/ additionally to the CI owner.
- Work package: WP3

#### ORG-010 (Medium) (organization)

- Where: [(organization)](https://github.com/organizations/openAMRobot/settings/security_analysis)
- Evidence: Secret scanning and push protection are disabled on all 15 public repos, and Dependabot security updates are disabled (API security_and_analysis). The org defaults for new repos are all off (secret scanning, push protection, Dependabot alerts, dependency graph). Vulnerability alerts are on for 14 public repos and off for audits.
- Why it matters: Secret scanning and push protection are free for public repos and are the control that stops a token from reaching a public branch. No secret was found in this audit, so this is prevention.
- Fix: Enable secret scanning, push protection and Dependabot security updates on all repos and as the default for new repos.
- Work package: WP3

#### ORG-011 (Medium) (organization)

- Where: [(organization)](https://github.com/organizations/openAMRobot/settings/member_privileges)
- Evidence: Members can create public and private repositories (API members_can_create_public_repositories true). The base permission is read, so all 30 members can read the private repo audits, which holds the Use Case 1 partner name in a deny-list and internal digests (see the confidentiality findings).
- Why it matters: Any member can publish a new public repo under the project name without licence, agreement check or review, and NDA-related material in the private repo is visible to members who are not under the NDA.
- Fix: Restrict repository creation to owners. Set the base permission to none and give access through teams, or move NDA-related material out of audits.
- Work package: WP3

#### ORG-012 (Medium) (organization)

- Where: [(organization)](https://github.com/orgs/openAMRobot/outside-collaborators)
- Evidence: Four outside collaborators have direct access: garvitkaushik-123 (write, openamr-upperbody-sw), Merilynn-24 (maintain, openamrobot-docs), Mobius-Line and RuslanBredun (write, openamrobot-ui).
- Why it matters: The contribution rule is that contributors work in their own forks. Direct write access outside the member list is not covered by any document.
- Fix: Remove the direct access or convert the accounts to members with a recorded agreement signature; nobody outside the two maintainers keeps maintain.
- Work package: WP3

#### ORG-013 (Medium) (organization)

- Where: [(organization)](https://github.com/organizations/openAMRobot/settings/installations)
- Evidence: The list of installed GitHub Apps and their repo access could not be read (API 404 for this session). Seen in check runs, statuses and pull requests: the DCO app, CLA Assistant (status license/cla), GitHub Actions, and the project's own App openamrobot-harness. The harness App opens branches and pull requests (7 pull requests since 22 Nov 2026, in openamr-platform-fw and openamr-upperbody-fw), and its private key is a repository secret in .github and audits. No org document lists the approved Apps with their permissions and repo access.
- Why it matters: The rule says contributor apps and bots get no access to the organization. Without a written list of approved Apps nobody can check that rule, and an App with contents write on the firmware repos is the path by which an agent can change safety files.
- Fix: The owner reviews the installations page, records each App with permissions and repo access in GOVERNANCE.md or harness/README.md, and limits the harness App to the repos and permissions it needs.
- Work package: WP3

#### ORG-014 (Medium) .github

- Where: [.github, `TECHNICAL_STEERING.md`](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/TECHNICAL_STEERING.md)
- Evidence: The file is empty (0 bytes) and is linked as a core governance document from README.md line 42. GOVERNANCE.md line 37 says "Empty placeholder governance files do not satisfy this baseline."
- Why it matters: A linked governance document with no content leaves technical decision making undefined and breaks the repo's own baseline rule.
- Fix: Either write the decision process there (who decides what, the decisions.yaml register, contract change requests) or delete the file and the README link and put the text in GOVERNANCE.md.
- Work package: WP1

#### ORG-015 (Medium) .github

- Where: [.github, `RELEASE_POLICY.md` line 27](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/RELEASE_POLICY.md#L27)
- Evidence: The policy is generic: "Repositories are encouraged to follow semantic versioning when practical", "release practices may differ between projects". It does not name openamrobot-release or say what component tags mean. Scope: Closest existing text: ENGINEERING_QUALITY_STANDARD.md lines 260 to 288 (release manifest pins every component) and profile/README.md line 240 ("frozen, versioned product snapshots").
- Why it matters: Users and integrators cannot tell that only openamrobot-release is the stable ground truth and that tags in component repos are navigation aids.
- Fix: Replace the generic text with the release model (proposed wording in section 6, item 8) and link RELEASE_PROCESS.md of openamrobot-release.
- Work package: WP1

#### ORG-016 (Medium) .github

- Where: [.github, `THIRD_PARTY_POLICY.md` line 46](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/THIRD_PARTY_POLICY.md#L46)
- Evidence: LGPL is in the class "Approval needed ... Only with written approval of Botshare LTD ... The approval and its conditions are recorded." No approved exception is listed; slam_toolbox and nav2_amcl are not named anywhere in this repo. Scope: The org PR template line 70 asks contributors to confirm that nothing "included or required" is under copyleft terms, which cannot be ticked truthfully for navigation work without the exception list.
- Why it matters: The two approved LGPL runtime packages have no recorded approval at org level, so reviewers cannot tell an approved exception from a violation.
- Fix: Add an "Approved exceptions" table to THIRD_PARTY_POLICY.md with slam_toolbox and nav2_amcl (LGPL, separate replaceable ROS 2 runtime packages, never vendored or modified), approval date and approver.
- Work package: WP1

#### ORG-017 (Medium) .github

- Where: [.github, `THIRD_PARTY_POLICY.md` line 28](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/THIRD_PARTY_POLICY.md#L28)
- Evidence: Prohibition: do not "commit vendor manuals, datasheets, images, models, or binaries merely because they are publicly downloadable". openamr-platform-hw has a datasheets/ folder (9 supplier folders) that is public on purpose.
- Why it matters: Policy and practice disagree, so the datasheets look like a violation of the project's own rule and the basis for re-hosting them is not recorded.
- Fix: Add the decided exception to the policy: vendor datasheets may be re-hosted under datasheets/ with source URL and supplier name, stay under the supplier's terms and are excluded from the project licences.
- Work package: WP1

#### ORG-018 (Medium) .github

- Where: [.github, `INDIVIDUAL_CONTRIBUTOR_AGREEMENT.md` line 3](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/INDIVIDUAL_CONTRIBUTOR_AGREEMENT.md#L3)
- Evidence: The version 1.1 assignment agreements (this file and CORPORATE_CONTRIBUTOR_AGREEMENT.md line 3) are still published with signature blocks and carry no notice that they are closed to new acceptances since 22 November 2026. Scope: Status is stated only in CLA.md line 10 and README.md lines 63 to 64. The 1.1 texts also give the registered address without "Floor 2", unlike the 2.0 texts.
- Why it matters: A reader who lands on the file directly sees a current-looking copyright assignment agreement, which contradicts the version 2.0 licence model.
- Fix: Add a status banner as the first lines of both files: closed to new acceptances since 22 November 2026, kept because it still governs contributions accepted under it, current text is version 2.0 (link).
- Work package: WP1

#### ORG-019 (Medium) .github

- Where: [.github, `.github/PULL_REQUEST_TEMPLATE.md` line 66](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/.github/PULL_REQUEST_TEMPLATE.md#L66)
- Evidence: The org template has six contribution-term boxes, including no copyleft or non-commercial third-party material and a provenance card for datasets and models. 12 repos keep their own older template (11 to 31 lines) without these boxes. Scope: Own older template: openamr-platform-fw, openamr-platform-hw, openamr-upperbody-fw, openamr-upperbody-hw, openamr-upperbody-sw, openamrobot-comm, openamrobot-docs, openamrobot-embodied-ai, openamrobot-manifest, openamrobot-manipulation, openamrobot-release, openamrobot-ui. Inherit the org template: openamr-platform-sw, openamrobot-interfaces. None of the local templates quotes an agreement version.
- Why it matters: A local template overrides the org default, so in 12 repos contributors are never asked the licence-compatibility and provenance questions that protect commercial use.
- Fix: Delete the local PULL_REQUEST_TEMPLATE.md files so the org default applies, or sync the "Contribution terms" block into each of them.
- Work package: WP1

#### ORG-020 (Medium) .github

- Where: [.github, `harness/policy.yaml` line 44](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/harness/policy.yaml#L44)
- Evidence: Tier A ("agent authors; merges automatically in stage 4") includes "**/*.md". Tier D (lines 99 to 117) protects LICENSE*, LICENSING.md, NOTICE*, CODEOWNERS, but not CLA.md, the agreement texts, GOVERNANCE.md, IP_POLICY.md, TRADEMARK_POLICY.md or THIRD_PARTY_POLICY.md. Scope: Not active today: the harness is off unless HARNESS_ENABLED is set (harness/README.md line 96) and .github has build: false in the repositories list. Tier logic checked in tools/harness_lib.py lines 75 to 84.
- Why it matters: By the harness policy the contributor agreement and governance texts count as ordinary documentation that an AI agent may author and that can merge without a person.
- Fix: Add the legal and governance files to tier D: CLA*.md, *CONTRIBUTOR*AGREEMENT*.md, MINOR_CONTRIBUTOR_GUARDIAN_CONSENT.md, DCO.md, GOVERNANCE.md, MAINTAINERS.md, IP_POLICY.md, TRADEMARK_POLICY.md, THIRD_PARTY_POLICY.md, AI_CONTRIBUTION_POLICY.md, SECURITY.md, CONTRIBUTOR_PRIVACY_NOTICE.md.
- Work package: WP3

#### ORG-021 (Medium) .github

- Where: [.github, `harness/policy.yaml` line 30](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/harness/policy.yaml#L30)
- Evidence: Stage 4: tier A: "agent authors; merges automatically in stage 4 after every gate passes"; harness/README.md line 92: the App "has no bypass before stage 4". CONTRIBUTING.md line 127: "A maintainer merges; approval or a green check alone does not accept a contribution." AGENTS.md line 82: "Never merge". Scope: harness/README.md line 14 describes an organization GitHub App (openamrobot-harness) that pushes branches and opens draft PRs. The lead should compare this with the rule that apps and bots get no access to the organization (API side: installations).
- Why it matters: The documents disagree on whether anything can enter a default branch without a maintainer, and the agreements define acceptance as a merge by an authorized maintainer.
- Fix: Decide one rule and write it in GOVERNANCE.md; if merges stay with maintainers only, remove stage 4 from harness/policy.yaml and harness/README.md.
- Work package: WP3

#### ORG-022 (Medium) .github

- Where: [.github, `maintainers.yaml` line 55](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/maintainers.yaml#L55)
- Evidence: The repositories map (lines 55 to 69) has no entry for openamrobot-embodied-ai. openamrobot-release and openamrobot-manifest are assigned to release-owner only, openamrobot-docs to docs-owner only, .github to ci-owner and platform-lead. Scope: harness/backlog.csv row WD-01 already records the missing embodied-ai entry. harness/CORE_RULES.md rule 12 says a repository with no owner is not compliant.
- Why it matters: One active repo has no owner role, and the release repo that is meant to be the stable ground truth has no maintainer among its owner roles.
- Fix: Add openamrobot-embodied-ai with software-lead, and add platform-lead to openamrobot-release, openamrobot-manifest and openamrobot-docs; add software-lead to .github.
- Work package: WP3

#### ORG-023 (Medium) .github

- Where: [.github, `profile/README.md` line 482](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/profile/README.md#L482)
- Evidence: Planned releases still read "20 Nov 2026: v2.0.0-rc.1 pre-release" and "18 Dec 2026: v2.0.0 final release". The release repo shows v2.0.0-rc.1 published on 29 Nov 2026 as "Digital Twin rc.1" (API data). Scope: Same dates in decisions.yaml line 1276 (RELEASE-MILESTONES, review_by 2026-11-12, and its check forces "18 December 2026" on every repo) and ENGINEERING_QUALITY_STANDARD.md lines 384 to 386. profile/README.md line 198 and line 208 still present v0.0.1 as the product release; releases/latest resolves to v0.0.1.
- Why it matters: The organization front page states release dates that have passed or no longer match the published release, which misleads buyers and contributors.
- Fix: Update the block to the actual state: rc.1 published 29 Nov 2026, next release candidate and final date as decided by the owner; update decisions.yaml RELEASE-MILESTONES in the same change.
- Work package: WP1

#### ORG-024 (Medium) .github

- Where: [.github, `profile/README.md` line 532](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/profile/README.md#L532)
- Evidence: Licence statement: "Public availability under MIT or another applicable open-source or open-hardware licence". The three-licence map (MIT, CERN-OHL-P-2.0, CC BY 4.0) is not stated and neither LICENSING.md nor the Trademark Policy is linked.
- Why it matters: The front page leaves open that other licences may apply and does not tell readers that names and logos are excluded.
- Fix: Replace the sentence with the licence table from LICENSING.md and add links to LICENSING.md and TRADEMARK_POLICY.md next to the IP Policy link on line 541.
- Work package: WP1

#### ORG-025 (Medium) .github

- Where: [.github, `profile/README.md` line 19](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/profile/README.md#L19)
- Evidence: An NVIDIA Inception badge (profile/nvidia-inception.jpg, 320 x 142 JPEG) is shown with alt text only: "Botshare LTD is a member of the NVIDIA Inception Program". No caption, no trademark notice, no entry in NOTICE.md. Scope: Approved supporters (European Union, Open Robotics, Cyprus RIF, LionsBot, OpenArm, MotionLab.Berlin): only OpenArm and MotionLab.Berlin appear in the profile. No European Union or grant wording found. No Patreon.
- Why it matters: A third-party logo sits in a repo whose root licence is CC BY 4.0 without being excluded from it, and NVIDIA is not on the approved partner and supporter list.
- Fix: Owner to confirm the badge stays; if so add a visible caption and a NOTICE.md line: NVIDIA and the Inception badge are trademarks of NVIDIA Corporation, used under the programme rules, not covered by the repository licence.
- Work package: WP1

#### ORG-026 (Medium) .github

- Where: [.github, `IP_POLICY.md` line 35](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/IP_POLICY.md#L35)
- Evidence: Section 3: "Contributors retain their properly disclosed Background IP." No org document says that ownership notices, background-IP claims or personal carve-outs must not be placed in repository files; ICLA section 4.3 only bars "conflicting notices".
- Why it matters: Without the rule in the policy, a reviewer has nothing to cite when a README or NOTICE file carries a "this part is mine" statement.
- Fix: Add to IP_POLICY.md section 3 and to CONTRIBUTING.md the wording proposed in section 6, item 11.
- Work package: WP1

#### ORG-027 (Medium) .github

- Where: [.github, `CODE_OF_CONDUCT.md` line 95](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/CODE_OF_CONDUCT.md#L95)
- Evidence: Reporting: "report it to repository maintainers or organization maintainers through appropriate communication channels". No address or form is given. Scope: Local copies in openamr-platform-fw, -hw, -sw give a gmail.com organisation address; openamrobot-embodied-ai has its own copy.
- Why it matters: A person who is harassed has no stated private contact, so the code cannot be enforced in practice.
- Fix: Name a private contact (an address on the botshare.ai domain) and the two maintainers who handle reports.
- Work package: WP1

#### ORG-028 (Medium) .github

- Where: [.github, `DCO.md` line 5](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/DCO.md#L5)
- Evidence: The text under "DCO 1.1" is reworded (items numbered 1 to 4, "another person", the words "including my sign-off" dropped) and omits the notice "Copyright (C) 2004, 2006 The Linux Foundation and its contributors ... changing it is not allowed".
- Why it matters: Contributors certify the official DCO 1.1 through the sign-off, while the project publishes a different text under the same name.
- Fix: Replace lines 5 to 12 with the verbatim text from developercertificate.org including its copyright notice, and keep project-specific rules in separate sections.
- Work package: WP1

#### ORG-029 (Medium) .github

- Where: [.github, `README.md` line 93](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/README.md#L93)
- Evidence: Licence table is headed "Recommended License" and lists Software, Documentation, Hardware CAD, Logos, Educational Content. Firmware, PCB and electrical drawings are missing and LICENSING.md is not linked from the README.
- Why it matters: "Recommended" contradicts the rule that these three licences are the only ones allowed, and the table differs from LICENSING.md.
- Fix: Replace the table with the one from LICENSING.md, head it "Licence", and link LICENSING.md, THIRD_PARTY_POLICY.md and AI_CONTRIBUTION_POLICY.md in the "Legal & IP" list.
- Work package: WP1

#### ORG-030 (Medium) .github

- Where: [.github, `LICENSING.md` line 22](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/LICENSING.md#L22)
- Evidence: Brand sentence uses the old word: "OpenAMRobot, OpenAMR, associated logos, visual identity ... are not licensed". Also TRADEMARK_POLICY.md line 5 and line 14 ("based on OpenAMR") and NOTICE.md line 18. Scope: Same sentence in LICENSING.md line 22 of openamr-platform-fw, openamr-platform-hw, openamr-platform-sw, openamr-upperbody-fw, openamr-upperbody-hw, openamr-upperbody-sw, openamrobot-comm, openamrobot-docs, openamrobot-interfaces, openamrobot-manifest, openamrobot-manipulation, openamrobot-ui, and line 33 of openamrobot-release.
- Why it matters: The retired name is presented as a current project name in legal text of every repo, against the naming rule.
- Fix: Either drop "OpenAMR" or write "the former name OpenAMR" once in TRADEMARK_POLICY.md, then re-sync LICENSING.md to all repos.
- Work package: WP1

#### ORG-031 (Medium) .github

- Where: [.github, `LICENSE` line 1](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/LICENSE#L1)
- Evidence: Root LICENSE is CC BY 4.0 only (GitHub licence field CC-BY-4.0). The repo also holds software: 23 Python files in tools/, tests/, workflows and shell scripts, none with an SPDX header, and no MIT text is in the repo.
- Why it matters: By the project licence map software is MIT; here the checkers and reusable workflows that other repos call fall under a documentation licence.
- Fix: Add LICENSES/MIT.txt and a licence map in LICENSING.md (tools/, tests/, rollout/, harness/, .github/workflows/ are MIT; the documents are CC BY 4.0), or SPDX headers in the scripts.
- Work package: WP2

#### ORG-032 (Medium) openamrobot-embodied-ai

- Where: [openamrobot-embodied-ai, `README.md` line 129](https://github.com/openAMRobot/openamrobot-embodied-ai/blob/5a08ccdea99f1d6c82ca1de44ca0f9562bc9b05d/README.md#L129)
- Evidence: The repo has no LICENSING.md and no NOTICE.md; the README licence section is "MIT. See LICENSE". No file in the repo mentions the Trademark Policy or brand assets (grep for TRADEMARK_POLICY, trademark, brand, logo: 0 hits in README). Scope: Trademark Policy reference in the other repos: 13 of 15 link it from LICENSING.md (openamrobot-docs also from docs/about/index.md line 39). audits (private) has no reference.
- Why it matters: This repo is the only public in-scope repo that does not tell users the licence gives no rights in the names and logos.
- Fix: Add the standard LICENSING.md and NOTICE.md from the org template (with the corrected brand sentence) and link the Trademark Policy from the README licence section.
- Work package: WP1

#### ORG-033 (Low) (organization)

- Where: [(organization)](https://github.com/organizations/openAMRobot/settings/profile)
- Evidence: The organization description still reads "OpenAMRobot 2.0 rc.1 on 20 Nov 2026". The organization has no verified domain (API is_verified false).
- Why it matters: A stale release date on the first page a visitor sees, and no verified badge to tell the real organization from a fork under a similar name.
- Fix: Update the description and verify the botshare.ai and openamrobot.ai domains.
- Work package: WP5

#### ORG-034 (Low) .github

- Where: [.github, `README.md` line 29](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/README.md#L29)
- Evidence: Note in the README: "This repository is part of the OpenAMRobot v0.0.1 release", with a link to releases/latest.
- Why it matters: The governance repo presents a July 2026 release as its context while the project publishes 2.0 release candidates.
- Fix: Remove the note or replace it with a neutral link to openamrobot-release.
- Work package: WP5

#### ORG-035 (Low) .github

- Where: [.github, `README.md` line 79](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/README.md#L79)
- Evidence: README lines 77 to 85: all repositories "should contain at minimum" seven files including SUPPORT.md and GOVERNANCE.md. GOVERNANCE.md lines 27 to 35 allow inheriting them. No other repo has SUPPORT.md or GOVERNANCE.md.
- Why it matters: Two baselines in the same repo; a repo owner cannot tell which one applies.
- Fix: Keep the GOVERNANCE.md baseline and reduce the README list to LICENSE, README.md and the files that must be local (CODEOWNERS, LICENSING.md, NOTICE.md).
- Work package: WP1

#### ORG-036 (Low) .github

- Where: [.github, `profile/README.md` line 273](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/profile/README.md#L273)
- Evidence: Legacy list links https://github.com/openAMRobot/Botshare_docs, which returns HTTP 404 (checked 12 Dec 2026). The other 53 of 54 URLs in the profile returned 200.
- Why it matters: A dead link on the organization front page.
- Fix: Remove the entry or point it to the archive location.
- Work package: WP5

#### ORG-037 (Low) .github

- Where: [.github, `profile/README.md` line 125](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/profile/README.md#L125)
- Evidence: The profile publishes the robot price list (12 packages, lines 125 to 138) and sponsorship amounts with Stripe payment links (line 474); README.md lines 154 to 171 do the same for sponsorship tiers. Also FUNDING.md (five monthly tiers with amounts and payment links, not referenced from any page) and README.md lines 148 to 175 (sponsorship tiers with amounts). The owner approved these entries in public-extract-allowlist.yaml lines 62 to 75; the written rule "no prices in public repos" has no exception for the project's own price list. Scope: Recorded exception: public-extract-allowlist.yaml lines 62 to 75 ("Approved as published pricing by the platform lead on 29 September 2026"). No Patreon link anywhere in the repo; payment routes are Stripe links, GitHub Sponsors and botshare.ai. PayPal is not used.
- Why it matters: The brief says public repos contain no prices; here the prices are the company's own list and were approved as published pricing.
- Fix: Owner to confirm that own sales and sponsorship prices are exempt from the no-prices rule; if not, replace the tables with a link to botshare.ai.
- Work package: WP1

#### ORG-038 (Low) .github

- Where: [.github, `rollout/README.md` line 138](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/rollout/README.md#L138)
- Evidence: CODEOWNERS proposal still says "maintainers.yaml ci-owner: wikki26" and line 193 describes this repo's CODEOWNERS as three handles. maintainers.yaml line 19 names KARTHIKEYAN124 as ci-owner since 11 Dec 2026 and CODEOWNERS has four handles.
- Why it matters: The rollout guide that other repos copy from names the wrong owner.
- Fix: Update the proposal and the description of the CODEOWNERS line together with the CODEOWNERS fix.
- Work package: WP5

#### ORG-039 (Low) .github

- Where: [.github, `decisions.yaml` line 1276](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/decisions.yaml#L1276)
- Evidence: The register has 51 entries; none is about licences, the dependency licence policy, maintainers or the contribution model. 26 entries have a review_by date before 12 Dec 2026, among them RELEASE-MILESTONES (review_by 2026-11-12, dates 20 November and 18 December 2026).
- Why it matters: The register that CI enforces is past its own review dates and does not back the licence map, which is checked by people only (AGENTS.md lines 45 to 46).
- Fix: Run the overdue reviews, update RELEASE-MILESTONES, and consider one entry for the licence map and one for the approved LGPL exceptions so that the checker can report contradictions.
- Work package: WP1

#### ORG-040 (Low) .github

- Where: [.github, `CLA.md` line 9](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/CLA.md#L9)
- Evidence: The version table describes 2.0 as "a permanent, irrevocable, worldwide, royalty-free, transferable and sublicensable licence". The word "non-exclusive" is missing here; it is in the agreement (section 3.1) and in CLA_TRANSITION_v2.0.md line 7.
- Why it matters: Contributors read this summary first; non-exclusivity is the point that lets them reuse their own work.
- Fix: Insert "non-exclusive" in the table row and in README.md line 115.
- Work package: WP1

#### ORG-041 (Low) .github

- Where: [.github, `CONTRIBUTORS.md` line 3](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/CONTRIBUTORS.md#L3)
- Evidence: CONTRIBUTORS.md lists one account ("former maintainer"). profile/README.md lines 464 to 466 list three contributors. CLA.md line 89 records 21 version 1.1 acceptances.
- Why it matters: Two public contributor lists that differ; credit is promised in CONTRIBUTING.md line 21.
- Fix: Keep one list (CONTRIBUTORS.md) and link it from the profile.
- Work package: WP5

#### ORG-042 (Low) .github

- Where: [.github, `ENGINEERING_QUALITY_STANDARD.md` line 5](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/ENGINEERING_QUALITY_STANDARD.md#L5)
- Evidence: Owner line reads "OpenAMRobot maintainers / Botshare Ltd".
- Why it matters: Company name must be written "Botshare LTD" in legal and ownership statements.
- Fix: Change to "Botshare LTD".
- Work package: WP5

#### ORG-043 (Low) openamrobot-docs

- Where: [openamrobot-docs, `docs/contributing/index.md` line 17](https://github.com/openAMRobot/openamrobot-docs/blob/412127763fd6ccdb03db2f96082587707cd4a2cc/docs/contributing/index.md#L17)
- Evidence: Text from before version 2.0: the Contributor Agreement "governs assignment or licensing of transferable contribution rights". Same phrase in docs/DOCUMENTATION_STANDARD.md line 163. Scope: No other stale agreement wording found in the 15 other clones: README, CONTRIBUTING and LICENSING files describe 2.0 and 1.1 correctly; no file links the 1.1 texts; no "CLA v1" string.
- Why it matters: The documentation site still leads with assignment, while new contributors keep ownership under version 2.0.
- Fix: Use the sentence from the repo CONTRIBUTING.md: under version 2.0 you keep ownership and license Botshare LTD; contributions accepted under version 1.1 were assigned.
- Work package: WP1


### B. Licensing

Passed: all 15 public LICENSE files match the canonical SPDX texts (only year and holder filled in for MIT; only openamrobot-release adds text). Every package manifest licence value is MIT or a declared second licence. No wrong SPDX identifier and no personal copyright header was found. LICENSING.md is identical in 12 repositories.

#### LIC-001 (Medium) .github

- Where: [.github, `LICENSING.md` line 12](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/LICENSING.md#L12)
- Evidence: Copyright line has at least seven forms. LICENSE of 11 MIT repos: "Copyright (c) 2021-2026 OpenAMRobot (Botshare LTD)". LICENSING.md (14 repos) adds "and OpenAMRobot contributors". File headers: "2026 OpenAMRobot (Botshare LTD)" (23) and "2026 OpenAMRobot contributors" (13). Scope: Other forms: openamrobot-ui/ros2/src/openamr_ui_package/LICENSE line 3 "Copyright (c) 2026 OpenAMRobot contributors"; openamr-platform-hw/NOTICE.md line 18 "Copyright (c) 2026 OpenAMRobot"; openamrobot-docs/mkdocs.yml line 13 and docs/about/index.md line 23 without contributors; CITATION.cff line 6 in openamr-upperbody-sw and openamrobot-release "Botshare Ltd". The CC BY 4.0 and CERN-OHL-P-2.0 LICENSE files (.github, openamrobot-docs, openamr-platform-hw, openamr-upperbody-hw) are the unmodified licence text with no copyright line; the only copyright line in those repos is LICENSING.md line 12.
- Why it matters: The holder is written as a project name with the company in brackets, and the LICENSE files omit the contributors who keep their copyright under CLA v2.0; mixed forms weaken the notice that licensees must reproduce.
- Fix: Adopt one line, for example "Copyright (c) 2021-2026 Botshare LTD and OpenAMRobot contributors", and apply it to every MIT LICENSE, LICENSING.md, file header template, mkdocs.yml and CITATION.cff in one PR series.
- Work package: WP1

#### LIC-002 (Medium) .github

- Where: [.github, `LICENSING.md` line 14](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/LICENSING.md#L14)
- Evidence: No repo has REUSE.toml or .reuse/dep5. LICENSES/ exists only in openamr-platform-sw (Apache-2.0, BSD-2-Clause) and openamr-upperbody-sw (Apache-2.0). Mixed repos rely on the type table in LICENSING.md, and the text of the second and third licence is not in the repo. Scope: Per repo: .github (CC BY 4.0 LICENSE; 49 .py, 22 .sh, 52 .yml under MIT by type; no MIT text). openamrobot-docs (CC BY 4.0; 71 .py, 74 .js, 16 .sh; 15 STEP and 14 STL; no MIT or CERN-OHL-P text). openamr-platform-hw (CERN-OHL-P; 47 .md, 41 images, 2 .py). openamr-platform-sw (MIT; 22 meshes declared CERN-OHL-P-2.0 in NOTICE.md line 49, text absent; 80 .md, 25 images). openamr-upperbody-sw, openamrobot-ui, openamrobot-interfaces, openamrobot-manifest, openamrobot-release, openamrobot-manipulation, openamrobot-embodied-ai (MIT; docs and images CC BY 4.0 by type, text absent). README licence sections that name only MIT: openamr-platform-sw README.md line 442, openamrobot-comm line 106, openamrobot-interfaces line 192, openamrobot-embodied-ai line 129.
- Why it matters: MIT and CC BY 4.0 require the licence text or a link with each copy; without a folder-level mapping a licensee cannot tell which licence covers a given file in a mixed repo.
- Fix: Add LICENSES/MIT.txt, LICENSES/CC-BY-4.0.txt and LICENSES/CERN-OHL-P-2.0.txt where that content exists, plus a REUSE.toml that maps folders to licences; check it in CI with "reuse lint".
- Work package: WP1

#### LIC-003 (Medium) .github

- Where: [.github, `LICENSING.md` line 14](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/LICENSING.md#L14)
- Evidence: SPDX-License-Identifier headers on project-authored code files: 0% in .github (0 of 124), openamrobot-ui (0 of 239), openamrobot-interfaces, openamrobot-manifest, openamrobot-embodied-ai, openamr-platform-fw and openamr-platform-hw; 29% openamr-platform-sw; 18% openamrobot-docs; 4% openamrobot-release. Scope: Good examples: openamr-upperbody-sw 95% (376 of 395) and openamrobot-manipulation 100% of code files. No wrong SPDX identifier was found on project files. 372 of the 376 headers in openamr-upperbody-sw have the SPDX line but no copyright line. Full table in Appendix B.
- Why it matters: LICENSING.md line 14 makes file-level SPDX declarations the tie-breaker in mixed repos, but most files have none, so the licence of a single copied file cannot be read from the file.
- Fix: Add "SPDX-License-Identifier" and the agreed copyright line to all project-authored source files and enforce it in the central repository-quality workflow.
- Work package: WP1

#### LIC-004 (Medium) openamr-platform-fw

- Where: [openamr-platform-fw, `boards/stm32/OpenAMRobot/Core/Src/main.c` line 9](https://github.com/openAMRobot/openamr-platform-fw/blob/bb03151de1bd174d293dde6e0b1de2c4cce9da1c/boards/stm32/OpenAMRobot/Core/Src/main.c#L9)
- Evidence: 11 CubeMX application files (Core/Inc 4, Core/Src 6, startup_stm32h723xx.s) carry "Copyright (c) 2026 STMicroelectronics. All rights reserved." and point to a LICENSE file that is not in the folder. boards/stm32/OpenAMRobot/README.md line 174 says these files are MIT. boards/stm32/OpenAMRobot/README.md line 174 says these generated files are under the repository MIT licence; the ST package licence file is not in the repo, so the exact ST terms for them could not be confirmed. Scope: File list: Core/Inc/main.h, stm32h7xx_hal_conf.h, stm32h7xx_it.h, stm32h7xx_nucleo_conf.h; Core/Src/main.c, stm32h7xx_hal_msp.c, stm32h7xx_it.c, syscalls.c, sysmem.c, system_stm32h7xx.c; startup_stm32h723xx.s.
- Why it matters: Project firmware written inside the USER CODE blocks sits under a vendor "all rights reserved" header with an AS-IS fallback and no stated licence grant, which contradicts the README.
- Fix: Keep the ST notice for the generated parts, add "SPDX-License-Identifier: MIT" and the Botshare copyright line for the project-authored parts in the USER CODE header block, and record the ST terms for generated code in NOTICE.md.
- Work package: WP2

#### LIC-005 (Medium) openamr-platform-fw

- Where: [openamr-platform-fw, `NOTICE.md` line 5](https://github.com/openAMRobot/openamr-platform-fw/blob/bb03151de1bd174d293dde6e0b1de2c4cce9da1c/NOTICE.md#L5)
- Evidence: NOTICE.md describes only "the Teensy 4.0" firmware and lists linorobot2 and PJRC. The vendored STM32 tree under boards/stm32/OpenAMRobot/Drivers (HAL 73 files, CMSIS 35 files, BSP 3 files) is not listed. Scope: Drivers/STM32H7xx_HAL_Driver/LICENSE.txt and Drivers/CMSIS/Device/ST/STM32H7xx/LICENSE.txt both refer to a Package_license file that is absent. BSP/STM32H7xx_Nucleo has no licence file. The inventory is in section 5.
- Why it matters: ST HAL (BSD-3-Clause fallback), Arm CMSIS (Apache-2.0) and the ST device and BSP files are redistributed; the org Third-Party Material Policy requires a record of source, version and licence for each.
- Fix: Add a NOTICE.md section per component (source package and version, copyright holder, licence, modified or not) and add the ST "Package_license" file that the two Drivers LICENSE.txt files refer to, or state the fallback licence that applies.
- Work package: WP2

#### LIC-006 (Medium) openamr-platform-fw

- Where: [openamr-platform-fw, `AUTHORS.md` line 45](https://github.com/openAMRobot/openamr-platform-fw/blob/bb03151de1bd174d293dde6e0b1de2c4cce9da1c/AUTHORS.md#L45)
- Evidence: A licence note under one named contributor says his control-loop changes "are contributed under Apache-2.0" and "Only the standalone documentation authored here is MIT". NOTICE.md line 17 says the new overlay logic is MIT. Scope: Related lines: NOTICE.md 17-18, README.md 173-174, CONTRIBUTING.md 11-12 all say documentation is MIT, while LICENSING.md line 8 says CC BY 4.0.
- Why it matters: A per-contributor licence statement inside the repo is not allowed under the CLA model, and it makes the outbound licence of project-authored firmware (Apache-2.0 or MIT) and of the docs (MIT or CC BY 4.0) contradictory.
- Fix: Remove the licence note from AUTHORS.md. State once in NOTICE.md that the five linorobot2-derived files stay Apache-2.0 as a third-party exception, all other firmware is MIT and documentation is CC BY 4.0; align README.md line 173 and CONTRIBUTING.md lines 11-12.
- Work package: WP2

#### LIC-007 (Medium) openamr-platform-hw

- Where: [openamr-platform-hw, `NOTICE.md` line 18](https://github.com/openAMRobot/openamr-platform-hw/blob/54ebd606e50236dd448776f159b2a7448c95406f/NOTICE.md#L18)
- Evidence: NOTICE.md says "Documentation, notes, and BOM: MIT (Copyright (c) 2026 OpenAMRobot)" and that CAD is "planned CERN-OHL-P-2.0 when added (directories are currently empty placeholders)". LICENSE is CERN-OHL-P-2.0 and the repo holds 85 CAD files. NOTICE.md line 20 also says the CAD folders are empty placeholders and lists no third-party file, while mechanical/ holds 133 files including supplier models. Scope: CHANGELOG.md line 40 records the earlier MIT state; history, no change needed.
- Why it matters: The notice contradicts LICENSE, README.md line 165 (documentation CC BY 4.0) and LICENSING.md, so a reader cannot tell which licence covers the docs, the BOM and the CAD.
- Fix: Rewrite the "Licensing summary" of NOTICE.md: CAD and drawings CERN-OHL-P-2.0, documentation and images CC BY 4.0, scripts MIT, vendor datasheets third-party (see datasheets/README.md).
- Work package: WP2

#### LIC-008 (Medium) openamr-platform-sw

- Where: [openamr-platform-sw, `NOTICE.md` line 49](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/NOTICE.md#L49)
- Evidence: NOTICE.md puts "the CAD-derived URDF/xacro and mesh source" under CERN-OHL-P-2.0, but those xacro files have no SPDX header, while 12 xacro files in openamr-upperbody-sw and combined_robot.urdf in openamrobot-docs carry "SPDX-License-Identifier: MIT". Scope: Examples: openamr-upperbody-sw/ros2/src/openamrobot_upperbody_description/urdf/openamrobot_upperbody.urdf.xacro line 2; openamrobot-docs/docs/assets/roadmap/model/combined_robot.urdf line 6. openamr-platform-sw/LICENSES/ has no CERN-OHL-P-2.0.txt.
- Why it matters: The same kind of file (robot description) is under two different licences depending on the repo, and LICENSING.md does not say whether URDF/xacro counts as software or as "CAD-derived robot geometry".
- Fix: Decide one rule (for example: mesh geometry CERN-OHL-P-2.0, URDF/xacro/SDF text MIT), write it into the org LICENSING.md table and add matching SPDX headers to ros2/src/openamrobot_description/urdf/*.
- Work package: WP2

#### LIC-009 (Medium) openamr-platform-sw

- Where: [openamr-platform-sw, `NOTICE.md` line 13](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/NOTICE.md#L13)
- Evidence: Old block "Project Ownership": "The OpenAMRobot organization maintains this repository" and "Contributions are accepted under the terms described in CONTRIBUTING.md and the repository LICENSE". The Botshare block is at the end of the same file. Scope: Same in 2 other repos: openamr-platform-fw NOTICE.md lines 10-13, openamr-platform-hw NOTICE.md lines 11-14. openamr-platform-sw AUTHORS.md line 120 adds its own contribution grant sentence ("By contributing to this repository, contributors agree ..."); replace it with a link to the CLA.
- Why it matters: The sentence describes an inbound-equals-outbound model and contradicts the Botshare CLA v2.0 (sublicensable licence to Botshare LTD); two ownership statements in one file.
- Fix: Delete the old "Project Ownership" block and the opening "OpenAMRobot and OpenAMR are project names" line; keep the Botshare LTD block as the only ownership statement.
- Work package: WP2

#### LIC-010 (Medium) openamrobot-embodied-ai

- Where: [openamrobot-embodied-ai](https://github.com/openAMRobot/openamrobot-embodied-ai/tree/5a08ccdea99f1d6c82ca1de44ca0f9562bc9b05d)
- Evidence: The repo has LICENSE (MIT) only. LICENSING.md and NOTICE.md are missing, and README.md has "MIT. See LICENSE" (line 129) without the "Ownership, licensing, and contributions" section that the other 14 public repos carry.
- Why it matters: This is the repo that will reference datasets and model weights; without LICENSING.md there is no statement of which licence applies to docs, datasets and models or who the steward is.
- Fix: Copy LICENSING.md and NOTICE.md from the org template and add the standard ownership section to README.md.
- Work package: WP2

#### LIC-011 (Medium) openamrobot-embodied-ai

- Where: [openamrobot-embodied-ai, `schemas/dataset_registry.schema.json` line 8](https://github.com/openAMRobot/openamrobot-embodied-ai/blob/5a08ccdea99f1d6c82ca1de44ca0f9562bc9b05d/schemas/dataset_registry.schema.json#L8)
- Evidence: A dataset release entry has 12 required fields (dataset_id, commits, bom_issue, capture_date, episodes, storage_uri, sha256, quality_status and others). There is no field for licence, source datasets or personal data.
- Why it matters: The org Third-Party Material Policy (lines 55 to 60) requires a card with sources and the proposed public licence for each dataset; a release can pass QA here with no licence at all.
- Fix: Add required fields "license" (SPDX id), "sources" (with licence each) and "personal_data" to the schema and make oa-dataset-qa fail when they are missing or not on the allowed list.
- Work package: WP2

#### LIC-012 (Medium) openamrobot-release

- Where: [openamrobot-release, `LICENSE` line 1](https://github.com/openAMRobot/openamrobot-release/blob/b1bbe4508a537d51b69b658f046a7934c756f1b1/LICENSE#L1)
- Evidence: LICENSE opens with a 23-line preamble (title, copyright line, "Current component licence map" of 8 repos) and only then the MIT text from line 25. GitHub reports the licence as NOASSERTION.
- Why it matters: Licence scanners and GitHub cannot identify the licence, and the component map in LICENSE lists 8 of the 15 public repos, so it will go stale.
- Fix: Make LICENSE the plain MIT text with the copyright line only. Move the component licence map and the "does not relicense" statement to LICENSING.md or NOTICE.md.
- Work package: WP2

#### LIC-013 (Medium) openamrobot-ui

- Where: [openamrobot-ui, `NOTICE.md` line 1](https://github.com/openAMRobot/openamrobot-ui/blob/e3fe82f4819b812b25a4d1f66c5ff57a87462c8b/NOTICE.md#L1)
- Evidence: 14 Roboto Mono TTF files in web/src/assets/fonts are Apache-2.0 (per the licence string inside the font) and have no licence file or notice. NOTICE.md is the generic 8-line text; the vendored JS notices are only in README.md from line 398.
- Why it matters: Apache-2.0 fonts are redistributed without the licence text and attribution; third-party notices spread over README.md are easy to lose in a release archive.
- Fix: Add LICENSES/Apache-2.0.txt, list the fonts (source, version, copyright) in NOTICE.md and move the roslibjs, ros2djs, nav2djs, EaselJS and EventEmitter2 notices from README.md into NOTICE.md.
- Work package: WP2

#### LIC-014 (Low) audits

- Where: [audits](https://github.com/openAMRobot/audits/tree/audit%2F2026-09-28)
- Evidence: The private repo has no LICENSE, no README and no NOTICE at the root (root holds .github, 2026-09-28-alignment-audit, digital-twin, night-shift).
- Why it matters: Extracts from this repo are copied into public repos; without a statement of owner and terms the status of the material is undefined if the repo is shared or opened.
- Fix: Add a short NOTICE.md: owner Botshare LTD, internal working material, not licensed for redistribution; public extracts take the licence of the target repo.
- Work package: WP2

#### LIC-015 (Low) openamr-platform-sw

- Where: [openamr-platform-sw, `ros2/src/openamrobot_nav2/test/test_copyright.py` line 1](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/ros2/src/openamrobot_nav2/test/test_copyright.py#L1)
- Evidence: 18 ament template test files (test_copyright.py, test_flake8.py, test_pep257.py in 6 packages) carry "Copyright 2015 Open Source Robotics Foundation, Inc." (or 2017) and the Apache-2.0 header. NOTICE.md does not list them. Scope: Same in openamrobot-ui: 3 files in ros2/src/openamr_ui_package/test/, and that repo has no LICENSES/Apache-2.0.txt.
- Why it matters: Third-party Apache-2.0 files in an MIT repo should be recorded so that nobody relabels them MIT.
- Fix: Add one NOTICE.md entry for the ament_python template tests (Open Source Robotics Foundation, Apache-2.0), or delete the tests that are not used.
- Work package: WP2

#### LIC-016 (Low) openamrobot-comm

- Where: [openamrobot-comm, `AUTHORS.md`](https://github.com/openAMRobot/openamrobot-comm/blob/a332dccf4259b1d28be84649e92cef231b21c518/AUTHORS.md)
- Evidence: AUTHORS.md is an empty file (0 bytes). Scope: Same in 2 other repos: openamrobot-docs/AUTHORS.md and openamrobot-interfaces/AUTHORS.md (0 bytes each).
- Why it matters: An empty authors file looks like an unfinished template and invites ad hoc ownership statements.
- Fix: Delete the file or replace it with one line that points to the org CONTRIBUTORS.md and the Git history.
- Work package: WP2

#### LIC-017 (Low) openamrobot-release

- Where: [openamrobot-release, `LICENSING.md` line 9](https://github.com/openAMRobot/openamrobot-release/blob/b1bbe4508a537d51b69b658f046a7934c756f1b1/LICENSING.md#L9)
- Evidence: The licence table stops after the hardware row. The org LICENSING.md has a fourth row (datasets, simulation assets, AI models) and the sentence that Botshare LTD may also offer the material under other terms; both are missing here. Scope: The LICENSING.md of the other 12 repos is identical to the org file except for absolute links.
- Why it matters: The release repo defines what a release archive must contain, so its licence map should not be narrower than the org standard.
- Fix: Regenerate LICENSING.md from the org file and keep the "Release-package requirements" section as an addition.
- Work package: WP2


### C. Third-party content and dependencies

Passed: slam_toolbox and nav2_amcl are used as separate packages apart from the one copied launch file; no GPL, AGPL, CC BY-SA, non-commercial or research-only material is committed; no model weights, datasets, rosbags or submodules are committed; OpenArm software repositories are Apache-2.0 at the pinned commits and are used unmodified as external dependencies; no OpenArm CAD is committed; no ST SLA0044 text, FreeRTOS, lwIP or CANopen stack is committed. Vendor datasheets are listed in section 5 and are not findings.

#### TPD-001 (Blocker) openamr-platform-sw

- Where: [openamr-platform-sw, `ros2/src/openamrobot_nav2/launch/online_async_launch.py` line 69](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/ros2/src/openamrobot_nav2/launch/online_async_launch.py#L69)
- Evidence: Modified copy of slam_toolbox launch/online_async_launch.py (LGPL-2.1 repository, branch jazzy): 72 of 79 code lines identical, including the string "[LifecycleLaunch] Slamtoolbox node is activating." No source or licence notice; the file sits under the package MIT licence. NOTICE.md line 27 says slam_toolbox "source is never copied into" OpenAMRobot code. Scope: The same file is in the commit pinned for v2.0.0-rc.1 (openamr-platform-sw 2ac40702), so the rc.1 source archive carries it. See also the Low finding on config/slam.yaml.
- Why it matters: The LGPL exception for slam_toolbox was approved only for use as a separate, unmodified runtime package, and this file puts LGPL-derived code inside an MIT package that commercial users rely on.
- Fix: Delete the copy and include the launch file that slam_toolbox installs (IncludeLaunchDescription with slam_params_file set to our file), or rewrite the launch file from scratch. Until then mark the file LGPL-2.1 with its source in NOTICE.md.
- Work package: WP0

#### TPD-002 (High) openamr-platform-fw

- Where: [openamr-platform-fw, `boards/teensy_4_0/linorobot2_overlay/firmware/platformio.ini` line 17](https://github.com/openAMRobot/openamr-platform-fw/blob/bb03151de1bd174d293dde6e0b1de2c4cce9da1c/boards/teensy_4_0/linorobot2_overlay/firmware/platformio.ini#L17)
- Evidence: The Gate A build uses `platform = teensy@5.1.0`, `framework = arduino` (lines 17-18) and `SPI` (line 35). Upstream Teensy 4 core files Stream.cpp, WString.cpp, IPAddress.cpp and WMath.cpp and the Wire library carry LGPL-2.1 headers; the SPI library is 'GPL version 2 or LGPL version 2.1'. They are linked statically into firmware.hex, which the workflow firmware-teensy-gate-a.yml uploads as an artifact. The approved LGPL exceptions cover only slam_toolbox and nav2_amcl, and THIRD_PARTY_POLICY.md line 46 forbids static combination with LGPL code without written approval. Scope: Headers were read on the upstream master branches of PaulStoffregen/cores, Wire and SPI on 12 Dec 2026, not in the exact package that teensy@5.1.0 downloads.
- Why it matters: Anyone who ships the Teensy firmware binary with closed changes must offer relinkable object files under the LGPL, which is a copyleft duty the project promises commercial users they will not have.
- Fix: Record a written Botshare decision for the Teensy core, Wire and SPI (approved exception limited to the release 001 Gate A board, with the relink duty stated in NOTICE.md), or retire the Teensy target once the STM32H723 firmware replaces it. Do not publish firmware binaries without the LGPL notice.
- Work package: WP4

#### TPD-003 (High) openamrobot-docs

- Where: [openamrobot-docs, `docs/assets/roadmap/model/openarm.js` line 1](https://github.com/openAMRobot/openamrobot-docs/blob/412127763fd6ccdb03db2f96082587707cd4a2cc/docs/assets/roadmap/model/openarm.js#L1)
- Evidence: The file holds the OpenArm 2.0 visual meshes of enactic/openarm_description (keys such as `assets/robot/openarm_v2.0/meshes/arm/visual/base_link.dae`), re-encoded. Upstream is Apache-2.0, Copyright Enactic, Inc. (LICENSE.txt at pin 14ff67b, no NOTICE file). The copy has no header; the pages say only 'from the upstream openarm_description URDF (upstream licence)' (exploded.html line 150, robot.html line 371, model.js line 10); the repo has no Apache-2.0 text and NOTICE.md names nothing. The roadmap check script fails the build when the rights holder's name appears in a roadmap page. Scope: Same meshes in tools/dark-store-sim/src/openarm_data.js and inlined in docs/assets/simulation/openamrobot2-dark-store-sim.html. docs/assets/roadmap/model/combined_robot.urdf and combined_robot_bp050.urdf carry `SPDX-License-Identifier: MIT` (line 6) although they contain the expanded upstream OpenArm description (195 openarm lines). The roadmap videos and stills that show the arms carry no credit. The MuJoCo clips are credited correctly (docs/assets/digital-twin/mujoco/NOTES.md line 6).
- Why it matters: Apache-2.0 section 4 requires a copy of the licence and a change notice with every redistributed copy, and the ground rule for OpenArm assets requires attribution; a checker that forbids the upstream name works against both.
- Fix: Add a header to the generated mesh files (source repo, commit, Apache-2.0, Copyright Enactic, Inc., 'converted from DAE'), add LICENSE-Apache-2.0 and a NOTICE.md entry, name the licence and holder in the page footers, and remove the upstream name from PARTNER_TERMS for attribution text. Label the two combined_robot URDF files MIT AND Apache-2.0.
- Work package: WP4

#### TPD-004 (Medium) openamr-platform-hw

- Where: [openamr-platform-hw, `datasheets/ZLTech/wheel_ZLLG80ASM250/readme.md` line 5](https://github.com/openAMRobot/openamr-platform-hw/blob/54ebd606e50236dd448776f159b2a7448c95406f/datasheets/ZLTech/wheel_ZLLG80ASM250/readme.md#L5)
- Evidence: The folder holds supplier CAD, not datasheets: two STEP models, one SLDASM, two DWG drawings and a zip with a further STEP and DWG (about 45 MB). The readme says the B2 V1.01 set was 'received from ZLTECH on 2026-10-10'. No permission to republish and no supplier terms are recorded.
- Why it matters: Supplier CAD sent to a customer by email is not public material, so its redistribution in a repository under CERN-OHL-P-2.0 has no visible legal basis.
- Fix: Get written permission from ZLTECH to publish these files and record it in the readme and NOTICE.md, or replace the CAD with a link and keep only the PDF drawing.
- Work package: WP4

#### TPD-005 (Medium) openamr-platform-hw

- Where: [openamr-platform-hw, `mechanical/cad/Full_assembly_STEP/MMP.00.00.00.000_full_assembly.STEP.zip`](https://github.com/openAMRobot/openamr-platform-hw/blob/54ebd606e50236dd448776f159b2a7448c95406f/mechanical/cad/Full_assembly_STEP/MMP.00.00.00.000_full_assembly.STEP.zip)
- Evidence: The 139 MB assembly (1,599 product names) embeds supplier models: Orbbec Gemini 336L, Benewake TF-Luna, MaxBotix HRXL-MaxSonar-WR, ZLAC8015D driver, a Jetson Orin NX carrier board, a mikroBUS board, Samtec, Molex and JST connectors, Blickle wheels and castors (GEVN_200_30H7_754372, LPA-VSTH_35K_603175), Rexnord UCFL 205 and 206 bearing units, EMAS buttons and a ZD gearmotor. Source and terms of none of them are recorded, and the repository LICENSE is CERN-OHL-P-2.0. Scope: Same supplier models in mechanical/cad/SW17_3D_model/MMP.00.00.00.000_Multipurpose_mobile_platform.zip (89 files, also RPLIDAR A1M8, a camera module, E18-D80NK and JSN-SR04T sensor models) and in mechanical/cad/production_files/MMP.03.00.00.000 Wheel assembly.STEP (Blickle wheel, Rexnord bearing units).
- Why it matters: The repository licence appears to cover supplier geometry that Botshare does not own, so the outbound licence grant is wrong for those bodies and each supplier keeps a takedown claim.
- Fix: List the embedded supplier models with source and terms in NOTICE.md and state that CERN-OHL-P-2.0 covers only the MMP, PT1 and OAMR2 parts, or publish the assembly with supplier parts replaced by envelopes, as the docs roadmap model already does.
- Work package: WP4

#### TPD-006 (Medium) openamr-platform-hw

- Where: [openamr-platform-hw, `AUTHORS.md` line 45](https://github.com/openAMRobot/openamr-platform-hw/blob/54ebd606e50236dd448776f159b2a7448c95406f/AUTHORS.md#L45)
- Evidence: The mechanical design is credited to a named maintainer 'and the OpenAMRobot design team' with no further names. The 2022-2023 SolidWorks set has empty author and organisation fields in every STEP header, the drawing PDFs give only a Windows machine account as author, and the title-block fields 'Drawn by' and 'Checked' are empty. The SolidWorks project zip also contains `DR1.00.00.00.000 Disinfection robot.SLDASM` (13 MB), an assembly of another product. Nine parts and the full assembly exported from Autodesk software in October 2026 came in with commit 6c32fba (PR #20) from an external contributor; the same commit deleted the SolidWorks sources of the front and back panels.
- Why it matters: Without a named author or an assignment record for the original CAD, Botshare cannot show that it holds the rights it licenses under CERN-OHL-P-2.0, and the CLA cannot be matched to the people who drew it.
- Fix: Record who drew the 2022-2023 CAD and under which agreement the rights passed to Botshare LTD, confirm the CLA for the author of commit 6c32fba, and remove the unrelated DR1 assembly from the project zip or state its owner.
- Work package: WP4

#### TPD-007 (Medium) openamr-platform-hw

- Where: [openamr-platform-hw, `mechanical/renderings/OpenAMRobot_AI_ecosystem.png`](https://github.com/openAMRobot/openamr-platform-hw/blob/54ebd606e50236dd448776f159b2a7448c95406f/mechanical/renderings/OpenAMRobot_AI_ecosystem.png)
- Evidence: Seven images in mechanical/renderings (OpenAMR_03, _04, _05, _10, _15_c, Open_AMR_.png, OpenAMRobot_AI_ecosystem.png) are marketing pictures of a dual-arm robot with no source, tool or author stated; the PNG files carry no metadata. The ecosystem picture shows the logos of NVIDIA, PyTorch, OpenCV, ROS 2, Gazebo and GitHub, and the arms resemble OpenArm arms. Scope: docs/assets/openamrobot-logo.jpg in openamrobot-docs is a picture of the same family (460 x 460, no metadata).
- Why it matters: Images of unknown origin and third-party logos sit in a repository whose licence map offers images under CC BY 4.0, which Botshare cannot grant for other owners' marks.
- Fix: State the origin of each picture (tool, author, date) in mechanical/README.md, exclude third-party logos from the CC BY 4.0 grant in NOTICE.md or remove them, and credit OpenArm where its arms are shown.
- Work package: WP4

#### TPD-008 (Medium) openamr-platform-sw

- Where: [openamr-platform-sw, `ros2/src/openamrobot_sil/package.xml` line 25](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/ros2/src/openamrobot_sil/package.xml#L25)
- Evidence: <exec_depend>python3-can</exec_depend>. python-can is LGPL-3.0-only (PyPI metadata). It is imported ("import can") in 19 Python files of openamrobot_sil, including canbus.py line 4 and the vendored can_sil emulators. NOTICE.md lines 21 to 30 approve only slam_toolbox and nav2_amcl. Scope: Also installed by openamr-upperbody-sw workflows (baseline1-acceptance.yml line 268, build1-scene-tests.yml line 180, build1-arm-diagnostics.yml line 152) and by openamrobot-manifest tools/bootstrap_digital_twin.sh line 77.
- Why it matters: An LGPL library outside the two approved exceptions is a runtime dependency of the software-in-the-loop stack and of the supported Digital Twin install.
- Fix: Either approve python-can as a third separate-component exception in THIRD_PARTY_POLICY.md and NOTICE.md, or replace it with the Python standard library SocketCAN socket (socket.AF_CAN).
- Work package: WP4

#### TPD-009 (Medium) openamr-platform-sw

- Where: [openamr-platform-sw, `ros2/src/openamrobot_perception/package.xml` line 14](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/ros2/src/openamrobot_perception/package.xml#L14)
- Evidence: <exec_depend>camera_ros</exec_depend>. camera_ros is MIT but links libcamera, whose core is LGPL-2.1-or-later (libcamera COPYING.rst). docs/real_robot/01_bringup.md line 45 requires a source-built "RPi libcamera fork + camera_ros" workspace on the robot. Not in the approved list, not pinned in openamrobot-manifest.
- Why it matters: The real-robot camera path depends on an LGPL library that has no approval record and no pinned source, so its licence terms and version are not controlled.
- Fix: Approve libcamera as a separate-component exception (dynamic linking, unmodified) in THIRD_PARTY_POLICY.md and NOTICE.md, and pin the Raspberry Pi libcamera fork and camera_ros commits in openamrobot.repos.
- Work package: WP4

#### TPD-010 (Medium) openamr-platform-sw

- Where: [openamr-platform-sw, `NOTICE.md` line 21](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/NOTICE.md#L21)
- Evidence: The section "Approved LGPL dependencies" lists two packages. The stack also pulls, without any record: orocos_kdl (LGPL-2.1-or-later) through robot_state_publisher (exec_depend in 11 packages) and the MoveIt KDL plugin (upperbody kinematics.yaml line 21); Qt5 (LGPL-3.0) through rviz2 and moveit_ros_visualization; PyQt5 (GPL-3.0) through joint_state_publisher_gui (openamrobot_description/package.xml line 14, Dockerfile line 35); iproute2 (GPL-2.0, exec_depend in 3 packages). CI only: yamllint (GPL-3.0-or-later), ffmpeg with libx264, gdb, can-utils, gcc-arm-none-eabi. Scope: Same gap in openamr-upperbody-sw (NOTICE.md has no approved-dependency section; build1_scene/package.xml line 46 depends on nav2_amcl; openamrobot_upperbody_bringup/package.xml line 19 on joint_state_publisher_gui), openamrobot-manipulation (robot_state_publisher, MoveIt) and openamrobot-manifest (manifest-validation.yml line 30 installs yamllint). All are separate packages or processes; none is vendored.
- Why it matters: By the project's own rule every copyleft component needs an approval record, and a commercial integrator reading NOTICE.md would believe slam_toolbox and nav2_amcl are the only ones.
- Fix: Add one register to openAMRobot/.github THIRD_PARTY_POLICY.md with three classes (approved LGPL libraries linked dynamically and unmodified; GPL programs run only as separate processes; CI-only tools) and link it from each NOTICE.md. Drop joint_state_publisher_gui from exec_depend or mark it optional.
- Work package: WP4

#### TPD-011 (Medium) openamr-platform-sw

- Where: [openamr-platform-sw, `ros2/src/openamrobot_description/meshes/collision/lidar_link.STL`](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/ros2/src/openamrobot_description/meshes/collision/lidar_link.STL)
- Evidence: Legacy SolidWorks export: lidar_link.STL has 5,078 triangles in a 97 x 70 x 57 mm box (the outline of a Slamtec RPLIDAR A1); the four castor meshes have 8,430 triangles each, the drive wheels 10,140. NOTICE.md lines 45 to 49 license the full mesh set as CERN-OHL-P-2.0 and name only OpenAMRobot CAD as source. NOTICE.md line 66 says of the new visual meshes that no vendor CAD geometry is redistributed; no such statement covers meshes/collision. Scope: Not verified: I could not tell from the files whether the part geometry was drawn by the project or imported from vendor models. base_link.STL (12.4 MB, 247,580 triangles) is the whole legacy chassis and may contain the same parts.
- Why it matters: Detailed geometry of purchased parts (lidar, castors, wheels) may come from vendor CAD models, which Botshare cannot relicense under CERN-OHL-P-2.0.
- Fix: Confirm who modelled these parts. If they come from vendor CAD, replace the 12 legacy collision STL files and urdf/robot.sdf (the README says no launch file uses them) with generated envelopes, as already done for meshes/visual.
- Work package: WP4

#### TPD-012 (Medium) openamr-upperbody-hw

- Where: [openamr-upperbody-hw, `docs/mechanical/upper_body_option_B.md` line 96](https://github.com/openAMRobot/openamr-upperbody-hw/blob/464e3bc8c1a3c8a65776c49f6a6345408d74e042/docs/mechanical/upper_body_option_B.md#L96)
- Evidence: The table 'Pending from supplier CAD' plans to take the 'OpenArm J1_A plate outline' (line 96) and the camera bracket height (line 99) from 'OpenArm CAD'. The OpenArm CAD repository enactic/openarm_hardware is CERN-OHL-S-2.0 (strongly reciprocal), a licence the third-party policy lists as 'Not accepted'. None of the eight repositories records that licence. No OpenArm CAD file is committed today in the hardware repositories. Scope: The software and description repositories of OpenArm (openarm, openarm_description, openarm_ros2, openarm_can) are Apache-2.0. Licences were read from the upstream LICENSE files on 12 Dec 2026.
- Why it matters: Geometry copied from a CERN-OHL-S-2.0 design into project CAD would put the derived part under the reciprocal licence, against the permissive-only rule.
- Fix: Record in this file and in NOTICE.md that OpenArm hardware is CERN-OHL-S-2.0 and is referenced only: take interface dimensions (hole positions, mount frame) as measured values, do not import or trace OpenArm bodies into project CAD, and keep OpenArm bodies out of any published full-robot STEP.
- Work package: WP4

#### TPD-013 (Medium) openamrobot-ui

- Where: [openamrobot-ui, `web/src/assets/temp/camera.png`](https://github.com/openAMRobot/openamrobot-ui/blob/e3fe82f4819b812b25a4d1f66c5ff57a87462c8b/web/src/assets/temp/camera.png)
- Evidence: A photograph of a hospital reception desk with Spanish-language wall signs (802 x 486 px, no metadata). No source or licence is stated and no file under web/src refers to it. The same folder holds round.png with an 'H2O2' label, a leftover of another product.
- Why it matters: A photo that looks taken from the web or a stock library is distributed under the repository's MIT licence with no right to do so on record.
- Fix: Delete web/src/assets/temp/camera.png and round.png, or replace the photo with a project-made image and state its source.
- Work package: WP4

#### TPD-014 (Low) openamr-platform-fw

- Where: [openamr-platform-fw, `boards/teensy_4_0/linorobot2_overlay/firmware/platformio.ini` line 95](https://github.com/openAMRobot/openamr-platform-fw/blob/bb03151de1bd174d293dde6e0b1de2c4cce9da1c/boards/teensy_4_0/linorobot2_overlay/firmware/platformio.ini#L95)
- Evidence: The file keeps 10 upstream ESP32 and Pico environments that the project does not build (lines 78-303). They pull `madhephaestus/ESP32Servo` (LGPL-2.1 per its source header, 8 places from line 95), the arduino-esp32 core (LGPL-2.1), `gbr1/rp2040-encoder-library` (LGPL-3.0, lines 285 and 300) and an unpinned platform from a personal fork URL (lines 277 and 292).
- Why it matters: A reader who builds one of these environments gets LGPL code linked into firmware published under the project name, with no notice and no pin.
- Fix: Delete the environments that OpenAMRobot does not support from the overlay file, or mark them 'upstream, not built, LGPL dependencies' in NOTICE.md.
- Work package: WP4

#### TPD-015 (Low) openamr-platform-sw

- Where: [openamr-platform-sw, `ros2/src/openamrobot_nav2/config/slam.yaml` line 1](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/ros2/src/openamrobot_nav2/config/slam.yaml#L1)
- Evidence: Parameter file follows slam_toolbox config/mapper_params_online_async.yaml (LGPL-2.1 repository): 38 of 52 lines identical and in the same order, upstream comments removed, values retuned. No source stated.
- Why it matters: It is a second file taken from the LGPL repository, which the approval condition and NOTICE.md say does not happen.
- Fix: State the source in the file header and in NOTICE.md, or regenerate the file from the documented slam_toolbox parameter list with only the values OpenAMRobot sets.
- Work package: WP4

#### TPD-016 (Low) openamr-platform-sw

- Where: [openamr-platform-sw, `NOTICE.md` line 36](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/NOTICE.md#L36)
- Evidence: NOTICE names the docking texture as "tag0_big.png"; that file does not exist. The folder holds apriltag_36h11_id0.png, _id1.png and _id2.png (200 x 200 px), and no licence file next to them (the station_alignment textures have LICENSE.apriltag-imgs). Also not listed: 18 ament template tests (test_copyright.py, test_flake8.py, test_pep257.py in 6 packages) that carry "Copyright 2015/2017 Open Source Robotics Foundation" Apache-2.0 headers.
- Why it matters: BSD-2-Clause and Apache-2.0 both require the notice to travel with the copies, and a NOTICE that names a missing file cannot be checked.
- Fix: Correct the entry to the three real file names and IDs, add LICENSE.apriltag-imgs to that textures folder and its install rule, and add one NOTICE line for the OSRF template tests.
- Work package: WP4

#### TPD-017 (Low) openamr-upperbody-sw

- Where: [openamr-upperbody-sw, `simulation/sim_pins.yaml` line 46](https://github.com/openAMRobot/openamr-upperbody-sw/blob/59fa06700269d3350cdfb396bab35b4fa145fcfa/simulation/sim_pins.yaml#L46)
- Evidence: container_image: nvcr.io/nvidia/isaac-sim:5.1.0 is pinned with no licence entry (the openarm_mujoco pin above it has "licence: Apache-2.0"). The documented command passes "-e ACCEPT_EULA=Y" (docs/simulators.md line 362, .github/workflows/simulators.yml line 248). NOTICE.md and LICENSING.md do not mention NVIDIA terms. The docs say Isaac Sim was never run.
- Why it matters: The Isaac Sim container is under NVIDIA licence terms that the user accepts by that flag; they are the only proprietary terms in the simulation path and they are not recorded.
- Fix: Record the Isaac Sim licence (name, URL, date read) in sim_pins.yaml and docs/simulators.md, say that accepting the EULA is the user's own act, and keep Isaac Sim optional.
- Work package: WP4

#### TPD-018 (Low) openamr-upperbody-sw

- Where: [openamr-upperbody-sw, `ros2/src/openamrobot_upperbody_moveit/config/moveit_controllers.yaml` line 1](https://github.com/openAMRobot/openamr-upperbody-sw/blob/59fa06700269d3350cdfb396bab35b4fa145fcfa/ros2/src/openamrobot_upperbody_moveit/config/moveit_controllers.yaml#L1)
- Evidence: Header says SPDX MIT and "Written for OUR controllers", but 39 of 50 lines match enactic/openarm_ros2 openarm_bimanual_moveit_config/config/openarm_v2.0/moveit_controllers.yaml @ 4e837e1 (Apache-2.0, Copyright 2026 Enactic, Inc.) in the same order. Second case: config/ompl_planning.yaml line 3 says the pipeline block is "copied" from MoveIt default_configs/ompl_planning.yaml (BSD-3-Clause). Neither is in NOTICE.md.
- Why it matters: Six other OpenArm-derived files in this repository are correctly marked Apache-2.0 with attribution; these two are labelled MIT only, which is inconsistent.
- Fix: Either add both files to the NOTICE.md table with their upstream source and licence, or record in the header why the content is not a derived copy (controller names and joint lists dictated by the model).
- Work package: WP4

#### TPD-019 (Low) openamr-upperbody-sw

- Where: [openamr-upperbody-sw, `NOTICE.md` line 26](https://github.com/openAMRobot/openamr-upperbody-sw/blob/59fa06700269d3350cdfb396bab35b4fa145fcfa/NOTICE.md#L26)
- Evidence: The section on the generated MuJoCo model covers only the 16 finger collision meshes of openarm_mujoco. simulation/openamr_sim/mjcf.py lines 186 to 197 also converts openarm_description DAE meshes to OBJ and rewrites mirrored meshes into the generated model ("dae_to_obj", "mirror_applied"). NOTICE.md says "A release artefact that contains the generated model carries this section".
- Why it matters: A published generated model would contain modified copies of Apache-2.0 OpenArm meshes whose change notice (Apache-2.0 section 4(b)) is missing from the text that is meant to travel with it.
- Fix: Extend the NOTICE section to name the openarm_description meshes, the pin, and the two conversions. Generated models stay build products and are not committed (confirmed: no mesh file of OpenArm is in the repository).
- Work package: WP4

#### TPD-020 (Low) openamrobot-docs

- Where: [openamrobot-docs, `NOTICE.md` line 3](https://github.com/openAMRobot/openamrobot-docs/blob/412127763fd6ccdb03db2f96082587707cd4a2cc/NOTICE.md#L3)
- Evidence: NOTICE.md has only the ownership paragraph. The repository carries two three.js r160 bundles (MIT, banner kept, docs/assets/roadmap/model/three-r160.min.js and three-r160-store.min.js), Barlow, Barlow Semi Condensed and IBM Plex Mono fonts inlined as base64 in seven HTML pages (OFL-1.1, credited in the page footers), OpenArm meshes (see the separate finding) and MuJoCo renders.
- Why it matters: The licensing standard names NOTICE.md as the record of third-party terms, and for this repository the record is empty.
- Fix: Add a third-party section to NOTICE.md with file, upstream, version and licence for each item.
- Work package: WP4

#### TPD-021 (Low) openamrobot-docs

- Where: [openamrobot-docs, `docs/assets/hardware/openamrobot2-general-arrangement.html` line 6](https://github.com/openAMRobot/openamrobot-docs/blob/412127763fd6ccdb03db2f96082587707cd4a2cc/docs/assets/hardware/openamrobot2-general-arrangement.html#L6)
- Evidence: The page loads Barlow and Barlow Condensed from fonts.googleapis.com (lines 5-6). docs/about/visual-identity.md line 22 says the site 'does not fetch these fonts from a third-party font service'. The fonts are OFL-1.1, so the licence is fine; the page has no font credit.
- Why it matters: The published page contradicts the stated practice and sends each visitor's address to a third party.
- Fix: Inline the fonts as the roadmap pages do and add the OFL-1.1 credit line.
- Work package: WP4

#### TPD-022 (Low) openamrobot-embodied-ai

- Where: [openamrobot-embodied-ai, `ros2/openamrobot_ai_recorder/test/test_flake8.py` line 1](https://github.com/openAMRobot/openamrobot-embodied-ai/blob/5a08ccdea99f1d6c82ca1de44ca0f9562bc9b05d/ros2/openamrobot_ai_recorder/test/test_flake8.py#L1)
- Evidence: The file body is identical to the ROS 2 ament_python template (ros2/ros2cli, "Copyright 2017 Open Source Robotics Foundation, Inc.", Apache-2.0), but the copyright and licence header has been removed. Same for test_pep257.py and for both files in ros2/openamrobot_policy_runner/test (4 files).
- Why it matters: Apache-2.0 section 4(c) requires copyright notices to be kept in copies, and without the header the files read as Botshare MIT code.
- Fix: Restore the upstream Apache-2.0 header in the four files (as openamr-platform-sw does) and list them in a NOTICE.md.
- Work package: WP4

#### TPD-023 (Low) openamrobot-manifest

- Where: [openamrobot-manifest, `openamrobot.repos` line 19](https://github.com/openAMRobot/openamrobot-manifest/blob/9681dafeffd4a8ee7b77b2973afa5b166b2827af/openamrobot.repos#L19)
- Evidence: The manifest pins third-party sources: Slamtec/sllidar_ros2 @ 34300099 (BSD-2-Clause) and micro-ROS/micro-ROS-Agent @ 7c932329 (Apache-2.0) here, and enactic/openarm_description, openarm_ros2 and openarm_can (Apache-2.0) in releases/v2.0.0-rc.1-digital-twin.repos lines 18 to 29. Neither the .repos files nor NOTICE.md (generic three paragraphs) state their licences.
- Why it matters: The manifest is the one place that defines what third-party source enters a workspace and a release archive, so it is where a licence check has to be visible.
- Fix: Add a licence comment to each third-party entry and a table of the five repositories with pin and licence to NOTICE.md; let tools/check_manifest.py fail on a non-openAMRobot URL without a recorded licence.
- Work package: WP4

#### TPD-024 (Low) openamrobot-manifest

- Where: [openamrobot-manifest, `ci/ros2-image.txt` line 1](https://github.com/openAMRobot/openamrobot-manifest/blob/9681dafeffd4a8ee7b77b2973afa5b166b2827af/ci/ros2-image.txt#L1)
- Evidence: Pins ghcr.io/openamrobot/ci-ros2-jazzy by sha256 digest as the "candidate ROS 2 Jazzy CI image" (README.md lines 195 to 202). No Dockerfile or build recipe for this image is in any of the 16 audited repositories, and no workflow in the 8 repos of this group uses it.
- Why it matters: An image published under the organization's name redistributes whatever is inside it, and without a recipe its contents and their licences cannot be reviewed.
- Fix: Commit the Dockerfile that builds the image (with its base image digest) next to ci/ros2-image.txt, or remove the reference until the image is adopted.
- Work package: WP4

#### TPD-025 (Low) openamrobot-release

- Where: [openamrobot-release, `release-metadata/v2.0.0-rc.1/RELEASE_NOTES.md` line 165](https://github.com/openAMRobot/openamrobot-release/blob/b1bbe4508a537d51b69b658f046a7934c756f1b1/release-metadata/v2.0.0-rc.1/RELEASE_NOTES.md#L165)
- Evidence: The Licences section names MIT, CERN-OHL-P-2.0, CC-BY-4.0 and the Apache-2.0 derived files, but not the two third-party source trees that the archive contains (src/sllidar_ros2, src/micro_ros_agent, lines 160 and 161). RC1_RELEASE.md lines 76 to 79 does state them ("package declares BSD", "Apache-2.0").
- Why it matters: The release notes are what a downstream user reads; third-party code shipped inside the archive should be named there with its licence.
- Fix: Add one sentence to the Licences section: sllidar_ros2 is BSD-2-Clause (Slamtec, RoboPeak) and micro-ROS-Agent is Apache-2.0, both unmodified and with their own licence files.
- Work package: WP4

#### TPD-026 (Low) openamrobot-ui

- Where: [openamrobot-ui, `README.md` line 398](https://github.com/openAMRobot/openamrobot-ui/blob/e3fe82f4819b812b25a4d1f66c5ff57a87462c8b/README.md#L398)
- Evidence: The third-party notices (lines 398-540) cover the five JavaScript files in web/public/ros and are correct. Not listed: 14 Roboto Mono TTF files in web/src/assets/fonts (Apache-2.0 per the font name table, Copyright 2015 The Roboto Mono Project Authors), 11 SVG icons in web/src/assets/icons with no stated source, and three ament test templates with an Apache-2.0 header of Open Source Robotics Foundation (ros2/src/openamr_ui_package/test/test_copyright.py, test_flake8.py, test_pep257.py). NOTICE.md lists no third-party material.
- Why it matters: Apache-2.0 fonts need the licence text with every copy, and icons without a stated source cannot be cleared.
- Fix: Add the fonts (with the Apache-2.0 text), the origin of the icons and the three template files to the third-party notices, and point NOTICE.md to that section.
- Work package: WP4


### D. Contribution process

Passed: every repository CONTRIBUTING.md names both DCO and the contributor agreement with the correct version wording; the DCO app does not exempt members; all 15 accounts that opened pull requests since 22 November 2026 show a passing agreement status; no agreement configuration with allowlists is stored in the repositories.

#### CON-001 (High) (organization)

- Where: [(organization)](https://github.com/openAMRobot/.github/blob/main/DCO.md)
- Evidence: DCO is a required check, but merges through the admin bypass ignore it. 16 of the 176 sampled merged pull requests had a failing DCO check on their head; 3 of them after 22 Nov 2026: openamr-platform-hw #47 and #48 (merged 24 Nov) and openamr-upperbody-fw #19 (merged 24 Nov). On the default branches of the 15 public repos, 20 of 379 commits since 13 Sep 2026 carry no Signed-off-by line; all 20 are authored by BotshareAI: .github e841ec5; openamr-platform-fw 9dee15d; openamr-platform-hw 138c1b6, de71e07; openamr-upperbody-fw 347f593; openamr-upperbody-sw 0e77a95; openamrobot-comm 73fa694; openamrobot-docs a1309d9, 5e3ecc8; openamrobot-embodied-ai 5a08ccd, 936ff3f, 56bbd36, 4865127, a59c95e; openamrobot-interfaces 265b1f0; openamrobot-manipulation d13fc6d; openamrobot-release b1bbe45, e3e6b4d, 22bc3dc, 2ad1614.
- Why it matters: The rule is a sign-off on every commit. Commits without it have no recorded certificate of origin, and the gaps are on the account that merges AI-written work.
- Fix: Close the bypass (see the branch protection finding), require sign-off on web commits in every repo, and add remediation sign-offs for the 20 commits.
- Work package: WP3

#### CON-002 (High) (organization)

- Where: [(organization)](https://github.com/orgs/openAMRobot/teams/openamrobot2-0_leads)
- Evidence: The written rule is that contributors work in forks. Of 208 pull requests opened in the public repos since 22 Nov 2026, 185 come from branches inside the organization: 125 by BotshareAI, 53 by 11 other contributors, 7 by the harness bot. 23 come from forks. Team openamrobot2-0_leads (15 members) has write on 14 repos. The repos hold many working branches: 149 in openamr-upperbody-sw, 77 in openamr-platform-sw, 58 in openamr-platform-fw, 49 in openamrobot-docs.
- Why it matters: Write access for contributors means unreviewed code and files sit on branches of the official repos under the project name, before any agreement or licence check has run on them.
- Fix: Decide who may create branches in the org repos (maintainers and named area owners), reduce the leads team to triage for everybody else, and delete merged and abandoned branches.
- Work package: WP3

#### CON-003 (High) .github

- Where: [.github](https://github.com/openAMRobot/openamrobot-embodied-ai/commit/90c2ba546f39d69bc3d95392078a88e26f1a55b1)
- Evidence: 36 commits on the default branches of the 15 public repos carry a Signed-off-by from an AI identity (`Claude <noreply@anthropic.com>`, `OpenAI Codex`, `openamrobot-harness[bot]`). In 28 of them it is the only sign-off: 14 on 7 Dec 2026 (one per repo except openamrobot-comm, 'invite contributors'), 1 on 6 Dec, 12 on 17 Sep, 1 on 11 Oct 2026. Two are authored and committed as Claude: openamrobot-embodied-ai 90c2ba5 and openamrobot-release d63e80f.
- Why it matters: An AI tool cannot certify the DCO, so these commits have no valid human sign-off although the DCO check passed.
- Fix: Add a rule and a check that rejects Signed-off-by lines from AI or bot identities, and have the human author add a remediation sign-off for the 28 commits.
- Work package: WP3

#### CON-004 (High) audits

- Where: [audits, `.github/workflows/night-shift-run.yml` line 65](https://github.com/openAMRobot/audits/blob/audit/2026-09-28/.github/workflows/night-shift-run.yml#L65)
- Evidence: Lines 65 to 66 and 78 to 79 set the git identity of the AI agent from packages.yaml `author_name` / `author_email`; 12 packages set a human name and the project address (first at packages.yaml lines 16 to 17). Lines 136 and 146 make the agent commit with `git commit -s`. On the public branch checked (openamr-platform-fw 7f470f1) author, committer and Signed-off-by are that human on the 14 commits above the human base; 8 of the 14 carry no AI co-author trailer.
- Why it matters: A DCO sign-off is a personal certification by the person named; here an AI agent produces it under a human name, which AGENTS.md line 74 forbids and which hides AI authorship in the history.
- Fix: Let the agent commit as the harness bot without sign-off, and let the adopting person add their own sign-off after review. Require an AI co-author trailer on every agent commit.
- Work package: WP0

#### CON-005 (High) openamr-platform-hw

- Where: [openamr-platform-hw, `CONTRIBUTING.md` line 11](https://github.com/openAMRobot/openamr-platform-hw/blob/54ebd606e50236dd448776f159b2a7448c95406f/CONTRIBUTING.md#L11)
- Evidence: Line 11: 'Documentation and BOM contributions are accepted under MIT (LICENSE), (c) OpenAMRobot.' Lines 12 to 13: hardware design files 'will be CERN-OHL-P-2.0; do not add design files until that carve-out is in place'. The LICENSE file is CERN-OHL-P-2.0, LICENSING.md puts documentation under CC BY 4.0, and mechanical/ already holds 133 files.
- Why it matters: The contributor is told a licence and a copyright holder that contradict the repository licence, the licence map and CLA v2.0 (contributors keep ownership).
- Fix: Replace the section with the licence map of LICENSING.md and drop the '(c) OpenAMRobot' wording.
- Work package: WP2

#### CON-006 (Medium) (organization)

- Where: [(organization)](https://github.com/openAMRobot/.github/blob/main/CLA_RECORDKEEPING.md)
- Evidence: Agreement status of contributors since 22 Nov 2026, from the license/cla status on pull request heads: all 15 accounts that opened pull requests show a passing status on at least one pull request. Open cases: openamrobot-manipulation #18 (author adoodevv, status pending, not signed); openamr-platform-fw #88 and openamr-upperbody-fw #15 (opened by BotshareAI and the harness bot, status pending: a commit author inside the pull request has not signed, the identity is visible only in the CLA Assistant comment). Commit authors on default branches since 22 Nov who opened no pull request themselves and whose signature cannot be seen from this data: suhaslord (openamr-platform-sw), Tushargoel230 (openamr-upperbody-sw), and the account claude (openamrobot-embodied-ai, openamrobot-release). The harness bot shows a passing status, which points to an allowlist in CLA Assistant that is not visible to this session. Pull requests merged before the activation date without an agreement status (August and September 2026) are expected and not counted.
- Why it matters: A passing status tells that somebody signed or was allowlisted, not who and which version. The record of who granted the licence is the core of the IP position.
- Fix: Export the signature list from CLA Assistant, match it against these handles, record the allowlist in CLA_RECORDKEEPING.md, and do not allowlist AI or bot identities.
- Work package: WP3

#### CON-007 (Medium) .github

- Where: [.github, `.github/dco.yml` line 3](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/.github/dco.yml#L3)
- Evidence: Lines 3 to 5: `allowRemediationCommits: individual: true, thirdParty: false`. The same file (identical hash) is in all 15 public repos. No `require.members: false`, so org members are not exempt. Scope: same in 14 other repos: every public product repo carries the identical .github/dco.yml. The private audits repo has none.
- Why it matters: With individual remediation a commit without Signed-off-by passes the DCO check once a later commit declares the sign-off, so 'Signed-off-by on every commit' is not literally met.
- Fix: Decide whether remediation commits are acceptable; if the rule stays 'every commit', remove the block in all 15 repos.
- Work package: WP3

#### CON-008 (Medium) .github

- Where: [.github, `.github/PULL_REQUEST_TEMPLATE.md` line 62](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/.github/PULL_REQUEST_TEMPLATE.md#L62)
- Evidence: 12 repos carry their own older template (11 to 31 lines), so the org template never applies there: openamr-platform-fw, openamr-platform-hw, openamr-upperbody-fw, openamr-upperbody-hw, openamr-upperbody-sw, openamrobot-comm, openamrobot-docs, openamrobot-embodied-ai, openamrobot-manifest, openamrobot-manipulation, openamrobot-release, openamrobot-ui. None has an AI disclosure section, a Decisions impact question or a provenance-card box; 9 have no licence box. Scope: Only openamr-platform-sw, openamrobot-interfaces and audits inherit the org template. Table D2 in the notes.
- Why it matters: AI_CONTRIBUTION_POLICY.md requires AI disclosure in the PR description and CONTRIBUTING.md section 4 lists sections that these templates do not have.
- Fix: Delete the repo templates so the org template is inherited, or copy the org template into each repo.
- Work package: WP3

#### CON-009 (Medium) audits

- Where: [audits, `night-shift/packages.yaml` line 274](https://github.com/openAMRobot/audits/blob/audit/2026-09-28/night-shift/packages.yaml#L274)
- Evidence: Packages fw3-lift-node (line 274) and fw3-integrate (line 307) set `ready: true`; night-shift-run.yml line 264 then opens the agent pull request as ready for review instead of draft.
- Why it matters: AGENTS.md line 71 says agent pull requests stay draft until the work-package owner writes adopt, adapt or reject.
- Fix: Remove the `ready` option so every agent pull request starts as a draft.
- Work package: WP3

#### CON-010 (Medium) audits

- Where: [audits](https://github.com/openAMRobot/audits)
- Evidence: Private repo. The CLA check never runs here (no license/cla status on any of the 20 sampled pull requests) and there is no .github/dco.yml. 7 of 7 sampled merged pull requests have no agreement status and 4 have a failing DCO check. 27 of 61 commits on the default branch since 13 Sep 2026 have no Signed-off-by: 15 by BotshareAI, 11 by the GitHub account claude, 1 under a Gmail identity that matches no GitHub account.
- Why it matters: The repo feeds public repos (public files cite it as a source), so material written here without sign-off or agreement ends up in the licensed product.
- Fix: Either bring audits under the same DCO and agreement checks, or state in GOVERNANCE.md that it is an internal workspace whose content is contributed to public repos only through signed pull requests.
- Work package: WP3

#### CON-011 (Medium) openamr-platform-fw

- Where: [openamr-platform-fw, `CONTRIBUTING.md` line 1](https://github.com/openAMRobot/openamr-platform-fw/blob/main/CONTRIBUTING.md)
- Evidence: CONTRIBUTING.md of this repo does not state the fork rule and does not link the org guide. CONTRIBUTING.md of openamrobot-ui does not state the fork rule, gives no sign-off command and does not link the org guide. Both name DCO and the contributor agreement correctly.
- Why it matters: A contributor who reads only the repo file does not learn the fork workflow or how to sign off.
- Fix: Replace both files with the short form used in the other repos (link to the org guide plus repo-specific notes).
- Work package: WP3

#### CON-012 (Medium) openamr-platform-sw

- Where: [openamr-platform-sw, `CONTRIBUTING.md` line 141](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/CONTRIBUTING.md#L141)
- Evidence: Lines 141 to 152 'Legal Notice for Contributions': the contribution 'is provided under the MIT License' and 'OpenAMRobot may use, modify, publish, distribute, sublicense, and commercialize the contribution under the repository license' (line 149). The same file ends with the CLA v2.0 section.
- Why it matters: Two different grants in one file: an older one to 'OpenAMRobot' limited to the repository licence, and the CLA v2.0 licence to Botshare LTD.
- Fix: Delete the 'Legal Notice for Contributions' section and keep only the DCO and CLA section.
- Work package: WP2

#### CON-013 (Medium) openamr-platform-sw

- Where: [openamr-platform-sw, `.github/ISSUE_TEMPLATE/bug_report.md` line 1](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/.github/ISSUE_TEMPLATE/bug_report.md#L1)
- Evidence: The repo has its own three Markdown issue templates (bug report, feature request, robot safety issue) and no config.yml. The org forms (work package, contract change request, hardware issue, decision review) and the org contact links are therefore not offered, and blank issues stay enabled.
- Why it matters: CONTRIBUTING.md asks contributors to open a work package or a contract change request, which this repo does not offer, and the security contact link is missing.
- Fix: Remove the local templates or add the org forms and a config.yml with the security and licensing contact links.
- Work package: WP3

#### CON-014 (Low) openamrobot-docs

- Where: [openamrobot-docs, `docs/community/contributing.md` line 31](https://github.com/openAMRobot/openamrobot-docs/blob/412127763fd6ccdb03db2f96082587707cd4a2cc/docs/community/contributing.md#L31)
- Evidence: Line 31: 'Make a focused change on a branch.' The page does not say that contributors work in their own fork. Scope: The org CONTRIBUTING.md (line 59) and openamr-platform-sw CONTRIBUTING.md (line 35) state the fork rule correctly.
- Why it matters: The rule is that contributors work in forks and send pull requests from forks.
- Fix: Change the step to 'in a branch of your fork'.
- Work package: WP5


### E. Security and access

Passed: no real secret in any tree, in the history since 12 September 2026 or in the audits patches; no pull_request_target workflow that checks out fork code is installed (one design template exists); no self-hosted runner is registered; every CODEOWNERS file parses and every pattern matches files; every public repository has a ruleset with required review, code-owner review, DCO and license/cla, no force push and no deletion.

#### SEC-001 (High) (organization)

- Where: [(organization)](https://github.com/openAMRobot/.github/settings/rules)
- Evidence: The main-protection ruleset on all 15 public repos lists the role Organization admin as bypass actor (mode: pull request), and classic branch protection, where it is set (14 of the 15), has "do not allow bypassing" off (enforce_admins false). In the last 20 pull requests of each repo, 176 were merged; 100 of them were merged with no approving review from anyone but the author. Per repo (merged without independent approval / merged): .github 12/15, audits 7/7, openamr-platform-fw 4/4, openamr-platform-hw 10/11, openamr-platform-sw 3/15, openamr-upperbody-fw 10/12, openamr-upperbody-hw 10/12, openamr-upperbody-sw 2/9, openamrobot-comm 7/9, openamrobot-docs 5/15, openamrobot-embodied-ai 4/5, openamrobot-interfaces 3/10, openamrobot-manifest 4/14, openamrobot-manipulation 13/16, openamrobot-release 4/11, openamrobot-ui 2/11. Almost all were opened and merged by BotshareAI; two merged pull requests in openamr-platform-fw were opened by the harness bot.
- Why it matters: Required review and code-owner review protect the licence files, the agreement texts and the safety paths only if the owner account goes through them too. Much of the work under that account is done by AI agents, so the bypass removes the human second look exactly where the rules ask for one.
- Fix: Remove the bypass actor from the rulesets (or keep it for a written emergency procedure) and switch on enforcement for admins. The second maintainer approves the owner's pull requests.
- Work package: WP3

#### SEC-002 (High) .github

- Where: [.github, `rollout/workflows/SETUP.md` line 29](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/rollout/workflows/SETUP.md#L29)
- Evidence: Line 29: `pr-assistant.yml` is 'supplied under rollout/, not installed anywhere'. It is the only workflow that runs check_pr_evidence.py, the check that fails an AI-disclosed change on a safety path. No clone has .github/workflows/pr-assistant.yml. AGENTS.md with the safety rule exists in 5 of 14 product repos; it is missing in both firmware repos, both hardware repos, upperbody-sw, embodied-ai, docs, comm and release.
- Why it matters: The safety rule is written but nothing enforces it: no check runs, no CODEOWNERS rule exists and the firmware repos do not carry the rule text.
- Fix: Install pr-assistant.yml (reviewed first) and AGENTS.md in every product repo, starting with the two firmware repos, and make the evidence check required.
- Work package: WP3

#### SEC-003 (High) audits

- Where: [audits, `night-shift/packages.yaml` line 324](https://github.com/openAMRobot/audits/blob/audit/2026-09-28/night-shift/packages.yaml#L324)
- Evidence: Packages fw3-safety-base (line 324) and fw3-safety-lift (line 344) set `safety_draft: true`; night-shift/tools/gate.py lines 59 and 76 to 77 then skip the safety-path and safety-identifier checks. Result seen in public openamr-platform-fw: branch night-shift/fw3-safety-base-2026-12-03 (head 7f470f1) adds firmware/safety/src/base_safety.c, safety_sm.c, base_permit.c and App/Src/app_safety.c, written by the agent. The matching pull request is openamr-platform-fw #84 (open draft, opened by the harness bot). No pull request for fw3-safety-lift appears in the PR list of openamr-upperbody-fw; its branch was not checked.
- Why it matters: The written rule (AGENTS.md line 53) says no agent authors safety-path logic; this configuration makes an AI agent write and publish exactly that code.
- Fix: Remove the two safety_draft packages and the safety_draft bypass in gate.py. Close the agent safety PRs and delete their branches, or have Evans rewrite the code himself; record the decision in the governance docs.
- Work package: WP0

#### SEC-004 (High) openamr-platform-fw

- Where: [openamr-platform-fw, `.github/CODEOWNERS` line 1](https://github.com/openAMRobot/openamr-platform-fw/blob/bb03151de1bd174d293dde6e0b1de2c4cce9da1c/.github/CODEOWNERS#L1)
- Evidence: Only rule: `* @evans-kwashie @BotshareAI`. No rule for the safety paths (firmware/safety_io/, configs/safety/, the Teensy firmware.ino with brake and watchdog code, STM32 Core). Either owner alone satisfies the review, so safety files can merge without Evans.
- Why it matters: The safety rule must be enforced through CODEOWNERS on the safety-path files with Evans as the owner; a shared catch-all does not do that.
- Fix: Add safety-path rules after the `*` line that name @Evans-Kwashie as the only owner (for example /firmware/, /boards/, /configs/safety/, /docs/safety/).
- Work package: WP3

#### SEC-005 (High) openamr-platform-hw

- Where: [openamr-platform-hw, `.github/CODEOWNERS` line 1](https://github.com/openAMRobot/openamr-platform-hw/blob/54ebd606e50236dd448776f159b2a7448c95406f/.github/CODEOWNERS#L1)
- Evidence: Rules name @AnushkaAMuragod, @fridayali and @BotshareAI. safety/safety.md, electrical/power_distribution/power.md, electrical/wiring/wiring-pinout.md and electrical/motor_control/ fall under `* @AnushkaAMuragod @BotshareAI`. Evans is not an owner.
- Why it matters: E-stop, contactor and power wiring documents are safety-path files and are owned by somebody other than the firmware and safety owner.
- Fix: Add rules for /safety/ and /electrical/ that name @Evans-Kwashie.
- Work package: WP3

#### SEC-006 (High) openamr-platform-sw

- Where: [openamr-platform-sw, `.github/CODEOWNERS` line 1](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/.github/CODEOWNERS#L1)
- Evidence: Rules: `* @skunal3318 @panthera-momagdii` and one rule for the description package. twist_mux.yaml, safety_stop_gate_node.py, nav2_params.yaml (collision monitor, velocity smoother), goal_authority.py and the docking trigger have no specific rule and no Evans.
- Why it matters: Software stop, command arbitration and collision monitor logic can be approved by one non-maintainer code owner alone.
- Fix: Add rules for the stop, arbitration, collision monitor, docking and docs/safety paths that name @Evans-Kwashie.
- Work package: WP3

#### SEC-007 (High) openamr-upperbody-sw

- Where: [openamr-upperbody-sw, `.github/CODEOWNERS` line 1](https://github.com/openAMRobot/openamr-upperbody-sw/blob/59fa06700269d3350cdfb396bab35b4fa145fcfa/.github/CODEOWNERS#L1)
- Evidence: Only rule: `* @Brinex45 @panthera-momagdii`. software_stop.py, station_departure.py, expected_reactions.yaml, joint_limits.yaml and ros2_control.xacro have no specific rule and no Evans.
- Why it matters: Software stop and limit files are safety paths owned by somebody other than the firmware and safety owner.
- Fix: Add rules for these paths that name @Evans-Kwashie.
- Work package: WP3

#### SEC-008 (High) openamrobot-embodied-ai

- Where: [openamrobot-embodied-ai, `CODEOWNERS` line 1](https://github.com/openAMRobot/openamrobot-embodied-ai/blob/5a08ccdea99f1d6c82ca1de44ca0f9562bc9b05d/CODEOWNERS#L1)
- Evidence: Only rule: `* @SatyaA27 @panthera-momagdii`. The policy runner watchdog (ros2/openamrobot_policy_runner/openamrobot_policy_runner/watchdog.py, policy_runner_node.py, config/policy_runner.yaml) has no specific rule and no Evans.
- Why it matters: The watchdog that gates learned-policy motion can be approved by one non-maintainer code owner alone.
- Fix: Add a rule for /ros2/openamrobot_policy_runner/ that names @Evans-Kwashie.
- Work package: WP3

#### SEC-009 (High) openamrobot-embodied-ai

- Where: [openamrobot-embodied-ai, `ros2/openamrobot_policy_runner/openamrobot_policy_runner/watchdog.py` line 1](https://github.com/openAMRobot/openamrobot-embodied-ai/blob/5a08ccdea99f1d6c82ca1de44ca0f9562bc9b05d/ros2/openamrobot_policy_runner/openamrobot_policy_runner/watchdog.py#L1)
- Evidence: Safety-path files on default branches were created or changed in commits with an AI co-author trailer: embodied-ai watchdog.py and policy_runner_node.py (2198528, 01ebdea 'make the software stop fail closed'); openamrobot-ui softwareStop.js, stopLock.js, Joystick.jsx (8df8415); openamr-upperbody-sw software_stop.py (a772ef1). Scope: same in 2 other repos: openamrobot-ui (commit 8df8415), openamr-upperbody-sw (commit a772ef1). A trailer shows AI assistance, not which lines the tool wrote.
- Why it matters: The rule says AI agents never author or modify stop, watchdog or equivalent safety logic; the history shows AI-assisted authorship of such files.
- Fix: Have Evans review these files and record the review in one issue, and decide whether software stop paths in the UI and ROS layers fall under the rule.
- Work package: WP3

#### SEC-010 (High) openamrobot-ui

- Where: [openamrobot-ui, `.github/CODEOWNERS` line 1](https://github.com/openAMRobot/openamrobot-ui/blob/e3fe82f4819b812b25a4d1f66c5ff57a87462c8b/.github/CODEOWNERS#L1)
- Evidence: Only rule: `* @panthera-momagdii @BotshareAI`. web/src/shared/motion/ (softwareStop.js, stopLock.js, motionGate.js), Joystick.jsx, StatusBar.jsx and robotActions.js have no specific rule and no Evans.
- Why it matters: The operator stop and motion command path is a safety path without the firmware and safety owner as code owner.
- Fix: Add rules for /web/src/shared/motion/ and the stop and motion components that name @Evans-Kwashie.
- Work package: WP3

#### SEC-011 (Medium) (organization)

- Where: [(organization)](https://github.com/openAMRobot/.github/settings/rules)
- Evidence: Each public repo is protected twice, by classic branch protection and by a ruleset, with different values. Classic protection says code-owner review is not required on 13 repos (required only on openamr-platform-sw and openamr-upperbody-sw); the ruleset requires it everywhere. The ruleset does not dismiss stale approvals on push on 13 of 15 repos (it does on openamr-platform-fw and openamr-upperbody-fw), never requires approval of the last push, and requires only DCO and license/cla as checks; the CI check repository-quality is required only by the classic protection.
- Why it matters: Two mechanisms with different values make it hard to say which rule applies, and an approval given before the last push still counts in most repos.
- Fix: Keep one mechanism (the ruleset), copy the CI check into it, and switch on "dismiss stale approvals" and "require approval of the most recent push".
- Work package: WP3

#### SEC-012 (Medium) .github

- Where: [.github](https://github.com/openAMRobot/.github/tree/b3002a1eca95b3c4cacfede752af486d4ce5e828)
- Evidence: No repo has .github/dependabot.yml, renovate.json or .renovaterc. Ecosystems present: GitHub Actions in all 16 repos, npm in openamrobot-ui and openamrobot-docs, pip in 6 repos, Docker or devcontainer in 4, PlatformIO in openamr-platform-fw, .repos manifests in manifest, manipulation and release. Scope: Table G in the notes lists the ecosystems per repo.
- Why it matters: Dependency and action updates, including security fixes, are not tracked automatically.
- Fix: Add a dependabot.yml per repo (github-actions everywhere, npm and pip where present).
- Work package: WP3

#### SEC-013 (Medium) .github

- Where: [.github, `rollout/workflows/harness-merge.yml` line 43](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/rollout/workflows/harness-merge.yml#L43)
- Evidence: Design template for stage 4: runs `tools/harness_merge_gate.py --apply`, which marks an AI-authored tier A pull request ready and squash-merges it with the harness App (harness_merge_gate.py lines 160 to 163) after green checks and a 24 hour veto window. No human approval is required. Not installed; HARNESS_STAGE is 1 (API data). Scope: Tier A excludes safety paths, workflows and governance files (harness_lib.tier_of checks tiers D and C first).
- Why it matters: If activated, AI-written tests and documentation would reach the default branch with no human review.
- Fix: Keep it uninstalled, or change the gate to require one human approval before the merge.
- Work package: WP3

#### SEC-014 (Medium) .github

- Where: [.github, `rollout/workflows/monthly-retro.yml` line 19](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/rollout/workflows/monthly-retro.yml#L19)
- Evidence: Design templates monthly-retro.yml (lines 19 and 78) and docs-sync.yml (lines 17 and 68) give the Claude agent step a token with `contents: write` and `pull-requests: write`, a checkout with stored credentials, and allowed commands such as `Bash(python3 tools/*)`, `Bash(git push origin retro/*)` and `Bash(git push origin docs-sync/*)`. 'Never push to main' is prompt text only. Scope: Both are marked 'DESIGN ONLY, not installed anywhere'.
- Why it matters: The agent itself holds the write credential, so only branch protection stops a push to the default branch of the repo that holds the CLA texts.
- Fix: Before any installation, split them like harness-run.yml: agent job with a read-only token, separate deterministic publish job.
- Work package: WP3

#### SEC-015 (Medium) .github

- Where: [.github, `maintainers.yaml` line 75](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/maintainers.yaml#L75)
- Evidence: `safety_paths` (lines 75 to 84) are name globs (estop, e_stop, emergency, brake, contactor, watchdog, motor_enable, charge_inhibit, safety). They miss safety files with other names: openamrobot-ui web/src/shared/motion/softwareStop.js, stopLock.js, motionGate.js; openamr-platform-sw goal_authority.py, ui_cmd_vel_relay_node.py, the goal proxy nodes; twist_mux.yaml is only in harness/policy.yaml tier C. Scope: Table E-d in the notes shows, per file, whether a glob matches.
- Why it matters: The evidence check and the two-approval rule read this list, so changes to these stop and arbitration files are not flagged as safety changes.
- Fix: Add explicit paths for the software stop, motion gate and command arbitration files of each repo.
- Work package: WP3

#### SEC-016 (Medium) .github

- Where: [.github, `maintainers.yaml` line 19](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/maintainers.yaml#L19)
- Evidence: maintainers.yaml and the CODEOWNERS files disagree. ci-owner is @KARTHIKEYAN124 (line 19) but rollout/README.md line 138 says wikki26. openamr-upperbody-fw is mapped to electrical-owner and platform-lead (line 62) but its CODEOWNERS names only @BotshareAI. openamrobot-embodied-ai is missing from `repositories`. Code owners with no role in the file: @skunal3318, @Brinex45, @SatyaA27, @AnushkaAMuragod, @wikki26. Scope: open draft PRs openamr-platform-fw 93 and openamr-upperbody-fw 24 change the firmware code owner.
- Why it matters: Automation and reviewers read different owner lists, so the accountable person for a path is unclear.
- Fix: Make maintainers.yaml the single source and regenerate each CODEOWNERS from it; update rollout/README.md.
- Work package: WP3

#### SEC-017 (Medium) .github

- Where: [.github](https://github.com/openAMRobot/.github/tree/b3002a1eca95b3c4cacfede752af486d4ce5e828)
- Evidence: In 10 product repos a code owner who is not one of the two maintainers can alone approve changes to LICENSE, LICENSING.md, NOTICE.md, CONTRIBUTING.md and .github/workflows/, because only the `*` rule matches: openamr-platform-fw, openamr-platform-hw, openamr-platform-sw, openamr-upperbody-sw, openamrobot-docs, openamrobot-embodied-ai, openamrobot-interfaces (rule /.github/), openamrobot-manifest, openamrobot-manipulation, openamrobot-release. Scope: OK in openamrobot-comm, openamrobot-ui, openamr-upperbody-fw, openamr-upperbody-hw (owners are maintainers only). See Appendix D.
- Why it matters: Licence, notice and workflow files decide the outbound licence and what CI runs; they should need a maintainer.
- Fix: Add rules for LICENSE*, LICENSING.md, NOTICE.md, CONTRIBUTING.md and /.github/ that name only @BotshareAI and @panthera-momagdii.
- Work package: WP3

#### SEC-018 (Medium) audits

- Where: [audits, `.github/workflows/night-shift.yml` line 112](https://github.com/openAMRobot/audits/blob/audit/2026-09-28/.github/workflows/night-shift.yml#L112)
- Evidence: The private audits repo has no CODEOWNERS. Its workflows pass all secrets to the called workflow (`secrets: inherit`, lines 112, 129, 146) and use HARNESS_APP_ID, HARNESS_APP_PRIVATE_KEY and ANTHROPIC_API_KEY. Neither audits nor .github defines an environment, so these are plain repository secrets (API data). A non-maintainer account is a direct admin collaborator on .github (see the access findings in area A).
- Why it matters: Anybody with write access to audits or .github can run a changed workflow from a branch and obtain a token of the App that can push to the product repos.
- Fix: Move the App key and the API key into a protected environment with required reviewers, and add CODEOWNERS for .github/workflows/ in audits.
- Work package: WP3

#### SEC-019 (Medium) audits

- Where: [audits, `.github/workflows/night-shift-run.yml` line 120](https://github.com/openAMRobot/audits/blob/audit/2026-09-28/.github/workflows/night-shift-run.yml#L120)
- Evidence: Lines 120 to 121 put the long-lived ANTHROPIC_API_KEY and the job token into the environment of the agent step, which runs shell commands on repository content for up to 300 minutes. Scope: Egress is limited by harden-runner (block mode) to a fixed endpoint list.
- Why it matters: A prompt injection in a file the agent reads could read the key; harness/README.md itself recommends short-lived federation credentials for unattended runs.
- Fix: Use workload identity federation, or keep the key out of the process that executes agent commands.
- Work package: WP3

#### SEC-020 (Medium) audits

- Where: [audits](https://github.com/openAMRobot/audits/settings/branches)
- Evidence: Private repo on the free plan: branch protection and rulesets are not available (API 403), so the default branch, named audit/2026-09-28, has no required review or checks. The repo holds three Actions secrets (an AI provider API key, the harness App id and private key) and the night-shift workflows that run agents with them. Accounts with admin or maintain: BotshareAI, TaniaGirish12, sudongtan.
- Why it matters: The workflows in this repo drive agent work in the public repos, so an unreviewed change here changes what agents do there.
- Fix: Move the agent workflows into a repo with protection (for example .github), or upgrade the plan and protect the branch; rename the default branch to main.
- Work package: WP3

#### SEC-021 (Medium) openamr-upperbody-fw

- Where: [openamr-upperbody-fw, `.github/CODEOWNERS` line 1](https://github.com/openAMRobot/openamr-upperbody-fw/blob/8f60a4e0d7660f61f5b067208437a6170220de46/.github/CODEOWNERS#L1)
- Evidence: Only rule: `* @BotshareAI`. Evans is not a code owner, although maintainers.yaml lines 27 to 29 say he is 'code owner of both firmware repositories (owner decision of 7 Dec 2026)'. The default branch holds no firmware yet (9 files).
- Why it matters: Lift controller firmware pull requests against main would be reviewed without the firmware and safety owner.
- Fix: Add @Evans-Kwashie as code owner before any firmware is merged.
- Work package: WP3

#### SEC-022 (Medium) openamrobot-comm

- Where: [openamrobot-comm, `SECURITY.md`](https://github.com/openAMRobot/openamrobot-comm/blob/a332dccf4259b1d28be84649e92cef231b21c518/SECURITY.md)
- Evidence: SECURITY.md is an empty file (0 bytes) in openamrobot-comm, openamrobot-docs and openamrobot-interfaces. An empty file in the repo replaces the org security policy on GitHub. An empty file in the repo replaces the org default, so these three repos show no security policy at all. Scope: same in 2 other repos: openamrobot-docs, openamrobot-interfaces
- Why it matters: These repos show no security policy at all, and GOVERNANCE.md line 37 says empty placeholder files do not satisfy the baseline.
- Fix: Delete the three empty files so the org SECURITY.md is inherited.
- Work package: WP3

#### SEC-023 (Medium) openamrobot-docs

- Where: [openamrobot-docs, `.github/workflows/docs.yml` line 57](https://github.com/openAMRobot/openamrobot-docs/blob/412127763fd6ccdb03db2f96082587707cd4a2cc/.github/workflows/docs.yml#L57)
- Evidence: `lycheeverse/lychee-action@v2` is pinned to a tag, not to a commit SHA. It is the only action from a third-party publisher in the 16 repos that is not SHA-pinned.
- Why it matters: A moved tag would run new third-party code in the workflow that builds and deploys the public documentation site.
- Fix: Pin it to the full commit SHA, as openamrobot-ui ci.yml line 228 already does.
- Work package: WP3

#### SEC-024 (Medium) openamrobot-embodied-ai

- Where: [openamrobot-embodied-ai](https://github.com/openAMRobot/openamrobot-embodied-ai/settings)
- Evidence: Repo settings differ from the other public repos: merge commits and rebase merges are allowed (others: squash only), sign-off on web commits is not required, merged branches are not deleted, there is no classic branch protection (the ruleset "main" requires DCO, license/cla, quality/ros2 and quality/python), CODEOWNERS sits in the root, and the org repository-quality workflow is not installed. openamrobot-release also allows merge commits.
- Why it matters: A repo created outside the rollout misses controls the others have; merge commits bring in commits that never passed the DCO check on a pull request head.
- Fix: Apply the standard repo settings and the repository-quality workflow, and add the repo to maintainers.yaml and rollout/repositories.yaml.
- Work package: WP3

#### SEC-025 (Medium) openamrobot-ui

- Where: [openamrobot-ui, `.github/workflows/ci.yml` line 8](https://github.com/openAMRobot/openamrobot-ui/blob/e3fe82f4819b812b25a4d1f66c5ff57a87462c8b/.github/workflows/ci.yml#L8)
- Evidence: The workflow has no top-level `permissions` block; four of its five jobs (conflict-markers, web, e2e, ros) have no job-level block either. The org default token permission is read and write (API data).
- Why it matters: On pushes to main and on pull requests from branches in the org repo these jobs run with a write token while they execute `npm ci` and tests.
- Fix: Add `permissions: contents: read` at the top of the workflow.
- Work package: WP3

#### SEC-026 (Low) .github

- Where: [.github, `rollout/workflows/pr-assistant.yml` line 16](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/rollout/workflows/pr-assistant.yml#L16)
- Evidence: Design template on `pull_request_target` that checks out the fork head (lines 45 to 46) into `pr-head` with a token that has pull-requests and issues write. The fork content is read as data only (checkers come from the pinned harness, YAML is parsed with a SafeLoader, persist-credentials is false). Not installed anywhere.
- Why it matters: The pattern is safe only as long as no step ever executes or imports a file from pr-head.
- Fix: Keep the 'data only' rule as a comment and a test, and review the workflow again before it is installed.
- Work package: WP3

#### SEC-027 (Low) .github

- Where: [.github](https://github.com/openAMRobot/.github/tree/b3002a1eca95b3c4cacfede752af486d4ce5e828)
- Evidence: The repository secret KIMI_API_KEY exists in .github (API data) but no workflow file on the default branch of any in-scope repo refers to it. Scope: workflows ci-image.yml and watchdog-daily.yml are registered in .github but are not on main.
- Why it matters: An unused or branch-only secret is an avoidable exposure and points to a third AI provider that the governance docs do not mention.
- Fix: Remove the secret, or document which workflow uses it.
- Work package: WP3

#### SEC-028 (Low) openamr-platform-fw

- Where: [openamr-platform-fw, `.github/workflows/repository-quality.yml` line 14](https://github.com/openAMRobot/openamr-platform-fw/blob/bb03151de1bd174d293dde6e0b1de2c4cce9da1c/.github/workflows/repository-quality.yml#L14)
- Evidence: 13 repos call the org reusable workflow at a branch: `openAMRobot/.github/.github/workflows/repository-quality-reusable.yml@main`. Scope: same in 12 other repos: platform-hw, platform-sw, upperbody-fw, upperbody-hw, upperbody-sw, comm, docs, interfaces, manifest, manipulation, release, ui (embodied-ai has no caller).
- Why it matters: Every change on .github main changes the required check of 13 repos at once, without review in those repos.
- Fix: Pin the caller to a commit SHA, as rollout/workflows/SETUP.md section 1 already plans.
- Work package: WP3

#### SEC-029 (Low) openamr-upperbody-sw

- Where: [openamr-upperbody-sw, `.github/workflows/simulators.yml` line 229](https://github.com/openAMRobot/openamr-upperbody-sw/blob/59fa06700269d3350cdfb396bab35b4fa145fcfa/.github/workflows/simulators.yml#L229)
- Evidence: Job `isaac` runs on `${{ vars.ISAAC_GPU_RUNNER }}` (a self-hosted GPU runner when the variable is set) and the workflow triggers on pull_request with a checkout of the PR head (line 258). The variable is not set and no runner is registered today (API data).
- Why it matters: Once a runner is named, code from a fork pull request would run on a self-hosted machine.
- Fix: Restrict the isaac job to push and workflow_dispatch, or require approval for fork runs.
- Work package: WP3

#### SEC-030 (Low) openamr-upperbody-sw

- Where: [openamr-upperbody-sw, `.devcontainer/devcontainer.json` line 12](https://github.com/openAMRobot/openamr-upperbody-sw/blob/59fa06700269d3350cdfb396bab35b4fa145fcfa/.devcontainer/devcontainer.json#L12)
- Evidence: A hard-coded default password for the devcontainer desktop (VNC, ports 6080 and 5901). Type: default credential of a development container, not a robot or broker login.
- Why it matters: A forwarded Codespaces or local port would expose the desktop with a known password.
- Fix: Document that the port must stay private, or read the password from a local variable.
- Work package: WP3

#### SEC-031 (Low) openamrobot-manifest

- Where: [openamrobot-manifest, `.github/workflows/manifest-validation.yml` line 20](https://github.com/openAMRobot/openamrobot-manifest/blob/9681dafeffd4a8ee7b77b2973afa5b166b2827af/.github/workflows/manifest-validation.yml#L20)
- Evidence: GitHub-owned actions pinned to a tag instead of a commit SHA (actions/checkout@v4, setup-python@v5, setup-node@v4, upload-artifact@v4, configure-pages@v5, upload-pages-artifact@v3, deploy-pages@v4): 36 references in openamr-platform-sw (4), openamrobot-docs (6), openamrobot-embodied-ai (4), openamrobot-interfaces (2), openamrobot-manifest (7), openamrobot-release (5), openamrobot-ui (8).
- Why it matters: The org's own workflow policy asks for full SHA pins; tags can move.
- Fix: Pin them to commit SHAs with the version in a comment, as the .github workflows do.
- Work package: WP3


### F. Confidentiality and public-content rules

Passed: no Use Case 1 partner name in any pull request title or body, issue, branch name or commit message of any repository; no EU grant wording; all BOM files are free of prices; no Slack transcripts, HR, payment or contractor data in public repositories; no document marked confidential or NDA; no Patreon link in any current tree.

#### CNF-001 (Blocker) (withheld)

- Where: [(withheld)](https://github.com/openAMRobot)
- Evidence: Withheld from this public copy until the owner has contained it. The finding concerns confidential material that can be reached from a public repository. The full text with files, lines and commits was delivered to the owner on 12 December 2026 (private annex, same ID).
- Why it matters: Leak of NDA material.
- Fix: Described in the private annex. Containment first, then clean-up of history.
- Work package: WP0

#### CNF-002 (Blocker) (withheld)

- Where: [(withheld)](https://github.com/openAMRobot)
- Evidence: Withheld from this public copy until the owner has contained it. The finding concerns confidential material that can be reached from a public repository. The full text was delivered to the owner on 12 December 2026 (private annex, same ID).
- Why it matters: Leak of NDA material.
- Fix: Described in the private annex.
- Work package: WP0

#### CNF-003 (Blocker) (withheld)

- Where: [(withheld)](https://github.com/openAMRobot)
- Evidence: Withheld from this public copy until the owner has contained it. The finding concerns internal material that can be reached from public repositories. The full text was delivered to the owner on 12 December 2026 (private annex, same ID).
- Why it matters: Exposure of internal and partner-related material.
- Fix: Described in the private annex. One setting change by the owner contains it.
- Work package: WP0

#### CNF-004 (High) audits

- Where: [audits, `night-shift/tools/gate.py` line 17](https://github.com/openAMRobot/audits/blob/audit%2F2026-09-28/night-shift/tools/gate.py#L17)
- Evidence: Private repo. The deny-list PRIVATE spells the Use Case 1 partner name as a literal word-boundary regex. night-shift/tests/test_gate.py lines 46, 48, 106 and 108 use the name in test fixtures. Compiled copies are committed in night-shift/tools/__pycache__ and night-shift/tests/__pycache__. Scope: private repo, so one severity step below the public case. GitHub code search finds exactly these two files; they are a deny-list and its tests, not prose.
- Why it matters: Every account and token with read access to the private repo learns the NDA name, and the gate script is the kind of file that gets copied into public tooling (this already happened in openamrobot-docs).
- Fix: Load private terms from an Actions secret or an untracked file, use a made-up probe word in the tests, and delete the committed __pycache__ folders.
- Work package: WP0

#### CNF-005 (Medium) .github

- Where: [.github, `tests/test_check_public_extract.py` line 136](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/tests/test_check_public_extract.py#L136)
- Evidence: A test fixture for the price detector reuses one real line of the supplier quote that PR #17 removed from openamr-platform-hw: the wheel model with its unit price in USD (1 amount). I compared it with the removed line: identical. In the tree since 92e35b0 (8 Oct 2026).
- Why it matters: A supplier's quoted unit price is still published in a current file of a public repo.
- Fix: Replace the amount and the part number in the fixture with made-up values.
- Work package: WP0

#### CNF-006 (Medium) openamr-platform-fw

- Where: [openamr-platform-fw, `AUTHORS.md` line 9](https://github.com/openAMRobot/openamr-platform-fw/blob/bb03151de1bd174d293dde6e0b1de2c4cce9da1c/AUTHORS.md#L9)
- Evidence: A Gmail address carrying the company name is given as the project contact, not an address at botshare.ai. Also AUTHORS.md line 52, SECURITY.md line 10, CODE_OF_CONDUCT.md line 57. Same mailbox in openamr-platform-hw (AUTHORS.md line 8, SECURITY.md) and openamr-platform-sw (AUTHORS.md line 8), and as the private security contact in the SECURITY.md of all three repos.
- Why it matters: Security reports and conduct reports go to a private webmail account, and the same address is on the deny-list of the project's own publication gate.
- Fix: Replace it with info@botshare.ai (or a dedicated security address at botshare.ai) in every listed file.
- Work package: WP3

#### CNF-007 (Medium) openamr-platform-hw

- Where: [openamr-platform-hw](https://github.com/openAMRobot/openamr-platform-hw)
- Evidence: History only. Files that were cleaned in October 2026 still show, in old commits, a supplier price quote and personal contact details of a supplier employee. History-only retail price ranges also exist in one file each in openamr-platform-hw, openamrobot-docs and openamr-platform-sw. Files and commits are in the private annex.
- Why it matters: Supplier quotes and a sales person's private contact data stay public in git history, against the no-prices and no-supplier-contact rules.
- Fix: Rewrite history for the affected files (git filter-repo), force-push, and ask GitHub Support to purge the cached commits. Do it in the same pass as the other history items.
- Work package: WP0

#### CNF-008 (Medium) openamr-platform-hw

- Where: [openamr-platform-hw](https://github.com/openAMRobot/openamr-platform-hw/pull/27)
- Evidence: The body of open pull request #27 names an organisation that is not on the approved public list as the owner of a build (two mentions). The body of openamr-platform-fw issue #17 uses the same name. No hit in any default-branch file or history.
- Why it matters: A customer or site name other than the approved public partners appears in public PR and issue text.
- Fix: Edit the pull request and issue bodies to a neutral build name (for example "release 0.0.1 legacy build") and check the head branch of the pull request for the same word before merge.
- Work package: WP0

#### CNF-009 (Medium) openamrobot-interfaces

- Where: [openamrobot-interfaces, `ros2/openamr_nav_msgs/package.xml` line 9](https://github.com/openAMRobot/openamrobot-interfaces/blob/3e2bee2f53619403edc99b976518fcedd877196e/ros2/openamr_nav_msgs/package.xml#L9)
- Evidence: The author tag carries a team member's personal Gmail address.
- Why it matters: A private email address of a contributor is published in package metadata.
- Fix: Use the project address or the contributor's GitHub noreply address.
- Work package: WP3

#### CNF-010 (Medium) openamrobot-ui

- Where: [openamrobot-ui, `ros2/src/openamr_ui_package/package.xml` line 7](https://github.com/openAMRobot/openamrobot-ui/blob/e3fe82f4819b812b25a4d1f66c5ff57a87462c8b/ros2/src/openamr_ui_package/package.xml#L7)
- Evidence: The maintainer tag carries a personal Gmail address. Same address in ros2/src/openamr_ui_package/setup.py line 50. A second personal Gmail address is the maintainer in ros2/src/openamr_ui_msgs/package.xml line 7. The package maintainer and author tags name individuals, not the steward.
- Why it matters: Private email addresses of two contributors are published in package metadata.
- Fix: Use the project address or GitHub noreply addresses in the three files.
- Work package: WP3

#### CNF-011 (Low) .github

- Where: [.github](https://github.com/openAMRobot/.github)
- Evidence: 175 of 379 default-branch commits since 12 Sep 2026, in all 15 public repos, carry a trailer 'Claude-Session: https://claude.ai/code/session_...'. The same links are in several hundred PR bodies. One file also holds one: openamrobot-release release-metadata/v2.0.0-rc.1/openamrobot-manifest-rc1-pins.patch line 15. Scope: One org-level fix. Unauthenticated request to one link returned HTTP 200 with the web app shell; whether session content is shown without login was not verified.
- Why it matters: Links to private AI sessions are internal process material; if a session is ever shared by link, its private context becomes readable from the public history.
- Fix: Turn the session trailer off in the agent settings and add the pattern to the Watchdog checks. Old commit messages can stay unless a session is shared.
- Work package: WP3

#### CNF-012 (Low) .github

- Where: [.github](https://github.com/openAMRobot/.github)
- Evidence: Public files cite the private repository `audits` and its paths as sources: 35 lines in 21 files in .github, 10 lines in 6 files in openamr-upperbody-sw, 3 lines in 3 files in openamrobot-docs. openamr-upperbody-sw docs/v01_visual_check.md lines 271 and 304 also cite and paraphrase an internal Slack post. Scope: One org-level rule closes it; the docs checker already has such a rule.
- Why it matters: Readers get dead links, and the public text reveals the name and layout of a private repository.
- Fix: Cite the public decisions register or a public extract. Where the private source must be named, write 'internal record' without a path.
- Work package: WP5

#### CNF-013 (Low) audits

- Where: [audits, `night-shift/inputs/findings-slack.md` line 1](https://github.com/openAMRobot/audits/blob/audit%2F2026-09-28/night-shift/inputs/findings-slack.md#L1)
- Evidence: Private repo. It holds internal working material that must never become public: chat digests, team notes with named people and personal email addresses, an internal BOM workbook with purchase amounts, several hundred links to internal documents, and committed __pycache__ files. Scope: Private repo: severity lowered by one step.
- Why it matters: Correct place for this material, but one visibility change or one wrong fork would publish personal data and supplier data at once.
- Fix: Keep the repo private, add a short README warning, restrict read access to the two maintainers and the agents that need it, and remove the compiled files.
- Work package: WP3

#### CNF-014 (Low) openamr-platform-hw

- Where: [openamr-platform-hw, `electrical/computing/raspberry-pi.md` line 68](https://github.com/openAMRobot/openamr-platform-hw/blob/54ebd606e50236dd448776f159b2a7448c95406f/electrical/computing/raspberry-pi.md#L68)
- Evidence: One retail price range (2 EUR values) for a cooling part.
- Why it matters: Breaks the no-prices rule in a hardware doc; the same sentence was already cleaned in openamr-platform-sw PR #181.
- Fix: Delete the bracketed price range.
- Work package: WP3

#### CNF-015 (Low) openamr-platform-hw

- Where: [openamr-platform-hw, `datasheets/ZDmotor/README.md` line 5](https://github.com/openAMRobot/openamr-platform-hw/blob/54ebd606e50236dd448776f159b2a7448c95406f/datasheets/ZDmotor/README.md#L5)
- Evidence: Project-written README with a supplier contact block: two company email addresses (lines 5 and 6) and a company telephone number (line 10). No person is named. PR #17 kept this block on purpose.
- Why it matters: The rule lists supplier phones and emails without an exception for switchboard data.
- Fix: Keep only the supplier name and web site, or record the exception for company-level contacts in the rule.
- Work package: WP3

#### CNF-016 (Low) openamr-platform-hw

- Where: [openamr-platform-hw, `datasheets/TZBot/battery_BMS/BMS serial communication protocol-A5.pdf`](https://github.com/openAMRobot/openamr-platform-hw/blob/54ebd606e50236dd448776f159b2a7448c95406f/datasheets/TZBot/battery_BMS/BMS%20serial%20communication%20protocol-A5.pdf)
- Evidence: Vendor PDF, page 1: a mobile phone number and an email address whose local part is a person's name. The battery specification PDF in the same folder is a customer-specific sheet with a 'Customer Acknowledgement' block (not filled in), not a catalogue datasheet. Neither file is marked confidential.
- Why it matters: A supplier contact person's direct data sits in a public repo, and a customer-specific specification may not be meant for redistribution.
- Fix: Ask the supplier whether both files may be public; otherwise replace them with a link or a redacted copy.
- Work package: WP3

#### CNF-017 (Low) openamr-platform-hw

- Where: [openamr-platform-hw, `manufacturing/bom/mechanical-bom.md`](https://github.com/openAMRobot/openamr-platform-hw)
- Evidence: History only. A Patreon badge and link for Botshare was in manufacturing/bom/mechanical-bom.md (line 162) from 5fc2a42 until PR #10 (adbc626, 12 Oct 2026) removed it. No Patreon link of the project exists in any current tree. Scope: Current-tree 'patreon' strings exist only in openamrobot-ui web/package-lock.json (funding metadata of third-party npm packages); not a finding.
- Why it matters: The no-Patreon rule is met in the trees but not in history.
- Fix: Include this file in the history rewrite proposed for the supplier data, or accept it as history.
- Work package: WP3

#### CNF-018 (Low) openamr-upperbody-sw

- Where: [openamr-upperbody-sw, `evidence/p23/a7_run1_console_tail.txt` line 5](https://github.com/openAMRobot/openamr-upperbody-sw/blob/59fa06700269d3350cdfb396bab35b4fa145fcfa/evidence/p23/a7_run1_console_tail.txt#L5)
- Evidence: 112 evidence files (98 under evidence/reports) contain absolute paths under a contributor's Linux home folder, 271 lines in total.
- Why it matters: The account name of a contributor's machine is published and repeated in every report.
- Fix: Make the evidence scripts write paths relative to the workspace, and strip the prefix in the existing files.
- Work package: WP5

#### CNF-019 (Low) openamrobot-docs

- Where: [openamrobot-docs, `internal/audits/2026-08-29-documentation-audit.md` line 1](https://github.com/openAMRobot/openamrobot-docs/blob/412127763fd6ccdb03db2f96082587707cd4a2cc/internal/audits/2026-08-29-documentation-audit.md#L1)
- Evidence: A folder named internal/ in a public repo holds 3 files: a documentation audit of 29 Aug 2026, a superseded standard and a watchdog note. I read them: README quality findings only, no person named, no prices, no contacts.
- Why it matters: The content is harmless, but a folder called internal in a public repo invites the next person to put real internal material there.
- Fix: Rename the folder (for example docs-history/) or move the three files to the private repo.
- Work package: WP5

#### CNF-020 (Low) openamrobot-release

- Where: [openamrobot-release, `evidence/navigation-install-20261006-final/commands.json` line 20](https://github.com/openAMRobot/openamrobot-release/blob/b1bbe4508a537d51b69b658f046a7934c756f1b1/evidence/navigation-install-20261006-final/commands.json#L20)
- Evidence: 4 lines (20, 40, 60 and 80) hold a Windows temp path that contains a contributor's user folder name.
- Why it matters: The local account name of a contributor's machine is published.
- Fix: Replace the prefix with a placeholder such as <tmp> in the evidence file and in the script that writes it.
- Work package: WP5


### G. Presentation and contributor attractiveness

Passed: every public repository has a description, the homepage https://docs.openamrobot.ai/ and topics; the wrong forms "BotShare", "Bot Share", "Open AM Robot" and "OpenAM Robot" have no hits; no dead badges; 53 of 54 links in the org profile work; issue forms and a good-first-issue form exist at org level.

#### PRE-001 (Medium) .github

- Where: [.github, `profile/README.md` line 25](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/profile/README.md#L25)
- Evidence: The org profile (lines 25 and 58) and the "Join the team" box in 13 repo READMEs say "Take a good first issue" and link to an org-wide search for open issues with that label. The API data of 12 Dec 2026 holds 0 open issues with the label "good first issue" in all 15 public repos (237 open issues and 203 open PRs read). Scope: One org-level fix. READMEs with the box: openamr-platform-fw, openamr-platform-hw, openamr-platform-sw, openamr-upperbody-fw, openamr-upperbody-hw, openamr-upperbody-sw, openamrobot-docs, openamrobot-embodied-ai, openamrobot-interfaces, openamrobot-manifest, openamrobot-manipulation, openamrobot-release, openamrobot-ui (near the top of each README). The box also promises "A maintainer answers within two working days"; not checked here.
- Why it matters: The advertised entry path for a new contributor ends on an empty list, so the first contact with the process fails.
- Fix: Label at least a few small open issues per track with "good first issue" (the org form good_first_issue.yml exists), or change the link to a list that has content until such issues exist.
- Work package: WP5

#### PRE-002 (Medium) openamr-platform-hw

- Where: [openamr-platform-hw, `mechanical/cad/README.md` line 83](https://github.com/openAMRobot/openamr-platform-hw/blob/54ebd606e50236dd448776f159b2a7448c95406f/mechanical/cad/README.md#L83)
- Evidence: Contribution pointers in the CAD README: line 83 links .github/blob/main/ISSUE_TEMPLATE.md (no such file in .github), line 84 links .github/blob/main/PULL_REQUEST_TEMPLATE.md (HTTP 404; the file is at .github/.github/), line 85 sends contributors to CONTRIBUTING.md of the legacy monorepo (github.com/openAMRobot/OpenAMR), and line 67 calls a folder of that legacy repo the "BOM repository".
- Why it matters: A hardware contributor is sent to two dead links and to the legacy contribution rules, which predate DCO plus CLA v2.0.
- Fix: Replace lines 83 to 85 with links to this repo CONTRIBUTING.md and the org Contribution Guide; point the BOM link to manufacturing/bom/ in this repo.
- Work package: WP5

#### PRE-003 (Medium) openamr-platform-sw

- Where: [openamr-platform-sw, `README.md` line 298](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/README.md#L298)
- Evidence: Repository layout (lines 298 to 301, 319) calls openamrobot_bringup, _control, _drivers and _perception "(placeholder)" packages that "don't build yet". In the tree bringup (23 files), drivers (11) and perception (14) have a package.xml; only control is a marker. The layout omits openamrobot_sil, openamrobot_station_alignment and openamrobot_clearance_trials, and line 319 says docs/ and tools/ hold only .gitkeep (they hold 54 and 19 files).
- Why it matters: The most visited repo (222 stars) tells a contributor that real packages are empty and hides three packages, so people look in the wrong place.
- Fix: Regenerate the layout block and the package table from the tree; drop the placeholder wording for bringup, drivers and perception; list the three missing packages.
- Work package: WP5

#### PRE-004 (Medium) openamr-upperbody-sw

- Where: [openamr-upperbody-sw, `README.md` line 27](https://github.com/openAMRobot/openamr-upperbody-sw/blob/59fa06700269d3350cdfb396bab35b4fa145fcfa/README.md#L27)
- Evidence: Status section: "Platform release v2.0.0-rc.1 is targeted for 20 Nov 2026, the dual-arm hardware follows." The rc.1 pre-release exists in openamrobot-release (release page dated 28 to 29 Nov 2026) and this repo carries the tag v2.0.0-rc.1. Scope: Same stale date in .github profile/README.md line 482 (reported by area A).
- Why it matters: A status line with a passed target date makes the repo look unmaintained and contradicts the release repo and the docs.
- Fix: Replace with the fact: rc.1 Digital Twin pre-release published, with a link to the release, and the current target for v2.0.0 from the decisions register.
- Work package: WP5

#### PRE-005 (Medium) openamrobot-embodied-ai

- Where: [openamrobot-embodied-ai, `README.md` line 125](https://github.com/openAMRobot/openamrobot-embodied-ai/blob/5a08ccdea99f1d6c82ca1de44ca0f9562bc9b05d/README.md#L125)
- Evidence: Contributing section in full: "See CONTRIBUTING.md. Every commit must be signed off under the DCO (git commit -s)." The README has no "Ownership, licensing, and contributions" block and no mention of the contributor agreement; 13 other repo READMEs carry that block. The repo CONTRIBUTING.md (line 9 to 11) does require the agreement. Scope: Area A and B already report the missing LICENSING.md and NOTICE.md of this repo.
- Why it matters: A reader of the README alone learns of the DCO only and not of the Contributor Licence Agreement, which is half of the contribution rule.
- Fix: Add the standard ownership block (version B wording) and the sentence that DCO and the agreement are both required.
- Work package: WP5

#### PRE-006 (Medium) openamrobot-interfaces

- Where: [openamrobot-interfaces, `README.md` line 44](https://github.com/openAMRobot/openamrobot-interfaces/blob/3e2bee2f53619403edc99b976518fcedd877196e/README.md#L44)
- Evidence: Three humanoid references: line 44 "humanoid systems" (in the list of what the contract layer connects), line 93 "future humanoid repositories", line 188 "humanoid interfaces" (planned future interfaces). Scope: Only humanoid, biped or legged hits in the public repos (case-insensitive scan of every text file). The private audits repo has 14 hits, all quoting an older docs README finding.
- Why it matters: The project has no humanoid product line; a public README that announces one misstates the scope of the project.
- Fix: Delete the three lines.
- Work package: WP5

#### PRE-007 (Medium) openamrobot-manipulation

- Where: [openamrobot-manipulation, `README.md` line 3](https://github.com/openAMRobot/openamrobot-manipulation/blob/13565a5ab7994a1be60f56587d5632a932970959/README.md#L3)
- Evidence: Line 3: "It provides the common manipulation layer used by OpenAMRobot mobile-manipulation systems". "What lives here" (lines 16 to 19) lists a manipulation server, a Device Package format and reference Device Packages in the present tense. The tree holds only integration/openarm_v2_fake_baseline (a fake-hardware bring-up package, 13 files) and an inventory note. The About description repeats the claim. Scope: Line 10 does say "development / integration scaffold", which softens but does not remove the contradiction.
- Why it matters: The README and About text describe features the repo does not hold; a contributor cannot find the API or the format they are told to build on.
- Fix: Reword to "will provide" and add a short "What exists today" list (fake-hardware baseline only), or keep the list and mark each item Planned.
- Work package: WP5

#### PRE-008 (Medium) openamrobot-release

- Where: [openamrobot-release, `README.md` line 33](https://github.com/openAMRobot/openamrobot-release/blob/b1bbe4508a537d51b69b658f046a7934c756f1b1/README.md#L33)
- Evidence: Versions table: rc.1 row says "not published until the owner's release decision" and, in the next cell, "Published as a GitHub pre-release"; the v2.0.0 row (line 34) says "18 December 2026 (planned)". openamrobot-docs docs/reference/use-cases.md line 20 says rc.2 target 18 Dec 2026 and v2.0.0 target 22 Jan 2027. The README title (line 3) is still "OpenAMRobot v0.0.1" and line 14 "The first public release". Scope: Release dates also differ in .github profile/README.md lines 482 to 484 and openamr-upperbody-sw README.md line 27.
- Why it matters: The release repo is called the ground truth for releases; contradicting dates and a v0.0.1 title mislead users and contributors about the current version.
- Fix: Make the README title version-neutral, state rc.1 as published with its date, and take the v2.0.0 date from one source (the decisions register) in every repo.
- Work package: WP5

#### PRE-009 (Low) (organization)

- Where: [(organization)](https://github.com/openAMRobot)
- Evidence: Discussions are enabled only on openamr-upperbody-sw. A social preview image is set only on openamr-upperbody-sw. The label "good first issue" is missing in openamr-upperbody-sw. The wiki is enabled on 14 repos.
- Why it matters: Newcomers have no common place to ask questions, and shared links to 14 repos show the default GitHub card.
- Fix: Enable Discussions on one repo (for example .github) and link it from SUPPORT.md, set one social preview image on all public repos, add the missing label, and switch off unused wikis.
- Work package: WP5

#### PRE-010 (Low) (organization)

- Where: [(organization)](https://github.com/issues?q=org%3AopenAMRobot+is%3Aopen+is%3Aissue+sort%3Aupdated-asc)
- Evidence: Open issues with no activity for more than 60 days: 9 (.github 1, openamr-platform-fw 1, openamr-platform-hw 2, openamr-platform-sw 3, openamrobot-interfaces 1, openamrobot-manipulation 1; oldest 79 days). No stale pull requests. The private audits repo has 10 duplicate titles among 72 open issues. Open pull request backlog: 45 in openamr-platform-fw, 37 in openamr-platform-sw, 37 in openamr-upperbody-sw, 24 in openamrobot-ui.
- Why it matters: A long open list with untouched items tells a newcomer that issues are not looked at.
- Fix: Close or update the 9 stale issues, merge the duplicate audit issues, and set a limit on open agent pull requests per repo.
- Work package: WP5

#### PRE-011 (Low) .github

- Where: [.github, `README.md` line 36](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/README.md#L36)
- Evidence: The index "Core Governance Documents" (lines 36 to 71) does not link six root documents: LICENSING.md, NOTICE.md, AI_CONTRIBUTION_POLICY.md, THIRD_PARTY_POLICY.md, CLA_TRANSITION_v2.0.md, CONTRIBUTOR_PRIVACY_NOTICE.md. It also has no licence statement for the repo itself, no status and no citation.
- Why it matters: The licence map, the AI policy and the third-party policy are the documents a contributor most needs and they cannot be found from the README.
- Fix: Add the six documents to the "Legal & IP" and "Contribution" lists and one line on the licence of this repo.
- Work package: WP5

#### PRE-012 (Low) .github

- Where: [.github](https://github.com/openAMRobot/.github)
- Evidence: CITATION.cff exists in 2 of the 7 main repos (openamr-upperbody-sw, openamrobot-release). Missing in openamr-platform-sw, openamr-platform-hw, openamr-platform-fw, openamrobot-docs and .github. No README has a citation section. Scope: One org-level fix.
- Why it matters: Researchers who use the platform have no standard way to cite it, and GitHub shows no "Cite this repository" button on the main software repo.
- Fix: Add one CITATION.cff per main repo from one template (title with "OpenAMRobot", author "Botshare LTD", licence of the repo, version and date of the last release).
- Work package: WP5

#### PRE-013 (Low) .github

- Where: [.github](https://github.com/openAMRobot/.github)
- Evidence: Topics differ without reason. "robotics" is missing on openamrobot-embodied-ai. openamr-upperbody-sw has both "mobile-manipulation" and "mobile-manipulator"; 7 other repos have only "mobile-manipulation". "openarm" is on openamr-upperbody-sw and -hw only, not on openamrobot-manipulation (OpenArm 2.0 is its primary arm), openamr-upperbody-fw or openamrobot-release. "embodied-ai" is missing on 5 repos, "dual-arm" on the upper-body firmware repo, "moveit" and "moveit2" are both on manipulation, "stm32" only on platform-fw. Scope: One org-level fix (repo settings). Homepage is https://docs.openamrobot.ai/ on all 15 public repos (consistent); no repo links botshare.ai.
- Why it matters: Topics are how people find the project on GitHub; uneven topics make some repos invisible in topic searches.
- Fix: Set one core set on every public repo (openamrobot, robotics, ros2, embodied-ai, physical-ai, mobile-manipulation, open-source) plus a short list per repo; drop "mobile-manipulator"; add "openarm" where OpenArm is used.
- Work package: WP5

#### PRE-014 (Low) .github

- Where: [.github](https://github.com/openAMRobot/.github)
- Evidence: About descriptions do not share one pattern and four describe content the repo does not hold. openamr-upperbody-sw: "Open-source mobile base with lift for OpenArm 2.0 dual arms: URDF, MoveIt, Gazebo" (no project name). openamr-upperbody-fw: "Embedded firmware for ... lift, end-effector, and safety-I/O controllers" (repo has no firmware; README says "Planned; no implementation yet"). openamrobot-comm: lists protocols and bridges (README: "Planned, no code yet"). openamr-upperbody-hw: "Mechanical design files" (one Markdown file). openamrobot-manipulation: see its README finding. Scope: One org-level fix (repo settings). Two descriptions lack the final full stop (openamr-upperbody-sw, openamrobot-embodied-ai).
- Why it matters: The About line is the first text a visitor reads; a description that promises absent content costs trust.
- Fix: Use one pattern ("<What> for OpenAMRobot: <contents>.") and add "(planned)" for repos without content.
- Work package: WP5

#### PRE-015 (Low) .github

- Where: [.github, `profile/README.md` line 251](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/profile/README.md#L251)
- Evidence: The table "Active Core Repositories" (lines 253 to 265) omits openamrobot-embodied-ai, openamrobot-manifest and openamrobot-release; the tree at lines 229 to 249 omits openamrobot-embodied-ai, although the track table at line 45 links it. Two headings follow each other, "Maintainers" (line 444) and "Maintainer" (line 455). Three pictures (lines 90, 105, 224) are loaded from the legacy monorepo; one is named OpenAMR_10.png and two share the alt text "Dual-arm Mobile Robot vision". Scope: Area A reports the dead Botshare_docs link (line 273), the stale release dates (line 482) and the price list (line 125) of the same file.
- Why it matters: The profile is the front page of the organization; an incomplete repo list and pictures that depend on a legacy repo weaken it.
- Fix: Add the three repos, merge the two headings, and move the pictures into .github/profile with current names.
- Work package: WP5

#### PRE-016 (Low) .github

- Where: [.github](https://github.com/openAMRobot/.github)
- Evidence: Agent working files sit in the root listing of 8 public repos. AGENTS.md and CLAUDE.md: .github, openamr-platform-sw, openamrobot-interfaces, openamrobot-manifest, openamrobot-manipulation, openamrobot-ui. STATE.md: .github, openamr-platform-sw, openamrobot-docs (235 lines), openamrobot-interfaces, openamrobot-manifest, openamrobot-release, openamrobot-ui (418 lines). .claude/: manifest, manipulation, ui. .github also shows .claude-plugin/, agent-prompts/, agent-rules/, agent-runs.md, harness/ and rollout/ among 49 root entries. Scope: Presentation question for the owner, one org-level decision. Per-repo root listing in Appendix F.
- Why it matters: A first-time visitor of the governance repo sees agent tooling mixed with the legal documents, and STATE.md files expose internal working notes at the top level.
- Fix: Decide one place for agent files (for example a .agents/ or docs/agents/ folder; AGENTS.md may stay as the one root entry), keep STATE.md short as its own header demands (under 60 lines), and explain the files in one README line.
- Work package: WP5

#### PRE-017 (Low) .github

- Where: [.github, `.github/ISSUE_TEMPLATE/good_first_issue.yml` line 15](https://github.com/openAMRobot/.github/blob/b3002a1eca95b3c4cacfede752af486d4ce5e828/.github/ISSUE_TEMPLATE/good_first_issue.yml#L15)
- Evidence: The "Area" list of the good-first-issue form (lines 15 to 22) offers docs, navigation, interfaces, manipulation, UI, manifest and release, CI. It has no entry for firmware, hardware, upper body, embodied AI or communication, although the READMEs of the firmware, hardware, upper-body and embodied-AI repos invite people to take a good first issue. config.yml has two contact links (security, licensing) and none for questions or the community. Scope: Templates present in .github: bug_report, contract_change_request, decision_review, documentation_issue, feature_request, good_first_issue, hardware_issue, harness_mistake, work_package, config.yml (blank issues disabled). No stale link inside the forms.
- Why it matters: Five of the ten advertised tracks cannot be chosen in the form, and a newcomer with a question has no pointer.
- Fix: Add the missing areas and one contact link to the org Discussions or SUPPORT.md.
- Work package: WP5

#### PRE-018 (Low) audits

- Where: [audits](https://github.com/openAMRobot/audits)
- Evidence: Private repo: description is "audits of the project" (lower case, no project name), no topics, no homepage, default branch is named audit/2026-09-28, and there is no README at the root (root holds .github, 2026-09-28-alignment-audit, digital-twin, night-shift). Scope: Area B reports the missing LICENSE, README and NOTICE of this repo.
- Why it matters: Public repos cite this repo and branch as a source; whoever has access finds no entry page and a dated branch as default.
- Fix: Add a root README that says what the repo is and who may read it, set a description in the org pattern, and rename the default branch to main.
- Work package: WP5

#### PRE-019 (Low) openamr-platform-fw

- Where: [openamr-platform-fw, `README.md` line 29](https://github.com/openAMRobot/openamr-platform-fw/blob/bb03151de1bd174d293dde6e0b1de2c4cce9da1c/README.md#L29)
- Evidence: Note box: "This repository is part of the OpenAMRobot vX.X.X release." The version placeholder was never filled in. The README also opens with the 2.0 status and gives the one-line purpose only at line 18, under the previous-platform heading. Scope: Same in 2 other repos: openamr-platform-fw line 29, openamr-platform-hw line 34, openamr-platform-sw line 27 (one finding per repo).
- Why it matters: An unfilled template placeholder at the top of a main README looks unfinished to a first-time visitor.
- Fix: Replace the box with the real state: latest release v0.0.1 (legacy robot), pre-release v2.0.0-rc.1, development on main.
- Work package: WP5

#### PRE-020 (Low) openamr-platform-hw

- Where: [openamr-platform-hw, `README.md` line 34](https://github.com/openAMRobot/openamr-platform-hw/blob/54ebd606e50236dd448776f159b2a7448c95406f/README.md#L34)
- Evidence: Note box: "This repository is part of the OpenAMRobot vX.X.X release." The version placeholder was never filled in. The one-line purpose comes at line 22, under the previous-platform heading. Scope: Same in 2 other repos: openamr-platform-fw line 29, openamr-platform-hw line 34, openamr-platform-sw line 27 (one finding per repo).
- Why it matters: An unfilled template placeholder at the top of a main README looks unfinished to a first-time visitor.
- Fix: Replace the box with the real state: latest release v0.0.1 (legacy robot), pre-release v2.0.0-rc.1, development on main.
- Work package: WP5

#### PRE-021 (Low) openamr-platform-hw

- Where: [openamr-platform-hw, `tests/__pycache__/test_check_hw_repo.cpython-313.pyc`](https://github.com/openAMRobot/openamr-platform-hw/blob/54ebd606e50236dd448776f159b2a7448c95406f/tests/__pycache__/test_check_hw_repo.cpython-313.pyc)
- Evidence: Two compiled Python cache files are tracked: tests/__pycache__/test_check_hw_repo.cpython-313.pyc and tools/ci/__pycache__/check_hw_repo.cpython-313.pyc. The repo has no .gitignore.
- Why it matters: Build leftovers in a hardware repo look careless and change on every local run.
- Fix: Remove both files and add a .gitignore with __pycache__/.
- Work package: WP5

#### PRE-022 (Low) openamr-platform-sw

- Where: [openamr-platform-sw, `README.md` line 27](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/README.md#L27)
- Evidence: Note box: "This repository is part of the OpenAMRobot vX.X.X release." The version placeholder was never filled in. The repo carries the tags v0.0.1 and v2.0.0-rc.1. Scope: Same in 2 other repos: openamr-platform-fw line 29, openamr-platform-hw line 34, openamr-platform-sw line 27 (one finding per repo).
- Why it matters: An unfilled template placeholder at the top of a main README looks unfinished to a first-time visitor.
- Fix: Replace the box with the real state: latest release v0.0.1 (legacy robot), pre-release v2.0.0-rc.1, development on main.
- Work package: WP5

#### PRE-023 (Low) openamr-platform-sw

- Where: [openamr-platform-sw, `NOTICE.md` line 3](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/NOTICE.md#L3)
- Evidence: Old name kept as a second project name: "OpenAMRobot and OpenAMR are project names maintained by the OpenAMRobot organization." (also line 119). The same first line is in NOTICE.md of openamr-platform-fw and openamr-platform-hw. LICENSING.md line 22 of 12 repos (line 33 in openamrobot-release) and openamrobot-docs docs/about/index.md line 39 list "OpenAMRobot, OpenAMR, associated logos". Scope: One org-level decision. Area A reports the same word in .github TRADEMARK_POLICY.md line 5 and LICENSING.md line 22. Prose count: 28 hits in 14 repos; the full list is in G_naming_hits.csv.
- Why it matters: The rule is one project name; a second name in the notice files keeps the old word alive in every repo and names the organization, not Botshare LTD, as its keeper.
- Fix: Decide once whether "OpenAMR" stays as a protected former name. If yes, say "formerly OpenAMR" in TRADEMARK_POLICY.md only; in every case remove it from the NOTICE and LICENSING files and name Botshare LTD.
- Work package: WP5

#### PRE-024 (Low) openamr-platform-sw

- Where: [openamr-platform-sw, `docs/troubleshooting/diagnostics.md` line 56](https://github.com/openAMRobot/openamr-platform-sw/blob/d9fa32df52ef25f16dbd2e8e8c6eef0778c7967e/docs/troubleshooting/diagnostics.md#L56)
- Evidence: 14 relative links in this file point to folders that do not exist in this repo (../hardware/imu.md, ../software/navigation.md, ../firmware/control-loop-pid.md and others; lines 56 to 266). Two anchors are wrong: README.md line 128 links #drive-the-robot (the heading is "4. Drive the robot") and CONTRIBUTING.md line 19 links README.md#related-repositories (the heading is "Related repositories (organisation-level)"). Scope: This is the only public repo with broken relative links to files (16 of 408 checked: 14 files, 2 anchors).
- Why it matters: Dead links in the troubleshooting page stop a user exactly when they need help.
- Fix: Point the 14 links to the pages in openamr-platform-hw, openamr-platform-fw and docs/ of this repo; fix the two anchors.
- Work package: WP5

#### PRE-025 (Low) openamr-upperbody-sw

- Where: [openamr-upperbody-sw, `CITATION.cff` line 6](https://github.com/openAMRobot/openamr-upperbody-sw/blob/59fa06700269d3350cdfb396bab35b4fa145fcfa/CITATION.cff#L6)
- Evidence: Author entity is "Botshare Ltd" (required form: "Botshare LTD"). The file has no version and no date-released, although the repo has the tag v2.0.0-rc.1. Keys are valid CFF 1.2.0; licence MIT matches LICENSE; repository-code is right.
- Why it matters: The citation file is legal-adjacent metadata that tools copy as is; the company name should match the legal form.
- Fix: Write "Botshare LTD"; add version and date-released at each release.
- Work package: WP5

#### PRE-026 (Low) openamr-upperbody-sw

- Where: [openamr-upperbody-sw, `docs/build1_scene.md` line 22](https://github.com/openAMRobot/openamr-upperbody-sw/blob/59fa06700269d3350cdfb396bab35b4fa145fcfa/docs/build1_scene.md#L22)
- Evidence: Public documentation names the private repo as its source: table row "audits audit/2026-09-28 | be17653 | Use Case 1 baseline, M-01, E-01, phase 1 baseline" (16 mentions of "audits" in the Markdown files of this repo; same row in ros2/src/openamrobot_build1_scene/README.md line 56). Scope: evidence files of this repo also contain a local home-directory path of a developer workstation (see area F).
- Why it matters: Readers cannot open the cited source, and the public text reveals the name and branch of an internal repo.
- Fix: Cite a public extract (the org has a public-extract process, .github/public-extract-allowlist.yaml) or say "internal requirements baseline" without the repo name.
- Work package: WP5

#### PRE-027 (Low) openamrobot-docs

- Where: [openamrobot-docs, `docs/DOCUMENTATION_STANDARD.md` line 113](https://github.com/openAMRobot/openamrobot-docs/blob/412127763fd6ccdb03db2f96082587707cd4a2cc/docs/DOCUMENTATION_STANDARD.md#L113)
- Evidence: No README follows one structure. The org standard (lines 73 to 113: 15-step component order, maximum 300 lines, badges, templates) is not met by any repo: badges only in 2 of 15 READMEs, citation section in 0, licence heading spelt "License" in 6 and "Licence" in 1 and absent in 8, three wordings of the contribution paragraph, README length 452 lines (openamr-platform-sw) and 585 (openamrobot-ui). docs/templates holds two competing template sets (README-component.md and component-README.md, README-contract.md and contract-README.md, README-legacy.md and legacy-README.md). Scope: One org-level fix. Scores per repo are in Appendix E; the matrix is in Appendix F.
- Why it matters: Visitors who open several repos see 15 differently built front pages, and maintainers have two templates to choose from.
- Fix: Keep one template set, add the nine standard items to it (purpose, architecture fit, status and version, quick start, docs link, contributing, licence, citation, support) and bring each README to it in one pass.
- Work package: WP5

#### PRE-028 (Low) openamrobot-docs

- Where: [openamrobot-docs, `README.md` line 20](https://github.com/openAMRobot/openamrobot-docs/blob/412127763fd6ccdb03db2f96082587707cd4a2cc/README.md#L20)
- Evidence: The README never links the published site https://docs.openamrobot.ai. The "Status" line (line 20) and the "Join the team" box (lines 22 to 25) sit inside the subsection "Platform Software" of the repository list. There are no commands to build or preview the site (mkdocs).
- Why it matters: The documentation repo is where a docs contributor starts; the site link and the preview command are the two things they need first.
- Fix: Add the site link and a three-line preview quick start at the top; move the status line and the box above "Ecosystem Repositories".
- Work package: WP5

#### PRE-029 (Low) openamrobot-docs

- Where: [openamrobot-docs, `docs/templates/README-hub.md` line 87](https://github.com/openAMRobot/openamrobot-docs/blob/412127763fd6ccdb03db2f96082587707cd4a2cc/docs/templates/README-hub.md#L87)
- Evidence: Company name written "Botshare Ltd" in the README template ("MIT licensed. Maintained by Botshare Ltd.") and in docs/assets/hardware/openamrobot2-general-arrangement.html line 53 ("Owner ... Botshare Ltd, OpenAMRobot"), a published page. Scope: Other "Botshare Ltd" hits: .github ENGINEERING_QUALITY_STANDARD.md line 5 (area A), the two CITATION.cff files (own findings), 18 hits in the private audits repo (extracts of older documents). No "BotShare", "Bot Share", "Open AM Robot", "OpenAM Robot", "Open AMR", "OpenAmRobot" or "Openamrobot" anywhere.
- Why it matters: The required legal form is "Botshare LTD"; a template spreads the wrong form to new READMEs.
- Fix: Replace with "Botshare LTD" in both files.
- Work package: WP5

#### PRE-030 (Low) openamrobot-docs

- Where: [openamrobot-docs, `docs/foundations/navigation/localization.md` line 101](https://github.com/openAMRobot/openamrobot-docs/blob/412127763fd6ccdb03db2f96082587707cd4a2cc/docs/foundations/navigation/localization.md#L101)
- Evidence: Link coordinate-frames.md#why-both: no such anchor (the heading is "Why both `map` and `odom`?"). In addition 63 links in 14 pages (docs/index.md lines 54 and 56, docs/start-here/index.md, docs/learn/index.md, docs/reference/index.md and others) use site-style targets such as "reference/mobile-platform/" or "/assets/roadmap/index.html"; they work on the built site and are dead when the page is read on GitHub. Scope: All 137 navigation targets in mkdocs.yml exist. 28 more unresolved links are placeholders inside docs/templates and are not counted.
- Why it matters: Contributors read and review these pages on GitHub, where the cards and buttons lead nowhere.
- Fix: Fix the anchor. For the site-style links either accept the limit and say so in the docs standard, or write them as relative .md links, which MkDocs converts.
- Work package: WP5

#### PRE-031 (Low) openamrobot-docs

- Where: [openamrobot-docs, `docs/templates/README-component.md` line 10](https://github.com/openAMRobot/openamrobot-docs/blob/412127763fd6ccdb03db2f96082587707cd4a2cc/docs/templates/README-component.md#L10)
- Evidence: The README templates show an ecosystem image from raw.githubusercontent.com/openAMRobot/openamrobot-docs/main/assets/openamrobot-ecosystem.svg (also README-contract.md line 9); the file does not exist in the repo (assets/ holds diagrams and images only).
- Why it matters: Every README built from the template would start with a broken image.
- Fix: Add the image at that path or point the templates to an existing one.
- Work package: WP5

#### PRE-032 (Low) openamrobot-docs

- Where: [openamrobot-docs, `docs/reference/use-cases.md` line 14](https://github.com/openAMRobot/openamrobot-docs/blob/412127763fd6ccdb03db2f96082587707cd4a2cc/docs/reference/use-cases.md#L14)
- Evidence: Positioning as a single-customer product: "OpenAMRobot 2.0 is built to a confidential reference use case (Use Case 1)". Same message on two published pages: docs/assets/roadmap/robot.html line 370 ("OpenAMRobot 2.0 is built for Use Case 1") and docs/assets/roadmap/progress.html line 170 ("The 2.0 target application is Use Case 1").
- Why it matters: The project presents itself as a general-purpose dual-arm mobile manipulator; saying that 2.0 is built for one confidential customer case narrows it and invites questions the NDA forbids answering.
- Fix: Say that 2.0 is a general platform whose first requirements baseline came from a confidential reference use case, and keep the use case as one row in the table.
- Work package: WP5

#### PRE-033 (Low) openamrobot-docs

- Where: [openamrobot-docs, `mkdocs.yml` line 149](https://github.com/openAMRobot/openamrobot-docs/blob/412127763fd6ccdb03db2f96082587707cd4a2cc/mkdocs.yml#L149)
- Evidence: Grocery naming under the 2.0 product: navigation "Grocery demonstrator" (lines 149 to 153) and "Dark-store pick simulation" (line 142) sit under reference/openamrobot-2/, 30 file paths carry "grocery" or "dark-store" (for example tools/dark-store-sim/, docs/assets/simulation/openamrobot2-dark-store-sim.html), while docs/reference/use-cases.md line 25 says grocery requirements "belong to OpenAMRobot 3.0 and do not drive the 2.0 design". openamr-upperbody-sw has a public tag sim-grocery-demo-2026-11-18. Scope: The wording inside the pages is careful ("one of our first demonstration use cases", "a demonstration scenario, not a 2.0 requirement"); 117 lines in 40 files of openamrobot-docs mention grocery or dark store, 2 lines in .github profile/README.md (lines 97 and 333), 1 in openamr-upperbody-sw. No workflow is named after a grocery demo on the default branches.
- Why it matters: The only named demonstrator and simulation of 2.0 are grocery ones, so a visitor reads the product as a grocery robot despite the disclaimers.
- Fix: Move the grocery pages under the use-case section, give the demonstrator a neutral name (for example "pick and place demonstrator: dark-store scene") and add a second, non-grocery example.
- Work package: WP5

#### PRE-034 (Low) openamrobot-manifest

- Where: [openamrobot-manifest, `README.md` line 20](https://github.com/openAMRobot/openamrobot-manifest/blob/9681dafeffd4a8ee7b77b2973afa5b166b2827af/README.md#L20)
- Evidence: Heading "Pinned release checkout (OA-39)" (line 20) has one sentence and is followed directly by the next heading at line 23. A section "ROS 2 CI image" (line 195) comes after the closing legal block. Scope: openamrobot-ui README.md has the same pattern: "Frontend bundle integrity (#59)" at line 552 after the legal block, and a paragraph at line 275 that starts "The proposed rosbridge allowlist (#63/#64)" in pull-request wording.
- Why it matters: Broken section structure makes the page look unedited.
- Fix: Merge line 20 to 22 into the next section and move "ROS 2 CI image" above the legal block.
- Work package: WP5

#### PRE-035 (Low) openamrobot-release

- Where: [openamrobot-release, `CITATION.cff` line 6](https://github.com/openAMRobot/openamrobot-release/blob/b1bbe4508a537d51b69b658f046a7934c756f1b1/CITATION.cff#L6)
- Evidence: Author entity is "Botshare Ltd". Title is "open-source dual-arm mobile manipulator for embodied AI" while version (line 26) is "0.0.1" and date-released (line 27) "2026-07-11", the legacy single-base robot without arms. Keys are valid CFF 1.2.0; the licence list (MIT, CC-BY-4.0, CERN-OHL-P-2.0) matches the licence map in LICENSE.
- Why it matters: A citation that pairs the 2.0 product description with the 0.0.1 version points readers to the wrong artefact.
- Fix: Write "Botshare LTD"; either describe v0.0.1 as the mobile base or update version and date when v2.0.0 is released.
- Work package: WP5

## 5. Third-party licence inventory

Verdict column: OK, approved exception, or finding with the reason. Two tables by repository group, then transitive dependencies, the OpenArm compliance tables and the list of vendor datasheets (intentionally public, not findings).

### 5.1 ROS 2, AI and release repositories

##### 2a. Sources, images, tools, copied files and assets

| repo | item | version or pin | licence | how used | where declared (path) | verdict |
|---|---|---|---|---|---|---|
| openamr-platform-sw | Docker base image ros:jazzy-ros-base | tag, no digest | Ubuntu and ROS mix (Apache-2.0, BSD, GPL and LGPL system packages) | base of the dev image and CI container | `Dockerfile` line 1; 6 workflows | OK (image is built locally, not published) |
| openamr-platform-sw | apt in Dockerfile: ros-gz-sim, ros-gz-bridge, nav2-bringup, nav2-common, nav2-map-server, nav2-msgs, opennav-docking, apriltag-ros, apriltag-msgs, robot-state-publisher, joint-state-publisher, xacro, tf2, tf2-ros, rclcpp, rclpy, geometry-msgs, sensor-msgs, std-msgs, rmw-cyclonedds-cpp, rviz2, colcon, rosdep, vcstool, git, wget, curl | Jazzy and Ubuntu apt, not pinned | Apache-2.0, BSD, MIT (as in 2b); CycloneDDS EPL-2.0 or EDL-1.0; git GPL-2.0, wget GPL-3.0, curl MIT-style (tools) | dev image | `Dockerfile` lines 7 to 49 | OK |
| openamr-platform-sw | apt in Dockerfile: ros-jazzy-slam-toolbox, ros-jazzy-nav2-amcl | not pinned | LGPL-2.1, LGPL-2.1-or-later | runtime, separate packages | `Dockerfile` lines 22, 26 | approved exception |
| openamr-platform-sw | apt in Dockerfile: ros-jazzy-laser-filters | not pinned (upstream 2.0.10) | BSD | installed, no longer used by any launch file | `Dockerfile` line 28 | OK (unused, can be dropped) |
| openamr-platform-sw | apt in Dockerfile: ros-jazzy-joint-state-publisher-gui | not pinned | BSD; needs PyQt5 (GPL-3.0) | GUI tool | `Dockerfile` line 35 | finding (Low part of the copyleft register finding) |
| openamr-platform-sw | Slamtec sllidar_ros2 | 34300099fadfc772965962dec837bf436706188f | BSD-2-Clause (RoboPeak, Slamtec) | built from source in CI and on the robot; external | `.github/workflows/drivers-bringup-tests.yml` lines 27, 28; `openamrobot_drivers/package.xml` | OK |
| openamr-platform-sw | micro_ros_agent | manifest pin 7c932329 | Apache-2.0 | runtime, external | `openamrobot_drivers/package.xml` line 12 | OK |
| openamr-platform-sw | Raspberry Pi libcamera fork with camera_ros | not pinned, built on the robot | LGPL-2.1-or-later (libcamera core); camera_ros MIT | real-robot camera driver, dynamic linking | `docs/real_robot/01_bringup.md` line 45; `openamrobot_perception/package.xml` line 14 | finding: LGPL, not approved, not pinned |
| openamr-platform-sw | Renode portable | 1.16.1, SHA-256 pinned | MIT (Antmicro) | downloaded at run time for SIL, not committed | `ros2/src/openamrobot_sil/openamrobot_sil/renode_fw.py` lines 32 to 34 | OK |
| openamr-platform-sw | openamr-platform-fw firmware image | fcf81f8e2fe2fa9000685ab233907adbfadeec2a | MIT (own) | fetched and built at run time | `renode_fw.py` line 21 | OK |
| openamr-platform-sw | ARM toolchain: gcc-arm-none-eabi, binutils-arm-none-eabi, libnewlib-arm-none-eabi, ninja, cmake | exact apt versions | GPL-3.0 with GCC runtime exception, BSD-style newlib, Apache-2.0, BSD-3-Clause | CI build tools only | `.github/workflows/sil-tests.yml` lines 34 to 36 | OK (tools) |
| openamr-platform-sw | Gazebo Harmonic vendor packages (gz-sim-vendor, gz-tools-vendor, sdformat-vendor) | 0.0.13, 0.0.8, 0.0.14 exact apt builds | Apache-2.0 | simulation runtime | `.github/workflows/clearance-trials.yml` lines 33 to 35 | OK |
| openamr-platform-sw | ros2-apt-source | 1.3.0 | Apache-2.0 | CI setup | `.github/workflows/clearance-trials.yml` line 32 | OK |
| openamr-platform-sw | GitHub Actions: actions/checkout, actions/upload-artifact | SHA pinned in most workflows, `@v4` in 2 | MIT | CI | `.github/workflows/*.yml` | OK |
| openamr-platform-sw | Copied files: Nav2 behaviour trees `navigate_to_pose.xml`, `navigate_through_poses.xml`, stage 1 of `navigate_to_station.xml` | navigation2 1.3.14, 58e4019e | Apache-2.0 | modified copies, SPDX Apache-2.0 header, changes listed | `NOTICE.md` lines 89 to 97; `LICENSES/Apache-2.0.txt` | OK |
| openamr-platform-sw | Copied files: `launch/navigation_launch.py`, `launch/localization_launch.py` | nav2_bringup, branch jazzy, commit not recorded | Apache-2.0, Copyright (c) 2018 Intel Corporation, header kept | modified copies | `NOTICE.md` lines 108 to 115 | OK (upstream commit unknown, stated in NOTICE) |
| openamr-platform-sw | Copied file: `launch/online_async_launch.py` | slam_toolbox, branch jazzy (2.8.5) | LGPL-2.1 | modified copy, no notice | not declared | finding: Blocker |
| openamr-platform-sw | Copied file: `config/slam.yaml` | slam_toolbox `config/mapper_params_online_async.yaml` | LGPL-2.1 repository | modified copy of parameters, no notice | not declared | finding: Low |
| openamr-platform-sw | `config/nav2_params.yaml`, `rviz/nav2_view.rviz`, `rviz/openamr_nav.rviz` | n/a | own | same parameter names as nav2_bringup defaults (59, 68 and 55 percent of lines equal) but none of the 25 upstream comment lines is present | none | OK (no evidence of a copied file) |
| openamr-platform-sw | 18 ament template tests (`test_copyright.py`, `test_flake8.py`, `test_pep257.py` in 6 packages) | ROS 2 `ros2 pkg create` template | Apache-2.0, Copyright 2015 and 2017 Open Source Robotics Foundation, header kept | unmodified copies, test only | file headers; not in NOTICE | finding: Low (NOTICE gap) |
| openamr-platform-sw | AprilTag textures `apriltag_36h11_id0.png`, `_id1.png`, `_id2.png` (docking) | AprilRobotics apriltag-imgs, tag36h11 IDs 0 to 2, upscaled to 200 px | BSD-2-Clause | modified copies (upscaled) | `NOTICE.md` lines 34 to 41 (names a file `tag0_big.png` that does not exist) | finding: Low (stale NOTICE entry, no licence file beside them) |
| openamr-platform-sw | AprilTag textures `apriltag_36h11_id3.png`, `_id4.png` (station alignment) | apriltag-imgs master, sha256 in NOTICE (ID 3 hash re-checked by me: matches) | BSD-2-Clause, licence file beside them | modified copies | `NOTICE.md` lines 99 to 106; `LICENSES/BSD-2-Clause.txt` | OK |
| openamr-platform-sw | `vendor/can_sil/` emulators | openamr-platform-fw ad4b0237 (draft PR head) | MIT (own) | vendored, unmodified, hashes verified | `NOTICE.md` lines 69 to 75; `vendor/can_sil/PROVENANCE.md` | OK |
| openamr-platform-sw | `renode/sil_renode_helpers.py` function adapted from platform-fw | fcf81f8e | MIT (own) | adapted | `NOTICE.md` lines 77 to 82 | OK |
| openamr-platform-sw | Visual meshes `meshes/visual/*.stl` (10 files) | generated from openamr-platform-hw CAD v0.2 | CERN-OHL-P-2.0 (chassis), MIT (envelopes) | own; vendor parts are generated boxes and revolved profiles | `meshes/PROVENANCE.yaml`; `NOTICE.md` lines 61 to 67 | OK |
| openamr-platform-sw | Legacy collision meshes `meshes/collision/*.STL` (12 files, 16.5 MB) and `urdf/robot.sdf` | SolidWorks export, release 001 | declared CERN-OHL-P-2.0 | own CAD per NOTICE; contains detailed lidar, castor and wheel geometry of purchased parts | `NOTICE.md` lines 43 to 59 | finding: Medium (source of vendor part geometry not stated) |
| openamr-platform-sw | Images: 11 PNG in `docs/evidence/2026-10-25-base-model/`, 3 SVG diagrams, `openamrobot_nav2/images/*.png` (3), `openamrobot_docking/media/demo_preview.png` | n/a | own (gnome-screenshot metadata, own renders) | documentation | none | OK |
| openamr-platform-sw | Maps `my_map.pgm`, `my_map.pgm.bak`, `station_alignment_map.pgm`; worlds `walled_world.sdf`, `sil_flat.sdf`, `station_alignment.sdf` | n/a | own | simulation assets | none | OK |
| openamr-platform-sw | `tools/cad` Python tools: cadquery-ocp 8.0.1.1.0, trimesh 5.2.0, fast-simplification 0.2.0, numpy 2.5.3, PyYAML 6.0.3 | exact | Apache-2.0 (wraps Open CASCADE, LGPL-2.1 with exception), MIT, MIT, BSD-3-Clause, MIT | developer tool that generates the visual meshes; not shipped | `tools/cad/README.md` line 25; `meshes/PROVENANCE.yaml` | OK (tool) |
| openamr-upperbody-sw | Dev container image osrf/ros:jazzy-desktop | tag, no digest | Ubuntu and ROS mix | dev container | `.devcontainer/devcontainer.json` line 3 | OK |
| openamr-upperbody-sw | Dev container features common-utils:2, desktop-lite:1 | major tag | MIT (devcontainers/features) | dev container | `.devcontainer/devcontainer.json` lines 5, 11 | OK |
| openamr-upperbody-sw | enactic/openarm_description | 14ff67b638ff1c738a1b9a6be8aaa5ce5ed2c831 | Apache-2.0 (LICENSE.txt and package.xml at the pin) | external checkout, included by xacro, not copied | `ros2/src/openamrobot_upperbody_description/config/upstream_pins.yaml` line 12 | OK |
| openamr-upperbody-sw | enactic/openarm_ros2 | 4e837e1d0dae692ff67b560b69d8d281d7a8d4ed | Apache-2.0 | external checkout | `upstream_pins.yaml` line 13 | OK |
| openamr-upperbody-sw | enactic/openarm_can | bfd4e52194aefe38389fa6e670be3738136facb9 (tag 1.4.1) | Apache-2.0 | external, linked by the upstream driver and by one test | `ros2/src/openamrobot_openarm_emulator/config/sil_pins.yaml` line 12 | OK |
| openamr-upperbody-sw | enactic/openarm_mujoco | 1daab06716b779376dbe7f01fb0548f8b539bb35 | Apache-2.0 | external; 16 finger STL files copied into the generated model at build time, sha256 checked | `simulation/sim_pins.yaml` lines 5 to 41; `NOTICE.md` lines 26 to 28 | OK |
| openamr-upperbody-sw | enactic/openarm (documentation) | e15e09e056098348d6f437389bbf48179caa82b6 | Apache-2.0 | read only | `sil_pins.yaml` line 14 | OK |
| openamr-upperbody-sw | Six files derived from OpenArm (2 presets, arm_controllers.yaml, kinematics.yaml, pilz_cartesian_limits.yaml, section 1 of openamrobot.srdf) | pins above | Apache-2.0, Enactic headers kept, changes stated | modified copies | `NOTICE.md` lines 11 to 24; `LICENSES/Apache-2.0.txt`; package.xml licence tags | OK |
| openamr-upperbody-sw | `config/moveit_controllers.yaml` | openarm_ros2 4e837e1 (39 of 50 lines equal) | labelled MIT; upstream is Apache-2.0 | same structure as upstream, own controller names | file header | finding: Low |
| openamr-upperbody-sw | `config/ompl_planning.yaml` | MoveIt 2.12 `default_configs/ompl_planning.yaml` (11 lines) plus Setup Assistant output | labelled MIT; upstream is BSD-3-Clause | partial copy | file header line 3 | finding: Low (same finding) |
| openamr-upperbody-sw | Python packages for simulation: mujoco 4.0.1, pin 4.1.0, usd-core 26.11, trimesh 5.2.1, pycollada 0.9.3, scipy 1.18.1, numpy 2.5.3, PyYAML 6.0.3, jsonschema 4.26.0, pytest 8.4.2 | exact | Apache-2.0, BSD (PyPI says BSD-3-Clause; the file comment says BSD-2-Clause), TOST-1.0 (Pixar, modified Apache-2.0), MIT, BSD-3-Clause, BSD-3-Clause, BSD-3-Clause, MIT, MIT, MIT | generators and tests | `simulation/requirements.txt` | OK (usd-core licence is a custom permissive licence: note) |
| openamr-upperbody-sw | xacro (pip) | 2.1.1, sha256 pinned | BSD-3-Clause | model expansion | `simulation/requirements-xacro.txt` line 5 | OK |
| openamr-upperbody-sw | NVIDIA Isaac Sim container | nvcr.io/nvidia/isaac-sim:5.1.0 | NVIDIA licence terms accepted with `ACCEPT_EULA=Y`; Isaac Sim source is Apache-2.0 | optional, never run | `simulation/sim_pins.yaml` lines 44 to 48; `docs/simulators.md` line 362 | finding: Low (licence not recorded) |
| openamr-upperbody-sw | apt in workflows: ros-jazzy-moveit, ros-gz, gz-ros2-control, navigation2, nav2-bringup, rmw-cyclonedds-cpp, python3-can, iproute2, can-utils, gdb, ffmpeg, xvfb, libgl1-mesa-dri, x11-utils, python3-pil, ros-dev-tools | not pinned (Gazebo vendor builds pinned) | BSD, Apache-2.0, LGPL-2.1-or-later (nav2_amcl inside navigation2), EPL-2.0 or EDL-1.0, LGPL-3.0-only (python-can), GPL-2.0 (iproute2, can-utils is GPL-2.0 or BSD-3-Clause), GPL-3.0 (gdb), GPL or LGPL (ffmpeg, libx264 is GPL-2.0), MIT-style X11, HPND (Pillow) | CI only | `.github/workflows/baseline1-acceptance.yml` lines 165, 238, 268 to 272; `build1-scene-tests.yml` line 180; `model-tests.yml` lines 267, 340 | finding for python-can; rest OK as CI tools (listed in the register finding) |
| openamr-upperbody-sw | GitHub Actions: actions/checkout, cache, upload-artifact, download-artifact; ros-tooling/setup-ros 0.7.19 | SHA pinned | MIT; Apache-2.0 | CI | `.github/workflows/*.yml` | OK |
| openamr-upperbody-sw | Evidence scripts import vtk, PIL, lxml | not pinned | BSD-3-Clause, HPND, BSD-3-Clause | one-off render scripts | `evidence/renders/render_v01.py` line 16 | OK |
| openamr-upperbody-sw | Images: `docs/media/*.png` (3), 20 PNG renders and captures under `evidence/` | n/a | own renders of the combined model (show OpenArm meshes, Apache-2.0; README line 120 credits OpenArm) | documentation | none | OK |
| openamr-upperbody-sw | OpenRAL pull request 497 | n/a | not confirmed by the authors of the doc | "read for approach only. No file of it is used here" | `docs/simulators.md` line 382 | OK as stated (not verified) |
| openamrobot-manipulation | enactic/openarm_ros2, enactic/openarm_description | 4e837e1d..., 14ff67b6... | Apache-2.0 | cloned into a temporary workspace by vcstool, not copied | `integration/openarm_v2_fake_baseline/openarm_v2.dev.repos` lines 19 to 30 | OK |
| openamrobot-manipulation | Wrapper launch files that follow upstream `demo.launch.py` and `openarm.bimanual.launch.py` | same pins | own MIT; provenance stated in the docstring; 12 percent of lines equal to upstream | own code calling upstream packages | `launch/openarm_v2_fake_moveit.launch.py` lines 9 to 11 | OK |
| openamrobot-interfaces | Docker image ros:jazzy-ros-base | tag | as above | CI | `.github/workflows/ros2-jazzy.yml` line 15 | OK |
| openamrobot-interfaces | apt in CI: colcon, rosdep, python3-jsonschema, python3-yaml, rmw-fastrtps-cpp, rmw-cyclonedds-cpp | not pinned | Apache-2.0, MIT, Apache-2.0, EPL-2.0 or EDL-1.0 | CI | `.github/workflows/ros2-jazzy.yml` line 30 | OK |
| openamrobot-interfaces | Python imports in tools: catkin_pkg, rosidl_adapter, jsonschema, yaml | Jazzy | BSD, Apache-2.0, MIT, MIT | tools and tests | `tools/*.py` | OK |
| openamrobot-interfaces | LeRobot (dataset format reference) | v0.6.1, 7e241bd630a3719a56157a497ce5d08f244784f1 | Apache-2.0 | referenced in a contract document; no code or data copied | `docs/c9-lerobot-dataset-contract.md` lines 73, 159 | OK |
| openamrobot-interfaces | enactic/openarm_dataset (reference) | 1add81f9390afbbe1c1ebdf6bac0b22d687c56b4 | Apache-2.0 (as stated in the doc and in the OpenArm README; LICENSE not fetched) | referenced only | `docs/c9-lerobot-dataset-contract.md` line 160 | OK |
| openamrobot-comm | (none) | | | placeholders only (`.gitkeep`) | | OK |
| openamrobot-manifest | Slamtec/sllidar_ros2 | 34300099fadfc772965962dec837bf436706188f | BSD-2-Clause | source dependency pulled into the workspace and the rc.1 archive | `openamrobot.repos` line 19; `releases/v2.0.0-rc.1.repos` lines 52 to 55 | OK; finding: Low (licence not recorded in the manifest) |
| openamrobot-manifest | micro-ROS/micro-ROS-Agent | 7c932329ad5591ef23942ef1962534258c16b000 (5.0.2) | Apache-2.0 (has NOTICE and 3rd-party-licenses.txt) | same | `openamrobot.repos` line 20; `releases/v2.0.0-rc.1.repos` lines 56 to 59 | OK; same Low finding |
| openamrobot-manifest | enactic/openarm_description, openarm_ros2, openarm_can | 14ff67b6..., 4e837e1d..., bfd4e521... | Apache-2.0 | Digital Twin profile | `releases/v2.0.0-rc.1-digital-twin.repos` lines 18 to 29 | OK; same Low finding |
| openamrobot-manifest | CI image ghcr.io/openamrobot/ci-ros2-jazzy | sha256:1653d4bd... | unknown contents | "candidate", not used by a workflow | `ci/ros2-image.txt` line 1 | finding: Low (no recipe) |
| openamrobot-manifest | Docker image ros:jazzy-ros-base | sha256:c3706ef0... (digest pinned) | as above | CI | `.github/workflows/jazzy-driver-sources.yml` line 16 | OK |
| openamrobot-manifest | pip in CI: yamllint 1.38.0, vcstool 0.3.0, PyYAML 6.0.2 | exact | GPL-3.0-or-later, Apache-2.0, MIT | CI lint tools, separate programs | `.github/workflows/manifest-validation.yml` line 30 | OK as CI tool (yamllint listed in the register finding) |
| openamrobot-manifest | apt in bootstrap: ros-jazzy-ros-base, ros-dev-tools, python3-vcstool, python3-can, ros-gz, gz-ros2-control, navigation2, nav2-bringup, moveit and others | not pinned | as in 2b; python-can LGPL-3.0-only | supported Digital Twin install | `tools/bootstrap_digital_twin.sh` lines 28 to 79 | finding for python-can (platform-sw finding) |
| openamrobot-release | PyYAML | 6.0.3 | MIT | release builder | `requirements-release.txt` line 1 | OK |
| openamrobot-release | Dev container image mcr.microsoft.com/devcontainers/python:1-3.12-bookworm | tag | MIT (devcontainers images), Debian contents | dev container | `.devcontainer/devcontainer.json` line 3 | OK |
| openamrobot-release | Docker image ros:jazzy-ros-base | digest pinned: sha256:066420e0... in the manifest file; the stored evidence log shows sha256:c3706ef0... | as above | install validation | `navigation-install-manifest.json` line 11; `evidence/navigation-install-20261006-final/image-pull.log` | OK |
| openamrobot-release | rc.1 source archive contents: 12 own repos plus sllidar_ros2 and micro-ROS-Agent | pins equal to the manifest (compared: identical) | MIT, CERN-OHL-P-2.0, CC BY 4.0, BSD-2-Clause, Apache-2.0 | redistributed source snapshot | `manifests/v2.0.0-rc.1.repos`; `RC1_RELEASE.md` lines 76 to 79 | OK; finding: Low (release notes do not name the two third-party trees) |
| openamrobot-release | GitHub Actions: actions/checkout, setup-python, upload-artifact | `@v4`, `@v5` and SHA | MIT | CI | `.github/workflows/*.yml` | OK |
| openamrobot-embodied-ai | Python: PyYAML, jsonschema, pytest (optional) | not pinned | MIT | runtime of the QA tool, test | `python/pyproject.toml` lines 13 to 19 | OK |
| openamrobot-embodied-ai | setuptools | >=61 | MIT | build | `python/pyproject.toml` line 2 | OK |
| openamrobot-embodied-ai | Docker image ros:jazzy-ros-base | tag | as above | CI | `.github/workflows/ros2-jazzy.yml` line 20 | OK |
| openamrobot-embodied-ai | 4 ament template tests | ROS 2 template | Apache-2.0 (OSRF), header removed | copies, test only | `ros2/*/test/test_flake8.py`, `test_pep257.py` | finding: Low |
| openamrobot-embodied-ai | LeRobot, ACT, NVIDIA GR00T | none | Apache-2.0 (lerobot 0.7.1 on PyPI); GR00T model terms not checked | named as planned work only; no code, weight or dataset present | `README.md` lines 6, 16 | OK today; finding: Medium (no NOTICE.md or review rule) |

##### 2b. ROS and system dependencies declared in package.xml (complete, one row per repo and dependency)

| repo | item | version or pin | licence | how used | where declared (path) | verdict |
|---|---|---|---|---|---|---|
| openamr-platform-sw | action_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | ament_cmake | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build tool | `ros2/src/openamrobot_docking/package.xml` | OK |
| openamr-platform-sw | ament_cmake_pytest | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/src/openamrobot_docking/package.xml` | OK |
| openamr-platform-sw | ament_copyright | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/src/{openamrobot_bringup,openamrobot_description,openamrobot_drivers,openamrobot_gazebo,openamrobot_nav2,openamrobot_perception}/package.xml` | OK |
| openamr-platform-sw | ament_flake8 | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/src/{openamrobot_bringup,openamrobot_description,openamrobot_drivers,openamrobot_gazebo,openamrobot_nav2,openamrobot_perception}/package.xml` | OK |
| openamr-platform-sw | ament_index_python | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_clearance_trials,openamrobot_nav2,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | ament_pep257 | ROS 2 Jazzy apt, not pinned | Apache-2.0 and MIT | test only | `ros2/src/{openamrobot_bringup,openamrobot_description,openamrobot_drivers,openamrobot_gazebo,openamrobot_nav2,openamrobot_perception}/package.xml` | OK |
| openamr-platform-sw | apriltag_msgs | ROS 2 Jazzy apt, not pinned (upstream 2.0.2) | MIT | runtime | `ros2/src/{openamrobot_docking,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | apriltag_ros | ROS 2 Jazzy apt, not pinned (upstream 3.4.0) | MIT | runtime | `ros2/src/{openamrobot_docking,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | builtin_interfaces | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_nav2,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | camera_ros | ROS 2 Jazzy apt, not pinned (upstream 0.8.1) | MIT (links libcamera, LGPL-2.1-or-later) | runtime | `ros2/src/openamrobot_perception/package.xml` | finding: pulls libcamera (LGPL-2.1-or-later), not an approved exception |
| openamr-platform-sw | diagnostic_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | geometry_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build and runtime, runtime | `ros2/src/{openamrobot_clearance_trials,openamrobot_docking,openamrobot_nav2,openamrobot_sil,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | iproute2 | Ubuntu 24.04 apt (rosdep key), not pinned | GPL-2.0-or-later (Ubuntu package, not fetched) | runtime | `ros2/src/openamrobot_sil/package.xml` | OK as a separate program (GPL), see the finding on unrecorded copyleft components |
| openamr-platform-sw | joint_state_publisher | ROS 2 Jazzy apt, not pinned (upstream 2.4.3) | BSD (package.xml says "BSD") | runtime | `ros2/src/{openamrobot_clearance_trials,openamrobot_description,openamrobot_gazebo,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | joint_state_publisher_gui | ROS 2 Jazzy apt, not pinned (upstream 2.4.3) | BSD (needs python_qt_binding and PyQt5, GPL-3.0) | runtime | `ros2/src/openamrobot_description/package.xml` | finding (Low): pulls PyQt5 (GPL-3.0) as a separate GUI program, not recorded |
| openamr-platform-sw | launch | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_clearance_trials,openamrobot_docking,openamrobot_sil,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | launch_ros | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_clearance_trials,openamrobot_docking,openamrobot_sil,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | lifecycle_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | micro_ros_agent | 7c932329ad5591ef23942ef1962534258c16b000 (openamrobot-manifest openamrobot.repos) | Apache-2.0 | runtime | `ros2/src/openamrobot_drivers/package.xml` | OK |
| openamr-platform-sw | nav2_amcl | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | LGPL-2.1-or-later | runtime | `ros2/src/openamrobot_nav2/package.xml` | approved exception |
| openamr-platform-sw | nav2_behaviors | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | nav2_bringup | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | nav2_bt_navigator | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | nav2_collision_monitor | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | nav2_common | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | nav2_controller | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | nav2_graceful_controller | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | nav2_lifecycle_manager | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | nav2_map_server | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 and BSD-3-Clause | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | nav2_msgs | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/{openamrobot_clearance_trials,openamrobot_docking,openamrobot_nav2,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | nav2_navfn_planner | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 and BSD-3-Clause | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | nav2_planner | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | nav2_regulated_pure_pursuit_controller | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | nav2_smoother | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | nav2_velocity_smoother | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | nav2_waypoint_follower | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | nav_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_clearance_trials,openamrobot_nav2,openamrobot_sil,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | opennav_docking | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | python3-can | Ubuntu 24.04 apt (rosdep key), not pinned | LGPL-3.0-only (PyPI python-can) | runtime | `ros2/src/openamrobot_sil/package.xml` | finding: LGPL-3.0-only, not an approved exception |
| openamr-platform-sw | python3-pytest | Ubuntu 24.04 apt (rosdep key), not pinned | MIT (PyPI) | test only | `ros2/src/{openamrobot_bringup,openamrobot_clearance_trials,openamrobot_description,openamrobot_docking,openamrobot_drivers,openamrobot_gazebo,openamrobot_nav2,openamrobot_perception,openamrobot_sil,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | python3-yaml | Ubuntu 24.04 apt (rosdep key), not pinned | MIT (PyPI) | runtime, test only | `ros2/src/{openamrobot_clearance_trials,openamrobot_nav2,openamrobot_sil}/package.xml` | OK |
| openamr-platform-sw | rclcpp | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build and runtime | `ros2/src/openamrobot_docking/package.xml` | OK |
| openamr-platform-sw | rclpy | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_clearance_trials,openamrobot_docking,openamrobot_nav2,openamrobot_perception,openamrobot_sil,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | robot_localization | ROS 2 Jazzy apt, not pinned (upstream 3.8.4) | Apache-2.0 | runtime | `ros2/src/openamrobot_bringup/package.xml` | OK |
| openamr-platform-sw | robot_state_publisher | ROS 2 Jazzy apt, not pinned (upstream 3.3.4) | BSD (links orocos_kdl, LGPL-2.1-or-later) | runtime | `ros2/src/{openamrobot_clearance_trials,openamrobot_description,openamrobot_gazebo,openamrobot_sil,openamrobot_station_alignment}/package.xml` | finding: links orocos_kdl (LGPL-2.1-or-later), not an approved exception |
| openamr-platform-sw | ros_gz_bridge | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_clearance_trials,openamrobot_docking,openamrobot_gazebo,openamrobot_sil,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | ros_gz_sim | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_clearance_trials,openamrobot_gazebo,openamrobot_sil,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | rosgraph_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/openamrobot_sil/package.xml` | OK |
| openamr-platform-sw | rviz2 | ROS 2 Jazzy apt, not pinned (upstream 14.1.25) | BSD (links Qt5, LGPL-3.0) | runtime | `ros2/src/{openamrobot_bringup,openamrobot_description,openamrobot_nav2}/package.xml` | OK; Qt5 is LGPL-3.0, see the finding on unrecorded copyleft components |
| openamr-platform-sw | sensor_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_docking,openamrobot_nav2,openamrobot_perception,openamrobot_sil,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | slam_toolbox | ROS 2 Jazzy apt, not pinned (upstream 2.8.5) | LGPL-2.1 (package.xml says "LGPL"; LICENSE file is LGPL v2.1) | runtime | `ros2/src/openamrobot_nav2/package.xml` | approved exception as a dependency; finding: its launch file and parameter file are copied into openamrobot_nav2 |
| openamr-platform-sw | sllidar_ros2 | 34300099fadfc772965962dec837bf436706188f (openamrobot-manifest openamrobot.repos, drivers-bringup-tests.yml) | BSD-2-Clause (LICENSE file at the pin; package.xml says "BSD") | runtime | `ros2/src/openamrobot_drivers/package.xml` | OK |
| openamr-platform-sw | std_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_docking,openamrobot_nav2,openamrobot_sil,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | std_srvs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_clearance_trials,openamrobot_docking,openamrobot_nav2,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | tf2 | ROS 2 Jazzy apt, not pinned | BSD (package.xml says "BSD") | build and runtime | `ros2/src/openamrobot_docking/package.xml` | OK |
| openamr-platform-sw | tf2_ros | ROS 2 Jazzy apt, not pinned | BSD (package.xml says "BSD") | build and runtime, runtime | `ros2/src/{openamrobot_bringup,openamrobot_description,openamrobot_docking,openamrobot_gazebo}/package.xml` | OK |
| openamr-platform-sw | tf2_ros_py | ROS 2 Jazzy apt, not pinned | BSD (package.xml says "BSD") | runtime | `ros2/src/{openamrobot_nav2,openamrobot_station_alignment}/package.xml` | OK |
| openamr-platform-sw | twist_mux | ROS 2 Jazzy apt, not pinned (upstream 4.5.1) | Apache-2.0 | runtime | `ros2/src/openamrobot_nav2/package.xml` | OK |
| openamr-platform-sw | visualization_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/openamrobot_docking/package.xml` | OK |
| openamr-platform-sw | xacro | ROS 2 Jazzy apt, not pinned (upstream 2.2.0) | BSD (package.xml says "BSD") | runtime | `ros2/src/{openamrobot_clearance_trials,openamrobot_description,openamrobot_gazebo,openamrobot_sil,openamrobot_station_alignment}/package.xml` | OK |
| openamr-upperbody-sw | ament_cmake | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build tool | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator,openamrobot_upperbody_bringup,openamrobot_upperbody_control,openamrobot_upperbody_description,openamrobot_upperbody_gazebo,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | ament_cmake_gtest | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/src/openamrobot_openarm_emulator/package.xml` | OK |
| openamr-upperbody-sw | ament_cmake_pytest | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator,openamrobot_upperbody_control,openamrobot_upperbody_description,openamrobot_upperbody_gazebo,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | ament_cmake_python | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build tool | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | ament_cmake_ros | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/src/openamrobot_upperbody_description/package.xml` | OK |
| openamr-upperbody-sw | ament_index_python | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/src/openamrobot_upperbody_description/package.xml` | OK |
| openamr-upperbody-sw | builtin_interfaces | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/src/{openamrobot_upperbody_bringup,openamrobot_upperbody_gazebo}/package.xml` | OK |
| openamr-upperbody-sw | control_msgs | ROS 2 Jazzy apt, not pinned (upstream 5.11.0) | BSD-3-Clause | runtime, test only | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator,openamrobot_upperbody_bringup,openamrobot_upperbody_gazebo}/package.xml` | OK |
| openamr-upperbody-sw | controller_interface | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build and runtime | `ros2/src/openamrobot_openarm_emulator/package.xml` | OK |
| openamr-upperbody-sw | controller_manager | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator,openamrobot_upperbody_bringup,openamrobot_upperbody_control,openamrobot_upperbody_gazebo}/package.xml` | OK |
| openamr-upperbody-sw | controller_manager_msgs | ROS 2 Jazzy apt, not pinned | BSD (package.xml says "BSD") | runtime, test only | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_bringup,openamrobot_upperbody_gazebo}/package.xml` | OK |
| openamr-upperbody-sw | diagnostic_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build and runtime, test only | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator}/package.xml` | OK |
| openamr-upperbody-sw | dwb_core | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | BSD-3-Clause | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | effort_controllers | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | geometry_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime, test only | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_gazebo,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | gripper_controllers | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator,openamrobot_upperbody_control}/package.xml` | OK |
| openamr-upperbody-sw | gz_ros2_control | ROS 2 Jazzy apt, not pinned (upstream 1.2.20) | Apache-2.0 | runtime, test only | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator,openamrobot_upperbody_description,openamrobot_upperbody_gazebo}/package.xml` | OK |
| openamr-upperbody-sw | hardware_interface | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build and runtime | `ros2/src/openamrobot_openarm_emulator/package.xml` | OK |
| openamr-upperbody-sw | iproute2 | Ubuntu 24.04 apt (rosdep key), not pinned | GPL-2.0-or-later (Ubuntu package, not fetched) | runtime | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator}/package.xml` | OK as a separate program (GPL), see the finding on unrecorded copyleft components |
| openamr-upperbody-sw | joint_state_broadcaster | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator,openamrobot_upperbody_control}/package.xml` | OK |
| openamr-upperbody-sw | joint_state_publisher | ROS 2 Jazzy apt, not pinned (upstream 2.4.3) | BSD (package.xml says "BSD") | runtime, test only | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_gazebo,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | joint_state_publisher_gui | ROS 2 Jazzy apt, not pinned (upstream 2.4.3) | BSD (needs python_qt_binding and PyQt5, GPL-3.0) | runtime | `ros2/src/openamrobot_upperbody_bringup/package.xml` | finding (Low): pulls PyQt5 (GPL-3.0) as a separate GUI program, not recorded |
| openamr-upperbody-sw | joint_trajectory_controller | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator,openamrobot_upperbody_control}/package.xml` | OK |
| openamr-upperbody-sw | launch | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_openarm_emulator,openamrobot_upperbody_bringup,openamrobot_upperbody_description,openamrobot_upperbody_gazebo,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | launch_ros | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_openarm_emulator,openamrobot_upperbody_bringup,openamrobot_upperbody_description,openamrobot_upperbody_gazebo,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | launch_testing | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_bringup,openamrobot_upperbody_gazebo,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | launch_testing_ament_cmake | ROS 2 Jazzy apt, not pinned | Apache-2.0 and BSD | test only | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator,openamrobot_upperbody_bringup,openamrobot_upperbody_gazebo,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | launch_testing_ros | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/src/{openamrobot_openarm_emulator,openamrobot_upperbody_bringup,openamrobot_upperbody_gazebo,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | liburdfdom-tools | Ubuntu 24.04 apt (rosdep key), not pinned | BSD-3-Clause (urdfdom package.xml says "BSD") | test only | `ros2/src/openamrobot_upperbody_description/package.xml` | OK |
| openamr-upperbody-sw | moveit_configs_utils | ROS 2 Jazzy apt, not pinned (upstream 2.12.4) | BSD-3-Clause | runtime | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | moveit_kinematics | ROS 2 Jazzy apt, not pinned (upstream 2.12.4) | BSD-3-Clause (KDL plugin links orocos_kdl, LGPL-2.1-or-later) | runtime | `ros2/src/openamrobot_upperbody_moveit/package.xml` | finding: KDL plugin links orocos_kdl (LGPL-2.1-or-later), not an approved exception |
| openamr-upperbody-sw | moveit_msgs | ROS 2 Jazzy apt, not pinned (upstream 2.7.2) | BSD (package.xml says "BSD") | runtime, test only | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | moveit_planners_ompl | ROS 2 Jazzy apt, not pinned (upstream 2.12.4) | BSD-3-Clause | runtime | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | moveit_py | ROS 2 Jazzy apt, not pinned (upstream 2.12.4) | BSD (package.xml says "BSD") | runtime | `ros2/src/openamrobot_upperbody_moveit/package.xml` | OK |
| openamr-upperbody-sw | moveit_ros_move_group | ROS 2 Jazzy apt, not pinned (upstream 2.12.4) | BSD-3-Clause | runtime | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | moveit_ros_visualization | ROS 2 Jazzy apt, not pinned (upstream 2.12.4) | BSD-3-Clause (RViz plugin, links Qt5, LGPL-3.0) | runtime | `ros2/src/openamrobot_upperbody_moveit/package.xml` | OK; Qt5 is LGPL-3.0, see the finding on unrecorded copyleft components |
| openamr-upperbody-sw | moveit_simple_controller_manager | ROS 2 Jazzy apt, not pinned (upstream 2.12.4) | BSD-3-Clause | runtime | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | nav2_amcl | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | LGPL-2.1-or-later | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | approved exception |
| openamr-upperbody-sw | nav2_behaviors | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | nav2_bt_navigator | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | nav2_collision_monitor | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | nav2_controller | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | nav2_lifecycle_manager | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | nav2_map_server | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 and BSD-3-Clause | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | nav2_msgs | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | nav2_planner | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | nav2_rotation_shim_controller | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | nav2_smac_planner | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | nav2_smoother | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | nav2_velocity_smoother | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | nav2_waypoint_follower | ROS 2 Jazzy apt, not pinned (upstream 1.3.14) | Apache-2.0 | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | nav_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime, test only | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_gazebo}/package.xml` | OK |
| openamr-upperbody-sw | openarm_can | bfd4e52194aefe38389fa6e670be3738136facb9 (tag 1.4.1) | Apache-2.0 | test only | `ros2/src/openamrobot_openarm_emulator/package.xml` | OK (Apache-2.0, external, pinned, not copied) |
| openamr-upperbody-sw | openarm_description | 14ff67b638ff1c738a1b9a6be8aaa5ce5ed2c831 | Apache-2.0 | runtime | `ros2/src/openamrobot_upperbody_description/package.xml` | OK (Apache-2.0, external, pinned, not copied) |
| openamr-upperbody-sw | openarm_hardware | openarm_ros2 4e837e1d0dae692ff67b560b69d8d281d7a8d4ed | Apache-2.0 | runtime | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator}/package.xml` | OK (Apache-2.0, external, pinned, not copied) |
| openamr-upperbody-sw | pluginlib | ROS 2 Jazzy apt, not pinned (upstream 5.4.6) | BSD (package.xml says "BSD") | build and runtime | `ros2/src/openamrobot_openarm_emulator/package.xml` | OK |
| openamr-upperbody-sw | position_controllers | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/openamrobot_openarm_emulator/package.xml` | OK |
| openamr-upperbody-sw | python3-jsonschema | Ubuntu 24.04 apt (rosdep key), not pinned | MIT (PyPI) | test only | `ros2/src/openamrobot_upperbody_description/package.xml` | OK |
| openamr-upperbody-sw | python3-numpy | Ubuntu 24.04 apt (rosdep key), not pinned | BSD-3-Clause and others, permissive (PyPI) | runtime, test only | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_description,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | python3-pytest | Ubuntu 24.04 apt (rosdep key), not pinned | MIT (PyPI) | test only | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_description,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | python3-yaml | Ubuntu 24.04 apt (rosdep key), not pinned | MIT (PyPI) | runtime, test only | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator,openamrobot_upperbody_control,openamrobot_upperbody_description,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | rclcpp | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build and runtime | `ros2/src/openamrobot_openarm_emulator/package.xml` | OK |
| openamr-upperbody-sw | rclcpp_lifecycle | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build and runtime | `ros2/src/openamrobot_openarm_emulator/package.xml` | OK |
| openamr-upperbody-sw | rclpy | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime, test only | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_bringup,openamrobot_upperbody_description,openamrobot_upperbody_gazebo,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | robot_state_publisher | ROS 2 Jazzy apt, not pinned (upstream 3.3.4) | BSD (links orocos_kdl, LGPL-2.1-or-later) | runtime | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator,openamrobot_upperbody_bringup,openamrobot_upperbody_description,openamrobot_upperbody_gazebo}/package.xml` | finding: links orocos_kdl (LGPL-2.1-or-later), not an approved exception |
| openamr-upperbody-sw | ros2_controllers | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/openamrobot_upperbody_control/package.xml` | OK |
| openamr-upperbody-sw | ros2run | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/src/openamrobot_upperbody_description/package.xml` | OK |
| openamr-upperbody-sw | ros_gz_bridge | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator,openamrobot_upperbody_gazebo}/package.xml` | OK |
| openamr-upperbody-sw | ros_gz_interfaces | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | ros_gz_sim | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator,openamrobot_upperbody_gazebo}/package.xml` | OK |
| openamr-upperbody-sw | rosbag2_py | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | rviz2 | ROS 2 Jazzy apt, not pinned (upstream 14.1.25) | BSD (links Qt5, LGPL-3.0) | runtime | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_bringup,openamrobot_upperbody_gazebo,openamrobot_upperbody_moveit}/package.xml` | OK; Qt5 is LGPL-3.0, see the finding on unrecorded copyleft components |
| openamr-upperbody-sw | sensor_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime, test only | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator,openamrobot_upperbody_bringup,openamrobot_upperbody_description,openamrobot_upperbody_gazebo,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | shape_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime, test only | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | std_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime, test only | `ros2/src/{openamrobot_build1_scene,openamrobot_upperbody_moveit}/package.xml` | OK |
| openamr-upperbody-sw | std_srvs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/src/openamrobot_upperbody_moveit/package.xml` | OK |
| openamr-upperbody-sw | tf2_msgs | ROS 2 Jazzy apt, not pinned | BSD (package.xml says "BSD") | test only | `ros2/src/openamrobot_upperbody_gazebo/package.xml` | OK |
| openamr-upperbody-sw | tf2_ros | ROS 2 Jazzy apt, not pinned | BSD (package.xml says "BSD") | runtime | `ros2/src/openamrobot_build1_scene/package.xml` | OK |
| openamr-upperbody-sw | tf2_ros_py | ROS 2 Jazzy apt, not pinned | BSD (package.xml says "BSD") | test only | `ros2/src/openamrobot_upperbody_description/package.xml` | OK |
| openamr-upperbody-sw | trajectory_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/src/{openamrobot_openarm_emulator,openamrobot_upperbody_bringup,openamrobot_upperbody_gazebo}/package.xml` | OK |
| openamr-upperbody-sw | xacro | ROS 2 Jazzy apt, not pinned (upstream 2.2.0) | BSD (package.xml says "BSD") | runtime | `ros2/src/{openamrobot_build1_scene,openamrobot_openarm_emulator,openamrobot_upperbody_bringup,openamrobot_upperbody_description,openamrobot_upperbody_gazebo}/package.xml` | OK |
| openamrobot-manipulation | ament_cmake | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build tool | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | ament_cmake_pytest | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | ament_cmake_python | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build tool | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | ament_cmake_ros | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | control_msgs | ROS 2 Jazzy apt, not pinned (upstream 5.11.0) | BSD-3-Clause | test only | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | controller_manager | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | controller_manager_msgs | ROS 2 Jazzy apt, not pinned | BSD (package.xml says "BSD") | test only | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | hardware_interface | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | joint_state_broadcaster | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | joint_trajectory_controller | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | launch | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | launch_ros | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | moveit_configs_utils | ROS 2 Jazzy apt, not pinned (upstream 2.12.4) | BSD-3-Clause | runtime | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | moveit_msgs | ROS 2 Jazzy apt, not pinned (upstream 2.7.2) | BSD (package.xml says "BSD") | test only | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | moveit_planners_ompl | ROS 2 Jazzy apt, not pinned (upstream 2.12.4) | BSD-3-Clause | runtime | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | moveit_ros_move_group | ROS 2 Jazzy apt, not pinned (upstream 2.12.4) | BSD-3-Clause | runtime | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | openarm_bimanual_moveit_config | openarm_ros2 4e837e1d0dae692ff67b560b69d8d281d7a8d4ed | Apache-2.0 | runtime | `integration/openarm_v2_fake_baseline/package.xml` | OK (Apache-2.0, external, pinned, not copied) |
| openamrobot-manipulation | openarm_bringup | openarm_ros2 4e837e1d0dae692ff67b560b69d8d281d7a8d4ed | Apache-2.0 | runtime | `integration/openarm_v2_fake_baseline/package.xml` | OK (Apache-2.0, external, pinned, not copied) |
| openamrobot-manipulation | openarm_description | 14ff67b638ff1c738a1b9a6be8aaa5ce5ed2c831 | Apache-2.0 | runtime | `integration/openarm_v2_fake_baseline/package.xml` | OK (Apache-2.0, external, pinned, not copied) |
| openamrobot-manipulation | rclpy | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | robot_state_publisher | ROS 2 Jazzy apt, not pinned (upstream 3.3.4) | BSD (links orocos_kdl, LGPL-2.1-or-later) | runtime | `integration/openarm_v2_fake_baseline/package.xml` | finding: links orocos_kdl (LGPL-2.1-or-later), not an approved exception |
| openamrobot-manipulation | ros2launch | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | sensor_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | trajectory_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-manipulation | xacro | ROS 2 Jazzy apt, not pinned (upstream 2.2.0) | BSD (package.xml says "BSD") | runtime | `integration/openarm_v2_fake_baseline/package.xml` | OK |
| openamrobot-interfaces | action_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build and runtime | `ros2/openamr_ui_msgs/package.xml` | OK |
| openamrobot-interfaces | ament_cmake | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build tool | `ros2/{openamr_nav_msgs,openamr_ui_msgs,install_consumer}/package.xml` | OK |
| openamrobot-interfaces | ament_lint_auto | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/{openamr_nav_msgs,openamr_ui_msgs}/package.xml` | OK |
| openamrobot-interfaces | ament_lint_common | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/{openamr_nav_msgs,openamr_ui_msgs}/package.xml` | OK |
| openamrobot-interfaces | builtin_interfaces | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build and runtime | `ros2/{openamr_nav_msgs,openamr_ui_msgs}/package.xml` | OK |
| openamrobot-interfaces | geometry_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build and runtime | `ros2/openamr_ui_msgs/package.xml` | OK |
| openamrobot-interfaces | rosidl_default_generators | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build tool | `ros2/{openamr_nav_msgs,openamr_ui_msgs}/package.xml` | OK |
| openamrobot-interfaces | rosidl_default_runtime | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/{openamr_nav_msgs,openamr_ui_msgs}/package.xml` | OK |
| openamrobot-interfaces | rosidl_typesupport_cpp | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build and runtime | `tests/install_consumer/package.xml` | OK |
| openamrobot-interfaces | std_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build and runtime | `ros2/openamr_nav_msgs/package.xml` | OK |
| openamrobot-release | ament_cmake | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build tool | `scripts/nav-install/nav_consumer/package.xml` | OK |
| openamrobot-release | rclcpp | ROS 2 Jazzy apt, not pinned | Apache-2.0 | build and runtime | `scripts/nav-install/nav_consumer/package.xml` | OK |
| openamrobot-embodied-ai | ament_flake8 | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/{openamrobot_ai_recorder,openamrobot_policy_runner}/package.xml` | OK |
| openamrobot-embodied-ai | ament_pep257 | ROS 2 Jazzy apt, not pinned | Apache-2.0 and MIT | test only | `ros2/{openamrobot_ai_recorder,openamrobot_policy_runner}/package.xml` | OK |
| openamrobot-embodied-ai | geometry_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/openamrobot_policy_runner/package.xml` | OK |
| openamrobot-embodied-ai | lifecycle_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/openamrobot_policy_runner/package.xml` | OK |
| openamrobot-embodied-ai | python3-pytest | Ubuntu 24.04 apt (rosdep key), not pinned | MIT (PyPI) | test only | `ros2/{openamrobot_ai_recorder,openamrobot_policy_runner}/package.xml` | OK |
| openamrobot-embodied-ai | rclpy | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/{openamrobot_ai_recorder,openamrobot_policy_runner}/package.xml` | OK |
| openamrobot-embodied-ai | rosidl_runtime_py | ROS 2 Jazzy apt, not pinned | Apache-2.0 | runtime | `ros2/openamrobot_policy_runner/package.xml` | OK |
| openamrobot-embodied-ai | std_msgs | ROS 2 Jazzy apt, not pinned | Apache-2.0 | test only | `ros2/openamrobot_policy_runner/package.xml` | OK |

##### 2c. Transitive dependencies

There is no lockfile in these repos, so a full transitive list cannot be produced from the files. The transitive closure is the ROS 2 Jazzy binary distribution. Licence families of what the direct dependencies pull, with every non-permissive or unusual entry named:

| Licence family | Examples | Count basis |
|---|---|---|
| Apache-2.0 | ROS 2 core, Nav2 (except nav2_amcl), ros2_control, Gazebo Harmonic, Fast DDS, micro-ROS, OpenCV, MuJoCo | the large majority |
| BSD-2-Clause, BSD-3-Clause | MoveIt 2, OMPL, FCL, tf2, rviz, xacro, urdfdom, Ceres, AprilTag library, sllidar SDK | many |
| MIT, zlib, Boost | BehaviorTree.CPP, apriltag_ros, camera_ros, spdlog, yaml-cpp, OGRE, Bullet | many |
| LGPL (named in full) | slam_toolbox (LGPL-2.1, approved), nav2_amcl (LGPL-2.1-or-later, approved), orocos_kdl (LGPL-2.1-or-later, through robot_state_publisher, kdl_parser, tf2_kdl, MoveIt KDL plugin: not approved), Qt5 (LGPL-3.0, through rviz2, MoveIt RViz plugin, Gazebo GUI: not approved), libcamera (LGPL-2.1-or-later: not approved), python-can (LGPL-3.0-only: not approved), SuiteSparse parts used by Ceres inside slam_toolbox (LGPL and GPL parts, inside the approved package), Open CASCADE (LGPL-2.1 with exception, developer tool only) | 8 |
| GPL as separate programs (named in full) | PyQt5 (GPL-3.0, through python_qt_binding for joint_state_publisher_gui), iproute2 (GPL-2.0), can-utils (GPL-2.0 or BSD-3-Clause), gdb, ffmpeg with libx264, yamllint (GPL-3.0-or-later), git, wget, gcc-arm-none-eabi (GPL-3.0 with runtime exception) | 9 |
| EPL | Eclipse Cyclone DDS (EPL-2.0 or EDL-1.0, dual; take it under EDL-1.0) | 1 |
| MPL-2.0 | Eigen (header only, unmodified) | 1 |
| Custom | usd-core TOST-1.0 (permissive), NVIDIA Isaac Sim container terms (proprietary, optional) | 2 |
| AGPL, CC BY-SA, NC, ND, research-only, unknown | none found | 0 |


### 5.2 Firmware, hardware, docs, UI and governance repositories

Verdict words: OK, approved exception, finding. "Declared" is where the dependency or copy is visible in the repo.

| repo | item | version or pin | licence | how used | where declared (path) | verdict |
|---|---|---|---|---|---|---|
| openamr-platform-fw | linorobot2_hardware firmware (firmware.ino, pid.cpp, pid.h, lino_base_config.h, platformio.ini) | branch jazzy, commit aaf9d59 | Apache-2.0 (verified at the pin) | modified copy (5 files), rest fetched in CI | `boards/teensy_4_0/linorobot2_overlay/`, `NOTICE.md`, `LICENSE-Apache-2.0` | OK: headers, change notices, licence text and NOTICE entry are present |
| openamr-platform-fw | PJRC Encoder library (encoder.h) | as vendored in linorobot2 at aaf9d59, v1.2 | MIT (header in file) | modified copy | `boards/teensy_4_0/linorobot2_overlay/lib/encoder/encoder.h`, `NOTICE.md` | OK |
| openamr-platform-fw | PlatformIO platform teensy | 5.1.0 | Apache-2.0 | build tool | `.../firmware/platformio.ini:17` | OK |
| openamr-platform-fw | Teensy core (framework arduino, cores/teensy4) | version shipped by teensy@5.1.0, not read | mostly MIT (PJRC); Stream.cpp, WString.cpp, IPAddress.cpp, WMath.cpp are LGPL-2.1 | runtime, statically linked | `.../firmware/platformio.ini:18` | finding: LGPL statically linked, not an approved exception |
| openamr-platform-fw | Teensy Wire library | bundled with the framework | LGPL-2.1 (Wire.h, Wire.cpp headers) | runtime, statically linked (IMU over I2C) | implicit through the IMU libraries | finding: same as above |
| openamr-platform-fw | Teensy SPI library | bundled with the framework | GPL-2.0 or LGPL-2.1, at the user's choice (header) | runtime, statically linked | `.../firmware/platformio.ini:35` | finding: same as above (LGPL-2.1 option) |
| openamr-platform-fw | Arm GNU toolchain for Teensy, newlib | shipped by teensy@5.1.0 | GPL-3.0 with GCC runtime exception; newlib BSD-style | build tool and C runtime | implicit | OK (runtime exception covers the binary) |
| openamr-platform-fw | micro_ros_platformio | commit cfee17f | Apache-2.0 | build dependency; builds the micro-ROS client library | `.../firmware/platformio.ini:23` | OK |
| openamr-platform-fw | micro-ROS client libraries (rcl, rclc, rmw_microxrcedds, Micro-XRCE-DDS-Client, micro-CDR, rcutils, rosidl, message packages), distro jazzy | resolved by micro_ros_platformio at build time | Apache-2.0, some BSD-3-Clause (not read package by package) | runtime, statically linked | implicit | OK, licence set not verified per package |
| openamr-platform-fw | mcauser/i2cdetect | 1.0.0 | MIT | runtime library | `.../firmware/platformio.ini:24` | OK |
| openamr-platform-fw | jrowberg I2Cdevlib (Core, ADXL345, AK8975, HMC5843, HMC5883L, ITG3200, MPU6050) | 1.0.0 or 1.0.1 | MIT (source headers; the repo has no LICENSE file) | runtime library | `.../firmware/platformio.ini:25-31` | OK |
| openamr-platform-fw | dthain/QMC5883L | commit a014ab6 | MIT | runtime library | `.../firmware/platformio.ini:32` | OK |
| openamr-platform-fw | wollewald/INA219_WE | commit c8a0d06 | MIT | runtime library | `.../firmware/platformio.ini:33` | OK |
| openamr-platform-fw | arcao/Syslog | commit e9c2eea | MIT | runtime library | `.../firmware/platformio.ini:34` | OK |
| openamr-platform-fw | Adafruit BusIO | 1.17.4 | MIT | runtime library | `.../firmware/platformio.ini:36` | OK |
| openamr-platform-fw | Adafruit PWM Servo Driver Library | 3.0.3 | BSD-3-Clause | runtime library | `.../firmware/platformio.ini:37` | OK |
| openamr-platform-fw | Upstream libraries in the linorobot2 base (imu: I2Cdev MPU9250 and AK8963 MIT, Seeed AK09918 MIT; QMI8658, syslog and encoder utility files, 9 in all, have no header) | commit aaf9d59 | Apache-2.0 base, MIT parts, 9 files with no header | fetched in CI, not committed | `.github/workflows/firmware-teensy-gate-a.yml` | OK (not in our tree); files without header noted |
| openamr-platform-fw | madhephaestus/ESP32Servo | unpinned | LGPL-2.1 (source header) | declared in 8 ESP32 environments that the project does not build | `.../firmware/platformio.ini:95` and 7 more | finding (Low): unused copyleft dependency in a project file |
| openamr-platform-fw | madhephaestus/ESP32Encoder | unpinned | BSD-style (licence.txt) | same, not built | `.../firmware/platformio.ini:96` and 7 more | OK |
| openamr-platform-fw | PlatformIO platform espressif32 and arduino-esp32 core | unpinned | Apache-2.0 platform; core LGPL-2.1 | same, not built | `.../firmware/platformio.ini:79` and 7 more | finding (Low): same |
| openamr-platform-fw | gbr1/rp2040-encoder-library | unpinned | LGPL-3.0 | declared in 2 Pico environments, not built | `.../firmware/platformio.ini:285,300` | finding (Low): same |
| openamr-platform-fw | maxgerhardt/platform-raspberrypi | unpinned git URL | Apache-2.0 | same, not built | `.../firmware/platformio.ini:277,292` | OK (unpinned) |
| openamr-platform-fw | STM32H7xx HAL driver | STM32Cube FW_H7 V1.13.0 (`OpenAMRobot.ioc:263`) | "Package_license" not committed; fallback BSD-3-Clause (`Drivers/STM32H7xx_HAL_Driver/LICENSE.txt`) | vendored copy (generated by CubeMX 6.18.1) | `boards/stm32/OpenAMRobot/Drivers/STM32H7xx_HAL_Driver/` | finding (Medium): not in NOTICE.md |
| openamr-platform-fw | CMSIS Device ST STM32H7xx | same package | fallback Apache-2.0 (`Drivers/CMSIS/Device/ST/STM32H7xx/LICENSE.txt`) | vendored copy | `boards/stm32/OpenAMRobot/Drivers/CMSIS/Device/` | finding (Medium): not in NOTICE.md |
| openamr-platform-fw | Arm CMSIS Core headers | CMSIS 5 as shipped in FW_H7 V1.13.0 | Apache-2.0 (SPDX in each file, `Drivers/CMSIS/LICENSE.txt`) | vendored copy | `boards/stm32/OpenAMRobot/Drivers/CMSIS/Include/` | OK, but not in NOTICE.md |
| openamr-platform-fw | ST BSP STM32H7xx_Nucleo (3 files) | same package | no LICENSE file committed (headers: "AS-IS" if none); upstream component is BSD-3-Clause | vendored copy | `boards/stm32/OpenAMRobot/Drivers/BSP/STM32H7xx_Nucleo/` | finding (Medium): licence file missing |
| openamr-platform-fw | CubeMX-generated application files (Core/Inc, Core/Src, startup, linker script, cmake) | CubeMX 6.18.1 | ST copyright header, "AS-IS"; linker script has BSD-3-Clause text; README calls them MIT | generated code, modified by the project | `boards/stm32/OpenAMRobot/Core/`, `README.md:174` | finding (Medium): relabelled MIT in the README |
| openamr-platform-fw | gcc-arm-none-eabi 13.2, binutils, newlib 4.4, cmake, ninja | pinned apt versions | GPL-3.0 with runtime exception, BSD-style, BSD-3-Clause, Apache-2.0 | CI build tools | `.github/workflows/firmware-stm32.yml:37` | OK (tools) |
| openamr-platform-fw | numpy | 2.2.6 | BSD-3-Clause | test and calibration tools | `.github/workflows/firmware-host-tests.yml:34` | OK |
| openamr-platform-fw | rclpy, std_msgs, geometry_msgs (calibration scripts) | ROS 2 distro | Apache-2.0 | runtime of the host tools | `tools/encoder-calibration/*.py` | OK |
| openamr-platform-fw | PlatformIO core | 6.1.19 | Apache-2.0 | CI build tool | `.github/workflows/firmware-teensy-gate-a.yml` | OK |
| openamr-platform-fw | Contributor Covenant text | 2.x | CC BY 4.0 | adapted copy with credit | `CODE_OF_CONDUCT.md:73` | OK |
| openamr-upperbody-fw | none | | | repo holds only README and governance files | | OK |
| openamr-upperbody-hw | none committed. OpenArm, DOLD, MISUMI, Stereolabs, TiMOTION parts are referenced by name | | OpenArm CAD upstream is CERN-OHL-S-2.0 | reference only; a table plans to take outlines "From supplier CAD" | `docs/mechanical/upper_body_option_B.md:92-100` | finding (Medium): reciprocal licence of the OpenArm CAD not recorded |
| openamr-platform-hw | Vendor datasheets and manuals (25 PDF) | see section 4 | vendor copyright, no licence | re-hosted copies | `datasheets/` | approved exception (intentionally public); sources missing for 4 folders |
| openamr-platform-hw | ZLTECH hub motor CAD (2 STEP, 1 SLDASM, 2 DWG, 1 zip) | V3.0, B2 V1.01, V1.0 | none stated | supplier CAD, copied | `datasheets/ZLTech/wheel_ZLLG80ASM250/` | finding (Medium): no permission on record |
| openamr-platform-hw | Supplier 3D models inside the assemblies (Orbbec, Benewake, MaxBotix, ZLTECH driver, compute carrier board, mikroBUS board, Samtec, Molex, JST, Blickle, Rexnord, EMAS, ZD, RPLIDAR, sensor and camera modules) | unknown | unknown, source not stated | embedded copies | `mechanical/cad/Full_assembly_STEP/`, `mechanical/cad/SW17_3D_model/`, `mechanical/cad/production_files/MMP.03.00.00.000 Wheel assembly.STEP` | finding (Medium): unknown terms under a CERN-OHL-P-2.0 label |
| openamr-platform-hw | Vendor wiring diagrams (ZD driver) | unknown | vendor copyright | copied images | `datasheets/ZDmotor/Driver_ZD_article.jpg`, `electrical/motor_control/diagrams/zbld-driver-setup-reference.jpg` | finding (part of the NOTICE finding): no source line |
| openamr-platform-hw | Marketing renders and ecosystem picture (7 PNG) | none | none stated; third-party logos inside | images | `mechanical/renderings/OpenAMR_*.png`, `Open_AMR_.png`, `OpenAMRobot_AI_ecosystem.png` | finding (Medium): no stated source |
| openamr-platform-hw | Contributor Covenant text | 2.x | CC BY 4.0 | adapted copy with credit | `CODE_OF_CONDUCT.md:73` | OK |
| openamr-platform-hw | Python standard library only (CI checker) | | PSF | CI | `.github/workflows/hardware-checks.yml` | OK |
| openamrobot-docs | mkdocs-material | 9.6.20 | MIT | build tool and site theme (its assets go into the built site) | `requirements.txt:1` | OK |
| openamrobot-docs | mkdocs (pulled by the theme) | not pinned here | BSD-2-Clause | build tool | implicit | OK |
| openamrobot-docs | mkdocs-exclude | 1.0.2 | Apache-2.0 | build tool | `requirements.txt:2` | OK |
| openamrobot-docs | mkdocs-redirects | 1.2.2 | MIT | build tool | `requirements.txt:3` | OK |
| openamrobot-docs | Pillow | 11.0.0 | MIT-CMU (HPND) | build tool (social cards) | `requirements.txt:4` | OK |
| openamrobot-docs | CairoSVG | 2.7.1 | LGPL-3.0-or-later | build tool (social cards), not distributed | `requirements.txt:5` | OK as a CI tool under the third-party policy; named here because it is copyleft |
| openamrobot-docs | Font Awesome and Material icons, Mermaid (shipped by mkdocs-material) | theme version | CC BY 4.0, OFL-1.1, MIT; Apache-2.0; MIT | in the built site, not committed | `mkdocs.yml` (icons, mermaid fence) | OK |
| openamrobot-docs | three.js r160 core bundle with OrbitControls, RoundedBoxGeometry, RoomEnvironment | npm three 0.160.0, esbuild 0.28.2 | MIT (banner kept) | vendored minified bundle | `docs/assets/roadmap/model/three-r160.min.js` | OK; not in NOTICE.md |
| openamrobot-docs | three.js r160 addons bundle | same | MIT (banner kept) | vendored minified bundle | `docs/assets/roadmap/model/three-r160-store.min.js` | OK; not in NOTICE.md |
| openamrobot-docs | Barlow, Barlow Semi Condensed, IBM Plex Mono (base64 woff2 in 7 HTML pages) | @fontsource 5.0.13 | OFL-1.1 | embedded fonts | `docs/assets/roadmap/*.html`, `docs/assets/simulation/openamrobot2-dark-store-sim.html` | OK: credit line with the licence is in the page footers |
| openamrobot-docs | Barlow, Barlow Condensed from Google Fonts | live request | OFL-1.1 | fetched at page load | `docs/assets/hardware/openamrobot2-general-arrangement.html:5-6` | finding (Low): third-party request, no credit |
| openamrobot-docs | OpenArm 2.0 meshes and kinematics (enactic/openarm_description) | commit 14ff67b | Apache-2.0, Copyright Enactic, Inc. | modified copy (re-encoded meshes), 3 places; expanded URDF, 2 files | `docs/assets/roadmap/model/openarm.js`, `tools/dark-store-sim/src/openarm_data.js`, `docs/assets/simulation/openamrobot2-dark-store-sim.html`, `docs/assets/roadmap/model/combined_robot*.urdf` | finding (High): licence text, holder and change notice missing |
| openamrobot-docs | Base GLB (project chassis CAD, supplier parts as boxes) | built by platform-sw `tools/cad/step_to_description_meshes.py` and `evidence/2026-12-07-roadmap-refresh/cad_import/build_glb.py` | project CAD, CERN-OHL-P-2.0 by the licence map | generated asset | `docs/assets/roadmap/model/base_glb.js` | OK ("Supplier geometry from the CAD was not published", evidence README) |
| openamrobot-docs | Upper-body meshes from the full-robot CAD | CAD of 6 Dec 2026 | project CAD ("own designed parts only ... no supplier geometry") | generated asset | `docs/assets/roadmap/model/upper_cad.json` | OK |
| openamrobot-docs | Design-intent STEP and STL (15 parts) and layout STEP | generated 8 and 9 Nov 2026, Open CASCADE 7.9 | project generated (CadQuery scripts, MIT headers) | generated CAD | `docs/assets/roadmap/model/design_intent/`, `.../export/openamrobot2_layout.step` | OK (arms are boxes in the layout STEP, no OpenArm geometry) |
| openamrobot-docs | MuJoCo clips (3 MP4, 1 GIF, 1 PNG) | rendered from the rc.1 twin | project render; shows OpenArm meshes (Apache-2.0) | generated media | `docs/assets/digital-twin/mujoco/` | OK: credit with licence and holder in `NOTES.md:6` and `in-motion.md:62` |
| openamrobot-docs | Roadmap videos and stills (3 MP4 without audio, 31 JPG and PNG) | rendered Nov and Dec 2026 | project render; shows OpenArm meshes | generated media | `docs/assets/roadmap/media/` | part of the OpenArm finding (no credit) |
| openamrobot-docs | CadQuery (with OCP), numpy, scipy, PyYAML | numpy 2.1.3 and pyyaml 6.0.2 pinned in CI, others not declared | Apache-2.0 (OCCT LGPL-2.1 with exception), BSD-3-Clause, MIT | offline build tools for the roadmap model | `scripts/roadmap_model/*.py`, `.github/workflows/docs.yml:49` | OK (tools); cadquery and scipy are not in any requirements file |
| openamrobot-docs | dark-store-sim npm tooling: three 0.160.0 (MIT), esbuild 0.20.2 (MIT), playwright-core 1.47.2 (Apache-2.0), @fontsource barlow, barlow-semi-condensed, ibm-plex-mono 5.0.13 (OFL-1.1) | lockfile | as listed | build dependencies; three.js and fonts end in the built page | `tools/dark-store-sim/package.json`, `package-lock.json` | OK |
| openamrobot-docs | lychee-action, actions/* | v2, v3 to v5 (tags, not SHAs in docs.yml) | MIT or Apache-2.0 | CI | `.github/workflows/docs.yml` | OK (licence); unpinned tags are another area |
| openamrobot-ui | react, react-dom | 18.2.0 | MIT | runtime | `web/package.json` | OK |
| openamrobot-ui | @reduxjs/toolkit 1.9.6, redux 4.2.1, react-redux 8.1.3 | lockfile | MIT | runtime | `web/package.json` | OK |
| openamrobot-ui | react-router-dom | 6.30.3 | MIT | runtime | `web/package.json` | OK |
| openamrobot-ui | blockly | 12.5.1 | Apache-2.0 | runtime, bundled | `web/package.json` | OK |
| openamrobot-ui | three | 0.157.0 | MIT | runtime, bundled | `web/package.json` | OK |
| openamrobot-ui | urdf-loader | 0.13.1 | Apache-2.0 | runtime, bundled | `web/package.json` | OK |
| openamrobot-ui | web-vitals | 2.1.4 | Apache-2.0 | runtime | `web/package.json` | OK |
| openamrobot-ui | moment 2.29.4, compose-function 3.0.3, react-circular-progressbar 2.1.0, react-joystick-component 6.2.1, react-toastify 9.1.3 | lockfile | MIT | runtime | `web/package.json` | OK |
| openamrobot-ui | react-scripts | 5.0.1 | MIT | build tool | `web/package.json` | OK |
| openamrobot-ui | @testing-library/jest-dom 5.17.0, react 13.4.0, user-event 13.5.0 | lockfile | MIT | test only (listed under dependencies) | `web/package.json` | OK |
| openamrobot-ui | dev: @playwright/test 1.63.0 (Apache-2.0), eslint 8.57.1, eslint-config-prettier 9.0.0, eslint-plugin-prettier 5.0.0, eslint-plugin-react 7.37.5, eslint-plugin-react-hooks 4.6.2, prettier 3.0.3, prettier-plugin-tailwindcss 0.5.4, @babel/plugin-proposal-private-property-in-object 7.21.11 (MIT) | lockfile | as listed | build and test only | `web/package.json` | OK |
| openamrobot-ui | roslibjs | 1.3.0 | BSD-3-Clause; bundles cbor-js (MIT) and EventEmitter2 (MIT) | vendored copy, served as a static file | `web/public/ros/roslib.js`, `README.md:398` | OK: notice reproduced in the README |
| openamrobot-ui | ros2djs | 0.9.0 | BSD-3-Clause | vendored copy | `web/public/ros/ros2d.js` | OK |
| openamrobot-ui | nav2djs | 0.3.0 (nav2d-old.js); nav2d.js is a rewritten version | BSD-3-Clause | vendored copy and modified copy | `web/public/ros/nav2d-old.js`, `nav2d.js` | OK |
| openamrobot-ui | EaselJS | 0.7.1 | MIT (header in file) | vendored copy | `web/public/ros/easeljs.js` | OK |
| openamrobot-ui | EventEmitter2 | 6.4.9 (jsDelivr minified) | MIT (header in file) | vendored copy | `web/public/ros/eventemitter2.min.js` | OK |
| openamrobot-ui | Roboto Mono (14 TTF) | Version 3.000 | Apache-2.0 (name table), Copyright 2015 The Roboto Mono Project Authors | vendored fonts | `web/src/assets/fonts/` | finding (Low): not listed, no licence text |
| openamrobot-ui | Icons (11 SVG) | none | not stated | vendored images | `web/src/assets/icons/` | finding (Low): no source stated |
| openamrobot-ui | Photo and placeholders (camera.png, map.png, round.png) | none | not stated | unused assets | `web/src/assets/temp/` | finding (Medium): photo of unknown source |
| openamrobot-ui | ament test templates (3 files) | ROS 2 template | Apache-2.0, Copyright 2017 Open Source Robotics Foundation | copied template | `ros2/src/openamr_ui_package/test/test_copyright.py`, `test_flake8.py`, `test_pep257.py` | OK (header kept); not listed |
| openamrobot-ui | Docker base image `ros:${ROS_DISTRO}-ros-base` | jazzy, tag not pinned by digest | Ubuntu and ROS 2 packages (Apache-2.0, BSD and distribution licences) | container base | `Dockerfile:2` | OK |
| openamrobot-ui | apt: nodejs, npm, python3-colcon-common-extensions, python3-flask (BSD-3-Clause), python3-serial (BSD-3-Clause), python3-yaml (MIT) | distribution versions | as listed | container installs, backend runtime | `Dockerfile:10-27`, `ros2/src/openamr_ui_package/package.xml` | OK |
| openamrobot-ui | ROS packages: rosbridge_server, rosapi, web_video_server, xacro (BSD-3-Clause); nav2_msgs, nav2_simple_commander, rclpy, ament_index_python, ros2launch (Apache-2.0); std_msgs, geometry_msgs, nav_msgs, action_msgs | jazzy | as listed | separate runtime packages | `ros2/src/openamr_ui_package/package.xml:11-36` | OK |
| openamrobot-ui | openamrobot_description (own, platform-sw) | commit 174731c | project | fetched at image build | `Dockerfile:34-35` | OK |
| openamrobot-ui | ffmpeg, espeak-ng (asset video scripts), DejaVu Sans (burned-in captions) | system packages | GPL or LGPL tools; DejaVu licence (permissive) | offline tools; output is not a derivative of the tools | `scripts/create_asset_video.sh:7-8`, `scripts/create_narrated_video.sh` | OK |
| .github | PyYAML 6.0.2, jsonschema, shellcheck (GPL-3.0 tool), ros:jazzy-ros-base image, ros-jazzy-rmw-cyclonedds-cpp (EPL-2.0 or EDL-1.0), setup-ros, harden-runner, claude-code-action, actions/* | pinned SHAs | MIT, MIT, GPL-3.0 (lint tool), Apache-2.0, Apache-2.0, MIT | CI tools only | `.github/workflows/*.yml` | OK (tools) |
| .github | NVIDIA Inception badge image | none | third-party trademark | image on the org profile | `profile/nvidia-inception.jpg`, `profile/README.md:19` | finding (Low): no permission note; not an approved partner |
| .github | Contributor Covenant text | | CC BY 4.0 | adapted copy | `CODE_OF_CONDUCT.md` | OK |
| audits | python-can (LGPL-3.0-only), pytest (MIT), PyYAML (MIT), numpy and scipy (BSD-3-Clause), xacro (BSD-3-Clause), trimesh (MIT), can-utils (GPL-2.0 or BSD-3-Clause), gcc-arm-none-eabi, cmake, ninja | unpinned in `night-shift-run.yml:108-109`, PyYAML 6.0.2 pinned | as listed | CI test tools in a private repo, nothing distributed | `.github/workflows/night-shift-run.yml` | OK (tools); python-can and can-utils named because copyleft |
| audits | OpenArm parameter table (values read from upstream at stated commits) | openarm_description 14ff67b, openarm e15e09e | facts with source pins | derived notes | `digital-twin/openarm/openarm_parameters.csv` | OK |
| audits | Copies of internal documents (2 DOCX, 1 XLSX, text extracts) | | project internal | inputs for agent runs | `night-shift/inputs/` | OK for area C (private repo); content is another area |

##### npm transitive dependencies

`openamrobot-ui/web/package-lock.json` (lockfile v3, 1,644 packages, 28 direct). Licence field histogram:

| licence | packages |
|---|---|
| MIT | 1,382 |
| ISC | 71 |
| BSD-2-Clause | 44 |
| CC0-1.0 | 43 |
| BSD-3-Clause | 42 |
| Apache-2.0 | 41 |
| MIT OR CC0-1.0 | 4 |
| no licence field in the lockfile | 4 |
| Unlicense | 3 |
| Python-2.0 | 2 |
| 0BSD | 2 |
| MIT-0 | 1 |
| MPL-2.0 | 1 |
| CC-BY-4.0 | 1 |
| Apache-2.0 OR MPL-1.1 | 1 |
| AFL-2.1 OR BSD-3-Clause | 1 |
| BSD-3-Clause OR GPL-2.0 | 1 |

Every non-permissive, dual or unknown entry, by name:

| package | version | licence | role | verdict |
|---|---|---|---|---|
| axe-core | 4.11.1 | MPL-2.0 | lint only (through eslint-plugin-jsx-a11y of react-scripts), unmodified, not in the bundle | OK |
| caniuse-lite | 1.0.30001766 | CC-BY-4.0 | browser data for the build tools | OK |
| node-forge | 1.3.3 | BSD-3-Clause OR GPL-2.0 | dev server only; BSD-3-Clause option applies | OK |
| harmony-reflect | 1.6.2 | Apache-2.0 OR MPL-1.1 | test tooling; Apache-2.0 option applies | OK |
| json-schema | 0.4.0 | AFL-2.1 OR BSD-3-Clause | build tooling; BSD-3-Clause option applies | OK |
| type-fest (4 copies) | 0.16.0 to 0.21.3 | MIT OR CC0-1.0 | build tooling | OK |
| exit | 0.1.2 | no field in lockfile; MIT in the npm registry | test tooling | OK |
| esprima (under jsonpath) | 1.2.2 | no field; BSD in the registry | build tooling | OK |
| jsesc (under regjsparser) | 0.5.0 | no field; MIT in the registry | build tooling | OK |
| prelude-ls (under static-eval) | 1.1.2 | no field; MIT in the registry | build tooling | OK |

No GPL-only, LGPL, AGPL, NC or ND entry in the UI lockfile.

`openamrobot-docs/tools/dark-store-sim/package-lock.json` (29 packages): MIT 25, OFL-1.1 3 (the three @fontsource packages), Apache-2.0 1 (playwright-core). No other licence.


### 5.3 OpenArm compliance

Upstream licences, read at the pinned commits on 12 Dec 2026 from raw.githubusercontent.com:

| Upstream repository | Commit read | Licence found | NOTICE file upstream |
|---|---|---|---|
| enactic/openarm_description | 14ff67b638ff1c738a1b9a6be8aaa5ce5ed2c831 | Apache-2.0 (`LICENSE.txt`, `package.xml`, README "Copyright 2025 Enactic, Inc.") | none (404) |
| enactic/openarm_ros2 | 4e837e1d0dae692ff67b560b69d8d281d7a8d4ed | Apache-2.0 (`LICENSE`; package.xml of openarm, openarm_bringup, openarm_hardware, openarm_bimanual_moveit_config) | none |
| enactic/openarm_can | bfd4e52194aefe38389fa6e670be3738136facb9 | Apache-2.0 (`LICENSE.txt`, `package.xml`) | none |
| enactic/openarm_mujoco | 1daab06716b779376dbe7f01fb0548f8b539bb35 | Apache-2.0 (`LICENSE`) | none |
| enactic/openarm (docs, website) | e15e09e056098348d6f437389bbf48179caa82b6 | Apache-2.0 (`LICENSE`) | none |
| enactic/openarm_hardware (CAD, STL, BOM) | main on 12 Dec 2026 | CERN-OHL-S-2.0, strongly reciprocal (`LICENSE.txt`, README) | not checked |
| enactic/openarm_dataset | not fetched | Apache-2.0 per the OpenArm README table | not checked |

No CC BY-NC-SA or other non-commercial licence was found on any OpenArm repository that these 8 repos use. The only reciprocal one is the hardware CAD repository, which none of these 8 repos uses.

| Repo | OpenArm item | How it is used | Modified? | Complies? | Attribution |
|---|---|---|---|---|---|
| openamr-upperbody-sw | openarm_description: xacro, URDF utilities, meshes, joint and preset YAML | external checkout at the pin, read through `$(find openarm_description)` in `combined_robot.xacro` lines 202 to 209 and `ros2_control.xacro` lines 30 to 64 | no; nothing copied (zero mesh files in the repo, `meshes/.gitkeep` only) | yes | README lines 46 to 58 and 120, `upstream_pins.yaml` |
| openamr-upperbody-sw | `openarm_preset_left.yaml`, `openarm_preset_right.yaml` | copied into the repo | yes, 2 keys each, stated in the header | yes: Apache header kept, change notice, licence text in `LICENSES/Apache-2.0.txt` | NOTICE.md lines 17, 18 |
| openamr-upperbody-sw | `arm_controllers.yaml`, `kinematics.yaml`, `pilz_cartesian_limits.yaml`, section 1 of `openamrobot.srdf` | copied from openarm_ros2 | yes (controllers, SRDF); values unchanged (kinematics, pilz) | yes, same as above; I compared kinematics and pilz with upstream: 100 percent of lines equal | NOTICE.md lines 19 to 22 |
| openamr-upperbody-sw | `moveit_controllers.yaml` | written for own controller names, 78 percent of lines equal to upstream | n/a | unclear: labelled MIT, not in NOTICE | none (Low finding) |
| openamr-upperbody-sw | openarm_hardware driver (openarm_ros2) and openarm_can | external, built from the pinned checkouts; real driver runs unmodified against the emulator | no | yes | `sil_pins.yaml`, emulator README |
| openamr-upperbody-sw | `openamrobot_openarm_emulator` (C++ emulator of the Damiao motors) | own code, MIT; header of `codec.hpp` says it was "Written independently of that library on purpose" and a test compares it bit for bit with openarm_can | n/a | yes (no upstream source in it; I saw no upstream header or copied block) | n/a |
| openamr-upperbody-sw | openarm_mujoco: 16 finger collision STL | copied at build time into `build/` (git-ignored), sha256 checked | no | yes | NOTICE.md lines 26 to 28 |
| openamr-upperbody-sw | openarm_description meshes inside the generated MuJoCo and Isaac models | DAE converted to OBJ, mirrored meshes rewritten, at build time only | yes (format and mirroring) | yes while the model is not published; NOTICE does not yet cover these conversions | partial (Low finding) |
| openamr-upperbody-sw | openarm_mujoco solver and mimic values | "copied as numbers" into own YAML (`docs/simulators.md` line 383) | n/a | yes (values with source recorded per quantity in `sim_dynamics/openarm_v2.yaml`) | in the YAML |
| openamrobot-manipulation | openarm_ros2 and openarm_description | vcstool clone into a temporary workspace at the pins | no | yes | README lines 28 to 31, `.repos` header, launch file docstrings |
| openamrobot-manifest | openarm_description, openarm_ros2, openarm_can | pinned in the Digital Twin profile | no | yes | licence not written in the manifest (Low finding) |
| openamrobot-release | OpenArm pins of rc.1 | listed with "Apache-2.0" in `RELEASE_NOTES.md` lines 63 to 65; the archive does not contain OpenArm source | no | yes | `RELEASE_NOTES.md` line 169 |
| openamrobot-interfaces | OpenArm named as a development profile in the C9 dataset contract; openarm_dataset and openarm_description linked | reference only | no | yes | doc line 160 |
| openamr-platform-sw, openamrobot-comm, openamrobot-embodied-ai | none (platform-sw has the word once in `roadmap_mass_export.yaml`) | | | n/a | |

Conclusion: in these 8 repos OpenArm is integrated as is, as a pinned external dependency, and the six derived configuration files meet Apache-2.0 sections 4(a) to 4(c). No Blocker candidate. Note: OpenArm CAD (enactic/openarm_hardware) is CERN-OHL-S-2.0, so any copy or modified copy of OpenArm CAD, STEP or STL in the hardware repos could not be offered under CERN-OHL-P-2.0.


Upstream licences, read from the LICENSE files on 12 Dec 2026:

| upstream repo | licence | evidence |
|---|---|---|
| enactic/openarm (umbrella, docs) | Apache-2.0 | `LICENSE`; its README lists the licence of each repo |
| enactic/openarm_description (URDF, meshes) | Apache-2.0, "Copyright 2025 Enactic, Inc." | `LICENSE.txt` at HEAD and at pin 14ff67b; no NOTICE file at the pin |
| enactic/openarm_hardware (CAD, STL, BOM) | CERN-OHL-S-2.0 (strongly reciprocal) | `LICENSE.txt`, README "License" section |
| enactic/openarm_ros2, openarm_can, openarm_mujoco, openarm_isaac_lab, openarm_teleop | Apache-2.0 | LICENSE files |

Use in the eight repos:

| repo and path | what it is | referenced, copied or modified | upstream and licence | attribution given | complies? |
|---|---|---|---|---|---|
| openamrobot-docs `docs/assets/roadmap/model/openarm.js` (1.4 MB) | arm and gripper visual meshes plus kinematics, quantised and base64 encoded | modified copy (format conversion of the DAE meshes) | openarm_description 14ff67b, Apache-2.0 | project and repo named ("upstream openarm_description URDF (upstream licence)"); licence name, copyright holder, licence text and change notice missing | No (Apache-2.0 section 4 a and b). Finding, High |
| openamrobot-docs `tools/dark-store-sim/src/openarm_data.js` (1.4 MB) | same data | modified copy | same | README line 56: "derived from the official OpenArm 2.0 description and remains under its upstream licence"; licence not named | No, same finding |
| openamrobot-docs `docs/assets/simulation/openamrobot2-dark-store-sim.html` | same data inlined in the built page | modified copy | same | page text names openarm_description; no licence or holder | No, same finding |
| openamrobot-docs `docs/assets/roadmap/model/combined_robot.urdf`, `combined_robot_bp050.urdf` | xacro output that contains the upstream arm links and joints (195 openarm lines each) | copy inside a generated file | same | file header says `SPDX-License-Identifier: MIT` only | No: relabelled MIT. Same finding |
| openamrobot-docs `docs/assets/roadmap/media/` (videos, stills, store pictures) | renders that show the arms | derived pictures | same | none in `stills/README.md` or on the pictures | Weak; same finding |
| openamrobot-docs `docs/assets/digital-twin/mujoco/` | MuJoCo clips with the arms | derived pictures | same | `NOTES.md:6-7` and `in-motion.md:62`: repo, "Apache-2.0, Copyright Enactic, Inc." | Yes |
| openamrobot-docs `docs/reference/openamrobot-2/digital-twin/rc1/release.md:62-64,134-137`, `installation.md:110-112` | text | referenced with pinned commits, "upstream, Apache-2.0", "used unmodified" | description, ros2, can | yes | Yes |
| openamrobot-docs `docs/assets/roadmap/model/export/openamrobot2_layout.step` | layout STEP | arms are one box per link, no OpenArm geometry (`export_layout.py:51-60`) | none | not needed | Yes |
| openamrobot-docs the roadmap check script and the BOM text filter | checker and text filter | the roadmap build removes or rejects the upstream company name | | blocks attribution on the roadmap pages | Part of the finding |
| openamr-upperbody-hw `README.md:13,16,24`, `docs/mechanical/upper_body_option_B.md:21,31,88,96,99` | text | referenced; "OpenArm J1_A plate outline ... From supplier CAD, pending" | openarm_hardware, CERN-OHL-S-2.0 | named; licence not recorded | No copy today. Finding, Medium (risk: reciprocal licence) |
| openamr-upperbody-fw `README.md:19,27` | text | referenced | | named | Yes |
| openamr-platform-hw | full assembly STEP of 15 Oct 2026 and SolidWorks zip | no OpenArm product name in the 1,599 product entries | | | Yes (nothing copied) |
| openamr-platform-hw `mechanical/renderings/OpenAMR_*.png`, `Open_AMR_.png`, `OpenAMRobot_AI_ecosystem.png`; openamrobot-docs `docs/assets/openamrobot-logo.jpg` | marketing pictures of a dual-arm robot; arms resemble OpenArm | origin unknown | unknown | none | Not decidable; part of the "no stated source" finding |
| audits `digital-twin/openarm/` | parameter table and interface notes | values quoted with upstream commit per row | description, ros2, can, openarm docs | yes, per row | Yes |

No OpenArm CAD (STEP, STL from openarm_hardware) is committed in any of the eight repos. No GLB or mesh was built from the OpenArm CAD: the docs meshes come from the Apache-2.0 description package. The docs evidence states that the full-robot CAD of 6 Dec 2026 (which has OpenArm occurrences) "is not in this repository".


### 5.4 Vendor datasheets (intentionally public, listed, not flagged)

32 files, 86.1 MB, all in `openamr-platform-hw/datasheets/`. Six of them are supplier CAD, not datasheets, and are covered by a finding. TI ISO1212 and TPL7407L are link-only (readme states that TI terms forbid re-hosting). The ST reference manual RM0468 is link-only.

| repo | path | vendor | type | size | source stated in folder readme |
|---|---|---|---|---|---|
| openamr-platform-hw | `datasheets/Benewake/TF-Luna/Datasheet/en.pdf` | Benewake | PDF | 0.16 MB | yes (URL, revision, SHA-256) |
| openamr-platform-hw | `datasheets/Benewake/TF-Luna/User-Manual/en.pdf` | Benewake | PDF | 0.73 MB | yes (URL, revision, SHA-256) |
| openamr-platform-hw | `datasheets/MaxBotix/MB7060/11838.pdf` | MaxBotix | PDF | 8.32 MB | yes (URL, SHA-256) |
| openamr-platform-hw | `datasheets/MikroE/6DOF_IMU_14_Click/6dof-imu-14-click-schematic-v100.pdf` | MikroE | PDF | 0.67 MB | yes (URL, SHA-256) |
| openamr-platform-hw | `datasheets/STMicroelectronics/STM32H723ZG/es0491-stm32h72xx73xx-device-errata-stmicroelectronics.pdf` | STMicroelectronics | PDF | 1.95 MB | yes (URL, revision, SHA-256) |
| openamr-platform-hw | `datasheets/STMicroelectronics/STM32H723ZG/mb1364-h723zg-e01_schematic.pdf` | STMicroelectronics | PDF | 2.47 MB | yes (URL, revision, SHA-256) |
| openamr-platform-hw | `datasheets/STMicroelectronics/STM32H723ZG/stm32h723zg.pdf` | STMicroelectronics | PDF | 3.05 MB | yes (URL, revision, SHA-256) |
| openamr-platform-hw | `datasheets/STMicroelectronics/STM32H723ZG/um2407-stm32h7-nucleo144-board-stmicroelectronics.pdf` | STMicroelectronics | PDF | 3.61 MB | yes (URL, revision, SHA-256) |
| openamr-platform-hw | `datasheets/TDK/ICM-42688-P/DS-000347-ICM-42688-P-v1.9.pdf` | TDK | PDF | 1.34 MB | yes (URL, SHA-256) |
| openamr-platform-hw | `datasheets/TZBot/battery_BMS/1-24V20Ah L220W200H100 Battery Specification2024-5-7.pdf` | TZBot | PDF | 0.61 MB | no (readme empty) |
| openamr-platform-hw | `datasheets/TZBot/battery_BMS/BMS serial communication protocol-A5.pdf` | TZBot | PDF | 0.40 MB | no (readme empty) |
| openamr-platform-hw | `datasheets/ZDmotor/Brushless ZD motors_60_200W.pdf` | ZDmotor | PDF | 8.88 MB | no (readme has only the vendor address) |
| openamr-platform-hw | `datasheets/ZDmotor/Driver_ZD_article.jpg` | ZDmotor | image (wiring diagram) | 0.37 MB | no (readme has only the vendor address) |
| openamr-platform-hw | `datasheets/ZDmotor/ZBLD.C20-485 MODBUS(RTU)-English.pdf` | ZDmotor | PDF | 0.18 MB | no (readme has only the vendor address) |
| openamr-platform-hw | `datasheets/ZLTech/ZLTECH-Hub-Motor-List.pdf` | ZLTech | PDF | 2.12 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/drivers/ZLAC8015D_Manuals/ZLAC8015D CANopen Communication Quick Start Guide  Version 1.01-20240325.pdf` | ZLTech | PDF | 0.53 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/drivers/ZLAC8015D_Manuals/ZLAC8015D CANopen Communication Routine Version 1.08-20240325.pdf` | ZLTech | PDF | 0.61 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/drivers/ZLAC8015D_Manuals/ZLAC8015D Manual Version 1.03-20240325.pdf` | ZLTech | PDF | 0.95 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/drivers/ZLAC8015D_Manuals/ZLAC8015D PC Software Instruction  Version 1.00-20240325.pdf` | ZLTech | PDF | 3.39 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/drivers/ZLAC8015D_Manuals/ZLAC8015D RS485 Communication Quick Start Guide  Version 1.01-20240325.pdf` | ZLTech | PDF | 0.38 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/drivers/ZLAC8015D_Manuals/ZLAC8015D RS485 Communication Version 1.07-20240325.pdf` | ZLTech | PDF | 0.29 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/drivers/ZLAC8030L_Manuals/ZLAC8030L CANopen COMMUNICATION Version 1.02.pdf` | ZLTech | PDF | 0.65 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/drivers/ZLAC8030L_Manuals/ZLAC8030L MANUAL Version 1.00.pdf` | ZLTech | PDF | 0.54 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/drivers/ZLAC8030L_Manuals/ZLAC8030L RS485 COMMUNICATION Version 1.01.pdf` | ZLTech | PDF | 0.26 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/wheel_ZLLG80ASM250/ZLLG80ASM250-L V1.0.zip` | ZLTech | CAD archive (STEP, DWG, PDF) | 5.22 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/wheel_ZLLG80ASM250/ZLLG80ASM250-L V3.0single-shaft.SLDASM` | ZLTech | CAD (SolidWorks) | 3.77 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/wheel_ZLLG80ASM250/ZLLG80ASM250-L V3.0single-shaft.STEP` | ZLTech | CAD (STEP) | 6.07 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/wheel_ZLLG80ASM250/ZLLG80ASM250-L V3.0single-shaft.dwg` | ZLTech | CAD (DWG) | 11.12 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/wheel_ZLLG80ASM250/ZLLG80ASM250-L V3.0single-shaft.pdf` | ZLTech | PDF | 0.54 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/wheel_ZLLG80ASM250/ZLLG80ASM250-L-B2 V1.01 double-shaft.STEP` | ZLTech | CAD (STEP) | 6.17 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/wheel_ZLLG80ASM250/ZLLG80ASM250-L-B2 V1.01 double-shaft.dwg` | ZLTech | CAD (DWG) | 10.62 MB | partly (wheel readme: received from the supplier; drivers readme empty) |
| openamr-platform-hw | `datasheets/ZLTech/wheel_ZLLG80ASM250/ZLLG80ASM250-L-B2 V1.01 double-shaft.pdf` | ZLTech | PDF | 0.17 MB | partly (wheel readme: received from the supplier; drivers readme empty) |

Two more vendor images outside the folder: `electrical/motor_control/diagrams/zbld-driver-setup-reference.jpg` (0.70 MB, ZD driver wiring) and the vendor part models inside the assemblies (section 5).



## 6. Governance document gaps

What the org-level documents must say and do not say today, as concrete text. Unless noted, the text goes into GOVERNANCE.md with a link to the detailed policy. Time limits in the wording are proposals for the owner to set; they are not taken from any existing document.

1. Roles and code owners per area. "The organization has two maintainers: Alex Reznichenko (@BotshareAI, platform lead) and Mohamed Sayed (@panthera-momagdii, software lead). Only they hold admin or maintain rights. Area owners review and approve changes in their area as code owners and have no admin rights: firmware, electrical and safety (@Evans-Kwashie); CI, release and manifest; documentation; robot description. The current handles are in maintainers.yaml and in each repository's CODEOWNERS."
2. How decisions are made. "Technical values, limits and exclusions are decided by the platform lead and recorded in decisions.yaml; interface changes are decided by the software lead through a contract change request. Everything else is decided in the pull request by the code owner of the path. Where owners disagree, the platform lead decides, and Botshare LTD has the final word on scope, licensing, branding and releases."
3. Adding and removing maintainers. "Maintainers are appointed and removed by the director of Botshare LTD in writing; the change takes effect when MAINTAINERS.md and maintainers.yaml are updated in a reviewed pull request. An area owner is proposed by a maintainer after sustained, reviewed contributions and confirmed by the platform lead. Access is removed within one working day when a person leaves the role, and after 90 days without activity."
4. Licence policy. "Project-authored material is published under exactly three licences: MIT for software and firmware, CERN-OHL-P-2.0 for hardware (CAD, PCB, electrical and mechanical drawings), CC BY 4.0 for documentation, images and suitable datasets. No other licence may be applied to project-authored material. The mapping per file type is in LICENSING.md." Also change the README.md table heading from "Recommended License" to "Licence".
5. Dependency licence policy and exceptions (GOVERNANCE.md summary, table in THIRD_PARTY_POLICY.md). "Dependencies and third-party material must allow commercial use, modification and redistribution without royalty and without copyleft; the classes are in THIRD_PARTY_POLICY.md. Approved exceptions: slam_toolbox and nav2_amcl (LGPL), used only as separate, replaceable ROS 2 runtime packages and never vendored or modified in our repositories. Any further exception needs written approval of Botshare LTD and a new row in the exception table before the pull request is merged."
6. Vendor datasheets and OpenArm (THIRD_PARTY_POLICY.md). "Vendor datasheets are published on purpose under datasheets/ with the supplier name and source URL; they remain under the supplier's terms and are not covered by the project licences. OpenArm hardware and assets are integrated as published by their authors, with attribution and their original licence, and are never modified or redistributed as a modified design."
7. AI contributions and safety paths (GOVERNANCE.md, AI_CONTRIBUTION_POLICY.md, CONTRIBUTING.md line 75, AGENTS.md, harness/CORE_RULES.md rule 7). "AI tools and agents never author or modify E-stop, brake, contactor, watchdog, motor-enable, charge-inhibit or equivalent safety-path logic, firmware or hardware. The firmware and safety owner (@Evans-Kwashie) writes these changes by hand; they need two human approvals including the platform lead. A pull request that touches a safety path with an AI disclosure other than None is closed. CODEOWNERS in every repository lists the firmware and safety owner on the safety paths."
8. Release model (GOVERNANCE.md and RELEASE_POLICY.md). "The only stable ground truth of OpenAMRobot is a release in openamrobot-release, which pins every component repository to a commit through the manifest. Tags in component repositories are navigation marks only; they are not releases and carry no stability claim. Default branches are development state. Only Botshare LTD publishes releases."
9. Trademark (TRADEMARK_POLICY.md line 5, LICENSING.md line 22, NOTICE.md line 18, then link from GOVERNANCE.md and profile/README.md). "The names Botshare and OpenAMRobot and their logos are trademarks of Botshare LTD. MIT, CERN-OHL-P-2.0 and CC BY 4.0 grant no right to use them. A fork or derived product must use its own name and logo, must not use Botshare or OpenAMRobot in its product, repository, organization or domain name, and may state truthfully that it is based on or compatible with OpenAMRobot."
10. Security reporting (SECURITY.md). "Report vulnerabilities privately through 'Report a vulnerability' on the Security tab of the affected repository, or by email to [address on the botshare.ai domain to be named by the owner]. Do not open a public issue. We confirm receipt within three working days and tell you the planned fix date within ten." The same address belongs in CODE_OF_CONDUCT.md line 95.
11. No personal carve-outs (IP_POLICY.md section 3 and CONTRIBUTING.md). "Files in the repositories carry no personal ownership notices, background-IP claims or statements that a part belongs to a named contributor. Authorship is recorded in the Git history and in CONTRIBUTORS.md. Material that a contributor cannot license in full under the contributor agreement is not submitted."
12. Fork workflow and third-party access (GOVERNANCE.md and CONTRIBUTING.md section 2). "Contributors work in their own fork and open pull requests from the fork; branches in the organization's repositories are created only by maintainers and area owners. Apps, bots and tokens of contributors are not installed in or granted access to the organization. The organization's own automation is listed in harness/README.md and is approved by the platform lead."
13. Status banner for the 1.1 agreements (first lines of both 1.1 files). "Status: closed to new acceptances since 22 November 2026. This version still governs contributions that were accepted under it. The agreement offered today is version 2.0: see CLA.md."
14. Merging (GOVERNANCE.md; then align harness/policy.yaml and harness/README.md). "Only a maintainer merges into a default branch. A passing check, a code-owner approval or an automated tool does not accept a contribution."

## 7. Not verifiable with this session's access

| Setting or item | Why not | Where to check |
|---|---|---|
| Installed GitHub Apps and their repository access (CLA Assistant, DCO, harness App, any others) | API returned 404 for this token | https://github.com/organizations/openAMRobot/settings/installations |
| Third-party OAuth app access policy | No API for this token | https://github.com/organizations/openAMRobot/settings/oauth_application_policy |
| Organization Actions policy (allowed actions, default token permission, approval of pull requests by Actions) at org level | API returned 403; the repo-level values were read and are in ORG-004 | https://github.com/organizations/openAMRobot/settings/actions |
| Organization Actions secrets and variables | API returned 403; repository secrets were read by name: four in .github, three in audits | https://github.com/organizations/openAMRobot/settings/secrets/actions |
| Organization rulesets | API returned 404; repository rulesets were read | https://github.com/organizations/openAMRobot/settings/rules |
| Code security configurations (org defaults for secret scanning, push protection, Dependabot) | API returned 403; the per-repo state and the defaults for new repositories were read | https://github.com/organizations/openAMRobot/settings/security_products |
| Organization webhooks | API returned 404 | https://github.com/organizations/openAMRobot/settings/hooks |
| Personal access token policy and tokens with access to the organization | API returned 404 | https://github.com/organizations/openAMRobot/settings/personal-access-tokens |
| Organization roles: the source of the maintain role that one account holds on all 16 repositories | API returned 404 | https://github.com/organizations/openAMRobot/settings/org_role_assignments |
| Verified domains | Not exposed beyond the is_verified flag (false) | https://github.com/organizations/openAMRobot/settings/domains |
| Audit log (who changed rulesets, who was given admin, when) | Not read | https://github.com/organizations/openAMRobot/settings/audit-log |
| Two-factor requirement and member privileges | Read through the API (not required; base permission read; members may create repositories). Listed here so the owner can confirm on the page | https://github.com/organizations/openAMRobot/settings/security and https://github.com/organizations/openAMRobot/settings/member_privileges |
| Branch protection of the private repository audits | API returned 403: not available for private repositories on the current plan | https://github.com/openAMRobot/audits/settings/branches |
| CLA Assistant configuration: linked organization, gist, allowlist of users and bots, list of signatures with versions | Lives in the CLA Assistant dashboard; its endpoint returned HTTP 500 on 12 December 2026 | https://cla-assistant.io/ |
| Private vulnerability reporting, per repository | Read through the API: disabled on all 15 public repositories | https://github.com/openAMRobot/.github/settings/security_analysis (same path in each repository) |

Also not verified in this audit:

- Branches other than the default branch, pull request refs, forks, release assets, the deployed documentation site, wiki contents, issue and pull request comments, and closed issues beyond what the search API returns.
- Merge approvals beyond the last 20 pull requests per repository.
- Contents of container images (ros, osrf, NVIDIA Isaac Sim, the project CI image) and the NVIDIA Isaac Sim terms.
- The exact ST licence terms of the CubeMX-generated files (the package licence file is not in the repository), and the licence headers inside the exact Teensy package version (headers were read on the upstream default branches).
- Source and terms of each supplier 3D model inside the hardware assembly, SolidWorks binary metadata, and the origin of the marketing renders and several UI images.
- The Cyprus registry details of Botshare LTD and the legal sufficiency of the agreement texts. This audit is not legal advice.
- Whether the session links in commit messages show content without login.
- Image and video content (only metadata was checked).

## 8. Fix plan

Work packages in order. WP0 comes first because it holds the Blockers and the containment steps; the rest follows the order org-level documents, per-repository licence files, templates and enforcement, dependencies, presentation.

### WP0: Blockers and containment (now)

- Close CNF-001 to CNF-003 as described in the private annex: containment first (one setting change by the owner), then removal from the current trees, then one history clean-up pass that also covers the supplier data in openamr-platform-hw, followed by a purge request to GitHub Support.
- Move the deny-list in the private repository to a secret; remove the real supplier line from the test fixture; edit the two pull request and issue bodies.
- Replace the copied slam_toolbox launch file with an include of the installed one.
- Close the agent safety pull request and delete its branch, remove the safety-draft switch, and stop agent commits under a human identity.

Closes 10 findings: TPD-001, CON-004, SEC-003, CNF-001, CNF-002, CNF-003, CNF-004, CNF-005, CNF-007, CNF-008.

### WP1: Organization-level documents

- Extend GOVERNANCE.md with the texts of section 6 (roles, decisions, maintainers, licence policy, dependency policy and exception table, AI and safety rule, release model, fork workflow, merging).
- Fix TRADEMARK_POLICY.md, SECURITY.md, CODE_OF_CONDUCT.md, THIRD_PARTY_POLICY.md, the status banner on the 1.1 agreements, the org PR template and the profile README.
- Decide the one copyright line and the REUSE mapping, and write both into LICENSING.md.

Closes 27 findings: ORG-005, ORG-006, ORG-007, ORG-008, ORG-014, ORG-015, ORG-016, ORG-017, ORG-018, ORG-019, ORG-023, ORG-024, ORG-025, ORG-026, ORG-027, ORG-028, ORG-029, ORG-030, ORG-032, ORG-035, ORG-037, ORG-039, ORG-040, ORG-043, LIC-001, LIC-002, LIC-003.

### WP2: Per-repository licence files

- Plain MIT LICENSE in openamrobot-release; LICENSING.md and NOTICE.md in openamrobot-embodied-ai; correct CONTRIBUTING.md and NOTICE.md in openamr-platform-hw; NOTICE entries and licence texts for second licences; SPDX headers and REUSE.toml rolled out by script.

Closes 17 findings: ORG-031, LIC-004, LIC-005, LIC-006, LIC-007, LIC-008, LIC-009, LIC-010, LIC-011, LIC-012, LIC-013, LIC-014, LIC-015, LIC-016, LIC-017, CON-005, CON-012.

### WP3: Templates, access and enforcement

- Owners, admin and maintain rights, two-factor requirement, outside collaborators, Actions defaults, secret scanning and push protection.
- Remove the admin bypass, keep one protection mechanism, require sign-off on web commits.
- CODEOWNERS: safety-path rules with the firmware and safety owner in every repository that has safety files; licence, agreement, governance and workflow paths owned by the two maintainers only.
- One PR template for all repositories; SECURITY.md fixed or removed in the three repositories with an empty file; Dependabot; workflow permissions blocks and pinned actions; the evidence check installed; agreement signature export.

Closes 61 findings: ORG-001, ORG-002, ORG-003, ORG-004, ORG-009, ORG-010, ORG-011, ORG-012, ORG-013, ORG-020, ORG-021, ORG-022, CON-001, CON-002, CON-003, CON-006, CON-007, CON-008, CON-009, CON-010, CON-011, CON-013, SEC-001, SEC-002, SEC-004, SEC-005, SEC-006, SEC-007, SEC-008, SEC-009, SEC-010, SEC-011, SEC-012, SEC-013, SEC-014, SEC-015, SEC-016, SEC-017, SEC-018, SEC-019, SEC-020, SEC-021, SEC-022, SEC-023, SEC-024, SEC-025, SEC-026, SEC-027, SEC-028, SEC-029, SEC-030, SEC-031, CNF-006, CNF-009, CNF-010, CNF-011, CNF-013, CNF-014, CNF-015, CNF-016, CNF-017.

### WP4: Dependencies and third-party content

- OpenArm attribution and Apache-2.0 text in openamrobot-docs; decision on the Teensy LGPL build; record of further LGPL runtime dependencies in the exception table; supplier CAD provenance and permission; fonts and images with source and licence; dataset registry licence field.

Closes 25 findings: TPD-002, TPD-003, TPD-004, TPD-005, TPD-006, TPD-007, TPD-008, TPD-009, TPD-010, TPD-011, TPD-012, TPD-013, TPD-014, TPD-015, TPD-016, TPD-017, TPD-018, TPD-019, TPD-020, TPD-021, TPD-022, TPD-023, TPD-024, TPD-025, TPD-026.

### WP5: Presentation

- About descriptions and topics by one pattern; README structure, status lines and citation; CITATION.cff in the main repositories; naming fixes; broken links; labels, Discussions, social preview; stale issues.

Closes 46 findings: ORG-033, ORG-034, ORG-036, ORG-038, ORG-041, ORG-042, CON-014, CNF-012, CNF-018, CNF-019, CNF-020, PRE-001, PRE-002, PRE-003, PRE-004, PRE-005, PRE-006, PRE-007, PRE-008, PRE-009, PRE-010, PRE-011, PRE-012, PRE-013, PRE-014, PRE-015, PRE-016, PRE-017, PRE-018, PRE-019, PRE-020, PRE-021, PRE-022, PRE-023, PRE-024, PRE-025, PRE-026, PRE-027, PRE-028, PRE-029, PRE-030, PRE-031, PRE-032, PRE-033, PRE-034, PRE-035.

## Appendix A. Enforcement sample per repository (API, 12 December 2026)

Last 20 pull requests per repository. "No independent approval" = merged with no approving review from anyone other than the author. Pull requests merged before 22 November 2026 without an agreement status are expected (the check was activated on that date).

| Repo | Sampled | Merged | Merged, no independent approval | Merged with failing DCO check | Merged without agreement status | PRs since 22 Nov | From forks | By bot | Branches |
|---|---:|---:|---:|---|---|---:|---:|---:|---:|
| .github | 20 | 15 | 12 | none | none | 12 | 0 | 0 | 38 |
| audits (private) | 20 | 7 | 7 | #63, #59, #57, #55 | all 7 (check never runs) | 3 | 0 | 0 | 48 |
| openamr-platform-fw | 20 | 4 | 4 | none | none | 24 | 1 | 6 | 58 |
| openamr-platform-hw | 20 | 11 | 10 | #48, #47 (24 Nov) | none | 9 | 1 | 0 | 13 |
| openamr-platform-sw | 20 | 15 | 3 | none | none | 31 | 9 | 0 | 77 |
| openamr-upperbody-fw | 20 | 12 | 10 | #19 (24 Nov), #4, #2 | #3, #2 (before activation) | 7 | 0 | 1 | 11 |
| openamr-upperbody-hw | 15 | 12 | 10 | #4, #2 | #3, #2, #1 (before activation) | 3 | 0 | 0 | 6 |
| openamr-upperbody-sw | 20 | 9 | 2 | none | none | 37 | 5 | 0 | 149 |
| openamrobot-comm | 10 | 9 | 7 | #4, #2 | #3, #2, #1 (before activation) | 2 | 0 | 0 | 3 |
| openamrobot-docs | 20 | 15 | 5 | none | none | 30 | 1 | 0 | 49 |
| openamrobot-embodied-ai | 13 | 5 | 4 | none | none | 5 | 0 | 0 | 12 |
| openamrobot-interfaces | 20 | 10 | 3 | none | none | 4 | 0 | 0 | 9 |
| openamrobot-manifest | 20 | 14 | 4 | none | none | 8 | 0 | 0 | 9 |
| openamrobot-manipulation | 20 | 16 | 13 | #5, #4, #2 | #3, #2, #1 (before activation) | 3 | 0 | 0 | 8 |
| openamrobot-release | 20 | 11 | 4 | none | none | 9 | 1 | 0 | 7 |
| openamrobot-ui | 20 | 11 | 2 | none | none | 24 | 5 | 0 | 31 |

## Appendix B. SPDX header coverage

Header counted when the identifier is in the first 30 lines. Empty files (11) are not counted. Third-party files (vendor Drivers, CubeMX Core and startup, linorobot2 overlay sources, vendored JS, OpenArm data files, Nav2 launch copies, ament template tests with an OSRF header) are excluded from this table and shown in the last-but-one column.

| Repo | Project code and config files | With SPDX | % | Core code only (py, c/h, cpp, js/ts, sh, cmake) | By type (with/total) | Third-party files excluded | SPDX but no Botshare or OpenAMRobot copyright line |
|---|---|---|---|---|---|---|---|
| .github | 124 | 0 | 0% | 0/71 (0%) | py 0/49, sh 0/22, urdf/xacro 0/1, yaml 0/52 | 0 | 0 |
| audits | 28 | 4 | 14% | 0/15 (0%) | py 0/13, sh 0/2, yaml 4/13 | 0 | 4 |
| openamr-platform-fw | 16 | 0 | 0% | 0/10 (0%) | py 0/5, sh 0/1, cmake 0/4, yaml 0/6 | 125 | 0 |
| openamr-platform-hw | 5 | 0 | 0% | 0/2 (0%) | py 0/2, yaml 0/3 | 0 | 0 |
| openamr-platform-sw | 257 | 74 | 29% | 61/200 (30%) | py 61/195, cpp 0/1, sh 0/3, cmake 0/1, urdf/xacro 4/12, yaml 9/44, docker 0/1 | 29 | 63 |
| openamr-upperbody-fw | 2 | 0 | 0% | 0/0 (0%) | yaml 0/2 | 0 | 0 |
| openamr-upperbody-hw | 2 | 0 | 0% | 0/0 (0%) | yaml 0/2 | 0 | 0 |
| openamr-upperbody-sw | 395 | 376 | 95% | 322/330 (98%) | py 293/298, cpp 14/14, sh 8/11, cmake 7/7, urdf/xacro 12/13, yaml 42/52 | 0 | 372 |
| openamrobot-comm | 2 | 0 | 0% | 0/0 (0%) | yaml 0/2 | 0 | 0 |
| openamrobot-docs | 185 | 34 | 18% | 32/156 (21%) | py 23/71, js/ts 9/69, sh 0/16, urdf/xacro 2/2, yaml 0/13, html/css 0/14 | 5 | 34 |
| openamrobot-embodied-ai | 36 | 0 | 0% | 0/18 (0%) | py 0/18, yaml 0/18 | 0 | 0 |
| openamrobot-interfaces | 30 | 0 | 0% | 0/12 (0%) | py 0/7, cpp 0/1, sh 0/1, cmake 0/3, yaml 0/4, ros-iface 0/14 | 0 | 0 |
| openamrobot-manifest | 21 | 0 | 0% | 0/11 (0%) | py 0/9, sh 0/2, yaml 0/10 | 0 | 0 |
| openamrobot-manipulation | 14 | 11 | 79% | 11/11 (100%) | py 9/9, sh 1/1, cmake 1/1, yaml 0/3 | 0 | 1 |
| openamrobot-release | 25 | 1 | 4% | 1/18 (6%) | py 1/14, cpp 0/1, sh 0/2, cmake 0/1, yaml 0/7 | 0 | 1 |
| openamrobot-ui | 239 | 0 | 0% | 0/214 (0%) | py 0/33, js/ts 0/172, sh 0/8, cmake 0/1, yaml 0/16, ros-iface 0/1, html/css 0/7, docker 0/1 | 9 | 0 |

Identifiers found in headers: only `MIT` on project files (audits 4, platform-sw 74, upperbody-sw 376, docs 34, manipulation 11, release 1) and `Apache-2.0` on 30 Arm CMSIS headers in platform-fw. Outside the first 30 lines or in non-code files: `Apache-2.0` on the three Nav2 behaviour tree XML files in platform-sw (correct, they are Apache-2.0 copies), `CC-BY-4.0` on two SVG diagrams in docs and one proposal in ui (correct).

## Appendix C. Pull request templates

| Repo | Template | Lines | DCO box | CLA box | Licence of content box | Third-party box | AI disclosure | decisions.yaml impact | Repo cites decisions.yaml (files) |
|---|---|---|---|---|---|---|---|---|---|
| .github | own (the org template) | 73 | yes | yes (no version named) | partly (restricted licences excluded, no outbound licence statement) | yes | own section | yes | 78 |
| audits | none, inherits org | - | - | - | - | - | - | - | 22 |
| openamr-platform-fw | own | 13 | yes | yes | yes | yes | combined with third-party box | no | 4 |
| openamr-platform-hw | own | 31 | yes (twice) | yes | yes | yes | combined | no | 2 |
| openamr-platform-sw | none, inherits org | - | as org | as org | as org | as org | as org | as org | 8 |
| openamr-upperbody-fw | own | 11 | yes | yes | no | yes | combined | no | 0 |
| openamr-upperbody-hw | own | 11 | yes | yes | no | yes | combined | no | 0 |
| openamr-upperbody-sw | own | 11 | yes | yes | no | yes | combined | no | 9 |
| openamrobot-comm | own | 13 | yes | yes | no | yes | combined | no | 0 |
| openamrobot-docs | own | 22 | yes | yes | no | yes | combined | no | 15 |
| openamrobot-embodied-ai | own | 13 | yes | yes | no | yes | combined | no | 3 |
| openamrobot-interfaces | none, inherits org | - | as org | as org | as org | as org | as org | as org | 1 |
| openamrobot-manifest | own | 11 | yes | yes | no | yes | combined | no | 1 |
| openamrobot-manipulation | own | 11 | yes | yes | no | yes | combined | no | 1 |
| openamrobot-release | own | 11 | yes | yes | no | yes | combined | no | 0 |
| openamrobot-ui | own | 13 | yes | yes | yes | yes | combined | no | 2 |

'Combined' means one checkbox 'third-party and material AI-assisted content is identified', no section that names the tool. No repo has a `PULL_REQUEST_TEMPLATE/` folder or a template in the root or in `docs/`. Only `.github` holds a decisions.yaml; 11 other repos cite it.

## Appendix D. CODEOWNERS per repository

| Repo | Location | Rules | Owners who are not one of the two maintainers and not Evans | Safety paths owned by Evans through a specific rule | LICENSE, licensing, governance and workflows restricted to the two maintainers |
|---|---|---|---|---|---|
| .github | .github/CODEOWNERS | `* @wikki26 @BotshareAI @panthera-momagdii @KARTHIKEYAN124` | @wikki26, @KARTHIKEYAN124 (all paths) | no safety code here; the safety boundary files (maintainers.yaml, harness/) have no specific rule | no (High finding) |
| audits | none | - | - | - | no CODEOWNERS (Medium finding) |
| openamr-platform-fw | .github/CODEOWNERS | `* @evans-kwashie @BotshareAI` | none | no specific rule; Evans shares the catch-all (High finding) | no: Evans can approve alone |
| openamr-platform-hw | .github/CODEOWNERS | `* @AnushkaAMuragod @BotshareAI`; `/mechanical/`, `/interfaces/mechanical/`, `/manufacturing/bom/mechanical-bom.md` `@fridayali @BotshareAI` | @AnushkaAMuragod (all), @fridayali (mechanical) | no (High finding) | no |
| openamr-platform-sw | .github/CODEOWNERS | `* @skunal3318 @panthera-momagdii`; `/ros2/src/openamrobot_description/ @fridayali @panthera-momagdii` | @skunal3318 (all), @fridayali (description) | no (High finding) | no |
| openamr-upperbody-fw | .github/CODEOWNERS | `* @BotshareAI` | none | no; Evans is not an owner (Medium finding, no firmware on main yet) | yes |
| openamr-upperbody-hw | .github/CODEOWNERS | `* @BotshareAI` | none | no safety files on main | yes |
| openamr-upperbody-sw | .github/CODEOWNERS | `* @Brinex45 @panthera-momagdii` | @Brinex45 (all) | no (High finding) | no |
| openamrobot-comm | .github/CODEOWNERS | `* @panthera-momagdii @BotshareAI` | none | no safety files | yes |
| openamrobot-docs | .github/CODEOWNERS | `* @anandgawai123456-glitch @panthera-momagdii @KARTHIKEYAN124` | @anandgawai123456-glitch, @KARTHIKEYAN124 (all) | no (safety pages only, see E-d) | no |
| openamrobot-embodied-ai | CODEOWNERS (root) | `* @SatyaA27 @panthera-momagdii` | @SatyaA27 (all) | no (High finding) | no |
| openamrobot-interfaces | .github/CODEOWNERS | `* @panthera-momagdii`; `/.github/ @KARTHIKEYAN124 @wikki26 @panthera-momagdii` | @KARTHIKEYAN124, @wikki26 (/.github/) | no (message definitions only, see E-d) | LICENSE yes; workflows no |
| openamrobot-manifest | .github/CODEOWNERS | `* @KARTHIKEYAN124 @panthera-momagdii` | @KARTHIKEYAN124 (all) | no safety files | no |
| openamrobot-manipulation | .github/CODEOWNERS | `* @Brinex45 @panthera-momagdii` | @Brinex45 (all) | no safety files | no |
| openamrobot-release | .github/CODEOWNERS | `* @KARTHIKEYAN124 @BotshareAI` | @KARTHIKEYAN124 (all) | no safety files | no |
| openamrobot-ui | .github/CODEOWNERS | `* @panthera-momagdii @BotshareAI` | none | no (High finding) | yes |

No CODEOWNERS file in any repo has a rule for a safety path. Evans is named in exactly one file (openamr-platform-fw, catch-all). When a rule lists several owners, the approval of any one of them satisfies code-owner review (stated in `.github/rollout/README.md`, lines 190 to 192). Whether code-owner review is required at all is a branch protection setting (lead).

## Appendix E. README scores

Standard: nine items (1 one-line purpose, 2 where it fits in the architecture, 3 status and version, 4 quick start, 5 documentation link, 6 how to contribute with a link to CONTRIBUTING, 7 licence, 8 citation, 9 support or community link). Rule: score = 5 minus 0.5 per missing or wrong item, rounded down to a whole number, so 5 means all nine present and correct. A clear wrong claim counts as one wrong item. "n/a" (quick start for a repo without runnable content) is not deducted. Item 5 counts when the README links the docs site, the docs repo or its own docs folder. Item 8 counts when a CITATION.cff exists (GitHub then shows the cite button), even without a README section.

| Repo | Lines | Score | Present | Missing or wrong | Wrong claims |
|---|---:|:-:|---|---|---|
| .github | 177 | 3 | 1, 2, 5, 6, 9 | 3 stale ("part of the OpenAMRobot v0.0.1 release", line 29; area A); 7 no licence statement for the repo itself (table "Recommended License" only); 8; 4 n/a | Baseline list of lines 77 to 85 (area A). Index omits six root documents (finding) |
| audits | 0 | 0 | none (no README at the root) | all nine | none |
| openamr-platform-fw | 188 | 3 | 2, 4, 5, 6, 7, 9 | 1 the purpose line comes at line 18 under the previous-platform heading; 3 "vX.X.X" placeholder at line 29, two status lines; 8 | Layout block marks tests/ as placeholder; it holds one test file (minor) |
| openamr-platform-hw | 175 | 3 | 2, 5, 6, 7, 9 | 1 purpose line at line 22 under the previous-platform heading; 3 "vX.X.X" placeholder at line 34; 4 no quick start (how to open the files); 8 | none found; placeholder folders named at lines 122 to 125 are in fact empty |
| openamr-platform-sw | 452 | 3 | 1, 2, 4, 5, 6, 7, 9 | 3 "vX.X.X" placeholder at line 27; 8; wrong claim | Layout (lines 298 to 301, 319) calls three real packages placeholders and omits three packages (Medium). Anchor at line 128 broken. 452 lines (org limit 300) |
| openamr-upperbody-fw | 53 | 4 | 1, 2, 3, 6, 7, 9 | 5 no link to the docs site or own docs (links one file in openamr-upperbody-hw); 8; 4 n/a | none (status "Planned; no implementation yet" matches the tree) |
| openamr-upperbody-hw | 46 | 4 | 1, 2, 3, 5, 6, 7, 9 | 8; 4 n/a | none (status matches: one design document, no CAD) |
| openamr-upperbody-sw | 202 | 4 | 1, 2, 4, 5, 6, 7, 8, 9 | 3 stale date | "v2.0.0-rc.1 is targeted for 20 Nov 2026" at line 27; rc.1 is published (Medium) |
| openamrobot-comm | 114 | 3 | 1, 2, 3, 6, 7 | 5; 8; 9 (no Join box, no support link); 4 n/a | none (status "Planned, no code yet" matches the tree) |
| openamrobot-docs | 135 | 3 | 1, 2, 6, 7, 9 | 3 status line sits inside a subsection, no version; 4 no preview or build commands; 5 no link to https://docs.openamrobot.ai; 8 | none found |
| openamrobot-embodied-ai | 129 | 4 | 1, 2, 3, 4, 5, 7, 9 | 6 names the DCO only, not the contributor agreement (Medium); 8 | Line 80 calls openamr-platform-sw #35 a PR; it is an open issue (PR #90 merged 22 Nov 2026). Minor |
| openamrobot-interfaces | 200 | 4 | 1, 2, 3, 4, 5, 6, 7, 9 | 8; wrong claim | Three humanoid references, lines 44, 93, 188 (Medium) |
| openamrobot-manifest | 205 | 3 | 1, 2, 3, 4, 6, 7, 9 | 5; 8; broken section structure (line 20, line 195) | none found |
| openamrobot-manipulation | 78 | 3 | 1, 2, 3, 6, 7, 9 | 4 (integration/README.md is not linked); 5; 8; wrong claim | Lists a manipulation server, a Device Package format and reference packages as present; the tree holds a fake-hardware baseline only (Medium) |
| openamrobot-release | 212 | 4 | 1, 2, 4, 5, 6, 7, 8, 9 | 3 title is "OpenAMRobot v0.0.1"; version table contradicts itself and the docs | Lines 33 and 34 (Medium) |
| openamrobot-ui | 585 | 3 | 1, 2, 4, 5, 6, 7, 9 | 3 no status or version line; 8; section after the legal block (line 552) and a paragraph in pull-request wording (line 275) | Line 117 says the platform stop lock (openamr-platform-sw#90) is not provided yet; PR #90 merged on 22 Nov 2026. Not verified further. 585 lines (org limit 300) |

Mean score of the 15 public repos: 3.4. No repo reaches 5; the common gaps are citation (missing in 13 of 15), a filled-in status and version line, and a documentation link.


## Appendix F. Consistency matrix across repositories

Y = present, - = absent, 0 = file exists but is empty (0 bytes). Licence wording classes: L1 = own "License" or "Licence" section plus the shared ownership block; L2 = shared ownership block only; L3 = one line under "Project" plus the block; L4 = own short line "MIT. See LICENSE", no block; L5 = table "Recommended License", no statement for the repo. Contribution wording classes: A = "DCO sign-off and an applicable Individual or Corporate Contributor Agreement" (no version named); B = "a recorded ... contributor agreement. Under version 2.0 contributors keep ownership and license Botshare LTD; contributions accepted under version 1.1 were assigned"; C = "Every commit must be signed off under the DCO" only; G = governance text of `.github` (DCO plus agreement, 2.0 and 1.1 described). Section order: "partly" = purpose first, legal block last, but items missing; "no" = order differs (reason given).

| Repo | Badges | Section order follows the standard | Licence wording | Contribution wording | Links docs site | Links org CONTRIBUTING | Names CLA v2.0 and DCO | CHANGELOG | CITATION | SECURITY | AUTHORS | CODE_OF_CONDUCT | LICENSING | NOTICE | Agent files in root |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| .github | - | no (governance index, own layout) | L5 | G | - | own file | Y (both) | - | - | Y | - | Y | Y | Y | AGENTS.md, CLAUDE.md, STATE.md, .claude-plugin |
| audits | - | no README | none | none | - | - | - | - | - | - | - | - | - | - | - |
| openamr-platform-fw | - | no (2.0 status first, purpose at line 18) | L1 "License" | B | - | Y | Y (both) | Y | - | Y | Y | Y | Y | Y | - |
| openamr-platform-hw | - | no (2.0 status first, purpose at line 22, no quick start) | L1 "License" | B | - | Y | Y (both) | Y | - | Y | Y | Y | Y | Y | - |
| openamr-platform-sw | - | partly | L1 "License" | B | - | Y | Y (both) | Y | - | Y | Y | Y | Y | Y | AGENTS.md, CLAUDE.md, STATE.md |
| openamr-upperbody-fw | - | partly | L2 | A | - | Y | DCO and agreement, no version | - | - | - | - | - | Y | Y | - |
| openamr-upperbody-hw | - | partly | L2 | A | - | Y | DCO and agreement, no version | - | - | - | - | - | Y | Y | - |
| openamr-upperbody-sw | 3 | partly | L2 (plus badge) | A | Y | Y | DCO and agreement, no version | Y | Y | - | - | - | Y | Y | - |
| openamrobot-comm | - | partly | L1 "License" ("MIT License.") | A | - | Y | DCO and agreement, no version | 0 | - | 0 | 0 | - | Y | Y | - |
| openamrobot-docs | - | no (status and Join box inside a subsection) | L1 "Licence" | A | - | Y | DCO and agreement, no version | Y | - | 0 | 0 | - | Y | Y | STATE.md |
| openamrobot-embodied-ai | - | partly | L4 "License" | C | - | - (local CONTRIBUTING.md only) | DCO only | - | - | Y | - | Y | - | - | - |
| openamrobot-interfaces | - | partly | L1 "License" ("MIT License.") | A | - | Y | DCO and agreement, no version | 0 | - | 0 | 0 | - | Y | Y | AGENTS.md, CLAUDE.md, STATE.md |
| openamrobot-manifest | - | no (section after the legal block) | L2 | A | - | Y | DCO and agreement, no version | - | - | - | - | - | Y | Y | AGENTS.md, CLAUDE.md, STATE.md, .claude |
| openamrobot-manipulation | - | partly | L2 | A | - | Y | DCO and agreement, no version | - | - | - | - | - | Y | Y | AGENTS.md, CLAUDE.md, .claude |
| openamrobot-release | - | no (title is a version; legal block last) | L2 | A | - | Y | DCO and agreement, no version | - | Y | - | - | - | Y | Y | STATE.md |
| openamrobot-ui | 4 | no (section after the legal block) | L3 | B | - | Y | Y (both) | - | - | Y | - | - | Y | Y | AGENTS.md, CLAUDE.md, STATE.md, .claude |

Note on "Links docs site": only openamr-upperbody-sw links docs.openamrobot.ai, and that link goes to the 3D model page. The other READMEs link documentation inside their own repo or the docs repo, or nothing (table b); the docs repo README itself has no link to the published site.

Main inconsistencies:

1. Badges: 2 of 15 READMEs (openamr-upperbody-sw 3, openamrobot-ui 4). The org standard asks for three or four on every component README.
2. Three contribution wordings. Class B (platform-fw, platform-hw, platform-sw, ui) names version 2.0 and 1.1; class A (9 repos) names no version; openamrobot-embodied-ai names the DCO only. The CONTRIBUTING.md files all name DCO, the agreement and version 2.0, but exist in 9 different texts (7 to 279 lines); 4 repos share one 7-line text, 3 share an 11-line text and 2 share a 9-line text.
3. Licence section: heading "License" in 6 READMEs, "Licence" in 1, no heading in 8; 6 repos have both a licence section and the shared ownership block that repeats the licence.
4. Community files (15 public repos): SECURITY.md is filled in 6, empty in 3 (comm, docs, interfaces) and absent in 6 (org default applies). AUTHORS.md is filled in 3, empty in 3, absent in 9. CHANGELOG.md is filled in 5, empty in 2, absent in 8. CODE_OF_CONDUCT.md exists in 5 repos in 4 different texts; the other 10 inherit the org file. openamrobot-embodied-ai is the only public repo without LICENSING.md and NOTICE.md (areas A and B).
5. CITATION.cff in 2 of 15 repos.
6. The shared ownership block is in 13 of 15 READMEs (not in .github, which has its own text, and not in openamrobot-embodied-ai). In two READMEs (manifest, ui) further sections follow the block.
7. The "Join the team" box is in 13 of 15 READMEs (not in .github and openamrobot-comm).
8. Workflow names: Title Case in the other repos ("Repository quality", "Model tests"), kebab-case for 7 of 8 workflows in openamr-platform-sw ("sil-tests", "nav-status-tests"). Cosmetic, no finding.

What a first-time visitor sees in the root listing (agent and working files):

| Repo | Root entries | Agent or working files in the root |
|---|---:|---|
| .github | 49 | `.claude-plugin`, `AGENTS.md`, `CLAUDE.md`, `STATE.md`, `WATCHDOG.md`, `agent-prompts`, `agent-rules`, `agent-runs.md`, `harness`, `public-extract-allowlist.yaml`, `rollout` |
| audits | 4 | none |
| openamr-platform-fw | 18 | none |
| openamr-platform-hw | 22 | none |
| openamr-platform-sw | 26 | `.vscode`, `AGENTS.md`, `CLAUDE.md`, `STATE.md` |
| openamr-upperbody-fw | 6 | none |
| openamr-upperbody-hw | 7 | none |
| openamr-upperbody-sw | 19 | `evidence` |
| openamrobot-comm | 16 | none |
| openamrobot-docs | 23 | `STATE.md`, `evidence`, `hooks`, `internal` |
| openamrobot-embodied-ai | 14 | none |
| openamrobot-interfaces | 21 | `AGENTS.md`, `CLAUDE.md`, `STATE.md` |
| openamrobot-manifest | 18 | `.claude`, `AGENTS.md`, `CLAUDE.md`, `STATE.md`, `evidence` |
| openamrobot-manipulation | 10 | `.claude`, `AGENTS.md`, `CLAUDE.md` |
| openamrobot-release | 25 | `RC1_EVIDENCE.md`, `STATE.md`, `evidence` |
| openamrobot-ui | 19 | `.claude`, `AGENTS.md`, `CLAUDE.md`, `STATE.md` |

In `.github` the root holds 49 entries: 29 governance and legal Markdown files and README.md, plus `AGENTS.md`, `CLAUDE.md` (11 bytes, a pointer to AGENTS.md), `STATE.md`, `agent-prompts/`, `agent-rules/`, `agent-runs.md`, `harness/`, `rollout/`, `tools/`, `tests/`, `decisions.yaml`, `maintainers.yaml` and `.claude-plugin/`. `STATE.md` says of itself "Keep it under 60 lines"; it has 93 lines in openamr-platform-sw, 235 in openamrobot-docs, 113 in openamrobot-manifest, 101 in openamrobot-release and 418 in openamrobot-ui. Presentation question for the owner; one Low finding.

