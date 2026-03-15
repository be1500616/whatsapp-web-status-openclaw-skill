"""One-off debug: open WhatsApp Web, wait, save snapshot of what we see."""
import sys
from pathlib import Path

# Repo root on path
_root = Path(__file__).resolve().parent.parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from services.whatsapp_status.config import config
from services.whatsapp_status.adapters.playwright_browser import PlaywrightBrowserSession

def main():
    session = PlaywrightBrowserSession()
    session.start()
    try:
        session.navigate(config.whatsapp_web_url, wait_until="load")
        import time
        time.sleep(5)
        page = session._page
        # Save URL and body text
        url = page.url
        body_text = page.evaluate("() => document.body ? document.body.innerText.slice(0, 2000) : 'no body'")
        html_snippet = page.evaluate("() => document.body ? document.body.innerHTML.slice(0, 3000) : 'no body'")
        out = Path(__file__).parent / "debug_snapshot.txt"
        out.write_text(
            f"URL: {url}\n\n"
            f"Body text (first 2000 chars):\n{body_text}\n\n"
            f"HTML snippet (first 3000 chars):\n{html_snippet}\n",
            encoding="utf-8",
        )
        print(f"Wrote {out}")
    finally:
        session.close()

if __name__ == "__main__":
    main()
