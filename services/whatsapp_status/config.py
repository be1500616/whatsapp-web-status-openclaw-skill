"""
WhatsApp Status Service Configuration
=====================================

Centralizes settings for browser mode (connect vs launch), CDP URL,
headless/headed, confirmation timeout, and owner/gateway for QR delivery.
Overridable via environment variables.

Usage:
    from services.whatsapp_status.config import config

    print(config.browser_mode)
    print(config.owner_phone)
"""

import json
import os
from dataclasses import dataclass
from pathlib import Path


# =============================================================================
# Base Paths
# =============================================================================

OPENCLAW_ROOT = Path(__file__).resolve().parent.parent.parent
SERVICE_DIR = OPENCLAW_ROOT / "services" / "whatsapp_status"
LOG_DIR = OPENCLAW_ROOT / "logs" / "whatsapp_status"


def _read_gateway_token() -> str:
    """Read gateway token from openclaw.json or env."""
    if os.getenv("WHATSAPP_STATUS_GATEWAY_TOKEN"):
        return os.getenv("WHATSAPP_STATUS_GATEWAY_TOKEN", "").strip()
    try:
        openclaw_path = OPENCLAW_ROOT / "openclaw.json"
        if openclaw_path.exists():
            with open(openclaw_path) as f:
                data = json.load(f)
            auth = (data.get("gateway", {}) or {}).get("auth", {}) or {}
        return auth.get("token", "") or ""
    except Exception:
        pass
    return ""


@dataclass
class WhatsAppStatusConfig:
    """
    Configuration for WhatsApp Status service.

    Attributes:
        browser_mode: "connect" (CDP to existing Chrome) or "launch" (Playwright launches)
        chrome_host: Chrome debugging host (connect mode)
        chrome_port: Chrome debugging port (connect mode)
        headless: Run browser headless (launch mode)
        confirmation_timeout_seconds: Max wait to confirm status posted (default 60)
        whatsapp_web_url: WhatsApp Web URL
        page_load_timeout_ms: Navigation timeout in milliseconds
        auth_check_timeout_ms: Max wait for login vs QR screen
        owner_phone: Phone number to send QR code to when not authenticated (from TOOLS.md / skills)
        gateway_host: OpenClaw gateway host for sending WhatsApp (QR to owner)
        gateway_port: OpenClaw gateway port
        gateway_token: Bearer token for gateway (from openclaw.json or env)
    """
    browser_mode: str = "launch"
    chrome_host: str = "localhost"
    chrome_port: int = 9222
    headless: bool = True
    browser_channel: str = "chromium"
    browser_profile_dir: Path = LOG_DIR / "playwright-profile"
    confirmation_timeout_seconds: int = 60
    whatsapp_web_url: str = "https://web.whatsapp.com"
    page_load_timeout_ms: int = 60_000
    auth_check_timeout_ms: int = 15_000
    owner_phone: str = "+917484906010"
    gateway_host: str = "localhost"
    gateway_port: int = 18789
    gateway_token: str = ""

    def __post_init__(self):
        if os.getenv("WHATSAPP_STATUS_BROWSER_MODE"):
            self.browser_mode = os.getenv("WHATSAPP_STATUS_BROWSER_MODE").strip().lower()
        if os.getenv("CHROME_HOST"):
            self.chrome_host = os.getenv("CHROME_HOST").strip()
        if os.getenv("CHROME_PORT"):
            self.chrome_port = int(os.getenv("CHROME_PORT"))
        if os.getenv("WHATSAPP_STATUS_HEADLESS") is not None:
            self.headless = os.getenv("WHATSAPP_STATUS_HEADLESS", "true").strip().lower() in ("1", "true", "yes")
        if os.getenv("WHATSAPP_STATUS_BROWSER_CHANNEL"):
            self.browser_channel = os.getenv("WHATSAPP_STATUS_BROWSER_CHANNEL", "chromium").strip().lower()
        if os.getenv("WHATSAPP_STATUS_PROFILE_DIR"):
            self.browser_profile_dir = Path(os.getenv("WHATSAPP_STATUS_PROFILE_DIR")).expanduser().resolve()
        if os.getenv("WHATSAPP_STATUS_CONFIRMATION_TIMEOUT"):
            self.confirmation_timeout_seconds = int(os.getenv("WHATSAPP_STATUS_CONFIRMATION_TIMEOUT"))
        if os.getenv("WHATSAPP_STATUS_OWNER_PHONE"):
            self.owner_phone = os.getenv("WHATSAPP_STATUS_OWNER_PHONE").strip()
        if os.getenv("WHATSAPP_STATUS_GATEWAY_HOST"):
            self.gateway_host = os.getenv("WHATSAPP_STATUS_GATEWAY_HOST").strip()
        port_env = os.getenv("WHATSAPP_STATUS_GATEWAY_PORT")
        if port_env is not None and port_env != "":
            try:
                self.gateway_port = int(port_env)
            except ValueError:
                pass
        if not self.gateway_token:
            self.gateway_token = _read_gateway_token()

    @property
    def cdp_url(self) -> str:
        return f"http://{self.chrome_host}:{self.chrome_port}"

    @property
    def gateway_url(self) -> str:
        return f"http://{self.gateway_host}:{self.gateway_port}"


config = WhatsAppStatusConfig()


def ensure_directories() -> None:
    """Create log directory if missing."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    config.browser_profile_dir.mkdir(parents=True, exist_ok=True)
