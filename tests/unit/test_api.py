from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_app_settings, get_pipeline_service
from app.core.config import Settings
from app.core.exceptions import AgentExecutionError, InvalidRequirementError
from domain.run import RunStatus
from domain.test_case import TEST_CATEGORIES, GroupedTestCases
from tests.helpers import (
    make_analysis,
    make_grouped_suite,
    make_run_record,
)


class FakePipeline:
    def __init__(
        self,
        *,
        analysis=None,
        record=None,
        analyze_error=None,
        run_error=None,
    ):
        self.analysis = analysis if analysis is not None else make_analysis()
        self.record = record
        self.analyze_error = analyze_error
        self.run_error = run_error
        self.analyzed_requirements: list[str] = []
        self.run_requests: list[tuple[str, str]] = []

    def analyze(self, requirement):
        self.analyzed_requirements.append(requirement)
        if self.analyze_error is not None:
            raise self.analyze_error
        return self.analysis

    def run(self, requirement, feature="feature"):
        self.run_requests.append((requirement, feature))
        if self.run_error is not None:
            raise self.run_error
        return self.record

    def get_run(self, run_id):
        if self.record is not None and self.record.run_id == run_id:
            return self.record
        return None

    def list_runs(self, limit=20, offset=0):
        return [self.record] if self.record is not None else []

    def count_runs(self):
        return 1 if self.record is not None else 0


@pytest.fixture
def settings(tmp_path):
    return Settings(
        output_dir=tmp_path,
        llm_max_retries=0,
        llm_retry_backoff_seconds=0.0,
    )


@pytest.fixture
def app(settings):
    from app.api.main import create_app

    application = create_app()
    application.dependency_overrides[get_app_settings] = lambda: settings
    yield application
    application.dependency_overrides.clear()


@pytest.fixture
def client(app):
    return TestClient(app)


@pytest.fixture
def record():
    return make_run_record()


def install_pipeline(app, pipeline):
    app.dependency_overrides[get_pipeline_service] = lambda: pipeline


def test_health_endpoint(client, settings):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "autonomous-qa-ai",
        "version": "0.2.0",
        "model_name": settings.model_name,
    }


def test_analyze_requirement_endpoint(app, client):
    pipeline = FakePipeline()
    install_pipeline(app, pipeline)

    response = client.post(
        "/requirements/analyze",
        json={
            "requirement": "  Users can log in with email.  ",
            "feature": "login",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["feature"] == "login"
    assert body["analysis"]["summary"] == make_analysis().summary
    assert pipeline.analyzed_requirements == [
        "Users can log in with email."
    ]


@pytest.mark.parametrize(
    "payload",
    [
        {"requirement": "", "feature": "login"},
        {"requirement": "   ", "feature": "login"},
        {"feature": "login"},
        {"requirement": "Valid requirement", "feature": "   "},
        {"requirement": "x" * 50001, "feature": "login"},
    ],
)
def test_analyze_endpoint_rejects_invalid_payloads(
    app,
    client,
    payload,
):
    install_pipeline(app, FakePipeline())

    response = client.post("/requirements/analyze", json=payload)

    assert response.status_code == 422


def test_analyze_endpoint_maps_agent_errors(app, client):
    install_pipeline(
        app,
        FakePipeline(
            analyze_error=AgentExecutionError("Ollama is unreachable")
        ),
    )

    response = client.post(
        "/requirements/analyze",
        json={"requirement": "Users can log in.", "feature": "login"},
    )

    assert response.status_code == 502
    assert response.json() == {"detail": "Ollama is unreachable"}


def test_analyze_endpoint_maps_invalid_requirement_errors(app, client):
    install_pipeline(
        app,
        FakePipeline(
            analyze_error=InvalidRequirementError("Requirement is too long")
        ),
    )

    response = client.post(
        "/requirements/analyze",
        json={"requirement": "Users can log in.", "feature": "login"},
    )

    assert response.status_code == 422
    assert response.json() == {"detail": "Requirement is too long"}


def test_generate_test_cases_endpoint(app, client, record):
    pipeline = FakePipeline(record=record)
    install_pipeline(app, pipeline)

    response = client.post(
        "/test-cases/generate",
        json={
            "requirement": "  Users can log in.  ",
            "feature": "login",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["run_id"] == "run-123"
    assert body["feature"] == "login"
    assert body["status"] == "completed"
    assert body["model_name"] == "qwen2.5-coder:3b"
    assert body["counts"] == {
        "positive": 1,
        "negative": 1,
        "boundary": 1,
        "security": 1,
        "edge_case": 1,
        "total": 5,
    }
    assert set(body["categories"]) == set(TEST_CATEGORIES)
    assert body["categories"]["security"][0]["type"] == "security"
    assert pipeline.run_requests == [("Users can log in.", "login")]


def test_generate_test_cases_endpoint_returns_502_for_failed_run(
    app,
    client,
):
    failed_record = make_run_record(
        status=RunStatus.FAILED,
        analysis=None,
        grouped=GroupedTestCases(),
        errors=["Test case design failed: invalid response"],
    )
    install_pipeline(app, FakePipeline(record=failed_record))

    response = client.post(
        "/test-cases/generate",
        json={"requirement": "Users can log in.", "feature": "login"},
    )

    assert response.status_code == 502
    detail = response.json()["detail"]
    assert detail["message"] == "Test case generation failed."
    assert detail["run_id"] == "run-123"
    assert detail["errors"] == [
        "Test case design failed: invalid response"
    ]


def test_generate_test_cases_endpoint_validates_payload(app, client):
    install_pipeline(app, FakePipeline(record=make_run_record()))

    response = client.post(
        "/test-cases/generate",
        json={"requirement": "   ", "feature": "login"},
    )

    assert response.status_code == 422


def test_get_run_endpoint(app, client, record):
    install_pipeline(app, FakePipeline(record=record))

    response = client.get("/runs/run-123")

    assert response.status_code == 200
    body = response.json()
    assert body["run_id"] == "run-123"
    assert body["status"] == "completed"
    assert body["test_cases"]["positive"][0]["id"] == "TC_FEATURE_001"


def test_get_run_endpoint_returns_404_for_unknown_run(app, client):
    install_pipeline(app, FakePipeline(record=None))

    response = client.get("/runs/missing")

    assert response.status_code == 404
    assert response.json() == {"detail": "Run 'missing' was not found."}


def test_list_runs_endpoint(app, client, record):
    install_pipeline(app, FakePipeline(record=record))

    response = client.get("/runs", params={"limit": 10, "offset": 0})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["limit"] == 10
    assert body["offset"] == 0
    assert [run["run_id"] for run in body["runs"]] == ["run-123"]


@pytest.mark.parametrize(
    "params",
    [{"limit": 0}, {"limit": 101}, {"offset": -1}],
)
def test_list_runs_endpoint_validates_pagination(
    app,
    client,
    params,
):
    install_pipeline(app, FakePipeline(record=make_run_record()))

    response = client.get("/runs", params=params)

    assert response.status_code == 422


def test_run_results_endpoint_includes_grouped_categories_and_traceability(
    app,
    client,
    record,
):
    install_pipeline(app, FakePipeline(record=record))

    response = client.get("/runs/run-123/results")

    assert response.status_code == 200
    body = response.json()
    assert body["run_id"] == "run-123"
    assert body["counts"]["total"] == 5
    assert set(body["categories"]) == set(TEST_CATEGORIES)
    assert len(body["categories"]["edge_case"]) == 1
    assert body["traceability"]["coverage_percentage"] == 100.0
    assert body["traceability"]["requirements"]["REQ_001"][
        "test_case_ids"
    ] == [
        "TC_FEATURE_001",
        "TC_FEATURE_002",
        "TC_FEATURE_003",
        "TC_FEATURE_004",
        "TC_FEATURE_005",
    ]


def test_run_results_endpoint_returns_404_for_unknown_run(app, client):
    install_pipeline(app, FakePipeline(record=None))

    response = client.get("/runs/missing/results")

    assert response.status_code == 404


def test_report_endpoint(app, client, record):
    install_pipeline(app, FakePipeline(record=record))

    response = client.get("/reports/run-123")

    assert response.status_code == 200
    body = response.json()
    assert body["run_id"] == "run-123"
    assert body["feature"] == "login"
    assert body["status"] == "completed"
    assert body["report"] == record.report


def test_report_endpoint_returns_404_when_report_missing(app, client):
    record = make_run_record(report=None)
    install_pipeline(app, FakePipeline(record=record))

    response = client.get("/reports/run-123")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Report for run 'run-123' is not available."
    }


def test_api_key_is_enforced_when_configured(app, client, tmp_path):
    secured_settings = Settings(
        output_dir=tmp_path,
        api_key="top-secret",
    )
    app.dependency_overrides[get_app_settings] = lambda: secured_settings
    install_pipeline(app, FakePipeline())

    missing_key = client.post(
        "/requirements/analyze",
        json={"requirement": "Users can log in.", "feature": "login"},
    )
    wrong_key = client.post(
        "/requirements/analyze",
        headers={"X-API-Key": "wrong"},
        json={"requirement": "Users can log in.", "feature": "login"},
    )
    valid_key = client.post(
        "/requirements/analyze",
        headers={"X-API-Key": "top-secret"},
        json={"requirement": "Users can log in.", "feature": "login"},
    )
    health = client.get("/health")
    protected_list = client.get("/runs")

    assert missing_key.status_code == 401
    assert wrong_key.status_code == 401
    assert valid_key.status_code == 200
    assert health.status_code == 200
    assert protected_list.status_code == 401


def test_api_key_not_required_when_unset(app, client):
    install_pipeline(app, FakePipeline())

    response = client.post(
        "/requirements/analyze",
        json={"requirement": "Users can log in.", "feature": "login"},
    )

    assert response.status_code == 200


def test_openapi_schema_exposes_routes(app):
    schema = app.openapi()
    paths = schema["paths"]
    assert "/health" in paths
    assert "/requirements/analyze" in paths
    assert "/test-cases/generate" in paths
    assert "/runs" in paths
    assert "/runs/{run_id}" in paths
    assert "/runs/{run_id}/results" in paths
    assert "/reports/{run_id}" in paths
