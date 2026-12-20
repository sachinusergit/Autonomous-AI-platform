# Autonomous QA AI - Complete Architecture

As of v0.2.0 the project is a local, Python-based QA agent platform with a LangGraph pipeline, FastAPI service, SQLite run history, local artifact storage, grouped five-category test-case generation (positive, negative, boundary, security, edge cases), Markdown reporting, deterministic Playwright browser flow recording/replay, and flow-grounded Jira requirement test-scenario design.

## 1. Architecture Overview

```mermaid
flowchart TB
    User[QA Engineer / CLI]
    Main[main.py]
    Test[Test Scripts]

    subgraph QAApp["QA AI Application"]
        Entry[CLI Entry Point]
        Agents[Agent Layer]
        Models[Model Configuration]
        Workflows[Workflow Engine]
        Schemas[Pydantic Data Models]
    end

    subgraph AI["Local AI Runtime"]
        Ollama[Ollama Server]
        Qwen[Qwen 2.5 Coder 3B]
    end

    subgraph Frameworks["AI Frameworks"]
        LangChain[LangChain]
        LangGraph[LangGraph]
    end

    User --> Entry
    Test --> Agents
    Main --> Agents
    Entry --> Agents
    Agents --> Schemas
    Agents --> Models
    Models --> Frameworks
    Frameworks --> Ollama
    Ollama --> Qwen
    Workflows -. future orchestration .-> Agents
```

## 2. Current Project Structure

```text
Autonomous-QA-AI/
├── main.py                  # Feature pipeline CLI + `web` record/replay/design CLI
├── requirements.txt         # Python dependencies (incl. playwright==1.65.2)
├── pyproject.toml           # Package and pytest configuration
├── ARCHITECTURE.md
├── app/
│   ├── api/                 # Future FastAPI routes and schemas
│   ├── agents/              # Requirement, test, scenario, and defect agents
│   ├── core/                # Configuration, logging, exceptions
│   ├── services/            # LLM, QA pipeline, web QA, reporting, traceability
│   ├── tools/               # Agent tool adapters
│   └── workflows/           # Typed QA workflow state and graph nodes
├── domain/
│   ├── requirement.py
│   ├── test_case.py
│   ├── test_scenario.py     # TestScenario, WebRequirementDesign
│   ├── web_flow.py          # FlowStep, WebFlow, ReplayResult, url_state
│   ├── test_result.py
│   └── defect.py
├── adapters/
│   ├── playwright/          # headed flow recorder + deterministic replayer
│   ├── postgres/
│   ├── redis/
│   └── artifact_storage/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
├── configs/
├── docker/
├── qa_ai/
│   ├── agents.py            # Backward-compatible agent exports
│   └── models.py            # Backward-compatible model exports
└── .venv/                   # Local virtual environment
```

The virtual environment `.venv/` contains installed dependencies and should not be committed.

## 2.1 Web QA Workflow (Record, Replay, Requirement Design)

```mermaid
flowchart LR
    User[User / Jira ticket paste] --> CLI[main.py web]
    CLI --> Record[FlowRecorder headed]
    Record --> FlowJSON[(flows/{flow}.json)]
    FlowJSON --> Replay[deterministic replayer]
    Replay --> Runs[(web_runs + screenshots)]
    FlowJSON --> Context[flow prompt context<br/>secrets masked]
    CLI --> Req[Pasted requirement text]
    Req --> Scenarios[Scenario Designer JSON mode]
    Context --> Scenarios
    Scenarios --> Cases[Test Designer per category]
    Context --> Cases
    Scenarios --> Design[(web_designs JSON + report)]
    Cases --> Design
```

- `main.py web record --url <URL> --flow <name>` opens headed Chromium, injects the recorder script, and captures clicks, fills, selects, checks/unchecks, and Enter/Escape presses with selector priority (test ID, test attributes, ID, name, ARIA/placeholder, label, role+name, CSS path).
- Password/OTP fields are stored as secret placeholders (`secret: password|otp`, empty value) and resolve only at replay time from environment variables or hidden `getpass` input.
- `main.py web replay --flow <name>` replays steps deterministically, verifies each step's expected page path, stops at the first failure, and saves `ReplayResult` JSON plus a failure screenshot.
- `main.py web test-design --flow <name>` accepts pasted requirement text (`END` terminator) or `--requirement` / `--requirement-file`, generates exactly five scenarios (one per category) with `scenario_designer.py`, then calls the existing per-category Test Designer with the original requirement + masked flow context + scenario list.
- The recorder suppresses synthetic submit-button clicks caused by pressing Enter and flushes pending Enter presses on change/submit, keeping recorded flows deterministic.

## 3. Implemented Components

### 3.1 CLI Entry Point

[main.py](main.py) currently:

- Defines a login requirement example.
- Calls `analyze_requirement()`.
- Prints the summary, requirements, acceptance criteria, ambiguities, and risks.
- Handles agent execution errors.

This is the primary demonstration entry point.

### 3.2 Requirement Analyst Agent

The requirement analyst is implemented in [qa_ai/agents.py](qa_ai/agents.py).

```mermaid
flowchart LR
    Input[Natural-Language Requirement]
    Validation[Input Validation]
    Prompt[Chat Prompt Template]
    LLM[ChatOllama]
    Schema[JSON Schema Conversion]
    Output[RequirementAnalysis]
    Result[CLI Result]

    Input --> Validation --> Prompt --> LLM --> Schema --> Output --> Result
```

It converts free-text requirements into:

- Summary
- Functional requirements
- Acceptance criteria
- Ambiguities
- Risks

The Pydantic `RequirementAnalysis` model validates and structures the LLM response.

### 3.3 Test Case Designer Agent

The test-case designer lives in [app/agents/test_designer.py](app/agents/test_designer.py) and is re-exported from [qa_ai/agents.py](qa_ai/agents.py).

It:

- Uses a LangChain `ChatOllama` model created by `LLMService`.
- Requests one focused JSON-mode batch per test category.
- Generates positive, negative, boundary, security, and edge-case test cases.
- Validates and sanitizes IDs, titles, categories, steps, preconditions, and expected results.
- Retries failed generations according to the configured LLM retry settings.

### 3.4 Model Gateway

[qa_ai/models.py](qa_ai/models.py) centralizes model configuration:

| Property | Value |
|---|---|
| Ollama URL | `http://127.0.0.1:11434` |
| Model | `qwen2.5-coder:3b` |
| Context size | 4096 tokens |
| Temperature | `0.1` |
| LangChain adapter | `ChatOllama` |

A health-check function verifies that Ollama is reachable.

### 3.5 Structured Data Model

The core output type is:

```python
class RequirementAnalysis(BaseModel):
    summary: str
    functional_requirements: list[str]
    acceptance_criteria: list[str]
    ambiguities: list[str]
    risks: list[str]
```

This is appropriate for deterministic downstream processing.

## 4. Dependency Architecture

[requirements.txt](requirements.txt) defines:

```text
langgraph
langchain
langchain-core
langchain-ollama
python-dotenv
pydantic
pytest
```

### Responsibility Mapping

| Library | Responsibility |
|---|---|
| LangChain | Prompt templates and output chaining |
| LangChain Ollama | Ollama chat integration |
| LangGraph | Future multi-agent workflow orchestration |
| Pydantic | Structured models and validation |
| Python dotenv | Future environment configuration |
| Pytest | Testing framework |

## 5. Current Runtime Flow

```mermaid
sequenceDiagram
    participant C as CLI
    participant A as Requirement Analyst
    participant P as Chat Prompt
    participant M as ChatOllama
    participant O as Ollama
    participant S as Pydantic Schema

    C->>A: analyze_requirement(text)
    A->>A: Validate non-empty requirement
    A->>P: Build system and human prompts
    P->>M: Invoke prompt chain
    M->>O: Send model request
    O-->>M: JSON response
    M-->>S: Convert using JSON schema
    S-->>A: RequirementAnalysis object
    A-->>C: Structured result
```

The test-case flow is simpler:

```mermaid
sequenceDiagram
    participant T as Caller
    participant A as Test Case Designer
    participant M as ChatOllama
    participant O as Ollama

    T->>A: generate_test_cases(requirements)
    A->>M: Per-category JSON prompts
    M->>O: Ollama requests
    O-->>M: Generated JSON
    M-->>A: Test-case batches
    A-->>T: Validated TestCase objects
```

## 6. Recommended Target Architecture

The existing code can evolve into a five-agent pipeline.

```mermaid
flowchart LR
    Input[Requirement Input]
    Parser[Requirement Analyst]
    Designer[Test Case Designer]
    Executor[Test Executor]
    Analyzer[Defect Analyzer]
    Reporter[Report Generator]

    Input --> Parser
    Parser --> Designer
    Designer --> Executor
    Executor --> Analyzer
    Analyzer --> Reporter
```

### Recommended Agent Responsibilities

| Agent | Responsibility |
|---|---|
| Requirement Analyst | Extract requirements, acceptance criteria, ambiguities, and risks |
| Test Case Designer | Generate deterministic test cases |
| Test Data Generator | Create valid and invalid test data |
| Automation Engineer | Generate Playwright, Selenium, API, or unit tests |
| Test Executor | Run tests in isolated environments |
| Defect Analyzer | Classify failures and separate defects from flaky tests |
| Coverage Analyst | Identify missing scenarios and traceability gaps |
| Report Generator | Produce test and defect summaries |

## 7. Recommended Folder Architecture

```text
Autonomous-QA-AI/
├── app/
│   ├── api/
│   │   ├── routes/
│   │   └── schemas/
│   ├── agents/
│   │   ├── requirement_analyst.py
│   │   ├── test_designer.py
│   │   ├── automation_engineer.py
│   │   ├── executor.py
│   │   └── defect_analyzer.py
│   ├── workflows/
│   │   ├── state.py
│   │   └── qa_graph.py
│   ├── tools/
│   │   ├── browser_tools.py
│   │   ├── api_tools.py
│   │   └── repository_tools.py
│   ├── services/
│   │   ├── llm_service.py
│   │   ├── traceability_service.py
│   │   └── report_service.py
│   └── core/
│       ├── config.py
│       ├── logging.py
│       └── exceptions.py
├── domain/
│   ├── requirement.py
│   ├── test_case.py
│   ├── test_result.py
│   └── defect.py
├── adapters/
│   ├── playwright/
│   ├── postgres/
│   ├── redis/
│   └── artifact_storage/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
├── configs/
├── docker/
├── .github/workflows/
├── main.py
└── requirements.txt
```

## 8. Recommended State Model

Use a typed LangGraph state object:

```python
class QAState(TypedDict):
    requirement: str
    requirement_analysis: RequirementAnalysis
    test_cases: list[dict]
    executable_tests: list[str]
    execution_results: list[dict]
    defects: list[dict]
    coverage_report: dict
    final_report: str
    errors: list[str]
```

## 9. Target LangGraph Workflow

```mermaid
stateDiagram-v2
    [*] --> RequirementAnalysis
    RequirementAnalysis --> TestCaseDesign
    TestCaseDesign --> TestDataGeneration
    TestDataGeneration --> ScriptGeneration
    ScriptGeneration --> TestExecution
    TestExecution --> DefectAnalysis
    DefectAnalysis --> CoverageReview

    CoverageReview --> TestCaseDesign: Coverage Gap Found
    CoverageReview --> ReportGeneration: Coverage Acceptable
    ReportGeneration --> [*]
```

The workflow should include:

- Execution checkpoints
- Retry and timeout policies
- Human approval for destructive operations
- Deterministic test states
- Cycle detection
- Artifact retention
- Traceability IDs

## 10. Infrastructure Architecture

```mermaid
flowchart TB
    UI[Web UI or CLI]
    API[FastAPI Service]
    Queue[Redis or RabbitMQ]
    Worker[QA Worker Pool]
    Graph[LangGraph Orchestrator]
    Ollama[Ollama or LLM Gateway]
    DB[(PostgreSQL)]
    Artifact[(Object Storage)]
    Browser[Browser/Test Executors]
    CI[GitHub Actions or Azure DevOps]

    UI --> API
    API --> Queue
    Queue --> Worker
    Worker --> Graph
    Graph --> Ollama
    Worker --> Browser
    Graph --> DB
    Worker --> Artifact
    CI --> API
```

### Component Roles

- **FastAPI:** REST and WebSocket interface.
- **Redis:** Queueing, caching, and task state.
- **PostgreSQL:** Requirements, test cases, runs, and defects.
- **Object storage:** Screenshots, traces, logs, videos, and reports.
- **Worker pool:** Parallel test execution.
- **Containerized browsers:** Isolated Chrome/Firefox environments.
- **LLM gateway:** Model routing, budgets, retries, and policy enforcement.

## 11. API Design

Example endpoints:

```text
POST   /requirements/analyze
POST   /test-cases/generate
POST   /test-cases/execute
GET    /runs/{run_id}
GET    /runs/{run_id}/results
POST   /runs/{run_id}/approve
POST   /defects/analyze
GET    /reports/{run_id}
GET    /health
```

Example test-case schema:

```json
{
  "id": "TC_LOGIN_001",
  "title": "Valid login",
  "type": "positive",
  "priority": "high",
  "preconditions": ["A valid user exists"],
  "steps": [
    "Open login page",
    "Enter valid email",
    "Enter valid password",
    "Click login"
  ],
  "test_data": {
    "email": "valid@example.com",
    "password": "[encrypted fixture]"
  },
  "expected_result": "User is redirected to the dashboard",
  "requirement_ids": ["REQ_LOGIN_001"]
}
```

## 12. Execution and Observability

Every QA run should create:

- Unique run ID
- Requirement snapshot
- Agent prompt version
- Model name and configuration
- Test-case version
- Execution logs
- Screenshots and browser traces
- Timing and pass/fail data
- Defect classification
- Generated report

Recommended telemetry:

- OpenTelemetry
- Prometheus metrics
- Grafana dashboards
- Structured JSON logs
- LangSmith or equivalent agent tracing

## 13. Security and Safety

Because autonomous agents can execute code and browser actions:

- Restrict shell commands.
- Use allowlisted tools.
- Execute tests in containers or sandboxes.
- Never send credentials directly to an LLM.
- Encrypt secrets and test data.
- Require human approval for destructive operations.
- Prevent access to production by default.
- Rate-limit and budget model usage.
- Isolate projects and tenants.
- Preserve audit records.
- Validate LLM-generated scripts before execution.

## 14. CI/CD Integration

```mermaid
flowchart LR
    Commit[Code Commit]
    Build[Build]
    Unit[Unit Tests]
    Analyze[Analyze Requirement]
    Design[Generate Test Cases]
    Execute[Execute QA Tests]
    Gate[Quality Gate]
    Deploy[Deployment]

    Commit --> Build --> Unit --> Analyze --> Design --> Execute --> Gate
    Gate -->|Passed| Deploy
    Gate -->|Failed| Commit
```

Quality gates should evaluate:

- Pass percentage
- Failed critical tests
- Defect severity
- Coverage
- Flaky-test count
- Regression risk
- Test execution time

## 15. Implementation Roadmap

### Phase 1 - Stabilize the Prototype

- Complete `qa_ai/workflow.py`.
- Move requirements out of hardcoded Python files.
- Add environment-based Ollama configuration.
- Add pytest unit tests.
- Define stable Pydantic domain models.

### Phase 2 - Build the Agent Pipeline

- Add test-case-to-script conversion.
- Add test-data generation.
- Implement LangGraph orchestration.
- Add human review checkpoints.

### Phase 3 - Add Execution

- Extend the implemented Playwright recorder/replayer with Selenium-compatible or API execution adapters.
- Integrate API testing.
- Add browser screenshots and traces.
- Add isolated worker execution.

### Phase 4 - Add Persistence

- Add PostgreSQL.
- Store requirements and test cases.
- Store execution history.
- Implement requirement-to-test traceability.

### Phase 5 - Add Production Interfaces

- Add FastAPI.
- Add web dashboard.
- Add CI/CD integrations.
- Add reporting and notifications.

## 16. Current Architecture Assessment (v0.2.0)

**Implemented**

- LangGraph workflow: `requirement_analysis -> test_case_design -> report_generation`, with conditional routing after analysis failures and error capture in state.
- FastAPI service (`app/api`) with `/health`, `/requirements/analyze`, `/test-cases/generate`, `/runs`, `/runs/{run_id}`, `/runs/{run_id}/results`, `/reports/{run_id}`, input validation, optional `X-API-Key` auth, and consistent error responses.
- SQLite run repository (`adapters/sqlite`) and path-safe local artifact storage (`adapters/artifact_storage`) for JSON test cases, run records, and Markdown reports.
- Test-case designer generates each required category (positive, negative, boundary, security, edge_case) in a separate compact JSON-mode LLM call, retries only the failing category with exponential backoff, and enforces unique IDs/titles, `Verify ` titles, minimum steps, preconditions, and expected results.
- Deterministic Playwright browser flow recording/replay (`adapters/playwright`), flow storage/replay artifacts, pasted-Jira scenario design (`app/agents/scenario_designer.py`), and web requirement design reports (`app/services/web_qa_service.py`) are implemented and exposed via `main.py web`.
- Grouped output objects (`GroupedTestCases`), Markdown reports, and requirement-to-test traceability matrices.
- Environment-driven, validated configuration; structured application logging; input length limits; non-root Docker image; docker-compose; GitHub Actions CI; pytest suite.

**Remaining / Extension Points**

- Browser flow record/replay and Jira requirement scenario design are implemented; remaining browser extensions (multi-tab/popup recording, file upload, API test execution, agent tools) are not implemented; defects are classified by a deterministic analyzer only.
- PostgreSQL and Redis adapters are placeholders; SQLite is the default persistence backend.
- No distributed queue/worker deployment or web UI beyond FastAPI Swagger/ReDoc.
- Evaluation/quality metrics for agent output beyond validation rules and traceability coverage are future work.

This is a production-oriented foundation for a LangGraph-based, multi-agent QA system.
