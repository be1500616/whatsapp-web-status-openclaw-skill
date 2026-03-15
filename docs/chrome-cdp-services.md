# Browser automation for OpenClaw services (IndiaMart + WhatsApp Status)

Both services run **autonomously in headless mode** by default: no manual Chrome startup or login in an existing browser. Playwright launches Chromium and drives it for cookie extraction (IndiaMart) and status posting (WhatsApp).

---

## 1. Autonomous (headless) mode (default)

- **IndiaMart:** Playwright launches headless Chromium, navigates to seller.indiamart.com, and reads cookies. If not logged in (fresh profile), no cookies are returned; the service uses **cached cookies** if present, or reports UNAVAILABLE and the cron cycle continues (lead fetch may fail with auth error until cookies are cached from a prior login).
- **WhatsApp Status:** Playwright launches a **persistent** browser profile and opens WhatsApp Web. If not authenticated, the service detects the QR screen and can **send the QR code to the owner phone** (when gateway is configured) so the owner can scan and log in. No manual Chrome or CDP port required after the first profile bootstrap.

**Defaults:** IndiaMart uses headless Playwright only. WhatsApp Status uses `browser_mode=launch` and `headless=True` (overridable via env).

**Requirements:**  
- `playwright` installed and browsers installed: `pip install playwright` then `playwright install chromium` (for both services).

---

## 2. Optional: connect to existing Chrome (WhatsApp Status only)

If you prefer to attach to an already-running Chrome (e.g. with a persistent WhatsApp session):

1. Start Chrome with remote debugging:  
   `./scripts/start-chrome-cdp.sh`
2. Log in to [web.whatsapp.com](https://web.whatsapp.com) in that browser.
3. Set `WHATSAPP_STATUS_BROWSER_MODE=connect` and optionally `CHROME_HOST` / `CHROME_PORT` (default localhost:9222).

For a headless authenticated CDP session:

```bash
CHROME_PORT=9223 CHROME_HEADLESS=1 ./scripts/start-chrome-cdp.sh
WHATSAPP_STATUS_BROWSER_MODE=connect CHROME_PORT=9223 .venv/bin/python -m services.whatsapp_status set-text "Today schedule is updated."
```

`start-chrome-cdp.sh` adds a normal Chrome user agent and anti-automation flag in headless mode so WhatsApp Web does not show the unsupported-browser screen. On macOS it prefers Chrome for Testing when available, because it works more reliably with remote debugging on the main Chrome profile.

IndiaMart no longer uses a running Chrome; it always uses headless Playwright for cookie extraction.

---

## 3. Environment variables

**WhatsApp Status (launch mode is default):**

| Variable | Meaning | Default |
|----------|--------|--------|
| `WHATSAPP_STATUS_BROWSER_MODE` | `launch` or `connect` | `launch` |
| `WHATSAPP_STATUS_HEADLESS` | Run headless (launch mode) | `true` |
| `WHATSAPP_STATUS_PROFILE_DIR` | Persistent launch-mode profile dir | `logs/whatsapp_status/playwright-profile` |
| `CHROME_HOST` / `CHROME_PORT` | Used only when `browser_mode=connect` | localhost, 9222 |
| `CHROME_HEADLESS` | Used only by `scripts/start-chrome-cdp.sh` | `0` |
| `WHATSAPP_STATUS_OWNER_PHONE` | Phone to send QR to when not authenticated | (from config) |
| `WHATSAPP_STATUS_GATEWAY_*` | Gateway for sending QR to owner | (from openclaw.json / env) |

**IndiaMart:** No Chrome/CDP env needed for headless mode. Optional `INDIAMART_*` for API (base_url, max_pages, etc.) in `services/indiamart/config.py`.

---

## 4. When not logged in / not authenticated

- **IndiaMart:** Cookie refresh runs in headless browser; without a session you get no cookies. The service loads **cached cookies** (e.g. from a previous run or one-time login) when refresh fails. If cache is empty, lead fetch will fail with an auth error until valid cookies are available (e.g. after a one-time login with a persistent profile or manual cookie cache).
- **WhatsApp Status:** If WhatsApp Web is not authenticated, the service tries to capture the QR code and send it to the owner phone via the gateway. It then returns a clear message (e.g. "QR code was sent to the owner—please scan it to log in"). Ensure the gateway is running and `WHATSAPP_STATUS_OWNER_PHONE` is set if you want QR delivery.

---

## 5. OpenClaw AI agent

The agent runs the services in the same environment. No manual Chrome startup is required when using defaults (headless). For WhatsApp Status, ensure Playwright and Chromium are installed; for IndiaMart the same. If WhatsApp is not authenticated, the agent will report that the QR was sent to the owner (when configured) or ask the user to log in.

For headless WhatsApp media posts, the service bypasses the native file picker completely by writing the media path to WhatsApp Web's hidden file input. That is the same mechanism used in both headed and headless CDP runs.

---

## 6. Related docs

- **Browser extension (different use case):** [browser-cdp-setup.md](./browser-cdp-setup.md) – OpenClaw extension relay on port 18792 for controlling a tab via the gateway. That is separate from the **services** above (IndiaMart headless Playwright, WhatsApp launch or connect).
