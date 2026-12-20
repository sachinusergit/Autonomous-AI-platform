"""Test execution result domain models."""

from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field


class TestStatus(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


class TestResult(BaseModel):
    test_case_id: str
    status: TestStatus
    started_at: datetime
    completed_at: datetime
    duration_ms: int = Field(ge=0)
    error_message: str | None = None
    screenshots: list[str] = Field(default_factory=list)
