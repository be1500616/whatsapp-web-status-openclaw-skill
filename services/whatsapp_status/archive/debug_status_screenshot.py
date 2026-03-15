"""
Capture a screenshot of the WhatsApp Web Status panel via Chrome CDP.

Usage (from repo root, Chrome on 9222, WhatsApp Web logged in):

    python -m services.whatsapp_status screenshot before
    python -m services.whatsapp_status screenshot after

Writes PNGs to logs/whatsapp_status/status-{label}-{timestamp}.png
"""

import sys
from datetime import datetime
from pathlib import Path

# Allow direct run: python path/to/debug_status_screenshot.py
_root = Path(__file__).resolve().parent.parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from playwright.sync_api import sync_playwright

from services.whatsapp_status.config import LOG_DIR, config


def capture_status_screenshot(label: str) -> Path:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_path = LOG_DIR / f"status-{label}-{ts}.png"

    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(config.cdp_url)
        try:
            if browser.contexts:
                ctx = browser.contexts[0]
                page = ctx.pages[0] if ctx.pages else ctx.new_page()
            else:
                ctx = browser.new_context()
                page = ctx.new_page()

            # Ensure we're on WhatsApp Web
            if "whatsapp" not in (page.url or "").lower():
                page.goto(config.whatsapp_web_url, wait_until="networkidle")
                page.wait_for_timeout(5000)

            # Click Status tab to show status list
            try:
                for sel in ['[data-icon="status"]', '[aria-label="Status"]', 'span:has-text("Status")']:
                    try:
                        page.click(sel, timeout=5000)
                        break
                    except Exception:
                        continue
                page.wait_for_timeout(4000)
            except Exception:
                # Even if this fails, still capture the page as-is
                pass

            page.screenshot(path=str(out_path), full_page=True)
            print(f"Wrote screenshot to {out_path}")
            return out_path
        finally:
            browser.close()


def main() -> None:
    label = sys.argv[1] if len(sys.argv) > 1 else "snapshot"
    capture_status_screenshot(label)


if __name__ == "__main__":
    main()

