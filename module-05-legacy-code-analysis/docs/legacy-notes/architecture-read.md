# Architecture Read — Log Monitoring Service (Module 5)

## System Purpose
Reads structured log entries from `logs/application.log`, evaluates error thresholds, and triggers alerts through an adapter layer. Designed as a system component, not a standalone script.

## Module Inventory

| File | Responsibility | Public Interface |
|------|---------------|-----------------|
| `src/parser.py` | Parse/validate JSON log lines, normalize fields | `parse_log_line()` → `ParseResult`, `parse_lines()` → (entries, failures) |
| `src/threshold.py` | Pure evaluation logic — count errors in time windows | `evaluate_threshold(entries, config)` → dict |
| `src/processor.py` | Orchestrate parse→evaluate→alert pipeline | `process_entries(results, config, alert_func, logger)` → `ProcessingSummary` |
| `src/alert_adapter.py` | Boundary layer for external alerting | `send_alert(event, config, audit_logger)` → bool |
| `config/config.yml` | Threshold rules, alerting config, logging settings | 8 top-level sections |

## Key Design Observations

### Strengths
- **Clear separation of concerns**: parsing, evaluation, alerting, and orchestration are in distinct modules
- **Defensive parsing**: `ParseResult` dataclass encapsulates success/failure with error context
- **Fail-open alerting**: alert failures don't crash processing
- **Config-driven**: threshold rules, levels, and alerting are externalized to YAML

### Weaknesses
- **No persistence layer**: all analysis results are ephemeral (lost between runs)
- **O(n²) threshold algorithm**: nested loops in `_evaluate_global()` and `_evaluate_per_service()`
- **Dead code**: `parse_timestamp()` in threshold.py duplicates parser functionality and is unused
- **Interface mismatches**: processor.py and alert_adapter.py disagree on data types (see Critical Bugs below)

## Critical Bugs Found

1. **Threshold return type mismatch** — `evaluate_threshold()` returns a dict `{"triggered": bool, ...}` but `processor.py` line ~83 uses the result as a boolean. A non-empty dict is always truthy in Python, so alerts fire on every run regardless of threshold.

2. **Alert payload interface mismatch** — `processor.py` sends a plain dict to `alert_func()` but `alert_adapter.send_alert()` expects an `AlertEvent` dataclass as its first argument. Any call will crash with `TypeError`.

3. **`datetime.utcnow()` (naive)** — processor.py uses `datetime.utcnow()` which returns a naive datetime, but parser.py returns timezone-aware UTC datetimes. Comparison between naive and aware datetimes raises `TypeError`.

4. **No config validation** — all modules assume config keys exist; missing keys cause `KeyError` crashes with no user-friendly error message.

5. **Broad exception handling** — `alert_adapter.py` catches `Exception` broadly in `send_alert()`, masking programming errors.

6. **Loose message validation** — parser.py line ~115 converts `None` message to string `"None"` via `str(msg)` instead of rejecting it.

## Runbook Discrepancies

Comparing `docs/runbook.md` against actual code behavior:

| Runbook Says | Code Actually Does | Gap |
|-------------|-------------------|-----|
| §5: Logs written to `service.log` | Logging goes to stdout by default; `service.log` path in config but no file handler setup in processor | Config key exists but processor has no file logging setup |
| §5: Structured JSON logs | No structured/JSON log formatter implemented | Feature documented but not built |
| §3: Cooldown behavior (cooldown_seconds: 300) | `cooldown_seconds` config key exists but is never read by any module | Dead configuration |
| §4: Email/SMS alert providers | `send_alert()` has stub branches for email/SMS but they only log, never actually send | Documented as "supported" but not functional |
| §8: "Alert credentials should not be embedded in code" | `webhook_url` stored in plaintext in `config/config.yml` | No secrets management |
| §6: "Config missing → log error, fail safely" | No config validation exists; missing keys cause `KeyError` | Defensive behavior not implemented |
| §5: "write_run_summary: true" | Config key exists but no code reads it | Dead configuration |

## Unused Configuration Keys

These keys exist in `config/config.yml` but are never referenced in code:
- `safety.max_lines` — never enforced
- `safety.halt_on_invalid_config` — never checked
- `thresholds.rule.cooldown_seconds` — never read
- `logging.write_run_summary` — never read
- `logging.structured` — never read
- `schema.optional_fields` — never validated
