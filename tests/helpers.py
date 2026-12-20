"""Shared builders for tests."""

from datetime import datetime, timezone
from typing import Any

from app.core.config import Settings
from domain.requirement import RequirementAnalysis
from domain.run import RunRecord, RunStatus
from domain.test_case import (
    TEST_CATEGORIES,
    GroupedTestCases,
    TestCase,
    TestPriority,
    group_test_cases,
)
from domain.test_result import TestResult, TestStatus

class StubLLMService:
    """Typed LLM service double implementing LLMServiceProtocol."""

    settings: Settings

    def __init__(
        self,
        *,
        max_retries: int = 0,
        backoff: float = 0.0,
        max_length: int = 20000,
        cases_per_category: int = 1,
    ) -> None:
        self.settings = Settings(
            llm_max_retries=max_retries,
            llm_retry_backoff_seconds=backoff,
            max_requirement_length=max_length,
            cases_per_category=cases_per_category,
        )

    def get_langchain_model(
        self,
        num_predict: int | None = None,
        temperature: float | None = None,
        json_mode: bool = False,
    ) -> Any:
        raise NotImplementedError(
            "StubLLMService does not create real LangChain models."
        )


CATEGORY_TITLES: dict[str, str] = {
    "positive": "Verify successful operation with valid input",
    "negative": "Verify operation is rejected for invalid input",
    "boundary": "Verify operation at the minimum boundary value",
    "security": "Verify sensitive input is protected from injection",
    "edge_case": "Verify operation handles an unusual edge case",
}


def make_analysis(
    functional_requirements: list[str] | None = None,
) -> RequirementAnalysis:
    return RequirementAnalysis(
        summary="Users can log in with valid credentials.",
        functional_requirements=(
            functional_requirements
            if functional_requirements is not None
            else ["Users can log in with valid credentials."]
        ),
        acceptance_criteria=["Valid credentials grant access."],
        ambiguities=["Session timeout is unspecified."],
        risks=["Account lockout can be abused."],
    )


def make_test_case_dict(
    number: int,
    category: str,
    *,
    prefix: str = "TC_FEATURE",
    requirement_ids: list[str] | None = None,
) -> dict:
    return {
        "id": f"{prefix}_{number:03d}",
        "title": CATEGORY_TITLES[category],
        "type": category,
        "priority": "High",
        "preconditions": ["Required test data is available."],
        "steps": [
            "Open the application.",
            "Enter the required test data.",
            "Perform the requested operation.",
        ],
        "test_data": {"input": "valid test data"},
        "expected_result": "The requested operation succeeds.",
        "requirement_ids": (
            requirement_ids
            if requirement_ids is not None
            else ["REQ_001"]
        ),
        "assumptions": [],
    }


def make_designer_response(
    *,
    prefix: str = "TC_FEATURE",
    categories: tuple[str, ...] = TEST_CATEGORIES,
    requirement_ids: list[str] | None = None,
) -> list[dict]:
    return [
        make_test_case_dict(
            index,
            category,
            prefix=prefix,
            requirement_ids=requirement_ids,
        )
        for index, category in enumerate(categories, start=1)
    ]


def make_test_case(
    number: int,
    category: str,
    *,
    requirement_ids: list[str] | None = None,
    prefix: str = "TC_FEATURE",
) -> TestCase:
    return TestCase(
        id=f"{prefix}_{number:03d}",
        title=CATEGORY_TITLES[category],
        type=category,
        priority=TestPriority.HIGH,
        preconditions=["Required test data is available."],
        steps=[
            "Open the application.",
            "Enter the required test data.",
            "Perform the requested operation.",
        ],
        test_data={"input": "valid test data"},
        expected_result="The requested operation succeeds.",
        requirement_ids=(
            requirement_ids
            if requirement_ids is not None
            else ["REQ_001"]
        ),
        assumptions=[],
    )


def make_test_cases(
    *,
    requirement_ids: list[str] | None = None,
) -> list[TestCase]:
    return [
        make_test_case(
            index,
            category,
            requirement_ids=requirement_ids,
        )
        for index, category in enumerate(TEST_CATEGORIES, start=1)
    ]


def make_grouped_suite(
    *,
    requirement_ids: list[str] | None = None,
) -> GroupedTestCases:
    return group_test_cases(
        make_test_cases(requirement_ids=requirement_ids)
    )


def make_run_record(
    *,
    run_id: str = "run-123",
    feature: str = "login",
    status: RunStatus = RunStatus.COMPLETED,
    created_at: datetime | None = None,
    report: str | None = "# QA Test Case Report: login\n",
    analysis: RequirementAnalysis | None = None,
    grouped: GroupedTestCases | None = None,
    errors: list[str] | None = None,
) -> RunRecord:
    timestamp = created_at or datetime(2026, 1, 1, tzinfo=timezone.utc)
    return RunRecord(
        run_id=run_id,
        feature=feature,
        status=status,
        requirement="Users can log in with valid credentials.",
        model_name="qwen2.5-coder:3b",
        created_at=timestamp,
        completed_at=timestamp,
        requirement_analysis=analysis if analysis is not None else make_analysis(),
        test_cases=grouped if grouped is not None else make_grouped_suite(),
        report=report,
        errors=errors or [],
    )


def make_test_result(
    test_case_id: str,
    status: TestStatus,
    *,
    error_message: str | None = None,
) -> TestResult:
    timestamp = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return TestResult(
        test_case_id=test_case_id,
        status=status,
        started_at=timestamp,
        completed_at=timestamp,
        duration_ms=10,
        error_message=error_message,
    )
