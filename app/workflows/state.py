"""Typed state for the autonomous QA workflow."""

from typing import TypedDict

from domain.defect import Defect
from domain.requirement import RequirementAnalysis
from domain.test_case import GroupedTestCases, TestCase
from domain.test_result import TestResult


class QAState(TypedDict, total=False):
    run_id: str
    feature: str
    requirement: str
    requirement_analysis: RequirementAnalysis
    test_cases: list[TestCase]
    grouped_test_cases: GroupedTestCases
    executable_tests: list[str]
    execution_results: list[TestResult]
    defects: list[Defect]
    coverage_report: dict
    final_report: str
    errors: list[str]
