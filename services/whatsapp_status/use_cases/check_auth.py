"""
Check WhatsApp Web authentication use case.

Navigates to WhatsApp Web and determines if the user is logged in
(main app visible) or on QR/login screen. Uses body text and multiple
selector fallbacks for resilience (WhatsApp Web / WhatsApp Business).
"""

import logging
import time
from typing import Optional

from services.whatsapp_status.adapters.selectors import WhatsAppSelectors
from services.whatsapp_status.config import config
from services.whatsapp_status.ports.browser import BrowserSession

logger = logging.getLogger(__name__)


def _get_body_text(browser: BrowserSession) -> str:
    try:
        t = browser.evaluate("() => document.body ? document.body.innerText : ''")
        return (t or "")[:2000]
    except Exception:
        return ""


class CheckAuthUseCase:
    """Checks if WhatsApp Web is authenticated."""

    def __init__(self, browser: BrowserSession) -> None:
        self._browser = browser
        self._selectors = WhatsAppSelectors()

    def run(self) -> bool:
        """
        Ensure we're on WhatsApp Web, then return True if logged in, False if QR/login screen.

        Only navigates when the current page is not WhatsApp (so we can start from different
        states: already on Status tab, in a chat, or on another site). Uses body text first
        (resilient to DOM changes), then selector fallbacks. Retries briefly when page may
        still be loading (e.g. "Your messages are downloading").
        """
        current = (self._browser.get_url() or "").lower()
        if "whatsapp" not in current:
            self._browser.navigate(config.whatsapp_web_url, wait_until="load")
            time.sleep(2)
        else:
            # Already on WhatsApp Web; short wait for page to be stable (e.g. after tab switch)
            time.sleep(1)
        # Unsupported browser
        body = _get_body_text(self._browser)
        if body and "WhatsApp works with Google Chrome" in body:
            logger.warning("WhatsApp Web: unsupported browser page")
            return False

        # QR / login screen => not authenticated
        if body and "Scan to log in" in body:
            logger.warning("WhatsApp Web: QR/login screen visible (not authenticated)")
            return False
        if self._browser.is_visible(self._selectors.QR_OR_LOGIN, timeout_ms=2000):
            logger.warning("WhatsApp Web: QR/login screen visible (not authenticated)")
            return False

        # Body-text indicators of authenticated state (resilient; no DOM selectors needed)
        if body:
            if "Your messages are downloading" in body or "Don't close this window" in body:
                logger.info("WhatsApp Web: sync/loading screen (authenticated)")
                return True
            if "Search or start a new chat" in body or "Search or start" in body:
                logger.info("WhatsApp Web: chat search visible (authenticated)")
                return True
            if "Reach new customers" in body or "Advertise your business" in body:
                logger.info("WhatsApp Web: Business home visible (authenticated)")
                return True
            # Status panel view (when user is on Status tab with "My status" list)
            if "My status" in body and "Status" in body and "Scan to log in" not in body:
                logger.info("WhatsApp Web: status panel visible (authenticated)")
                return True
            if "End-to-end encrypted" in body and "Scan to log in" not in body:
                # Often shown when app is loaded or syncing
                logger.info("WhatsApp Web: app loaded (authenticated)")
                return True

        # Selector-based auth (in case body text differs by locale/version)
        for name, selector in self._selectors.auth_selector_fallbacks():
            if self._browser.is_visible(selector, timeout_ms=2500):
                logger.info("WhatsApp Web: %s visible (authenticated)", name)
                return True

        # If we got minimal content (e.g. still loading), wait and re-check once
        time.sleep(4)
        body = _get_body_text(self._browser)
        if body and ("Scan to log in" in body):
            return False
        if body and (
            "Your messages are downloading" in body
            or "Don't close this window" in body
            or "Search or start" in body
            or "Reach new customers" in body
            or ("My status" in body and "Status" in body and "Scan to log in" not in body)
            or ("End-to-end encrypted" in body and "Scan to log in" not in body)
        ):
            logger.info("WhatsApp Web: authenticated (after wait)")
            return True
        for name, selector in self._selectors.auth_selector_fallbacks():
            if self._browser.is_visible(selector, timeout_ms=3000):
                logger.info("WhatsApp Web: %s visible after wait (authenticated)", name)
                return True

        logger.warning("WhatsApp Web: could not determine auth state (assuming not authenticated)")
        return False
