"""Tests for the flow-grounded scenario designer agent."""

import json

import pytest
from langchain_core.messages import AIMessage

from app.agents import scenario_designer
from app.core.exceptions import AgentExecutionError, InvalidRequirementError
from domain.test_case import TEST_CATEGORIES
from tests.helpers import StubLLMService


class FakeAgent:
    def __init__(self, responses):
        self.responses = list(responses)
        self.prompts: list[str] = []

    def invoke(self, prompt):
        self.prompts.append(prompt)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def make_scenario_dicts():
    return [
        {
            "id": "TS_POSITIVE_001",
            "title": "Verify successful login with valid credentials",
            "category": "positive",
            "description": "Confirm valid credentials open the dashboard.",
            "priority": "High",
            "flow_steps": [1, 2, 3],
            "requirement_ids": ["REQ_001"],
        },
        {
            "id": "TS_NEGATIVE_001",
            "title": "Verify login is rejected for a wrong password",
            "category": "negative",
            "description": "Confirm an invalid password shows an error.",
            "priority": "High",
            "flow_steps": [1, 2, 3],
            "requirement_ids": ["REQ_001"],
        },
        {
            "id": "TS_BOUNDARY_001",
            "title": "Verify password at the minimum length boundary",
            "category": "boundary",
            "description": "Confirm the minimum allowed password length works.",
            "priority": "Medium",
            "flow_steps": [1, 2, 3],
            "requirement_ids": ["REQ_001"],
        },
        {
            "id": "TS_SECURITY_001",
            "title": "Verify password is masked and not exposed",
            "category": "security",
            "description": "Confirm passwords stay hidden and are not echoed.",
            "priority": "High",
            "flow_steps": [2],
            "requirement_ids": [],
        },
        {
            "id": "TS_EDGE_001",
            "title": "Verify repeated rapid login clicks are handled",
            "category": "edge_case",
            "description": "Confirm rapid duplicate submissions do not break login.",
            "priority": "Low",
            "flow_steps": [3],
            "requirement_ids": [],
        },
    ]


def test_generate_scenarios_for_all_categories(monkeypatch):
    agent = FakeAgent(
        [AIMessage(json.dumps({"scenarios": make_scenario_dicts()}))]
    )
    monkeypatch.setattr(
        scenario_designer,
        "create_scenario_agent",
        lambda service: agent,
    )

    scenarios = scenario_designer.generate_test_scenarios(
        "Users log in with email and password.",
        flow_context="1. FILL Email\n2. FILL <password>\n3. CLICK Sign in",
        llm_service=StubLLMService(),
    )

    assert {scenario.category for scenario in scenarios} == set(TEST_CATEGORIES)
    assert len(scenarios) == 5
    assert scenarios[0].id == "TS_POSITIVE_001"
    assert "Users log in with email and password." in agent.prompts[0]
    assert "1. FILL Email" in agent.prompts[0]
    assert '"scenarios"' in agent.prompts[0]


def test_scenario_parser_normalizes_aliases_and_titles(monkeypatch):
    data = make_scenario_dicts()
    data[0]["title"] = "successful login opens dashboard"
    data[1]["category"] = "validation"
    data[1]["title"] = "wrong password is rejected"
    data[4]["category"] = "edge cases"
    data[4]["flow_steps"] = "step 3"
    agent = FakeAgent([json.dumps(data)])
    monkeypatch.setattr(
        scenario_designer,
        "create_scenario_agent",
        lambda service: agent,
    )

    scenarios = scenario_designer.generate_test_scenarios(
        "Users log in with email and password.",
        llm_service=StubLLMService(),
    )

    by_id = {scenario.id: scenario for scenario in scenarios}
    assert by_id["TS_POSITIVE_001"].title == "Verify successful login opens dashboard"
    assert by_id["TS_NEGATIVE_001"].category == "negative"
    assert by_id["TS_NEGATIVE_001"].title == "Verify wrong password is rejected"
    assert by_id["TS_EDGE_001"].category == "edge_case"
    assert by_id["TS_EDGE_001"].flow_steps == [3]
    assert {s.category for s in scenarios} == set(TEST_CATEGORIES)


def test_scenario_missing_category_fails_with_clear_error(monkeypatch):
    data = make_scenario_dicts()[:-1]
    agent = FakeAgent([json.dumps({"scenarios": data})])
    monkeypatch.setattr(
        scenario_designer,
        "create_scenario_agent",
        lambda service: agent,
    )

    with pytest.raises(AgentExecutionError) as error:
        scenario_designer.generate_test_scenarios(
            "Users log in with email and password.",
            llm_service=StubLLMService(max_retries=0),
        )

    assert "missing required categories: edge_case" in str(error.value)


def test_scenario_generation_retries_invalid_response(monkeypatch):
    missing = make_scenario_dicts()[:-1]
    valid = make_scenario_dicts()
    agent = FakeAgent(
        [
            json.dumps({"scenarios": missing}),
            json.dumps({"scenarios": valid}),
        ]
    )
    monkeypatch.setattr(
        scenario_designer,
        "create_scenario_agent",
        lambda service: agent,
    )

    scenarios = scenario_designer.generate_test_scenarios(
        "Users log in with email and password.",
        llm_service=StubLLMService(max_retries=1),
    )

    assert len(agent.prompts) == 2
    assert len(scenarios) == 5


def test_scenario_generation_rejects_empty_requirement(monkeypatch):
    def fail_if_called(service):
        raise AssertionError("Agent should not be created.")

    monkeypatch.setattr(
        scenario_designer,
        "create_scenario_agent",
        fail_if_called,
    )

    with pytest.raises(InvalidRequirementError):
        scenario_designer.generate_test_scenarios(
            "   ",
            llm_service=StubLLMService(),
        )
