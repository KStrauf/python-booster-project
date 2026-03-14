# Pipeline Review Checklist — Module 7

## Overview

This checklist defines what to verify during CI/CD pipeline reviews and PR reviews for the log monitoring service.

---

## PR Review Checklist

### Code Quality
- [ ] All existing tests pass (`pytest -q` exits with code 0)
- [ ] No new lint warnings (`flake8 src tests --max-line-length=100`)
- [ ] No security findings at MEDIUM or above (`bandit -r src -ll`)
- [ ] New code has corresponding tests
- [ ] No hardcoded secrets, tokens, or passwords in source or config files

### Architecture
- [ ] New modules follow existing patterns (frozen dataclasses, Protocol-based interfaces)
- [ ] Functions have clear input/output contracts (type hints, docstrings for public API)
- [ ] Error handling is specific (not bare `except Exception`)
- [ ] File I/O is wrapped in try/except with graceful degradation
- [ ] No unbounded reads (respect `max_lines` limits)

### Security
- [ ] No secrets in config files (use environment variables)
- [ ] Logging does not expose secrets (use `safe_config_summary()` and `redact_secrets()`)
- [ ] External inputs are validated before use
- [ ] Dependencies are pinned to known-good versions
- [ ] `requirements.txt` does not introduce unnecessary dependencies

### Documentation
- [ ] Runbook updated if behavior changes
- [ ] AI prompt log updated with any AI-assisted changes
- [ ] Security findings documented in `security-awareness.md` if applicable

---

## CI Pipeline Gates

### Gate 1: Lint (flake8)
- **Threshold**: Zero warnings
- **Config**: `--max-line-length=100`
- **Bypass**: Not allowed — lint must pass for merge

### Gate 2: Security Scan (bandit)
- **Threshold**: No findings at LOW or above (`-ll` flag = MEDIUM+ reporting)
- **Bypass**: Requires security lead approval with documented justification

### Gate 3: Tests (pytest)
- **Threshold**: 100% pass rate (zero failures)
- **Bypass**: Not allowed — all tests must pass for merge

---

## Pipeline Configuration

```yaml
# Expected CI stages (e.g., GitHub Actions)
steps:
  - name: Lint
    run: flake8 src tests --max-line-length=100

  - name: Security Scan
    run: bandit -r src -ll

  - name: Tests
    run: pytest -q
```

---

## What to Watch For in Reviews

1. **Broad exception handling**: `except Exception` should be narrowed to specific types
2. **Plaintext secrets**: Grep for `token`, `password`, `secret`, `api_key` in committed files
3. **Missing tests**: Any new function or error path should have a corresponding test
4. **Unbounded I/O**: Reading files without size limits creates DoS risk
5. **Configuration drift**: New config keys should be documented in the runbook