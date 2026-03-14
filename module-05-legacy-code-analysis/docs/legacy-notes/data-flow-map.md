# Data Flow Map — Log Monitoring Service (Module 5)

## High-Level Pipeline

```
logs/application.log  →  parser.py  →  processor.py  →  threshold.py  →  alert_adapter.py
     (JSON Lines)        (validate)     (orchestrate)    (evaluate)       (notify)
                                              ↓
                                        config/config.yml
                                         (rules + settings)
```

## Detailed Data Flow

### Stage 1: Input (Log File)
- **Source:** `logs/application.log`
- **Format:** JSON Lines (one JSON object per line)
- **Required fields:** `timestamp`, `service`, `level`, `message`
- **Optional fields:** `request_id`, `user_id`, `hostname`, `environment`, `tags`

### Stage 2: Parsing (`parser.py`)
- **Entry point:** `parse_log_line(line, required_fields, allow_unknown_levels)` or `parse_lines(lines, ...)`
- **Input:** raw string line
- **Output:** `ParseResult(ok=bool, entry=dict|None, error=str|None, raw=str)`
- **Normalization:**
  - Timestamp → `datetime` (UTC, timezone-aware) stored as `"timestamp"` key
  - Original timestamp string preserved as `"raw_timestamp"`
  - Level → uppercase string
  - Service → stripped string
  - Message → string (note: `None` converts to `"None"` — bug)
- **Failure path:** Returns `ParseResult(ok=False, error=reason)` — never raises

### Stage 3: Orchestration (`processor.py`)
- **Entry point:** `process_entries(parse_results, threshold_config, alert_func, logger)`
- **Input:** List of `ParseResult`, config dict, optional alert callable, optional logger
- **Processing:**
  1. Separates valid entries from malformed (counts malformed)
  2. Calls `evaluate_threshold(valid_entries, config)` — **BUG: treats dict result as bool**
  3. If "triggered": builds alert payload dict, calls `alert_func(payload)` — **BUG: wrong type**
  4. Returns `ProcessingSummary` with counts
- **Output:** `ProcessingSummary` dataclass

### Stage 4: Threshold Evaluation (`threshold.py`)
- **Entry point:** `evaluate_threshold(entries, config)`
- **Input:** list of entry dicts, full config dict (expects `config["thresholds"]["rule"]` and `config["levels"]`)
- **Processing:**
  1. Check for CRITICAL entries first (immediate alert if `critical_triggers_immediate_alert`)
  2. Filter entries to error-level only (`ERROR`, `CRITICAL` per config)
  3. If scope=`global`: sliding window across all entries (O(n²))
  4. If scope=`per_service`: group by service, then sliding window per group (O(n²))
- **Output:** `{"triggered": bool, "reason": str|None, "scope": str|None}`
- **Note:** Dead function `parse_timestamp()` exists but is never called

### Stage 5: Alerting (`alert_adapter.py`)
- **Entry point:** `send_alert(event: AlertEvent, config, audit_logger)`
- **Input:** `AlertEvent` dataclass, config dict, optional audit logger
- **Processing:**
  1. Check if alerting is enabled
  2. Validate destination exists
  3. Build webhook payload via `_build_payload(event)`
  4. Send via `_send_webhook(url, payload)` using `urllib.request`
  5. Stub branches for email/SMS (log only, never send)
- **Output:** `True` (sent/disabled) or `False` (failed, fail_open) or raises `AlertError`
- **Failure path:** If `fail_open=True`, logs error and returns `False`. Otherwise raises.

### Stage 6: Configuration (`config/config.yml`)
- **Loaded by:** processor.py (expected, but not implemented in Module 5 — no `main()`)
- **Sections used:**
  - `thresholds.rule` — count, window_seconds, scope, critical_triggers_immediate_alert
  - `levels.count_as_error` — which levels count toward threshold
  - `alerting` — enabled, provider, destination, fail_open
- **Sections unused in code:** `service`, `input`, `schema.optional_fields`, `safety`, `logging.structured`, `logging.write_run_summary`, `thresholds.rule.cooldown_seconds`

## Entry & Exit Points

| Point | Location | Type |
|-------|----------|------|
| System entry | `processor.process_entries()` | Function call (no CLI `main()` exists) |
| Data input | `logs/application.log` | File read |
| Config input | `config/config.yml` | File read |
| Alert output | Webhook HTTP POST | Network call |
| Log output | Python logging (stdout) | Console |
| System exit | Return `ProcessingSummary` | Function return |

## Failure Paths

| Failure | Module | Behavior |
|---------|--------|----------|
| Malformed JSON line | parser.py | Returns `ParseResult(ok=False)`, processing continues |
| Missing required field | parser.py | Returns `ParseResult(ok=False)`, processing continues |
| Invalid timestamp | parser.py | Returns `ParseResult(ok=False)`, processing continues |
| Threshold eval error | processor.py | Catches `Exception`, defaults to no-trigger |
| Alert send failure | alert_adapter.py | If `fail_open`: returns `False`, logs. Else: raises `AlertError` |
| Missing config key | Any | **Unhandled** — crashes with `KeyError` |
| File not found | Not handled | **No `read_log_file` exists** in Module 5 processor |
