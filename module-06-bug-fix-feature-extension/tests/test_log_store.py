import os
import sqlite3
from datetime import datetime, timedelta, timezone
from src.log_store import init_db, store_entries, query_errors_in_window, count_by_service


def _entry(ts, svc, level, msg="test", event_id=None):
    return {
        "timestamp_dt": ts,
        "service": svc,
        "level": level,
        "message": msg,
        "event_id": event_id,
    }


BASE = datetime(2026, 1, 15, 14, 0, 0, tzinfo=timezone.utc)


def test_init_creates_table(tmp_path):
    db_path = str(tmp_path / "test.db")
    conn = init_db(db_path)
    tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    table_names = [r["name"] for r in tables]
    assert "log_entries" in table_names
    conn.close()


def test_init_creates_db_file(tmp_path):
    db_path = str(tmp_path / "subdir" / "test.db")
    conn = init_db(db_path)
    assert os.path.isfile(db_path)
    conn.close()


def test_store_entries_inserts_rows(tmp_path):
    conn = init_db(str(tmp_path / "test.db"))
    entries = [
        _entry(BASE, "auth", "ERROR"),
        _entry(BASE + timedelta(seconds=10), "auth", "INFO"),
        _entry(BASE + timedelta(seconds=20), "billing", "ERROR"),
    ]
    count = store_entries(conn, entries)
    assert count == 3
    rows = conn.execute("SELECT count(*) as c FROM log_entries").fetchone()
    assert rows["c"] == 3
    conn.close()


def test_store_empty_list(tmp_path):
    conn = init_db(str(tmp_path / "test.db"))
    count = store_entries(conn, [])
    assert count == 0
    conn.close()


def test_query_errors_in_window(tmp_path):
    conn = init_db(str(tmp_path / "test.db"))
    entries = [
        _entry(BASE, "auth", "ERROR"),
        _entry(BASE + timedelta(seconds=10), "auth", "INFO"),
        _entry(BASE + timedelta(seconds=20), "auth", "CRITICAL"),
    ]
    store_entries(conn, entries)
    results = query_errors_in_window(conn, BASE, BASE + timedelta(seconds=120))
    assert len(results) == 2  # ERROR + CRITICAL, not INFO
    conn.close()


def test_query_errors_by_service(tmp_path):
    conn = init_db(str(tmp_path / "test.db"))
    entries = [
        _entry(BASE, "auth", "ERROR"),
        _entry(BASE + timedelta(seconds=10), "billing", "ERROR"),
    ]
    store_entries(conn, entries)
    results = query_errors_in_window(conn, BASE, BASE + timedelta(seconds=120), service="auth")
    assert len(results) == 1
    assert results[0]["service"] == "auth"
    conn.close()


def test_query_outside_window(tmp_path):
    conn = init_db(str(tmp_path / "test.db"))
    entries = [_entry(BASE, "auth", "ERROR")]
    store_entries(conn, entries)
    future = BASE + timedelta(hours=1)
    results = query_errors_in_window(conn, future, future + timedelta(seconds=120))
    assert len(results) == 0
    conn.close()


def test_count_by_service(tmp_path):
    conn = init_db(str(tmp_path / "test.db"))
    entries = [
        _entry(BASE, "auth", "ERROR"),
        _entry(BASE + timedelta(seconds=5), "auth", "ERROR"),
        _entry(BASE + timedelta(seconds=10), "auth", "CRITICAL"),
        _entry(BASE + timedelta(seconds=15), "billing", "ERROR"),
    ]
    store_entries(conn, entries)
    counts = count_by_service(conn, BASE, BASE + timedelta(seconds=120))
    auth = [c for c in counts if c["service"] == "auth"][0]
    billing = [c for c in counts if c["service"] == "billing"][0]
    assert auth["error_count"] == 2
    assert auth["critical_count"] == 1
    assert billing["error_count"] == 1
    assert billing["critical_count"] == 0
    conn.close()
