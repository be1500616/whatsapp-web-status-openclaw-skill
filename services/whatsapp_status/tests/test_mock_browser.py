"""Mock BrowserSession for unit tests."""

from pathlib import Path
from typing import Any, Dict, List, Optional

from services.whatsapp_status.ports.browser import BrowserSession


class MockBrowserSession(BrowserSession):
    """Records calls and returns configurable results."""

    def __init__(
        self,
        *,
        authenticated: bool = True,
        evaluate_result: Any = None,
        is_visible_result: bool = True,
        evaluate_sequence: Optional[List[Any]] = None,
        visible_overrides: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.authenticated = authenticated
        self.evaluate_result = evaluate_result
        self.is_visible_result = is_visible_result
        self.evaluate_sequence = list(evaluate_sequence or [])
        self.visible_overrides = visible_overrides or {}
        self.calls: List[tuple] = []

    def get_url(self) -> str:
        self.calls.append(("get_url",))
        return "https://web.whatsapp.com/"

    def navigate(self, url: str, wait_until: str = "domcontentloaded") -> None:
        self.calls.append(("navigate", url, wait_until))

    def click(self, selector: str, timeout_ms: Optional[int] = None) -> None:
        self.calls.append(("click", selector, timeout_ms))

    def fill(self, selector: str, text: str, timeout_ms: Optional[int] = None) -> None:
        self.calls.append(("fill", selector, text, timeout_ms))

    def type_text(self, text: str) -> None:
        self.calls.append(("type_text", text))

    def set_input_files(
        self, selector: str, path: Path, timeout_ms: Optional[int] = None
    ) -> None:
        self.calls.append(("set_input_files", selector, str(path), timeout_ms))

    def set_input_files_via_file_chooser(
        self, input_selector: str, path: Path, timeout_ms: Optional[int] = None
    ) -> None:
        self.calls.append(("set_input_files_via_file_chooser", input_selector, str(path), timeout_ms))

    def wait_for_selector(
        self,
        selector: str,
        state: str = "visible",
        timeout_ms: Optional[int] = None,
    ) -> bool:
        self.calls.append(("wait_for_selector", selector, state, timeout_ms))
        return True

    def is_visible(self, selector: str, timeout_ms: Optional[int] = None) -> bool:
        self.calls.append(("is_visible", selector, timeout_ms))
        # When authenticated, QR/code selector should not be visible
        if "qrcode" in selector or "QR_OR_LOGIN" in selector:
            return not self.authenticated
        if selector in self.visible_overrides:
            value = self.visible_overrides[selector]
            if isinstance(value, list):
                return value.pop(0) if value else False
            return bool(value)
        return self.is_visible_result if self.authenticated else False

    def evaluate(self, expression: str) -> object:
        self.calls.append(("evaluate", expression))
        if self.evaluate_sequence:
            return self.evaluate_sequence.pop(0)
        if "Scan to log in" in expression:
            return not self.authenticated
        if "WhatsApp works with Google Chrome" in expression:
            return False
        return self.evaluate_result

    def screenshot_selector(
        self, selector: str, path: Path, timeout_ms: Optional[int] = None
    ) -> None:
        self.calls.append(("screenshot_selector", selector, str(path), timeout_ms))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"\x89PNG")

    def screenshot_page(self, path: Path) -> None:
        self.calls.append(("screenshot_page", str(path)))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"\x89PNG")

    def close(self) -> None:
        self.calls.append(("close",))
