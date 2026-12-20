import pytest

from app.agents.requirement_analyst import analyze_requirement
from app.agents.test_designer import generate_test_cases
from app.core.exceptions import InvalidRequirementError
from tests.helpers import StubLLMService


@pytest.mark.parametrize("value", ["", "   ", "\n"])
def test_requirement_validation_rejects_empty_input(value):
    with pytest.raises(InvalidRequirementError):
        analyze_requirement(value)


@pytest.mark.parametrize("value", ["", "   ", "\n"])
def test_test_designer_validation_rejects_empty_input(value):
    with pytest.raises(InvalidRequirementError):
        generate_test_cases(value)


def test_requirement_analyst_rejects_oversized_input():
    with pytest.raises(InvalidRequirementError, match="maximum length"):
        analyze_requirement(
            "x" * 21,
            llm_service=StubLLMService(max_length=20),
        )
