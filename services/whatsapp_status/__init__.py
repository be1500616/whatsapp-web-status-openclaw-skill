"""
WhatsApp Status Service
=======================

Automates WhatsApp Web status updates (text or image) via browser automation.
Integrates with OpenClaw so the AI can fulfill "set my WhatsApp status to X"
or "post this image as my status".

Components:
    - domain: Result types and value objects
    - ports: Browser session interface
    - use_cases: Check auth, set text status, set image status
    - adapters: Playwright browser, CLI entrypoint
    - config: Settings (CDP/launch, headless, timeouts)

Usage:
    from services.whatsapp_status import WhatsAppStatusService

    service = WhatsAppStatusService()
    result = service.set_text_status("Hello world")
"""

from services.whatsapp_status.config import config, ensure_directories
from services.whatsapp_status.service import WhatsAppStatusService

ensure_directories()

__version__ = "1.0.0"
__all__ = ["config", "WhatsAppStatusService"]
