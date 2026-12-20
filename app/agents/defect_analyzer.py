"""Deterministic defect analyzer agent."""

from collections.abc import Iterable

from domain.defect import Defect, DefectSeverity
from domain.test_case import TestCase
from domain.test_result import TestResult, TestStatus

_SEVERITY_BY_CATEGORY: dict[str, DefectSeverity] = {
    "security": DefectSeverity.CRITICAL,
    "boundary": DefectSeverity.HIGH,
    "positive": DefectSeverity.HIGH,
    "negative": DefectSeverity.MEDIUM,
    "edge_case": DefectSeverity.MEDIUM,
}


def analyze_defects(
    results: Iterable[TestResult],
    test_cases: Iterable[TestCase] | None = None,
) -> list[Defect]:
    """Return classified defects for failed or errored test results."""

    cases_by_id = {case.id: case for case in (test_cases or [])}
    defects: list[Defect] = []

    for result in results:
        if result.status not in {TestStatus.FAILED, TestStatus.ERROR}:
            continue

        related_case = cases_by_id.get(result.test_case_id)

        if result.status is TestStatus.ERROR:
            severity = DefectSeverity.HIGH
        elif related_case is not None:
            severity = _SEVERITY_BY_CATEGORY.get(
                related_case.type.strip().lower(),
                DefectSeverity.MEDIUM,
            )
        else:
            severity = DefectSeverity.MEDIUM

        if related_case is not None:
            title = related_case.title
        else:
            title = f"Failure in {result.test_case_id}"

        description = result.error_message or (
            f"Expected result not met: {related_case.expected_result}"
            if related_case is not None
            else "Test execution failed."
        )

        defects.append(
            Defect(
                id=f"DEF_{result.test_case_id}",
                title=title,
                description=description,
                severity=severity,
                test_case_ids=[result.test_case_id],
            )
        )

    return defects
