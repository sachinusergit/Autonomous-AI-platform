"""Defect domain models."""

from enum import Enum
from pydantic import BaseModel, Field


class DefectSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Defect(BaseModel):
    id: str
    title: str
    description: str
    severity: DefectSeverity
    test_case_ids: list[str] = Field(default_factory=list)
