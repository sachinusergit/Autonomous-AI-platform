"""Deterministic Playwright flow replayer with step verification."""

from __future__ import annotations

from datetime import datetime, timezone
import getpass
import os
from pathlib import Path
import re
import time
from typing import Any, Callable

from playwright.sync_api import Page, Response, sync_playwright

from app.core.logging import get_logger
from domain.web_flow import (
    FlowStep,
    ReplayResult,
    ReplayStepResult,
    WebFlow,
    url_state,
)

logger = get_logger(__name__)

SECRET_ENV_NAMES: dict[str, str] = {
    "password": "QA_WEB_PASSWORD",
    "otp": "QA_WEB_OTP",
    "secret": "QA_WEB_SECRET",
}

StepResultCallback = Callable[[ReplayStepResult], None]


class _MainFrameNavigationTracker:
    """Count main-frame navigations, including client-triggered reloads."""

    def __init__(self, page: Page) -> None:
        self.count = 0
        self._page = page
        page.on("framenavigated", self._handle_navigation)

    def _handle_navigation(self, frame: Any) -> None:
        if frame == self._page.main_frame:
            self.count += 1


def _wait_for_startup_readiness(
    page: Page,
    response: Response | None,
    navigations: _MainFrameNavigationTracker,
    timeout_ms: int,
) -> None:
    """Wait for the real document when the first response is HTTP 202."""

    if response is not None and response.status == 202:
        deadline = time.monotonic() + (timeout_ms / 1000)
        while navigations.count < 2 and time.monotonic() < deadline:
            page.wait_for_timeout(100)
        if navigations.count >= 2:
            logger.info(
                "Initial response was HTTP 202; waited for the follow-up "
                "navigation before replaying steps."
            )
        else:
            logger.warning(
                "Initial response was HTTP 202, but no follow-up navigation "
                "arrived within %d ms.",
                timeout_ms,
            )

    try:
        page.wait_for_load_state("load", timeout=timeout_ms)
    except Exception:
        pass
    try:
        page.wait_for_load_state(
            "networkidle",
            timeout=min(timeout_ms, 4_000),
        )
    except Exception:
        pass
    page.wait_for_timeout(1_000)


def resolve_flow_secrets(
    flow: WebFlow,
    overrides: dict[str, str] | None = None,
    *,
    prompt_missing: bool = True,
) -> dict[str, str]:
    """Resolve secret field values without storing them in the flow file."""

    required = sorted(
        {step.secret for step in flow.steps if step.secret}
    )
    values: dict[str, str] = {}

    for kind in required:
        provided = (overrides or {}).get(kind)
        if provided is not None and str(provided) != "":
            values[kind] = str(provided)
            continue

        env_name = SECRET_ENV_NAMES.get(kind, f"QA_WEB_{kind.upper()}")
        env_value = os.getenv(env_name)
        if env_value:
            values[kind] = env_value
            continue

        if not prompt_missing:
            raise ValueError(
                f"Missing secret '{kind}' for flow '{flow.name}'. "
                f"Set {env_name} or provide the secret value."
            )

        entered = getpass.getpass(
            f"Enter {kind} for flow '{flow.name}' ({env_name}): "
        )
        if not entered:
            raise ValueError(
                f"Missing required secret '{kind}' for flow '{flow.name}'."
            )
        values[kind] = entered

    return values


def build_locator(page: Page, selector: dict[str, Any]):
    """Build a strict Playwright locator from a recorded selector spec."""

    kind = str(selector.get("kind") or "").strip().lower()

    if kind == "testid":
        return page.get_by_test_id(str(selector["value"]))
    if kind == "css":
        return page.locator(str(selector["value"]))
    if kind == "label":
        return page.get_by_label(str(selector["value"]), exact=True)
    if kind == "role":
        return page.get_by_role(
            str(selector["role"]),
            name=selector.get("name"),
            exact=True if selector.get("name") else False,
        )
    if kind == "placeholder":
        return page.get_by_placeholder(
            str(selector["value"]),
            exact=True,
        )
    if kind == "text":
        return page.get_by_text(str(selector["value"]), exact=True)

    raise ValueError(f"Unsupported selector kind '{kind}'.")


def _wait_for_page_state(
    page: Page,
    expected_path: str,
    timeout_ms: int,
) -> None:
    if not expected_path:
        return

    deadline = time.monotonic() + (timeout_ms / 1000)
    while time.monotonic() < deadline:
        try:
            current = url_state(page.url)
        except Exception:
            current = ""
        if current == expected_path:
            return
        page.wait_for_timeout(100)

    raise RuntimeError(
        f"Expected page path '{expected_path}', but current page path is "
        f"'{url_state(page.url)}'."
    )


def _capture_screenshot(
    page: Page,
    screenshot_dir: Path | None,
    flow_name: str,
    step_id: int | None = None,
) -> str | None:
    if screenshot_dir is None:
        return None

    try:
        screenshot_dir.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(
            r"[^a-z0-9]+",
            "_",
            flow_name.strip().lower(),
        ).strip("_") or "flow"
        timestamp = datetime.now(timezone.utc).strftime(
            "%Y%m%d_%H%M%S"
        )
        label = f"step{step_id}" if step_id is not None else "final"
        target = (
            screenshot_dir
            / f"{safe_name}_{label}_{timestamp}.png"
        )
        try:
            page.screenshot(path=str(target), full_page=True)
        except Exception:
            page.screenshot(path=str(target))
        return str(target)
    except Exception as exc:
        logger.warning("Failed to capture failure screenshot: %s", exc)
        return None


def _perform_step(
    page: Page,
    step: FlowStep,
    secrets: dict[str, str],
    timeout_ms: int,
) -> None:
    if step.action == "navigate":
        page.goto(
            step.value or "",
            wait_until="domcontentloaded",
            timeout=timeout_ms,
        )
        return

    if step.action == "press" and not step.selector:
        page.keyboard.press(step.key or "Enter")
        return

    if not step.selector:
        raise RuntimeError(
            f"Step {step.step_id} ({step.action}) has no selector."
        )

    locator = build_locator(page, step.selector)
    locator.wait_for(state="visible", timeout=timeout_ms)

    if step.action == "click":
        locator.click(timeout=timeout_ms)
    elif step.action == "fill":
        if step.secret:
            value = secrets.get(step.secret)
            if value is None:
                raise ValueError(
                    f"Missing secret value for '{step.secret}'."
                )
        else:
            value = step.value or ""
        locator.fill(value, timeout=timeout_ms)
    elif step.action == "select":
        try:
            locator.select_option(
                value=step.value or "",
                timeout=timeout_ms,
            )
        except Exception:
            if not step.option_label:
                raise
            locator.select_option(
                label=step.option_label,
                timeout=timeout_ms,
            )
    elif step.action == "check":
        locator.check(timeout=timeout_ms)
    elif step.action == "uncheck":
        locator.uncheck(timeout=timeout_ms)
    elif step.action == "press":
        locator.press(step.key or "Enter", timeout=timeout_ms)
    else:
        raise ValueError(f"Unsupported action '{step.action}'.")


def replay_flow(
    flow: WebFlow,
    *,
    headless: bool = False,
    timeout_ms: int = 15_000,
    secret_overrides: dict[str, str] | None = None,
    screenshot_dir: Path | None = None,
    prompt_secrets: bool = True,
    start_url: str | None = None,
    on_step: StepResultCallback | None = None,
) -> ReplayResult:
    """Replay a recorded flow exactly, stopping on the first mismatch."""

    secrets = resolve_flow_secrets(
        flow,
        secret_overrides,
        prompt_missing=prompt_secrets,
    )

    started_at = datetime.now(timezone.utc)
    perf_start = time.perf_counter()
    step_results: list[ReplayStepResult] = []
    overall_error: str | None = None
    failure_screenshot: str | None = None
    final_url: str | None = None
    final_title: str | None = None

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=headless)
        context = browser.new_context(
            viewport=flow.viewport or {"width": 1440, "height": 900},
        )
        page = context.new_page()
        page.set_default_timeout(timeout_ms)
        page.set_default_navigation_timeout(timeout_ms)

        try:
            navigations = _MainFrameNavigationTracker(page)
            response = page.goto(
                start_url or flow.start_url,
                wait_until="domcontentloaded",
                timeout=timeout_ms,
            )
            _wait_for_startup_readiness(
                page,
                response,
                navigations,
                timeout_ms,
            )

            for step in flow.steps:
                step_start = time.perf_counter()
                step_error: str | None = None
                step_screenshot: str | None = None

                try:
                    if step.action != "navigate" and step.page_path:
                        _wait_for_page_state(
                            page,
                            step.page_path,
                            timeout_ms,
                        )
                    _perform_step(page, step, secrets, timeout_ms)
                    if step.wait_ms > 0:
                        page.wait_for_timeout(step.wait_ms)
                except Exception as exc:
                    step_error = str(exc)
                    step_screenshot = _capture_screenshot(
                        page,
                        screenshot_dir,
                        flow.name,
                        step.step_id,
                    )
                    logger.warning(
                        "Replay step %d (%s) failed: %s",
                        step.step_id,
                        step.description or step.action,
                        exc,
                    )
                else:
                    logger.info(
                        "Replay step %d passed: %s",
                        step.step_id,
                        step.description or step.action,
                    )

                try:
                    current_url = page.url
                except Exception:
                    current_url = None

                step_result = ReplayStepResult(
                    step_id=step.step_id,
                    action=step.action,
                    status="failed" if step_error else "passed",
                    duration_ms=int(
                        (time.perf_counter() - step_start) * 1000
                    ),
                    page_url=current_url,
                    error=step_error,
                    screenshot=step_screenshot,
                )
                step_results.append(step_result)
                if on_step is not None:
                    on_step(step_result)

                if step_error:
                    overall_error = (
                        f"Step {step.step_id} ({step.action}) failed: "
                        f"{step_error}"
                    )
                    failure_screenshot = step_screenshot
                    break

            if overall_error is None and flow.final_path:
                try:
                    _wait_for_page_state(
                        page,
                        flow.final_path,
                        timeout_ms,
                    )
                except Exception as exc:
                    overall_error = (
                        "Final page state mismatch: " + str(exc)
                    )
                    failure_screenshot = _capture_screenshot(
                        page,
                        screenshot_dir,
                        flow.name,
                    )
                    logger.warning("%s", overall_error)

            if overall_error is None or not page.is_closed():
                try:
                    final_url = page.url
                    final_title = page.title()
                except Exception:
                    pass
        finally:
            try:
                browser.close()
            except Exception:
                pass

    completed_at = datetime.now(timezone.utc)
    return ReplayResult(
        flow_name=flow.name,
        success=overall_error is None,
        started_at=started_at,
        completed_at=completed_at,
        duration_ms=int((time.perf_counter() - perf_start) * 1000),
        steps=step_results,
        final_url=final_url or flow.final_url,
        final_title=final_title,
        error=overall_error,
        screenshot=failure_screenshot,
    )
