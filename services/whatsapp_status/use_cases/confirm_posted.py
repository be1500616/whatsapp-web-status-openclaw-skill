"""Confirmation: wait for WhatsApp to finalize the ``My status`` card."""

import logging
import time
from typing import Optional

from services.whatsapp_status.adapters.selectors import WhatsAppSelectors
from services.whatsapp_status.config import config
from services.whatsapp_status.ports.browser import BrowserSession

logger = logging.getLogger(__name__)


def _body_text(browser: BrowserSession) -> str:
    try:
        body = browser.evaluate("() => document.body ? document.body.innerText : ''")
        return body if isinstance(body, str) else ""
    except Exception:
        return ""


def read_my_status_text(browser: BrowserSession) -> str:
    try:
        text = browser.evaluate(
            """() => {
                const cards = Array.from(document.querySelectorAll('button, [role="button"]'))
                  .map((element) => (element.textContent || '').replace(/\\s+/g, ' ').trim())
                  .filter((value) => value.includes('My status'))
                  .sort((left, right) => left.length - right.length);

                const best = cards.find((value) =>
                  value.includes('Click to add status update') ||
                  value.includes('Sending') ||
                  value.includes('Today at') ||
                  value.includes('Yesterday at') ||
                  value === 'My status'
                );

                return best || '';
            }"""
        )
        return text if isinstance(text, str) else ""
    except Exception:
        return ""


def _classify_card_state(text: str, before_text: Optional[str]) -> str:
    if not text:
        return "missing"
    if "Click to add status update" in text:
        return "empty"
    if "Sending" in text:
        return "sending"
    if before_text and text == before_text:
        return "unchanged"
    if "Today at" in text or "Yesterday at" in text:
        return "posted"
    return "changed"


def _open_my_status(browser: BrowserSession) -> bool:
    candidates = [
        'button[aria-label="My status"]',
        '[role="button"][aria-label="My status"]',
        'button:has-text("My status")',
        '[role="button"]:has-text("My status")',
        'button:has-text("Click to add status update")',
        '[role="button"]:has-text("Click to add status update")',
    ]
    for selector in candidates:
        try:
            if browser.is_visible(selector, timeout_ms=4000):
                browser.click(selector, timeout_ms=4000)
                time.sleep(2)
                logger.info("Confirmation: opened My status with selector %s", selector)
                return True
        except Exception as exc:
            logger.debug("Confirmation: failed to open My status using %s: %s", selector, exc)
    try:
        clicked = browser.evaluate(
            """() => {
                const buttons = Array.from(document.querySelectorAll('button, [role="button"]'));
                const target = buttons.find((element) => {
                    const text = (element.textContent || '').replace(/\\s+/g, ' ').trim();
                    if (!text.includes('My status')) return false;
                    return (
                        text.includes('Click to add status update') ||
                        text.includes('Sending') ||
                        text.includes('Today at') ||
                        text.includes('Yesterday at')
                    );
                });
                if (!target) return false;
                target.click();
                return true;
            }"""
        )
        if clicked:
            time.sleep(2)
            logger.info("Confirmation: opened My status with JS fallback")
            return True
    except Exception as exc:
        logger.debug("Confirmation: failed JS fallback for My status: %s", exc)
    return False


def _viewer_matches(browser: BrowserSession, expected_snippet: Optional[str], expect_media: bool) -> bool:
    body = _body_text(browser)
    if not body or "Share status updates" in body:
        return False

    has_you = "You" in body
    if expected_snippet and has_you and expected_snippet in body:
        return True

    if expect_media and has_you:
        return True

    return False


def _finalized_card_confirms_status(
    text: str,
    before_text: Optional[str],
    expected_snippet: Optional[str],
) -> bool:
    state = _classify_card_state(text, before_text)
    if state not in {"posted", "changed"}:
        return False
    if before_text and text == before_text:
        return False
    if "Click to add status update" in text:
        return False
    if expected_snippet and expected_snippet in text:
        return True
    return True


def confirm_status_posted(
    browser: BrowserSession,
    expected_snippet: Optional[str] = None,
    timeout_seconds: Optional[int] = None,
    poll_interval_seconds: Optional[int] = None,
    before_text: Optional[str] = None,
    expect_media: bool = False,
) -> bool:
    """
    Wait until WhatsApp replaces ``Sending...`` with a finalized timestamp on
    the ``My status`` card, for example ``Today at 6:12 pm``.
    """
    timeout = timeout_seconds if timeout_seconds is not None else config.confirmation_timeout_seconds
    interval = poll_interval_seconds if poll_interval_seconds is not None else WhatsAppSelectors.CONFIRM_POLL_INTERVAL
    deadline = time.monotonic() + timeout
    saw_sending = False
    last_text = before_text or ""

    finalized_text = ""

    while time.monotonic() < deadline:
        current = read_my_status_text(browser)
        state = _classify_card_state(current, before_text)

        if current:
            last_text = current

        if state == "sending":
            saw_sending = True
            logger.info("Confirmation: My status still sending")
        elif state == "posted":
            logger.info("Confirmation: My status finalized -> %s", current)
            finalized_text = current
            break
        elif saw_sending and state == "changed":
            logger.info("Confirmation: My status changed but timestamp not visible yet -> %s", current)

        time.sleep(interval)
    else:
        logger.warning("Confirmation: status never left sending/transition state; last=%s", last_text)
        return False

    settle_deadline = time.monotonic() + min(8, timeout)
    while time.monotonic() < settle_deadline:
        current = read_my_status_text(browser)
        if _finalized_card_confirms_status(current or finalized_text, before_text, expected_snippet):
            logger.info("Confirmation: finalized My status card stayed stable -> %s", current or finalized_text)
            return True
        time.sleep(1)

    if _finalized_card_confirms_status(finalized_text or last_text, before_text, expected_snippet):
        logger.info("Confirmation: finalized My status card confirms posting -> %s", finalized_text or last_text)
        return True

    viewer_deadline = time.monotonic() + min(10, timeout)
    while time.monotonic() < viewer_deadline:
        _open_my_status(browser)
        if _viewer_matches(browser, expected_snippet, expect_media):
            logger.info("Confirmation: viewer matches final posted status")
            return True
        time.sleep(1)

    logger.warning("Confirmation: My status card finalized, but expected content could not be reconfirmed")
    return False
