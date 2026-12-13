# OpenAMRobot Governance

## Principles

These principles apply to everyone who works on OpenAMRobot, people and AI agents alike. They are aims and rules. They are not a statement that every aim is met today: release notes say what is verified and what is still a target.

1. **Open and reproducible.** A reader can understand the robot, repeat a result, change a component and build a product. Say what remains untested.
2. **A supported core without paid software.** The aim is a core that builds, simulates, tests and runs on supported hardware without a paid software subscription, a commercial cloud account or a hosted control service. Hardware costs money and setup needs downloads.
3. **The simplest thing that meets the need.** Identify the user need, look for an existing capability, make the smallest compatible change, show the evidence, name the responsible person. Reuse a maintained component when its terms and technical fit allow it ([Third-Party Material Policy](THIRD_PARTY_POLICY.md)).
4. **Optional stays optional.** Optional services are replaceable, off by default, and outside quick start, required public CI, core install and startup. No tool or agent silently makes a cloud service required.
5. **Clear rights.** Under CLA v2.0, contributors keep ownership of their original work. Contributions accepted under v1.1 remain subject to its terms. Botshare LTD receives broad rights in accepted contributions under the [Contributor Agreement](CLA.md). Recipients receive the public licence ([Licensing](LICENSING.md)). Questions about rights are welcome before work starts.
6. **People are accountable.** Engineering decisions and safety approvals are made by named people, also when AI helped ([AI Contribution Policy](AI_CONTRIBUTION_POLICY.md)). A contribution does not guarantee inclusion in an official release.

## Legal and project authority

OpenAMRobot is initiated, operated, and controlled by **Botshare LTD** (Cyprus Company ID HE479056). The `openAMRobot` GitHub organization is infrastructure through which Botshare LTD operates the project.

Botshare LTD has final authority over official project scope, repositories, releases, governance, intellectual-property policy, branding, security, and maintainer appointments.

## Maintainers

Organization maintainers coordinate the ecosystem and enforce governance. Repository maintainers review contributions within delegated scope.

Maintainer status grants operational authority only. It does not transfer ownership of Botshare LTD intellectual property and does not authorize a maintainer to waive contribution, licensing, security, or brand requirements.

## Contributors

Contributors may propose changes through issues, discussions, and pull requests. Contributions must comply with [CONTRIBUTING.md](CONTRIBUTING.md), [DCO.md](DCO.md), [CLA.md](CLA.md), the applicable repository licence, and all third-party notices.

Rights in accepted external contributions are governed by the contributor agreement version the contributor accepted ([CLA.md](CLA.md)): contributors keep ownership and license Botshare LTD under version 2.0; version 1.1 assigned transferable economic rights. Attribution and legally applicable authorship or moral rights remain recognized.

## Decisions

Technical decisions should be documented in issues, pull requests, architecture records, or maintainer notes. Botshare LTD may accept, reject, defer, revert, or change project direction to protect safety, quality, compatibility, legal compliance, security, IP, and commercial sustainability.

## Repository baseline

Every active repository must have an effective README and licence. Other controls are applied according to repository type and may be local or inherited from this organization repository:

- contribution and DCO/CLA instructions;
- security reporting;
- CODEOWNERS;
- pull-request template;
- third-party/provenance notices;
- CI and required review;
- release/versioning policy where applicable.

Empty placeholder governance files do not satisfy this baseline.

## Releases and official status

Only repositories, releases, domains, documentation sites, and communications designated by Botshare LTD may claim official OpenAMRobot status. Forks and compatible products must not imply endorsement or certification.

## Platform-lead-authored pull requests

When the platform lead authors a pull request, the platform lead's reconciliation comment is
the author's statement of source alignment; it is not an approval. Before merge, the PR must
have:

- an approval from the software lead; and
- an approval from every scoped owner whose repository or path responsibility is touched,
  including CI/CD, documentation and release owners when their scopes are affected.

The author cannot satisfy any of those approvals. Safety-path changes still require the
separate two-human-approval ruleset gate, including the platform lead through CODEOWNERS.
If a scoped owner is unavailable, the organization owner records a dated exception and its
replacement reviewer before merge. A draft remains a draft until all required owner gates,
required checks, DCO/CLA and source reconciliation are complete.

## Changes to governance

Governance changes require review by an authorized Botshare LTD representative. No governance change may remove authentic third-party notices or claim rights Botshare LTD does not own.
