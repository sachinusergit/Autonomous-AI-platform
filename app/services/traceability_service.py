"""Requirement-to-test traceability helpers."""

from collections.abc import Iterable

from domain.requirement import RequirementAnalysis
from domain.test_case import TestCase


def collect_requirement_ids(analysis: RequirementAnalysis) -> list[str]:
    """Create stable traceability IDs for functional requirements."""
    return [
        f"REQ_{index:03d}"
        for index, _ in enumerate(
            analysis.functional_requirements,
            start=1,
        )
    ]


def build_traceability_context(analysis: RequirementAnalysis) -> str:
    """Format requirement IDs for inclusion in agent prompts."""
    if not analysis.functional_requirements:
        return "No requirement IDs were supplied."

    return "\n".join(
        f"{requirement_id}: {requirement}"
        for requirement_id, requirement in zip(
            collect_requirement_ids(analysis),
            analysis.functional_requirements,
        )
    )


def build_traceability_matrix(
    analysis: RequirementAnalysis,
    test_cases: Iterable[TestCase],
) -> dict:
    """Map functional requirements to the test cases referencing them."""

    requirement_ids = collect_requirement_ids(analysis)
    requirements: dict[str, dict] = {
        requirement_id: {
            "requirement": requirement,
            "test_case_ids": [],
        }
        for requirement_id, requirement in zip(
            requirement_ids,
            analysis.functional_requirements,
        )
    }

    unmapped_test_cases: list[str] = []
    unknown_references: dict[str, list[str]] = {}

    for case in test_cases:
        mapped = False
        unknown: list[str] = []

        for reference in case.requirement_ids:
            if reference in requirements:
                requirements[reference]["test_case_ids"].append(case.id)
                mapped = True
            else:
                unknown.append(reference)

        if unknown:
            unknown_references[case.id] = unknown

        if not mapped:
            unmapped_test_cases.append(case.id)

    uncovered_requirements = [
        requirement_id
        for requirement_id, entry in requirements.items()
        if not entry["test_case_ids"]
    ]

    if requirements:
        covered = len(requirements) - len(uncovered_requirements)
        coverage_percentage = round(100.0 * covered / len(requirements), 2)
    else:
        coverage_percentage = 0.0

    return {
        "requirements": requirements,
        "unmapped_test_cases": unmapped_test_cases,
        "unknown_references": unknown_references,
        "uncovered_requirements": uncovered_requirements,
        "coverage_percentage": coverage_percentage,
    }
