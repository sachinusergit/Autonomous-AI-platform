"""Generic test-case designer agent using LangChain and Ollama."""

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
from domain.test_case import TEST_CATEGORIES, TestCase

logger = get_logger(__name__)

ALLOWED_TYPES = frozenset(TEST_CATEGORIES)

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

CATEGORY_DESCRIPTIONS: dict[str, str] = {
    "positive": "valid inputs and expected happy-path behavior",
    "negative": "invalid inputs and rejected operations",
    "boundary": "minimum, maximum, and limit conditions",
    "security": "authentication, authorization, injection, and data exposure risks",
    "edge_case": "unusual, rare, or extreme conditions",
}

CATEGORY_ID_MARKERS: dict[str, str] = {
    "positive": "POSITIVE",
    "negative": "NEGATIVE",
    "boundary": "BOUNDARY",
    "security": "SECURITY",
    "edge_case": "EDGE",
}

MIN_TEST_STEPS = 3


def create_test_case_agent(
    llm_service: LLMServiceProtocol | None = None,
) -> ChatOllama:
    """Create the LangChain model used for test-case generation."""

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
    """Extract JSON data from the model response."""

    if isinstance(response, AIMessage):
        response = response.content

    if not isinstance(response, str):
        return response

    cleaned_response = response.strip()

    cleaned_response = re.sub(
        r"^\s*```(?:json)?\s*",
        "",
        cleaned_response,
        flags=re.IGNORECASE,
    )

    cleaned_response = re.sub(
        r"\s*```\s*$",
        "",
        cleaned_response,
    )

    if not cleaned_response.startswith(("[", "{")):
        start_array = cleaned_response.find("[")
        start_object = cleaned_response.find("{")

        if start_array == -1 and start_object == -1:
            raise ValueError("No JSON data found in model response.")

        if start_array == -1:
            start = start_object
        elif start_object == -1:
            start = start_array
        else:
            start = min(start_array, start_object)

        closing = "]" if cleaned_response[start] == "[" else "}"
        end = cleaned_response.rfind(closing)

        if end == -1 or end < start:
            raise ValueError("No JSON data found in model response.")

        cleaned_response = cleaned_response[start:end + 1]

    return json.loads(cleaned_response)


def _validate_test_case_quality(
    test_cases: list[TestCase],
    required_categories: tuple[str, ...] = TEST_CATEGORIES,
) -> list[TestCase]:
    """Validate generated test-case quality and category coverage."""

    seen_ids: set[str] = set()
    seen_titles: set[str] = set()
    present_categories: set[str] = set()

    for case in test_cases:
        normalized_id = case.id.strip().lower()
        normalized_title = " ".join(
            case.title.strip().lower().split()
        )

        if not normalized_id:
            raise ValueError("Test case ID cannot be empty.")

        if not case.title.strip().startswith("Verify "):
            raise ValueError(
                f"Test case '{case.id}' title must start with 'Verify '."
            )

        if normalized_id in seen_ids:
            raise ValueError(
                f"Duplicate test-case ID found: {case.id}"
            )

        if normalized_title in seen_titles:
            raise ValueError(
                f"Duplicate test-case title found: {case.title}"
            )

        case_type = case.type.strip().lower()

        if case_type not in ALLOWED_TYPES:
            raise ValueError(
                f"Unsupported test type '{case.type}' in {case.id}."
            )

        if len(case.steps) < MIN_TEST_STEPS:
            raise ValueError(
                f"Test case '{case.id}' must contain at least "
                f"{MIN_TEST_STEPS} steps."
            )

        if not case.preconditions:
            raise ValueError(
                f"Test case '{case.id}' must contain preconditions."
            )

        if any(not item.strip() for item in case.preconditions):
            raise ValueError(
                f"Test case '{case.id}' contains an empty precondition."
            )

        if any(not step.strip() for step in case.steps):
            raise ValueError(
                f"Test case '{case.id}' contains an empty step."
            )

        if not case.expected_result.strip():
            raise ValueError(
                f"Test case '{case.id}' must contain an expected result."
            )

        seen_ids.add(normalized_id)
        seen_titles.add(normalized_title)
        present_categories.add(case_type)

    missing_categories = [
        category
        for category in required_categories
        if category not in present_categories
    ]

    if missing_categories:
        raise ValueError(
            "Test cases are missing required categories: "
            + ", ".join(missing_categories)
            + "."
        )

    return test_cases


def _next_unique_case_id(category: str, seen_ids: set[str]) -> str:
    marker = CATEGORY_ID_MARKERS.get(category, "CASE")
    counter = 1
    while True:
        candidate = f"TC_{marker}_{counter:03d}"
        if candidate.lower() not in seen_ids:
            return candidate
        counter += 1


def _sanitize_test_cases(test_cases: list[TestCase]) -> list[TestCase]:
    """Normalize titles and drop or repair duplicate entries in one batch."""

    sanitized: list[TestCase] = []
    seen_ids: set[str] = set()
    seen_titles: set[str] = set()

    for case in test_cases:
        raw_id = case.id.strip()
        if not raw_id:
            raise ValueError("Test case ID cannot be empty.")

        updates: dict[str, str] = {}
        title = " ".join(case.title.strip().split())
        if title.lower().startswith("verify "):
            title = "Verify " + title[7:].strip()
        elif title:
            title = f"Verify {title}"
        else:
            title = f"Verify {raw_id}"

        if title != case.title:
            updates["title"] = title

        normalized_title = " ".join(title.lower().split())
        if normalized_title in seen_titles:
            logger.warning(
                "Dropping duplicate-titled test case '%s': %s",
                raw_id,
                title,
            )
            continue

        normalized_id = raw_id.lower()
        if normalized_id in seen_ids:
            case_type = case.type.strip().lower()
            new_id = _next_unique_case_id(case_type, seen_ids)
            updates["id"] = new_id
            normalized_id = new_id.lower()
            logger.warning(
                "Reassigned duplicate test-case ID '%s' to '%s'.",
                raw_id,
                new_id,
            )

        if updates:
            case = case.model_copy(update=updates)

        seen_ids.add(normalized_id)
        seen_titles.add(normalized_title)
        sanitized.append(case)

    if not sanitized:
        raise ValueError(
            "Response did not contain any unique test cases."
        )

    return sanitized


def _parse_test_cases(
    response: object,
    expected_category: str | None = None,
) -> list[TestCase]:
    """Parse and validate test cases returned by the LLM."""

    try:
        response_data = _extract_json(response)

        if isinstance(response_data, dict):
            unwrapped = None

            for key in ("test_cases", "cases", "items", "results"):
                value = response_data.get(key)
                if isinstance(value, list):
                    unwrapped = value
                    break
                if isinstance(value, dict) and {"id", "title"}.issubset(
                    value.keys()
                ):
                    unwrapped = [value]
                    break

            if unwrapped is None:
                if {"id", "title"}.issubset(response_data.keys()):
                    unwrapped = [response_data]
                else:
                    list_values = [
                        value
                        for value in response_data.values()
                        if isinstance(value, list)
                    ]
                    if len(list_values) == 1:
                        unwrapped = list_values[0]

            response_data = unwrapped

        if not isinstance(response_data, list) or not response_data:
            raise ValueError(
                "Response must contain a non-empty test-case array."
            )

        normalized_data: list[Any] = []
        for item in response_data:
            if isinstance(item, dict):
                item_type = item.get("type")

                if expected_category is not None:
                    item = {**item, "type": expected_category}
                elif isinstance(item_type, str):
                    item = {
                        **item,
                        "type": _normalize_category(item_type),
                    }

            normalized_data.append(item)

        adapter = TypeAdapter(list[TestCase])

        test_cases = adapter.validate_python(normalized_data)
        test_cases = _sanitize_test_cases(test_cases)

        required_categories = (
            (expected_category,)
            if expected_category is not None
            else TEST_CATEGORIES
        )

        return _validate_test_case_quality(
            test_cases,
            required_categories=required_categories,
        )

    except (
        json.JSONDecodeError,
        ValidationError,
        TypeError,
        ValueError,
    ) as exc:
        raise AgentExecutionError(
            f"Test Designer returned an invalid response: {exc}"
        ) from exc


def _build_category_prompt(
    requirements: str,
    category: str,
    cases_count: int,
) -> str:
    """Build a focused prompt requesting one category of test cases."""

    description = CATEGORY_DESCRIPTIONS[category]
    id_prefix = f"TC_{CATEGORY_ID_MARKERS[category]}_"
    case_word = "test case" if cases_count == 1 else "test cases"

    return f"""
You are a senior QA engineer.

REQUIREMENTS:
{requirements}

CATEGORY: {category}
Description: {description}.

TASK:
Generate exactly {cases_count} {category} {case_word}.
Every test case MUST use "type": "{category}".
Use unique IDs starting with "{id_prefix}" (for example {id_prefix}001).
Every title MUST start with "Verify " and must name the specific scenario
and feature from the requirements; never use generic placeholder titles.
Give every test case a DIFFERENT title and a DIFFERENT ID; never repeat a
title or scenario.
Each test case MUST have at least 3 concrete sequential steps, non-empty
preconditions, realistic test_data, and a specific expected_result that
names the actual application behavior.
Keep each case concise: one precondition, exactly 3 short steps, 1-2
test_data fields, and a one-sentence expected_result.
Do not invent business rules; put uncertainty in assumptions.
When requirement IDs are provided, reference them in requirement_ids.
Use only priorities: High, Medium, Low.

Return ONLY a JSON object with a "test_cases" array containing exactly
{cases_count} test case object(s). No Markdown or explanations.

Schema example (replace every <placeholder> with feature-specific content):
{{
  "test_cases": [
    {{
      "id": "{id_prefix}001",
      "title": "Verify <specific {category} scenario from the requirements>",
      "type": "{category}",
      "priority": "High",
      "preconditions": ["<concrete precondition>"],
      "steps": ["<step 1>", "<step 2>", "<step 3>"],
      "test_data": {{"<field>": "<value>"}},
      "expected_result": "<specific observable expected outcome>",
      "requirement_ids": [],
      "assumptions": []
    }}
  ]
}}
"""


def _resolve_cross_category_duplicates(
    test_cases: list[TestCase],
    category: str,
    seen_ids: set[str],
    seen_titles: set[str],
) -> list[TestCase]:
    """Repair duplicate IDs/titles against previously generated categories."""

    resolved: list[TestCase] = []
    existing_ids = set(seen_ids)
    existing_titles = set(seen_titles)

    for case in test_cases:
        updates: dict[str, str] = {}
        normalized_id = case.id.strip().lower()
        normalized_title = " ".join(case.title.strip().lower().split())

        if normalized_id in existing_ids:
            new_id = _next_unique_case_id(category, existing_ids)
            updates["id"] = new_id
            normalized_id = new_id.lower()
            logger.warning(
                "Reassigned duplicate cross-category test-case ID '%s' "
                "to '%s'.",
                case.id,
                new_id,
            )

        if normalized_title in existing_titles:
            category_label = category.replace("_", " ")
            new_title = f"{case.title.strip()} ({category_label})"
            counter = 2
            while (
                " ".join(new_title.strip().lower().split())
                in existing_titles
            ):
                new_title = (
                    f"{case.title.strip()} "
                    f"({category_label} {counter})"
                )
                counter += 1
            updates["title"] = new_title
            normalized_title = " ".join(new_title.strip().lower().split())
            logger.warning(
                "Renamed duplicate cross-category test-case title '%s' "
                "to '%s'.",
                case.title,
                new_title,
            )

        if updates:
            case = case.model_copy(update=updates)

        existing_ids.add(normalized_id)
        existing_titles.add(normalized_title)
        resolved.append(case)

    return resolved


def _generate_category_cases(
    agent: ChatOllama,
    requirements: str,
    category: str,
    cases_count: int,
    llm_service: LLMServiceProtocol,
    seen_ids: set[str],
    seen_titles: set[str],
) -> list[TestCase]:
    """Generate and validate test cases for a single category."""

    prompt = _build_category_prompt(requirements, category, cases_count)
    max_attempts = llm_service.settings.llm_max_retries + 1
    backoff = llm_service.settings.llm_retry_backoff_seconds
    last_error: AgentExecutionError | None = None

    for attempt in range(1, max_attempts + 1):
        start_time = time.perf_counter()

        try:
            response = agent.invoke(prompt)
        except Exception as exc:
            last_error = AgentExecutionError(
                f"Test Designer execution failed for '{category}': {exc}"
            )
            logger.warning(
                "Test Designer '%s' attempt %d/%d failed: %s",
                category,
                attempt,
                max_attempts,
                exc,
            )
        else:
            generation_time = time.perf_counter() - start_time
            logger.info(
                "Test Designer '%s' model generation time: %.2f seconds",
                category,
                generation_time,
            )

            parsing_start = time.perf_counter()

            try:
                test_cases = _parse_test_cases(
                    response,
                    expected_category=category,
                )
                test_cases = _resolve_cross_category_duplicates(
                    test_cases,
                    category,
                    seen_ids,
                    seen_titles,
                )
            except AgentExecutionError as exc:
                last_error = exc
                logger.warning(
                    "Test Designer '%s' attempt %d/%d returned an invalid "
                    "response: %s",
                    category,
                    attempt,
                    max_attempts,
                    exc,
                )
            except ValueError as exc:
                last_error = AgentExecutionError(
                    f"Test Designer returned an invalid response: {exc}"
                )
                logger.warning(
                    "Test Designer '%s' attempt %d/%d returned an invalid "
                    "response: %s",
                    category,
                    attempt,
                    max_attempts,
                    exc,
                )
            else:
                logger.info(
                    "Test Designer '%s' validation time: %.2f seconds",
                    category,
                    time.perf_counter() - parsing_start,
                )

                if len(test_cases) < cases_count:
                    logger.warning(
                        "Test Designer requested %d '%s' test cases but "
                        "generated %d; continuing with generated cases.",
                        cases_count,
                        category,
                        len(test_cases),
                    )

                logger.info(
                    "Generated %d '%s' test case(s).",
                    len(test_cases),
                    category,
                )

                for case in test_cases:
                    seen_ids.add(case.id.strip().lower())
                    seen_titles.add(
                        " ".join(case.title.strip().lower().split())
                    )

                return test_cases

        if attempt < max_attempts:
            delay = backoff * (2 ** (attempt - 1))
            if delay > 0:
                time.sleep(delay)

    if last_error is None:
        last_error = AgentExecutionError(
            f"Test Designer failed to generate '{category}' test cases."
        )

    raise last_error


def generate_test_cases(
    requirements: str,
    llm_service: LLMServiceProtocol | None = None,
) -> list[TestCase]:
    """Generate structured QA test cases across all required categories."""

    if not requirements or not requirements.strip():
        raise InvalidRequirementError(
            "Requirements cannot be empty."
        )

    service = llm_service or LLMService()

    if len(requirements) > service.settings.max_requirement_length:
        raise InvalidRequirementError(
            "Requirements exceed the maximum length of "
            f"{service.settings.max_requirement_length} characters."
        )

    agent = create_test_case_agent(service)
    cases_per_category = service.settings.cases_per_category
    all_cases: list[TestCase] = []
    seen_ids: set[str] = set()
    seen_titles: set[str] = set()

    for category in TEST_CATEGORIES:
        category_cases = _generate_category_cases(
            agent=agent,
            requirements=requirements,
            category=category,
            cases_count=cases_per_category,
            llm_service=service,
            seen_ids=seen_ids,
            seen_titles=seen_titles,
        )
        all_cases.extend(category_cases)

    logger.info(
        "Successfully generated %d test cases across all %d categories.",
        len(all_cases),
        len(TEST_CATEGORIES),
    )

    return all_cases
