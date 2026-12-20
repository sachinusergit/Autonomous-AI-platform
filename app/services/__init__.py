"""Application services."""

from app.services.llm_service import LLMService, LLMServiceProtocol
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

__all__ = [
    "LLMService",
    "LLMServiceProtocol",
    "QAPipelineService",
    "build_markdown_report",
    "build_traceability_context",
    "build_traceability_matrix",
    "collect_requirement_ids",
    "summarize_results",
    "summarize_test_suite",
]


def __getattr__(name: str):
    if name == "QAPipelineService":
        from app.services.qa_service import QAPipelineService

        return QAPipelineService
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
