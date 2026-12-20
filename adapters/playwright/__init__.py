"""Playwright browser automation adapters."""

from adapters.playwright.recorder import (
    FlowRecorder,
    record_flow,
)
from adapters.playwright.replayer import (
    build_locator,
    replay_flow,
    resolve_flow_secrets,
)

__all__ = [
    "FlowRecorder",
    "build_locator",
    "record_flow",
    "replay_flow",
    "resolve_flow_secrets",
]
