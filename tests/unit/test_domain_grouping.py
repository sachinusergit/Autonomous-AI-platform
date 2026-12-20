import pytest

from domain.test_case import (
    CATEGORY_LABELS,
    TEST_CATEGORIES,
    GroupedTestCases,
    TestPriority as Priority,
    group_test_cases,
)
from tests.helpers import make_grouped_suite, make_test_case, make_test_cases


def test_group_test_cases_separates_all_categories():
    grouped = group_test_cases(make_test_cases())

    assert isinstance(grouped, GroupedTestCases)

    for category in TEST_CATEGORIES:
        cases = getattr(grouped, category)
        assert len(cases) == 1
        assert cases[0].type == category

    assert grouped.counts() == {
        "positive": 1,
        "negative": 1,
        "boundary": 1,
        "security": 1,
        "edge_case": 1,
        "total": 5,
    }
    assert grouped.total == 5
    assert [case.type for case in grouped.all_cases()] == list(
        TEST_CATEGORIES
    )


def test_group_test_cases_sorts_cases_by_id_within_category():
    cases = [
        make_test_case(2, "positive"),
        make_test_case(1, "positive"),
    ]

    grouped = group_test_cases(cases)

    assert [case.id for case in grouped.positive] == [
        "TC_FEATURE_001",
        "TC_FEATURE_002",
    ]


def test_group_test_cases_rejects_unknown_category():
    case = make_test_case(1, "positive").model_copy(
        update={"type": "performance"}
    )

    with pytest.raises(ValueError, match="performance"):
        group_test_cases([case])


def test_grouped_suite_serializes_categories_in_order():
    payload = make_grouped_suite().model_dump(mode="json")

    assert list(payload.keys()) == list(TEST_CATEGORIES)
    assert payload["edge_case"][0]["type"] == "edge_case"
    assert payload["security"][0]["type"] == "security"

    restored = GroupedTestCases.model_validate(payload)
    assert restored.counts()["total"] == 5


def test_category_labels_and_priority_values():
    assert CATEGORY_LABELS == {
        "positive": "Positive",
        "negative": "Negative",
        "boundary": "Boundary",
        "security": "Security",
        "edge_case": "Edge Cases",
    }
    assert Priority.HIGH.value == "High"
    assert Priority.MEDIUM.value == "Medium"
    assert Priority.LOW.value == "Low"
