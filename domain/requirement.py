"""Requirement-analysis domain models."""

from pydantic import BaseModel, Field


class RequirementAnalysis(BaseModel):
    summary: str = Field(description="Short summary of the requirement")
    functional_requirements: list[str] = Field(
        description="List of functional requirements"
    )
    acceptance_criteria: list[str] = Field(
        description="Testable acceptance criteria"
    )
    ambiguities: list[str] = Field(
        description="Missing or unclear information"
    )
    risks: list[str] = Field(
        description="Potential functional or testing risks"
    )
