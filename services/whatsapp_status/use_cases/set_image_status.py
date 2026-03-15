"""
Set image status use case.

Checks auth, validates file path, opens status composer, uploads image,
optional caption, submits, then confirms posted. Uses same fallbacks as set_text_status.
"""

import logging
import time
from pathlib import Path
from typing import Optional

from services.whatsapp_status.adapters.selectors import WhatsAppSelectors
from services.whatsapp_status.config import config
from services.whatsapp_status.domain.result import StatusResult, StatusResultKind
from services.whatsapp_status.ports.browser import BrowserSession
from services.whatsapp_status.use_cases.check_auth import CheckAuthUseCase
from services.whatsapp_status.use_cases.confirm_posted import confirm_status_posted, read_my_status_text
from services.whatsapp_status.use_cases.set_text_status import (
    _click_first_visible,
    _click_send,
    _open_status_panel,
    _selector_ready,
    _select_status_mode,
    _status_mode_menu_open,
    _text_composer_open,
)

logger = logging.getLogger(__name__)


def _image_composer_open(browser: BrowserSession, selectors: WhatsAppSelectors) -> bool:
    for sel in [selectors.FILE_INPUT, selectors.FILE_INPUT_FALLBACK]:
        if _selector_ready(browser, sel, timeout_ms=1500, allow_attached=True):
            return True
    return False


class SetImageStatusUseCase:
    """Posts an image as WhatsApp status with optional caption."""

    def __init__(self, browser: BrowserSession) -> None:
        self._browser = browser
        self._selectors = WhatsAppSelectors()

    def run(self, image_path: Path, caption: Optional[str] = None) -> StatusResult:
        """Post image as status. Returns StatusResult."""
        path = Path(image_path).resolve()
        if not path.exists() or not path.is_file():
            return StatusResult(
                StatusResultKind.VALIDATION_ERROR,
                message=f"Image file not found or not a file: {path}",
            )
        if not path.stat().st_size:
            return StatusResult(
                StatusResultKind.VALIDATION_ERROR,
                message=f"Image file is empty: {path}",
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
            # Start from current page: if already on status panel, skip opening Status tab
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
                time.sleep(3)
            else:
                time.sleep(1)

            before_text = read_my_status_text(self._browser)

            if not _image_composer_open(self._browser, s):
                if not _status_mode_menu_open(self._browser) and not _text_composer_open(self._browser, s):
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
                            message="Could not open status composer.",
                        )
                    time.sleep(1)
                if not _select_status_mode(self._browser, "image", s):
                    return StatusResult(
                        StatusResultKind.BROWSER_ERROR,
                        message="Could not switch to image status composer.",
                    )
                time.sleep(1)
            # Image flow: find file input (composer may default to Photos). set_input_files
            # uses CDP to set path—no click on input, no file picker.
            file_sel = None
            for attempt in range(2):
                for sel in [s.FILE_INPUT, s.FILE_INPUT_FALLBACK]:
                    for state in ("attached", "visible"):
                        try:
                            self._browser.wait_for_selector(sel, state=state, timeout_ms=6000)
                            file_sel = sel
                            break
                        except Exception:
                            continue
                    if file_sel:
                        break
                if file_sel:
                    break
                if attempt == 0:
                    _click_first_visible(self._browser, [s.COMPOSER_PHOTOS_TAB], timeout_ms=5000)
                    time.sleep(2)
            if not file_sel:
                return StatusResult(
                    StatusResultKind.BROWSER_ERROR,
                    message="File input for image not found.",
                )
            self._browser.set_input_files(file_sel, path)
            time.sleep(1)

            if caption and caption.strip():
                caption_entered = False
                for sel in [s.TEXT_INPUT_FALLBACK, s.TEXT_INPUT, s.TEXT_INPUT_DATA_TAB]:
                    try:
                        self._browser.wait_for_selector(sel, timeout_ms=5000)
                        self._browser.click(sel, timeout_ms=3000)
                        time.sleep(0.2)
                        self._browser.fill(sel, caption.strip())
                        caption_entered = True
                        break
                    except Exception:
                        continue
                if not caption_entered:
                    try:
                        focused = self._browser.evaluate(
                            """() => {
                                const els = document.querySelectorAll('div[contenteditable="true"]');
                                if (els.length >= 2) { els[1].focus(); return true; }
                                if (els.length === 1 && els[0].getAttribute('aria-label') !== 'Search input textbox') {
                                    els[0].focus(); return true;
                                }
                                return false;
                            }"""
                        )
                        if focused:
                            self._browser.type_text(caption.strip())
                    except Exception:
                        pass

            if not _click_send(self._browser, s):
                return StatusResult(
                    StatusResultKind.BROWSER_ERROR,
                    message="Send button not found.",
                )

            # Use caption (if present) to help confirm by body text; otherwise just rely on ticks/timeout
            snippet = (caption or "").strip() or None
            if confirm_status_posted(
                self._browser,
                expected_snippet=snippet,
                before_text=before_text,
                expect_media=True,
            ):
                return StatusResult(StatusResultKind.SUCCESS, message="Image status posted and confirmed")
            return StatusResult(
                StatusResultKind.UNCONFIRMED,
                message="Status was submitted but confirmation timeout; check WhatsApp manually.",
            )
        except Exception as e:
            logger.exception("Set image status failed")
            return StatusResult(
                StatusResultKind.BROWSER_ERROR,
                message=f"Browser automation error: {e}",
            )
