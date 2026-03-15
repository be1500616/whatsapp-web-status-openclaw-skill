"""Unit tests for strict WhatsApp status confirmation."""

import unittest
from unittest.mock import patch

from services.whatsapp_status.tests.test_mock_browser import MockBrowserSession
from services.whatsapp_status.use_cases.confirm_posted import confirm_status_posted


class TestConfirmPosted(unittest.TestCase):
    def test_text_status_waits_for_sending_then_finalized_and_viewer(self) -> None:
        browser = MockBrowserSession(
            authenticated=True,
            evaluate_sequence=[
                "Old status My status Today at 10:00 am",
                "New status My status Sending...",
                "New status My status Sending...",
                "New status My status Today at 10:05 am",
                "You\nNew status\nToday at 10:05 am",
            ],
            visible_overrides={
                'button[aria-label="My status"], [role="button"][aria-label="My status"]': True,
            },
        )

        with patch("services.whatsapp_status.use_cases.confirm_posted.time.sleep", lambda *_: None):
            confirmed = confirm_status_posted(
                browser,
                expected_snippet="New status",
                timeout_seconds=5,
                poll_interval_seconds=0,
                before_text="Old status My status Today at 10:00 am",
                expect_media=False,
            )

        self.assertTrue(confirmed)

    def test_text_status_uses_finalized_card_when_viewer_is_brittle(self) -> None:
        browser = MockBrowserSession(
            authenticated=True,
            evaluate_sequence=[
                "Old status My status Today at 10:00 am",
                "Fresh update My status Sending...",
                "Fresh update My status Today at 10:05 am",
                "Status\nFresh update\nMy status\nToday at 10:05 am",
                "Status\nFresh update\nMy status\nToday at 10:05 am",
            ],
            visible_overrides={
                'button[aria-label="My status"]': False,
                '[role="button"][aria-label="My status"]': False,
                'button:has-text("My status")': False,
                '[role="button"]:has-text("My status")': False,
                'button:has-text("Click to add status update")': False,
                '[role="button"]:has-text("Click to add status update")': False,
            },
        )

        with patch("services.whatsapp_status.use_cases.confirm_posted.time.sleep", lambda *_: None):
            confirmed = confirm_status_posted(
                browser,
                expected_snippet="Fresh update",
                timeout_seconds=5,
                poll_interval_seconds=0,
                before_text="Old status My status Today at 10:00 am",
                expect_media=False,
            )

        self.assertTrue(confirmed)

    def test_media_status_fails_if_it_never_leaves_sending(self) -> None:
        browser = MockBrowserSession(
            authenticated=True,
            evaluate_sequence=[
                "Image status My status Sending...",
                "Image status My status Sending...",
                "Image status My status Sending...",
            ],
            visible_overrides={
                'button[aria-label="My status"], [role="button"][aria-label="My status"]': True,
            },
        )

        with patch("services.whatsapp_status.use_cases.confirm_posted.time.sleep", lambda *_: None):
            confirmed = confirm_status_posted(
                browser,
                expected_snippet=None,
                timeout_seconds=1,
                poll_interval_seconds=0,
                before_text="Old status My status Today at 10:00 am",
                expect_media=True,
            )

        self.assertFalse(confirmed)


if __name__ == "__main__":
    unittest.main()
