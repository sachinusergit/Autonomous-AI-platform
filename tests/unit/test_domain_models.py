
from datetime import datetime

from domain.defect import Defect, DefectSeverity
from domain.requirement import RequirementAnalysis
from domain.test_case import TestCase as DomainTestCase
from domain.test_case import TestPriority as DomainTestPriority
from domain.test_result import TestResult as DomainTestResult
from domain.test_result import TestStatus as DomainTestStatus


def test_requirement_analysis_model():
    analysis = RequirementAnalysis(
        summary="Login",
        functional_requirements=["Allow login"],
        acceptance_criteria=["Valid credentials succeed"],
        ambiguities=["Session timeout is unspecified"],
        risks=["Account lockout"],
    )

    assert analysis.summary == "Login"
    assert len(analysis.acceptance_criteria) == 1


def test_test_case_and_result_models():
    test_case = DomainTestCase(
        id="TC_LOGIN_001",
        title="Valid login",
        type="positive",
        priority=DomainTestPriority.HIGH,
        expected_result="Dashboard is displayed",
    )

    now = datetime.now()

    result = DomainTestResult(
        test_case_id=test_case.id,
        status=DomainTestStatus.PASSED,
        started_at=now,
        completed_at=now,
        duration_ms=0,
    )

    assert result.test_case_id == "TC_LOGIN_001"


def test_defect_model():
    defect = Defect(
        id="DEF_001",
        title="Incorrect login response",
        description="The login endpoint accepts an invalid password.",
        severity=DefectSeverity.HIGH,
    )

    assert defect.severity == DefectSeverity.HIGH


def test_test_case_model_stores_assumptions():
    test_case = DomainTestCase(
        id="TC_LOGIN_009",
        title="Test empty email",
        type="negative",
        priority=DomainTestPriority.MEDIUM,
        expected_result="The application displays a validation message.",
        assumptions=[
            "The application should reject an empty email."
        ],
    )

    assert test_case.assumptions == [
        "The application should reject an empty email."
    ]
