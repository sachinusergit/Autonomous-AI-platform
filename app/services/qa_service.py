"""End-to-end QA pipeline service."""

from datetime import datetime, timezone
import re
import uuid

from adapters.artifact_storage.local_storage import LocalArtifactStorage
from adapters.sqlite.repository import SQLiteRunRepository
from app.agents.requirement_analyst import analyze_requirement
from app.core.config import Settings
from app.core.exceptions import InvalidRequirementError
from app.core.logging import get_logger
from app.services.llm_service import LLMService, LLMServiceProtocol
from app.services.report_service import build_markdown_report
from app.workflows.qa_graph import build_qa_graph
from domain.requirement import RequirementAnalysis
from domain.run import RunRecord, RunStatus
from domain.test_case import GroupedTestCases

logger = get_logger(__name__)


def feature_slug(feature: str) -> str:
    """Create a filesystem-safe slug for a feature name."""

    slug = re.sub(r"[^a-z0-9]+", "_", feature.strip().lower()).strip("_")
    return slug or "feature"


class QAPipelineService:
    """Orchestrate analysis, test design, persistence, and reporting."""

    def __init__(
        self,
        settings: Settings | None = None,
        llm_service: LLMServiceProtocol | None = None,
        repository: SQLiteRunRepository | None = None,
        storage: LocalArtifactStorage | None = None,
    ) -> None:
        self.settings = settings or Settings.from_environment()
        self.llm_service = llm_service or LLMService(self.settings)
        self.storage = storage or LocalArtifactStorage(
            self.settings.output_dir
        )
        self.repository = repository or SQLiteRunRepository(
            self.settings.database_path
        )
        self._graph = build_qa_graph(
            llm_service=self.llm_service,
            settings=self.settings,
        )

    def analyze(self, requirement: str) -> RequirementAnalysis:
        """Run only the requirement analyst stage."""

        return analyze_requirement(requirement, self.llm_service)

    def run(self, requirement: str, feature: str = "feature") -> RunRecord:
        """Run the full pipeline and persist the resulting run record."""

        if not requirement or not requirement.strip():
            raise InvalidRequirementError("Requirement cannot be empty.")

        if len(requirement) > self.settings.max_requirement_length:
            raise InvalidRequirementError(
                "Requirement exceeds the maximum length of "
                f"{self.settings.max_requirement_length} characters."
            )

        feature_name = (feature or "").strip() or "feature"
        run_id = uuid.uuid4().hex
        created_at = datetime.now(timezone.utc)

        initial_state = {
            "run_id": run_id,
            "feature": feature_name,
            "requirement": requirement,
            "errors": [],
        }

        try:
            final_state = self._graph.invoke(initial_state)
        except Exception as exc:
            logger.exception(
                "QA workflow crashed for feature '%s'",
                feature_name,
            )
            final_state = {
                "errors": [f"Workflow execution failed: {exc}"],
            }

        errors = list(final_state.get("errors") or [])
        analysis = final_state.get("requirement_analysis")
        grouped = final_state.get("grouped_test_cases") or GroupedTestCases()
        completed_at = datetime.now(timezone.utc)

        if analysis is not None and grouped.total > 0 and not errors:
            status = RunStatus.COMPLETED
        else:
            status = RunStatus.FAILED

        report = final_state.get("final_report") or build_markdown_report(
            feature=feature_name,
            run_id=run_id,
            analysis=analysis,
            grouped=grouped,
            model_name=self.settings.model_name,
            generated_at=completed_at,
            errors=errors,
        )

        record = RunRecord(
            run_id=run_id,
            feature=feature_name,
            status=status,
            requirement=requirement,
            model_name=self.settings.model_name,
            created_at=created_at,
            completed_at=completed_at,
            requirement_analysis=analysis,
            test_cases=grouped,
            defects=list(final_state.get("defects") or []),
            report=report,
            errors=errors,
        )

        self.repository.save(record)
        self._persist_artifacts(record)

        logger.info(
            "QA run %s for feature '%s' finished with status %s "
            "(%d test cases).",
            run_id,
            feature_name,
            status.value,
            grouped.total,
        )

        return record

    def get_run(self, run_id: str) -> RunRecord | None:
        return self.repository.get(run_id)

    def list_runs(
        self,
        limit: int = 20,
        offset: int = 0,
    ) -> list[RunRecord]:
        return self.repository.list_runs(limit=limit, offset=offset)

    def count_runs(self) -> int:
        return self.repository.count()

    def _persist_artifacts(self, record: RunRecord) -> None:
        slug = feature_slug(record.feature)
        generated_at = (
            record.completed_at or record.created_at
        ).isoformat()

        category_payload = {
            "run_id": record.run_id,
            "feature": record.feature,
            "status": record.status.value,
            "model_name": record.model_name,
            "generated_at": generated_at,
            "counts": record.test_cases.counts(),
            "categories": record.test_cases.model_dump(mode="json"),
        }

        self.storage.save_json(
            f"runs/{record.run_id}/result.json",
            record.model_dump(mode="json"),
        )
        self.storage.save_json(
            f"runs/{record.run_id}/test_cases.json",
            category_payload,
        )
        self.storage.save_text(
            f"runs/{record.run_id}/report.md",
            record.report or "",
        )
        self.storage.save_json(
            f"generated_test_cases/{slug}_test_cases.json",
            category_payload,
        )
        self.storage.save_text(
            f"reports/{slug}_report.md",
            record.report or "",
        )
