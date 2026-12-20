"""Tests for WebQAService flow storage and requirement design."""

import json

import pytest

from app.core.config import Settings
from app.services import web_qa_service
from app.services.web_qa_service import (
    WebQAService,
    build_web_design_report,
    flow_to_prompt_context,
)
from domain.test_case import TEST_CATEGORIES
from domain.test_scenario import (
    TestScenario as Scenario,
    WebRequirementDesign,
)
from domain.web_flow import FlowStep, WebFlow
from domain.test_case import group_test_cases
from tests.helpers import StubLLMService, make_test_cases


def make_flow(name: str = "login") -> WebFlow:
    return WebFlow(
        name=name,
        start_url="https://example.com/login",
        steps=[
            FlowStep(
                step_id=1,
                action="fill",
                selector={"kind": "css", "value": "#email"},
                value="user@example.com",
                page_path="/login",
                page_url="https://example.com/login",
                label="Email",
            ),
            FlowStep(
                step_id=2,
                action="fill",
                selector={"kind": "css", "value": "#password"},
                value="",
                secret="password",
                page_path="/login",
                page_url="https://example.com/login",
                label="Password",
            ),
            FlowStep(
                step_id=3,
                action="click",
                selector={"kind": "testid", "value": "login-button"},
                page_path="/login",
                page_url="https://example.com/login",
                label="Sign in",
            ),
        ],
        final_path="/dashboard",
        final_url="https://example.com/dashboard",
    )


def make_scenarios() -> list[Scenario]:
    titles = {
        "positive": "Verify successful login with valid credentials",
        "negative": "Verify login is rejected for an invalid password",
        "boundary": "Verify login at minimum password length",
        "security": "Verify password is masked and protected",
        "edge_case": "Verify repeated login clicks are handled",
    }
    ids = {
        "positive": "TS_POSITIVE_001",
        "negative": "TS_NEGATIVE_001",
        "boundary": "TS_BOUNDARY_001",
        "security": "TS_SECURITY_001",
        "edge_case": "TS_EDGE_001",
    }
    return [
        Scenario(
            id=ids[category],
            title=titles[category],
            category=category,
            description=f"Scenario for {category} login behavior.",
            flow_steps=[1, 2, 3],
            requirement_ids=["REQ_001"],
        )
        for category in TEST_CATEGORIES
    ]


def test_flow_to_prompt_context_masks_secrets():
    context = flow_to_prompt_context(make_flow())

    assert "Flow name: login" in context
    assert "1. FILL: Fill 'Email' with 'user@example.com'" in context
    assert "2. FILL: Fill 'Password' with <password>" in context
    assert "3. CLICK: Click 'Sign in'" in context
    assert "Expected final page: /dashboard" in context
    assert "secret123" not in context


def test_save_load_and_list_flows_roundtrip(tmp_path):
    service = WebQAService(
        settings=Settings(output_dir=tmp_path),
        llm_service=StubLLMService(),
    )
    flow = make_flow("Login Flow")
    saved_path = service.save_flow(flow)

    assert saved_path.exists()
    assert saved_path.parent == tmp_path / "flows"

    loaded = service.load_flow("Login Flow")
    assert loaded.name == "Login Flow"
    assert loaded.start_url == flow.start_url
    assert len(loaded.steps) == 3
    assert loaded.steps[1].secret == "password"
    assert loaded.final_path == "/dashboard"
    assert "secret123" not in saved_path.read_text(encoding="utf-8")

    listed = service.list_flows()
    assert [item.name for item in listed] == ["Login Flow"]
    assert flow_to_prompt_context(loaded).startswith("Flow name: Login Flow")


def test_load_missing_flow_raises_helpful_error(tmp_path):
    service = WebQAService(
        settings=Settings(output_dir=tmp_path),
        llm_service=StubLLMService(),
    )

    with pytest.raises(FileNotFoundError) as error:
        service.load_flow("does not exist")

    assert "No recorded flow named 'does not exist'" in str(error.value)
    assert "does_not_exist.json" in str(error.value)


def test_list_flows_skips_unreadable_files(tmp_path):
    service = WebQAService(
        settings=Settings(output_dir=tmp_path),
        llm_service=StubLLMService(),
    )
    service.save_flow(make_flow("valid"))
    (tmp_path / "flows" / "broken.json").write_text(
        "{not json",
        encoding="utf-8",
    )

    flows = service.list_flows()

    assert [flow.name for flow in flows] == ["valid"]


def test_design_from_requirement_grounds_generation_in_flow(
    tmp_path,
    monkeypatch,
):
    service = WebQAService(
        settings=Settings(output_dir=tmp_path),
        llm_service=StubLLMService(),
    )
    service.save_flow(make_flow("login"))

    captured: dict[str, object] = {}
    scenarios = make_scenarios()
    test_cases = make_test_cases()

    def fake_generate_scenarios(
        requirement: str,
        flow_context: str = "",
        llm_service=None,
    ):
        captured["scenario_requirement"] = requirement
        captured["flow_context"] = flow_context
        captured["scenario_llm"] = llm_service
        return scenarios

    def fake_generate_test_cases(requirement: str, llm_service=None):
        captured["designer_input"] = requirement
        captured["test_llm"] = llm_service
        return test_cases

    monkeypatch.setattr(
        web_qa_service,
        "generate_test_scenarios",
        fake_generate_scenarios,
    )
    monkeypatch.setattr(
        web_qa_service,
        "generate_test_cases",
        fake_generate_test_cases,
    )

    requirement = (
        "JIRA QA-101: Users log in with email and password. "
        "Valid credentials open the dashboard."
    )
    design, paths = service.design_from_requirement(
        requirement,
        flow_name="login",
        feature="Login Ticket",
    )

    assert isinstance(design, WebRequirementDesign)
    assert design.flow_name == "login"
    assert design.requirement == requirement
    assert len(design.scenarios) == 5
    assert design.test_cases.total == 5
    for category in TEST_CATEGORIES:
        assert len(getattr(design.test_cases, category)) == 1

    assert captured["scenario_requirement"] == requirement
    assert "Flow name: login" in str(captured["flow_context"])
    assert "3. CLICK: Click 'Sign in'" in str(captured["flow_context"])
    assert captured["scenario_llm"] is service.llm_service
    assert captured["test_llm"] is service.llm_service

    designer_input = str(captured["designer_input"])
    assert "ORIGINAL JIRA REQUIREMENT:" in designer_input
    assert "RECORDED BROWSER FLOW" in designer_input
    assert "TEST SCENARIOS TO COVER:" in designer_input
    assert "TS_POSITIVE_001 [positive]" in designer_input
    assert "Fill 'Email' with 'user@example.com'" in designer_input
    assert "Fill 'Password' with <password>" in designer_input

    assert paths["design"].exists()
    assert paths["report"].exists()
    assert paths["design"].parent == tmp_path / "web_designs"
    assert paths["report"].name.endswith("_report.md")

    saved = json.loads(paths["design"].read_text(encoding="utf-8"))
    assert saved["flow_name"] == "login"
    assert len(saved["scenarios"]) == 5
    assert sum(
        len(saved["test_cases"][category])
        for category in TEST_CATEGORIES
    ) == 5

    report = paths["report"].read_text(encoding="utf-8")
    assert "# Web QA Requirement Design: login" in report
    assert "## Test Scenarios" in report
    assert "## Recorded Flow Steps" in report
    assert "## Test Cases by Category" in report
    assert "TS_POSITIVE_001" in report
    assert "TC_FEATURE_001" in report
    assert "secret123" not in report


def test_design_without_flow_skips_flow_context(tmp_path, monkeypatch):
    service = WebQAService(
        settings=Settings(output_dir=tmp_path),
        llm_service=StubLLMService(),
    )
    captured: dict[str, object] = {}
    scenarios = make_scenarios()

    def fake_generate_scenarios(
        requirement: str,
        flow_context: str = "",
        llm_service=None,
    ):
        captured["flow_context"] = flow_context
        return scenarios

    def fake_generate_test_cases(requirement: str, llm_service=None):
        captured["designer_input"] = requirement
        return make_test_cases()

    monkeypatch.setattr(
        web_qa_service,
        "generate_test_scenarios",
        fake_generate_scenarios,
    )
    monkeypatch.setattr(
        web_qa_service,
        "generate_test_cases",
        fake_generate_test_cases,
    )

    design, paths = service.design_from_requirement(
        "Users can reset their password by email."
    )

    assert design.flow_name is None
    assert captured["flow_context"] == ""
    assert "RECORDED BROWSER FLOW" not in str(captured["designer_input"])
    assert paths["design"].parent == tmp_path / "web_designs"
    assert paths["design"].name.startswith("jira_ticket_")
    report = paths["report"].read_text(encoding="utf-8")
    assert "## Recorded Flow Steps" not in report
    assert "Recorded flow: not linked" in report


def test_design_rejects_empty_requirement(tmp_path):
    service = WebQAService(
        settings=Settings(output_dir=tmp_path),
        llm_service=StubLLMService(),
    )

    with pytest.raises(ValueError):
        service.design_from_requirement("   ")


def test_build_web_design_report_contains_all_sections():
    grouped = group_test_cases(make_test_cases())
    design = WebRequirementDesign(
        flow_name="login",
        requirement="JIRA QA-101: Users log in.",
        scenarios=make_scenarios(),
        test_cases=grouped,
    )

    report = build_web_design_report(design, flow=make_flow("login"))

    assert "# Web QA Requirement Design: login" in report
    assert "| TS_NEGATIVE_001 | negative |" in report
    assert "| 2 | fill | Fill 'Password' with <password> | /login |" in report
    assert "### Positive (1)" in report
    assert "### Edge Cases (1)" in report
    assert "### Security (1)" in report
    assert "### Negative (1)" in report
    assert "### Boundary (1)" in report
    assert report.endswith("\n")
