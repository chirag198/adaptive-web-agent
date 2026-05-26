"""Playwright-backed browser automation engine."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.utils.helpers import sha256_hex
from src.utils.logging import get_logger

if TYPE_CHECKING:
    from playwright.async_api import Browser, BrowserContext, Page, Playwright

logger = get_logger(__name__)


class BrowserPool:
    """Single shared Playwright instance + per-session contexts."""

    def __init__(self) -> None:
        self._playwright: "Playwright | None" = None
        self._browser: "Browser | None" = None

    async def start(self) -> None:
        if self._playwright is not None:
            return
        from playwright.async_api import async_playwright

        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=True)

    async def stop(self) -> None:
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        self._browser = None
        self._playwright = None

    async def new_context(self, viewport: dict | None = None) -> "BrowserContext":
        await self.start()
        assert self._browser is not None
        return await self._browser.new_context(viewport=viewport or {"width": 1920, "height": 1080})


class AutomationEngine:
    """Form analysis + field interaction."""

    def __init__(self, pool: BrowserPool | None = None):
        self.pool = pool or BrowserPool()

    async def analyze_form(self, page: "Page") -> dict[str, Any]:
        """Extract structured form definition without sending the full DOM to the LLM."""
        fields = await page.evaluate(
            """() => {
              const fields = [];
              for (const el of document.querySelectorAll('input, select, textarea')) {
                if (el.type === 'hidden' || el.disabled) continue;
                const labelEl = el.labels?.[0] ||
                  document.querySelector(`label[for='${el.id}']`);
                fields.push({
                  selector: el.id ? `#${el.id}` : (el.name ? `[name='${el.name}']` : el.tagName.toLowerCase()),
                  name: el.name || el.id,
                  type: el.tagName.toLowerCase() === 'select' ? 'select' :
                        el.tagName.toLowerCase() === 'textarea' ? 'textarea' : (el.type || 'text'),
                  label: labelEl ? labelEl.textContent.trim() : (el.placeholder || el.getAttribute('aria-label') || ''),
                  placeholder: el.placeholder || '',
                  required: el.required || false,
                  max_length: el.maxLength > 0 ? el.maxLength : null,
                  validation_pattern: el.pattern || null,
                  options: el.tagName.toLowerCase() === 'select'
                    ? Array.from(el.options).map(o => ({value: o.value, label: o.text}))
                    : null,
                });
              }
              const submit = document.querySelector('button[type=submit], input[type=submit]');
              return {
                fields,
                submit_button: submit ? {
                  selector: submit.id ? `#${submit.id}` :
                    (submit.name ? `[name='${submit.name}']` : 'button[type=submit]'),
                  text: submit.innerText || submit.value || 'Submit'
                } : null,
                url: location.href,
              };
            }"""
        )
        fields["structure_hash"] = sha256_hex(
            ",".join(f"{f['name']}:{f['type']}" for f in fields["fields"])
        )
        return fields

    async def fill_field(self, page: "Page", selector: str, value: str, *, field_type: str = "text") -> None:
        if field_type == "select":
            await page.select_option(selector, value)
        elif field_type in {"checkbox", "radio"}:
            if value in ("true", "1", "yes", "on"):
                await page.check(selector)
            else:
                await page.uncheck(selector)
        else:
            await page.fill(selector, value)

    async def click(self, page: "Page", selector: str) -> None:
        await page.click(selector)

    async def goto(self, page: "Page", url: str) -> None:
        await page.goto(url, wait_until="domcontentloaded")

    async def screenshot_element(self, page: "Page", selector: str) -> bytes:
        return await page.locator(selector).screenshot()

    async def replay_sequence(self, page: "Page", steps: list[dict], params: dict[str, str]) -> bool:
        """Replay a cached action sequence with parameter substitution."""
        for step in steps:
            action = step.get("action")
            sel = step.get("selector", "")
            value = step.get("value", "")
            # Substitute {placeholders}
            if isinstance(value, str):
                for k, v in params.items():
                    value = value.replace("{" + k + "}", str(v))
            try:
                if action == "click":
                    await page.click(sel)
                elif action == "fill":
                    await page.fill(sel, value)
                elif action == "select":
                    await page.select_option(sel, value)
                elif action == "wait_for":
                    await page.wait_for_selector(sel, timeout=step.get("timeout_ms", 5000))
                elif action == "goto":
                    await page.goto(value or sel)
            except Exception as e:
                logger.warning("replay_step_failed", step=step, error=str(e))
                return False
            wait = step.get("wait_ms", 0)
            if wait:
                await page.wait_for_timeout(wait)
        return True
