"""Unit tests for the generic Test Designer agent."""

import pytest

from app.agents import test_designer
from app.core.exceptions import AgentExecutionError, InvalidRequirementError
from domain.test_case import (
    TEST_CATEGORIES,
    TestCase as DomainTestCase,
    TestPriority as DomainTestPriority,
)
from tests.helpers import StubLLMService, make_designer_response, make_test_case_dict


class CategoryAgent:
    """Fake category-aware agent returning responses based on the prompt."""

    def __init__(self, responses=None):
        self.calls: list[str] = []
        self.responses = {
            category: list(values)
            for category, values in (responses or {}).items()
        }

    def invoke(self, prompt):
        category = next(
            (
                item
                for item in TEST_CATEGORIES
                if f"CATEGORY: {item}" in prompt
            ),
            None,
        )
        if category is None:
            raise AssertionError("Prompt does not declare a category.")

        self.calls.append(category)

        queued = self.responses.get(category)
        if queued:
            response = queued.pop(0)
            if isinstance(response, Exception):
                raise response
            return response

        return [
            make_test_case_dict(
                1,
                category,
                prefix=f"TC_{category.upper()}",
            )
        ]


def _patch_agent(monkeypatch, agent):
    monkeypatch.setattr(
        test_designer,
        "create_test_case_agent",
        lambda llm_service=None: agent,
    )
    return agent


@pytest.mark.parametrize(
    "feature, requirements",
    [
        ("login", "Users can log in with valid credentials."),
        ("file_upload", "Users can upload supported files."),
        ("forgot_password", "Users can request a password reset."),
        ("search", "Users can search using keywords."),
    ],
)
def test_generate_test_cases_returns_validated_models(
    monkeypatch,
    feature,
    requirements,
):
    agent = _patch_agent(monkeypatch, CategoryAgent())

    result = test_designer.generate_test_cases(
        requirements,
        llm_service=StubLLMService(),
    )

    assert isinstance(result, list)
    assert len(result) == len(TEST_CATEGORIES)
    assert all(isinstance(case, DomainTestCase) for case in result)
    assert [case.type for case in result] == list(TEST_CATEGORIES)
    assert {case.type for case in result} == set(TEST_CATEGORIES)
    assert all(case.title.startswith("Verify ") for case in result)
    assert all(
        case.id.startswith(f"TC_{case.type.upper()}")
        for case in result
    )
    assert agent.calls == list(TEST_CATEGORIES)
    assert feature
    assert result[0].priority == DomainTestPriority.HIGH


def test_generate_test_cases_prompts_request_each_category(monkeypatch):
    prompts: list[str] = []

    class RecordingAgent(CategoryAgent):
        def invoke(self, prompt):
            prompts.append(prompt)
            return super().invoke(prompt)

    _patch_agent(monkeypatch, RecordingAgent())

    test_designer.generate_test_cases(
        "Generic application requirement.",
        llm_service=StubLLMService(cases_per_category=1),
    )

    assert len(prompts) == len(TEST_CATEGORIES)
    for category, prompt in zip(TEST_CATEGORIES, prompts):
        assert f"CATEGORY: {category}" in prompt
        assert f'type": "{category}"' in prompt
        assert '"test_cases"' in prompt
        assert "exactly 1" in prompt


def test_generate_test_cases_coerces_mislabeled_type(monkeypatch):
    mislabeled = [
        make_test_case_dict(1, "boundary", prefix="TC_BOUNDARY")
    ]
    mislabeled[0]["type"] = "negative"
    agent = _patch_agent(
        monkeypatch,
        CategoryAgent(responses={"boundary": [mislabeled]}),
    )

    result = test_designer.generate_test_cases(
        "Generic application requirement.",
        llm_service=StubLLMService(cases_per_category=1),
    )

    boundary_cases = [case for case in result if case.type == "boundary"]
    assert len(boundary_cases) == 1
    assert boundary_cases[0].id == "TC_BOUNDARY_001"
    assert agent.calls == list(TEST_CATEGORIES)


def test_generate_test_cases_rejects_invalid_priority(monkeypatch):
    response = [make_test_case_dict(1, "positive", prefix="TC_POSITIVE")]
    response[0]["priority"] = "Critical"
    _patch_agent(
        monkeypatch,
        CategoryAgent(responses={"positive": [response]}),
    )

    with pytest.raises(AgentExecutionError):
        test_designer.generate_test_cases(
            "Generic application requirement.",
            llm_service=StubLLMService(max_retries=0),
        )


def test_generate_test_cases_rejects_invalid_json(monkeypatch):
    _patch_agent(
        monkeypatch,
        CategoryAgent(responses={"positive": ["This is not valid JSON"]}),
    )

    with pytest.raises(AgentExecutionError):
        test_designer.generate_test_cases(
            "Generic application requirement.",
            llm_service=StubLLMService(max_retries=0),
        )


def test_generate_test_cases_rejects_empty_requirements():
    with pytest.raises(InvalidRequirementError):
        test_designer.generate_test_cases("   ")


def test_generate_test_cases_rejects_oversized_requirements():
    with pytest.raises(InvalidRequirementError):
        test_designer.generate_test_cases(
            "x" * 21,
            llm_service=StubLLMService(max_length=20),
        )


def test_parse_test_cases_accepts_single_object_for_category():
    case = make_test_case_dict(1, "positive", prefix="TC_POSITIVE")

    result = test_designer._parse_test_cases(
        case,
        expected_category="positive",
    )

    assert len(result) == 1
    assert result[0].id == "TC_POSITIVE_001"
    assert result[0].type == "positive"


def test_parse_test_cases_accepts_wrapped_array_for_category():
    case = make_test_case_dict(1, "positive", prefix="TC_POSITIVE")

    result = test_designer._parse_test_cases(
        {"test_cases": [case]},
        expected_category="positive",
    )

    assert len(result) == 1
    assert result[0].id == "TC_POSITIVE_001"


def test_parse_test_cases_requires_all_categories():
    response = make_designer_response(
        categories=("positive", "negative", "boundary", "security")
    )

    with pytest.raises(AgentExecutionError, match="edge_case"):
        test_designer._parse_test_cases(response)


def test_parse_test_cases_normalizes_category_aliases():
    response = make_designer_response()
    response[1]["type"] = "validation"
    response[4]["type"] = "edge cases"

    result = test_designer._parse_test_cases(response)

    categories = {case.type for case in result}
    assert categories == set(TEST_CATEGORIES)
    assert "validation" not in categories


def test_generate_test_cases_reassigns_duplicate_ids_across_categories(
    monkeypatch,
):
    positive = make_test_case_dict(1, "positive", prefix="TC_DUP")
    negative = make_test_case_dict(1, "negative", prefix="TC_DUP")
    _patch_agent(
        monkeypatch,
        CategoryAgent(
            responses={
                "positive": [[positive]],
                "negative": [[negative]],
            }
        ),
    )

    result = test_designer.generate_test_cases(
        "Generic application requirement.",
        llm_service=StubLLMService(max_retries=0),
    )

    ids = [case.id for case in result]
    assert len(ids) == len(set(ids))
    assert "TC_DUP_001" in ids
    negative_case = next(case for case in result if case.type == "negative")
    assert negative_case.id.startswith("TC_NEGATIVE_")


def test_generate_test_cases_drops_duplicate_titles_in_batch(monkeypatch):
    first = make_test_case_dict(1, "positive", prefix="TC_POSITIVE")
    second = make_test_case_dict(2, "positive", prefix="TC_POSITIVE")
    _patch_agent(
        monkeypatch,
        CategoryAgent(responses={"positive": [[first, second]]}),
    )

    result = test_designer.generate_test_cases(
        "Generic application requirement.",
        llm_service=StubLLMService(
            cases_per_category=2,
            max_retries=0,
        ),
    )

    positive_cases = [case for case in result if case.type == "positive"]
    assert len(positive_cases) == 1
    assert positive_cases[0].id == "TC_POSITIVE_001"


def test_generate_test_cases_normalizes_missing_verify_prefix(monkeypatch):
    case = make_test_case_dict(1, "positive", prefix="TC_POSITIVE")
    case["title"] = "Successful login with valid credentials"
    _patch_agent(
        monkeypatch,
        CategoryAgent(responses={"positive": [[case]]}),
    )

    result = test_designer.generate_test_cases(
        "Generic application requirement.",
        llm_service=StubLLMService(max_retries=0),
    )

    positive_case = next(c for c in result if c.type == "positive")
    assert positive_case.title == "Verify Successful login with valid credentials"


def test_generate_test_cases_retries_only_failed_category(monkeypatch):
    valid_positive = [
        make_test_case_dict(1, "positive", prefix="TC_POSITIVE")
    ]
    agent = _patch_agent(
        monkeypatch,
        CategoryAgent(
            responses={"positive": ["not valid json", valid_positive]}
        ),
    )

    result = test_designer.generate_test_cases(
        "Generic application requirement.",
        llm_service=StubLLMService(max_retries=1),
    )

    assert len(result) == len(TEST_CATEGORIES)
    assert agent.calls == ["positive", "positive", *TEST_CATEGORIES[1:]]


def test_generate_test_cases_raises_after_exhausting_retries(monkeypatch):
    agent = _patch_agent(
        monkeypatch,
        CategoryAgent(
            responses={"positive": ["bad response", "still bad", "bad again"]}
        ),
    )

    with pytest.raises(AgentExecutionError):
        test_designer.generate_test_cases(
            "Generic application requirement.",
            llm_service=StubLLMService(max_retries=2),
        )

    assert agent.calls == ["positive", "positive", "positive"]


def test_generate_test_cases_retries_after_agent_invocation_error(
    monkeypatch,
):
    valid_positive = [
        make_test_case_dict(1, "positive", prefix="TC_POSITIVE")
    ]
    agent = _patch_agent(
        monkeypatch,
        CategoryAgent(
            responses={
                "positive": [
                    RuntimeError("temporary model failure"),
                    valid_positive,
                ]
            }
        ),
    )

    result = test_designer.generate_test_cases(
        "Generic application requirement.",
        llm_service=StubLLMService(max_retries=1),
    )

    assert len(result) == len(TEST_CATEGORIES)
    assert agent.calls == ["positive", "positive", *TEST_CATEGORIES[1:]]
