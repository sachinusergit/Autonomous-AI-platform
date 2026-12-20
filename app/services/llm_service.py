
"""Adapters for local and provider-compatible language models."""

from typing import Any, Protocol

from langchain_ollama import ChatOllama

from app.core.config import Settings


class LLMServiceProtocol(Protocol):
    """Structural interface for LLM clients used by agents."""

    settings: Settings

    def get_langchain_model(
        self,
        num_predict: int | None = None,
        temperature: float | None = None,
        json_mode: bool = False,
    ) -> ChatOllama: ...


class LLMService:
    """Centralized service for creating local LLM clients."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings.from_environment()

    def get_langchain_model(
        self,
        num_predict: int | None = None,
        temperature: float | None = None,
        json_mode: bool = False,
    ) -> ChatOllama:
        """Create a LangChain ChatOllama model.

        Args:
            num_predict: Maximum number of tokens to generate.
            temperature: Optional agent-specific temperature.
            json_mode: Ask Ollama to return strictly valid JSON.
        """

        model_options: dict[str, Any] = {
            "model": self.settings.model_name,
            "base_url": self.settings.ollama_base_url,
            "temperature": (
                temperature
                if temperature is not None
                else self.settings.model_temperature
            ),
            "num_ctx": self.settings.model_context_size,
            "timeout": self.settings.model_timeout,
        }

        if num_predict is not None:
            model_options["num_predict"] = num_predict

        if json_mode:
            model_options["format"] = "json"

        return ChatOllama(**model_options)
