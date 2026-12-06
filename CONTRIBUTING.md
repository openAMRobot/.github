# Contributing to OpenAMRobot

OpenAMRobot is an open dual-arm mobile manipulator. Software and firmware are MIT, hardware is
CERN-OHL-P-2.0 and documentation is CC-BY-4.0. Every contribution, written by a person or with
an AI tool, passes the same automated checks before a maintainer reads it. This page is the
whole path. Engineering detail lives in the
[Engineering Quality Standard](ENGINEERING_QUALITY_STANDARD.md); the rules the checks enforce
are in [AGENTS.md](AGENTS.md).

## Start here

You do not need hardware to start. The whole robot runs in Gazebo, MuJoCo and Isaac Sim, so
a first contribution fits on a laptop and often in an evening.

- **Ten tracks are open:** simulation and digital twins, robot learning and embodied AI,
  perception, manipulation, navigation and ROS 2, firmware, electronics, mechanical design,
  operator UI, QA, DevOps and documentation. Each is described with its repositories on
  [botshare.ai/contribute](https://botshare.ai/contribute).
- **We answer fast.** A maintainer replies to a new pull request or question within two
  working days.
- **You are credited.** Contributors appear on the [Team page](https://botshare.ai/team), in
  release notes and in the repository history.
- **You can grow.** One issue, then a feature, then a module you own, then a team you lead.
  Long-term contributors become maintainers and join our Berlin hackathons and build crew.

The steps below are the whole path from first issue to merged pull request.

## 1. Find a task

- Look for issues labelled
  [good first issue](https://github.com/search?q=org%3AopenAMRobot+label%3A%22good+first+issue%22+state%3Aopen&type=issues).
  Each one names the files, what "done" means, the command that verifies it and the reviewer.
- Areas and where they live:

  | Area | Repository |
  |---|---|
  | simulation and digital twins (Gazebo, MuJoCo, Isaac Sim, Isaac Lab) | openamr-platform-sw, openamr-upperbody-sw |
  | robot learning and embodied AI | openamrobot-embodied-ai |
  | perception and computer vision | openamr-platform-sw, openamrobot-embodied-ai |
  | manipulation | openamrobot-manipulation, openamr-upperbody-sw |
  | navigation and bring-up | openamr-platform-sw |
  | interfaces (messages, schemas) | openamrobot-interfaces |
  | base and upper-body firmware | openamr-platform-fw, openamr-upperbody-fw |
  | hardware (CAD, BOM, wiring) | openamr-platform-hw, openamr-upperbody-hw |
  | operator UI | openamrobot-ui |
  | documentation | openamrobot-docs |
  | manifest and release | openamrobot-manifest, openamrobot-release |
  | CI and this harness | .github |

- For anything larger, open a **work package** issue first and wait for the area owner to
  agree the scope. To change a message, schema, topic name, launch argument name or
  configuration ID, open a **contract change request** instead.
- Before you start, read the repository's STATE.md (if it has one) and check open pull
  requests for the same work.

## 2. Set up

1. Accept the contributor agreement: see [CLA.md](CLA.md). Contributors under 18 need the guardian consent described there first.
2. Fork the repository and create **one branch per work package**.
3. Sign off every commit: `git commit -s`. The sign-off certifies the [DCO](DCO.md) with your
   own name and e-mail.

## 3. Make the change

- Add a test that fails without your change. A test run that executes zero tests counts as a
  failure. If you must skip a test, name the tracking issue on the same line.
- Run the repository's verification (`tools/verify.sh`, or the command in its README).
- Approved technical decisions (values, limits, exclusions such as "no RS485 in 2.0", and
  distinctions such as "1700 mm is the assembled-height envelope, not a shoulder height") are
  in the register [decisions.yaml](decisions.yaml). Follow it. To change one, open a
  **contract change request** naming the entry; the process is "Changing a decision" in
  [AGENTS.md](AGENTS.md): the owner updates the source document, then one reviewed PR
  updates the register and every affected repository together.
- Do not add, remove or upgrade a dependency unless the task asks for it.
- Do not change E-stop, brake, contactor, watchdog, motor-enable or charge-inhibit logic
  unless the platform lead has agreed it in the issue; such changes need two human reviewers.

**Hardware and procurement.** Every part in a BOM or procurement list must be available from
stock at two or more independent suppliers. A single-source part may appear only as a named
option next to a second-sourced alternative, and a part with no stock is not selected. The rule
is recorded as COMPONENT-AVAILABILITY in [decisions.yaml](decisions.yaml) (P-03 rev20.2 item
26). The automated check reads wording only; the reviewer checks the supplier columns.

## 4. Open a draft pull request

Open the PR as a **draft** and fill in every section of the template: work package,
Integration Gate (what existed, what you reused), tests, evidence (base SHA, head SHA, exact
commands, test counts), dependencies, safety impact, STATE.md, Not verified and AI disclosure.

## 5. What the automated checks verify

These checks run in a repository once it has installed them; they block a merge only where
the repository's ruleset requires them ([rollout status](rollout/workflows/SETUP.md)). A text
check proves that a file is consistent with the register, not that a design is mechanically,
electrically or functionally safe; a named reviewer checks that.

The [Watchdog guide](WATCHDOG.md) explains every check, how to read a finding, how to fix it
and how to run all checks locally with one command.

| Check | Fails when |
|---|---|
| repository-quality | governance files missing, merge markers, invalid JSON or XML |
| decisions register | a changed file contains a listed contradicting phrase, or cites a superseded source |
| public extract | docs, assets, README or public files contain internal document links, prices, e-mail addresses, phone numbers or credential-like strings |
| shared agent rules | AGENTS.md differs from the organization's shared block |
| PR evidence (one comment, updated on each push) | a template section is empty, SHAs or commands are missing, tests changed without a reported run, a dependency changed without a note, safety files changed without two human reviewers requested (the two approvals themselves come from the ruleset) |
| quality/test | build, lint or tests fail, or zero tests ran |
| DCO and contributor agreement | a commit lacks sign-off, or no agreement is on record |

## 6. From draft to ready

Mark the PR **ready for review** when every check is green on the current head and the
evidence comment says PASS. A PR prepared by an AI agent stays draft until the work-package
owner writes adopt, adapt or reject in the thread.

## 7. Who reviews what

| Change | Reviewer (role in [maintainers.yaml](maintainers.yaml)) |
|---|---|
| platform, hardware, firmware, decisions.yaml | platform lead |
| robot software, AI, interfaces, agent rules | software lead |
| workflows, verify.sh, quality gates | CI owner |
| manifest, release, installation | release owner |
| documentation site | documentation owner |
| safety paths | two human approvals, including the platform lead, who reviews last (ruleset) |

A maintainer merges; approval or a green check alone does not accept a contribution.

## Legal, conduct and contact

Contributions are governed by the [IP Policy](IP_POLICY.md), the
contributor agreement version you accepted ([CLA.md](CLA.md)), the
[AI contribution policy](AI_CONTRIBUTION_POLICY.md) and the
[third-party policy](THIRD_PARTY_POLICY.md). Identify any material you did not create
yourself with its source and licence. Do not submit secrets, personal data or confidential
material. Follow the [Code of Conduct](CODE_OF_CONDUCT.md); report security issues through
[SECURITY.md](SECURITY.md). Questions about contribution rights: info@botshare.ai.
