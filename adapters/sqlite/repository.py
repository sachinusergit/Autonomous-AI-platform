"""SQLite-backed persistence for QA pipeline runs."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
import sqlite3

from pydantic import ValidationError

from app.core.exceptions import StorageError
from domain.run import RunRecord


class SQLiteRunRepository:
    """Store QA run records as JSON payloads in a local SQLite database."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        try:
            self.database_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise StorageError(
                f"Failed to create database directory: {exc}"
            ) from exc
        self._initialize()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        try:
            connection = sqlite3.connect(
                self.database_path,
                timeout=30,
            )
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA journal_mode=WAL")
        except sqlite3.Error as exc:
            raise StorageError(
                f"Failed to connect to run database: {exc}"
            ) from exc

        try:
            with connection:
                yield connection
        except sqlite3.Error as exc:
            raise StorageError(
                f"Run database operation failed: {exc}"
            ) from exc
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS qa_runs (
                    run_id TEXT PRIMARY KEY,
                    feature TEXT NOT NULL,
                    status TEXT NOT NULL,
                    model_name TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    completed_at TEXT,
                    payload TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_qa_runs_created_at
                ON qa_runs (created_at DESC)
                """
            )

    def save(self, record: RunRecord) -> None:
        payload = record.model_dump_json()
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO qa_runs (
                    run_id,
                    feature,
                    status,
                    model_name,
                    created_at,
                    completed_at,
                    payload
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(run_id) DO UPDATE SET
                    feature = excluded.feature,
                    status = excluded.status,
                    model_name = excluded.model_name,
                    created_at = excluded.created_at,
                    completed_at = excluded.completed_at,
                    payload = excluded.payload
                """,
                (
                    record.run_id,
                    record.feature,
                    record.status.value,
                    record.model_name,
                    record.created_at.isoformat(),
                    (
                        record.completed_at.isoformat()
                        if record.completed_at is not None
                        else None
                    ),
                    payload,
                ),
            )

    def _load(self, row: sqlite3.Row) -> RunRecord:
        try:
            return RunRecord.model_validate_json(row["payload"])
        except ValidationError as exc:
            raise StorageError(
                f"Stored run '{row['run_id']}' is corrupt: {exc}"
            ) from exc

    def get(self, run_id: str) -> RunRecord | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT payload, run_id FROM qa_runs WHERE run_id = ?",
                (run_id,),
            ).fetchone()

        if row is None:
            return None

        return self._load(row)

    def list_runs(
        self,
        limit: int = 50,
        offset: int = 0,
    ) -> list[RunRecord]:
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT payload, run_id
                FROM qa_runs
                ORDER BY created_at DESC, run_id DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()

        return [self._load(row) for row in rows]

    def count(self) -> int:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS total FROM qa_runs"
            ).fetchone()
        return int(row["total"])
