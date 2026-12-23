"""Local validation report storage. No authentication or tenant isolation."""

from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

DB_PATH = Path(__file__).resolve().parents[2] / "storage/fieldops.sqlite3"


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=5)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS validation_reports (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                accepted_count INTEGER NOT NULL,
                rejected_count INTEGER NOT NULL,
                report_json TEXT NOT NULL
            )
        """)
        conn.commit()
        return conn
    except Exception:
        conn.close()
        raise


def save_report(report):
    report_id = str(uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    encoded = json.dumps(report, allow_nan=False)

    with closing(connect()) as conn:
        with conn:
            conn.execute(
                "INSERT INTO validation_reports VALUES (?, ?, ?, ?, ?)",
                (
                    report_id,
                    created_at,
                    report["accepted_count"],
                    report["rejected_count"],
                    encoded,
                ),
            )

    return report_id


def list_reports(limit=20):
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100.")

    with closing(connect()) as conn:
        rows = conn.execute(
            """
            SELECT id, created_at, accepted_count, rejected_count
            FROM validation_reports
            ORDER BY created_at DESC, id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_report(report_id):
    with closing(connect()) as conn:
        row = conn.execute(
            """
            SELECT id, created_at, report_json
            FROM validation_reports WHERE id = ?
            """,
            (report_id,),
        ).fetchone()

    if row is None:
        return None

    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "report": json.loads(row["report_json"]),
    }
