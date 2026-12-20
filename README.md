# Autonomous QA AI

Local, Python-based QA agent platform that turns pasted Jira requirements into test scenarios and categorized QA test cases using a local Ollama model, and records/replays real browser flows with Playwright.

Test cases are generated and reported **separately per category**:

- Positive
- Negative
- Boundary
- Security
- Edge Cases

The project ships with a LangGraph pipeline, FastAPI service, SQLite run history, JSON/Markdown artifacts, retry handling, validation, optional API-key authentication, Docker configuration, CI workflow, and an automated test suite.

---

## Features

- **Requirement Analyst agent** – converts free-text requirements into `RequirementAnalysis` (summary, functional requirements, acceptance criteria, ambiguities, risks).
- **Test Designer agent** – generates structured test cases with preconditions, steps, test data, expected results, requirement IDs, and assumptions; runs one focused JSON-mode LLM call per category (positive, negative, boundary, security, edge_case) so every category is reliably covered, with per-category retries, unique IDs, `Verify ` titles, and minimum step counts.
- **Web flow recorder** – opens a headed Chromium browser, lets the user demonstrate a flow by clicking through the site, and saves deterministic steps with robust selectors (test ID, ID, name, label, role, CSS fallback). Password and OTP fields are masked and never stored.
- **Deterministic replay** – replays recorded flows in a browser, checks page-path checkpoints and final page, stops at the first mismatch, and saves JSON results plus failure screenshots. Secrets come from `QA_WEB_PASSWORD` / `QA_WEB_OTP` or a secure prompt.
- **Jira requirement → scenarios + test cases** – `web test-design` accepts pasted requirement text (optionally grounded in a recorded flow), generates one scenario per category, then generates categorized test cases with real UI steps and saves JSON + Markdown outputs.
- **Grouped output** – test cases are grouped into five categories in the CLI, saved JSON envelope, reports, and API responses.
- **LangGraph orchestrator** – runs `requirement_analysis -> test_case_design -> report_generation`, with conditional routing and captured errors.
- **Reliability** – LLM invocation and response validation retries with exponential backoff; malformed input validation; failed runs are persisted instead of crashing.
- **FastAPI service** – REST endpoints for analysis, generation, run history/results, reports, and health.
- **Persistence** – SQLite run repository plus local JSON/Markdown artifact storage (path-traversal protected).
- **Traceability** – maps `REQ_###` IDs to generated test cases and reports coverage.
- **Reports** – Markdown reports with category summary, requirement analysis, test cases by category, traceability matrix, and errors.
- **Security** – optional `X-API-Key` authentication, bounded input sizes, non-root Docker image, no secrets required for local use.

---

## Architecture

```mermaid
flowchart LR
    CLI[main.py CLI] --> Service[QAPipelineService]
    API[FastAPI app] --> Service
    Service --> Graph[LangGraph workflow]
    Graph --> Analyst[Requirement Analyst]
    Graph --> Designer[Test Designer]
    Graph --> Report[Report Generator]
    Analyst --> Ollama[(Ollama / Qwen)]
    Designer --> Ollama
    Service --> Repo[(SQLite run history)]
    Service --> Storage[(JSON / Markdown artifacts)]
    Service --> Grouped[Categorized test cases]

    WebCLI[main.py web CLI] --> WebService[WebQAService]
    WebService --> Recorder[Playwright FlowRecorder]
    WebService --> Replayer[Playwright FlowReplayer]
    WebService --> Scenario[Scenario Designer]
    Scenario --> Ollama
    WebService --> WebStorage[(flows / web_runs / web_designs)]
```

### Project Structure

```text
Autonomous-QA-AI/
├── main.py                         # CLI entry point
├── app/
│   ├── api/                        # FastAPI app, dependencies, routes, schemas
│   ├── agents/                     # requirement_analyst, test_designer, scenario_designer, defect_analyzer
│   ├── core/                       # config, logging, exceptions
│   ├── services/                   # LLM, QA pipeline, web_qa_service, reporting, traceability
│   ├── tools/                      # extension point for agent tools
│   └── workflows/                  # LangGraph state and graph
├── domain/                         # Pydantic models (RunRecord, GroupedTestCases, WebFlow, TestScenario)
├── adapters/
│   ├── artifact_storage/           # local JSON/Markdown storage
│   ├── sqlite/                     # run history repository
│   ├── playwright/                 # headed flow recorder + deterministic replayer
│   ├── postgres/                   # future persistence adapter
│   └── redis/                      # future queue/cache adapter
├── tests/                          # unit, integration, fixtures, shared helpers
├── configs/development.env.example
├── docker/                         # Dockerfile + docker-compose
└── .github/workflows/ci.yml
```

---

## Quick Start

Requirements: Python 3.11+, [Ollama](https://ollama.com) running locally with `qwen2.5-coder:3b`.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium

ollama pull qwen2.5-coder:3b
ollama serve

# optional local configuration
Copy-Item configs\development.env.example .env

python main.py login
python main.py login --cases-per-category 2
python main.py
```

On macOS/Linux use `source .venv/bin/activate` and `cp configs/development.env.example .env`.

`python main.py login` processes only `login`; omit feature names to process all features. `--cases-per-category` overrides `QA_CASES_PER_CATEGORY` for that run (default `1`).

`requirements.txt` pins `playwright==1.65.2` to match the installed Chromium browser build. If Playwright is upgraded later, run `playwright install chromium` again to download the matching browser.

### CLI Output

For each selected feature the CLI prints:

1. Requirement analysis.
2. Test cases listed separately under `POSITIVE`, `NEGATIVE`, `BOUNDARY`, `SECURITY`, and `EDGE CASES` headings.
3. Run ID, status, saved artifact paths.

Generated files:

```text
outputs/
├── generated_test_cases/{feature}_test_cases.json
├── reports/{feature}_report.md
├── runs/{run_id}/result.json
├── runs/{run_id}/test_cases.json
├── runs/{run_id}/report.md
├── flows/{flow}.json
├── web_runs/{flow}_{timestamp}_{id}.json
├── screenshots/{flow}_step{N}_{timestamp}.png
├── web_designs/{slug}_{timestamp}_{id}.json
├── web_designs/{slug}_{timestamp}_{id}_report.md
└── qa_runs.db
```

### Grouped JSON Format

`{feature}_test_cases.json` stores categories separately:

```json
{
  "run_id": "…",
  "feature": "login",
  "status": "completed",
  "model_name": "qwen2.5-coder:3b",
  "generated_at": "2026-01-01T00:00:00+00:00",
  "counts": {
    "positive": 2,
    "negative": 3,
    "boundary": 2,
    "security": 2,
    "edge_case": 2,
    "total": 11
  },
  "categories": {
    "positive": [],
    "negative": [],
    "boundary": [],
    "security": [],
    "edge_case": []
  }
}
```

Each item inside `categories.*` follows the `TestCase` schema: `id`, `title`, `type`, `priority`, `preconditions`, `steps`, `test_data`, `expected_result`, `requirement_ids`, `assumptions`.

---

## Web QA Workflow (Record, Replay, Jira Requirement)

The web workflow has three steps: record the real browser flow, replay it deterministically, then paste a Jira requirement to generate scenarios and test cases grounded in that flow.

```powershell
# 1. Record a flow in a headed Chromium browser.
#    Log in and click through the flow inside the page, then close the browser
#    window (or press Ctrl+C in the terminal) when finished.
python main.py web record --url https://your-app.example/login --flow login

# 2. Replay the saved flow deterministically (headed by default).
#    Set secrets via environment variables or enter them at the hidden prompt.
$env:QA_WEB_PASSWORD = "your-test-password"
python main.py web replay --flow login

# Optional: replay without showing a browser window / without secret prompts
python main.py web replay --flow login --headless --no-prompt

# List saved flows
python main.py web list

# 3. Paste a Jira requirement and generate 5 scenarios + categorized test cases.
#    Paste the requirement text, then type END on its own line and press Enter.
python main.py web test-design --flow login

# Or pass the requirement directly / from a file
python main.py web test-design --flow login --requirement "Users can log in with email and password. Lock the account after 5 failed attempts."
python main.py web test-design --flow login --requirement-file ticket.txt
```

Recording rules:

- Demonstrate the flow by clicking, typing, selecting, and pressing Enter inside the page. Do not type URLs into the browser address bar or navigate manually; replay only performs recorded UI actions.
- Password fields and OTP fields (`otp`, `passcode`, `2fa`, `mfa`, `one-time-code`) are masked: the flow stores `<password>` / `<otp>` placeholders, never the secret value. Non-secret field values are stored in the flow JSON, so do not type secrets into ordinary text fields.
- The recorder ignores programmatic/untrusted clicks (for example temporary download links generated by the page) and suppresses duplicate submit clicks caused by pressing Enter. A step can carry an optional `wait_ms` delay for async actions such as PDF/file generation; the saved SauceDemo checkout flow uses this after `Generate PDF order`.
- Replay resolves secrets from `QA_WEB_PASSWORD`, `QA_WEB_OTP`, or `QA_WEB_SECRET`, or prompts with hidden input when unset. Use `--no-prompt` to require environment variables.
- Replay verifies each step's expected page path before acting, stops at the first failure, and captures a failure screenshot. Exit code is `0` on success and `1` on failure.
- Avoid browser-chrome actions (address bar, Back/Forward buttons) and new-tab/popup links while recording; replay performs only in-page actions.
- `web test-design` sends the requirement, the recorded flow summary (with secrets masked), and the generated scenarios to the local Ollama model. With no `--flow`, it still generates scenarios and test cases from the requirement alone. On local CPU generation is slow: scenario design took ~107 seconds in live verification, and test cases add several minutes (one call per category).
- Generated files: `flows/{flow}.json`, `web_runs/{flow}_{timestamp}_{id}.json`, `screenshots/...`, and `web_designs/{slug}_{timestamp}_{id}.json` plus `_report.md`.

---

## FastAPI Service

```powershell
uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- Health: `GET /health` (always open)

| Method | Path | Description |
| --- | --- | --- |
| GET | `/health` | Service liveness and model info |
| POST | `/requirements/analyze` | Analyze a requirement |
| POST | `/test-cases/generate` | Run pipeline and return categorized test cases |
| GET | `/runs` | List persisted runs (`limit`, `offset`) |
| GET | `/runs/{run_id}` | Get a full run record |
| GET | `/runs/{run_id}/results` | Categorized results + traceability |
| GET | `/reports/{run_id}` | Markdown report for a run |

Protected endpoints require `X-API-Key` when `QA_API_KEY` is configured. When unset, the API is open for local development.

### Example

```powershell
curl.exe -X POST http://127.0.0.1:8000/test-cases/generate ^
  -H "Content-Type: application/json" ^
  -d "{\"feature\":\"login\",\"requirement\":\"Users log in with email and password. Lock after 5 failed attempts.\"}"
```

Response (truncated):

```json
{
  "run_id": "…",
  "feature": "login",
  "status": "completed",
  "model_name": "qwen2.5-coder:3b",
  "generated_at": "2026-01-01T00:00:00+00:00",
  "counts": {
    "positive": 2,
    "negative": 2,
    "boundary": 2,
    "security": 1,
    "edge_case": 2,
    "total": 9
  },
  "categories": {
    "positive": [],
    "negative": [],
    "boundary": [],
    "security": [],
    "edge_case": []
  }
}
```

Error mapping:

- `422` – invalid payload or requirement (including size limits)
- `401` – missing/invalid API key when configured
- `404` – unknown run or unavailable report
- `502` – LLM/agent failure; detail includes `run_id` and `errors`
- `500` – artifact storage failure

---

## Configuration

Copy `configs/development.env.example` to `.env` and adjust as needed.

| Variable | Default | Description |
| --- | --- | --- |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Ollama server URL |
| `OLLAMA_MODEL_NAME` | `qwen2.5-coder:3b` | Model used by both agents |
| `OLLAMA_MODEL_CONTEXT_SIZE` | `4096` | Model context window |
| `OLLAMA_MODEL_TEMPERATURE` | `0.1` | Sampling temperature (0–2) |
| `OLLAMA_MODEL_TIMEOUT` | `180` | Request timeout in seconds |
| `QA_LLM_MAX_RETRIES` | `2` | Retry attempts after invalid/failed LLM responses (0–10) |
| `QA_LLM_RETRY_BACKOFF_SECONDS` | `1.0` | Base exponential backoff delay |
| `QA_MAX_REQUIREMENT_LENGTH` | `20000` | Maximum input length |
| `QA_CASES_PER_CATEGORY` | `1` | Requested test cases per category (1–5); higher values significantly increase local generation time |
| `QA_OUTPUT_DIR` | `outputs` | Root directory for outputs and SQLite DB |
| `QA_LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL` |
| `QA_API_KEY` | empty | Enables `X-API-Key` enforcement when set |
| `QA_WEB_PASSWORD` | empty | Password used to replay recorded flows (never stored in flow files) |
| `QA_WEB_OTP` | empty | One-time code used to replay recorded flows (never stored in flow files) |

Settings are validated at startup; invalid values raise a clear `ValueError`.

---

## Testing

```powershell
.venv\Scripts\python.exe -m pytest -q
```

The suite covers:

- Domain models and category grouping (including recorded flow validation and URL state)
- Requirement analyst and test designer validation/retries/aliases
- Scenario designer category coverage, aliases, retries, and errors
- Browser flow record/replay against a local test site (login, secret masking, Enter submission, failure screenshots)
- Web QA service flow storage, replay results, ticket design, and reports
- LangGraph workflow success and failure routing
- Pipeline service persistence, artifacts, and crash handling
- FastAPI routes, error mapping, OpenAPI schema, and API-key auth
- SQLite repository and local artifact storage (including path traversal protection)
- Reporting, traceability, and defect classification
- Configuration parsing and validation

The live Ollama connection test is opt-in:

```powershell
$env:OLLAMA_INTEGRATION_TESTS = "1"
.venv\Scripts\python.exe -m pytest tests/integration -q
```

---

## Docker

The image runs the FastAPI service as a non-root user with a health check:

```powershell
docker compose -f docker/docker-compose.yml up --build
```

Set `OLLAMA_BASE_URL` appropriately for your host. The compose file maps host Ollama at `http://host.docker.internal:11434` and persists outputs in a named volume. Use `docker compose run --rm api python main.py` to run the CLI inside the container.

---

## Reliability and Security Notes

- LLM calls are retried with exponential backoff when output is invalid or invocation fails.
- Test-case generation requests each of the five required categories in a separate, compact JSON-mode LLM call and retries only the failing category; validation enforces unique IDs/titles, `Verify ` title prefix, at least 3 non-empty steps, preconditions, and expected results.
- Workflow node failures are captured in `errors`, reported in Markdown/API responses, and persisted as `failed` runs.
- Inputs are length-bounded; artifact paths are confined to the configured output directory.
- API-key comparison uses constant-time `hmac.compare_digest`; secrets stay in environment variables.
- Recorded flow files never contain password/OTP values; replay prompts with hidden input when env vars are absent, and failure screenshots may show the page state after login so handle them as sensitive artifacts.
- Scenario/test-case prompts include requirement text and recorded flow summaries (selectors, labels, non-secret values); credential secrets are never sent to the LLM.
- The recorder suppresses synthetic submit-button clicks generated by pressing Enter so replayed flows contain one deterministic `fill`/`press` sequence instead of duplicate navigation actions.

---

## Extension Points

The next enterprise stages have reserved adapter folders:

- `adapters/postgres/` – production persistence (SQLite repository is the default interface model)
- `adapters/redis/` – queueing and task state
- `app/tools/` – allowlisted agent tools
- `adapters/playwright/` – extend the current recorder/replayer with multi-tab, file upload, and screenshot evidence hooks

See [ARCHITECTURE.md](ARCHITECTURE.md) for the long-term multi-agent and infrastructure design.
