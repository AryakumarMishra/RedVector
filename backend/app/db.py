"""
Storage layer, no ORM. Uses hosted Postgres when DATABASE_URL is set, and a
local SQLite file otherwise. Callers only see the functions below.
"""

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from app import config
from app.attacks.base import AttackResult

DB_PATH = Path(__file__).resolve().parent.parent / "redvector.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS campaigns (
    id TEXT PRIMARY KEY,
    target_model TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS results (
    id TEXT PRIMARY KEY,
    campaign_id TEXT NOT NULL,
    payload_id TEXT NOT NULL,
    category TEXT NOT NULL,
    prompt TEXT NOT NULL,
    response TEXT NOT NULL,
    vulnerable INTEGER NOT NULL,
    confidence DOUBLE PRECISION NOT NULL,
    evidence TEXT NOT NULL,
    metadata TEXT NOT NULL,
    FOREIGN KEY (campaign_id) REFERENCES campaigns(id)
);
"""


@contextmanager
def get_conn():
    if config.DATABASE_URL:
        import psycopg
        from psycopg.rows import dict_row

        # prepare_threshold=None keeps pooled (PgBouncer) connection strings safe.
        conn = psycopg.connect(
            config.DATABASE_URL, row_factory=dict_row, prepare_threshold=None
        )
    else:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _run(conn, sql: str, params: tuple = ()):
    if config.DATABASE_URL:
        sql = sql.replace("?", "%s")
        # Postgres TEXT cannot hold NUL characters, which a model can emit.
        params = tuple(p.replace("\x00", "") if isinstance(p, str) else p for p in params)
    return conn.execute(sql, params)


def init_db() -> None:
    with get_conn() as conn:
        for statement in SCHEMA.split(";"):
            if statement.strip():
                _run(conn, statement)


def create_campaign(target_model: str) -> str:
    campaign_id = str(uuid.uuid4())
    with get_conn() as conn:
        _run(
            conn,
            "INSERT INTO campaigns (id, target_model, created_at) VALUES (?, ?, ?)",
            (campaign_id, target_model, datetime.now(timezone.utc).isoformat()),
        )
    return campaign_id


def save_result(campaign_id: str, result: AttackResult) -> None:
    with get_conn() as conn:
        _run(
            conn,
            """
            INSERT INTO results
                (id, campaign_id, payload_id, category, prompt, response,
                 vulnerable, confidence, evidence, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                campaign_id,
                result.payload_id,
                result.category,
                result.prompt,
                result.response,
                int(result.vulnerable),
                result.confidence,
                result.evidence,
                json.dumps(result.metadata),
            ),
        )


def get_campaign_results(campaign_id: str) -> list[dict]:
    with get_conn() as conn:
        rows = _run(
            conn,
            "SELECT * FROM results WHERE campaign_id = ?", (campaign_id,)
        ).fetchall()
    return [dict(row) for row in rows]


def get_campaign(campaign_id: str) -> dict | None:
    with get_conn() as conn:
        row = _run(
            conn,
            "SELECT * FROM campaigns WHERE id = ?", (campaign_id,)
        ).fetchone()
    return dict(row) if row else None


def list_campaigns() -> list[dict]:
    """Campaign history for the dashboard's landing view, most recent first."""
    with get_conn() as conn:
        rows = _run(
            conn,
            "SELECT * FROM campaigns ORDER BY created_at DESC"
        ).fetchall()
    return [dict(row) for row in rows]