import pytest

from adapters.artifact_storage import LocalArtifactStorage
from app.core.exceptions import StorageError


def test_storage_creates_base_directory(tmp_path):
    base = tmp_path / "nested" / "artifacts"
    storage = LocalArtifactStorage(base)
    assert storage.base_dir.is_dir()


def test_save_and_read_text_roundtrip(tmp_path):
    storage = LocalArtifactStorage(tmp_path)

    path = storage.save_text("reports/run.md", "# Report\n")

    assert path.exists()
    assert storage.exists("reports/run.md")
    assert storage.read_text("reports/run.md") == "# Report\n"
    assert path.read_text(encoding="utf-8") == "# Report\n"


def test_save_text_overwrites_existing_artifact(tmp_path):
    storage = LocalArtifactStorage(tmp_path)
    storage.save_text("notes.txt", "first")
    storage.save_text("notes.txt", "second")
    assert storage.read_text("notes.txt") == "second"


def test_save_and_read_json_roundtrip(tmp_path):
    storage = LocalArtifactStorage(tmp_path)
    payload = {
        "feature": "login",
        "categories": {"positive": [{"id": "TC_001"}]},
        "label": "café",
    }

    storage.save_json("runs/run-1/result.json", payload)

    assert storage.read_json("runs/run-1/result.json") == payload
    raw = storage.read_text("runs/run-1/result.json")
    assert "café" in raw


@pytest.mark.parametrize(
    "bad_path",
    [
        "../escape.txt",
        "runs/../../escape.txt",
        "/absolute.txt",
        "..\\escape.txt",
        ".",
    ],
)
def test_storage_rejects_paths_outside_base_directory(tmp_path, bad_path):
    storage = LocalArtifactStorage(tmp_path)

    with pytest.raises(StorageError):
        storage.save_text(bad_path, "data")

    with pytest.raises(StorageError):
        storage.read_text(bad_path)


def test_read_missing_artifact_raises_storage_error(tmp_path):
    storage = LocalArtifactStorage(tmp_path)

    with pytest.raises(StorageError):
        storage.read_text("missing.txt")


def test_read_invalid_json_raises_storage_error(tmp_path):
    storage = LocalArtifactStorage(tmp_path)
    storage.save_text("broken.json", "not json")

    with pytest.raises(StorageError):
        storage.read_json("broken.json")
