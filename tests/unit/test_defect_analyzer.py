from app.agents.defect_analyzer import analyze_defects
from domain.defect import DefectSeverity
from domain.test_result import TestStatus as ResultStatus
from tests.helpers import make_test_case, make_test_result


def test_analyze_defects_classifies_failures():
    cases = [
        make_test_case(1, "security"),
        make_test_case(2, "boundary"),
        make_test_case(3, "positive"),
        make_test_case(4, "negative"),
        make_test_case(5, "edge_case"),
    ]
    results = [
        make_test_result(
            "TC_FEATURE_001",
            ResultStatus.FAILED,
            error_message="Auth bypass detected",
        ),
        make_test_result(
            "TC_FEATURE_002",
            ResultStatus.FAILED,
            error_message="Boundary check failed",
        ),
        make_test_result("TC_FEATURE_003", ResultStatus.FAILED),
        make_test_result("TC_FEATURE_004", ResultStatus.FAILED),
        make_test_result(
            "TC_FEATURE_005",
            ResultStatus.ERROR,
            error_message="Timeout",
        ),
    ]

    defects = analyze_defects(results, cases)

    assert len(defects) == 5
    by_id = {defect.id: defect for defect in defects}

    assert (
        by_id["DEF_TC_FEATURE_001"].severity
        == DefectSeverity.CRITICAL
    )
    assert (
        by_id["DEF_TC_FEATURE_002"].severity
        == DefectSeverity.HIGH
    )
    assert (
        by_id["DEF_TC_FEATURE_003"].severity
        == DefectSeverity.HIGH
    )
    assert (
        by_id["DEF_TC_FEATURE_004"].severity
        == DefectSeverity.MEDIUM
    )
    assert (
        by_id["DEF_TC_FEATURE_005"].severity
        == DefectSeverity.HIGH
    )

    assert by_id["DEF_TC_FEATURE_001"].title == cases[0].title
    assert (
        by_id["DEF_TC_FEATURE_001"].description
        == "Auth bypass detected"
    )
    assert by_id["DEF_TC_FEATURE_003"].description == (
        f"Expected result not met: {cases[2].expected_result}"
    )
    assert by_id["DEF_TC_FEATURE_005"].description == "Timeout"
    assert by_id["DEF_TC_FEATURE_001"].test_case_ids == [
        "TC_FEATURE_001"
    ]


def test_analyze_defects_ignores_passed_and_skipped():
    results = [
        make_test_result("TC_1", ResultStatus.PASSED),
        make_test_result("TC_2", ResultStatus.SKIPPED),
    ]

    assert analyze_defects(results) == []


def test_analyze_defects_without_test_case_context():
    results = [
        make_test_result("TC_UNKNOWN", ResultStatus.FAILED),
    ]

    defects = analyze_defects(results)

    assert len(defects) == 1
    defect = defects[0]
    assert defect.id == "DEF_TC_UNKNOWN"
    assert defect.title == "Failure in TC_UNKNOWN"
    assert defect.severity == DefectSeverity.MEDIUM
    assert defect.description == "Test execution failed."
