"""Shared FastAPI dependencies."""

import hmac

from fastapi import Depends, Header, HTTPException

from app.core.config import Settings, get_settings
from app.services.qa_service import QAPipelineService


def get_app_settings() -> Settings:
    """Resolve application settings for a request."""

    return get_settings()


def get_pipeline_service(
    settings: Settings = Depends(get_app_settings),
) -> QAPipelineService:
    """Create a pipeline service for a request."""

    return QAPipelineService(settings=settings)


def verify_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    settings: Settings = Depends(get_app_settings),
) -> None:
    """Enforce API-key authentication when QA_API_KEY is configured."""

    expected_key = settings.api_key

    if expected_key is None:
        return

    if x_api_key is None or not hmac.compare_digest(
        x_api_key,
        expected_key,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key.",
            headers={"WWW-Authenticate": "ApiKey"},
        )
