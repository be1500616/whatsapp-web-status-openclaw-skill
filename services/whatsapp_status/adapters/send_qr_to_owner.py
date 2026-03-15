"""
Send WhatsApp Web QR code to owner phone via OpenClaw gateway.

When authentication is not present, the service can capture the QR code
and send it to the owner number (from TOOLS.md / skills) so they can scan
and log in.
"""

import logging
import time
from pathlib import Path
from typing import Optional

import requests

from services.whatsapp_status.adapters.selectors import WhatsAppSelectors
from services.whatsapp_status.config import config
from services.whatsapp_status.config import LOG_DIR
from services.whatsapp_status.ports.browser import BrowserSession

logger = logging.getLogger(__name__)

QR_MESSAGE = (
    "WhatsApp Status service: not logged in. "
    "Scan this QR code in WhatsApp (Linked devices) to log in to WhatsApp Web."
)


def send_qr_to_owner(browser: BrowserSession) -> bool:
    """
    Capture the QR code from the current page and send it to the owner via gateway.

    Returns True if capture and send succeeded, False otherwise.
    """
    owner = (config.owner_phone or "").strip().replace(" ", "").replace("-", "")
    if not owner:
        logger.warning("No owner phone configured; skip sending QR")
        return False
    if not owner.startswith("+"):
        owner = f"+{owner}"

    selectors = WhatsAppSelectors()
    # Try QR container; fallback to full page screenshot if selector missing
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    qr_path = LOG_DIR / f"qr_{int(time.time())}.png"
    try:
        if browser.is_visible(selectors.QR_CONTAINER, timeout_ms=5000):
            browser.screenshot_selector(selectors.QR_CONTAINER, qr_path, timeout_ms=5000)
        else:
            # Fallback: full page screenshot (QR is visible on login page)
            browser.screenshot_page(qr_path)
    except Exception as e:
        logger.warning("Failed to capture QR screenshot: %s", e)
        return False

    if not qr_path.exists() or qr_path.stat().st_size == 0:
        logger.warning("QR screenshot empty or missing")
        return False

    # Send via gateway tools/invoke
    try:
        headers = {"Content-Type": "application/json"}
        if config.gateway_token:
            headers["Authorization"] = f"Bearer {config.gateway_token}"
        payload = {
            "tool": "whatsapp_send",
            "args": {
                "to": owner,
                "message": QR_MESSAGE,
                "media": str(qr_path.resolve()),
            },
            "action": "json",
        }
        response = requests.post(
            f"{config.gateway_url}/tools/invoke",
            json=payload,
            headers=headers,
            timeout=30,
        )
        if response.status_code == 200:
            data = response.json()
            if data.get("ok"):
                logger.info("QR code sent to owner %s", owner)
                return True
            logger.warning("Gateway returned not ok: %s", data.get("error"))
        else:
            logger.warning("Gateway returned %s: %s", response.status_code, response.text[:200])
    except requests.exceptions.ConnectionError:
        logger.warning("Cannot connect to gateway at %s", config.gateway_url)
    except Exception as e:
        logger.warning("Failed to send QR to owner: %s", e)
    finally:
        try:
            if qr_path.exists():
                qr_path.unlink()
        except Exception:
            pass
    return False
