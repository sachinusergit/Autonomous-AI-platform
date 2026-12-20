"""Domain models for Autonomous QA AI."""

from domain.defect import Defect, DefectSeverity
from domain.requirement import RequirementAnalysis
from domain.run import RunRecord, RunStatus
from domain.test_case import (
    CATEGORY_LABELS,
    TEST_CATEGORIES,
    GroupedTestCases,
    TestCase,
    TestPriority,
    group_test_cases,
)
from domain.test_result import TestResult, TestStatus
from domain.test_scenario import TestScenario, WebRequirementDesign
from domain.web_flow import (
    ALLOWED_FLOW_ACTIONS,
    FlowStep,
    ReplayResult,
    ReplayStepResult,
    WebFlow,
    url_state,
)

__all__ = [
    "ALLOWED_FLOW_ACTIONS",
    "CATEGORY_LABELS",
    "TEST_CATEGORIES",
    "Defect",
    "DefectSeverity",
    "FlowStep",
    "GroupedTestCases",
    "ReplayResult",
    "ReplayStepResult",
    "RequirementAnalysis",
    "RunRecord",
    "RunStatus",
    "TestPriority",
    "TestCase",
    "TestResult",
    "TestScenario",
    "TestStatus",
    "WebFlow",
    "WebRequirementDesign",
    "group_test_cases",
    "url_state",
]
