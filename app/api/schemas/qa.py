"""Request and response schemas for the QA API."""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from domain.requirement import RequirementAnalysis
from domain.run import RunRecord, RunStatus
from domain.test_case import GroupedTestCases


class FeatureRequest(BaseModel):
    requirement: str = Field(
        min_length=1,
        max_length=50000,
        description="Natural-language software requirement.",
    )
    feature: str = Field(
        default="feature",
        min_length=1,
        max_length=100,
        description="Short feature name used for labeling and artifacts.",
    )

    @field_validator("requirement")
    @classmethod
    def validate_requirement(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Requirement cannot be blank.")
        return stripped

    @field_validator("feature")
    @classmethod
    def validate_feature(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Feature cannot be blank.")
        return stripped


class AnalyzeRequirementRequest(FeatureRequest):
    pass


class GenerateTestCasesRequest(FeatureRequest):
    pass


class CategoryCounts(BaseModel):
    """Per-category test-case counts used by API responses."""

    positive: int = 0
    negative: int = 0
    boundary: int = 0
    security: int = 0
    edge_case: int = 0
    total: int = 0


class RequirementAnalysisResponse(BaseModel):
    feature: str
    analysis: RequirementAnalysis


class TestCasesResponse(BaseModel):
    run_id: str
    feature: str
    status: RunStatus
    model_name: str
    generated_at: datetime
    counts: CategoryCounts
    categories: GroupedTestCases

    @classmethod
    def from_record(cls, record: RunRecord) -> "TestCasesResponse":
        grouped = record.test_cases
        return cls(
            run_id=record.run_id,
            feature=record.feature,
            status=record.status,
            model_name=record.model_name,
            generated_at=record.completed_at or record.created_at,
            counts=CategoryCounts(**grouped.counts()),
            categories=grouped,
        )


class RunListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    runs: list[RunRecord]


class RunResultsResponse(BaseModel):
    run_id: str
    feature: str
    status: RunStatus
    counts: CategoryCounts
    categories: GroupedTestCases
    traceability: dict = Field(default_factory=dict)


class ReportResponse(BaseModel):
    run_id: str
    feature: str
    status: RunStatus
    report: str


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "autonomous-qa-ai"
    version: str
    model_name: str
