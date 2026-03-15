"""
Set text status use case.

Checks auth, opens status composer, enters text, submits, then confirms posted.
Uses multiple selector fallbacks and retries for resilience.
"""

import logging
import time
from typing import Optional

from services.whatsapp_status.adapters.selectors import WhatsAppSelectors
from services.whatsapp_status.config import config
from services.whatsapp_status.domain.result import StatusResult, StatusResultKind
from services.whatsapp_status.ports.browser import BrowserSession
from services.whatsapp_status.use_cases.check_auth import CheckAuthUseCase
from services.whatsapp_status.use_cases.confirm_posted import confirm_status_posted, read_my_status_text

logger = logging.getLogger(__name__)


def _click_first_visible(browser: BrowserSession, selectors: list, timeout_ms: int = 5000) -> bool:
    """Click the first selector that is visible. Returns True if any clicked."""
    for sel in selectors:
        try:
            if browser.is_visible(sel, timeout_ms=timeout_ms):
                browser.click(sel, timeout_ms=timeout_ms)
                return True
        except Exception as e:
            logger.debug("Selector %s failed: %s", sel[:50], e)
    return False


def _selector_ready(
    browser: BrowserSession,
    selector: str,
    *,
    timeout_ms: int = 1500,
    allow_attached: bool = False,
) -> bool:
    states = ("visible", "attached") if allow_attached else ("visible",)
    for state in states:
        try:
            browser.wait_for_selector(selector, state=state, timeout_ms=timeout_ms)
            return True
        except Exception:
            continue
    return False


def _click_clickable_ancestor(browser: BrowserSession, icon_selectors: list[str]) -> bool:
    """Fallback when WhatsApp renders an icon inside a non-semantic clickable wrapper."""
    for icon_selector in icon_selectors:
        try:
            clicked = browser.evaluate(
                f"""() => {{
                    const icon = document.querySelector({icon_selector!r});
                    if (!icon) return false;
                    let node = icon;
                    while (node) {{
                        const tag = (node.tagName || '').toLowerCase();
                        const role = node.getAttribute ? node.getAttribute('role') : null;
                        if (tag === 'button' || role === 'button' || node.onclick || node.tabIndex >= 0) {{
                            node.click();
                            return true;
                        }}
                        node = node.parentElement;
                    }}
                    return false;
                }}"""
            )
            if clicked:
                return True
        except Exception as e:
            logger.debug("Icon ancestor click failed for %s: %s", icon_selector, e)
    return False


def _open_status_panel(browser: BrowserSession, selectors: WhatsAppSelectors) -> bool:
    if _click_first_visible(browser, [selectors.STATUS_TAB, selectors.STATUS_TAB_FALLBACK], timeout_ms=6000):
        return True
    return _click_clickable_ancestor(
        browser,
        ['[data-icon="status-refreshed"]', '[data-icon="status-filled-refreshed"]'],
    )


def _select_status_mode(browser: BrowserSession, desired: str, selectors: WhatsAppSelectors) -> bool:
    """Handle Add Status -> mode picker, or no-op if the target composer is already open."""
    if desired == "text":
        choice_selectors = [
            '[role="menuitem"][aria-label="Text"]',
            '[aria-label="Text"]',
            'button:has-text("Text")',
            '[role="button"]:has-text("Text")',
            'div:has-text("Text")',
        ]
        ready_selectors = [selectors.TEXT_INPUT, selectors.TEXT_INPUT_FALLBACK, selectors.TEXT_INPUT_DATA_TAB]
    else:
        choice_selectors = [
            '[role="menuitem"][aria-label="Photos & videos"]',
            '[aria-label="Photos & videos"]',
            'button:has-text("Photos & videos")',
            '[role="button"]:has-text("Photos & videos")',
            'div:has-text("Photos & videos")',
        ]
        ready_selectors = [selectors.FILE_INPUT, selectors.FILE_INPUT_FALLBACK]
    allow_attached = desired == "image"

    for ready in ready_selectors:
        if _selector_ready(browser, ready, timeout_ms=1500, allow_attached=allow_attached):
            return True

    if _click_first_visible(browser, choice_selectors, timeout_ms=5000):
        time.sleep(1)

    for ready in ready_selectors:
        if _selector_ready(browser, ready, timeout_ms=2000, allow_attached=allow_attached):
            return True

    return desired == "image" and _click_clickable_ancestor(
        browser,
        ['[data-icon="image"]', '[data-icon="photos-video"]'],
    )


def _click_send(browser: BrowserSession, selectors: WhatsAppSelectors) -> bool:
    if _click_first_visible(
        browser,
        [selectors.SEND_BUTTON, selectors.SEND_STATUS, selectors.SEND_BUTTON_FALLBACK],
        timeout_ms=8000,
    ):
        return True
    return _click_clickable_ancestor(
        browser,
        ['[data-icon="send"]', '[data-icon="send-filled"]', '[data-icon="send-refreshed"]'],
    )


def _text_composer_open(browser: BrowserSession, selectors: WhatsAppSelectors) -> bool:
    for sel in [selectors.TEXT_INPUT, selectors.TEXT_INPUT_FALLBACK, selectors.TEXT_INPUT_DATA_TAB]:
        try:
            if browser.is_visible(sel, timeout_ms=1500):
                return True
        except Exception:
            continue
    return False


def _status_mode_menu_open(browser: BrowserSession) -> bool:
    for sel in ['[role="menuitem"][aria-label="Text"]', '[role="menuitem"][aria-label="Photos & videos"]']:
        try:
            if browser.is_visible(sel, timeout_ms=1500):
                return True
        except Exception:
            continue
    return False


class SetTextStatusUseCase:
    """Posts a text-only WhatsApp status."""

    def __init__(self, browser: BrowserSession) -> None:
        self._browser = browser
        self._selectors = WhatsAppSelectors()

    def run(self, text: str) -> StatusResult:
        """Post text as status. Returns StatusResult (success/unconfirmed/auth_failed/validation_error)."""
        if not text or not text.strip():
            return StatusResult(
                StatusResultKind.VALIDATION_ERROR,
                message="Text status cannot be empty",
            )

        check_auth = CheckAuthUseCase(self._browser)
        if not check_auth.run():
            from services.whatsapp_status.adapters.send_qr_to_owner import send_qr_to_owner
            qr_sent = send_qr_to_owner(self._browser)
            if qr_sent:
                return StatusResult(
                    StatusResultKind.AUTH_FAILED,
                    message="WhatsApp Web is not authenticated. QR code was sent to the owner phone—please scan it to log in.",
                )
            return StatusResult(
                StatusResultKind.AUTH_FAILED,
                message="WhatsApp Web is not authenticated. Please log in in the browser (or check that the QR was sent to the owner).",
            )

        try:
            s = self._selectors
            # Start from current page: if already on status panel (Add Status visible), skip opening Status tab
            already_on_status = (
                self._browser.is_visible(s.ADD_STATUS_BUTTON, timeout_ms=2000)
                or self._browser.is_visible(s.CLICK_TO_ADD_STATUS, timeout_ms=2000)
            )
            if not already_on_status:
                time.sleep(1)
                for attempt in range(2):
                    if _open_status_panel(self._browser, s):
                        break
                    time.sleep(2)
                time.sleep(3)  # Let status panel fully load
            else:
                time.sleep(1)

            before_text = read_my_status_text(self._browser)

            if not _text_composer_open(self._browser, s):
                if not _status_mode_menu_open(self._browser):
                    if not _click_first_visible(
                        self._browser,
                        [
                            s.ADD_STATUS_BUTTON,
                            s.CLICK_TO_ADD_STATUS,
                            s.MY_STATUS,
                            s.MY_STATUS_IN_PANEL,
                            s.ADD_STATUS,
                            s.NEW_STATUS_IN_PANEL,
                            s.NEW_STATUS_FALLBACK,
                        ],
                        timeout_ms=10000,
                    ):
                        return StatusResult(
                            StatusResultKind.BROWSER_ERROR,
                            message="Could not open status composer (New status button not found).",
                        )
                    time.sleep(1)
                if not _select_status_mode(self._browser, "text", s):
                    return StatusResult(
                        StatusResultKind.BROWSER_ERROR,
                        message="Could not switch to text status composer.",
                    )
                time.sleep(1)

            # Wait for text input (exclude main chat search box)
            text_sel = None
            for sel in [s.TEXT_INPUT, s.TEXT_INPUT_FALLBACK, s.TEXT_INPUT_DATA_TAB]:
                try:
                    self._browser.wait_for_selector(sel, timeout_ms=10000)
                    text_sel = sel
                    break
                except Exception:
                    continue

            text_entered = False
            if text_sel:
                try:
                    self._browser.click(text_sel, timeout_ms=5000)
                    time.sleep(0.3)
                    self._browser.evaluate(
                        f"""() => {{
                            const el = document.querySelector({text_sel!r});
                            if (!el) return false;
                            el.focus();
                            return true;
                        }}"""
                    )
                    self._browser.type_text(text.strip())
                    text_entered = True
                except Exception as e:
                    logger.debug("Type via selector failed: %s", e)

            # Fallback: status composer is often the second contenteditable (first is search)
            if not text_entered:
                try:
                    focused = self._browser.evaluate(
                        """() => {
                            const els = document.querySelectorAll('div[contenteditable="true"]');
                            if (els.length >= 2) {
                                els[1].focus();
                                return true;
                            }
                            if (els.length === 1 && els[0].getAttribute('aria-label') !== 'Search input textbox') {
                                els[0].focus();
                                return true;
                            }
                            return false;
                        }"""
                    )
                    if focused:
                        self._browser.type_text(text.strip())
                        text_entered = True
                except Exception as e:
                    logger.debug("Focus + type_text fallback failed: %s", e)

            if not text_entered:
                return StatusResult(
                    StatusResultKind.BROWSER_ERROR,
                    message="Status text input not found or could not enter text.",
                )
            time.sleep(0.5)

            # Send: try primary and fallback send button
            if not _click_send(self._browser, s):
                return StatusResult(
                    StatusResultKind.BROWSER_ERROR,
                    message="Send button not found.",
                )

            # Confirm
            if confirm_status_posted(
                self._browser,
                expected_snippet=text.strip(),
                before_text=before_text,
                expect_media=False,
            ):
                return StatusResult(StatusResultKind.SUCCESS, message="Text status posted and confirmed")
            return StatusResult(
                StatusResultKind.UNCONFIRMED,
                message="Status was submitted but confirmation timeout; check WhatsApp manually.",
            )
        except Exception as e:
            logger.exception("Set text status failed")
            return StatusResult(
                StatusResultKind.BROWSER_ERROR,
                message=f"Browser automation error: {e}",
            )
