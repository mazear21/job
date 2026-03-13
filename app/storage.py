from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from dateutil import parser as dt_parser


SCHEMA = """
CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dedupe_key TEXT UNIQUE,
    source TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    excerpt TEXT,
    published_at TEXT,
    priority INTEGER,
    reason TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def _dedupe(source: str, url: str, title: str) -> str:
    return hashlib.sha256(f"{source}|{url}|{title}".encode("utf-8", errors="ignore")).hexdigest()


def init_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def insert_lead_if_new(db_path: Path, lead) -> bool:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            INSERT OR IGNORE INTO leads
            (dedupe_key, source, title, url, excerpt, published_at, priority, reason)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                _dedupe(lead.source, lead.url, lead.title),
                lead.source,
                lead.title,
                lead.url,
                lead.excerpt,
                lead.published_at.isoformat() if lead.published_at else None,
                lead.priority,
                lead.reason,
            ),
        )
        conn.commit()
        return conn.total_changes > 0
    finally:
        conn.close()


def purge_old_leads(db_path: Path, max_age_days: int) -> int:
    if max_age_days <= 0:
        return 0

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    deleted = 0
    try:
        rows = conn.execute("SELECT id, published_at, created_at FROM leads").fetchall()
        now = datetime.now(timezone.utc)
        for row in rows:
            ts_raw = row["published_at"] or row["created_at"]
            if not ts_raw:
                continue
            try:
                ts = dt_parser.parse(ts_raw)
            except Exception:
                continue
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)
            age_days = (now - ts).total_seconds() / 86400
            if age_days > max_age_days:
                conn.execute("DELETE FROM leads WHERE id = ?", (row["id"],))
                deleted += 1

        conn.commit()
        return deleted
    finally:
        conn.close()


def list_leads(
    db_path: Path,
    limit: int = 250,
    min_priority: int = 0,
    q: str = "",
    max_age_days: int = 7,
) -> list[dict]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        query = (
            "SELECT id, source, title, url, excerpt, published_at, priority, reason, created_at "
            "FROM leads WHERE priority >= ?"
        )
        params = [min_priority]
        if q.strip():
            query += " AND lower(title || ' ' || excerpt) LIKE ?"
            params.append(f"%{q.lower()}%")
        query += " ORDER BY priority DESC, COALESCE(published_at, created_at) DESC LIMIT ?"
        params.append(limit)
        rows = conn.execute(query, tuple(params)).fetchall()
        items = [dict(r) for r in rows]

        if max_age_days > 0:
            now = datetime.now(timezone.utc)
            fresh: list[dict] = []
            for item in items:
                ts_raw = item.get("published_at") or item.get("created_at")
                if not ts_raw:
                    continue
                try:
                    ts = dt_parser.parse(ts_raw)
                except Exception:
                    continue
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
                age_days = (now - ts).total_seconds() / 86400
                if 0 <= age_days <= max_age_days:
                    fresh.append(item)
            return fresh

        return items
    finally:
        conn.close()
