# OpenAMRobot: Open Embodied AI & Mobile Manipulation Ecosystem

OpenAMRobot is an open, modular, and affordable embodied AI robotics ecosystem initiated, operated, and controlled by **Botshare LTD** (Cyprus Company ID HE479056).

### New: OpenAMRobot 2.0 with OpenArm 2.0

An open-source mobile base with a 350 mm lift and two [OpenArm](https://github.com/enactic/openarm) 2.0 arms, combined in one URDF with MoveIt and Gazebo.

**[Explore the 3D model](https://docs.openamrobot.ai/assets/roadmap/robot.html)** · **[Combined model (URDF, MoveIt, Gazebo)](https://github.com/openAMRobot/openamr-upperbody-sw)** · **[See the roadmap](https://docs.openamrobot.ai/assets/roadmap/)** · **[Pre-order and packages](https://botshare.ai/openamrobot?utm_source=github&utm_medium=org#products)**

> [!IMPORTANT]
> ### Pre-order OpenAMRobot 2.0 at founder prices
> DIY kits and assembled robots: **20% off until 31 December 2026**. List prices from 1 January 2027. Full payment, price locked, first dispatch April 2027.
>
> **[See packages and pre-order on botshare.ai →](https://botshare.ai/openamrobot)**

Prices, packages and pre-orders: https://botshare.ai/openamrobot

<img src="nvidia-inception.jpg" alt="Botshare LTD is a member of the NVIDIA Inception Program" height="70"/>

> [!TIP]
> ### Join the team: we are looking for contributors
> OpenAMRobot is built in the open by engineers from six countries, and the whole robot already runs in simulation. Start on your laptop today, grow into owning a module, and build your own team around it.
>
> **[Pick one of ten tracks →](https://botshare.ai/contribute)** · **[Good first issues →](https://github.com/search?q=org%3AopenAMRobot+label%3A%22good+first+issue%22+state%3Aopen&type=issues)** · **[Contributing guide →](https://github.com/openAMRobot/.github/blob/main/CONTRIBUTING.md)**

## Join the team

OpenAMRobot 2.0 is an open-source dual-arm mobile manipulator that customers order and use. We build it in the open, and we want more engineers, researchers and students on board. Join a module team, or take ownership of a module and build your own team around it.

**Why people join**

- **Real robot, real users.** Your code runs on a robot people buy, not on a demo that ends with the semester.
- **Your name on the work.** Contributors are credited on the [Team page](https://botshare.ai/team), in release notes and in the repository history. Ask us for a reference.
- **A portfolio that speaks.** Merged pull requests in ROS 2, Isaac Sim, MuJoCo, firmware or CAD, reviewed by senior engineers.
- **Learn from people who build robots.** Code reviews, design reviews and weekly calls with engineers who have taken robots from idea to market.
- **Ownership, not tickets.** Start with one issue, then own a feature, then a module, then lead the team around it.
- **Hackathons and the core team.** Join our [Berlin hackathons](https://botshare.ai/hackathon) and the build crew. Most of today's team started as contributors.

**Ten tracks, all active now**

| Track | What you will work on | Repository |
|---|---|---|
| **1. Simulation and digital twins** | Gazebo, MuJoCo, Isaac Sim and Isaac Lab models of the whole robot, and digital twins of customer sites in the cloud. Every new skill starts here. | [openamr-platform-sw](https://github.com/openAMRobot/openamr-platform-sw) · [openamr-upperbody-sw](https://github.com/openAMRobot/openamr-upperbody-sw) |
| **2. Robot learning and embodied AI** | Synthetic demonstrations, LeRobot datasets, imitation learning, reinforcement learning and VLA policies such as NVIDIA GR00T. | [openamrobot-embodied-ai](https://github.com/openAMRobot/openamrobot-embodied-ai) |
| **3. Perception and computer vision** | Multi-camera calibration, depth, object detection and pose estimation for grasping. | [openamr-platform-sw](https://github.com/openAMRobot/openamr-platform-sw) · [openamrobot-embodied-ai](https://github.com/openAMRobot/openamrobot-embodied-ai) |
| **4. Manipulation** | Two OpenArm 2.0 arms on a 350 mm lift: MoveIt 2, whole-body coordination, grippers and tools. | [openamrobot-manipulation](https://github.com/openAMRobot/openamrobot-manipulation) · [openamr-upperbody-sw](https://github.com/openAMRobot/openamr-upperbody-sw) |
| **5. Navigation and ROS 2** | Nav2, localization, sensor fusion and the interfaces that hold the robot together. | [openamr-platform-sw](https://github.com/openAMRobot/openamr-platform-sw) · [openamrobot-interfaces](https://github.com/openAMRobot/openamrobot-interfaces) |
| **6. Firmware and embedded** | STM32 controllers, CAN and CANopen drives, micro-ROS, the lift and the sensors, tested in the Renode emulator. | [openamr-platform-fw](https://github.com/openAMRobot/openamr-platform-fw) · [openamr-upperbody-fw](https://github.com/openAMRobot/openamr-upperbody-fw) |
| **7. Electronics** | Power distribution, wiring, the harness and the electronics BOM of a robot that ships. | [openamr-platform-hw](https://github.com/openAMRobot/openamr-platform-hw) · [openamr-upperbody-hw](https://github.com/openAMRobot/openamr-upperbody-hw) |
| **8. Mechanical and chassis design** | Chassis, lift mounting, docking, enclosures, CAD and the URDF that simulation uses. | [openamr-platform-hw](https://github.com/openAMRobot/openamr-platform-hw) |
| **9. Operator UI** | The web app operators use to drive, teach and monitor the robot. | [openamrobot-ui](https://github.com/openAMRobot/openamrobot-ui) |
| **10. QA, DevOps and documentation** | CI, tests, releases, AI-assisted code review and the docs new users read first. | [openamrobot-release](https://github.com/openAMRobot/openamrobot-release) · [openamrobot-docs](https://github.com/openAMRobot/openamrobot-docs) |

**How to start**

1. Pick a track and open its repository. Most tracks start in simulation, no hardware needed.
2. Read the [contributing guide](https://github.com/openAMRobot/.github/blob/main/CONTRIBUTING.md) and take a [good first issue](https://github.com/search?q=org%3AopenAMRobot+label%3A%22good+first+issue%22+state%3Aopen&type=issues), or propose your own idea.
3. Open a draft pull request. A maintainer answers within two working days.
4. Keep going: own a feature, then a module, then lead its team.

More on every track: **[botshare.ai/contribute](https://botshare.ai/contribute)**

---

The project began as an autonomous dual-arm mobile robot platform and is now evolving toward a full-cycle infrastructure for:

- mobile manipulation
- teleoperation
- imitation learning
- embodied AI research
- human-centered robot policy training
- and AI-driven robotics development

OpenAMRobot combines:

- autonomous mobile robotics
- dual-arm manipulation
- a lift for the arms for OpenAMRobot 2.0: the combined model including the lift is implemented and verified in simulation; physical hardware build and acceptance are in progress (release gates still open). DOLD Hexalift V4 350 mm, shoulder 1000 to 1350 mm, lift base plate centre or +50 mm, arm profile 180 mm ahead of the column axis
- AI-based perception
- wearable embodied AI data collection
- ROS 2 software infrastructure
- embedded firmware
- simulation and navigation systems
- teleoperation and policy training pipelines
- and modular edge AI architectures

into a flexible, scalable, and research-oriented robotics ecosystem.

![Dual-arm Mobile Robot vision](https://github.com/openAMRobot/openamr/blob/main/docs/hardware/pictures/OpenAMRobot_AI_ecosystem.png)

The platform is designed not as a fixed product, but as an open and extensible infrastructure that can be adapted for:

- industrial automation
- embodied AI research
- logistics and warehouse robotics
- grocery and retail order picking (one of our first demonstration use cases)
- educational platforms
- teleoperation systems
- human-robot collaboration
- and next-generation autonomous robotic applications.

OpenAMRobot focuses on building affordable and reproducible robotics infrastructure while reducing dependence on closed proprietary ecosystems and vendor lock-in.

![Dual-arm Mobile Robot vision](https://github.com/openAMRobot/openamr/blob/main/docs/hardware/pictures/OpenAMR_10.png)

Our mission is to make advanced mobile robotics accessible by providing high-quality, open-source, production-oriented designs that help SMEs, entrepreneurs, researchers, students, and robotics specialists build reliable and affordable autonomous robots without reinventing foundational technology.

---
## Commercial Availability

OpenAMRobot is available as:

- Open-source software
- DIY development kit
- Fully assembled mobile robot
- Dual-arm Embodied AI platform
- Custom engineering project
- OEM platform

# Commercial Options

OpenAMRobot 2.0 is open for pre-order at founder prices until 31 December 2026. Prices in EUR, excluding VAT, Berlin time. List prices apply from 1 January 2027.

| Package | List | Founder price, 20% off until 31 Dec 2026 |
|---|---:|---:|
| **DIY Mobile Platform kit**: complete OpenAMRobot 2.0 base as a parts kit, assembled by you | €6,000 | **€4,800** |
| **Assembled Mobile Platform**: the same base, assembled and tested in Berlin | €7,500 | **€6,000** |
| **DIY OpenArm-Ready Platform kit**: base and lift, ready for your OpenArm 2.0 arms | €7,915 | **€6,330** |
| **Assembled OpenArm-Ready Platform** | €9,060 | **€7,250** |
| **DIY OpenArm-Ready Platform kit with Getac ZX80** | €9,815 | **€7,850** |
| **Assembled OpenArm-Ready Platform with Getac ZX80** | €10,960 | **€8,770** |
| **DIY Dual-Arm Manipulator kit**: base, lift and two OpenArm 2.0 arms, assembled by you | €15,100 | **€12,080** |
| **Assembled Dual-Arm Manipulator**: assembled and tested in Berlin | €17,100 | **€13,680** |
| **DIY Dual-Arm Manipulator kit with Getac ZX80** | €16,300 | **€13,040** |
| **Assembled Dual-Arm Manipulator with Getac ZX80** | €18,300 | **€14,640** |
| **Premium Embodied AI Kit**: assembled dual-arm robot with the AI pipelines | €23,500 | **€18,800** |
| **Premium Embodied AI Kit with OpenArm KER leader set** | €28,500 | **€22,800** |

Battery, wireless charger and delivery are not included. Prices changed on 6 December 2026 because the NVIDIA computers used on board became more expensive. Prices may vary with the cost of NVIDIA components. Orders already paid keep their price.

**[Pre-order on botshare.ai →](https://botshare.ai/openamrobot#prices)** · Full payment, price locked, first dispatch April 2027. Refund rules, delivery and VAT are in the [pre-order FAQ](https://botshare.ai/openamrobot#faq).

OpenAMRobot 2.0 is designed for the TZBOT WCM-500-24 wireless charger, which is not included in these packages; every package includes a Daly charger for manual charging. Batteries are not included; each robot is built for the specified LiFePO4 pack, sourced locally by the buyer. Delivery is at the buyer's cost.

### Premium Embodied AI Training Kit

A complete Physical AI development and deployment platform designed to enable **domain experts - not robotics engineers - to teach robots new tasks by demonstration**.

The kit combines the assembled dual-arm robot (two OpenArm 2.0 arms), the OpenArm KER leader set for teleoperation, and the software and AI pipelines required for:

- teleoperation and human task demonstration;
- demonstration recording and dataset collection;
- dataset management and preparation;
- imitation learning and VLA-based training workflows;
- simulation and evaluation;
- deployment of trained robot policies;
- human correction and intervention;
- iterative task improvement and validation.

The objective is to move from conventional robot programming toward a simpler workflow:

**Demonstrate → Learn → Evaluate → Correct → Deploy**

> **The robot is the hardware platform. The product is the ability for a domain expert to teach it a new task.**

> **Note:** Advanced AI capabilities are under active development and will be introduced progressively as the OpenAMRobot Physical AI stack matures. Exact hardware, software capabilities, integration scope, and pricing depend on the application.

> **Note:** Prices are indicative starting prices for standard configurations. Final pricing depends on hardware options, sensors, robotic arms, computing platform, manufacturing location, and customization requirements.

If you are interested in purchasing a platform or discussing your requirements, please contact us - info@botshare.ai.

## Engineering & Customization Services

Beyond the open-source platform, we help startups, SMEs, research laboratories, and enterprises develop custom robotic solutions based on OpenAMRobot.

Our services include:

- Robotics architecture and system design
- Hardware and electronics development
- PCB design and embedded firmware
- ROS 2 software development
- AI and computer vision integration
- Mechanical design and CAD
- Simulation and digital twins
- Autonomous navigation
- Mobile manipulation
- Product development
- Rapid prototyping
- Manufacturing support
- Corporate training and technical workshops

Whether you need a custom mobile robot, a proof of concept, or a complete production-ready solution, our engineering team can help accelerate your development.

Fixed-scope offers (Technical Review, Engineering Sprint, Discovery Workshop, Build Partner and Platform packages, monthly support): **[botshare.ai/services →](https://botshare.ai/services)**

---
## 🎥 Demo (release v0.0.1)

[![Watch the OpenAMRobot demo](https://img.youtube.com/vi/i6PCJFTgUF8/maxresdefault.jpg)](https://youtu.be/i6PCJFTgUF8)

▶️ **Click the image to watch the demo**

> [!NOTE]
>
> Download the complete product release (Hardware + Software + Firmware + UI + Documentation) here:
>
> **https://github.com/openAMRobot/openamrobot-release/releases/latest**

---

> [!IMPORTANT]
> ## OpenAMRobot Ecosystem Architecture
>
> OpenAMRobot is transitioning from a monolithic repository structure into a modular robotics ecosystem focused on:
>
> - maintainability
> - scalability
> - interoperability
> - contributor onboarding
> - long-term open-source collaboration
> - simulation-first robotics development
>
> ![OpenAMRobot Ecosystem](https://github.com/openAMRobot/openamr/blob/main/docs/hardware/pictures/OpenAMRobot_ecosystem.png)
>

## Ecosystem Repository Structure

```
openAMRobot/
│
├── .github/                  # org-wide config & community health files
│
├── openamrobot-manifest      # workspace manifest: which repos + which versions
├── openamrobot-interfaces    # shared ROS 2 msgs/services/actions + device.yaml schema
├── openamrobot-comm          # comm protocols, middleware, transport
├── openamrobot-ui            # operator UI, dashboards, Device Package panels
├── openamrobot-manipulation  # arm framework + arms (OpenArm 2.0 primary, LeRobot SO-101 fixture)
├── openamrobot-docs          # central docs, onboarding, compatibility
├── openamrobot-release       # frozen, versioned product snapshots
│
├── openamr-platform-sw       # AMR ROS 2: sim, nav2, docking, control, drivers, perception
├── openamr-platform-fw       # AMR firmware: motor/sensor bridges, safety I/O
├── openamr-platform-hw       # AMR mechanical, electrical, CAD, BOM
├── openamr-upperbody-sw      # arm + lift (verified in simulation), MoveIt, bringup
├── openamr-upperbody-fw      # end-effector, safety I/O
├── openamr-upperbody-hw      # lift (hardware build in progress), plates, wiring, BOM

```

## Active Core Repositories

| Repository | Purpose |
|---|---|
| [`openamr-platform-sw`](https://github.com/openAMRobot/openamr-platform-sw) | ROS 2 software: simulation, navigation, docking, drivers, perception, bringup |
| [`openamr-platform-fw`](https://github.com/openAMRobot/openamr-platform-fw) | Embedded firmware, microcontroller systems, motor interfaces, hardware communication |
| [`openamr-platform-hw`](https://github.com/openAMRobot/openamr-platform-hw) | CAD, chassis, electrical, BOMs, manufacturing files, mechatronics |
| [`openamr-upperbody-sw`](https://github.com/openAMRobot/openamr-upperbody-sw) | Arm + lift (combined model verified in simulation; hardware build and acceptance in progress), MoveIt on the combined model, bringup |
| [`openamr-upperbody-fw`](https://github.com/openAMRobot/openamr-upperbody-fw) | End-effector, upper-body safety I/O |
| [`openamr-upperbody-hw`](https://github.com/openAMRobot/openamr-upperbody-hw) | Lift (physical hardware build and acceptance in progress), mounting plates, wiring, BOM |
| [`openamrobot-manipulation`](https://github.com/openAMRobot/openamrobot-manipulation) | Arm framework: manipulation server, Device Package format, arms (OpenArm 2.0 primary, LeRobot SO-101 fixture) |
| [`openamrobot-interfaces`](https://github.com/openAMRobot/openamrobot-interfaces) | Shared ROS 2 messages, services, actions, schemas, interface contracts |
| [`openamrobot-comm`](https://github.com/openAMRobot/openamrobot-comm) | APIs, middleware, telemetry, transport protocols, interoperability |
| [`openamrobot-ui`](https://github.com/openAMRobot/openamrobot-ui) | Operator interfaces, dashboards, visualization, user-facing apps |
| [`openamrobot-docs`](https://github.com/openAMRobot/openamrobot-docs) | Central documentation, onboarding, tutorials, safety, compatibility |

## Legacy Repositories

These repositories are preserved for historical context, migration support, forks, and compatibility reference. Active development targets the modular ecosystem repositories above. Repositories explicitly marked **archived** by GitHub are read-only.

- [`OpenAMR_UI_dev`](https://github.com/openAMRobot/OpenAMR_UI_dev) — archived; superseded by `openamrobot-ui`
- [`OpenAMR_UI_package`](https://github.com/openAMRobot/OpenAMR_UI_package) — archived; superseded by `openamrobot-ui`
- [`Botshare_docs`](https://github.com/openAMRobot/Botshare_docs) — legacy documentation source; superseded by `openamrobot-docs`
- [`openamr`](https://github.com/openAMRobot/openamr): legacy monorepo retained for historical reference
- [`EOD-robot`](https://github.com/openAMRobot/EOD-robot) — archived legacy EOD variant
>
> Active development should target the modular ecosystem repositories listed above.

---

## OEM & Partnership Opportunities

We welcome collaboration with:

- Robotics startups
- Universities
- Research institutes
- System integrators
- Industrial automation companies
- Manufacturing partners

Potential collaboration models include:

- OEM manufacturing
- White-label platforms
- Joint product development
- Technology transfer
- University education programs
- Industrial pilot projects

---

## Project Aim

While maintaining its original goals of accessibility and modularity, OpenAMRobot is evolving toward human-centric mobile robotics.

The platform emphasizes:

- shoulder-to-shoulder collaboration with human operators
- operator-in-the-loop control
- task handover
- assistance-oriented robotics
- modular automation systems

rather than isolated or rigid automation.

Robotic arm integration and height-adjustable linear actuators are treated as enabling components that allow the robot to adapt ergonomically to different tasks, workstations, and human collaborators.

The platform bridges:

- real-world deployment
- research
- education
- AI robotics
- industrial automation
- embodied AI experimentation

while addressing practical automation challenges in:

- manufacturing
- logistics
- CEP
- grocery delivery
- warehouse automation
- industrial assistance workflows

---

## Our system is built to

### Advance intelligent automation

Integrate computer vision and ML for:

- perception
- object recognition
- adaptive grasping
- autonomous assistance

in dynamic environments.

### Enable modular versatile manipulation

Combine:

- dual-arm robotic architecture
- interchangeable payload systems
- open hardware design
- modular ROS 2 software

for flexibility and customization.

### Remain open and cost-efficient

Target affordable and reproducible robotics technology suitable for:

- research
- education
- prototyping
- SMEs
- startups
- robotics labs

---

## Looking for a Custom Robot?

Need something beyond the standard platform?

We can customize OpenAMRobot for your application, including:

- custom chassis
- additional sensors
- robotic arms
- lifting mechanisms
- industrial I/O
- safety systems
- custom operator interfaces
- cloud integration
- fleet management
- AI and computer vision

Get in touch to discuss your project.

## Who Uses OpenAMRobot?

OpenAMRobot is designed for:

- Robotics startups
- Universities
- Research laboratories
- Corporate R&D teams
- Industrial automation companies
- System integrators
- SMEs exploring robotics
- AI and Embodied AI developers

# For Companies

OpenAMRobot is more than an open-source project.

We partner with companies to accelerate robotics development through:

- Engineering consulting
- Product architecture reviews
- Custom robot development
- Rapid prototyping
- Pilot projects
- Technology transfer
- Corporate training
- Manufacturing support
- Long-term R&D partnerships

Whether you're building your first robot or expanding an existing product, OpenAMRobot provides a proven foundation that can significantly reduce development time and cost.

---

## Recognition of Contributors

OpenAMRobot is built by people, and contributors are always credited.

We recognize contributors through:

- the [Team page](https://botshare.ai/team) on botshare.ai
- GitHub commit history
- pull requests
- contributors lists
- documentation acknowledgements
- release notes
- maintainer roles for long-term contributors

---

## Maintainers

Maintainers are contributors who:

- actively review pull requests
- help guide technical decisions
- support the community
- improve architecture and governance

Maintainer roles are earned through contribution and trust.

## Maintainer

- **[@BotshareAI](https://github.com/BotshareAI)**: Alex Reznichenko, project lead
- **[@panthera-momagdii](https://github.com/panthera-momagdii)**: Mohamed Sayed, Tech lead

## Contributors

A sincere thank you to our contributors for their valuable time, effort, and contributions to the project:

- **[@Nahush11](https://github.com/Nahush11)**
- **[@SHuttooo](https://github.com/SHuttooo)**
- **[@rajindulkar22](https://github.com/rajindulkar22)**: former maintainer, UI and ROS 2 packaging

---

## Support OpenAMRobot

The best support is a pull request: **[join the team](#join-the-team)**.

To back the build with money: one-time <a href="https://buy.stripe.com/eVqcN5b99eeAaSd7WPgUM06" target="_blank" rel="noopener noreferrer">€5</a> · <a href="https://buy.stripe.com/4gMdR9ell1rO2lH90TgUM07" target="_blank" rel="noopener noreferrer">€25</a> · <a href="https://buy.stripe.com/eVq14nfpp4E0gcx2CvgUM08" target="_blank" rel="noopener noreferrer">€50</a> · <a href="https://buy.stripe.com/00w00jdhhb2o4tPfphgUM09" target="_blank" rel="noopener noreferrer">€100, your name on the robot</a> · <a href="https://buy.stripe.com/28EeVdcdddawaSdeldgUM0a" target="_blank" rel="noopener noreferrer">€250, founding backer</a>; monthly <a href="https://buy.stripe.com/9B6cN5dhh9Yk7G1cd5gUM05" target="_blank" rel="noopener noreferrer">€5</a>; or <a href="https://github.com/sponsors/openAMRobot" target="_blank" rel="noopener noreferrer">GitHub Sponsors</a>. Monthly support plans with expert time for builders, startups and labs (€19 to €1,500) are on <a href="https://botshare.ai/services" target="_blank" rel="noopener noreferrer">botshare.ai/services</a>.

---

## Planned releases

### OpenAMRobot 2.0 (in development)

- 20 Nov 2026: v2.0.0-rc.1 pre-release (design, software and manufacturing package)
- 8 Jan 2027: M1, first physical drive of the base
- 15 Jan 2027: M2, whole robot with arms and lift
- v2.0.0 target: 22 January 2027 (at the latest 29 January 2027)
- December 2026: hands-on hackathon with the robot at MotionLab.Berlin
- Current discussion: https://github.com/orgs/openAMRobot/discussions/27

What 2.0 brings:

- Dual-arm upper body: two OpenArm 2.0 arms (7 DoF each) on a lift, shoulder height 1000 to 1350 mm
- NVIDIA Jetson Orin NX as the single high-level computer; STM32H723 base controller over micro-ROS
- Hub-motor drive with fail-safe holding brakes, 25.6 V LiFePO4 battery, wireless charging
- Safety layer with two E-stops that cut motor power
- ROS 2, Nav2, MoveIt 2, ros2_control and the browser-based operator UI
- Embodied AI pipeline: demonstration recording, ACT imitation-learning baseline, evaluation

### OpenAMRobot 3.0 (development cycle starts January 2027)

- Suspension for the hub-motor drive
- Next steps of the teach-by-demonstration platform (VLA-based training)

### Ongoing

- Carrier PCB (compute + power + sensors)
  - Current discussion: https://github.com/orgs/openAMRobot/discussions/9

- ML-based computer vision
  - object recognition
  - grasp cues
  - perception pipelines

- Complete documentation
  - hardware
  - wiring diagrams
  - BOMs
  - assembly procedures
  - testing workflows

- Training and upskilling materials
  - robotics
  - ROS 2
  - AI
  - embedded systems
  - mechatronics

---

## Licensing, ownership, and contributions

OpenAMRobot is a project of **Botshare LTD**. Botshare LTD owns the original OpenAMRobot materials it created or that were assigned to it, and holds a permanent, sublicensable licence to contributions whose authors keep ownership. Third-party materials remain subject to their respective owners, licences, and notices.

Public availability under MIT or another applicable open-source or open-hardware licence grants the permissions stated in that licence; it does not transfer ownership of underlying copyright, trademarks, patents, or other intellectual property.

Accepted external contributions require:

1. DCO sign-off for every commit; and
2. a recorded Individual or Corporate contributor agreement. Under version 2.0 contributors keep ownership and license Botshare LTD; contributions accepted under version 1.1 were assigned.

Contributor attribution and legally non-waivable authorship or moral rights remain recognized.

See the canonical [IP Policy](https://github.com/openAMRobot/.github/blob/main/IP_POLICY.md), [Contribution Guide](https://github.com/openAMRobot/.github/blob/main/CONTRIBUTING.md), and [Contributor Agreement Process](https://github.com/openAMRobot/.github/blob/main/CLA.md).

**Botshare LTD** · HE479056 · Chrysanthou Mylona 1, Panayides Building, Floor 2, Office 1, 3030 Limassol, Cyprus · info@botshare.ai · https://botshare.ai
