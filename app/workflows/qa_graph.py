"""LangGraph workflow for the autonomous QA pipeline.

The graph is intentionally modular: each stage can be replaced or extended
without changing the shared workflow state. Node failures are captured in
the state instead of crashing the entire run.
"""

from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agents.requirement_analyst import analyze_requirement
from app.agents.test_designer import generate_test_cases
from app.core.config import Settings
from app.core.logging import get_logger
from app.services.llm_service import LLMServiceProtocol
from app.services.report_service import (
    build_markdown_report,
    summarize_test_suite,
)
from app.services.traceability_service import (
    build_traceability_context,
    build_traceability_matrix,
)
from app.workflows.state import QAState
from domain.requirement import RequirementAnalysis
from domain.test_case import GroupedTestCases, group_test_cases

logger = get_logger(__name__)


def build_designer_input(
    requirement: str,
    analysis: RequirementAnalysis,
) -> str:
    """Build the Test Designer prompt input from a requirement analysis."""

    traceability_context = build_traceability_context(analysis)

    return f"""
ORIGINAL REQUIREMENTS:
{requirement}

REQUIREMENT ANALYSIS:
{analysis.model_dump_json(indent=2)}

REQUIREMENT IDS (use these in requirement_ids when relevant):
{traceability_context}

Generate a complete QA test suite for this feature.

Important:
- Cover ALL five categories: positive, negative, boundary, security,
  and edge_case.
- Do not invent unsupported business rules.
- Record unconfirmed scenarios in the assumptions field.
- Give every test case a unique ID.
- Provide sequential test steps and expected results.
"""


def build_qa_graph(
    llm_service: LLMServiceProtocol | None = None,
    settings: Settings | None = None,
):
    """Build and compile the requirement-design-report workflow."""

    resolved_settings = settings or Settings.from_environment()

    def analyze_requirement_node(state: QAState) -> dict[str, Any]:
        errors = list(state.get("errors", []))

        try:
            analysis = analyze_requirement(
                state["requirement"],
                llm_service,
            )
        except Exception as exc:
            logger.exception("Requirement analysis node failed")
            errors.append(f"Requirement analysis failed: {exc}")
            return {"errors": errors}

        return {
            "requirement_analysis": analysis,
            "errors": errors,
        }

    def design_test_cases_node(state: QAState) -> dict[str, Any]:
        errors = list(state.get("errors", []))
        analysis = state.get("requirement_analysis")

        if analysis is None:
            errors.append(
                "Test case design skipped: requirement analysis is "
                "unavailable."
            )
            return {"errors": errors}

        try:
            designer_input = build_designer_input(
                state["requirement"],
                analysis,
            )
            test_cases = generate_test_cases(
                designer_input,
                llm_service,
            )
            grouped = group_test_cases(test_cases)
        except Exception as exc:
            logger.exception("Test case design node failed")
            errors.append(f"Test case design failed: {exc}")
            return {"errors": errors}

        return {
            "test_cases": test_cases,
            "grouped_test_cases": grouped,
            "errors": errors,
        }

    def report_generation_node(state: QAState) -> dict[str, Any]:
        errors = list(state.get("errors", []))
        analysis = state.get("requirement_analysis")
        grouped = state.get("grouped_test_cases") or GroupedTestCases()
        feature = state.get("feature") or "feature"
        run_id = state.get("run_id") or "unknown"

        coverage_report: dict[str, Any] = {
            "categories": summarize_test_suite(grouped),
        }

        if analysis is not None:
            coverage_report["traceability"] = build_traceability_matrix(
                analysis,
                grouped.all_cases(),
            )

        report = build_markdown_report(
            feature=feature,
            run_id=run_id,
            analysis=analysis,
            grouped=grouped,
            model_name=resolved_settings.model_name,
            errors=errors,
        )

        return {
            "coverage_report": coverage_report,
            "final_report": report,
            "errors": errors,
        }

    def route_after_analysis(state: QAState) -> str:
        if state.get("requirement_analysis") is None:
            return "report_generation"
        return "test_case_design"

    graph = StateGraph(QAState)
    graph.add_node("requirement_analysis", analyze_requirement_node)
    graph.add_node("test_case_design", design_test_cases_node)
    graph.add_node("report_generation", report_generation_node)

    graph.add_edge(START, "requirement_analysis")
    graph.add_conditional_edges(
        "requirement_analysis",
        route_after_analysis,
        {
            "test_case_design": "test_case_design",
            "report_generation": "report_generation",
        },
    )
    graph.add_edge("test_case_design", "report_generation")
    graph.add_edge("report_generation", END)

    return graph.compile()
