from pathlib import Path

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from dispatchlens.contracts import Issue

SCHEMA = Path(__file__).resolve().parents[1] / "sql" / "schema.sql"


class Store:
    def __init__(self, url: str) -> None:
        self.pool = ConnectionPool(
            url, min_size=1, max_size=5, kwargs={"row_factory": dict_row}, open=True
        )
        with self.pool.connection(timeout=30) as conn:
            conn.execute(SCHEMA.read_text())

    def close(self) -> None:
        self.pool.close()

    def save(self, source: str, record: dict, issues: list[Issue], received_at) -> int:
        with self.pool.connection() as conn:
            row = conn.execute(
                "INSERT INTO records (source, event_id, payload, received_at, passed) "
                "VALUES (%s, %s, %s, %s, %s) RETURNING id",
                (source, record.get("event_id"), Jsonb(record), received_at, not issues),
            ).fetchone()
            for issue in issues:
                conn.execute(
                    "INSERT INTO issues (record_id, kind, field, detail) VALUES (%s, %s, %s, %s)",
                    (row["id"], issue.kind, issue.field, issue.detail),
                )
        return row["id"]

    def query(self, sql: str, params: tuple = ()) -> list[dict]:
        with self.pool.connection() as conn:
            return conn.execute(sql, params).fetchall()

    def prune(self, keep: int = 20000) -> None:
        with self.pool.connection() as conn:
            conn.execute(
                "DELETE FROM records WHERE id < (SELECT max(id) FROM records) - %s", (keep,)
            )
