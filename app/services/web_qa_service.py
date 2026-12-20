"""Web QA service: recorded flows, deterministic replay, and ticket design."""

from __future__ import annotations

import json
from pathlib import Path
import uuid

from adapters.artifact_storage.local_storage import LocalArtifactStorage
from adapters.playwright.recorder import (
    StepCallback,
    record_flow as record_flow_browser,
)
from adapters.playwright.replayer import (
    StepResultCallback,
    replay_flow as replay_flow_browser,
)
from app.agents.scenario_designer import generate_test_scenarios
from app.agents.test_designer import generate_test_cases
from app.core.config import Settings
from app.core.logging import get_logger
from app.services.llm_service import LLMService, LLMServiceProtocol
from app.services.qa_service import feature_slug
from domain.test_case import (
    CATEGORY_LABELS,
    TEST_CATEGORIES,
    GroupedTestCases,
    TestCase,
    group_test_cases,
)
from domain.test_scenario import TestScenario, WebRequirementDesign
from domain.web_flow import ReplayResult, WebFlow

logger = get_logger(__name__)


def flow_to_prompt_context(flow: WebFlow) -> str:
    """Create a compact textual summary of recorded flow steps for LLMs."""

    lines = [
        f"Flow name: {flow.name}",
        f"Start URL: {flow.start_url}",
        "Recorded steps:",
    ]

    if not flow.steps:
        lines.append("(no recorded actions)")

    for step in flow.steps:
        page_suffix = f" [page: {step.page_path}]" if step.page_path else ""
        lines.append(
            f"{step.step_id}. {step.action.upper()}: "
            f"{step.describe()}{page_suffix}"
        )

    if flow.final_path:
        lines.append(f"Expected final page: {flow.final_path}")

    return "\n".join(lines)


def _build_designer_input(
    requirement: str,
    scenarios: list[TestScenario],
    flow: WebFlow | None,
) -> str:
    scenario_lines = [
        (
            f"- {scenario.id} [{scenario.category}] "
            f"{scenario.title}: {scenario.description} "
            f"(flow_steps={scenario.flow_steps})"
        )
        for scenario in scenarios
    ]

    sections = [
        "ORIGINAL JIRA REQUIREMENT:",
        requirement.strip(),
    ]

    if flow is not None:
        sections.extend(
            [
                "",
                "RECORDED BROWSER FLOW (ground test steps in these real UI actions):",
                flow_to_prompt_context(flow),
            ]
        )

    sections.extend(
        [
            "",
            "TEST SCENARIOS TO COVER:",
            *scenario_lines,
        ]
    )

    return "\n".join(sections)


def _format_test_case(case: TestCase) -> list[str]:
    lines = [
        f"### {case.id} — {case.title}",
        f"- Category: {case.type}",
        f"- Priority: {case.priority.value}",
    ]
    if case.requirement_ids:
        lines.append(
            "- Requirement IDs: " + ", ".join(case.requirement_ids)
        )
    lines.append("- Preconditions:")
    lines.extend(f"  - {item}" for item in case.preconditions)
    lines.append("- Steps:")
    lines.extend(
        f"  {index}. {step}"
        for index, step in enumerate(case.steps, start=1)
    )
    if case.test_data:
        lines.append(
            "- Test data: `"
            + json.dumps(case.test_data, ensure_ascii=False)
            + "`"
        )
    lines.append(f"- Expected result: {case.expected_result}")
    if case.assumptions:
        lines.append("- Assumptions:")
        lines.extend(f"  - {item}" for item in case.assumptions)
    lines.append("")
    return lines


def build_web_design_report(
    design: WebRequirementDesign,
    flow: WebFlow | None = None,
) -> str:
    """Build a Markdown report for scenarios and categorized test cases."""

    lines: list[str] = [
        f"# Web QA Requirement Design: {design.flow_name or 'requirement'}",
        "",
        f"- Generated at: {design.generated_at.isoformat()}",
        f"- Recorded flow: {design.flow_name or 'not linked'}",
        "",
        "## Jira Requirement",
        "",
        design.requirement.strip(),
        "",
        "## Test Scenarios",
        "",
        "| ID | Category | Priority | Title | Flow Steps | Description |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    for scenario in design.scenarios:
        flow_steps = ", ".join(str(step) for step in scenario.flow_steps)
        lines.append(
            f"| {scenario.id} | {scenario.category} | "
            f"{scenario.priority.value} | {scenario.title} | "
            f"{flow_steps or '-'} | {scenario.description} |"
        )

    if flow is not None:
        lines.extend(
            [
                "",
                "## Recorded Flow Steps",
                "",
                "| Step | Action | Description | Page |",
                "| --- | --- | --- | --- |",
            ]
        )
        for step in flow.steps:
            lines.append(
                f"| {step.step_id} | {step.action} | "
                f"{step.describe()} | {step.page_path or '-'} |"
            )

    lines.extend(["", "## Test Cases by Category", ""])
    for category in TEST_CATEGORIES:
        cases = getattr(design.test_cases, category)
        lines.append(
            f"### {CATEGORY_LABELS[category]} ({len(cases)})"
        )
        lines.append("")
        if not cases:
            lines.extend(["_No test cases generated._", ""])
            continue
        for case in cases:
            lines.extend(_format_test_case(case))

    return "\n".join(lines).strip() + "\n"


class WebQAService:
    """Coordinate browser flow recording, replay, and ticket design."""

    def __init__(
        self,
        settings: Settings | None = None,
        llm_service: LLMServiceProtocol | None = None,
        storage: LocalArtifactStorage | None = None,
    ) -> None:
        self.settings = settings or Settings.from_environment()
        self.llm_service = llm_service or LLMService(self.settings)
        self.storage = storage or LocalArtifactStorage(
            self.settings.output_dir
        )

    def _flow_relpath(self, name: str) -> str:
        return f"flows/{feature_slug(name)}.json"

    def save_flow(self, flow: WebFlow) -> Path:
        return self.storage.save_json(
            self._flow_relpath(flow.name),
            flow.model_dump(mode="json"),
        )

    def load_flow(self, name: str) -> WebFlow:
        relative = self._flow_relpath(name)
        if not self.storage.exists(relative):
            expected = self.storage.base_dir / relative
            raise FileNotFoundError(
                f"No recorded flow named '{name}'. Expected file: "
                f"{expected}"
            )
        data = self.storage.read_json(relative)
        return WebFlow.model_validate(data)

    def list_flows(self) -> list[WebFlow]:
        flows_dir = self.storage.base_dir / "flows"
        if not flows_dir.exists():
            return []

        flows: list[WebFlow] = []
        for path in sorted(flows_dir.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                flows.append(WebFlow.model_validate(data))
            except Exception as exc:
                logger.warning(
                    "Skipping unreadable flow file '%s': %s",
                    path,
                    exc,
                )
        return flows

    def record_flow(
        self,
        url: str,
        name: str = "flow",
        *,
        on_step: StepCallback | None = None,
        timeout_ms: int = 30_000,
    ) -> tuple[WebFlow, Path]:
        flow = record_flow_browser(
            url,
            name,
            headless=False,
            timeout_ms=timeout_ms,
            on_step=on_step,
        )
        path = self.save_flow(flow)
        return flow, path

    def replay_flow(
        self,
        name: str,
        *,
        headless: bool = False,
        timeout_ms: int = 15_000,
        secrets: dict[str, str] | None = None,
        prompt_secrets: bool = True,
        on_step: StepResultCallback | None = None,
    ) -> tuple[ReplayResult, Path]:
        flow = self.load_flow(name)
        result = replay_flow_browser(
            flow,
            headless=headless,
            timeout_ms=timeout_ms,
            secret_overrides=secrets,
            screenshot_dir=self.storage.base_dir / "screenshots",
            prompt_secrets=prompt_secrets,
            on_step=on_step,
        )

        timestamp = result.started_at.strftime("%Y%m%d_%H%M%S")
        relative = (
            f"web_runs/{feature_slug(flow.name)}_{timestamp}_"
            f"{uuid.uuid4().hex[:6]}.json"
        )
        result_path = self.storage.save_json(
            relative,
            result.model_dump(mode="json"),
        )
        return result, result_path

    def design_from_requirement(
        self,
        requirement: str,
        flow_name: str | None = None,
        feature: str | None = None,
    ) -> tuple[WebRequirementDesign, dict[str, Path]]:
        if not requirement or not requirement.strip():
            raise ValueError("Requirement cannot be empty.")

        flow = self.load_flow(flow_name) if flow_name else None
        flow_context = (
            flow_to_prompt_context(flow) if flow is not None else ""
        )

        scenarios = generate_test_scenarios(
            requirement,
            flow_context=flow_context,
            llm_service=self.llm_service,
        )

        designer_input = _build_designer_input(
            requirement,
            scenarios,
            flow,
        )
        test_cases = generate_test_cases(
            designer_input,
            llm_service=self.llm_service,
        )
        grouped: GroupedTestCases = group_test_cases(test_cases)

        design = WebRequirementDesign(
            flow_name=flow.name if flow is not None else None,
            requirement=requirement,
            scenarios=scenarios,
            test_cases=grouped,
        )

        slug = feature_slug(
            feature or (flow.name if flow is not None else "") or "jira_ticket"
        )
        timestamp = design.generated_at.strftime("%Y%m%d_%H%M%S")
        unique = uuid.uuid4().hex[:6]
        design_path = self.storage.save_json(
            f"web_designs/{slug}_{timestamp}_{unique}.json",
            design.model_dump(mode="json"),
        )
        report_path = self.storage.save_text(
            f"web_designs/{slug}_{timestamp}_{unique}_report.md",
            build_web_design_report(design, flow=flow),
        )

        logger.info(
            "Saved web requirement design with %d scenarios and %d "
            "test cases.",
            len(scenarios),
            grouped.total,
        )
        return design, {
            "design": design_path,
            "report": report_path,
        }
