# Runbook — Log Monitoring Service

## Purpose
This service reads structured log events from a JSON Lines file (`application.log`), evaluates error thresholds, triggers alerts when thresholds are exceeded, and optionally persists parsed entries to a SQLite database.

## Inputs
- **Log file:** `logs/application.log`
- **Format:** JSON Lines (one JSON object per line)
- **Required fields per entry:**
  - `timestamp` (ISO 8601 string, UTC recommended)
  - `service` (string)
  - `level` (INFO | WARNING | ERROR | CRITICAL)
  - `message` (string)
- Optional:
  - `event_id` (string) — used for dedupe in future extensions

## Threshold Rules
Configured in `config/config.yml`:

- `window_seconds`: time window used for evaluation (default: 120)
- `error_count_threshold`: number of ERROR entries within the window that triggers an alert (default: 3)
- `per_service`: if true, evaluate thresholds per service (default: true)
- `critical_immediate`: if true, any CRITICAL triggers an alert immediately (default: true)

Window boundaries are **inclusive** — entries at exactly `window_start` are counted.

## Database Persistence
Configured in `config/config.yml` under `database:`:

- `enabled`: if true, parsed entries are stored in SQLite (default: false)
- `path`: file path for the SQLite database (default: `logs/log_monitor.db`)

When enabled:
- All valid parsed entries are stored after parsing
- Entries can be queried by time window, service, and level
- Database is created automatically if it does not exist

When disabled or if initialization fails:
- Processing continues normally without persistence
- Failure is logged at ERROR level — system degrades gracefully

## Failure Behavior (Expected)
- Malformed JSON lines are skipped and counted (not crashed).
- Missing required fields are skipped with a warning.
- Missing log file produces a clear error log and returns empty results (no stack trace).
- Invalid or unreadable config file logs an error and halts safely.
- Invalid YAML in config is caught and logged (no crash).
- Missing required config sections (`thresholds`, `alerting`, `logging`) halt with a clear error.
- Alert provider failures are logged; system continues processing if `fail_open: true`.
- Database initialization failures are logged; processing continues without persistence.
- Permission errors on log file are caught and logged.

## Operational Logging
The service writes operational logs to:
- `logs/service.log` (configurable via `logging.service_log_path`)
- Log directory is created automatically if missing

Expected events:
- Startup / shutdown
- Config load success or failure
- Lines processed summary (total, valid, malformed)
- Database storage count (when enabled)
- Threshold evaluation results per scope
- Alerts triggered (INFO level)
- Alert failures (ERROR level)

## Known Legacy Risk Areas
- Configuration drift (keys added/removed over time)
- Alert adapter dependency assumptions (network failures)
- Webhook URL is stored in plaintext config (no secrets management)

## What to Monitor First
- Alert failures (network/provider)
- Spike in malformed input
- Unexpected drops in alert volume
- Threshold evaluation logs (to confirm decisions are visible)
- Database storage failures (if persistence enabled)
