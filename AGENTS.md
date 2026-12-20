# Agent Instructions

## Mandatory Web QA Workflow (All Websites)

This workflow applies to every website URL and requirement, including Amazon.in and any future target site. Do not skip or reorder steps unless the user explicitly changes the instructions.

1. **Trigger the browser in headed mode when a URL is provided**
   - As soon as the user provides a website URL, launch a visible, headed Playwright browser session for that URL instead of waiting for the user to paste a requirement first.
   - Let the user interact with the visible browser and demonstrate the real steps they want tested.
   - Headless mode is not the default. Use headless only when the user explicitly requests it.
   - When authentication, OTP, CAPTCHA, location selection, or other manual interaction is required, let the user complete it in the visible browser rather than asking them to paste secrets in chat.

2. **Explore, record, and derive the requirement from the observed steps**
   - Navigate the site in the visible browser and observe the actual pages, controls, selectors, validations, navigation paths, and state changes.
   - Record the workflow step by step into a reusable flow under `outputs/flows/`.
   - From the observed recorded steps, create a standalone requirement specification on its own, saved under `outputs/requirements/<flow>_requirement.md`, covering feature intent, modules, pages/routes, actor actions, inputs, validations, expected state changes, dependencies, assumptions, and open questions. Mark inferred items clearly; never invent expected behavior, selectors, messages, or totals that were not observed.
   - If the user later provides requirement text separately, treat it as the authoritative requirement and reconcile it with the observed flow; report any requirement items not present in the recorded flow as design-only or needing exploration.
   - Confirm the flow replays successfully in headed mode before treating it as reliable evidence.

3. **Map the requirement to test cases**
   - Read the requirement separately from the URL and break it into modules, dependencies, categories, and acceptance criteria.
   - Map each requirement to concrete test scenarios/cases with IDs, preconditions, steps, test data, expected results, priorities, and dependencies.
   - Ensure complete coverage without duplicate test cases.
   - Link relevant test cases to recorded flow steps and mark cases not yet present in the recorded flow as design-only.

4. **Execute the mapped test cases in the browser in headed mode**
   - Execute each designed test case by following the same steps in a visible headed browser.
   - Verify actual results against expected results and capture pass/fail results, evidence, and screenshots on failure under `outputs/`.
   - Report passed, failed, blocked, and not-run cases, including any dependency blockers or website limitations (for example CAPTCHA, OTP, anti-bot checks, or unavailable accounts).
   - Do not report a case as passed unless it was actually executed or replayed.

## General Rules

- Use isolated browser contexts per test case unless a scenario explicitly tests state persistence within one session.
- Never commit or echo secrets. Resolve passwords/secrets from environment variables or a hidden prompt; use test accounts where possible.
- Prefer the platform CLI where it fits:
  - `python main.py web record --url <url> --flow <name>`
  - `python main.py web replay --flow <name>`
  - `python main.py web list`
  - `python main.py web test-design --flow <name> --requirement-file <path>`
- The existing `web test-design` command uses fixed categories; if the user requests categories or module-wide coverage it cannot produce, generate a separate comprehensive design artifact and clearly state that it was produced outside that command.
- Store recorded flows in `outputs/flows/`, auto-derived requirement specs in `outputs/requirements/`, replay runs in `outputs/web_runs/`, and test designs in `outputs/web_designs/`.
<!-- workspace memory: web workflow -->
