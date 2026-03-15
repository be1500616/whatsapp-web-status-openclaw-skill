"""
Browser session port (abstract interface).

Implementations (e.g. Playwright) provide: connect or launch, navigate,
click, type, upload file, wait for selector, evaluate JS, close.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional


class BrowserSession(ABC):
    """Abstract browser session for WhatsApp Web automation."""

    @abstractmethod
    def get_url(self) -> str:
        """Return the current page URL (e.g. to check if already on WhatsApp Web)."""
        pass

    @abstractmethod
    def navigate(self, url: str, wait_until: str = "domcontentloaded") -> None:
        """Navigate to URL. Raises on timeout or failure."""
        pass

    @abstractmethod
    def click(self, selector: str, timeout_ms: Optional[int] = None) -> None:
        """Click element matching selector. Raises if not found within timeout."""
        pass

    @abstractmethod
    def fill(self, selector: str, text: str, timeout_ms: Optional[int] = None) -> None:
        """Fill input/editable matching selector with text."""
        pass

    def type_text(self, text: str) -> None:
        """Type text via keyboard (e.g. after focusing an element with evaluate). Optional override."""
        raise NotImplementedError("type_text not implemented")

    @abstractmethod
    def set_input_files(self, selector: str, path: Path, timeout_ms: Optional[int] = None) -> None:
        """Set file input matching selector to local file path."""
        pass

    def set_input_files_via_file_chooser(
        self, input_selector: str, path: Path, timeout_ms: Optional[int] = None
    ) -> None:
        """
        Intercept the file chooser when it opens (e.g. from clicking the file input)
        and set the given path. Use when direct set_input_files causes the native
        file picker to appear instead of applying the path. Optional override.
        """
        raise NotImplementedError("set_input_files_via_file_chooser not implemented")

    @abstractmethod
    def wait_for_selector(self, selector: str, state: str = "visible", timeout_ms: Optional[int] = None) -> bool:
        """Wait for selector to reach state (visible/attached). Returns True when found."""
        pass

    @abstractmethod
    def is_visible(self, selector: str, timeout_ms: Optional[int] = None) -> bool:
        """Return True if selector is visible within timeout."""
        pass

    @abstractmethod
    def evaluate(self, expression: str) -> object:
        """Evaluate JavaScript in page. Returns result."""
        pass

    @abstractmethod
    def screenshot_selector(self, selector: str, path: Path, timeout_ms: Optional[int] = None) -> None:
        """Capture screenshot of element matching selector to file. Raises if not found."""
        pass

    @abstractmethod
    def screenshot_page(self, path: Path) -> None:
        """Capture full page/viewport screenshot to file."""
        pass

    @abstractmethod
    def close(self) -> None:
        """Close browser and release resources."""
        pass

    def __enter__(self) -> "BrowserSession":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
