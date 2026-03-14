# Log Monitoring Service (Legacy Code)

This repository is intentionally **legacy-style** code used for Module 5–6 activities:
- Read architecture + infer behavior
- Examine change history
- Map data flow
- AI-assisted legacy reading (disciplined)
- **Module 6: Bug Fix & Feature Extension**
  - Identify root cause
  - Write failing test first
  - Implement minimal fix
  - Add new feature safely
  - Improve validation + exception handling + logging

## Quick Start

### 1) Create venv + install deps
```bash
python -m venv .venv
source .venv/bin/activate  # (Windows: .venv\Scripts\activate)
pip install -r requirements.txt
```

### 2) Run tests
```bash
pytest -q
```

### 3) Run the service (process application.log)
```bash
python -m src.processor --config config/config.yml --logfile logs/application.log
```

## Project Structure

```
src/
  parser.py
  threshold.py
  processor.py
  alert_adapter.py

logs/
  application.log
  service.log

config/
  config.yml

docs/
  runbook.md
  ai-prompt-log.md
```

## Traceability: Module 5 Findings → Module 6 Fixes

| Finding (Module 5) | Action (Module 6) |
|--------------------|--------------------|
| Boundary bug in threshold window | Fixed `_within_window()`: `>` → `>=` (inclusive) |
| No FileNotFoundError handling | Added `FileNotFoundError`/`PermissionError` handling in `read_log_file()` |
| No config validation | Added `_validate_config()` in `processor.py` |
| No YAML error handling | Added `yaml.YAMLError` catch in `load_config()` |
| Broad `except Exception` | Replaced with `HTTPError`/`URLError`/`OSError` in `alert_adapter.py` |
| No persistence layer | Added `log_store.py` with SQLite3 |
| No logs directory creation | Added `os.makedirs()` in `_configure_logging()` |
| Alert success logged at WARNING | Changed to INFO level |
| No DB layer | Added `database` section to `config.yml` |

> NOTE: This is a **teaching repo**. Some behavior is intentionally imperfect to support debugging, test-first repairs, and safe feature extension.
