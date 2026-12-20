"""Browser tests for flow recording and deterministic replay."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading

import pytest

from adapters.playwright.recorder import FlowRecorder
from adapters.playwright.replayer import replay_flow
from domain.web_flow import FlowStep, WebFlow, url_state

LOGIN_HTML = """
<!doctype html>
<html>
<head><title>Login Page</title></head>
<body>
  <h1>Login</h1>
  <form id="login-form" onsubmit="return false">
    <label for="email">Email</label>
    <input id="email" name="email" type="email" placeholder="Email">
    <label for="password">Password</label>
    <input id="password" name="password" type="password" placeholder="Password">
    <label><input type="checkbox" id="remember" name="remember"> Remember me</label>
    <label for="role">Role</label>
    <select id="role" name="role">
      <option value="user">User</option>
      <option value="admin">Admin</option>
    </select>
    <input type="submit" id="login-btn" data-testid="login-button" value="Sign in" onclick="doLogin()">
  </form>
  <div id="error"></div>
  <script>
    function doLogin() {
      const email = document.getElementById('email').value;
      const password = document.getElementById('password').value;
      if (email === 'user@example.com' && password === 'secret123') {
        window.location.href = '/dashboard';
      } else {
        document.getElementById('error').textContent = 'Invalid credentials';
      }
    }
  </script>
</body>
</html>
"""

DASHBOARD_HTML = """
<!doctype html>
<html>
<head><title>Dashboard</title></head>
<body><h1>Welcome</h1><p id="welcome">Welcome, user@example.com</p></body>
</html>
"""

FALLBACK_HTML = """
<!doctype html>
<html>
<head><title>Fallback Selectors</title></head>
<body>
  <div id="wrap">
    <div class="row"><div class="cell">A</div></div>
    <div class="row"><div class="cell">B</div></div>
  </div>
</body>
</html>
"""

ENTER_HTML = """
<!doctype html>
<html>
<head><title>Enter Form</title></head>
<body>
  <form id="search-form" onsubmit="event.preventDefault(); window.location.href='/result?q=' + encodeURIComponent(document.getElementById('q').value);">
    <label for="q">Query</label>
    <input id="q" name="q" type="text">
    <button type="submit">Go</button>
  </form>
</body>
</html>
"""

RESULT_HTML = """
<!doctype html>
<html>
<head><title>Result</title></head>
<body><h1>Result</h1><div id="value"></div></body>
</html>
"""

RELOAD_FIRST_HTML = """
<!doctype html>
<html>
<head><title>Accepted</title></head>
<body>
  <button id="go" onclick="window.__clicked = true">Continue</button>
  <script>setTimeout(() => window.location.reload(), 2500);</script>
</body>
</html>
"""

RELOAD_FINAL_HTML = """
<!doctype html>
<html>
<head><title>Ready</title></head>
<body>
  <button id="go" onclick="window.location.href='/done'">Continue</button>
</body>
</html>
"""

DONE_HTML = """
<!doctype html>
<html>
<head><title>Done</title></head>
<body><h1>Done</h1></body>
</html>
"""


@pytest.fixture()
def site_url():
    reload_hits = {"challenge": 0}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            status = 200
            if self.path.startswith("/dashboard"):
                body = DASHBOARD_HTML
            elif self.path.startswith("/result"):
                body = RESULT_HTML
            elif self.path.startswith("/enter"):
                body = ENTER_HTML
            elif self.path.startswith("/fallback"):
                body = FALLBACK_HTML
            elif self.path.startswith("/challenge"):
                reload_hits["challenge"] += 1
                if reload_hits["challenge"] == 1:
                    status = 202
                    body = RELOAD_FIRST_HTML
                else:
                    body = RELOAD_FINAL_HTML
            elif self.path.startswith("/done"):
                body = DONE_HTML
            else:
                body = LOGIN_HTML

            encoded = body.encode("utf-8")
            self.send_response(status)
            self.send_header(
                "Content-Type", "text/html; charset=utf-8"
            )
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def log_message(self, format, *args):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(
        target=server.serve_forever,
        daemon=True,
    )
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()


def test_flow_step_rejects_negative_wait():
    with pytest.raises(ValueError):
        FlowStep(
            step_id=1,
            action="click",
            selector={"kind": "css", "value": "#a"},
            wait_ms=-1,
        )


def test_url_state_ignores_query_and_keeps_fragment():
    assert url_state("http://example.com/login?next=1") == "/login"
    assert (
        url_state("http://example.com/app#/settings")
        == "/app#/settings"
    )


def test_flow_step_validates_required_fields():
    with pytest.raises(ValueError):
        FlowStep(step_id=1, action="navigate")
    with pytest.raises(ValueError):
        FlowStep(step_id=1, action="click")
    with pytest.raises(ValueError):
        FlowStep(step_id=1, action="press")
    with pytest.raises(ValueError):
        FlowStep(step_id=1, action="fill", selector={"kind": "css", "value": "#a"})


def test_web_flow_rejects_non_http_url():
    with pytest.raises(ValueError):
        WebFlow(name="bad", start_url="javascript:alert(1)", steps=[])


def test_record_and_replay_flow_with_secret_masking(site_url, tmp_path):
    recorder = FlowRecorder(
        f"{site_url}/login",
        "login",
        headless=True,
    )
    recorder.start()
    try:
        page = recorder.page
        page.locator("#email").click()
        page.keyboard.type("user@example.com")
        page.keyboard.press("Tab")
        page.locator("#password").click()
        page.keyboard.type("secret123")
        page.keyboard.press("Tab")
        page.select_option("#role", "admin")
        page.locator("#remember").check()
        page.locator('[data-testid="login-button"]').click()
        recorder.pump(300)
        flow = recorder.build_flow()
    finally:
        recorder.close()

    actions = [step.action for step in flow.steps]
    assert actions == ["fill", "fill", "select", "check", "click"]
    assert flow.steps[0].value == "user@example.com"
    assert flow.steps[1].secret == "password"
    assert flow.steps[1].value == ""
    assert flow.steps[2].value == "admin"
    assert flow.steps[3].action == "check"
    assert flow.steps[4].selector == {
        "kind": "testid",
        "value": "login-button",
    }
    assert flow.final_path == "/dashboard"
    assert "secret123" not in flow.model_dump_json()

    result = replay_flow(
        flow,
        headless=True,
        timeout_ms=10_000,
        secret_overrides={"password": "secret123"},
        screenshot_dir=tmp_path,
        prompt_secrets=False,
    )

    assert result.success is True, result.error
    assert [s.status for s in result.steps] == ["passed"] * 5
    assert result.final_url is not None
    assert result.final_url.endswith("/dashboard")


def test_replay_stops_on_missing_locator_and_takes_screenshot(
    site_url,
    tmp_path,
):
    flow = WebFlow(
        name="broken",
        start_url=f"{site_url}/login",
        steps=[
            FlowStep(
                step_id=1,
                action="click",
                selector={"kind": "css", "value": "#does-not-exist"},
                page_path="/login",
                page_url=f"{site_url}/login",
                description="Click missing button",
            )
        ],
        final_path="/login",
    )

    result = replay_flow(
        flow,
        headless=True,
        timeout_ms=1_000,
        screenshot_dir=tmp_path,
        prompt_secrets=False,
    )

    assert result.success is False
    assert result.steps[0].status == "failed"
    assert "does-not-exist" in (result.steps[0].error or "")
    assert result.screenshot is not None
    assert Path(result.screenshot).exists()


def test_record_and_replay_enter_submission(site_url):
    recorder = FlowRecorder(
        f"{site_url}/enter",
        "enter_flow",
        headless=True,
    )
    recorder.start()
    try:
        page = recorder.page
        page.locator("#q").click()
        page.keyboard.type("hello world")
        page.keyboard.press("Enter")
        recorder.pump(300)
        flow = recorder.build_flow()
    finally:
        recorder.close()

    actions = [step.action for step in flow.steps]
    assert "fill" in actions
    assert "press" in actions
    assert actions.index("fill") < actions.index("press")
    assert flow.final_path == "/result"

    result = replay_flow(
        flow,
        headless=True,
        timeout_ms=10_000,
        prompt_secrets=False,
    )
    assert result.success is True, result.error
    assert result.final_url is not None
    assert result.final_url.startswith(f"{site_url}/result")


def test_replay_applies_step_wait(site_url):
    flow = WebFlow(
        name="wait",
        start_url=f"{site_url}/login",
        steps=[
            FlowStep(
                step_id=1,
                action="click",
                selector={"kind": "css", "value": "#login-btn"},
                page_path="/login",
                page_url=f"{site_url}/login",
                label="Sign in",
                wait_ms=80,
            )
        ],
        final_path="/login",
    )

    result = replay_flow(
        flow,
        headless=True,
        timeout_ms=10_000,
        prompt_secrets=False,
    )

    assert result.success is True, result.error
    assert result.steps[0].duration_ms >= 70


def test_recorder_ignores_programmatic_clicks(site_url):
    recorder = FlowRecorder(
        f"{site_url}/login",
        "programmatic",
        headless=True,
    )
    recorder.start()
    try:
        page = recorder.page
        page.evaluate("document.getElementById('login-btn').click()")
        recorder.pump(200)
        flow = recorder.build_flow()
    finally:
        recorder.close()

    assert flow.steps == []


def test_recorder_fallback_css_selector_is_unique(site_url):
    recorder = FlowRecorder(
        f"{site_url}/fallback",
        "fallback",
        headless=True,
    )
    recorder.start()
    try:
        page = recorder.page
        page.locator(".cell").nth(1).click()
        recorder.pump(200)
        flow = recorder.build_flow()
    finally:
        recorder.close()

    assert [step.action for step in flow.steps] == ["click"]
    selector = flow.steps[0].selector
    assert selector is not None
    assert selector["kind"] == "css"
    assert selector["value"] == "#wrap > div:nth-of-type(2) > div"

    result = replay_flow(
        flow,
        headless=True,
        timeout_ms=10_000,
        prompt_secrets=False,
    )
    assert result.success is True, result.error
    assert result.steps[0].status == "passed"


def test_replay_waits_for_accepted_page_reload(site_url):
    flow = WebFlow(
        name="accepted_reload",
        start_url=f"{site_url}/challenge",
        steps=[
            FlowStep(
                step_id=1,
                action="click",
                selector={"kind": "css", "value": "#go"},
                page_path="/challenge",
                page_url=f"{site_url}/challenge",
                label="Continue",
            )
        ],
        final_path="/done",
    )

    result = replay_flow(
        flow,
        headless=True,
        timeout_ms=10_000,
        prompt_secrets=False,
    )

    assert result.success is True, result.error
    assert result.final_url is not None
    assert result.final_url.endswith("/done")
