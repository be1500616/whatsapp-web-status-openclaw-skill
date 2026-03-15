"""Unit tests for SetImageStatusUseCase."""

import unittest
from pathlib import Path

from services.whatsapp_status.domain.result import StatusResultKind
from services.whatsapp_status.use_cases.set_image_status import SetImageStatusUseCase
from services.whatsapp_status.tests.test_mock_browser import MockBrowserSession


class TestSetImageStatus(unittest.TestCase):
    def test_missing_file_returns_validation_error(self) -> None:
        browser = MockBrowserSession()
        use_case = SetImageStatusUseCase(browser)
        result = use_case.run(Path("/nonexistent/image.png"))
        self.assertEqual(result.kind, StatusResultKind.VALIDATION_ERROR)
        self.assertIn("not found", result.message.lower() or "")

    def test_not_authenticated_returns_auth_failed(self) -> None:
        browser = MockBrowserSession(authenticated=False)
        use_case = SetImageStatusUseCase(browser)
        path = Path(__file__).parent / "fixtures" / "test_status_image.png"
        if not path.exists():
            self.skipTest("fixtures/test_status_image.png not found")
        result = use_case.run(path)
        self.assertEqual(result.kind, StatusResultKind.AUTH_FAILED)

    def test_authenticated_flow_calls_browser(self) -> None:
        browser = MockBrowserSession(authenticated=True)
        use_case = SetImageStatusUseCase(browser)
        path = Path(__file__).parent / "fixtures" / "test_status_image.png"
        if not path.exists():
            self.skipTest("fixtures/test_status_image.png not found")
        result = use_case.run(path)
        self.assertIn("get_url", [c[0] for c in browser.calls])
        self.assertIn("click", [c[0] for c in browser.calls])
        self.assertIn(
            result.kind,
            (StatusResultKind.SUCCESS, StatusResultKind.UNCONFIRMED, StatusResultKind.BROWSER_ERROR),
        )

    def test_authenticated_flow_uses_mode_picker_before_upload(self) -> None:
        path = Path(__file__).parent / "fixtures" / "test_status_image.png"
        if not path.exists():
            self.skipTest("fixtures/test_status_image.png not found")

        browser = MockBrowserSession(
            authenticated=True,
            visible_overrides={
                '[aria-label="Add Status"], span:has-text("Click to add status update"), button:has-text("Click to add status update"), [role="button"]:has-text("Click to add status update")': False,
                'button[aria-label="Add Status"], [aria-label="Add Status"]': True,
                '[role="menuitem"][aria-label="Photos & videos"]': True,
                'input[type="file"][accept*="image"]': [False, False, True],
                'input[type="file"]': [False, True],
                '[role="button"][aria-label="Send"], button[aria-label="Send"], [aria-label="Send"]': True,
            },
            evaluate_sequence=[
                "",
                "My status Sending...",
                "My status Today at 5:31 pm",
                "My status Today at 5:31 pm",
            ],
        )
        use_case = SetImageStatusUseCase(browser)
        result = use_case.run(path, caption="caption")

        self.assertEqual(result.kind, StatusResultKind.SUCCESS)
        uploads = [call for call in browser.calls if call[0] == "set_input_files"]
        self.assertTrue(uploads)
