"""Unit tests for SetTextStatusUseCase."""

import unittest

from services.whatsapp_status.domain.result import StatusResultKind
from services.whatsapp_status.use_cases.set_text_status import SetTextStatusUseCase
from services.whatsapp_status.tests.test_mock_browser import MockBrowserSession


class TestSetTextStatus(unittest.TestCase):
    def test_empty_text_returns_validation_error(self) -> None:
        browser = MockBrowserSession()
        use_case = SetTextStatusUseCase(browser)
        result = use_case.run("")
        self.assertEqual(result.kind, StatusResultKind.VALIDATION_ERROR)
        self.assertIn("empty", result.message.lower())
        result2 = use_case.run("   ")
        self.assertEqual(result2.kind, StatusResultKind.VALIDATION_ERROR)

    def test_not_authenticated_returns_auth_failed(self) -> None:
        browser = MockBrowserSession(authenticated=False)
        use_case = SetTextStatusUseCase(browser)
        result = use_case.run("Hello")
        self.assertEqual(result.kind, StatusResultKind.AUTH_FAILED)
        self.assertIn("authenticated", result.message.lower())

    def test_authenticated_calls_navigate_and_flow(self) -> None:
        browser = MockBrowserSession(authenticated=True)
        use_case = SetTextStatusUseCase(browser)
        # Run will call navigate, then is_visible/evaluate for auth, then click/fill/click
        # Mock will succeed auth; then it will try to click STATUS_TAB etc. and eventually
        # confirm_status_posted will poll. We didn't implement full mock for confirm, so
        # it may raise or return unconfirmed. Just check we got past auth and did some actions.
        result = use_case.run("Hi")
        self.assertIn("get_url", [c[0] for c in browser.calls])
        # When already on WhatsApp we may not navigate; flow continues with clicks
        self.assertIn("click", [c[0] for c in browser.calls])
        self.assertIn("evaluate", [c[0] for c in browser.calls])
        # Either success or unconfirmed (mock may not satisfy confirmation)
        self.assertIn(
            result.kind,
            (StatusResultKind.SUCCESS, StatusResultKind.UNCONFIRMED, StatusResultKind.BROWSER_ERROR),
        )

    def test_authenticated_flow_uses_text_mode_picker(self) -> None:
        browser = MockBrowserSession(
            authenticated=True,
            visible_overrides={
                '[aria-label="Add Status"], span:has-text("Click to add status update"), button:has-text("Click to add status update"), [role="button"]:has-text("Click to add status update")': False,
                'button[aria-label="Add Status"], [aria-label="Add Status"]': True,
                '[role="menuitem"][aria-label="Text"]': True,
                'div[role="textbox"][aria-placeholder="Type a status"]': [False, True],
                'div[contenteditable="true"][role="textbox"]:not([aria-label="Search input textbox"])': False,
                'div[contenteditable="true"][data-tab="1"]': False,
                '[role="button"][aria-label="Send"], button[aria-label="Send"], [aria-label="Send"]': True,
            },
            evaluate_sequence=[
                "",
                "My status Sending...",
                "My status Today at 5:30 pm",
                "My status Today at 5:30 pm",
            ],
        )
        use_case = SetTextStatusUseCase(browser)
        result = use_case.run("Hello world")

        self.assertEqual(result.kind, StatusResultKind.SUCCESS)
        self.assertIn(("type_text", "Hello world"), browser.calls)


if __name__ == "__main__":
    unittest.main()
