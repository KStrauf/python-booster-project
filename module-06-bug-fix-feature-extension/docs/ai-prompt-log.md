# AI Prompt Log — Module 6: Bug Fix & Feature Extension

## Prompt 1: Boundary Bug Identification
**Prompt:** Identify the root cause of the threshold window boundary bug in Module 6's threshold.py.

**Response summary:** AI identified that `_within_window()` on line 24 uses `ts > window_start` (exclusive) instead of `ts >= window_start` (inclusive). Entries with a timestamp exactly equal to `window_start` are incorrectly excluded from the count.

**Decision:** Accepted  
**Rationale:** Verified against source code — the comment above the line explicitly marks this as an "intentional" legacy bug. The fix changes `>` to `>=` (one character).

---

## Prompt 2: Parser Error Handling
**Prompt:** What error handling is missing in parser.py's `read_log_file()` function? Propose a fix.

**Response summary:** AI identified that `read_log_file()` opens the file with `open()` but has no `try/except` for `FileNotFoundError` or `PermissionError`. Proposed wrapping in try/except, returning `([], 0)` on file errors, and adding line number tracking via `enumerate()`.

**Decision:** Accepted  
**Rationale:** Tested manually — calling `read_log_file("nonexistent.log")` raises unhandled `FileNotFoundError`. Fix matches runbook requirement: "Log file unreadable → Log error, halt cleanly."

---

## Prompt 3: Alert Adapter Exception Tightening
**Prompt:** Replace the broad `except Exception` in alert_adapter.py with specific exceptions.

**Response summary:** AI proposed catching `urllib.error.HTTPError`, `urllib.error.URLError`, and `OSError` separately, with specific error messages for each. Also suggested adding an early return when `webhook_url` is empty.

**Decision:** Accepted with modification  
**Rationale:** Added the empty webhook_url guard as suggested. Kept the three-exception pattern. Removed the AI's suggestion to add `TimeoutError` separately since `URLError` already covers socket timeouts.

---

## Prompt 4: SQLite Persistence Layer Design
**Prompt:** Design a SQLite3 persistence module (`log_store.py`) for storing parsed log entries. Must use parameterized queries, support time-window queries, and degrade gracefully.

**Response summary:** AI provided a complete module with `init_db()`, `store_entries()`, `query_errors_in_window()`, and `count_by_service()`. Schema: `log_entries` table with auto-increment ID, timestamp_dt, service, level, message, event_id, ingested_at. Index on (timestamp_dt, level).

**Decision:** Accepted  
**Rationale:** Schema is appropriate for the query patterns. All SQL uses parameterized queries (? placeholders). `init_db()` handles directory creation. Reviewed for SQL injection — no string interpolation found.

---

## Prompt 5: Processor Integration with SQLite
**Prompt:** Integrate log_store.py into processor.py. Database should be optional (config-driven) and failures should not interrupt processing.

**Response summary:** AI proposed: (1) import `log_store`, (2) read `database` config section, (3) call `init_db()` + `store_entries()` after parsing, (4) wrap in try/except for graceful degradation, (5) close connection at shutdown.

**Decision:** Accepted  
**Rationale:** Graceful degradation pattern is correct — DB failure sets `db_conn = None` and processing continues. Config structure (`database.enabled`, `database.path`) is clean and opt-in.

---

## Prompt 6: Config Validation
**Prompt:** Add config validation to processor.py. What required sections should be checked?

**Response summary:** AI proposed a `_validate_config()` function checking for `thresholds`, `alerting`, and `logging` sections. Also proposed wrapping `load_config()` with `FileNotFoundError` and `yaml.YAMLError` handlers.

**Decision:** Accepted  
**Rationale:** Three required sections match the minimum config needed for the pipeline to function. Error handling matches runbook: "Config missing → Log error, fail safely."

---

## Prompt 7: Runbook Update
**Prompt:** Update the Module 6 runbook to reflect all code changes: boundary fix, SQLite persistence, improved error handling.

**Response summary:** AI provided updated runbook sections: added Database Persistence section, expanded Failure Behavior with 9 specific scenarios, updated Operational Logging with DB events, removed boundary handling from Known Risk Areas, added DB monitoring to What to Monitor.

**Decision:** Accepted with modification  
**Rationale:** Removed redundant sections that duplicated content. Kept the inclusive boundary note in Threshold Rules section. Added webhook URL plaintext risk to Known Legacy Risk Areas.
