"""SQLite3 persistence layer for parsed log entries.

Uses stdlib sqlite3 — zero external dependencies.
All SQL uses parameterized queries to prevent injection.
"""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS log_entries (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp_dt  TEXT    NOT NULL,
    service       TEXT    NOT NULL,
    level         TEXT    NOT NULL,
    message       TEXT    NOT NULL,
    event_id      TEXT,
    ingested_at   TEXT    NOT NULL
);
"""

_CREATE_INDEX = """
CREATE INDEX IF NOT EXISTS idx_ts_level
    ON log_entries (timestamp_dt, level);
"""


def init_db(db_path: str) -> sqlite3.Connection:
    """Create (or open) the SQLite database and ensure the schema exists."""
    db_dir = os.path.dirname(db_path)
    if db_dir and not os.path.isdir(db_dir):
        os.makedirs(db_dir, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute(_CREATE_TABLE)
    conn.execute(_CREATE_INDEX)
    conn.commit()
    return conn


def store_entries(conn: sqlite3.Connection, entries: List[Dict[str, Any]]) -> int:
    """Insert parsed log entries into the database.

    Returns the number of rows inserted.
    """
    if not entries:
        return 0

    now = datetime.now(timezone.utc).isoformat()
    rows = [
        (
            e["timestamp_dt"].isoformat(),
            e["service"],
            e["level"],
            e["message"],
            e.get("event_id"),
            now,
        )
        for e in entries
    ]
    conn.executemany(
        "INSERT INTO log_entries (timestamp_dt, service, level, message, event_id, ingested_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    return len(rows)


def query_errors_in_window(
    conn: sqlite3.Connection,
    window_start: datetime,
    window_end: datetime,
    service: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Query ERROR/CRITICAL entries within a time window.

    Optionally filter by service name.
    """
    sql = (
        "SELECT * FROM log_entries "
        "WHERE level IN ('ERROR', 'CRITICAL') "
        "AND timestamp_dt >= ? AND timestamp_dt <= ?"
    )
    params: list = [window_start.isoformat(), window_end.isoformat()]

    if service is not None:
        sql += " AND service = ?"
        params.append(service)

    sql += " ORDER BY timestamp_dt"
    rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def count_by_service(
    conn: sqlite3.Connection,
    window_start: datetime,
    window_end: datetime,
) -> List[Dict[str, Any]]:
    """Return error/critical counts grouped by service within a time window."""
    sql = (
        "SELECT service, "
        "  SUM(CASE WHEN level = 'ERROR' THEN 1 ELSE 0 END) AS error_count, "
        "  SUM(CASE WHEN level = 'CRITICAL' THEN 1 ELSE 0 END) AS critical_count "
        "FROM log_entries "
        "WHERE level IN ('ERROR', 'CRITICAL') "
        "AND timestamp_dt >= ? AND timestamp_dt <= ? "
        "GROUP BY service ORDER BY service"
    )
    rows = conn.execute(sql, [window_start.isoformat(), window_end.isoformat()]).fetchall()
    return [dict(r) for r in rows]
