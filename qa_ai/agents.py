
"""Backward-compatible imports for the original qa_ai API."""

from app.agents.requirement_analyst import analyze_requirement
from app.agents.test_designer import create_test_case_agent, generate_test_cases
from domain.requirement import RequirementAnalysis

__all__ = [
    "RequirementAnalysis",
    "analyze_requirement",
    "create_test_case_agent",
    "generate_test_cases",
]

