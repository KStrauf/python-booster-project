from datetime import datetime, timedelta, timezone
from src.parser import parse_log_line, read_log_file
from src.threshold import evaluate


def _e(ts, svc, level):
    return {"timestamp_dt": ts, "timestamp": ts.isoformat(), "service": svc, "level": level, "message": "m"}


BASE = datetime(2026, 1, 15, 14, 0, 0, tzinfo=timezone.utc)


# --- Parser edge cases ---

def test_empty_line_returns_none():
    assert parse_log_line("") is None
    assert parse_log_line("   ") is None


def test_malformed_json_returns_none():
    assert parse_log_line('{"timestamp": "bad json') is None


def test_missing_message_field_returns_none():
    line = '{"timestamp":"2026-01-15T14:00:00Z","service":"auth","level":"INFO"}'
    assert parse_log_line(line) is None


def test_non_object_json_returns_none():
    assert parse_log_line("[1,2,3]") is None


def test_unknown_level_still_parsed():
    line = '{"timestamp":"2026-01-15T14:00:00Z","service":"auth","level":"TRACE","message":"ok"}'
    result = parse_log_line(line)
    assert result is not None
    assert result["level"] == "TRACE"


def test_long_message_parsed():
    long_msg = "x" * 10000
    line = f'{{"timestamp":"2026-01-15T14:00:00Z","service":"auth","level":"INFO","message":"{long_msg}"}}'
    result = parse_log_line(line)
    assert result is not None
    assert len(result["message"]) == 10000


# --- read_log_file edge cases ---

def test_empty_file_returns_empty(tmp_path):
    f = tmp_path / "empty.log"
    f.write_text("", encoding="utf-8")
    entries, malformed = read_log_file(str(f))
    assert entries == []
    assert malformed == 0


def test_file_not_found_returns_empty():
    entries, malformed = read_log_file("/nonexistent/path/to/file.log")
    assert entries == []
    assert malformed == 0


# --- Threshold edge cases ---

def test_only_info_logs_no_alert():
    entries = [
        _e(BASE, "auth", "INFO"),
        _e(BASE + timedelta(seconds=10), "auth", "INFO"),
    ]
    cfg = {"window_seconds": 120, "error_count_threshold": 3, "per_service": True, "critical_immediate": False}
    decisions = evaluate(entries, cfg)
    d = [x for x in decisions if x.scope == "auth"][0]
    assert d.should_alert is False


def test_duplicate_entries_counted():
    entries = [
        _e(BASE + timedelta(seconds=10), "auth", "ERROR"),
        _e(BASE + timedelta(seconds=10), "auth", "ERROR"),
        _e(BASE + timedelta(seconds=10), "auth", "ERROR"),
    ]
    cfg = {"window_seconds": 120, "error_count_threshold": 3, "per_service": True, "critical_immediate": False}
    decisions = evaluate(entries, cfg)
    d = [x for x in decisions if x.scope == "auth"][0]
    assert d.should_alert is True
    assert d.error_count == 3


def test_errors_outside_window_not_counted():
    entries = [
        _e(BASE, "auth", "ERROR"),
        _e(BASE + timedelta(seconds=200), "auth", "ERROR"),
        _e(BASE + timedelta(seconds=210), "auth", "ERROR"),
    ]
    cfg = {"window_seconds": 120, "error_count_threshold": 3, "per_service": True, "critical_immediate": False}
    decisions = evaluate(entries, cfg)
    d = [x for x in decisions if x.scope == "auth"][0]
    assert d.should_alert is False


def test_global_scope_evaluates_all_services():
    entries = [
        _e(BASE + timedelta(seconds=10), "auth", "ERROR"),
        _e(BASE + timedelta(seconds=20), "billing", "ERROR"),
        _e(BASE + timedelta(seconds=30), "auth", "ERROR"),
    ]
    cfg = {"window_seconds": 120, "error_count_threshold": 3, "per_service": False, "critical_immediate": False}
    decisions = evaluate(entries, cfg)
    assert len(decisions) == 1
    assert decisions[0].scope == "global"
    assert decisions[0].should_alert is True
