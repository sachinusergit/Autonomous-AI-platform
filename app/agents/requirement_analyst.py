"""Requirement analyst agent."""

from langchain_core.prompts import ChatPromptTemplate

from app.core.exceptions import AgentExecutionError, InvalidRequirementError
from app.core.logging import get_logger
from app.services.llm_service import LLMService, LLMServiceProtocol
from domain.requirement import RequirementAnalysis

logger = get_logger(__name__)


def analyze_requirement(
    requirement: str,
    llm_service: LLMServiceProtocol | None = None,
) -> RequirementAnalysis:
    """Convert a natural-language requirement into structured analysis."""

    if not requirement or not requirement.strip():
        raise InvalidRequirementError("Requirement cannot be empty.")

    service = llm_service or LLMService()

    if len(requirement) > service.settings.max_requirement_length:
        raise InvalidRequirementError(
            "Requirement exceeds the maximum length of "
            f"{service.settings.max_requirement_length} characters."
        )

    model = service.get_langchain_model()
    structured_model = model.with_structured_output(
        RequirementAnalysis,
        method="json_schema",
    )
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """
You are a senior QA requirement analyst.

Analyze the requirement carefully.

Rules:
1. Do not invent missing business rules.
2. Identify unclear requirements explicitly.
3. Write measurable and testable acceptance criteria.
4. Identify important edge cases and risks.
5. Return only information supported by the requirement.
""",
        ),
        (
            "human",
            "Analyze this software requirement:\n\n{requirement}",
        ),
    ])

    try:
        result = (prompt | structured_model).invoke(
            {"requirement": requirement}
        )
    except Exception as exc:
        logger.exception("Requirement Analyst execution failed")
        raise AgentExecutionError(
            f"Requirement Analyst execution failed: {exc}"
        ) from exc

    if isinstance(result, RequirementAnalysis):
        return result

    try:
        return RequirementAnalysis.model_validate(result)
    except Exception as exc:
        logger.exception("Requirement Analyst returned an invalid response")
        raise AgentExecutionError(
            f"Requirement Analyst returned an invalid response: {exc}"
        ) from exc
