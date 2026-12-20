
"""Backward-compatible model configuration exports."""

from app.services.llm_service import LLMService

_default_service = LLMService()

OLLAMA_BASE_URL = _default_service.settings.ollama_base_url
MODEL_NAME = _default_service.settings.model_name
MODEL_CONTEXT_SIZE = _default_service.settings.model_context_size
MODEL_TEMPERATURE = _default_service.settings.model_temperature


def get_langchain_model():
    return LLMService().get_langchain_model()


def test_ollama_connection():
    model = get_langchain_model()
    response = model.invoke("Reply with exactly: LOCAL QA AI MODEL CONNECTED")
    return response.content


if __name__ == "__main__":
    print("Testing local Ollama connection...")
    try:
        result = test_ollama_connection()
        print("\nModel response:")
        print(result)
        print("\nSUCCESS: LangChain connected to Ollama.")
    except Exception as error:
        print("\nFAILED: Ollama connection error.")
        print(error)
