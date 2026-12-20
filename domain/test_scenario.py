"""Domain models for test scenarios and flow-grounded web designs."""

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from domain.test_case import GroupedTestCases, TestPriority


class TestScenario(BaseModel):
    id: str
    title: str
    category: str
    description: str
    priority: TestPriority = TestPriority.HIGH
    flow_steps: list[int] = Field(default_factory=list)
    requirement_ids: list[str] = Field(default_factory=list)


class WebRequirementDesign(BaseModel):
    flow_name: str | None = None
    requirement: str
    scenarios: list[TestScenario]
    test_cases: GroupedTestCases
    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
