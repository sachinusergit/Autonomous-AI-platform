from datetime import datetime, timezone
import sqlite3

import pytest

from adapters.sqlite import SQLiteRunRepository
from app.core.exceptions import StorageError
from domain.run import RunStatus
from tests.helpers import make_run_record


def test_save_get_roundtrip(tmp_path):
    repository = SQLiteRunRepository(tmp_path / "runs.db")

    assert repository.count() == 0
    assert repository.get("missing") is None

    record = make_run_record()
    repository.save(record)

    loaded = repository.get(record.run_id)

    assert loaded is not None
    assert loaded.run_id == record.run_id
    assert loaded.feature == record.feature
    assert loaded.status == RunStatus.COMPLETED
    assert loaded.test_cases.counts() == record.test_cases.counts()
    assert loaded.requirement_analysis is not None
    assert (
        loaded.requirement_analysis.summary
        == record.requirement_analysis.summary
    )
    assert repository.count() == 1


def test_save_upserts_existing_run(tmp_path):
    repository = SQLiteRunRepository(tmp_path / "runs.db")
    record = make_run_record()
    repository.save(record)

    updated = record.model_copy(
        update={
            "status": RunStatus.FAILED,
            "feature": "renamed",
        }
    )
    repository.save(updated)

    assert repository.count() == 1
    loaded = repository.get(record.run_id)
    assert loaded is not None
    assert loaded.status == RunStatus.FAILED
    assert loaded.feature == "renamed"


def test_list_runs_orders_newest_first_and_paginates(tmp_path):
    repository = SQLiteRunRepository(tmp_path / "runs.db")
    old_record = make_run_record(
        run_id="run-old",
        created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    new_record = make_run_record(
        run_id="run-new",
        created_at=datetime(2026, 1, 2, tzinfo=timezone.utc),
    )
    repository.save(old_record)
    repository.save(new_record)

    assert [item.run_id for item in repository.list_runs()] == [
        "run-new",
        "run-old",
    ]
    assert [
        item.run_id for item in repository.list_runs(limit=1)
    ] == ["run-new"]
    assert [
        item.run_id
        for item in repository.list_runs(limit=1, offset=1)
    ] == ["run-old"]


def test_records_persist_across_repository_instances(tmp_path):
    database_path = tmp_path / "runs.db"
    SQLiteRunRepository(database_path).save(make_run_record())

    reopened = SQLiteRunRepository(database_path)

    assert reopened.count() == 1
    assert reopened.get("run-123") is not None


def test_corrupt_payload_raises_storage_error(tmp_path):
    database_path = tmp_path / "runs.db"
    repository = SQLiteRunRepository(database_path)
    repository.save(make_run_record())

    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "UPDATE qa_runs SET payload = ? WHERE run_id = ?",
            ("not-json", "run-123"),
        )

    with pytest.raises(StorageError, match="corrupt"):
        repository.get("run-123")
