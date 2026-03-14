# Pipeline Failure Scenarios — Module 7

## Overview

Module 7 includes a `scripts/simulate_ci_failure.py` tool that creates intentional CI pipeline failures for teaching purposes. This document describes each failure mode, the expected CI output, and how to resolve it.

---

## How to Use

```bash
# Create a failure scenario
python scripts/simulate_ci_failure.py <mode>

# Modes: lint | test | security

# After observing the CI failure, roll back:
git restore .
```

---

## Failure Mode: `lint`

**Command**: `python scripts/simulate_ci_failure.py lint`

**What it does**: Creates `src/ci_break_lint.py` with intentional PEP 8 violations (bad spacing around `print()`).

**CI stage that fails**: `flake8 src tests --max-line-length=100`

**Expected error output**:
```
src/ci_break_lint.py:2:7: E201 whitespace after '('
src/ci_break_lint.py:2:22: E202 whitespace before ')'
```

**Resolution**: Delete the generated file or run `git restore .`

**Learning objective**: Understand that lint failures are quality gates — they prevent code with style violations from merging, even if the code is functionally correct.

---

## Failure Mode: `test`

**Command**: `python scripts/simulate_ci_failure.py test`

**What it does**: Creates `tests/test_ci_break.py` with a test that always fails (`assert 1 == 2`).

**CI stage that fails**: `pytest -q`

**Expected error output**:
```
FAILED tests/test_ci_break.py::test_ci_break - AssertionError: Intentional failure for CI simulation
```

**Resolution**: Delete the generated file or run `git restore .`

**Learning objective**: Understand that test failures block the pipeline. A single failing test prevents the PR from merging. Tests are the primary safety net.

---

## Failure Mode: `security`

**Command**: `python scripts/simulate_ci_failure.py security`

**What it does**: Creates `src/ci_break_security.py` with a call to `eval(user_input)` — a dangerous pattern that allows arbitrary code execution.

**CI stage that fails**: `bandit -r src -ll`

**Expected error output**:
```
>> Issue: [B307:blacklist] Use of possibly insecure function - consider using safer ast.literal_eval.
   Severity: Medium   Confidence: High
   CWE: CWE-78 (Improper Neutralization of Special Elements used in an OS Command)
   Location: src/ci_break_security.py:2
```

**Resolution**: Delete the generated file or run `git restore .`

**Learning objective**: Understand that security scanners catch dangerous patterns at the code level. `eval()` is a classic injection vector (CWE-78/CWE-94). Production code should never use `eval()` on user input.

---

## General CI Pipeline Order

| Stage | Tool | What It Checks | Fail = |
|-------|------|----------------|--------|
| 1. Lint | `flake8` | Code style, PEP 8 compliance | Style violation |
| 2. Security | `bandit` | Known dangerous patterns | Security vulnerability |
| 3. Test | `pytest` | Functional correctness | Broken behavior |

All three stages must pass for a PR to be mergeable.