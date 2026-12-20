from pathlib import Path

import pytest

from app.core.config import Settings

_ENV_KEYS = [
    "OLLAMA_BASE_URL",
    "OLLAMA_MODEL_NAME",
    "OLLAMA_MODEL_CONTEXT_SIZE",
    "OLLAMA_MODEL_TEMPERATURE",
    "OLLAMA_MODEL_TIMEOUT",
    "QA_LLM_MAX_RETRIES",
    "QA_LLM_RETRY_BACKOFF_SECONDS",
    "QA_MAX_REQUIREMENT_LENGTH",
    "QA_CASES_PER_CATEGORY",
    "QA_OUTPUT_DIR",
    "QA_LOG_LEVEL",
    "QA_API_KEY",
]


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for key in _ENV_KEYS:
        monkeypatch.delenv(key, raising=False)


def test_from_environment_uses_safe_defaults():
    settings = Settings.from_environment()

    assert settings.ollama_base_url == "http://127.0.0.1:11434"
    assert settings.model_name == "qwen2.5-coder:3b"
    assert settings.model_context_size == 4096
    assert settings.model_temperature == 0.1
    assert settings.model_timeout == 180
    assert settings.llm_max_retries == 2
    assert settings.llm_retry_backoff_seconds == 1.0
    assert settings.max_requirement_length == 20000
    assert settings.cases_per_category == 1
    assert settings.output_dir == Path("outputs")
    assert settings.test_cases_dir == Path("outputs/generated_test_cases")
    assert settings.reports_dir == Path("outputs/reports")
    assert settings.runs_dir == Path("outputs/runs")
    assert settings.database_path == Path("outputs/qa_runs.db")
    assert settings.log_level == "INFO"
    assert settings.api_key is None


def test_from_environment_reads_overrides(monkeypatch, tmp_path):
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://localhost:11434/")
    monkeypatch.setenv("OLLAMA_MODEL_NAME", " custom-model ")
    monkeypatch.setenv("OLLAMA_MODEL_CONTEXT_SIZE", "8192")
    monkeypatch.setenv("OLLAMA_MODEL_TEMPERATURE", "0.2")
    monkeypatch.setenv("OLLAMA_MODEL_TIMEOUT", "60")
    monkeypatch.setenv("QA_LLM_MAX_RETRIES", "4")
    monkeypatch.setenv("QA_LLM_RETRY_BACKOFF_SECONDS", "0.5")
    monkeypatch.setenv("QA_MAX_REQUIREMENT_LENGTH", "5000")
    monkeypatch.setenv("QA_CASES_PER_CATEGORY", "2")
    monkeypatch.setenv("QA_OUTPUT_DIR", str(tmp_path))
    monkeypatch.setenv("QA_LOG_LEVEL", "debug")
    monkeypatch.setenv("QA_API_KEY", "  secret-key  ")

    settings = Settings.from_environment()

    assert settings.ollama_base_url == "http://localhost:11434"
    assert settings.model_name == "custom-model"
    assert settings.model_context_size == 8192
    assert settings.model_temperature == 0.2
    assert settings.model_timeout == 60
    assert settings.llm_max_retries == 4
    assert settings.llm_retry_backoff_seconds == 0.5
    assert settings.max_requirement_length == 5000
    assert settings.cases_per_category == 2
    assert settings.output_dir == tmp_path
    assert settings.test_cases_dir == tmp_path / "generated_test_cases"
    assert settings.database_path == tmp_path / "qa_runs.db"
    assert settings.log_level == "DEBUG"
    assert settings.api_key == "secret-key"


@pytest.mark.parametrize(
    "env_name, value, expected_message",
    [
        ("OLLAMA_MODEL_CONTEXT_SIZE", "0", "CONTEXT_SIZE"),
        ("OLLAMA_MODEL_CONTEXT_SIZE", "abc", "integer"),
        ("OLLAMA_MODEL_TEMPERATURE", "2.5", "TEMPERATURE"),
        ("OLLAMA_MODEL_TEMPERATURE", "abc", "number"),
        ("OLLAMA_MODEL_TIMEOUT", "0", "TIMEOUT"),
        ("OLLAMA_MODEL_NAME", "   ", "MODEL_NAME"),
        ("OLLAMA_BASE_URL", "   ", "BASE_URL"),
        ("QA_LLM_MAX_RETRIES", "-1", "RETRIES"),
        ("QA_LLM_MAX_RETRIES", "11", "RETRIES"),
        ("QA_LLM_RETRY_BACKOFF_SECONDS", "-0.1", "BACKOFF"),
        ("QA_MAX_REQUIREMENT_LENGTH", "0", "MAX_REQUIREMENT_LENGTH"),
        ("QA_CASES_PER_CATEGORY", "0", "CASES_PER_CATEGORY"),
        ("QA_CASES_PER_CATEGORY", "6", "CASES_PER_CATEGORY"),
        ("QA_CASES_PER_CATEGORY", "abc", "integer"),
        ("QA_LOG_LEVEL", "LOUD", "LOG_LEVEL"),
    ],
)
def test_from_environment_rejects_invalid_configuration(
    monkeypatch,
    env_name,
    value,
    expected_message,
):
    monkeypatch.setenv(env_name, value)

    with pytest.raises(ValueError, match=expected_message):
        Settings.from_environment()


def test_settings_normalizes_blank_api_key():
    assert Settings(api_key="   ").api_key is None
    assert Settings(api_key=" key ").api_key == "key"


def test_settings_output_dir_accepts_string(tmp_path):
    settings = Settings(output_dir=str(tmp_path))
    assert settings.output_dir == tmp_path
