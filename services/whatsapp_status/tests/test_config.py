"""Unit tests for WhatsApp status config defaults."""

import tempfile
import unittest
from pathlib import Path

from services.whatsapp_status.config import WhatsAppStatusConfig


class TestWhatsAppStatusConfig(unittest.TestCase):
    def test_profile_dir_can_be_overridden(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = WhatsAppStatusConfig(browser_profile_dir=Path(tmp))
            self.assertEqual(cfg.browser_profile_dir, Path(tmp))


if __name__ == "__main__":
    unittest.main()
