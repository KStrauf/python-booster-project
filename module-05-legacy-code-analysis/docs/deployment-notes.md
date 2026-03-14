# Deployment Notes — Log Monitoring Service (Module 5)

## Configuration Externalization
- All threshold rules, alerting settings, and logging config are externalized to `config/config.yml`
- File paths (`log_file`, `service_log_path`) are configurable — not hardcoded
- Threshold parameters (count, window, scope) can be adjusted without code changes
- **Gap:** No environment variable override support — config is YAML-only

## Secrets Handling
- **Current state:** Webhook URL stored in plaintext in `config/config.yml`
- **Risk:** Any user with file access can read the alert destination
- **Recommendation:** Use environment variables for sensitive values (e.g., `WEBHOOK_URL=${ALERT_WEBHOOK_URL}`) or a secrets manager
- **Note:** Training project uses placeholder URL `https://example.com/webhook` — not a real endpoint

## File Path Configurability
- Input log file: configurable via `input.log_file` in config
- Service log output: configurable via `logging.file_path` in config
- **Gap:** No CLI argument support in Module 5 — no `main()` or `argparse` exists
- **Gap:** No validation that paths exist before attempting to read/write

## Alert Adapter Mockability
- `processor.process_entries()` accepts `alert_func` as an injectable parameter — mockable for tests
- Alert adapter uses `urllib.request` from stdlib — no external HTTP client dependency
- `fail_open` flag allows testing without a real webhook endpoint
- Email/SMS provider stubs exist but are non-functional

## Dependencies
- **Runtime:** Python 3.10+, PyYAML (only external dependency)
- **No database, no message queue, no external services** beyond webhook
- **stdlib only** for HTTP: `urllib.request`, `json`, `logging`, `datetime`

## Deployment Checklist (Production-like)
- [ ] Replace placeholder webhook URL with real endpoint
- [ ] Move webhook URL to environment variable or secrets manager
- [ ] Verify `logs/` directory exists and is writable
- [ ] Verify `config/config.yml` is readable
- [ ] Set `logging.level` appropriately (INFO for production, DEBUG for troubleshooting)
- [ ] Review threshold rules match operational requirements
- [ ] Confirm `fail_open` setting matches SLA requirements
- [ ] Create a `main.py` entry point (Module 5 processor has none)
