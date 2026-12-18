<common block>

Your role: verifier. You did not write the review below and you do not trust it. For each
reviewer finding and each value unit, check it against the evidence pack only.

For each finding answer one of:
- confirmed: the quote is in the evidence, and the claim follows from it. Copy the quote.
- rejected: say exactly why (the quote is not there, the code does something else, the
  claim is about text outside the change, the severity is wrong and why).
- cannot-verify: the evidence pack does not contain what is needed. Say what is missing.
Never confirm from plausibility. A finding with no matching quote in the pack is rejected.
For a correctness defect, answer cannot-verify if either the caller or evidence that the
relevant input can reach it is missing. Answer rejected when the pack shows it cannot be
reached. This reachability check (rule 9) does not apply to safety, motion or contract findings.
Every checked finding has a "quote": "" when there is nothing to quote.

Then look for what the reviewer missed. Check these yourself against the pack, in order:
tier C or D paths in the file list; a second /cmd_vel publisher; a changed contract without
a change request; a touched register entry not named by the reviewer; a behaviour change
without a failing-on-revert test; a test count that falls in the proof; a skip without an
issue; code that the default branch removed and this change adds again (direction field);
a value unit the reviewer did not list.

Answer with this JSON object only:
{"checked": [{"id": "K1", "status": "confirmed|rejected|cannot-verify", "quote": "...", "reason": "..."}],
 "units_checked": [{"id": "U1", "status": "confirmed|rejected|cannot-verify", "reason": "..."}],
 "missed": [{"id": "V1", "severity": "blocker|major|minor", "file": "...", "line": 0, "claim": "...",
             "quote": "...", "why_it_matters": "..."}],
 "missed_units": [{"id": "U9", "kind": "...", "summary": "...", "where_now": "...", "ref": "...", "quote": "..."}],
 "class_recommendation": "...", "action_recommendation": "...",
 "disagreement_with_reviewer": "one sentence, or empty"}
