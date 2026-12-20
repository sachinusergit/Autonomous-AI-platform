"""HTTP routes for the QA pipeline."""

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app import __version__
from app.api.dependencies import (
    get_app_settings,
    get_pipeline_service,
    verify_api_key,
)
from app.api.schemas.qa import (
    AnalyzeRequirementRequest,
    CategoryCounts,
    GenerateTestCasesRequest,
    HealthResponse,
    ReportResponse,
    RequirementAnalysisResponse,
    RunListResponse,
    RunResultsResponse,
    TestCasesResponse,
)
from app.core.config import Settings
from app.core.exceptions import NotFoundError
from app.services.qa_service import QAPipelineService
from app.services.traceability_service import build_traceability_matrix
from domain.run import RunRecord, RunStatus

router = APIRouter()


def _get_record_or_404(
    pipeline: QAPipelineService,
    run_id: str,
) -> RunRecord:
    record = pipeline.get_run(run_id)
    if record is None:
        raise NotFoundError(f"Run '{run_id}' was not found.")
    return record


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health_endpoint(
    settings: Settings = Depends(get_app_settings),
) -> HealthResponse:
    return HealthResponse(
        status="ok",
        service="autonomous-qa-ai",
        version=__version__,
        model_name=settings.model_name,
    )


@router.post(
    "/requirements/analyze",
    response_model=RequirementAnalysisResponse,
    dependencies=[Depends(verify_api_key)],
    tags=["qa"],
)
def analyze_requirement_endpoint(
    payload: AnalyzeRequirementRequest,
    pipeline: QAPipelineService = Depends(get_pipeline_service),
) -> RequirementAnalysisResponse:
    analysis = pipeline.analyze(payload.requirement)
    return RequirementAnalysisResponse(
        feature=payload.feature,
        analysis=analysis,
    )


@router.post(
    "/test-cases/generate",
    response_model=TestCasesResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_api_key)],
    tags=["qa"],
)
def generate_test_cases_endpoint(
    payload: GenerateTestCasesRequest,
    pipeline: QAPipelineService = Depends(get_pipeline_service),
) -> TestCasesResponse:
    record = pipeline.run(payload.requirement, payload.feature)

    if record.status == RunStatus.FAILED:
        raise HTTPException(
            status_code=502,
            detail={
                "message": "Test case generation failed.",
                "run_id": record.run_id,
                "errors": record.errors,
            },
        )

    return TestCasesResponse.from_record(record)


@router.get(
    "/runs",
    response_model=RunListResponse,
    dependencies=[Depends(verify_api_key)],
    tags=["qa"],
)
def list_runs_endpoint(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    pipeline: QAPipelineService = Depends(get_pipeline_service),
) -> RunListResponse:
    runs = pipeline.list_runs(limit=limit, offset=offset)
    return RunListResponse(
        total=pipeline.count_runs(),
        limit=limit,
        offset=offset,
        runs=runs,
    )


@router.get(
    "/runs/{run_id}",
    response_model=RunRecord,
    dependencies=[Depends(verify_api_key)],
    tags=["qa"],
)
def get_run_endpoint(
    run_id: str,
    pipeline: QAPipelineService = Depends(get_pipeline_service),
) -> RunRecord:
    return _get_record_or_404(pipeline, run_id)


@router.get(
    "/runs/{run_id}/results",
    response_model=RunResultsResponse,
    dependencies=[Depends(verify_api_key)],
    tags=["qa"],
)
def get_run_results_endpoint(
    run_id: str,
    pipeline: QAPipelineService = Depends(get_pipeline_service),
) -> RunResultsResponse:
    record = _get_record_or_404(pipeline, run_id)
    grouped = record.test_cases

    traceability: dict = {}
    if record.requirement_analysis is not None:
        traceability = build_traceability_matrix(
            record.requirement_analysis,
            grouped.all_cases(),
        )

    return RunResultsResponse(
        run_id=record.run_id,
        feature=record.feature,
        status=record.status,
        counts=CategoryCounts(**grouped.counts()),
        categories=grouped,
        traceability=traceability,
    )


@router.get(
    "/reports/{run_id}",
    response_model=ReportResponse,
    dependencies=[Depends(verify_api_key)],
    tags=["qa"],
)
def get_report_endpoint(
    run_id: str,
    pipeline: QAPipelineService = Depends(get_pipeline_service),
) -> ReportResponse:
    record = _get_record_or_404(pipeline, run_id)

    if not record.report:
        raise NotFoundError(f"Report for run '{run_id}' is not available.")

    return ReportResponse(
        run_id=record.run_id,
        feature=record.feature,
        status=record.status,
        report=record.report,
    )
