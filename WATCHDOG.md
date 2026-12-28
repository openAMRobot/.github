# The OpenAMRobot Watchdog

The Watchdog is a set of automatic checks. It reads the files in a repository and tells you
when something disagrees with what the project has agreed. For every finding it tells you what
it found, why that matters and exactly how to fix it.

## What the Watchdog is and why OpenAMRobot uses it

OpenAMRobot is spread over many repositories: software, firmware, hardware files and
documentation. The approved technical decisions (which computer, which LiDAR, which release
dates, what is not in release 2.0) are written down in one place:
[decisions.yaml](decisions.yaml), the *decisions register*. The platform lead approves every
entry.

The Watchdog compares every repository with that register. When a README, a launch file or a
bill of materials still names an old part or an old value, the Watchdog points to the exact
file and line. This catches drift early, before it confuses a builder or a reviewer, and it
saves review time: reviewers do not have to remember every decision.

The checks are plain Python scripts in [tools/](tools/). They use no AI and no network. They
only read files and never change them.

## What it is not

- It is **not** safety evidence. A clean result does not show that a robot is safe.
- It is **not** electrical, mechanical or release evidence. It does not test hardware,
  calculate loads or decide that a release is ready.
- It checks **textual consistency only**: that the words in a file agree with the register.
  The people named in each register entry review the substance.

## The checks

| Check | What it looks at | Why it matters | Typical finding | How to fix | Who owns it |
|---|---|---|---|---|---|
| <a id="decisions-of-record"></a>Decisions of record (`tools/check_decisions.py`) | Text files covered by each entry in [decisions.yaml](decisions.yaml) | Builders and reviewers must see the approved value, not an old one | `Mismatch with approved decision: COMPUTE (14 finding(s))`, then `README.md:44: found 'Raspberry Pi 5'` | Correct the line, or label it as history with an accepted word (table below), or propose a decision change | Each entry's `owner` role, usually the platform lead |
| <a id="public-extract"></a>Public extract (`tools/check_public_extract.py`) | `docs/`, `assets/`, every `README.md` and any path containing `public` | Public pages must not leak internal links, personal contact data, prices or secrets | `Should not be public: google-drive-link (1 finding(s))`, then `docs/a.md:3: found 'https://drive.google.com/...'` | Remove the value or move it to an internal place; approved public contacts are listed below, and new ones go on the allowlist ([public-extract-allowlist.yaml](public-extract-allowlist.yaml)) after review | Docs owner |
| <a id="shared-agent-rules"></a>Shared agent rules (`tools/check_agent_rules.py` + `tools/check_agent_adoption.py`) | `rollout/repositories.yaml`, `AGENTS.md` and `CLAUDE.md` | Every listed repository is either required to carry the shared rules or explicitly exempted with an owner-approved reason | `Agent rules missing: agent-rules (1 finding(s))`, then `AGENTS.md:1: found 'file is missing'` | Add the canonical AGENTS.md, or record a reviewed `agent_rules: exempt` entry with a reason | Software lead |
| <a id="workflow-policy"></a>Workflow policy (`tools/check_workflow_policy.py`) | `.github/workflows/*.yml` | A tag or branch can be moved to new code; a full commit SHA cannot | `Workflow not pinned: unpinned-action (1 finding(s))`, then `.github/workflows/ci.yml:12: found 'actions/checkout@v4'` | Pin the action to its 40-character commit SHA and keep the version as a comment | CI owner |
| <a id="pr-evidence"></a>PR evidence and AI disclosure (`tools/check_pr_evidence.py`) | The pull request description | Reviewers need the base and head commits, exact commands, test counts, a Not verified section and an honest AI disclosure | `Missing section: Not verified` | Fill every section of the pull request template | CI owner |
| <a id="verify"></a>verify.sh (`rollout/verify.sh`) | The repository's build and tests | A test run that runs zero tests proves nothing; a skipped test must say why | `FAIL: zero tests executed` or `FAIL: skip/xfail/importorskip without a tracking issue` | Add real tests; put the tracking issue on the same line as each skip | CI owner |
| <a id="decision-freshness"></a>Decision freshness (`review_by` in the register) | The `review_by` date of each register entry | An old decision may no longer be true | `Review due: COMPUTE review_by 2026-11-18 is past due` (a warning, never a failure) | The entry's owner confirms the decision or starts a change | Each entry's `owner` role |

## How to read a finding

Findings are grouped by decision. Each group says once what the decision is, why it matters,
how to fix it and where to read more, then lists every place it was found. This is the real
COMPUTE group from the scan of `openamr-platform-hw` on 7 October 2026 (3 of its 14 places
shown):

```text
Mismatch with approved decision: COMPUTE (14 finding(s))
  Decision: Reference compute: NVIDIA Jetson Orin NX 16 GB on a reComputer Robotics J401; Pi is legacy.
  Why:      Jetson Orin NX is the 2.0 reference compute; label Raspberry Pi material as legacy.
  Fix:      Name the Jetson Orin NX, or label Raspberry Pi material as legacy or Gate A.
  More:     COMPUTE in decisions.yaml: https://github.com/openAMRobot/.github/blob/main/decisions.yaml#L711 | WATCHDOG.md: ...
  Found:
    README.md:44: found 'Raspberry Pi 5'
    README.md:81: found 'Raspberry Pi 5'
    electrical/computing/raspberry-pi.md:1: found 'Raspberry Pi 5'
```

- The first line names the kind of finding, the decision ID (`COMPUTE`) and how many places
  disagree with it.
- **Decision** is the current decision in one line.
- **Why** says what is wrong. If one decision has several checks, each reason gets its own line.
- **Fix** says what to change.
- **More** links to the register entry and to this page.
- **Found** lists each place as `file:line` and the text that was found.

In GitHub, each place is also shown inline in the pull request diff with the full message,
and the job summary has a table of findings per decision.

The line before the fix (the README describes the robot that exists today, which still uses
the Raspberry Pi):

```text
| Compute | **Raspberry Pi 5, 8 GB** | Ubuntu Server 24.04 + ROS 2 Jazzy. |
```

After the fix, the line says clearly that this is legacy (Gate A) material, so the finding
disappears:

```text
| Compute (legacy, Gate A robot) | **Raspberry Pi 5, 8 GB** | Ubuntu Server 24.04 + ROS 2 Jazzy. |
```

If the line was meant to describe release 2.0, the right fix is to name the Jetson Orin NX
instead.

At the end of every run the Watchdog prints a summary: the total number of findings, the
number per decision and the next step.

## How to fix a finding

Pick one of these, in this order:

1. **Correct the line** to the current decision.
2. **Label historical material clearly.** If the line describes the existing robot, an older
   revision or OpenAMRobot 3.0, say so *on the same line*, using one of the words the check
   accepts for that decision (table below). For example `legacy`, `Gate A`, `superseded`,
   `historical` or `3.0`. Case does not matter. If no accepted word fits, keep the line and add
   a marker on the same line or the line above:
   `decision-allow: <ID> <reason>`. The Watchdog still reports the marker, so a reviewer sees
   it.
3. **If the decision itself is wrong**, do not edit the register in your pull request. Open a
   [contract change request](https://github.com/openAMRobot/.github/issues/new?template=contract_change_request.yml)
   that names the entry. The owner updates the source document first; then one reviewed pull
   request updates the register and every affected repository.

**Never weaken a check to make CI pass.** Do not delete a pattern, widen an exception or skip
a step. If you believe a finding is wrong, see the FAQ below.

### Words each decision accepts

The Watchdog accepts a line when one of these words appears on the same line. Where a
decision has several checks, each check is named by the message shown in the finding's
**Why** line. `supersed` also matches *superseded* and *supersedes*. The table is generated
from the register with `python3 tools/watchdog.py --accepted-words`, and a test keeps it
identical to the register.

<!-- BEGIN ACCEPTED WORDS -->
| Decision | Status | Accepted on the same line (any one; case does not matter) |
|---|---|---|
| BOM-ISSUE-IN-FORCE | recorded | *BOM Issue 7.14 is the canonical hardware BOM*: `supersed (superseded, supersedes)`, `replaced`, `previous`, `earlier`<br>*B-01 is superseded*: `supersed (superseded, supersedes)`<br>*BOM Issue 7.14 is the canonical hardware BOM; Issue 7 to 7.13 (including 7.10 and 7.11) are retired, and Issue 7.15 is the roadmap parts extract source, not canonical*: `supersed (superseded, supersedes)`, `replaced`, `previous`, `earlier`, `historical`<br>*superseded source still cited (P-03-rev18.1 line 7); cite P-03-rev20.2*: no label; correct the line or add a decision-allow marker |
| MAST-INSTALL-HEIGHT | superseded | `supersed (superseded, supersedes)`, `legacy`, `historical`, `earlier`, `previous`, `rev 18.1 to rev 18.6`, `lift`, `L1350`, `extended`, `full stroke` |
| MAST-POSITIONS | superseded | `supersed (superseded, supersedes)`, `legacy`, `historical`, `earlier`, `previous`, `rev 18.1 to rev 18.6` |
| MAST-TOP-HEIGHT | superseded | `supersed (superseded, supersedes)`, `legacy`, `historical`, `earlier`, `previous`, `rev 18.1 to rev 18.6` |
| MAX-ASSEMBLED-HEIGHT | recorded | *maximum assembled height is 1700 mm*: no label; correct the line or add a decision-allow marker<br>*1700 mm is the assembled-height envelope, not a shoulder height or mast position*: `max`, `envelope`, `not shoulder, not the shoulder`, `higher`, `supersed (superseded, supersedes)` |
| DATUM-HEIGHT-STACK | recorded | *the steel chassis deck top is 294 mm above the floor*: `supersed (superseded, supersedes)`, `historical`, `legacy`, `earlier`, `previous`<br>*the lift base-plate top face is 304 mm above the floor, the reference for lift and shoulder heights*: `supersed (superseded, supersedes)`, `historical`, `legacy`, `earlier`, `previous` |
| FRAMES-REP105 | recorded | *base_link is at the drive-axle midpoint and axle height; base_footprint is on the floor*: `base_footprint`, `not`, `never`, `supersed (superseded, supersedes)`, `historical`, `legacy`<br>*base_footprint is on the floor under the drive-axle midpoint*: `not`, `never`, `supersed (superseded, supersedes)`, `historical`, `legacy`<br>*imu_link sits on the centreline away from motor magnetic fields*: `away`, `not`, `never`, `supersed (superseded, supersedes)`, `historical`, `legacy`<br>*the imu_link board is the TDK EV_ICM-42688-P; MIKROE-4237 is superseded*: `supersed (superseded, supersedes)`, `replac`, `historical`, `legacy`, `earlier`, `previous`, `no longer`, `was`, `instead of` |
| NEAR-FIELD-FRAMES | recorded | *the ToF cliff pitch is 10 degrees down, not 20*: `supersed (superseded, supersedes)`, `replac`, `previous`, `earlier`, `historical`, `instead of`, `was 20`, `from 20`<br>*the 10 degree ToF pitch is confirmed only by the bench test*: `bench`, `until` |
| BATTERY-PLACEMENT | recorded | *the battery is in two removable 4-cell trays in the rear side pockets*: `supersed (superseded, supersedes)`, `historical`, `previous`, `earlier`, `rev 18.1 to rev 18.6`<br>*the 8 LF105 cells are in two removable trays of 4 in the rear side pockets, joined by PWR-018; the single row is superseded*: `supersed (superseded, supersedes)`, `historical`, `previous`, `earlier`, `replac`, `was`, `no longer` |
| SPEED-CEILING | recorded | *1.5 m/s is a command ceiling, not an operating limit*: `ceiling`, `analytical`<br>*1.5 m/s is not an accepted operating speed*: `ceiling`, `analytical`, `not`<br>*the Build 1 base speed ceiling is 0.5 m/s until measured stop acceptance; there is no 0.3 m/s cap*: `no`, `not`, `supersed (superseded, supersedes)`, `historical`, `was`, `earlier`, `previous` |
| DRIVETRAIN | recorded | *the selected motor variant is ZLLG80ASM250-L-B*: no label; correct the line or add a decision-allow marker<br>*ZLTECH is the selected 2.0 drivetrain, not an option*: no label; correct the line or add a decision-allow marker<br>*brake ratings are recorded (ZLTECH 18 Oct 2026); the fail-safe behaviour still needs verification evidence*: `pending`, `F2A`, `verif`, `not yet`, `unverified` |
| RS485-NOT-IN-2-0 | recorded | *RS485 is not provisioned in 2.0*: `not used`, `no RS485`, `not provisioned`, `without`, `legacy`, `Gate A`, `removed`, `not in 2.0`<br>*CAN1 and CAN2 are dedicated; no upper-body serial link to the base*: no label; correct the line or add a decision-allow marker |
| BASE-CONTROLLER-GATES | recorded | *Teensy is the Gate A controller and the release fallback, not a bench target*: no label; correct the line or add a decision-allow marker<br>*the Gate A IMU is the MPU6500*: `would return`, `labeled`, `labelled`, `assumed`, `not a real`, `instead of`, `USE_MPU6050`, `driver`<br>*the 2.0 IMU board is the TDK EV_ICM-42688-P on SPI4; MIKROE-4237 is superseded*: `supersed (superseded, supersedes)`, `replac`, `historical`, `legacy`, `earlier`, `previous`, `no longer`, `was`, `instead of` |
| BASE-CONTROLLER-IO | recorded | *the base controller is the STM32H723ZG on the NUCLEO-H723ZG; label STM32H743 / NUCLEO-H743ZI2 material as superseded*: `supersed (superseded, supersedes)`, `legacy`, `historical`, `replaced`<br>*the ultrasonic sensors are four MaxBotix MB7060 on dedicated STM32 UARTs at 9600 8N1; no sensor I2C*: `supersed (superseded, supersedes)`, `legacy`, `historical`, `replaced`<br>*micro-ROS runs over UDP on Ethernet between MCU and Jetson; USB is for the bench only*: `bench`, `legacy`, `Gate A`, `Teensy`, `supersed (superseded, supersedes)`, `historical`<br>*the base has four MaxBotix MB7060 (edge holes) and two TF-Luna ToF cliff sensors (centre holes)*: `supersed (superseded, supersedes)`, `legacy`, `historical` |
| IMU-TOPIC-OWNERSHIP | recorded | *firmware publishes /imu/data_raw and the EKF reads it directly*: `host`, `filter (not unfiltered)`, `EKF`, `madgwick`, `must not`, `never`, `outdated`, `older revision(s)`, `Gate A`, `legacy`<br>*the EKF imu0 input is /imu/data_raw; there is no host IMU filter in 2.0*: no label; correct the line or add a decision-allow marker<br>*firmware must not publish filtered /imu/data*: no label; correct the line or add a decision-allow marker |
| CAMERAS | recorded | *the base camera is the Orbbec Gemini 336L*: `legacy`, `historical`, `previous`, `not used`, `replaced`<br>*the base camera tilts about 10 degrees up*: no label; correct the line or add a decision-allow marker<br>*the 2.0 base camera is the Orbbec Gemini 336L*: `legacy`, `Gate A`, `historical`<br>*the Gemini 336L up-tilt positions are 5, 10 and 15 degrees, baseline 10*: `supersed (superseded, supersedes)`, `historical`, `legacy`<br>*the base camera is not at 243 mm; base_camera_link is (0.387, 0, 0.046) from base_link*: `supersed (superseded, supersedes)`, `historical` |
| HEAD-CAMERA-IDENTITY | recorded | *the head camera is the Stereolabs ZED Mini, SKU ZED-121210*: `supersed (superseded, supersedes)`, `historical`, `legacy`, `replaced`, `not`<br>*the head-camera lens is 0.060 m (60 mm) ahead of the arm mount point*: `supersed (superseded, supersedes)`, `historical`, `was`<br>*the head-camera baseline pitch is 30 degrees down*: `supersed (superseded, supersedes)`, `historical`, `was` |
| POWER-RAILS | recorded | *there is no 12 V rail in 2.0*: `no 12`, `not`, `never`, `legacy`<br>*there is no 12 V rail in 2.0*: `legacy`, `Gate A` |
| DOCK-NO-CONTACTS | recorded | *2.0 docking has no dock contacts*: `no`, `not`, `without`, `3.0`, `never`<br>*no dock or charge pilot in 2.0*: `no`<br>*wireless charging belongs to 2.0, not 3.0*: `supersed (superseded, supersedes)`, `legacy`, `historical`, `removed`, `dropped`, `no longer`, `earlier`, `previous`, `v0.0.1` |
| DOCKING-NOT-CHARGING | recorded | *2.0 docking is positioning only*: `not`, `never`, `instead`, `non-charging`, `legacy`<br>*never report charging from a docking pose*: no label; correct the line or add a decision-allow marker<br>*docking success never establishes charging*: `not`, `never`, `does not` |
| TELEMETRY-NOT-SAFETY-EVIDENCE | recorded | `not`, `never`, `functional`, `no substitute` |
| SAFETY-PROCUREMENT | recorded | *the linked-auxiliary contactor is the Gigavac GX11CAC; ordering (BUY-32) is gated on the datasheet checks*: `not`, `unselected`, `open`, `EDM-STOP`, `GX11CAC`, `BUY-32`<br>*no single-channel or uncertified E-stop recommendation*: no label; correct the line or add a decision-allow marker<br>*CTL-004 is bench-only*: `bench-only`, `until`<br>*K1 and K2 are Gigavac GX11CAC contactors; automotive relays are not the 2.0 E-stop*: `supersed (superseded, supersedes)`, `legacy`, `historical`, `removed`, `dropped`, `no longer`, `earlier`, `previous`, `v0.0.1`, `not`, `never`, `Gate A`<br>*K1 and K2 are Gigavac GX11CAC contactors; label LEV100H material as superseded*: `supersed (superseded, supersedes)`, `legacy`, `historical`, `replaced`, `removed`, `dropped`, `no longer`, `earlier`, `previous`, `v0.0.1`<br>*the second E-stop is a Schneider XB4BS8445 with ZBE-102 on the moving adapter plate, not the OpenArm kit button*: `supersed (superseded, supersedes)`, `historical`, `was`, `replac`<br>*the second E-stop sits on top of the moving adapter plate, behind the arm post, button up; no longer on the static column*: `supersed (superseded, supersedes)`, `historical`, `was`, `replac`, `no longer`, `earlier`, `previous`, `not` |
| SAFETY-CHAIN-IO | recorded | `supersed (superseded, supersedes)`, `legacy`, `historical`, `replaced`, `removed`, `dropped`, `no longer`, `earlier`, `previous`, `v0.0.1`, `no`, `not`, `never`, `without`, `PNOZ` |
| ESTOP-SCOPE | recorded | `supersed (superseded, supersedes)`, `legacy`, `historical`, `removed`, `dropped`, `no longer`, `earlier`, `previous`, `v0.0.1`, `not`, `never`, `actuator` |
| RESET-BUTTON | recorded | `supersed (superseded, supersedes)`, `legacy`, `historical`, `removed`, `dropped`, `no longer`, `earlier`, `previous`, `v0.0.1`, `no`, `not`, `never`, `without` |
| CHARGING | recorded | *no metal within 20 mm of the receiver sides (plastic frame); 15 mm applies above the receiver only*: `supersed (superseded, supersedes)`, `historical`, `was`, `earlier`, `previous`, `replaced`<br>*the plug-presence switch PWR-020 is removed; charging is the TZBOT wireless path*: `supersed (superseded, supersedes)`, `legacy`, `historical`, `removed`, `dropped`, `no longer`, `earlier`, `previous`, `v0.0.1`, `no`, `not`, `without`<br>*the wired inlet PWR-019 and plug-presence switch PWR-020 are removed*: `supersed (superseded, supersedes)`, `legacy`, `historical`, `removed`, `dropped`, `no longer`, `earlier`, `previous`, `v0.0.1`<br>*manual charging through SB50 with the Daly 28.4 V / 20 A charger is available at any time, not bench only*: `supersed (superseded, supersedes)`, `legacy`, `historical`, `removed`, `dropped`, `no longer`, `earlier`, `previous`, `was`, `not` |
| SHARED-BASE | recorded | `existing`, `today`, `legacy`, `historical`, `replaced`, `supersed (superseded, supersedes)`, `not the design`, `current unit`, `manual`, `instruction` |
| EMBODIED-AI-REPO | recorded | `not`, `never`, `no longer`, `schema only`, `contract only`, `supersed (superseded, supersedes)` |
| PLATFORM-PIN | recorded | `not`, `never`, `supersed (superseded, supersedes)`, `historical` |
| BMS-FAULTS | recorded | `supersed (superseded, supersedes)`, `legacy`, `historical`, `removed`, `dropped`, `no longer`, `earlier`, `previous`, `v0.0.1`, `not`, `not used` |
| MAIN-PROTECTION | recorded | `supersed (superseded, supersedes)`, `legacy`, `historical`, `removed`, `dropped`, `no longer`, `earlier`, `previous`, `v0.0.1`, `no`, `not`, `without`, `instead of` |
| COMPUTE | recorded | *Jetson Orin is the 2.0 compute (variant A); label Raspberry Pi material as legacy*: `legacy`, `historical`, `removed`, `supersed (superseded, supersedes)`, `Gate A`, `previous`, `earlier`<br>*the Orin NX 16 GB is superseded; variant A is the Jetson Orin on the J401 carrier*: `supersed (superseded, supersedes)`, `historical`, `was`, `earlier`, `previous`, `replaced`, `legacy`<br>*variant A is the Jetson Orin on the J401 carrier; the Robotics 104 carrier of D-01 is superseded*: `(?:supersed\|replac\|was\|were\|earlier\|previous\|historical\|legacy\|not\|D-01\|rev ?20.[56])[^\n]{0,40}Robotics 104`, `Robotics 104[^\n]{0,40}(?:supersed\|replaced\|histor\|legacy\|D-01\|rev ?20.[56])`, `(?:item 29\|8 Nov 2026)[^\n]{0,60}Robotics 104`, `(?:vs\|versus).? (?:the )?(?:reComputer )?Robotics 104`, `GI-\d{3}`<br>*the compute variants A (Orin on J401) and B (AGX Thor) are never fitted, shown or counted together*: `never`, `not`, `(?-i:[Nn]o)`, `only one` |
| NAV-LIDAR | recorded | *the 2.0 navigation LiDAR is the RPLIDAR S3 (S3M1-R2); the Hokuyo UST-10LX was dropped*: `supersed (superseded, supersedes)`, `dropped`, `legacy`, `historical`<br>*the 2.0 navigation LiDAR is the RPLIDAR S3 (S3M1-R2); label RPLIDAR A1 material as legacy*: `legacy`, `Gate A`, `existing robot`, `historical`, `replaced`<br>*lidar_link is (0.330, 0, 0.124) from base_link, yaw pi, on the MMP.07 bracket with the 17.5 mm printed spacer*: `legacy`, `Gate A`, `supersed (superseded, supersedes)`, `historical` |
| RELEASE-MILESTONES | recorded | *the OpenAMRobot 2.0 final release is 18 December 2026*: `supersed (superseded, supersedes)`, `previous`, `earlier`, `historical`<br>*there is no v0.2 release; development cycle 2 ends 20 November 2026 with v2.0.0-rc.1, and v2.0.0 follows on 18 December 2026*: `supersed (superseded, supersedes)`, `historical`, `earlier`, `previous`<br>*development cycle 2 ends 20 November 2026 with v2.0.0-rc.1, not 13 November*: `supersed (superseded, supersedes)`, `historical`, `earlier`, `previous` |
| LIFT | recorded | *the lift is part of 2.0, verified in simulation; hardware build and acceptance in progress*: `supersed (superseded, supersedes)`, `historical`, `earlier`, `previous`, `no longer`, `rev 18.1 to rev 18.6`<br>*the fixed mast is no longer the baseline; the lift is part of 2.0*: `supersed (superseded, supersedes)`, `historical`, `earlier`, `previous`, `legacy`, `replace (replaced, replacement)`, `instead of`, `no longer`, `rev 18.1 to rev 18.6`<br>*the lift is not deferred to 3.0; it is part of 2.0*: `supersed (superseded, supersedes)`, `historical`, `earlier`, `previous`, `no longer`, `rev 18.1 to rev 18.6`<br>*the lift is the DOLD Hexalift V4 350 mm, BS-HM240G350530-MFF24*: `supersed (superseded, supersedes)`, `historical`, `earlier`, `previous`, `replac`, `legacy`, `rev ?18.[1-7]`<br>*the lift base plate has two fore-aft positions, centre and +50 mm*: `supersed (superseded, supersedes)`, `historical`, `earlier`, `previous`, `replac`, `no longer`, `rev ?18.[1-8]`<br>*the robot fixes the DOLD foot through the 260 x 30 mm tab holes; 224 x 40 mm is DOLD-internal*: `internal`, `supplier`, `DOLD-`, `supersed (superseded, supersedes)`, `historical`, `was`, `earlier`, `previous`, `replac`, `not` |
| ARM-MOUNT | recorded | *the upstream OpenArm body is not used; attach openarm_{side}_base_link to the lift carriage*: `not used`, `removed`, `upstream`, `no OpenArm body`, `supersed (superseded, supersedes)`, `historical`<br>*the column axis is 330 mm behind the front edge, x +0.060 at bp000 and +0.110 at bp050, not on the drive axle*: `supersed (superseded, supersedes)`, `historical` |
| CONFIG-IDS | recorded | *mast_id is replaced by the column, base_plate, head_pitch and base_tilt IDs*: `supersed (superseded, supersedes)`, `replac`, `historical`, `legacy`, `no longer`<br>*the head_pitch baseline is hp30*: `supersed (superseded, supersedes)`, `historical`, `was` |
| NO-SUSPENSION | recorded | `3.0`, `no`, `not fitted`, `without` |
| DRIVE-TRACK | open | not scanned until the decision is taken |
| UI-MANUAL-VELOCITY-INPUT | open | not scanned until the decision is taken |
| STATUS-VOCABULARY | recorded | `not`, `never`, `only`, `hardwired`, `STOPPED \(SOFTWARE\)` |
| STOP-SCOPE | recorded | *E-stop means only the hardwired buttons; the UI control is Stop (software), a functional stop*: `not`, `never`, `no`, `supersed (superseded, supersedes)`, `historical`<br>*Stop (software) covers base motion only today and is labelled base-only*: `target`, `planned`, `future`, `will`, `not`, `base[- ]only`<br>*Stop (software) is a functional stop, not a safety function*: `not`, `never`, `functional` |
| OPERATOR-PANEL | recorded | *the operator panel is the Getac ZX80, 8 inch, 1920 x 1200*: `supersed (superseded, supersedes)`, `replac`, `historical`, `earlier`, `previous`, `was`<br>*the ZX80 is portrait only on a fixed mount; no rotation and no landscape position*: `supersed (superseded, supersedes)`, `historical`, `not`, `no`, `was`, `never`, `no longer`, `earlier`, `previous`, `replac` |
| UI-GATE-A | recorded | `partial`, `A1`, `supersed (superseded, supersedes)`, `historical`, `was`, `6 Nov` |
| COMPONENT-AVAILABILITY | recorded | `option`, `alternative`, `second[- ]source`, `not`, `never`, `supersed (superseded, supersedes)`, `historical` |
| WIRING-ROUTING | recorded | *no cable or busbar runs in the slot between the panel upper edges and the cover*: `no`, `not`, `never`, `keep[- ]out`, `supersed (superseded, supersedes)`, `historical`, `was` (in the same sentence as the finding)<br>*no cable lies on or over a panel upper edge*: `no`, `not`, `never`, `supersed (superseded, supersedes)`, `historical`, `was` (in the same sentence as the finding) |
| TABLET-MOUNT | recorded | *the ZX80 is portrait only on a fixed mount; no rotation and no landscape position*: `supersed (superseded, supersedes)`, `historical`, `not`, `no`, `was`, `never`, `no longer`, `earlier`, `previous`, `replac`<br>*the tablet position is a mount setting, not a configuration ID*: `not`, `never`, `supersed (superseded, supersedes)`, `historical` |
| STOP-RELEASE | recorded | `not`, `never`, `no`, `new goal`, `operator` |
| UI-LINK-LOSS | recorded | `not`, `never`, `no` |
| UPPERBODY-CONTROLLER | recorded | *the SICK IME12-04BNSZC0S stop sensors are NPN, normally open, 10 to 30 V*: `supersed (superseded, supersedes)`, `historical`, `was`, `not`, `earlier`, `previous`, `wrong`<br>*the lift is driven by CTL-017, a separate upper-body controller on CAN3*: `supersed (superseded, supersedes)`, `historical`, `was`, `not`, `earlier`, `previous` |
| MASS-LEDGER | recorded | `not`, `no`, `estimate`, `ledger`, `until`, `pending`, `to be`, `wait` |
| COLOUR-SCHEME | recorded | *the colour scheme of 14 Dec 2026 is the target look; it enters the drawings and the BOM with the next hardware run*: `not`, `next`, `never`<br>*no paint code is chosen for the colour scheme of 14 Dec 2026; give sRGB values only*: `supersed (superseded, supersedes)`, `historical`, `old`, `earlier`, `previous`, `was`, `not`, `rev23` |
| COMPUTE-FUSE | recorded | *the compute fuse ratings (10 A variant A, 15 A option B) are proposed; the electrical owner confirms them*: `not`, `(?-i:[Nn]o)`, `proposed`, `open`, `pending`, `until`, `to be`, `to confirm`, `unconfirmed` (in the same sentence as the finding)<br>*one compute fuse position F-CMP serves both variants*: `not`, `never`, `(?-i:[Nn]o)`, `instead of`, `was`, `earlier`, `previous` |
| COMPUTE-FUSE-RATINGS | open | not scanned until the decision is taken |
| ELECTRONICS-BRIDGE | recorded | *the bridge ELB-01 rev L stands 135 mm clear; 130.8 mm is rev22*: `was`, `rev ?22`, `rev ?J`, `supersed (superseded, supersedes)`, `earlier`, `previous`, `historical`, `replac`, `old`, `from 130.8`, `130.8 ?mm (?:to\|->\|→)` (in the same sentence as the finding)<br>*the bridge is ELB-01 rev L; rev J is rev22 and rev K was withdrawn*: `was`, `rev ?22`, `supersed (superseded, supersedes)`, `earlier`, `previous`, `historical`, `replac`, `withdrawn`, `never published`, `old` (in the same sentence as the finding) |
| LIDAR-MOUNT | recorded | `removed`, `supersed (superseded, supersedes)`, `dropped`, `no longer`, `historical`, `earlier`, `previous`, `replac`, `was`, `were`, `not`, `(?-i:[Nn]o)`, `without`, `rev ?2[0-2]`, `gone` (in the same sentence as the finding) |
| COMPUTE-OPTION-B-PANEL | recorded | *option B sits on the printed lower panel LWP-01; THB-01, THB-02 and DDH-01 are removed*: `removed`, `supersed (superseded, supersedes)`, `dropped`, `no longer`, `historical`, `earlier`, `previous`, `replac`, `was`, `were`, `not`, `(?-i:[Nn]o)`, `without`, `rev ?2[0-2]` (in the same sentence as the finding)<br>*the Thor of option B sits on the lower panel LWP-01; cartridge ELP-L carries variant A*: `not`, `never`, `instead` |
| LIFT-BASE-JOINT | recorded | *the lift base joint uses 4 x ISO 4762 M8 x 25 with wedge-locking washers*: `removed`, `supersed (superseded, supersedes)`, `no longer`, `historical`, `earlier`, `previous`, `replac`, `was`, `were`, `not`, `(?-i:[Nn]o)`, `rev ?22` (in the same sentence as the finding)<br>*18 Nm on the lift base joint is a proposed torque until the joint test*: `not`, `proposed`, `until`, `pending`, `to be` (in the same sentence as the finding) |
| HARNESS-PRELIMINARY | recorded | *the rev23 harness is preliminary (rev22 cable numbers, per variant), not confirmed by the electrical owner*: `not`, `(?-i:[Nn]o)`, `preliminary`, `until` (in the same sentence as the finding)<br>*the preliminary harness is released without holds*: `not`, `no longer`, `without`, `was` |
| REV23-BASELINE | recorded | *rev22 stays as the baseline and rev23 is released as a whole*: `not`, `never`, `(?-i:[Nn]o)` (in the same sentence as the finding)<br>*rev23 is documents and CAD only; nothing is built, assembled or powered*: `not`, `never`, `(?-i:[Nn]o)`, `nothing`, `before`, `until`, `once`, `when`, `to be` (in the same sentence as the finding) |
| STOP-CIRCUIT-REV23 | open | not scanned until the decision is taken |
| CONNECTOR-TYPES | open | not scanned until the decision is taken |
| REAR-TOWER-TERMINALS | open | not scanned until the decision is taken |
| BATTERY-RESTRAINT | open | not scanned until the decision is taken |
<!-- END ACCEPTED WORDS -->

## Approved public contacts

Public files (`docs/`, `assets/`, every `README.md` and any path containing `public`) carry no
personal contact data and no prices. The public-extract check accepts only these kinds of
contact, each listed with its reason in
[public-extract-allowlist.yaml](public-extract-allowlist.yaml):

| Kind | What is accepted | Where |
|---|---|---|
| Organisation | Any address on the `botshare.ai` domain. Lookalike domains are still flagged. | Anywhere |
| Contributors and maintainers | An address on a `Signed-off-by:` or `Co-authored-by:` line, and any address in `CONTRIBUTORS.md`, `MAINTAINERS.md` or `maintainers.yaml`. Publication is agreed through the DCO, the CLA and the contributor privacy notice. | Anywhere |
| Supplier role addresses | An address whose name part is a role: `sales`, `info`, `support`, `service`, `contact`, `export`, `trade`, `office` or `marketing`, optionally followed by digits (for example `trade26@`). An address that names a person is still flagged. | `datasheets/` only |
| Third-party licence notices | The author address on a copyright, licence or `@author` line of third-party code, which must stay to preserve provenance. | Notice lines only |

**Prices are never public**, except the approved organisation pricing (the sponsorship tiers
and robot offerings on this organisation's README and profile). Supplier prices, quotes and
price lists are removed, never allowlisted.

**To request a new entry**, open an issue that names the file, the exact text and why it must
be public. The docs owner decides entries for published pages; the platform lead decides
entries about company or commercial information. Until the entry is merged, the finding
stays.

## Run it locally in one command

From a checkout of `openAMRobot/.github`, next to the repository you want to check:

```bash
python3 -m pip install --user PyYAML   # once, if PyYAML is missing
python3 tools/watchdog.py --root ../openamrobot-docs
```

It runs decisions of record, public extract, shared agent rules (according to
`rollout/repositories.yaml`; a missing AGENTS.md is a finding unless the entry is exempt),
workflow policy and decision freshness, prints each finding with its fix, then a
summary table. Exit status: 0 clean, 1 findings, 2 a configuration or usage error. Useful
options:

- `--report-only`: never fail on findings (exit 0), for a first look.
- `--repository NAME`: the repository name, if the folder has another name.
- `--json FILE` and `--markdown FILE`: machine-readable and Markdown output.

PR evidence and verify.sh run on their own: `python3 tools/check_pr_evidence.py --help` and
`bash rollout/verify.sh <repository path>`.

## In CI

- **In a repository's pull requests**, the reusable workflow
  [repository-quality-reusable.yml](.github/workflows/repository-quality-reusable.yml) runs the
  same checks. With `harness_warn: true` every finding is a warning and the job never fails.
  With `harness_checks: true` a finding in a changed file fails the pull request. Findings
  appear inline in the pull request diff, and the job summary shows a table grouped by
  decision.
- **Across the organization**, [watchdog-org-scan.yml](.github/workflows/watchdog-org-scan.yml)
  runs every Thursday at 14:00 Berlin time (`Europe/Berlin`, so it follows daylight saving
  time) and on demand. It clones every repository in
  [rollout/repositories.yaml](rollout/repositories.yaml) on its default branch and writes one
  summary plus JSON/Markdown artifacts. Findings do not fail the scan, but a clone or checker
  failure is reported as **BLOCKED** and fails the job after the report is written.
- **GitHub issue control surface:** by default the scan keeps one central issue,
  "[watchdog] Organization dashboard", in `openAMRobot/.github`. It lists every active group
  (repository, check, group, finding count, owner and file links) and every repository whose
  scan was blocked. With per-group issues turned on (see [Watchdog issue mode](#watchdog-issue-mode)),
  it also keeps one deduplicated issue per group. Issues are assigned to
  `BotshareAI` when GitHub permits assignment and always mention `@BotshareAI`; public issue
  text redacts URLs, email addresses and credential-shaped values. Repeated evidence is not
  posted repeatedly. When a finding disappears, the Watchdog comments that it is no longer
  detected and leaves closure to the human owner. If the same finding returns after closure, the Watchdog reopens the issue and posts the new observation.
- The workflow has `contents: read` and `issues: write` only. It reads product repositories
  anonymously, writes only issues in the harness repository, never edits `decisions.yaml`,
  never pushes a branch, never opens a pull request, and never uses AI. The platform lead
  updates the ground truth through a normal reviewed PR.

## GitHub-native operating loop

The weekly loop is deliberately split at the ground-truth boundary:

1. The Thursday Action scans all repositories listed in `rollout/repositories.yaml`.
2. The Action updates the central dashboard in `openAMRobot/.github`. In `groups` mode it also
   writes or updates one issue per active group.
3. Each dashboard row, and each group issue in `groups` mode, identifies the repository commit,
   exact location, owner role, reason and fix. It is a textual signal, not a safety or release
   acceptance.
4. A due decision appears on the dashboard as a `decision-review` row (and as its own
   `decision-review` issue in `groups` mode). The platform lead confirms the controlling
   source and either extends the review window or starts a source-first change.
5. The platform lead updates `decisions.yaml` in a normal reviewed PR. The Watchdog never
   guesses a new value and never edits the register itself.
6. The next run verifies the fixing PR's result. Human owners close issues only after review.

The dashboard is the durable weekly record. Its `Shared rules` column distinguishes
`required/pass`, `required/drift`, `required/missing`, `exempt` and legacy `not enrolled`;
`not enrolled` is rollout status, not a contradiction, and an exemption is a governance
decision, not a clean adoption result. The uploaded
JSON artifacts preserve the exact repository SHAs and evidence used by the run.

### Incomplete scans

The organization scan fails closed. A result is only called complete when every repository in
[rollout/repositories.yaml](rollout/repositories.yaml) was scanned.

- **BLOCKED** means one repository was not scanned: it could not be cloned, `tools/watchdog.py`
  failed, its report could not be read or enriched, or no report was produced for it. The
  reason is shown next to the repository.
- **INCOMPLETE** means the run as a whole did not cover every repository. The job summary
  heading then says "INCOMPLETE: N of M repositories scanned" instead of "COMPLETE", and the
  dashboard issue opens with a "Scan INCOMPLETE" banner. If the repository list itself cannot
  be read, the scan stops and the dashboard is not overwritten; only an INCOMPLETE notice is
  posted.
- The job is red whenever a repository is BLOCKED or the scan is INCOMPLETE.
- A missing repository is never treated as clean. Its findings from an earlier run stay on the
  dashboard as "last known", and its existing issues are not marked as no longer detected. Only
  a repository that was actually scanned can clear its own findings.

### Watchdog issue mode

The repository variable `WATCHDOG_ISSUE_MODE` in `openAMRobot/.github` decides which issues the
organization scan writes:

| Value | What the scan writes |
|---|---|
| not set (default), or `dashboard` | Only the single "[watchdog] Organization dashboard" issue, edited in place when its content changes. It lists every active group and every scan-blocked repository. No other issue is opened, commented on or reopened. |
| `groups` | The dashboard, plus one deduplicated issue per active group (finding group, decision review, blocked scan), with the comment, reopen and "no longer detected" behaviour described above. |

Any other value stops the sync step with an error instead of guessing. Scan-blocked
repositories appear on the dashboard in both modes.

**To turn on per-group issues:** in `openAMRobot/.github`, open Settings, then Secrets and
variables, then Actions, then Variables, and add the repository variable `WATCHDOG_ISSUE_MODE`
with the value `groups`. The next Thursday run (or a manual run of the workflow) uses it. To go
back, delete the variable or set it to `dashboard`; issues that already exist stay as they are.

**Who decides:** the platform lead decides when to switch to `groups`, for example once the
first repositories have finished rollout and their owners are ready to work from one issue per
group. Until then the dashboard alone keeps the organization view in one place.

### Daily report

[watchdog-daily.yml](.github/workflows/watchdog-daily.yml) runs at 04:41 UTC, Monday to Friday,
and on demand. `tools/watchdog_daily.py` reads the GitHub REST API (no clone, no AI) for every
repository in [rollout/repositories.yaml](rollout/repositories.yaml): the latest conclusion per
workflow on the default branch over 7 days and the 7-day green rate, open pull requests (age,
draft, last update, author), open issues labelled `rc.1` or titled `[rc.1]`, and pull requests
and issues with no update for 14 days. It writes `daily.json` and a `daily.md` of at most 60
lines (changes since the previous run first), uploads both as the `watchdog-daily` artifact, and
replaces only the "Daily" section of the dashboard issue; the Thursday scan keeps that section
when it rewrites the dashboard. A repository it cannot read is "not measured", never clean, and
the run is INCOMPLETE and red. To stop it: Actions, Watchdog daily, Disable workflow. An optional
AI summary of `daily.json` is design only (rollout/workflows/SETUP.md, section 9).

## Agent-rules adoption policy

`rollout/repositories.yaml` is the authoritative enrollment manifest. Every entry declares `agent_rules: required` or `agent_rules: exempt`. An exempt entry must include `agent_rules_reason`; the Watchdog reports the exemption explicitly. It never treats a missing AGENTS.md as clean merely because the file is absent.

## Adopting it in a repository

The full steps are in [rollout/README.md](rollout/README.md). In short, one pull request per
step, each merged by the repository owner:

- [ ] **Pilot first:** `openamrobot-interfaces` completes every step before any other repository starts.
- [ ] (a) Copy the shared agent rules into `AGENTS.md`; `CLAUDE.md` contains only `@AGENTS.md`; add `STATE.md`.
- [ ] (b) Pin the reusable workflow and `harness_ref` to one harness commit SHA.
- [ ] (c) Turn on warn-only (`harness_warn: true`); fix or label the findings until a run on main is green.
- [ ] (d) Turn on enforcing (`harness_checks: true`).
- [ ] (e) The repository's ruleset requires the check.

Only after step (e) does a finding block a merge.

## Status of the AI workflows

The example AI workflows in `rollout/workflows/` (docs sync, weekly audit, monthly retro) are
**design only**. They stay inactive until the founder writes an explicit approval comment on
[issue #43](https://github.com/openAMRobot/.github/issues/43) after its activation evidence
(harness/README.md "Activation"); closing #43 is not authorization by itself. The Watchdog
itself uses no AI.

## FAQ

**I think a finding is a false positive.** First check whether the line really reads as the
current decision to a newcomer. If it is history, label it (see the table). If it is
genuinely correct and no label fits, open an issue labelled `harness` with the file, line and
finding. The CI owner fixes the pattern in this repository with a regression test. Do not
change the check in your own pull request.

**A decision changed.** The register is updated in one reviewed pull request, and the
Watchdog then reports every line that still shows the old value. Fix them in your repository,
or label them as history.

**A value is still open.** Entries with status `open` are not scanned. Write "open" or
"to be decided" and do not invent a value. The register entry says who decides it.

**Who do I ask?** The owner role of the check in the table above. Roles and their people are
in [maintainers.yaml](maintainers.yaml). For a decision, ask the role named in its `owner`
field.
