"""Integration tests for the local Ollama adapter.

These tests are skipped unless OLLAMA_INTEGRATION_TESTS=1 is set.
"""

import os
import pytest

from app.services.llm_service import LLMService


@pytest.mark.skipif(
    os.getenv("OLLAMA_INTEGRATION_TESTS") != "1",
    reason="Set OLLAMA_INTEGRATION_TESTS=1 to run local Ollama tests",
)
def test_ollama_langchain_connection():
    response = LLMService().get_langchain_model().invoke("Reply with exactly: OK")
    assert response.content
