"""Headed Playwright recorder that captures deterministic user flow steps."""

from __future__ import annotations

import time
from typing import Any, Callable
from urllib.parse import urlparse

from playwright.sync_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    sync_playwright,
)

from app.core.logging import get_logger
from domain.web_flow import FlowStep, WebFlow, url_state

logger = get_logger(__name__)

StepCallback = Callable[[FlowStep], None]

DEFAULT_VIEWPORT = {"width": 1440, "height": 900}

RECORDER_INIT_SCRIPT = r"""
(() => {
  if (window.top !== window) return;
  if (window.__qaRecorderInstalled) return;
  window.__qaRecorderInstalled = true;

  const send = (payload) => {
    try {
      if (typeof window.__qaRecordEvent === "function") {
        window.__qaRecordEvent(payload);
      }
    } catch (err) {}
  };

  const clean = (value) => String(value || "").replace(/\s+/g, " ").trim();

  const escapeAttr = (value) =>
    String(value).replace(/\\/g, "\\\\").replace(/"/g, '\\"');

  const cssEscape = (value) => {
    if (window.CSS && typeof window.CSS.escape === "function") {
      return window.CSS.escape(value);
    }
    return String(value).replace(/[^a-zA-Z0-9_-]/g, (ch) => "\\" + ch);
  };

  const isUniqueCss = (selector) => {
    try {
      return document.querySelectorAll(selector).length === 1;
    } catch (err) {
      return false;
    }
  };

  const labelText = (el) => {
    if (!el) return "";
    if (el.id) {
      const labels = Array.from(document.querySelectorAll("label")).filter(
        (label) => label.htmlFor === el.id
      );
      const text = clean(labels.map((label) => label.textContent || "").join(" "));
      if (text) return text;
    }
    const parentLabel = el.closest ? el.closest("label") : null;
    if (parentLabel) {
      const clone = parentLabel.cloneNode(true);
      clone.querySelectorAll("input, textarea, select, button").forEach((node) => node.remove());
      const text = clean(clone.textContent || "");
      if (text) return text;
    }
    return "";
  };

  const accessibleName = (el) => {
    if (!el) return "";
    const aria = clean(el.getAttribute("aria-label"));
    if (aria) return aria;
    const labelledBy = el.getAttribute("aria-labelledby");
    if (labelledBy) {
      const text = clean(
        labelledBy
          .split(/\s+/)
          .map((id) => {
            const node = document.getElementById(id);
            return node ? node.textContent : "";
          })
          .join(" ")
      );
      if (text) return text;
    }
    const label = labelText(el);
    if (label) return label;
    if (el.matches && el.matches('input[type="submit"], input[type="button"], input[type="reset"]')) {
      const value = clean(el.value);
      if (value) return value;
    }
    const alt = clean(el.getAttribute("alt"));
    if (alt) return alt;
    const text = clean(el.innerText || el.textContent || "");
    if (text && text.length <= 100) return text;
    const title = clean(el.getAttribute("title"));
    if (title) return title;
    const placeholder = clean(el.getAttribute("placeholder"));
    if (placeholder) return placeholder;
    return "";
  };

  const getRole = (el) => {
    if (!el || el.nodeType !== 1) return "";
    const explicit = clean(el.getAttribute("role"));
    if (explicit) return explicit.split(/\s+/)[0].toLowerCase();
    const tag = el.tagName.toLowerCase();
    if (tag === "button") return "button";
    if (tag === "summary") return "button";
    if (tag === "a" && el.hasAttribute("href")) return "link";
    if (tag === "textarea") return "textbox";
    if (tag === "select") return "combobox";
    if (tag === "input") {
      const type = (el.getAttribute("type") || "text").toLowerCase();
      if (["button", "submit", "reset", "image"].includes(type)) return "button";
      if (type === "checkbox") return "checkbox";
      if (type === "radio") return "radio";
      if (type === "search") return "searchbox";
      if (type === "number") return "spinbutton";
      if (["text", "email", "tel", "url", "password"].includes(type)) return "textbox";
    }
    return "";
  };

  const roleCandidates = (role) => {
    switch (role) {
      case "button":
        return Array.from(document.querySelectorAll('button, input[type="button"], input[type="submit"], input[type="reset"], input[type="image"], summary, [role="button"]'));
      case "link":
        return Array.from(document.querySelectorAll('a[href], [role="link"]'));
      case "textbox":
        return Array.from(document.querySelectorAll("input, textarea, [role='textbox']")).filter((el) => getRole(el) === "textbox");
      case "searchbox":
        return Array.from(document.querySelectorAll('input[type="search"], [role="searchbox"]'));
      case "checkbox":
        return Array.from(document.querySelectorAll('input[type="checkbox"], [role="checkbox"]'));
      case "radio":
        return Array.from(document.querySelectorAll('input[type="radio"], [role="radio"]'));
      case "combobox":
        return Array.from(document.querySelectorAll('select, [role="combobox"]'));
      case "tab":
        return Array.from(document.querySelectorAll('[role="tab"]'));
      case "menuitem":
        return Array.from(document.querySelectorAll('[role="menuitem"]'));
      default:
        return Array.from(document.querySelectorAll("[role]")).filter((el) => getRole(el) === role);
    }
  };

  const buildSelector = (el) => {
    if (!el || el.nodeType !== 1) return null;

    const testId = el.getAttribute("data-testid");
    if (testId && testId.trim()) {
      const candidate = `[data-testid="${escapeAttr(testId.trim())}"]`;
      if (isUniqueCss(candidate)) {
        return { kind: "testid", value: testId.trim() };
      }
    }

    for (const attr of ["data-test", "data-cy", "data-qa"]) {
      const value = el.getAttribute(attr);
      if (value && value.trim()) {
        const css = `[${attr}="${escapeAttr(value.trim())}"]`;
        if (isUniqueCss(css)) return { kind: "css", value: css };
      }
    }

    if (el.id && el.id.trim()) {
      const css = `#${cssEscape(el.id.trim())}`;
      if (isUniqueCss(css)) return { kind: "css", value: css };
    }

    const name = el.getAttribute("name");
    if (name && name.trim()) {
      let css = `[name="${escapeAttr(name.trim())}"]`;
      if (!isUniqueCss(css)) {
        css = `${el.tagName.toLowerCase()}[name="${escapeAttr(name.trim())}"]`;
      }
      if (isUniqueCss(css)) return { kind: "css", value: css };
    }

    const ariaLabel = el.getAttribute("aria-label");
    if (ariaLabel && ariaLabel.trim()) {
      const css = `[aria-label="${escapeAttr(ariaLabel.trim())}"]`;
      if (isUniqueCss(css)) return { kind: "css", value: css };
    }

    const placeholder = el.getAttribute("placeholder");
    if (placeholder && placeholder.trim()) {
      const css = `[placeholder="${escapeAttr(placeholder.trim())}"]`;
      if (isUniqueCss(css)) return { kind: "css", value: css };
    }

    const label = labelText(el);
    if (label) {
      const matchingLabels = Array.from(document.querySelectorAll("label")).filter((node) => {
        const clone = node.cloneNode(true);
        clone.querySelectorAll("input, textarea, select, button").forEach((child) => child.remove());
        return clean(clone.textContent || "") === label;
      });
      if (matchingLabels.length === 1) {
        return { kind: "label", value: label };
      }
    }

    const role = getRole(el);
    const accessible = accessibleName(el);
    if (role && accessible && accessible.length <= 100) {
      const matches = roleCandidates(role).filter((node) => accessibleName(node) === accessible);
      if (matches.length === 1 && matches[0] === el) {
        return { kind: "role", role, name: accessible };
      }
    }

    const parts = [];
    let node = el;
    while (node && node.nodeType === 1 && node !== document.documentElement) {
      let part = node.tagName.toLowerCase();
      if (node.id && isUniqueCss(`#${cssEscape(node.id)}`)) {
        parts.unshift(`#${cssEscape(node.id)}`);
        break;
      }
      let nth = 1;
      let total = 1;
      let sibling = node.previousElementSibling;
      while (sibling) {
        if (sibling.tagName === node.tagName) {
          nth += 1;
          total += 1;
        }
        sibling = sibling.previousElementSibling;
      }
      sibling = node.nextElementSibling;
      while (sibling) {
        if (sibling.tagName === node.tagName) total += 1;
        sibling = sibling.nextElementSibling;
      }
      if (total > 1) part += `:nth-of-type(${nth})`;
      parts.unshift(part);
      if (node === document.body) break;
      node = node.parentElement;
    }
    return { kind: "css", value: parts.join(" > ") };
  };

  const detectSecret = (el) => {
    const type = (el.getAttribute("type") || "").toLowerCase();
    const autocomplete = (el.getAttribute("autocomplete") || "").toLowerCase();
    const hint = [
      el.getAttribute("name") || "",
      el.id || "",
      el.getAttribute("placeholder") || "",
    ].join(" ").toLowerCase();
    if (autocomplete.includes("one-time-code") || /\b(otp|passcode|2fa|mfa|verification code)\b/.test(hint)) {
      return "otp";
    }
    if (type === "password") return "password";
    return "";
  };

  const isTextField = (el) => {
    if (!el || el.nodeType !== 1) return false;
    if (el.tagName === "TEXTAREA") return true;
    if (el.isContentEditable) return true;
    if (el.tagName !== "INPUT") return false;
    const type = (el.getAttribute("type") || "text").toLowerCase();
    return ["text", "email", "password", "search", "tel", "url", "number"].includes(type);
  };

  const eventMeta = (el) => ({
    selector: buildSelector(el),
    label: accessibleName(el),
    url: location.href,
    title: document.title,
    tag: el.tagName.toLowerCase(),
  });

  const CLICKABLE = 'button, a[href], [role="button"], [role="link"], [role="tab"], [role="menuitem"], [role="checkbox"], [role="radio"], [role="switch"], summary, input[type="button"], input[type="submit"], input[type="reset"], input[type="image"]';

  const resolveClickTarget = (target) => {
    if (!(target instanceof Element)) return null;
    const interactive = target.closest(CLICKABLE);
    if (interactive) return interactive;
    if (target.closest("label, input, textarea, select, option")) return null;
    if (target === document.body || target === document.documentElement) return null;
    return target;
  };

  let pendingPress = null;
  let pendingTimer = null;
  let suppressClickUntil = 0;
  const flushPendingPress = () => {
    if (pendingTimer) {
      clearTimeout(pendingTimer);
      pendingTimer = null;
    }
    if (pendingPress) {
      const payload = pendingPress;
      pendingPress = null;
      send(payload);
    }
  };

  document.addEventListener(
    "click",
    (event) => {
      if (!event.isTrusted) return;
      if (event.detail === 0 && Date.now() <= suppressClickUntil) return;
      const target = resolveClickTarget(event.target);
      if (!target) return;
      if (target.matches('input, select, textarea')) {
        if (target.tagName.toLowerCase() !== "input") return;
        const inputType = (target.getAttribute("type") || "text").toLowerCase();
        if (!["button", "submit", "reset", "image"].includes(inputType)) return;
      }
      const meta = eventMeta(target);
      if (!meta.selector) return;
      send({ type: "click", ...meta });
    },
    true
  );

  document.addEventListener(
    "submit",
    () => {
      flushPendingPress();
    },
    true
  );

  document.addEventListener(
    "change",
    (event) => {
      const el = event.target;
      if (!(el instanceof Element)) return;
      const meta = eventMeta(el);
      if (!meta.selector) return;

      if (el.matches('input[type="checkbox"]')) {
        send({ type: el.checked ? "check" : "uncheck", ...meta });
        return;
      }
      if (el.matches('input[type="radio"]')) {
        send({ type: "check", ...meta });
        return;
      }
      if (el.tagName === "SELECT") {
        const option = el.options[el.selectedIndex];
        send({
          type: "select",
          value: el.value,
          option_label: option ? clean(option.textContent || "") : "",
          ...meta,
        });
        return;
      }
      if (isTextField(el)) {
        const secret = detectSecret(el);
        const value = el.isContentEditable ? clean(el.innerText || "") : String(el.value || "");
        send({
          type: "fill",
          value: secret ? "" : value,
          secret: secret,
          ...meta,
        });
        flushPendingPress();
      }
    },
    true
  );

  document.addEventListener(
    "keydown",
    (event) => {
      const key = event.key;
      if (key !== "Enter" && key !== "Escape") return;
      const active = document.activeElement instanceof Element ? document.activeElement : null;

      if (key === "Enter" && active && isTextField(active)) {
        const meta = eventMeta(active);
        if (!meta.selector) return;
        pendingPress = { type: "press", key: "Enter", ...meta };
        suppressClickUntil = Date.now() + 150;
        pendingTimer = setTimeout(flushPendingPress, 0);
        return;
      }

      if (key === "Enter" && active && active.matches(CLICKABLE)) {
        return;
      }

      send({
        type: "press",
        key: key,
        selector: active && active !== document.body ? buildSelector(active) : null,
        label: active ? accessibleName(active) : "",
        url: location.href,
        title: document.title,
      });
    },
    true
  );
})();
"""


class FlowRecorder:
    """Owns a headed Chromium page and records user actions into FlowSteps."""

    def __init__(
        self,
        start_url: str,
        flow_name: str,
        *,
        headless: bool = False,
        timeout_ms: int = 30_000,
        viewport: dict[str, int] | None = None,
        on_step: StepCallback | None = None,
    ) -> None:
        parsed = urlparse(start_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("Start URL must be an absolute http(s) URL.")

        self.start_url = start_url
        self.flow_name = flow_name.strip()
        if not self.flow_name:
            raise ValueError("Flow name cannot be empty.")
        self.headless = headless
        self.timeout_ms = timeout_ms
        self.viewport = viewport or dict(DEFAULT_VIEWPORT)
        self.on_step = on_step

        self.steps: list[FlowStep] = []
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None
        self._recording = False
        self._last_url = start_url
        self._last_title = ""
        self._last_action_time = 0.0

    @property
    def page(self) -> Page:
        if self._page is None:
            raise RuntimeError("Recorder has not been started.")
        return self._page

    @property
    def last_url(self) -> str:
        return self._last_url

    @property
    def last_title(self) -> str:
        return self._last_title

    def start(self) -> "FlowRecorder":
        self._playwright = sync_playwright().start()
        try:
            self._browser = self._playwright.chromium.launch(
                headless=self.headless
            )
            self._context = self._browser.new_context(
                viewport=self.viewport,
            )
            self._context.expose_binding(
                "__qaRecordEvent",
                self._on_record_event,
            )
            self._context.add_init_script(RECORDER_INIT_SCRIPT)

            self._page = self._context.new_page()
            self._page.on("framenavigated", self._on_frame_navigated)
            self._page.goto(
                self.start_url,
                wait_until="domcontentloaded",
                timeout=self.timeout_ms,
            )
            self._last_url = self._page.url
            try:
                self._last_title = self._page.title()
            except Exception:
                self._last_title = ""
            self._recording = True
            return self
        except Exception:
            self.close()
            raise

    def _on_frame_navigated(self, frame: Any) -> None:
        page = self._page
        if page is None or frame != page.main_frame or not self._recording:
            return

        url = frame.url
        if not url or url == "about:blank":
            return

        self._last_url = url
        try:
            self._last_title = frame.title()
        except Exception:
            pass

    def _on_record_event(self, source: Any, payload: Any) -> None:
        if not self._recording or not isinstance(payload, dict):
            return

        action = str(payload.get("type") or "").strip().lower()
        if action not in {
            "click",
            "fill",
            "select",
            "check",
            "uncheck",
            "press",
        }:
            return

        selector = payload.get("selector")
        if action == "press":
            key = str(payload.get("key") or "").strip()
            if not key:
                return
        else:
            if not isinstance(selector, dict) or not selector:
                return
            key = None

        url = str(payload.get("url") or self._last_url)
        page_path = url_state(url)

        secret = payload.get("secret") or None
        value: str | None = None
        if action in {"fill", "select"}:
            raw_value = payload.get("value")
            if secret:
                value = ""
            elif raw_value is None:
                value = ""
            else:
                value = str(raw_value)

        label = str(payload.get("label") or "").strip()
        try:
            step = FlowStep(
                step_id=len(self.steps) + 1,
                action=action,
                selector=selector if isinstance(selector, dict) else None,
                value=value,
                option_label=(
                    str(payload.get("option_label") or "") or None
                ),
                secret=secret,
                key=key,
                page_path=page_path,
                page_url=url,
                label=label,
                description="",
            )
        except Exception as exc:
            logger.warning("Ignoring invalid recorded event: %s", exc)
            return

        step.description = step.describe()
        self.steps.append(step)
        self._last_url = url
        self._last_action_time = time.time()

        logger.info("Recorded step %d: %s", step.step_id, step.description)
        if self.on_step is not None:
            self.on_step(step)

    def pump(self, milliseconds: int = 150) -> None:
        """Keep Playwright's event loop pumping while the user interacts."""

        page = self._page
        if page is None or page.is_closed():
            return
        page.wait_for_timeout(milliseconds)

    def wait_until_user_finishes(
        self,
        poll_ms: int = 150,
    ) -> None:
        """Pump events until the browser window closes or Ctrl+C is pressed."""

        page = self._page
        browser = self._browser
        if page is None:
            return

        try:
            while browser is not None and browser.is_connected():
                if page.is_closed():
                    break
                self.pump(poll_ms)
        except KeyboardInterrupt:
            logger.info("Recording stopped from keyboard.")
        except Exception as exc:
            logger.info("Recording stopped because browser closed: %s", exc)

    def build_flow(self) -> WebFlow:
        final_url = self._last_url
        final_title = self._last_title

        page = self._page
        if page is not None and not page.is_closed():
            try:
                final_url = page.url
                final_title = page.title()
            except Exception:
                pass

        return WebFlow(
            name=self.flow_name,
            start_url=self.start_url,
            steps=list(self.steps),
            final_url=final_url,
            final_path=url_state(final_url),
            final_title=final_title or None,
            viewport=dict(self.viewport),
        )

    def close(self) -> None:
        self._recording = False
        if self._browser is not None:
            try:
                self._browser.close()
            except Exception:
                pass
            self._browser = None
        if self._playwright is not None:
            try:
                self._playwright.stop()
            except Exception:
                pass
            self._playwright = None
        self._context = None
        self._page = None

    def __enter__(self) -> "FlowRecorder":
        return self.start()

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


def record_flow(
    start_url: str,
    flow_name: str,
    *,
    headless: bool = False,
    timeout_ms: int = 30_000,
    on_step: StepCallback | None = None,
) -> WebFlow:
    """Open a headed browser, record until it closes, and return the flow."""

    recorder = FlowRecorder(
        start_url,
        flow_name,
        headless=headless,
        timeout_ms=timeout_ms,
        on_step=on_step,
    )
    recorder.start()
    try:
        recorder.wait_until_user_finishes()
        return recorder.build_flow()
    finally:
        recorder.close()
