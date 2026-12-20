from datetime import datetime, timezone

from app.services.report_service import (
    build_markdown_report,
    summarize_results,
    summarize_test_suite,
)
from app.services.traceability_service import (
    build_traceability_context,
    build_traceability_matrix,
    collect_requirement_ids,
)
from domain.test_case import GroupedTestCases
from tests.helpers import (
    make_analysis,
    make_grouped_suite,
    make_test_case,
)


def test_summarize_results_counts_statuses():
    results = [
        {"status": "passed"},
        {"status": "passed"},
        {"status": "failed"},
        {"status": "skipped"},
        {"status": "error"},
    ]

    assert summarize_results(results) == {
        "total": 5,
        "passed": 2,
        "failed": 1,
        "skipped": 1,
    }


def test_summarize_test_suite_returns_category_counts():
    grouped = make_grouped_suite()

    assert summarize_test_suite(grouped) == {
        "positive": 1,
        "negative": 1,
        "boundary": 1,
        "security": 1,
        "edge_case": 1,
        "total": 5,
    }


def test_collect_requirement_ids():
    analysis = make_analysis(["Allow login", "Lock account"])

    assert collect_requirement_ids(analysis) == ["REQ_001", "REQ_002"]
    assert collect_requirement_ids(make_analysis([])) == []


def test_build_traceability_context():
    analysis = make_analysis(["Allow login", "Lock account"])

    context = build_traceability_context(analysis)

    assert context == "REQ_001: Allow login\nREQ_002: Lock account"
    assert (
        build_traceability_context(make_analysis([]))
        == "No requirement IDs were supplied."
    )


def test_build_traceability_matrix_maps_requirements_to_test_cases():
    analysis = make_analysis(
        ["Allow login", "Lock account after 5 failures"]
    )
    cases = [
        make_test_case(1, "positive", requirement_ids=["REQ_001"]),
        make_test_case(
            2,
            "negative",
            requirement_ids=["REQ_001", "REQ_999"],
        ),
        make_test_case(3, "boundary", requirement_ids=[]),
        make_test_case(4, "security", requirement_ids=["REQ_002"]),
        make_test_case(5, "edge_case", requirement_ids=["REQ_002"]),
    ]

    matrix = build_traceability_matrix(analysis, cases)

    assert matrix["requirements"]["REQ_001"]["test_case_ids"] == [
        "TC_FEATURE_001",
        "TC_FEATURE_002",
    ]
    assert matrix["requirements"]["REQ_002"]["test_case_ids"] == [
        "TC_FEATURE_004",
        "TC_FEATURE_005",
    ]
    assert matrix["unknown_references"] == {
        "TC_FEATURE_002": ["REQ_999"]
    }
    assert matrix["unmapped_test_cases"] == ["TC_FEATURE_003"]
    assert matrix["uncovered_requirements"] == []
    assert matrix["coverage_percentage"] == 100.0


def test_build_traceability_matrix_reports_partial_coverage():
    analysis = make_analysis(["Allow login", "Lock account"])
    cases = [
        make_test_case(1, "positive", requirement_ids=["REQ_001"]),
    ]

    matrix = build_traceability_matrix(analysis, cases)

    assert matrix["uncovered_requirements"] == ["REQ_002"]
    assert matrix["coverage_percentage"] == 50.0


def test_build_traceability_matrix_without_requirements():
    analysis = make_analysis([])
    cases = [make_test_case(1, "positive", requirement_ids=["REQ_001"])]

    matrix = build_traceability_matrix(analysis, cases)

    assert matrix["requirements"] == {}
    assert matrix["unmapped_test_cases"] == ["TC_FEATURE_001"]
    assert matrix["unknown_references"] == {
        "TC_FEATURE_001": ["REQ_001"]
    }
    assert matrix["coverage_percentage"] == 0.0


def test_build_markdown_report_lists_categories_separately():
    analysis = make_analysis(["Allow login | logout"])
    grouped = make_grouped_suite()

    report = build_markdown_report(
        feature="login",
        run_id="run-1",
        analysis=analysis,
        grouped=grouped,
        model_name="qwen2.5-coder:3b",
        generated_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        errors=["Something failed"],
    )

    assert "# QA Test Case Report: login" in report
    assert "- **Run ID:** run-1" in report
    assert "- **Model:** qwen2.5-coder:3b" in report
    assert "- **Generated at:** 2026-01-01T00:00:00+00:00" in report
    assert "| Positive | 1 |" in report
    assert "| **Total** | **5** |" in report
    assert "## Requirement Analysis" in report
    assert "- Allow login | logout" in report
    assert "## Traceability Matrix" in report
    assert "| REQ_001 | Allow login \\| logout |" in report
    assert "## Errors" in report
    assert "- Something failed" in report

    headings = [
        "### Positive (1)",
        "### Negative (1)",
        "### Boundary (1)",
        "### Security (1)",
        "### Edge Cases (1)",
    ]
    positions = [report.index(heading) for heading in headings]
    assert positions == sorted(positions)

    assert "#### TC_FEATURE_001 - Verify" in report
    assert "- **Steps:**" in report
    assert "- **Expected Result:** The requested operation succeeds." in report


def test_build_markdown_report_without_analysis_or_cases():
    report = build_markdown_report(
        feature="empty",
        run_id="run-2",
        grouped=GroupedTestCases(),
    )

    assert "## Requirement Analysis" not in report
    assert "## Traceability Matrix" not in report
    assert "## Errors" not in report
    assert report.count("_No test cases in this category._") == 5
    assert "| **Total** | **0** |" in report
