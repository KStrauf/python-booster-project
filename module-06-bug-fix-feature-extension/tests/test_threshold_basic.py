from datetime import datetime, timezone, timedelta
from src.threshold import evaluate

def _e(ts, svc, level):
    return {"timestamp_dt": ts, "timestamp": ts.isoformat(), "service": svc, "level": level, "message": "m"}

def test_threshold_not_met_with_low_error_count():
    base = datetime(2026, 1, 15, 14, 0, 0, tzinfo=timezone.utc)
    entries = [
        _e(base + timedelta(seconds=10), "auth", "ERROR"),
        _e(base + timedelta(seconds=20), "auth", "INFO"),
    ]
    cfg = {"window_seconds": 120, "error_count_threshold": 3, "per_service": True, "critical_immediate": True}
    decisions = evaluate(entries, cfg)
    d = [x for x in decisions if x.scope == "auth"][0]
    assert d.should_alert is False

def test_critical_immediate_triggers():
    base = datetime(2026, 1, 15, 14, 0, 0, tzinfo=timezone.utc)
    entries = [
        _e(base + timedelta(seconds=10), "billing", "CRITICAL"),
    ]
    cfg = {"window_seconds": 120, "error_count_threshold": 3, "per_service": True, "critical_immediate": True}
    decisions = evaluate(entries, cfg)
    d = [x for x in decisions if x.scope == "billing"][0]
    assert d.should_alert is True
    assert d.reason == "critical_immediate"


def test_boundary_inclusive():
    """Entry at exact window_start must be counted (TDD: fails before fix, passes after)."""
    base = datetime(2026, 1, 15, 14, 0, 0, tzinfo=timezone.utc)
    # 3 errors: at window_start (base), +10s, +20s — all within 120s window
    entries = [
        _e(base, "auth", "ERROR"),
        _e(base + timedelta(seconds=10), "auth", "ERROR"),
        _e(base + timedelta(seconds=20), "auth", "ERROR"),
    ]
    cfg = {"window_seconds": 120, "error_count_threshold": 3, "per_service": True, "critical_immediate": False}
    decisions = evaluate(entries, cfg)
    d = [x for x in decisions if x.scope == "auth"][0]
    # The entry at exactly window_start=base must be included for count to reach 3
    assert d.should_alert is True
    assert d.error_count == 3


def test_threshold_met_with_enough_errors():
    base = datetime(2026, 1, 15, 14, 0, 0, tzinfo=timezone.utc)
    entries = [
        _e(base + timedelta(seconds=10), "payments", "ERROR"),
        _e(base + timedelta(seconds=20), "payments", "ERROR"),
        _e(base + timedelta(seconds=30), "payments", "ERROR"),
    ]
    cfg = {"window_seconds": 120, "error_count_threshold": 3, "per_service": True, "critical_immediate": False}
    decisions = evaluate(entries, cfg)
    d = [x for x in decisions if x.scope == "payments"][0]
    assert d.should_alert is True
    assert d.reason == "error_threshold_met"


def test_empty_entries_returns_no_alert():
    decisions = evaluate([], {"window_seconds": 120, "error_count_threshold": 3, "per_service": True, "critical_immediate": True})
    assert len(decisions) == 1
    assert decisions[0].should_alert is False
    assert decisions[0].reason == "no_entries"
