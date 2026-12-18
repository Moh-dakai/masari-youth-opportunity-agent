"""Tiny SQLite persistence layer for Masari."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
    id TEXT PRIMARY KEY,
    data TEXT NOT NULL,
    story TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS matches (
    student_id TEXT NOT NULL,
    opportunity_id TEXT NOT NULL,
    fit_score INTEGER NOT NULL,
    eligibility TEXT NOT NULL,
    reasons TEXT NOT NULL,
    gaps TEXT NOT NULL,
    dimensions TEXT NOT NULL,
    scored_at TEXT NOT NULL,
    PRIMARY KEY (student_id, opportunity_id)
);
CREATE TABLE IF NOT EXISTS roadmaps (
    student_id TEXT PRIMARY KEY,
    data TEXT NOT NULL,
    generated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS essays (
    id TEXT PRIMARY KEY,
    student_id TEXT NOT NULL,
    opportunity_id TEXT NOT NULL,
    story TEXT NOT NULL DEFAULT '',
    result TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS interview_sessions (
    id TEXT PRIMARY KEY,
    student_id TEXT NOT NULL,
    opportunity_id TEXT,
    questions TEXT NOT NULL,
    evaluation TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS applications (
    id TEXT PRIMARY KEY,
    student_id TEXT NOT NULL,
    opportunity_id TEXT NOT NULL,
    status TEXT NOT NULL,
    next_step TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reminders (
    id TEXT PRIMARY KEY,
    student_id TEXT NOT NULL,
    application_id TEXT,
    opportunity_id TEXT,
    due_date TEXT NOT NULL,
    message TEXT NOT NULL,
    done INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_runs (
    id TEXT PRIMARY KEY,
    student_id TEXT NOT NULL,
    message TEXT NOT NULL,
    trace TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS demo_meta (
    k TEXT PRIMARY KEY,
    v TEXT NOT NULL
);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    path = config.db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(SCHEMA)


def query_all(sql: str, params: tuple = ()) -> list[sqlite3.Row]:
    with get_conn() as conn:
        return list(conn.execute(sql, params).fetchall())


def query_one(sql: str, params: tuple = ()) -> sqlite3.Row | None:
    with get_conn() as conn:
        return conn.execute(sql, params).fetchone()


def execute(sql: str, params: tuple = ()) -> None:
    with get_conn() as conn:
        conn.execute(sql, params)


def jdump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def jload(raw: str | None, default: Any = None) -> Any:
    if raw is None:
        return default
    try:
        return json.loads(raw)
    except Exception:
        return default


def set_meta(key: str, value: str) -> None:
    execute(
        "INSERT INTO demo_meta(k, v) VALUES (?, ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v",
        (key, value),
    )


def get_meta(key: str) -> str | None:
    row = query_one("SELECT v FROM demo_meta WHERE k = ?", (key,))
    return row["v"] if row else None
