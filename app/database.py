import sqlite3
import os
from contextlib import contextmanager

DB_PATH = os.environ.get("DB_PATH", "/data/requests.db")


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                id          TEXT PRIMARY KEY,
                timestamp   TEXT NOT NULL,
                model       TEXT NOT NULL,
                input_tokens  INTEGER NOT NULL,
                output_tokens INTEGER NOT NULL,
                latency_ms  REAL NOT NULL,
                cost_usd    REAL NOT NULL,
                success     INTEGER NOT NULL DEFAULT 1,
                error_msg   TEXT
            )
        """)
        conn.commit()


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def insert_request(
    request_id: str,
    timestamp: str,
    model: str,
    input_tokens: int,
    output_tokens: int,
    latency_ms: float,
    cost_usd: float,
    success: bool = True,
    error_msg: str | None = None,
):
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO requests
              (id, timestamp, model, input_tokens, output_tokens,
               latency_ms, cost_usd, success, error_msg)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                request_id,
                timestamp,
                model,
                input_tokens,
                output_tokens,
                latency_ms,
                cost_usd,
                1 if success else 0,
                error_msg,
            ),
        )
        conn.commit()


def get_stats() -> dict:
    with get_conn() as conn:
        row = conn.execute("""
            SELECT
                COUNT(*)                          AS total_requests,
                SUM(CASE WHEN success=1 THEN 1 ELSE 0 END) AS successful_requests,
                SUM(CASE WHEN success=0 THEN 1 ELSE 0 END) AS failed_requests,
                AVG(CASE WHEN success=1 THEN latency_ms END) AS avg_latency_ms,
                SUM(cost_usd)                     AS total_cost_usd,
                SUM(input_tokens)                 AS total_input_tokens,
                SUM(output_tokens)                AS total_output_tokens
            FROM requests
        """).fetchone()
        total = row["total_requests"] or 0
        failed = row["failed_requests"] or 0
        return {
            "total_requests": total,
            "successful_requests": row["successful_requests"] or 0,
            "failed_requests": failed,
            "avg_latency_ms": round(row["avg_latency_ms"] or 0.0, 2),
            "total_cost_usd": round(row["total_cost_usd"] or 0.0, 6),
            "total_input_tokens": row["total_input_tokens"] or 0,
            "total_output_tokens": row["total_output_tokens"] or 0,
            "error_rate": round(failed / total, 4) if total else 0.0,
        }


def get_recent_requests(limit: int = 50) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, timestamp, model, input_tokens, output_tokens,
                   latency_ms, cost_usd, success, error_msg
            FROM requests
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_latency_over_time(limit: int = 200) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT timestamp, latency_ms
            FROM requests
            WHERE success = 1
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in reversed(rows)]


def get_cost_by_model() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT model, SUM(cost_usd) AS total_cost
            FROM requests
            GROUP BY model
            ORDER BY total_cost DESC
        """).fetchall()
        return [dict(r) for r in rows]
