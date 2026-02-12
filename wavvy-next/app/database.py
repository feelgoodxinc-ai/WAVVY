from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from typing import Generator

from app.config import settings

_CREATE_ARTICLES = """
CREATE TABLE IF NOT EXISTS articles (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    collected_date  TEXT    NOT NULL,
    rank            INTEGER,
    title           TEXT    NOT NULL,
    publisher       TEXT,
    published_at    TEXT,
    url             TEXT    NOT NULL,
    summary         TEXT,
    body            TEXT,
    view_count      INTEGER,
    source          TEXT    DEFAULT 'naver_api',
    created_at      TEXT    DEFAULT (datetime('now')),
    UNIQUE(collected_date, url)
);
"""

_CREATE_DAILY_REPORTS = """
CREATE TABLE IF NOT EXISTS daily_reports (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    report_date      TEXT    NOT NULL UNIQUE,
    summary          TEXT,
    theme            TEXT,
    keywords         TEXT,
    sentiment        TEXT,
    investment_ideas TEXT,
    risks            TEXT,
    raw_response     TEXT,
    model_used       TEXT,
    created_at       TEXT    DEFAULT (datetime('now'))
);
"""


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


@contextmanager
def get_db() -> Generator[sqlite3.Connection, None, None]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with get_db() as conn:
        conn.execute(_CREATE_ARTICLES)
        conn.execute(_CREATE_DAILY_REPORTS)
