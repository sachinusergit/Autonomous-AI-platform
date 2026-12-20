"""FastAPI application factory for the Autonomous QA AI service."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import __version__
from app.api.routes.qa import router as qa_router
from app.core.exceptions import (
    AgentExecutionError,
    InvalidRequirementError,
    NotFoundError,
    StorageError,
)
from app.core.logging import configure_logging, get_logger

logger = get_logger(__name__)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""

    configure_logging()

    application = FastAPI(
        title="Autonomous QA AI API",
        version=__version__,
        description=(
            "Local QA agent service for requirement analysis, grouped "
            "test-case generation, run history, and reports."
        ),
    )

    @application.exception_handler(InvalidRequirementError)
    async def invalid_requirement_handler(
        request: Request,
        exc: InvalidRequirementError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"detail": str(exc)},
        )

    @application.exception_handler(AgentExecutionError)
    async def agent_execution_handler(
        request: Request,
        exc: AgentExecutionError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=502,
            content={"detail": str(exc)},
        )

    @application.exception_handler(NotFoundError)
    async def not_found_handler(
        request: Request,
        exc: NotFoundError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={"detail": str(exc)},
        )

    @application.exception_handler(StorageError)
    async def storage_handler(
        request: Request,
        exc: StorageError,
    ) -> JSONResponse:
        logger.error("Artifact storage failure: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Artifact storage error."},
        )

    application.include_router(qa_router)
    return application


app = create_app()
