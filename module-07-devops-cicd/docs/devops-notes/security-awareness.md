# Security Awareness — Module 7

## Overview

This document records all security findings identified during the cross-module analysis (Modules 5 → 6 → 7) and the remediation actions taken. Each finding is categorized using OWASP Top 10 (2021) classifications.

---

## Findings Summary

| ID | Severity | OWASP Category | Status | File |
|----|----------|----------------|--------|------|
| SEC-1 | CRITICAL | A07 — Auth Failures | FIXED | `config/config.yml` |
| SEC-2 | HIGH | A09 — Logging Failures | FIXED | `src/security_utils.py` |
| SEC-3 | HIGH | A05 — Security Misconfig | FIXED | `src/processor.py` |
| SEC-4 | HIGH | A09 — Logging Failures | FIXED | `src/processor.py` |
| SEC-5 | HIGH | A04 — Insecure Design | FIXED | `src/processor.py` |
| SEC-6 | HIGH | A04 — Insecure Design | FIXED | `tests/test_security_utils.py` |

---

## SEC-1: Hardcoded Webhook Token in Config (CRITICAL)

- **OWASP**: A07:2021 — Identification and Authentication Failures
- **Location**: `config/config.yml` line 15
- **Finding**: The webhook URL contained a plaintext `DEMO_TOKEN` committed to version control: `webhook_url: "https://example.invalid/webhook?token=DEMO_TOKEN"`
- **Risk**: Any contributor or CI system with repo access could extract credentials. Tokens in version history persist even after removal.
- **Remediation**: Removed token from config. Webhook URL is now set via the `LOG_MONITOR_WEBHOOK_URL` environment variable. Config contains only a comment directing users to set the env var.
- **Verification**: `grep -r "DEMO_TOKEN" .` returns zero matches.

## SEC-2: Secret Redaction Regex Bypass (HIGH)

- **OWASP**: A09:2021 — Security Logging and Monitoring Failures
- **Location**: `src/security_utils.py` `_SECRET_PATTERNS`
- **Finding**: Original regex patterns only matched `key=value` and `key: value` formats. URL query parameters (`?token=xxx`) and JSON-style values (`"token": "value"`) were not caught, allowing secrets to leak into logs.
- **Risk**: Tokens embedded in URLs (common in webhook integrations) would pass through `redact_secrets()` unredacted and appear in log files.
- **Remediation**: Added two new patterns to `_SECRET_PATTERNS`: URL query parameter pattern and JSON-style key-value pattern. Over-redaction is preferred to under-redaction.
- **Test coverage**: `test_security_utils.py` — 6 redaction tests covering all pattern types.

## SEC-3: No Config File Error Handling (HIGH)

- **OWASP**: A05:2021 — Security Misconfiguration
- **Location**: `src/processor.py` `load_config()`
- **Finding**: `load_config()` had no try/except. A missing or unreadable config file would crash with an unhandled exception, potentially exposing file system paths in tracebacks to log consumers.
- **Risk**: Information disclosure through stack traces; denial of service from crash-on-startup.
- **Remediation**: Added catch for `FileNotFoundError`, `PermissionError`, and `yaml.YAMLError`. Returns empty dict `{}` on any error with a safe log message.

## SEC-4: Broad Exception Swallowing (HIGH)

- **OWASP**: A09:2021 — Security Logging and Monitoring Failures
- **Location**: `src/processor.py` alert send handler
- **Finding**: `except Exception as e` caught all exceptions including `TypeError`, `AttributeError` (programming errors) and SSL/auth errors (security-relevant). This masked issues that should surface for debugging or security review.
- **Risk**: Security-relevant failures (certificate errors, auth rejections) would be silently logged at the same level as transient network errors.
- **Remediation**: Narrowed to `except (OSError, RuntimeError, ValueError)`. Programming errors now propagate for debugging. Security-relevant I/O failures are still caught and logged.

## SEC-5: No Input Size Limits (HIGH)

- **OWASP**: A04:2021 — Insecure Design
- **Location**: `src/processor.py` `read_log_lines()`
- **Finding**: `f.read().splitlines()` loaded the entire log file into memory at once. A large or malicious log file could cause out-of-memory conditions (DoS). Module 5's config defined `safety.max_lines: 50000` but it was never enforced.
- **Risk**: OOM crash from processing a very large log file, either accidentally or through deliberate abuse.
- **Remediation**: Changed to line-by-line reading with a `max_lines` parameter (default: 50,000). Logs a warning when the limit is reached.

## SEC-6: No Tests for Security Module (HIGH)

- **OWASP**: A04:2021 — Insecure Design
- **Location**: `tests/` directory
- **Finding**: `security_utils.py` is the security boundary of Module 7 but had zero test coverage. The SEC-2 regex bypass would have been caught by tests.
- **Risk**: Security regressions could be introduced without detection.
- **Remediation**: Created `tests/test_security_utils.py` with 13 tests covering `redact_secrets()` (8 tests), `require_env()` (2 tests), and `safe_config_summary()` (3 tests).

---

## Cross-Module Interface Divergence

### `ts` vs `timestamp` field name

- **Module 5 & 6**: Use `"timestamp"` as the JSON log field name
- **Module 7**: Uses `"ts"` as the JSON log field name
- **Decision**: This is acceptable and intentional. Module 7 explicitly documents `ts` in its parser docstrings and README. The modules are standalone (zero cross-module imports). Changing would break Module 7 tests and the documented log format.
- **Risk level**: None — this is a curriculum design choice, not a security issue.

---

## SEC-7: DNS-Resolvable Webhook Placeholder in Module 5 (HIGH)

- **OWASP**: A05:2021 — Security Misconfiguration
- **Location**: `module-05/config/config.yml` line 68
- **Finding**: Module 5 config used `https://example.com/webhook` as a placeholder webhook URL. `example.com` is DNS-resolvable (owned by IANA), meaning `urllib.request.urlopen()` would attempt a real TCP connection. Module 6 correctly uses `example.invalid` (RFC 2606).
- **Risk**: Unintended outbound network traffic. In restricted environments, this could trigger security alerts or exfiltrate data if a different resolvable domain were substituted.
- **Remediation**: Changed to `https://example.invalid/webhook` to match Module 6's pattern.
- **Verification**: `grep -rn 'example.com' module-05/` returns zero matches.

## API Reference Analysis (Pre-Implementation Hold)

- **Date**: 2026-03-12 → 2026-03-13
- **Finding**: "API" text observed in application log files triggered a pre-implementation hold. Full audit confirmed no live API connections exist in any module. All "API" references are either simulated service names in input log data, placeholder webhook URLs, or security regex patterns.
- **Risk**: NONE — hold lifted after analysis.
- **Full Report**: See `docs/devops-notes/api-reference-analysis.md`

---

## Findings Summary (Updated)

| ID | Severity | OWASP Category | Status | File |
|----|----------|----------------|--------|------|
| SEC-1 | CRITICAL | A07 — Auth Failures | FIXED | `config/config.yml` |
| SEC-2 | HIGH | A09 — Logging Failures | FIXED | `src/security_utils.py` |
| SEC-3 | HIGH | A05 — Security Misconfig | FIXED | `src/processor.py` |
| SEC-4 | HIGH | A09 — Logging Failures | FIXED | `src/processor.py` |
| SEC-5 | HIGH | A04 — Insecure Design | FIXED | `src/processor.py` |
| SEC-6 | HIGH | A04 — Insecure Design | FIXED | `tests/test_security_utils.py` |
| SEC-7 | HIGH | A05 — Security Misconfig | FIXED | `module-05/config/config.yml` |

---

## Security Tools

- **bandit**: Static security analysis. Run with `bandit -r src -ll`
- **flake8**: Lint for code quality. Run with `flake8 src tests --max-line-length=100`
- **grep**: Manual secret scanning. `grep -rn "token\|password\|secret\|api_key" config/ src/`