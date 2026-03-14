from datetime import datetime, timezone
from src.parser import parse_log_line, parse_iso8601

def test_parse_valid_log_line():
    line = '{"ts":"2026-02-16T09:00:00Z","service":"svc","level":"error","message":"boom"}'
    entry, reason = parse_log_line(line)
    assert reason is None
    assert entry is not None
    assert entry.level == "ERROR"
    assert entry.service == "svc"
    assert entry.ts.tzinfo == timezone.utc

def test_parse_malformed_json():
    entry, reason = parse_log_line('{"ts":')
    assert entry is None
    assert reason == "malformed_json"

def test_parse_missing_fields():
    entry, reason = parse_log_line('{"ts":"2026-02-16T09:00:00Z"}')
    assert entry is None
    assert reason.startswith("missing_fields:")


# --- Timestamp format tests (BUG-5 fix) ---

def test_parse_iso8601_z_suffix():
    dt = parse_iso8601("2026-02-16T09:00:00Z")
    assert dt.tzinfo is not None
    assert dt.year == 2026

def test_parse_iso8601_offset_format():
    dt = parse_iso8601("2026-02-16T09:00:00+00:00")
    assert dt.tzinfo is not None
    assert dt.year == 2026

def test_parse_iso8601_naive_assumed_utc():
    dt = parse_iso8601("2026-02-16T09:00:00")
    assert dt.tzinfo is not None
    assert dt.tzinfo == timezone.utc

def test_parse_log_line_offset_timestamp():
    line = '{"ts":"2026-02-16T09:00:00+00:00","service":"svc","level":"ERROR","message":"ok"}'
    entry, reason = parse_log_line(line)
    assert reason is None
    assert entry is not None
    assert entry.ts.tzinfo is not None
