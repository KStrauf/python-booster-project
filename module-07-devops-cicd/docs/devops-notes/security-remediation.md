# Security Remediation Report

**Module:** 07-devops-cicd
**Date:** 2025-07-17
**Scope:** Module 07 (primary) + targeted fixes in Modules 05/06
**Methodology:** OWASP Top 10 (2021) assessment with FAIR model impact valuation and CVSS v3.1 exploitability scoring

---

## 1. Risk Scoring Methodology

### Formulas

**Risk Score** = Likelihood × Impact ($Value) × Exploitability

$$\text{Risk Score} = L \times I_{(\$)} \times E_{CVSS}$$

Where:
- **Likelihood** (0.0–1.0): Probability of exploitation based on attack surface analysis
- **Impact** ($): FAIR model single-loss expectancy estimate
- **Exploitability** (0.0–3.9): CVSS v3.1 Exploitability sub-score

**CVSS v3.1 Exploitability Sub-score:**

$$E = 8.22 \times AV \times AC \times PR \times UI$$

| Metric | High | Medium | Low |
|--------|------|--------|-----|
| Attack Vector (AV) | Network: 0.85 | Adjacent: 0.62 | Local: 0.55 |
| Attack Complexity (AC) | — | Low: 0.77 | High: 0.44 |
| Privileges Required (PR) | None: 0.85 | Low: 0.62 | High: 0.27 |
| User Interaction (UI) | — | None: 0.85 | Required: 0.62 |

**Plan% (Remediation Coverage):**

$$\text{Plan\%} = \frac{\sum \text{Risk Scores of Remediated Assets}}{\sum \text{Total Risk Scores}} \times 100$$

- **Target:** >82%

**Residual Action Level (RAL):**

$$\text{RAL} = \bar{R}_{current} - \bar{R}_{target}$$

Where $\bar{R}_{current}$ = average risk score (current), $\bar{R}_{target}$ = average risk score at target state.

---

## 2. Risk Register

| Priority | ID | Finding | L | Impact ($) | CVSS AV/AC/PR/UI | E | Risk Score | Status |
|----------|-----|---------|------|-----------|-------------------|------|------------|--------|
| 1 | A07 | Authentication Failures | 0.70 | $300,000 | N/L/N/N | 3.89 | **$816,900** | REMEDIATED |
| 2 | A10 | SSRF | 0.60 | $500,000 | L/L/L/N | 1.83 | **$549,000** | REMEDIATED |
| 3 | A09 | Logging/Monitoring Failures | 0.60 | $200,000 | N/L/N/N | 3.89 | **$466,800** | REMEDIATED |
| 4 | A01 | Broken Access Control | 0.50 | $350,000 | L/L/L/N | 1.83 | **$320,250** | REMEDIATED |
| 5 | A02 | Cryptographic Failures | 0.40 | $250,000 | N/H/N/N | 2.22 | **$222,000** | REMEDIATED |
| 6 | A04 | Insecure Design | 0.50 | $150,000 | L/L/L/N | 1.83 | $137,250 | DEFERRED |
| 7 | A05 | Security Misconfiguration | 0.50 | $100,000 | L/L/N/N | 2.52 | $126,000 | DEFERRED |
| 8 | A08 | Data Integrity Failures | 0.30 | $100,000 | L/L/L/N | 1.83 | $54,900 | DEFERRED |
| 9 | A03-1 | Log Injection | 0.40 | $50,000 | L/L/L/N | 1.83 | $36,600 | DEFERRED |
| 10 | A06 | Vulnerable Components | 0.20 | $50,000 | N/H/N/N | 2.22 | $22,200 | DEFERRED |
| 11 | A03-2 | eval() in CI Script | 0.20 | $25,000 | L/H/N/R | 1.05 | **$5,250** | REMEDIATED |

**Total Risk:** $2,757,150

---

## 3. Plan% Calculation

Remediated findings: A07 + A10 + A09 + A01 + A02 + A03-2

$$\text{Plan\%} = \frac{\$816{,}900 + \$549{,}000 + \$466{,}800 + \$320{,}250 + \$222{,}000 + \$5{,}250}{\$2{,}757{,}150} \times 100$$

$$\text{Plan\%} = \frac{\$2{,}380{,}200}{\$2{,}757{,}150} \times 100 = \mathbf{86.3\%}$$

**Result: 86.3% > 82% target ✓**

---

## 4. RAL Calculation

$$\bar{R}_{current} = \frac{\$2{,}757{,}150}{11} = \$250{,}650$$

Post-remediation residual (5% of original for remediated items):
- Remediated residual: $2,380,200 × 0.05 = $119,010
- Unremediated: $376,950
- **Post-remediation total: $495,960**

$$\bar{R}_{target} = \frac{\$495{,}960}{11} = \$45{,}087$$

$$\text{RAL} = \$250{,}650 - \$45{,}087 = \mathbf{\$205{,}563}$$

**Net risk reduction: $2,261,190 (82.0%)**

---

## 5. Remediation Details

### REM-1: A07 — Authentication Failures (Risk: $816,900)

**Finding:** No authentication on webhook/alert messages. Any network peer can forge alerts.

**Fix Applied:**
- `SecureWebhookSender` class in `alert_adapter.py` with:
  - Bearer token authentication header
  - HMAC-SHA256 payload signing (`X-Webhook-Signature` header)
  - Signing secret stored outside of code

**Tests:** 10 tests in `test_alert_adapter.py` covering construction validation, auth header, HMAC, SSRF rejection

**Residual Risk (5%):** Token rotation policy not enforced in code. Partial mitigation: environment variable sourcing via `require_env()`.

---

### REM-2: A10 — SSRF (Risk: $549,000)

**Finding:** Webhook URL in config.yml could point to internal endpoints (cloud metadata, private networks).

**Fix Applied:**
- `validate_webhook_url()` in `security_utils.py` with:
  - HTTPS-only scheme enforcement
  - IP literal blocking (RFC 1918, link-local, loopback, IPv6 ULA)
  - Optional domain allowlist
  - DNS resolution check against blocked ranges
  - 7 blocked IP ranges: `127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.0.0/16`, `::1/128`, `fd00::/8`

**Tests:** 12 tests in `test_security_utils.py` covering valid URLs, scheme rejection, IP blocking, domain allowlist

**Residual Risk (5%):** DNS rebinding attacks not mitigated (would require TTL pinning or double-resolution). Documented as future enhancement.

---

### REM-3: A09 — Logging/Monitoring Failures (Risk: $466,800)

**Finding:** Secrets could leak into log output. No structured redaction on logger handlers.

**Fix Applied:**
- `RedactingFormatter` class in `security_utils.py` extends `logging.Formatter`
- Applied to `log_monitor` logger via `_configure_logging()` in `processor.py`
- All log output passes through `redact_secrets()` before emission
- 6 secret patterns redacted: api_key, token, password, webhook_url, URL query params, JSON-style secrets

**Tests:** 2 tests in `test_security_utils.py` for secret redaction and clean passthrough

**Residual Risk (5%):** Binary or encoded secrets (base64, URL-encoded) may evade regex patterns.

---

### REM-4: A01 — Broken Access Control (Risk: $320,250)

**Finding:** No file permission validation on config or log files. World-writable files could be tampered with.

**Fix Applied:**
- `check_file_permissions()` in `security_utils.py` checks `stat.S_IWOTH` and `stat.S_IWGRP` bits
- Integrated into `process_log_file()` in `processor.py` — logs `SECURITY:` warnings for config and log files
- URL validation (see REM-2) prevents webhook URL manipulation to internal endpoints

**Tests:** 4 tests in `test_security_utils.py` covering normal, world-writable, group-writable, and nonexistent paths

**Residual Risk (5%):** ACL-based permissions (macOS extended attributes, SELinux) not checked.

---

### REM-5: A02 — Cryptographic Failures (Risk: $222,000)

**Finding:** Webhook could be sent over plaintext HTTP. No explicit SSL context or certificate validation.

**Fix Applied:**
- `validate_webhook_url()` enforces HTTPS-only scheme
- `SecureWebhookSender.send()` uses `ssl.create_default_context()` for TLS
- System certificate store used for verification (no `verify=False` or custom certs)

**Tests:** Covered by REM-1 and REM-2 test suites (scheme enforcement + sender construction)

**Residual Risk (5%):** Certificate pinning not implemented. TLS version floor not enforced (relies on system default).

---

### REM-6: A03-2 — eval() in CI Script (Risk: $5,250)

**Finding:** `scripts/simulate_ci_failure.py` generates files containing `eval()` which could be accidentally committed.

**Fix Applied:**
- `.gitignore` entry for `src/ci_break_*.py` and `tests/test_ci_break.py`
- Prevents CI simulation artifacts from being committed to version control

**Residual Risk (5%):** Developer could `git add -f` to bypass. CI pipeline should include bandit scan gate.

---

## 6. Deferred Findings

| ID | Finding | Risk Score | Reason for Deferral |
|----|---------|------------|---------------------|
| A04 | Insecure Design | $137,250 | Requires architectural changes (rate limiting, deduplication) |
| A05 | Security Misconfiguration | $126,000 | Needs operational controls (secure defaults, config validation hardening) |
| A08 | Data Integrity Failures | $54,900 | Requires log file integrity verification (checksums, append-only) |
| A03-1 | Log Injection | $36,600 | Mitigated partially by structured logging; full fix needs input sanitization |
| A06 | Vulnerable Components | $22,200 | Pinned PyYAML to 6.0.3; ongoing SCA scanning needed |

**Deferred Total:** $376,950 (13.7% of total risk)

---

## 7. Boxplot Analysis

### Pre-Remediation Risk Score Distribution

```
                Pre-Remediation Risk Scores ($)
    ┌──────────────────────────────────────────────┐
    │                                              │
$816,900 ─ ┤ ·  (A07)                                    │
    │                                              │
$549,000 ─ ┤ ·  (A10)                                    │
$466,800 ─ ┤ ·  (A09)                                    │
    │              ┌─────────┐                     │
$320,250 ─ ┤              │         │  Q3            │
$222,000 ─ ┤              ├─────────┤  ← Median     │
$137,250 ─ ┤              │         │               │
$126,000 ─ ┤              └─────────┘  Q1            │
    │                                              │
 $54,900 ─ ┤   ·                                       │
 $36,600 ─ ┤   ·                                       │
 $22,200 ─ ┤   ·                                       │
  $5,250 ─ ┤   ·                                       │
    └──────────────────────────────────────────────┘
```

**Statistical Summary (Pre-Remediation):**
- Min: $5,250 | Q1: $36,600 | Median: $137,250 | Q3: $466,800 | Max: $816,900
- IQR: $430,200
- Lower fence: $0 (no negative values)
- Upper fence: $1,112,100
- **Outliers: None** — All values fall within 1.5×IQR fences. A07 ($816,900) is the highest but within the upper fence ($1,112,100).

**Interpretation:** The risk distribution is right-skewed with A07 (Auth Failures) dominating. While no statistical outliers exist, the top 3 findings (A07, A10, A09) account for 66.5% of total risk, confirming the Pareto principle — a small number of findings drive the majority of risk.

### Post-Remediation Risk Score Distribution

After remediation (5% residual for fixed items):

| Finding | Pre ($) | Post ($) | Reduction |
|---------|---------|----------|-----------|
| A07 | $816,900 | $40,845 | 95% |
| A10 | $549,000 | $27,450 | 95% |
| A09 | $466,800 | $23,340 | 95% |
| A01 | $320,250 | $16,013 | 95% |
| A02 | $222,000 | $11,100 | 95% |
| A04 | $137,250 | $137,250 | 0% (deferred) |
| A05 | $126,000 | $126,000 | 0% (deferred) |
| A08 | $54,900 | $54,900 | 0% (deferred) |
| A03-1 | $36,600 | $36,600 | 0% (deferred) |
| A06 | $22,200 | $22,200 | 0% (deferred) |
| A03-2 | $5,250 | $263 | 95% |

**Post-remediation outliers:** A04 ($137,250) and A05 ($126,000) become the dominant risks in the post-remediation distribution. These are candidates for the next remediation sprint.

> **Note:** Run `python scripts/risk_boxplot.py` to generate a matplotlib PNG visualization at `docs/devops-notes/risk-boxplot.png`.

---

## 8. Targeted Fixes in Modules 05/06

| Module | Fix | Finding |
|--------|-----|---------|
| Module 05 | Changed webhook URL from `example.com` to `example.invalid` (RFC 6761) | A10/A05 |
| Module 07 | Pinned `requirements.txt` to `pyyaml==6.0.3` | A06 |
| Module 07 | Added `.gitignore` for CI simulation artifacts | A03-2 |

---

## 9. Test Verification

| Category | Count | Status |
|----------|-------|--------|
| Pre-existing tests | 40 | All passing |
| New URL validation tests | 12 | All passing |
| New file permissions tests | 4 | All passing |
| New RedactingFormatter tests | 2 | All passing |
| New SecureWebhookSender tests | 10 | All passing |
| **Total** | **68** | **68 passed** |

**Coverage:** 79% overall (branch coverage). `security_utils.py` uncovered lines are DNS resolution branches tested via `resolve_dns=False` parameter path. `alert_adapter.py` uncovered lines are the HTTP send method (requires mock server).

---

## 10. Future Remediations (GCP Subagent Deployment)

When this service is deployed as a GCP Cloud Run subagent:

1. **DNS rebinding protection** — Implement double-resolution with TTL pinning
2. **Secret management** — Migrate from env vars to GCP Secret Manager
3. **Rate limiting** — Cloud Run concurrency limits + Cloud Tasks queue (addresses A04)
4. **Log integrity** — Cloud Logging with tamper-evident audit trail (addresses A08)
5. **SCA scanning** — Integrate `pip-audit` in CI/CD pipeline (addresses A06)
6. **mTLS** — Service mesh authentication between microservices
7. **IAM** — Workload Identity Federation for zero-trust access control

---

## 11. Approval

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Risk/Security Lead | | | |
| Documentation Lead | | | |
| Scrum Master | | | |
