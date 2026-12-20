"""Test-case domain models."""

from collections.abc import Iterable
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


TEST_CATEGORIES: tuple[str, ...] = (
    "positive",
    "negative",
    "boundary",
    "security",
    "edge_case",
)

CATEGORY_LABELS: dict[str, str] = {
    "positive": "Positive",
    "negative": "Negative",
    "boundary": "Boundary",
    "security": "Security",
    "edge_case": "Edge Cases",
}


class TestPriority(str, Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class TestCase(BaseModel):
    id: str = Field(description="Stable test-case identifier")
    title: str = Field(description="Short test-case title")
    type: str = Field(
        description=(
            "positive, negative, boundary, security, or edge_case"
        )
    )
    priority: TestPriority = Field(description="Test priority")
    preconditions: list[str] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)

    # Supports strings, numbers, lists and nested test-data objects.
    test_data: dict[str, Any] = Field(default_factory=dict)

    expected_result: str
    requirement_ids: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(
        default_factory=list,
        description="Assumptions not explicitly stated in the requirements",
    )


class GroupedTestCases(BaseModel):
    """Test cases grouped into their reporting categories."""

    positive: list[TestCase] = Field(default_factory=list)
    negative: list[TestCase] = Field(default_factory=list)
    boundary: list[TestCase] = Field(default_factory=list)
    security: list[TestCase] = Field(default_factory=list)
    edge_case: list[TestCase] = Field(default_factory=list)

    def counts(self) -> dict[str, int]:
        counts = {
            category: len(getattr(self, category))
            for category in TEST_CATEGORIES
        }
        counts["total"] = sum(counts.values())
        return counts

    @property
    def total(self) -> int:
        return sum(
            len(getattr(self, category))
            for category in TEST_CATEGORIES
        )

    def all_cases(self) -> list[TestCase]:
        cases: list[TestCase] = []
        for category in TEST_CATEGORIES:
            cases.extend(getattr(self, category))
        return cases


def group_test_cases(test_cases: Iterable[TestCase]) -> GroupedTestCases:
    """Group test cases by category while preserving deterministic order."""

    grouped: dict[str, list[TestCase]] = {
        category: [] for category in TEST_CATEGORIES
    }

    for case in test_cases:
        category = case.type.strip().lower()
        if category not in grouped:
            raise ValueError(
                f"Unsupported test category '{case.type}' in {case.id}."
            )
        grouped[category].append(case)

    for cases in grouped.values():
        cases.sort(key=lambda case: case.id.lower())

    return GroupedTestCases(**grouped)
