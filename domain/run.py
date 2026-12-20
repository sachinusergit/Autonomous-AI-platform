"""QA pipeline run domain models."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from domain.defect import Defect
from domain.requirement import RequirementAnalysis
from domain.test_case import GroupedTestCases


class RunStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class RunRecord(BaseModel):
    """Persisted outcome of a single QA pipeline execution."""

    run_id: str
    feature: str
    status: RunStatus
    requirement: str
    model_name: str
    created_at: datetime
    completed_at: datetime | None = None
    requirement_analysis: RequirementAnalysis | None = None
    test_cases: GroupedTestCases = Field(default_factory=GroupedTestCases)
    defects: list[Defect] = Field(default_factory=list)
    report: str | None = None
    errors: list[str] = Field(default_factory=list)
