# AI Prompt Log — Module 5: Legacy Code Analysis

## Prompt 1: System Architecture Overview
**Prompt:** Summarize the architecture of the legacy log monitoring service across parser.py, threshold.py, processor.py, and alert_adapter.py. Identify the data flow and module boundaries.

**Response summary:** AI provided a pipeline description: `application.log → parser.py → processor.py → threshold.py → alert_adapter.py`. Identified parser as input handler, threshold as pure evaluation, alert_adapter as boundary layer, processor as orchestrator, and config.yml as settings source.

**Decision:** Accepted  
**Rationale:** Cross-checked against actual source code — module boundaries and data flow description match the codebase structure.

---

## Prompt 2: Bug Identification
**Prompt:** Identify critical bugs in the Module 5 codebase. Focus on interface mismatches, type errors, and logic bugs.

**Response summary:** AI identified 6 bugs: (1) threshold returns dict but processor treats as bool, (2) alert payload sends dict but adapter expects AlertEvent dataclass, (3) datetime.utcnow() vs timezone-aware datetimes, (4) no config validation, (5) O(n²) threshold algorithm, (6) dead code in threshold.py.

**Decision:** Accepted  
**Rationale:** Verified each bug against source code. Bug #1 confirmed: `evaluate_threshold()` returns `{"triggered": bool}` dict, but `processor.py` assigns directly to `threshold_triggered` and tests truthiness of dict (always True). Bug #2 confirmed: `send_alert()` signature requires `AlertEvent` but processor passes plain dict.

---

## Prompt 3: Runbook vs. Code Discrepancies
**Prompt:** Compare the Module 5 runbook.md against the actual code behavior. List where they disagree.

**Response summary:** AI identified 7 discrepancies including: stdout vs service.log logging, structured JSON logs not implemented, cooldown_seconds unused, email/SMS providers stubbed only, plaintext webhook URL, missing config validation, and dead config keys.

**Decision:** Accepted  
**Rationale:** Each discrepancy verified by searching code for references to the config keys. `cooldown_seconds` is defined in config but `grep` confirms no code reads it. `structured` and `write_run_summary` similarly dead.

---

## Prompt 4: Git Commit History Analysis
**Prompt:** Analyze the mock git commit history in gitcommit.log. Identify vague commits, regression risks, and patterns across authors.

**Response summary:** AI flagged 3 vague commits (all Marcus Rivera), identified threshold.py as highest-risk module (5 commits, 3 authors), noted the refactor-without-tests gap at commit 3aa45f0, and highlighted same-day commits as a coordination risk.

**Decision:** Accepted with modification  
**Rationale:** Analysis is accurate. Modified to add the observation that the boundary bug fix (4e91c8f) by Sarah Kim suggests she discovered regressions from the earlier refactor — connecting the commit timeline to the Module 6 boundary bug exercise.

---

## Prompt 5: service.log Behavioral Analysis
**Prompt:** Analyze the simulated service.log output. Document what behaviors are demonstrated and whether they match the codebase.

**Response summary:** AI documented the full timeline of 28 log lines, confirmed defensive behavior (malformed skip), threshold triggering (payment-service 3 errors), alert failure recovery (fail_open), CRITICAL immediate alerting, and run summary. Noted that service.log likely represents expected behavior rather than actual program output since processor.py has no main().

**Decision:** Accepted  
**Rationale:** Cross-checked each service.log event against code capabilities. Confirmed the gap — Module 5 processor.py has no main() or file-reading logic, so service.log is a mock of expected behavior.
