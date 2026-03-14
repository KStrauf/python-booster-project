# Runbook — Log Monitoring Service (Module 7)

## Purpose
Monitors structured log lines in `logs/application.log` and triggers alerts based on threshold rules. Designed for CI/CD exercises with lint, security scanning, and test gates.

## Inputs
- **Log file:** `logs/application.log` (one JSON object per line)
- **Config:** `config/config.yml` (threshold + logging + alerting configuration)
- **Required JSON fields per entry:** `ts` (ISO 8601), `service` (string), `level` (string), `message` (string)

## Threshold Rules
Configured in `config/config.yml` under `thresholds:`:

| Key | Default | Description |
|-----|---------|-------------|
| `window_seconds` | 120 | Time window for error counting |
| `error_count_threshold` | 3 | Number of ERRORs that triggers an alert |
| `critical_triggers_immediately` | true | Any CRITICAL triggers alert regardless of count |
| `scope` | global | `global` or `per_service` evaluation |

Window boundaries are **inclusive** — entries at exactly `window_start` are counted.

## Configuration
### Environment Variables
| Variable | Required | Description |
|----------|----------|-------------|
| `LOG_MONITOR_WEBHOOK_URL` | No | Webhook URL for production alerts. Config `webhook_url` can be left empty. |

### Required Config Sections
The following sections must be present in `config/config.yml`:
- `thresholds` — threshold rules
- `alerting` — alert provider settings
- `logging` — log level and file path

Missing sections cause the service to return `invalid_config` and skip processing.

## Failure Behavior

| Scenario | Behavior | Log Level |
|----------|----------|-----------|
| Config file not found | Returns empty result, logs error | ERROR |
| Config file unreadable (permissions) | Returns empty result, logs error | ERROR |
| Invalid YAML in config | Returns empty result, logs error | ERROR |
| Missing required config sections | Returns `invalid_config`, logs error | ERROR |
| Log file not found | Returns empty lines, logs error | ERROR |
| Log file unreadable (permissions) | Returns empty lines, logs error | ERROR |
| Malformed JSON log line | Skips line, increments malformed count | WARNING |
| Missing required field in log entry | Skips line, increments malformed count | WARNING |
| Invalid timestamp format | Skips line, increments malformed count | WARNING |
| Log file exceeds max_lines (50,000) | Truncates at limit, logs warning | WARNING |
| Alert send failure (OSError) | Logs exception, continues processing | ERROR |
| Alert send failure (RuntimeError) | Logs exception, continues processing | ERROR |

## Input Size Limits
- **max_lines**: 50,000 lines per file (prevents OOM on large files)
- Lines beyond the limit are silently dropped with a warning log

## Timestamp Formats
The parser accepts:
- `2026-02-16T09:00:00Z` (UTC with Z suffix)
- `2026-02-16T09:00:00+00:00` (UTC with offset)
- `2026-02-16T09:00:00` (naive — assumed UTC)

## CLI Usage
```bash
python -m src.processor --config config/config.yml --logfile logs/application.log
```

## CI Pipeline
```bash
# Lint
flake8 src tests --max-line-length=100

# Security scan
bandit -r src -ll

# Tests
pytest -q
```

## What to Monitor
- Config load: success or error reason
- Process summary: `Processed=N Parsed=N Malformed=N Decision=reason ErrorCount=N CriticalCount=N`
- Alert outcomes: `Alert sent successfully.` or `Alert send failed: <error>`
- Log truncation warnings (max_lines reached)

## API Reference Status

This service does **not** connect to any external API. A pre-implementation hold was placed on 2026-03-12 when "API" references were found in log files. Analysis confirmed:

- **Log data**: The word "API" appears in simulated service names (`auth-api`, `api`) and messages (`fraud API retry`). These are input data — the application does not act on them.
- **Alert adapter**: Module 7 uses `PrintAlertSender` (stdout only). No HTTP calls. Modules 5/6 contain webhook code with placeholder URLs.
- **Security utils**: `api_key` appears in regex patterns for secret redaction — this is defensive, not an integration.

See `docs/devops-notes/api-reference-analysis.md` for the full audit report.

## Future: GCP Subagent Deployment

After all security findings are resolved and coverage targets met, the service will be deployed as a GCP Cloud Function / Cloud Run subagent:

1. **Trigger**: Cloud Pub/Sub log ingestion or Cloud Scheduler cron
2. **Secrets**: GCP Secret Manager (replaces `LOG_MONITOR_WEBHOOK_URL` env var)
3. **Alerting**: `CloudMonitoringAlertSender` implementing the `AlertSender` Protocol
4. **IAM**: Least-privilege service account (`secretmanager.secretAccessor`, `monitoring.metricWriter`, `logging.logWriter`)
5. **CI/CD**: Cloud Build → Artifact Registry → Cloud Run deploy on merge to `main`

Prerequisites tracked in `docs/devops-notes/api-reference-analysis.md` under FUTURE-1.

## Security Notes
- Webhook tokens must NOT be stored in config files — use `LOG_MONITOR_WEBHOOK_URL` env var
- Config summaries are automatically redacted via `safe_config_summary()`
- Secret patterns in log output are caught by `redact_secrets()` (key=value, URL params, JSON values)
- See `docs/devops-notes/security-awareness.md` for full security findings
- See `docs/devops-notes/api-reference-analysis.md` for API reference audit and GCP deployment plan
- See `docs/test-plan.md` for full test plan and coverage targets
