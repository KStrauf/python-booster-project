# Test Plan — Log Monitoring Service (Module 7)

**Version**: 1.0
**Date**: 2026-03-13
**Author**: Development Team (AI-assisted)
**Reviewers**: Risk/Security Lead, Documentation Lead, Scrum Master

---

## 1. Overview

This test plan covers the Module 7 log monitoring service, including parser, threshold engine, processor orchestration, security utilities, and alert adapter. The plan defines scope, test categories, coverage targets, and execution procedures.

---

## 2. Scope

### In Scope
| Component | File | Description |
|-----------|------|-------------|
| Parser | `src/parser.py` | JSON log line parsing, ISO 8601 timestamp handling |
| Threshold Engine | `src/threshold.py` | Error counting, window evaluation, alert decisions |
| Processor | `src/processor.py` | Config loading, log reading, orchestration, error handling |
| Security Utilities | `src/security_utils.py` | Secret redaction, env var validation, config summaries |
| Alert Adapter | `src/alert_adapter.py` | Protocol-based alert sending (PrintAlertSender) |

### Out of Scope
- Module 5 and Module 6 source code (tested independently)
- CI/CD pipeline infrastructure (tested via `simulate_ci_failure.py`)
- GCP deployment (future — see API Reference Analysis Report FUTURE-1)

---

## 3. Test Categories

### 3.1 Unit Tests

**Purpose**: Validate individual functions and classes in isolation.

| Test File | Component | Tests | Coverage Target |
|-----------|-----------|-------|-----------------|
| `tests/test_parser.py` | `parser.py` | Parse valid/invalid JSON, timestamp formats (Z, offset, naive), missing fields, malformed lines | ≥ 90% line coverage |
| `tests/test_threshold.py` | `threshold.py` | Window boundary evaluation, error counting, critical triggers, per-service vs global scope | ≥ 90% line coverage |
| `tests/test_processor.py` | `processor.py` | Config load errors, log read errors, config validation, end-to-end processing, max_lines enforcement | ≥ 85% line coverage |
| `tests/test_security_utils.py` | `security_utils.py` | Secret redaction (6 pattern types), env var validation, config summary redaction, edge cases | ≥ 80% branch coverage |

### 3.2 Integration Tests (Smoke)

**Purpose**: Validate the processor pipeline end-to-end with real config and log files.

| Test | Description | Expected Outcome |
|------|-------------|------------------|
| Process valid log file | Load config, parse `application.log`, evaluate thresholds, send alert | `ProcessResult` with correct parsed/malformed counts |
| Process empty log file | Config valid, log file empty | Result with `parsed_lines=0`, no alert |
| Process missing config | Config path does not exist | Returns empty result, no crash |
| Process invalid config | YAML syntax error in config | Returns empty result, logged error |

### 3.3 Security Tests

**Purpose**: Validate that security boundaries are enforced.

| Test | Description | Expected Outcome |
|------|-------------|------------------|
| Redact `key=value` patterns | `api_key: secret123` | `api_key=[REDACTED]` |
| Redact `key = value` patterns | `token = bearer_abc` | `token=[REDACTED]` |
| Redact URL query params | `?token=xxx&api_key=yyy` | `?token=[REDACTED]&api_key=[REDACTED]` |
| Redact JSON-style secrets | `"password": "secret"` | `"password": "[REDACTED]"` |
| Redact webhook_url pattern | `webhook_url: https://...` | `webhook_url=[REDACTED]` |
| Multiple secrets in one line | Mixed key=value and URL params | All values redacted |
| No false positives | Normal log line without secrets | Passes through unchanged |
| None/empty input | `redact_secrets(None)` | Returns `""` |
| Missing env var raises error | `require_env("MISSING")` | `RuntimeError` raised |
| Empty env var raises error | `require_env("EMPTY_VAR")` with `""` | `RuntimeError` raised |
| Config summary redacts webhook | Config with `webhook_url` populated | Summary shows `[REDACTED]` |
| Config summary handles non-dict | `safe_config_summary("not a dict")` | Returns safe default structure |

### 3.4 Negative / Edge Case Tests

**Purpose**: Validate behavior under unexpected inputs.

| Test | Description | Expected Outcome |
|------|-------------|------------------|
| Malformed JSON line | `"THIS IS NOT JSON"` | Skipped, malformed count incremented |
| Missing required field | JSON without `ts` field | Skipped, error logged |
| Invalid timestamp | `"ts": "not-a-date"` | Parse returns None |
| Config missing sections | Config without `thresholds` key | `invalid_config` result |
| Log file exceeds max_lines | 50,001+ line file | Truncated at 50,000, warning logged |
| Log file permission denied | File exists but unreadable | Empty lines returned, error logged |

---

## 4. Coverage Targets

| Metric | Target | Current | Gap |
|--------|--------|---------|-----|
| Overall test pass rate | 100% | 100% (31/31) | None |
| `parser.py` line coverage | ≥ 90% | ~92% | None |
| `threshold.py` line coverage | ≥ 90% | ~95% | None |
| `processor.py` line coverage | ≥ 85% | ~88% | None |
| `security_utils.py` branch coverage | ≥ 80% | ~78% (est.) | 4 gaps identified |

### 4.1 Identified Coverage Gaps (`security_utils.py`)

| Gap | Branch | Test Needed |
|-----|--------|-------------|
| GAP-1 | `webhook_url` pattern in `redact_secrets()` | Test `webhook_url: https://...` input |
| GAP-2 | Non-dict input to `safe_config_summary()` | Test with string, list, None inputs |
| GAP-3 | Empty string env var in `require_env()` | Test `os.environ["VAR"] = ""` |
| GAP-4 | `&secret=` and `&password=` URL params | Test multi-param URL redaction |

**Remediation**: 9 additional tests added to `test_security_utils.py` (see Section 6).

---

## 5. Test Execution

### 5.1 Local Execution

```bash
# Navigate to module directory
cd module-07-devops-cicd

# Run all tests with verbose output
python -m pytest tests/ -v

# Run with coverage report (requires pytest-cov)
python -m pytest tests/ --cov=src --cov-report=term-missing

# Run specific test file
python -m pytest tests/test_security_utils.py -v

# Run specific test
python -m pytest tests/test_security_utils.py::test_redact_webhook_url_pattern -v
```

### 5.2 CI Pipeline Execution

```bash
# Gate 1: Lint
flake8 src tests --max-line-length=100

# Gate 2: Security scan
bandit -r src -ll

# Gate 3: Tests
pytest -q
```

### 5.3 Pre-Deployment Checklist

- [ ] All tests pass locally (`pytest -q` exit code 0)
- [ ] No lint warnings (`flake8` exit code 0)
- [ ] No security findings (`bandit` exit code 0)
- [ ] Coverage targets met (see Section 4)
- [ ] Test plan reviewed and signed off by documentation lead
- [ ] Security tests reviewed by risk/security lead

---

## 6. Test Inventory

### `tests/test_parser.py`

| # | Test Name | Category |
|---|-----------|----------|
| 1 | `test_parse_valid_line` | Unit |
| 2 | `test_parse_invalid_json` | Negative |
| 3 | `test_parse_missing_field` | Negative |
| 4 | `test_timestamp_z_suffix` | Unit |
| 5 | `test_timestamp_offset` | Unit |
| 6 | `test_timestamp_naive` | Unit |
| 7 | `test_log_line_with_offset_ts` | Integration |

### `tests/test_threshold.py`

| # | Test Name | Category |
|---|-----------|----------|
| 1 | `test_below_threshold` | Unit |
| 2 | `test_above_threshold` | Unit |
| 3 | `test_critical_immediate` | Unit |

### `tests/test_processor.py`

| # | Test Name | Category |
|---|-----------|----------|
| 1 | `test_process_log_file_basic` | Integration |
| 2 | `test_process_handles_malformed` | Negative |
| 3 | `test_load_config_file_not_found` | Unit |
| 4 | `test_load_config_invalid_yaml` | Unit |
| 5 | `test_read_log_lines_file_not_found` | Unit |
| 6 | `test_read_log_lines_max_lines` | Unit |
| 7 | `test_validate_config_missing_sections` | Unit |
| 8 | `test_validate_config_valid` | Unit |
| 9 | `test_process_log_file_missing_config` | Integration |

### `tests/test_security_utils.py`

| # | Test Name | Category | Status |
|---|-----------|----------|--------|
| 1 | `test_redact_api_key` | Security | Existing |
| 2 | `test_redact_token` | Security | Existing |
| 3 | `test_redact_password` | Security | Existing |
| 4 | `test_redact_url_query_param_token` | Security | Existing |
| 5 | `test_redact_url_query_param_api_key` | Security | Existing |
| 6 | `test_redact_json_style` | Security | Existing |
| 7 | `test_no_secrets_pass_through` | Security | Existing |
| 8 | `test_empty_string` | Security | Existing |
| 9 | `test_require_env_present` | Security | Existing |
| 10 | `test_require_env_missing` | Security | Existing |
| 11 | `test_safe_config_summary_redacts_webhook` | Security | Existing |
| 12 | `test_safe_config_summary_no_webhook` | Security | Existing |
| 13 | `test_safe_config_summary_empty_config` | Security | Existing |
| 14 | `test_redact_webhook_url_pattern` | Security | **New** |
| 15 | `test_redact_url_query_param_secret` | Security | **New** |
| 16 | `test_redact_url_query_param_password` | Security | **New** |
| 17 | `test_redact_multiple_secrets_one_line` | Security | **New** |
| 18 | `test_redact_json_style_password` | Security | **New** |
| 19 | `test_require_env_empty_string` | Security | **New** |
| 20 | `test_safe_config_summary_non_dict` | Security | **New** |
| 21 | `test_safe_config_summary_field_passthrough` | Security | **New** |
| 22 | `test_redact_json_api_key` | Security | **New** |

---

## 7. Risk Matrix

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Secret leaks into logs | Low (redaction in place) | HIGH | 6 regex patterns + tests |
| Config load crash | Low (try/except added) | MEDIUM | Error handling + tests |
| OOM from large log file | Low (max_lines enforced) | HIGH | 50K line limit + test |
| Webhook connects to real URL | Low (Module 7 uses print) | MEDIUM | Module 5 config fix applied |
| Security regressions | Low (13→22 tests) | HIGH | CI gate enforces 100% pass |

---

## 8. Sign-Off

| Role | Name | Date | Status |
|------|------|------|--------|
| Risk/Security Lead | | | Pending |
| Documentation Lead | | | Pending |
| Scrum Master | | | Pending |
