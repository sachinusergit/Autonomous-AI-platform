import json

import pytest

from adapters.sqlite import SQLiteRunRepository
from app.core.config import Settings
from app.core.exceptions import AgentExecutionError, InvalidRequirementError
from app.services.qa_service import QAPipelineService, feature_slug
from app.workflows import qa_graph
from domain.run import RunStatus
from domain.test_case import TEST_CATEGORIES, GroupedTestCases
from tests.helpers import (
    StubLLMService,
    make_analysis,
    make_run_record,
    make_test_cases,
)


def make_settings(tmp_path, **overrides) -> Settings:
    return Settings(
        output_dir=tmp_path,
        llm_max_retries=0,
        llm_retry_backoff_seconds=0.0,
        **overrides,
    )


def patch_success(monkeypatch):
    monkeypatch.setattr(
        qa_graph,
        "analyze_requirement",
        lambda requirement, llm_service=None: make_analysis(),
    )
    monkeypatch.setattr(
        qa_graph,
        "generate_test_cases",
        lambda requirements, llm_service=None: make_test_cases(),
    )


def make_service(settings: Settings) -> QAPipelineService:
    return QAPipelineService(settings=settings, llm_service=StubLLMService())


def test_successful_run_persists_record_and_grouped_artifacts(
    monkeypatch,
    tmp_path,
):
    patch_success(monkeypatch)
    settings = make_settings(tmp_path)
    service = make_service(settings)

    record = service.run("Users can log in.", "User Login!")

    assert record.status == RunStatus.COMPLETED
    assert record.feature == "User Login!"
    assert record.errors == []
    assert record.test_cases.counts() == {
        "positive": 1,
        "negative": 1,
        "boundary": 1,
        "security": 1,
        "edge_case": 1,
        "total": 5,
    }
    assert record.requirement_analysis is not None

    cases_file = (
        tmp_path / "generated_test_cases" / "user_login_test_cases.json"
    )
    assert cases_file.exists()
    payload = json.loads(cases_file.read_text(encoding="utf-8"))
    assert payload["run_id"] == record.run_id
    assert payload["feature"] == "User Login!"
    assert payload["status"] == "completed"
    assert payload["counts"]["total"] == 5
    assert set(payload["categories"]) == set(TEST_CATEGORIES)
    for category in TEST_CATEGORIES:
        assert len(payload["categories"][category]) == 1
        assert payload["categories"][category][0]["type"] == category

    report_file = tmp_path / "reports" / "user_login_report.md"
    assert report_file.exists()
    report_text = report_file.read_text(encoding="utf-8")
    assert "# QA Test Case Report: User Login!" in report_text
    assert "### Positive (1)" in report_text
    assert "### Edge Cases (1)" in report_text

    run_file = tmp_path / "runs" / record.run_id / "result.json"
    assert run_file.exists()
    assert (tmp_path / "runs" / record.run_id / "test_cases.json").exists()
    assert (tmp_path / "runs" / record.run_id / "report.md").exists()

    stored = service.get_run(record.run_id)
    assert stored is not None
    assert stored.run_id == record.run_id
    assert stored.status == RunStatus.COMPLETED
    assert service.count_runs() == 1
    assert [item.run_id for item in service.list_runs()] == [record.run_id]

    reopened = SQLiteRunRepository(settings.database_path)
    assert reopened.get(record.run_id) is not None


def test_failed_analysis_persists_failed_run(monkeypatch, tmp_path):
    design_calls: list[str] = []

    def failing_analysis(requirement, llm_service=None):
        raise AgentExecutionError("model offline")

    def tracking_design(requirements, llm_service=None):
        design_calls.append(requirements)
        return make_test_cases()

    monkeypatch.setattr(
        qa_graph,
        "analyze_requirement",
        failing_analysis,
    )
    monkeypatch.setattr(
        qa_graph,
        "generate_test_cases",
        tracking_design,
    )

    settings = make_settings(tmp_path)
    service = make_service(settings)

    record = service.run("Users can log in.", "login")

    assert record.status == RunStatus.FAILED
    assert record.requirement_analysis is None
    assert record.test_cases.total == 0
    assert design_calls == []
    assert any("model offline" in error for error in record.errors)
    assert record.report is not None and "## Errors" in record.report

    stored = service.get_run(record.run_id)
    assert stored is not None
    assert stored.status == RunStatus.FAILED

    payload = json.loads(
        (
            tmp_path
            / "generated_test_cases"
            / "login_test_cases.json"
        ).read_text(encoding="utf-8")
    )
    assert payload["status"] == "failed"
    assert payload["counts"]["total"] == 0
    assert all(
        payload["categories"][category] == []
        for category in TEST_CATEGORIES
    )


def test_workflow_crash_is_captured_as_failed_run(tmp_path):
    settings = make_settings(tmp_path)
    service = make_service(settings)

    class BrokenGraph:
        def invoke(self, state):
            raise RuntimeError("boom")

    service._graph = BrokenGraph()

    record = service.run("Users can log in.", "login")

    assert record.status == RunStatus.FAILED
    assert record.errors == ["Workflow execution failed: boom"]
    assert record.test_cases == GroupedTestCases()
    assert record.requirement_analysis is None
    assert record.report is not None and "Workflow execution failed: boom" in record.report
    assert service.get_run(record.run_id) is not None


def test_run_rejects_empty_and_oversized_requirements(tmp_path):
    settings = make_settings(tmp_path, max_requirement_length=20)
    service = make_service(settings)

    with pytest.raises(InvalidRequirementError):
        service.run("   ", "login")

    with pytest.raises(InvalidRequirementError, match="maximum length"):
        service.run("x" * 21, "login")


def test_run_defaults_feature_name(monkeypatch, tmp_path):
    patch_success(monkeypatch)
    settings = make_settings(tmp_path)
    service = make_service(settings)

    record = service.run("Users can log in.")

    assert record.feature == "feature"
    assert (
        tmp_path / "generated_test_cases" / "feature_test_cases.json"
    ).exists()


@pytest.mark.parametrize(
    "raw_feature, expected_slug",
    [
        ("User Login!", "user_login"),
        ("Search Bar / Filters", "search_bar_filters"),
        ("   ", "feature"),
        ("forgot-password", "forgot_password"),
    ],
)
def test_feature_slug(raw_feature, expected_slug):
    assert feature_slug(raw_feature) == expected_slug


def test_service_uses_repository_and_storage_instances(tmp_path):
    repository = SQLiteRunRepository(tmp_path / "custom.db")
    settings = make_settings(tmp_path / "artifacts")
    service = QAPipelineService(
        settings=settings,
        llm_service=StubLLMService(),
        repository=repository,
    )

    record = make_run_record()
    repository.save(record)
    assert service.get_run("run-123") is not None
    assert service.count_runs() == 1
    assert service.list_runs(limit=5)[0].run_id == "run-123"
