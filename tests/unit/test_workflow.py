from app.core.config import Settings
from app.core.exceptions import AgentExecutionError
from app.workflows import qa_graph
from app.workflows.qa_graph import build_designer_input, build_qa_graph
from tests.helpers import make_analysis, make_test_cases


def test_qa_graph_builds():
    compiled_graph = build_qa_graph()
    assert compiled_graph is not None


def test_build_designer_input_includes_analysis_and_requirement_ids():
    analysis = make_analysis(
        functional_requirements=[
            "Allow login with email and password.",
            "Lock the account after 5 failed attempts.",
        ]
    )

    designer_input = build_designer_input(
        "Users log in with email and password.",
        analysis,
    )

    assert "REQ_001: Allow login with email and password." in designer_input
    assert "REQ_002: Lock the account after 5 failed attempts." in designer_input
    assert "edge_case" in designer_input
    assert "Users log in with email and password." in designer_input


def test_qa_graph_executes_full_pipeline(monkeypatch, tmp_path):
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

    graph = build_qa_graph(settings=Settings(output_dir=tmp_path))
    final_state = graph.invoke(
        {
            "run_id": "run-1",
            "feature": "login",
            "requirement": "Users can log in.",
            "errors": [],
        }
    )

    assert final_state["requirement_analysis"].summary
    assert final_state["grouped_test_cases"].counts() == {
        "positive": 1,
        "negative": 1,
        "boundary": 1,
        "security": 1,
        "edge_case": 1,
        "total": 5,
    }
    assert len(final_state["test_cases"]) == 5
    assert final_state["errors"] == []

    report = final_state["final_report"]
    assert "# QA Test Case Report: login" in report
    assert "### Positive (1)" in report
    assert "### Edge Cases (1)" in report
    assert "## Traceability Matrix" in report

    coverage_report = final_state["coverage_report"]
    assert coverage_report["categories"]["total"] == 5
    assert coverage_report["traceability"]["coverage_percentage"] == 100.0


def test_qa_graph_skips_design_when_analysis_fails(monkeypatch, tmp_path):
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

    graph = build_qa_graph(settings=Settings(output_dir=tmp_path))
    final_state = graph.invoke(
        {
            "run_id": "run-2",
            "feature": "login",
            "requirement": "Users can log in.",
            "errors": [],
        }
    )

    assert design_calls == []
    assert final_state.get("requirement_analysis") is None
    assert final_state.get("grouped_test_cases") is None
    assert any(
        "Requirement analysis failed: model offline" in error
        for error in final_state["errors"]
    )
    assert "## Errors" in final_state["final_report"]
    assert final_state["coverage_report"]["categories"]["total"] == 0


def test_qa_graph_captures_design_failure(monkeypatch, tmp_path):
    def failing_design(requirements, llm_service=None):
        raise AgentExecutionError("invalid test designer response")

    monkeypatch.setattr(
        qa_graph,
        "analyze_requirement",
        lambda requirement, llm_service=None: make_analysis(),
    )
    monkeypatch.setattr(
        qa_graph,
        "generate_test_cases",
        failing_design,
    )

    graph = build_qa_graph(settings=Settings(output_dir=tmp_path))
    final_state = graph.invoke(
        {
            "run_id": "run-3",
            "feature": "login",
            "requirement": "Users can log in.",
            "errors": [],
        }
    )

    assert final_state.get("requirement_analysis") is not None
    assert final_state.get("grouped_test_cases") is None
    assert any(
        "Test case design failed: invalid test designer response" in error
        for error in final_state["errors"]
    )
    assert "## Errors" in final_state["final_report"]
    assert final_state["coverage_report"]["traceability"][
        "coverage_percentage"
    ] == 0.0
