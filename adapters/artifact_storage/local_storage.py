"""Local filesystem-backed artifact storage."""

import json
import os
from pathlib import Path
import tempfile
from typing import Any

from app.core.exceptions import StorageError


class LocalArtifactStorage:
    """Persist JSON and text artifacts inside a single base directory."""

    def __init__(self, base_dir: str | Path) -> None:
        self.base_dir = Path(base_dir)
        try:
            self.base_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise StorageError(
                f"Failed to create artifact directory '{self.base_dir}': {exc}"
            ) from exc

    def _resolve(self, relative_path: str | Path) -> Path:
        relative = Path(os.fspath(relative_path).replace("\\", "/"))

        if relative.is_absolute():
            raise StorageError(
                f"Artifact path must be relative: {relative_path}"
            )

        base = self.base_dir.resolve()
        target = (base / relative).resolve()

        if target != base and base not in target.parents:
            raise StorageError(
                f"Artifact path escapes storage directory: {relative_path}"
            )

        if target == base:
            raise StorageError("Artifact path must point to a file.")

        return target

    def save_text(self, relative_path: str | Path, content: str) -> Path:
        target = self._resolve(relative_path)

        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            descriptor, temp_name = tempfile.mkstemp(
                dir=target.parent,
                prefix=".tmp-",
                suffix=target.suffix,
            )
            try:
                with os.fdopen(
                    descriptor,
                    "w",
                    encoding="utf-8",
                    newline="\n",
                ) as handle:
                    handle.write(content)
                os.replace(temp_name, target)
            except Exception:
                try:
                    os.unlink(temp_name)
                except OSError:
                    pass
                raise
        except OSError as exc:
            raise StorageError(
                f"Failed to write artifact '{relative_path}': {exc}"
            ) from exc

        return target

    def save_json(self, relative_path: str | Path, data: Any) -> Path:
        try:
            serialized = json.dumps(
                data,
                indent=2,
                ensure_ascii=False,
                default=str,
            )
        except (TypeError, ValueError) as exc:
            raise StorageError(
                f"Failed to serialize artifact '{relative_path}': {exc}"
            ) from exc

        return self.save_text(relative_path, serialized + "\n")

    def read_text(self, relative_path: str | Path) -> str:
        target = self._resolve(relative_path)
        try:
            return target.read_text(encoding="utf-8")
        except OSError as exc:
            raise StorageError(
                f"Failed to read artifact '{relative_path}': {exc}"
            ) from exc

    def read_json(self, relative_path: str | Path) -> Any:
        text = self.read_text(relative_path)
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise StorageError(
                f"Artifact '{relative_path}' is not valid JSON: {exc}"
            ) from exc

    def exists(self, relative_path: str | Path) -> bool:
        return self._resolve(relative_path).exists()
