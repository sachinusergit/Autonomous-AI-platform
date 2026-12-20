"""Domain models for recorded browser flows and deterministic replay."""

from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator, model_validator


ALLOWED_FLOW_ACTIONS = frozenset(
    {
        "navigate",
        "click",
        "fill",
        "select",
        "check",
        "uncheck",
        "press",
    }
)


def url_state(url: str) -> str:
    """Return the stable page state used for navigation checkpoints."""

    parsed = urlparse(url)
    state = parsed.path or "/"
    if parsed.fragment:
        state += f"#{parsed.fragment}"
    return state


def _validate_http_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        raise ValueError("URL must be an absolute http(s) URL.")
    return url


class FlowStep(BaseModel):
    """One deterministic user action recorded or replayed in a browser."""

    step_id: int = Field(ge=1)
    action: str
    selector: dict[str, Any] | None = None
    value: str | None = None
    option_label: str | None = None
    secret: str | None = None
    key: str | None = None
    page_path: str = ""
    page_url: str = ""
    label: str = ""
    description: str = ""
    wait_ms: int = Field(default=0, ge=0)

    @field_validator("action")
    @classmethod
    def validate_action(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in ALLOWED_FLOW_ACTIONS:
            raise ValueError(
                f"Unsupported flow action '{value}'. Allowed: "
                + ", ".join(sorted(ALLOWED_FLOW_ACTIONS))
            )
        return normalized

    @model_validator(mode="after")
    def validate_action_fields(self) -> "FlowStep":
        if self.action == "navigate":
            if not self.value:
                raise ValueError("navigate step requires a target URL.")
        elif self.action == "press":
            if not self.key:
                raise ValueError("press step requires a key.")
        else:
            if not isinstance(self.selector, dict) or not self.selector:
                raise ValueError(
                    f"{self.action} step requires a selector."
                )
            if self.action in {"fill", "select"} and self.value is None:
                raise ValueError(
                    f"{self.action} step requires a value."
                )
        return self

    def describe(self) -> str:
        if self.description:
            return self.description

        target = self.label or ""
        if not target and self.selector:
            target = self.selector.get("name") or self.selector.get(
                "value"
            ) or self.selector.get("css") or ""

        if self.action == "navigate":
            return f"Navigate to {url_state(self.value or '')}"
        if self.action == "press":
            return f"Press {self.key}"
        if self.action == "fill":
            if self.secret:
                return f"Fill '{target}' with <{self.secret}>"
            return f"Fill '{target}' with '{self.value}'"
        if self.action == "select":
            return f"Select '{self.value}' in '{target}'"
        return f"{self.action.capitalize()} '{target}'"


class WebFlow(BaseModel):
    """Named, replayable browser flow recorded from a headed session."""

    version: int = 1
    name: str
    start_url: str
    steps: list[FlowStep] = Field(default_factory=list)
    recorded_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    final_url: str | None = None
    final_path: str = ""
    final_title: str | None = None
    viewport: dict[str, int] = Field(
        default_factory=lambda: {"width": 1440, "height": 900}
    )

    @field_validator("start_url")
    @classmethod
    def validate_start_url(cls, value: str) -> str:
        return _validate_http_url(value)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Flow name cannot be empty.")
        return stripped


class ReplayStepResult(BaseModel):
    step_id: int
    action: str
    status: str
    duration_ms: int = 0
    page_url: str | None = None
    error: str | None = None
    screenshot: str | None = None


class ReplayResult(BaseModel):
    flow_name: str
    success: bool
    started_at: datetime
    completed_at: datetime
    duration_ms: int
    steps: list[ReplayStepResult] = Field(default_factory=list)
    final_url: str | None = None
    final_title: str | None = None
    error: str | None = None
    screenshot: str | None = None
