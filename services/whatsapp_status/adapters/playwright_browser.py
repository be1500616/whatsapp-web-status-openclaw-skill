"""
Playwright implementation of BrowserSession port.

Supports connect_over_cdp (existing Chrome) or launch (headless/headed).
"""

import logging
from pathlib import Path
from typing import Optional

from services.whatsapp_status.config import config
from services.whatsapp_status.ports.browser import BrowserSession

logger = logging.getLogger(__name__)


def _playwright():
    """Lazy import so package can load without Playwright installed."""
    from playwright.sync_api import sync_playwright
    return sync_playwright


class PlaywrightBrowserSession(BrowserSession):
    """Playwright-based browser session for WhatsApp Web."""

    def __init__(self) -> None:
        self._playwright = None
        self._browser = None
        self._context = None
        self._page = None
        self._persistent_context = None

    def _ensure_page(self):
        if self._page is None:
            raise RuntimeError("Browser session not started; call start() first")
        return self._page

    @staticmethod
    def _chrome_user_agent() -> str:
        return (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36"
        )

    def _select_whatsapp_page(self):
        pages = list(self._context.pages) if self._context else []
        for page in pages:
            if "web.whatsapp.com" in (page.url or "").lower():
                return page
        return pages[0] if pages else self._context.new_page()

    def _apply_page_defaults(self, page) -> None:
        page.set_default_timeout(config.page_load_timeout_ms)
        page.add_init_script(
            """
            Object.defineProperty(navigator, 'webdriver', {
              get: () => undefined
            });
            """
        )

    def start(self) -> None:
        """Start browser: connect via CDP or launch."""
        sync_playwright = _playwright()
        self._playwright = sync_playwright().start()
        if config.browser_mode == "connect":
            self._browser = self._playwright.chromium.connect_over_cdp(config.cdp_url)
            logger.info("Connected to Chrome at %s", config.cdp_url)
            if self._browser.contexts:
                self._context = self._browser.contexts[0]
            else:
                self._context = self._browser.new_context(
                    user_agent=self._chrome_user_agent(),
                )
        else:
            launch_kwargs = {
                "user_data_dir": str(config.browser_profile_dir),
                "headless": config.headless,
                "args": [
                    "--disable-blink-features=AutomationControlled",
                    "--disable-dev-shm-usage",
                    "--no-first-run",
                    "--no-default-browser-check",
                ],
                "user_agent": self._chrome_user_agent(),
                "viewport": {"width": 1440, "height": 900},
                "locale": "en-GB",
                "timezone_id": "Asia/Kolkata",
            }
            if config.browser_channel != "chromium":
                launch_kwargs["channel"] = config.browser_channel
            self._persistent_context = self._playwright.chromium.launch_persistent_context(**launch_kwargs)
            self._context = self._persistent_context
            logger.info(
                "Launched persistent browser (headless=%s, channel=%s, profile=%s)",
                config.headless,
                config.browser_channel,
                config.browser_profile_dir,
            )
            try:
                self._context.set_extra_http_headers(
                    {
                        "Accept-Language": "en-GB,en-US;q=0.9,en;q=0.8",
                        "sec-ch-ua": '"Google Chrome";v="146", "Chromium";v="146", "Not.A/Brand";v="24"',
                        "sec-ch-ua-mobile": "?0",
                        "sec-ch-ua-platform": '"macOS"',
                    }
                )
            except Exception:
                logger.debug("Could not set extra HTTP headers on persistent context", exc_info=True)

        self._page = self._select_whatsapp_page()
        self._apply_page_defaults(self._page)

    def get_url(self) -> str:
        page = self._ensure_page()
        return page.url or ""

    def navigate(self, url: str, wait_until: str = "domcontentloaded") -> None:
        page = self._ensure_page()
        page.goto(url, wait_until=wait_until)

    def click(self, selector: str, timeout_ms: Optional[int] = None) -> None:
        page = self._ensure_page()
        page.locator(selector).first.click(timeout=timeout_ms, no_wait_after=True)

    def fill(self, selector: str, text: str, timeout_ms: Optional[int] = None) -> None:
        page = self._ensure_page()
        page.fill(selector, text, timeout=timeout_ms)

    def type_text(self, text: str) -> None:
        """Type text via keyboard (for contenteditable that don't respond to fill)."""
        page = self._ensure_page()
        page.keyboard.type(text, delay=30)

    def set_input_files(self, selector: str, path: Path, timeout_ms: Optional[int] = None) -> None:
        page = self._ensure_page()
        page.set_input_files(selector, str(path), timeout=timeout_ms)

    def set_input_files_via_file_chooser(
        self, input_selector: str, path: Path, timeout_ms: Optional[int] = None
    ) -> None:
        """Intercept file chooser when it opens from clicking the input, set path from CLI."""
        page = self._ensure_page()
        timeout = timeout_ms or 15000
        with page.expect_file_chooser(timeout=timeout) as fc_info:
            # File inputs are often hidden (opacity 0); force=True to click without visibility
            page.locator(input_selector).first.click(timeout=timeout, force=True)
        fc_info.value.set_files(str(path))

    def wait_for_selector(
        self,
        selector: str,
        state: str = "visible",
        timeout_ms: Optional[int] = None,
    ) -> bool:
        page = self._ensure_page()
        page.wait_for_selector(selector, state=state, timeout=timeout_ms)
        return True

    def is_visible(self, selector: str, timeout_ms: Optional[int] = None) -> bool:
        page = self._ensure_page()
        try:
            el = page.wait_for_selector(selector, state="visible", timeout=timeout_ms or 5000)
            return el is not None
        except Exception:
            return False

    def evaluate(self, expression: str) -> object:
        page = self._ensure_page()
        return page.evaluate(expression)

    def screenshot_selector(
        self, selector: str, path: Path, timeout_ms: Optional[int] = None
    ) -> None:
        page = self._ensure_page()
        locator = page.locator(selector).first
        locator.wait_for(state="visible", timeout=timeout_ms or 10000)
        locator.screenshot(path=str(path))

    def screenshot_page(self, path: Path) -> None:
        page = self._ensure_page()
        page.screenshot(path=str(path))

    def close(self) -> None:
        if self._persistent_context is not None:
            self._persistent_context.close()
            self._persistent_context = None
            self._browser = None
        elif self._browser:
            if config.browser_mode == "connect":
                logger.debug("Disconnecting from external Chrome without closing it")
            else:
                self._browser.close()
            self._browser = None
        self._context = None
        self._page = None
        if self._playwright:
            self._playwright.stop()
            self._playwright = None
        logger.debug("Browser session closed")


def create_browser_session() -> PlaywrightBrowserSession:
    """Create and start a browser session from config."""
    session = PlaywrightBrowserSession()
    session.start()
    return session
