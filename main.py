"""Main entry point for the Autonomous QA AI platform."""

import argparse
import sys
from dataclasses import replace
from pathlib import Path

from app.core.config import Settings
from app.core.exceptions import AgentExecutionError
from app.core.logging import configure_logging
from app.services.qa_service import QAPipelineService, feature_slug
from app.services.web_qa_service import WebQAService
from domain.test_case import (
    CATEGORY_LABELS,
    TEST_CATEGORIES,
    GroupedTestCases,
)


# Requirements for all four application features.
FEATURE_REQUIREMENTS = {
    "login": """
    Feature: User Login

    As a user, I want to log in using my email and password.

    The system should:
    - Validate the email format.
    - Reject incorrect passwords.
    - Lock the account after 5 consecutive failed attempts.
    - Allow users to log out.
    """,

    "forgot_password": """
    Feature: Forgot Password

    As a user, I want to reset my forgotten password.

    The system should:
    - Allow users to access the Forgot Password option.
    - Allow users to submit their registered email address.
    - Process password reset requests.
    - Display appropriate feedback after submitting a request.

    Note:
    OTP behavior, reset-link expiry, and password complexity
    rules are not specified. Do not invent these requirements.
    """,

    "file_upload": """
    Feature: File Upload

    As a user, I want to upload files to the application.

    The system should:
    - Allow users to select and upload files.
    - Process selected files.
    - Display confirmation after successful uploads.
    - Display appropriate feedback when an upload fails.

    Note:
    Supported file formats, maximum file size, and multiple-file
    upload limits are not specified. Do not invent these requirements.
    Record related test assumptions.
    """,

    "search_bar": """
    Feature: Search Bar

    As a user, I want to search for information using a search bar.

    The system should:
    - Allow users to enter search keywords.
    - Allow users to submit search requests.
    - Display relevant search results.
    - Display appropriate feedback when no results are found.

    Note:
    Search filters, autocomplete, sorting, and ranking rules
    are not specified. Do not invent these requirements.
    Record related test assumptions.
    """
}


def display_requirement_analysis(feature_name, analysis):
    """Display the Requirement Analyst output."""

    print(f"\n{'-' * 65}")
    print(f"REQUIREMENT ANALYSIS: {feature_name.upper()}")
    print(f"{'-' * 65}")

    print("\nSUMMARY:")
    print(analysis.summary)

    print("\nFUNCTIONAL REQUIREMENTS:")
    for item in analysis.functional_requirements:
        print("-", item)

    print("\nACCEPTANCE CRITERIA:")
    for item in analysis.acceptance_criteria:
        print("-", item)

    print("\nAMBIGUITIES:")
    for item in analysis.ambiguities:
        print("-", item)

    print("\nRISKS:")
    for item in analysis.risks:
        print("-", item)


def display_grouped_test_cases(
    feature_name: str,
    grouped: GroupedTestCases,
) -> None:
    """Display generated test cases grouped by category."""

    print(f"\n{'-' * 65}")
    print(f"TEST CASES BY CATEGORY: {feature_name.upper()}")
    print(f"{'-' * 65}")

    for category in TEST_CATEGORIES:
        cases = getattr(grouped, category)
        print(f"\n{CATEGORY_LABELS[category].upper()} ({len(cases)})")
        print("-" * 65)

        if not cases:
            print("(none)")
            continue

        for test_case in cases:
            print(
                f"{test_case.id} | "
                f"{test_case.title} | "
                f"{test_case.priority.value}"
            )

    print(f"\nTOTAL TEST CASES: {grouped.total}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate categorized QA test cases for features."
    )
    parser.add_argument(
        "features",
        nargs="*",
        help=(
            "Feature names to process (default: all). Available: "
            + ", ".join(FEATURE_REQUIREMENTS)
        ),
    )
    parser.add_argument(
        "--cases-per-category",
        type=int,
        choices=range(1, 6),
        default=None,
        metavar="{1,2,3,4,5}",
        help="Override QA_CASES_PER_CATEGORY for this run.",
    )
    args = parser.parse_args(argv)

    normalized = [name.strip().lower() for name in args.features]
    invalid = [name for name in normalized if name not in FEATURE_REQUIREMENTS]
    if invalid:
        parser.error(
            "Unknown feature(s): "
            + ", ".join(invalid)
            + ". Available: "
            + ", ".join(FEATURE_REQUIREMENTS)
        )
    args.features = normalized
    return args


def parse_web_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="main.py web",
        description=(
            "Record and replay browser flows, then design test scenarios "
            "and test cases from a pasted Jira requirement."
        ),
    )
    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    record_parser = subparsers.add_parser(
        "record",
        help="Open a headed browser and record your clicks into a flow.",
    )
    record_parser.add_argument(
        "--url",
        required=True,
        help="Website URL to open for recording.",
    )
    record_parser.add_argument(
        "--flow",
        default="flow",
        help="Flow name used when saving/loading (default: flow).",
    )
    record_parser.add_argument(
        "--timeout-ms",
        type=int,
        default=30_000,
        help="Navigation timeout in milliseconds (default: 30000).",
    )

    replay_parser = subparsers.add_parser(
        "replay",
        help="Replay a saved flow deterministically in a browser.",
    )
    replay_parser.add_argument(
        "--flow",
        required=True,
        help="Name of the saved flow to replay.",
    )
    replay_parser.add_argument(
        "--headless",
        action="store_true",
        help="Run replay without showing the browser window.",
    )
    replay_parser.add_argument(
        "--timeout-ms",
        type=int,
        default=15_000,
        help="Per-step timeout in milliseconds (default: 15000).",
    )
    replay_parser.add_argument(
        "--no-prompt",
        action="store_true",
        help=(
            "Never prompt for secrets; require QA_WEB_PASSWORD / "
            "QA_WEB_OTP environment variables."
        ),
    )

    subparsers.add_parser(
        "list",
        help="List saved flows.",
    )

    design_parser = subparsers.add_parser(
        "test-design",
        help=(
            "Create test scenarios and categorized test cases from a "
            "pasted Jira requirement (optionally grounded in a flow)."
        ),
    )
    design_parser.add_argument(
        "--flow",
        default=None,
        help="Optional recorded flow name to ground scenarios and steps.",
    )
    design_parser.add_argument(
        "--feature",
        default=None,
        help="Feature name used for saved output files.",
    )
    design_parser.add_argument(
        "--requirement",
        default=None,
        help="Requirement text passed directly on the command line.",
    )
    design_parser.add_argument(
        "--requirement-file",
        default=None,
        help="Path to a requirement text file, or '-' for stdin.",
    )

    return parser.parse_args(argv)


def _read_pasted_requirement(args: argparse.Namespace) -> str:
    if args.requirement and args.requirement.strip():
        return args.requirement.strip()

    if args.requirement_file:
        if args.requirement_file == "-":
            text = sys.stdin.read()
        else:
            path = Path(args.requirement_file)
            if not path.exists():
                raise FileNotFoundError(
                    f"Requirement file not found: {path}"
                )
            text = path.read_text(encoding="utf-8")
        if not text.strip():
            raise ValueError("Requirement text is empty.")
        return text.strip()

    print("\nPaste the Jira requirement below.")
    print(
        "When finished, type a line containing only END and press Enter:\n"
    )
    lines: list[str] = []
    for line in sys.stdin:
        if line.strip().upper() == "END":
            break
        lines.append(line)
    text = "".join(lines).strip()
    if not text:
        raise ValueError("No requirement text provided.")
    return text


def run_web_cli(argv: list[str]) -> int:
    args = parse_web_args(argv)
    settings = Settings.from_environment()
    configure_logging(settings.log_level)
    service = WebQAService(settings=settings)

    try:
        if args.command == "list":
            flows = service.list_flows()
            if not flows:
                print(
                    "No saved flows. Record one with: "
                    "python main.py web record --url <URL> --flow <name>"
                )
                return 0
            print("\nSAVED FLOWS")
            print("-" * 65)
            for flow in flows:
                print(
                    f"{flow.name} | steps: {len(flow.steps)} | "
                    f"final: {flow.final_path or '-'} | "
                    f"start: {flow.start_url}"
                )
            return 0

        if args.command == "record":
            print("\nRECORDING BROWSER FLOW")
            print("=" * 65)
            print(f"URL:  {args.url}")
            print(f"Flow: {args.flow}")
            print(
                "\nA headed Chromium window will open. Log in and "
                "demonstrate the flow by clicking inside the page."
            )
            print(
                "Do not type URLs in the browser address bar during "
                "recording; click links/buttons instead."
            )
            print(
                "Passwords and OTP fields are masked and never stored in "
                "the flow file."
            )
            print(
                "When finished, close the browser window "
                "(or press Ctrl+C in this terminal).\n"
            )

            def echo_step(step) -> None:
                print(
                    f"  [{step.step_id}] {step.action.upper()}: "
                    f"{step.describe()}"
                )

            flow, path = service.record_flow(
                args.url,
                args.flow,
                on_step=echo_step,
                timeout_ms=args.timeout_ms,
            )
            print(f"\nRecorded {len(flow.steps)} step(s).")
            print(f"Final URL: {flow.final_url or flow.start_url}")
            print(f"Saved flow: {path}")

            secret_kinds = sorted(
                {
                    step.secret
                    for step in flow.steps
                    if step.secret
                }
            )
            if secret_kinds:
                env_names = {
                    "password": "QA_WEB_PASSWORD",
                    "otp": "QA_WEB_OTP",
                }
                names = [
                    env_names.get(kind, f"QA_WEB_{kind.upper()}")
                    for kind in secret_kinds
                ]
                print(
                    "Replay needs these secret values via environment "
                    "variables (or you will be prompted): "
                    + ", ".join(names)
                )
            if not flow.steps:
                print(
                    "WARNING: no user actions were recorded. Run record "
                    "again and click through the flow before closing."
                )
            return 0

        if args.command == "replay":
            print("\nREPLAYING SAVED FLOW")
            print("=" * 65)
            print(f"Flow: {args.flow}")

            def echo_replay_step(step_result) -> None:
                status = step_result.status.upper()
                line = (
                    f"  [{status}] Step {step_result.step_id} "
                    f"({step_result.action}) "
                    f"{step_result.duration_ms} ms"
                )
                if step_result.error:
                    line += f" — {step_result.error}"
                print(line)

            result, path = service.replay_flow(
                args.flow,
                headless=args.headless,
                timeout_ms=args.timeout_ms,
                prompt_secrets=not args.no_prompt,
                on_step=echo_replay_step,
            )
            print(f"\nReplay status: {'PASSED' if result.success else 'FAILED'}")
            print(f"Duration: {result.duration_ms} ms")
            print(f"Final URL: {result.final_url or '-'}")
            print(f"Saved result: {path}")
            if result.error:
                print(f"Error: {result.error}")
            if result.screenshot:
                print(f"Failure screenshot: {result.screenshot}")
            return 0 if result.success else 1

        if args.command == "test-design":
            requirement = _read_pasted_requirement(args)
            print("\nDESIGNING WEB TEST SCENARIOS AND TEST CASES")
            print("=" * 65)
            print(f"Flow: {args.flow or '(not linked)'}")
            print(
                "Local model generation may take a few minutes. "
                "Please wait..."
            )

            design, paths = service.design_from_requirement(
                requirement,
                flow_name=args.flow,
                feature=args.feature,
            )

            print("\nTEST SCENARIOS")
            print("-" * 65)
            for scenario in design.scenarios:
                flow_steps = ", ".join(
                    str(step) for step in scenario.flow_steps
                )
                print(
                    f"{scenario.id} | [{scenario.category}] | "
                    f"{scenario.priority.value} | {scenario.title}"
                )
                print(f"  {scenario.description}")
                if flow_steps:
                    print(f"  Flow steps: {flow_steps}")

            display_grouped_test_cases(
                design.flow_name or args.feature or "requirement",
                design.test_cases,
            )
            print(f"\nSaved design JSON: {paths['design']}")
            print(f"Saved design report: {paths['report']}")
            return 0

        raise ValueError(f"Unknown web command: {args.command}")
    except (
        AgentExecutionError,
        FileNotFoundError,
        ValueError,
        RuntimeError,
    ) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


def main(argv: list[str] | None = None):
    """Run analysis and grouped test-case generation for selected features."""

    args_list = list(sys.argv[1:] if argv is None else argv)
    if args_list and args_list[0] == "web":
        return run_web_cli(args_list[1:])

    args = parse_args(args_list)
    settings = Settings.from_environment()
    if args.cases_per_category is not None:
        settings = replace(
            settings,
            cases_per_category=args.cases_per_category,
        )

    configure_logging(settings.log_level)
    service = QAPipelineService(settings=settings)
    output_directory = settings.test_cases_dir
    output_directory.mkdir(parents=True, exist_ok=True)

    selected_features = {
        name: FEATURE_REQUIREMENTS[name]
        for name in (args.features or FEATURE_REQUIREMENTS.keys())
    }

    print("\nAUTONOMOUS QA AI PLATFORM")
    print("=" * 65)
    print(
        f"Selected features: {', '.join(selected_features)} | "
        f"Cases per category: {settings.cases_per_category}"
    )

    for feature_name, requirement in selected_features.items():

        print(f"\n\nPROCESSING FEATURE: {feature_name.upper()}")
        print("=" * 65)

        try:
            print("\nRunning QA pipeline (Requirement Analyst -> Test Designer)...")
            record = service.run(requirement, feature_name)
        except Exception as error:
            print(f"\nFAILED TO PROCESS FEATURE: {feature_name}")
            print(f"Error: {error}")
            print("Continuing with the next feature...")
            continue

        if record.requirement_analysis is not None:
            display_requirement_analysis(
                feature_name,
                record.requirement_analysis,
            )

        display_grouped_test_cases(feature_name, record.test_cases)

        print("\nTEST CASE GENERATION COMPLETED")
        print(f"Feature: {feature_name}")
        print(f"Run ID: {record.run_id}")
        print(f"Status: {record.status.value}")
        print(f"Total test cases: {record.test_cases.total}")

        if record.errors:
            print("\nERRORS:")
            for error in record.errors:
                print("-", error)

        slug = feature_slug(feature_name)
        output_file = output_directory / f"{slug}_test_cases.json"
        report_file = settings.reports_dir / f"{slug}_report.md"

        print(f"Saved test cases: {output_file}")
        print(f"Saved report: {report_file}")

    print("\n\nALL FEATURES PROCESSED")
    print("=" * 65)
    print(f"Check generated files in: {output_directory}")
    print(f"Check reports in: {settings.reports_dir}")
    print(f"Check persisted runs in: {settings.database_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
