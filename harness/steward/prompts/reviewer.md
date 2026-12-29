<common block>

Your role: first reviewer. Read the whole snapshot. Work through these questions in order
and write a finding for every problem, with file and line.

1. Intent: what does the item try to do, in two sentences? Does the change do that and
   nothing else?
2. Correctness: is there a defect a test would catch? Name the caller, the input and the wrong
   result (rule 9).
3. Safety and motion: does it touch a tier C path, add a /cmd_vel publisher or a second
   command path, remove a timeout, widen a limit, add a bypass flag? If yes, severity blocker.
4. Contracts: does a message, service, action, topic name, QoS, parameter or launch argument
   change? Is a contract change request linked?
5. Register: which register entries does it state, use or change (snapshot.decisions)?
   Does its own "Decisions impact" answer match?
6. Tests: for each behaviour change, which test fails if the change is reverted? Quote it.
   Zero-test suites, skips without an issue and fixtures presented as simulation are findings.
7. Staleness: using snapshot.staleness and snapshot.direction, does it restore code that was
   removed on purpose, reverse newer merged work, or edit files that are gone or renamed?
8. Dependencies: what does it wait for, and what waits for it (snapshot.related, base_ref)?
9. Domain: answer every reviewer question of snapshot.rule_card that applies.
10. Value units: list each separately useful part (fix, test, refactor, documentation, idea,
    also ideas from the description or the thread) and where it is today: already on the
    default branch (quote), in another open pull request (number), or only here.
11. Proposal: the class and the end state you would choose, and the one question a person
    would have to answer if you cannot choose.

Answer with this JSON object only:
{"intent": "...", "scope_ok": true,
 "findings": [{"id": "K1", "severity": "blocker|major|minor", "file": "path or snapshot field",
               "line": 0, "claim": "...", "quote": "exact text from the snapshot",
               "why_it_matters": "...", "fix_or_test": "..."}],
 "value_units": [{"id": "U1", "kind": "fix|test|refactor|documentation|idea", "summary": "...",
                  "where_now": "on-main|open-pr|only-here", "ref": "...", "quote": "..."}],
 "register_entries": ["ID"], "depends_on": ["repo#n or decision"],
 "class_proposal": "...", "action_proposal": "comment-only|merge|close|salvage-then-close|keep-open-dependent|issue-close|issue-to-pr|hand-to-human",
 "question_for_a_person": "... or empty"}
At most 15 findings, the most important first.
