"""Reporting helpers for QA runs."""

from datetime import datetime, timezone
import json

from domain.requirement import RequirementAnalysis
from domain.test_case import (
    CATEGORY_LABELS,
    TEST_CATEGORIES,
    GroupedTestCases,
    TestCase,
)
from app.services.traceability_service import build_traceability_matrix


def summarize_results(results: list[dict]) -> dict:
    passed = sum(result.get("status") == "passed" for result in results)
    failed = sum(result.get("status") == "failed" for result in results)
    skipped = sum(result.get("status") == "skipped" for result in results)
    return {
        "total": len(results),
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
    }


def summarize_test_suite(grouped: GroupedTestCases) -> dict[str, int]:
    """Return per-category and total test-case counts."""

    return grouped.counts()


def _render_test_case(case: TestCase) -> list[str]:
    lines = [
        f"#### {case.id} - {case.title}",
        "",
        f"- **Priority:** {case.priority.value}",
        f"- **Type:** {case.type}",
    ]

    if case.requirement_ids:
        lines.append(
            "- **Requirement IDs:** " + ", ".join(case.requirement_ids)
        )
    else:
        lines.append("- **Requirement IDs:** none")

    if case.preconditions:
        lines.append("- **Preconditions:**")
        lines.extend(
            f"  - {precondition}" for precondition in case.preconditions
        )

    lines.append("- **Steps:**")
    lines.extend(
        f"  {index}. {step}"
        for index, step in enumerate(case.steps, start=1)
    )

    if case.test_data:
        test_data = json.dumps(
            case.test_data,
            ensure_ascii=False,
            default=str,
        )
        lines.append(f"- **Test Data:** `{test_data}`")

    lines.append(f"- **Expected Result:** {case.expected_result}")

    if case.assumptions:
        lines.append("- **Assumptions:**")
        lines.extend(f"  - {assumption}" for assumption in case.assumptions)

    lines.append("")
    return lines


def _escape_table_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def build_markdown_report(
    *,
    feature: str,
    run_id: str,
    analysis: RequirementAnalysis | None = None,
    grouped: GroupedTestCases | None = None,
    model_name: str | None = None,
    generated_at: datetime | None = None,
    errors: list[str] | None = None,
) -> str:
    """Build a human-readable Markdown report for a QA run."""

    grouped = grouped or GroupedTestCases()
    errors = errors or []
    timestamp = (generated_at or datetime.now(timezone.utc)).isoformat()
    counts = grouped.counts()

    lines: list[str] = [
        f"# QA Test Case Report: {feature}",
        "",
        f"- **Run ID:** {run_id}",
        f"- **Feature:** {feature}",
        f"- **Generated at:** {timestamp}",
    ]

    if model_name:
        lines.append(f"- **Model:** {model_name}")

    lines.extend([
        f"- **Total test cases:** {counts['total']}",
        "",
        "## Category Summary",
        "",
        "| Category | Count |",
        "| --- | ---: |",
    ])

    for category in TEST_CATEGORIES:
        lines.append(
            f"| {CATEGORY_LABELS[category]} | {counts[category]} |"
        )
    lines.append(f"| **Total** | **{counts['total']}** |")
    lines.append("")

    if analysis is not None:
        lines.extend([
            "## Requirement Analysis",
            "",
            "### Summary",
            "",
            analysis.summary,
            "",
            "### Functional Requirements",
            "",
        ])
        lines.extend(
            f"- {item}" for item in analysis.functional_requirements
        )
        lines.extend(["", "### Acceptance Criteria", ""])
        lines.extend(f"- {item}" for item in analysis.acceptance_criteria)
        lines.extend(["", "### Ambiguities", ""])
        lines.extend(f"- {item}" for item in analysis.ambiguities)
        lines.extend(["", "### Risks", ""])
        lines.extend(f"- {item}" for item in analysis.risks)
        lines.append("")

    lines.extend(["## Test Cases", ""])

    for category in TEST_CATEGORIES:
        cases = getattr(grouped, category)
        lines.append(
            f"### {CATEGORY_LABELS[category]} ({len(cases)})"
        )
        lines.append("")

        if not cases:
            lines.extend(["_No test cases in this category._", ""])
            continue

        for case in cases:
            lines.extend(_render_test_case(case))

    if analysis is not None:
        matrix = build_traceability_matrix(
            analysis,
            grouped.all_cases(),
        )
        lines.extend([
            "## Traceability Matrix",
            "",
            f"- **Requirement coverage:** {matrix['coverage_percentage']}%",
            "",
            "| Requirement ID | Requirement | Test Cases |",
            "| --- | --- | --- |",
        ])
        for requirement_id, entry in matrix["requirements"].items():
            test_ids = (
                ", ".join(entry["test_case_ids"])
                if entry["test_case_ids"]
                else "none"
            )
            lines.append(
                f"| {requirement_id} | "
                f"{_escape_table_cell(entry['requirement'])} | "
                f"{test_ids} |"
            )
        lines.append("")

    if errors:
        lines.extend(["## Errors", ""])
        lines.extend(f"- {error}" for error in errors)
        lines.append("")

    return "\n".join(lines).strip() + "\n"
