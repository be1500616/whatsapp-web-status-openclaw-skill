"""
WhatsApp Status service facade.

Single entrypoint: set_text_status, set_image_status.
Creates browser session, runs use case, closes session.
"""

from pathlib import Path
from typing import Optional

from services.whatsapp_status.domain.result import StatusResult, StatusResultKind
from services.whatsapp_status.use_cases.set_image_status import SetImageStatusUseCase
from services.whatsapp_status.use_cases.set_text_status import SetTextStatusUseCase


def _run_with_session(setup_fn):
    """Create browser session, run setup_fn(session), always close. On error return BROWSER_ERROR."""
    from services.whatsapp_status.adapters.playwright_browser import create_browser_session
    from services.whatsapp_status.config import config
    try:
        session = create_browser_session()
    except Exception as e:
        err = str(e).strip()
        if config.browser_mode == "connect" and ("ECONNREFUSED" in err or "connect" in err.lower()):
            return StatusResult(
                StatusResultKind.BROWSER_ERROR,
                message="Chrome is not running. For connect mode, start Chrome with: --remote-debugging-port=9222",
            )
        return StatusResult(
            StatusResultKind.BROWSER_ERROR,
            message=f"Browser failed to start: {e}",
        )
    try:
        return setup_fn(session)
    finally:
        session.close()


class WhatsAppStatusService:
    """Facade for setting WhatsApp status (text or image)."""

    def set_text_status(self, text: str) -> StatusResult:
        """Post a text status. Opens browser, checks auth, posts, confirms, closes."""
        def run(session):
            use_case = SetTextStatusUseCase(session)
            return use_case.run(text)
        return _run_with_session(run)

    def set_image_status(self, image_path: Path, caption: Optional[str] = None) -> StatusResult:
        """Post an image status with optional caption."""
        def run(session):
            use_case = SetImageStatusUseCase(session)
            return use_case.run(Path(image_path), caption)
        return _run_with_session(run)
