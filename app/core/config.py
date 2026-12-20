"""Environment-backed configuration for the QA application."""

from dataclasses import dataclass
from functools import lru_cache
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

_ALLOWED_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer.") from exc


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number.") from exc


@dataclass(frozen=True)
class Settings:
    """Central application, LLM, storage, and API configuration."""

    ollama_base_url: str = "http://127.0.0.1:11434"
    model_name: str = "qwen2.5-coder:3b"
    model_context_size: int = 4096
    model_temperature: float = 0.1
    model_timeout: int = 180
    llm_max_retries: int = 2
    llm_retry_backoff_seconds: float = 1.0
    max_requirement_length: int = 20000
    cases_per_category: int = 1
    output_dir: Path = Path("outputs")
    log_level: str = "INFO"
    api_key: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.output_dir, Path):
            object.__setattr__(self, "output_dir", Path(self.output_dir))

        if not self.ollama_base_url.strip():
            raise ValueError("OLLAMA_BASE_URL cannot be empty.")
        object.__setattr__(
            self,
            "ollama_base_url",
            self.ollama_base_url.strip().rstrip("/"),
        )

        if not self.model_name.strip():
            raise ValueError("OLLAMA_MODEL_NAME cannot be empty.")
        object.__setattr__(self, "model_name", self.model_name.strip())

        if self.model_context_size <= 0:
            raise ValueError("OLLAMA_MODEL_CONTEXT_SIZE must be positive.")

        if not 0.0 <= self.model_temperature <= 2.0:
            raise ValueError(
                "OLLAMA_MODEL_TEMPERATURE must be between 0 and 2."
            )

        if self.model_timeout <= 0:
            raise ValueError("OLLAMA_MODEL_TIMEOUT must be positive.")

        if not 0 <= self.llm_max_retries <= 10:
            raise ValueError("QA_LLM_MAX_RETRIES must be between 0 and 10.")

        if not 0.0 <= self.llm_retry_backoff_seconds <= 60.0:
            raise ValueError(
                "QA_LLM_RETRY_BACKOFF_SECONDS must be between 0 and 60."
            )

        if self.max_requirement_length < 1:
            raise ValueError(
                "QA_MAX_REQUIREMENT_LENGTH must be positive."
            )

        if not 1 <= self.cases_per_category <= 5:
            raise ValueError(
                "QA_CASES_PER_CATEGORY must be between 1 and 5."
            )

        normalized_level = self.log_level.strip().upper()
        if normalized_level not in _ALLOWED_LOG_LEVELS:
            raise ValueError(
                "QA_LOG_LEVEL must be one of: "
                + ", ".join(sorted(_ALLOWED_LOG_LEVELS))
            )
        object.__setattr__(self, "log_level", normalized_level)

        if self.api_key is not None:
            stripped_key = self.api_key.strip()
            object.__setattr__(
                self,
                "api_key",
                stripped_key or None,
            )

    @property
    def test_cases_dir(self) -> Path:
        return self.output_dir / "generated_test_cases"

    @property
    def reports_dir(self) -> Path:
        return self.output_dir / "reports"

    @property
    def runs_dir(self) -> Path:
        return self.output_dir / "runs"

    @property
    def database_path(self) -> Path:
        return self.output_dir / "qa_runs.db"

    @classmethod
    def from_environment(cls) -> "Settings":
        """Load configuration from environment variables."""

        raw_api_key = os.getenv("QA_API_KEY")

        return cls(
            ollama_base_url=os.getenv(
                "OLLAMA_BASE_URL",
                "http://127.0.0.1:11434",
            ),
            model_name=os.getenv(
                "OLLAMA_MODEL_NAME",
                "qwen2.5-coder:3b",
            ),
            model_context_size=_env_int(
                "OLLAMA_MODEL_CONTEXT_SIZE",
                4096,
            ),
            model_temperature=_env_float(
                "OLLAMA_MODEL_TEMPERATURE",
                0.1,
            ),
            model_timeout=_env_int(
                "OLLAMA_MODEL_TIMEOUT",
                180,
            ),
            llm_max_retries=_env_int("QA_LLM_MAX_RETRIES", 2),
            llm_retry_backoff_seconds=_env_float(
                "QA_LLM_RETRY_BACKOFF_SECONDS",
                1.0,
            ),
            max_requirement_length=_env_int(
                "QA_MAX_REQUIREMENT_LENGTH",
                20000,
            ),
            cases_per_category=_env_int("QA_CASES_PER_CATEGORY", 1),
            output_dir=Path(
                os.getenv("QA_OUTPUT_DIR", "outputs").strip() or "outputs"
            ),
            log_level=os.getenv("QA_LOG_LEVEL", "INFO"),
            api_key=raw_api_key,
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""

    return Settings.from_environment()
