import os
import yaml
from unittest.mock import patch
from src.processor import load_config, _validate_config, process, _configure_logging
from src.alert_adapter import AlertAdapter, AlertResult
from src.log_store import init_db, store_entries


# --- Config failure cases ---

def test_load_config_file_not_found():
    cfg = load_config("/nonexistent/config.yml")
    assert cfg == {}


def test_load_config_invalid_yaml(tmp_path):
    bad = tmp_path / "bad.yml"
    bad.write_text(": : : invalid yaml [[[", encoding="utf-8")
    cfg = load_config(str(bad))
    assert cfg == {}


def test_load_config_empty_file(tmp_path):
    empty = tmp_path / "empty.yml"
    empty.write_text("", encoding="utf-8")
    cfg = load_config(str(empty))
    assert cfg == {}


def test_validate_config_missing_sections():
    assert _validate_config({}) is False
    assert _validate_config({"thresholds": {}}) is False
    assert _validate_config({"thresholds": {}, "alerting": {}, "logging": {}}) is True


# --- Alert failure cases ---

def test_alert_empty_webhook_url():
    adapter = AlertAdapter(webhook_url="", timeout_seconds=1, fail_open=True)
    result = adapter.send_alert({"test": True})
    assert result.ok is False
    assert "no_webhook_url" in result.message


def test_alert_unreachable_webhook():
    adapter = AlertAdapter(webhook_url="https://example.invalid/webhook", timeout_seconds=1, fail_open=True)
    result = adapter.send_alert({"test": True})
    assert result.ok is False


# --- Processor failure cases ---

def test_process_missing_log_file(tmp_path):
    service_log = tmp_path / "service.log"
    cfg = {
        "thresholds": {"window_seconds": 120, "error_count_threshold": 3, "per_service": True, "critical_immediate": True},
        "alerting": {"webhook_url": "", "timeout_seconds": 1, "fail_open": True},
        "logging": {"service_log_path": str(service_log), "level": "INFO"},
    }
    _configure_logging(cfg["logging"])
    result = process("/nonexistent/app.log", cfg)
    assert result["entries"] == 0
    assert result["malformed"] == 0


# --- DB failure cases ---

def test_db_init_creates_directory(tmp_path):
    db_path = str(tmp_path / "deep" / "nested" / "test.db")
    conn = init_db(db_path)
    assert os.path.isfile(db_path)
    conn.close()


def test_processor_works_without_db(tmp_path):
    log_path = tmp_path / "app.log"
    log_path.write_text(
        '{"timestamp":"2026-01-15T14:00:00Z","service":"auth","level":"INFO","message":"ok"}\n',
        encoding="utf-8"
    )
    service_log = tmp_path / "service.log"
    cfg = {
        "thresholds": {"window_seconds": 120, "error_count_threshold": 3, "per_service": True, "critical_immediate": True},
        "alerting": {"webhook_url": "", "timeout_seconds": 1, "fail_open": True},
        "logging": {"service_log_path": str(service_log), "level": "INFO"},
        "database": {"enabled": False},
    }
    _configure_logging(cfg["logging"])
    result = process(str(log_path), cfg)
    assert result["entries"] == 1
