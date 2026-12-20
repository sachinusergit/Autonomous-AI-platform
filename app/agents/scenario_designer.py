"""Test-scenario designer agent grounded in a requirement and recorded flow."""

from __future__ import annotations

import json
import re
import time
from typing import Any

from langchain_core.messages import AIMessage
from langchain_ollama import ChatOllama
from pydantic import TypeAdapter, ValidationError

from app.core.exceptions import AgentExecutionError, InvalidRequirementError
from app.core.logging import get_logger
from app.services.llm_service import LLMService, LLMServiceProtocol
from domain.test_case import TEST_CATEGORIES
from domain.test_scenario import TestScenario

logger = get_logger(__name__)

CATEGORY_ALIASES: dict[str, str] = {
    "positive": "positive",
    "happy path": "positive",
    "functional": "positive",
    "negative": "negative",
    "error": "negative",
    "validation": "negative",
    "boundary": "boundary",
    "limit": "boundary",
    "security": "security",
    "edge_case": "edge_case",
    "edge case": "edge_case",
    "edge cases": "edge_case",
    "edge-case": "edge_case",
    "edgecase": "edge_case",
    "edge": "edge_case",
}

CATEGORY_ID_MARKERS: dict[str, str] = {
    "positive": "POSITIVE",
    "negative": "NEGATIVE",
    "boundary": "BOUNDARY",
    "security": "SECURITY",
    "edge_case": "EDGE",
}


def create_scenario_agent(
    llm_service: LLMServiceProtocol | None = None,
) -> ChatOllama:
    """Create the LLM used for scenario generation."""

    service = llm_service or LLMService()
    return service.get_langchain_model(
        num_predict=1200,
        temperature=0.1,
        json_mode=True,
    )


def _normalize_category(raw_category: str) -> str:
    key = " ".join(raw_category.strip().lower().split())
    return CATEGORY_ALIASES.get(key, key)


def _extract_json(response: object) -> Any:
    if isinstance(response, AIMessage):
        response = response.content
    if not isinstance(response, str):
        return response

    cleaned = response.strip()
    cleaned = re.sub(
        r"^\s*```(?:json)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\s*```\s*$", "", cleaned)

    if not cleaned.startswith(("[", "{")):
        start_array = cleaned.find("[")
        start_object = cleaned.find("{")
        candidates = [
            value for value in (start_array, start_object) if value != -1
        ]
        if not candidates:
            raise ValueError("No JSON data found in model response.")
        start = min(candidates)
        closing = "]" if cleaned[start] == "[" else "}"
        end = cleaned.rfind(closing)
        if end == -1 or end < start:
            raise ValueError("No JSON data found in model response.")
        cleaned = cleaned[start:end + 1]

    return json.loads(cleaned)


def _parse_scenarios(response: object) -> list[TestScenario]:
    try:
        data = _extract_json(response)

        if isinstance(data, dict):
            scenarios_data = None
            for key in ("scenarios", "test_scenarios", "items", "results"):
                if isinstance(data.get(key), list):
                    scenarios_data = data[key]
                    break
            if scenarios_data is None:
                list_values = [
                    value
                    for value in data.values()
                    if isinstance(value, list)
                ]
                if len(list_values) == 1:
                    scenarios_data = list_values[0]
            data = scenarios_data

        if not isinstance(data, list) or not data:
            raise ValueError(
                "Response must contain a non-empty scenarios array."
            )

        normalized: list[Any] = []
        for item in data:
            if isinstance(item, dict):
                item = dict(item)
                raw_type = item.get("category", item.get("type"))
                if isinstance(raw_type, str):
                    item["category"] = _normalize_category(raw_type)
                raw_title = item.get("title")
                if isinstance(raw_title, str):
                    title = " ".join(raw_title.strip().split())
                    if title.lower().startswith("verify "):
                        title = "Verify " + title[7:].strip()
                    elif title:
                        title = f"Verify {title}"
                    item["title"] = title
                raw_steps = item.get("flow_steps", [])
                if isinstance(raw_steps, str):
                    item["flow_steps"] = [
                        int(part)
                        for part in re.findall(r"\d+", raw_steps)
                    ]
                raw_scenario_id = item.get("id")
                if isinstance(raw_scenario_id, str):
                    item["id"] = raw_scenario_id.strip()
            normalized.append(item)

        scenarios = TypeAdapter(list[TestScenario]).validate_python(
            normalized
        )
        return _validate_scenarios(scenarios)
    except (
        json.JSONDecodeError,
        ValidationError,
        TypeError,
        ValueError,
    ) as exc:
        raise AgentExecutionError(
            f"Scenario Designer returned an invalid response: {exc}"
        ) from exc


def _validate_scenarios(
    scenarios: list[TestScenario],
) -> list[TestScenario]:
    if not scenarios:
        raise ValueError("Scenarios cannot be empty.")

    seen_ids: set[str] = set()
    seen_titles: set[str] = set()
    categories: set[str] = set()

    for scenario in scenarios:
        normalized_id = scenario.id.strip().lower()
        normalized_title = " ".join(
            scenario.title.strip().lower().split()
        )

        if not normalized_id:
            raise ValueError("Scenario ID cannot be empty.")
        if not scenario.title.strip().startswith("Verify "):
            raise ValueError(
                f"Scenario '{scenario.id}' title must start with 'Verify '."
            )
        if normalized_id in seen_ids:
            raise ValueError(
                f"Duplicate scenario ID found: {scenario.id}"
            )
        if normalized_title in seen_titles:
            raise ValueError(
                f"Duplicate scenario title found: {scenario.title}"
            )
        if scenario.category not in TEST_CATEGORIES:
            raise ValueError(
                f"Unsupported scenario category '{scenario.category}' "
                f"in {scenario.id}."
            )
        if not scenario.description.strip():
            raise ValueError(
                f"Scenario '{scenario.id}' must contain a description."
            )
        if any(step < 1 for step in scenario.flow_steps):
            raise ValueError(
                f"Scenario '{scenario.id}' flow_steps must be positive."
            )

        seen_ids.add(normalized_id)
        seen_titles.add(normalized_title)
        categories.add(scenario.category)

    missing = [
        category
        for category in TEST_CATEGORIES
        if category not in categories
    ]
    if missing:
        raise ValueError(
            "Scenarios are missing required categories: "
            + ", ".join(missing)
            + "."
        )

    return scenarios


def _build_scenario_prompt(
    requirement: str,
    flow_context: str,
) -> str:
    flow_block = flow_context.strip() or "(no recorded browser flow)"
    return f"""
You are a senior QA engineer.

JIRA REQUIREMENT:
{requirement}

RECORDED BROWSER FLOW:
{flow_block}

TASK:
Write exactly 5 high-level test scenarios, one for each category:
positive, negative, boundary, security, edge_case.
Rules:
- Use "category": exactly one of positive, negative, boundary, security, edge_case.
- Use IDs TS_POSITIVE_001, TS_NEGATIVE_001, TS_BOUNDARY_001, TS_SECURITY_001, TS_EDGE_001.
- Every title MUST start with "Verify " and name a specific scenario from the requirement.
- description: one concise sentence explaining the scenario goal.
- priority: High, Medium, or Low.
- flow_steps: list of recorded flow step numbers relevant to the scenario; use [] if none.
- requirement_ids: use REQ_xxx IDs only if they appear in the requirement, else [].
- Do not invent business rules.

Return ONLY a JSON object with a "scenarios" array containing exactly 5 objects.
No Markdown or explanations.

Schema example (replace placeholders with requirement-specific content):
{{
  "scenarios": [
    {{
      "id": "TS_POSITIVE_001",
      "title": "Verify <specific positive scenario from the requirement>",
      "category": "positive",
      "description": "<one sentence scenario goal>",
      "priority": "High",
      "flow_steps": [1, 2, 3],
      "requirement_ids": []
    }}
  ]
}}
"""


def generate_test_scenarios(
    requirement: str,
    flow_context: str = "",
    llm_service: LLMServiceProtocol | None = None,
) -> list[TestScenario]:
    """Generate high-level test scenarios for all required categories."""

    if not requirement or not requirement.strip():
        raise InvalidRequirementError("Requirement cannot be empty.")

    service = llm_service or LLMService()
    if len(requirement) > service.settings.max_requirement_length:
        raise InvalidRequirementError(
            "Requirement exceeds the maximum length of "
            f"{service.settings.max_requirement_length} characters."
        )

    agent = create_scenario_agent(service)
    prompt = _build_scenario_prompt(requirement, flow_context)
    max_attempts = service.settings.llm_max_retries + 1
    backoff = service.settings.llm_retry_backoff_seconds
    last_error: AgentExecutionError | None = None

    for attempt in range(1, max_attempts + 1):
        start_time = time.perf_counter()
        try:
            response = agent.invoke(prompt)
        except Exception as exc:
            last_error = AgentExecutionError(
                f"Scenario Designer execution failed: {exc}"
            )
            logger.warning(
                "Scenario Designer attempt %d/%d failed: %s",
                attempt,
                max_attempts,
                exc,
            )
        else:
            logger.info(
                "Scenario Designer model generation time: %.2f seconds",
                time.perf_counter() - start_time,
            )
            try:
                scenarios = _parse_scenarios(response)
            except AgentExecutionError as exc:
                last_error = exc
                logger.warning(
                    "Scenario Designer attempt %d/%d returned an invalid "
                    "response: %s",
                    attempt,
                    max_attempts,
                    exc,
                )
            else:
                logger.info(
                    "Generated %d test scenarios across all categories.",
                    len(scenarios),
                )
                return scenarios

        if attempt < max_attempts:
            delay = backoff * (2 ** (attempt - 1))
            if delay > 0:
                time.sleep(delay)

    if last_error is None:
        last_error = AgentExecutionError(
            "Scenario Designer failed to generate test scenarios."
        )
    raise last_error
