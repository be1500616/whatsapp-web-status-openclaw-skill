# WhatsApp Status Service

Automates WhatsApp Web status updates (text or image) so OpenClaw can fulfill user requests like "set my WhatsApp status to X" or "post this image as my status."

## Features

- **Auth check**: Verifies WhatsApp Web is logged in before posting.
- **Text status**: Post plain text status.
- **Image status**: Post image from local path with optional caption.
- **Confirmation**: Waits for the `My status` card to leave `Sending...` and show a finalized timestamp like `Today at 6:12 pm`.
- **Headless and headed**: Works with launched Chromium (default headless) or existing Chrome via CDP.

## Architecture

Clean layering:

- **domain**: `StatusResult` (success / unconfirmed / auth_failed / validation_error / browser_error).
- **ports**: `BrowserSession` interface (navigate, click, fill, set_input_files, wait_for_selector, evaluate, close).
- **use_cases**: `CheckAuthUseCase`, `SetTextStatusUseCase`, `SetImageStatusUseCase`; shared `confirm_status_posted`.
- **adapters**: Playwright implementation of `BrowserSession`, centralized WhatsApp Web selectors in `adapters/selectors.py`.
- **CLI**: `set-text` and `set-image` subcommands only.

## Configuration

Environment variables (optional):

| Variable | Meaning | Default |
|----------|--------|--------|
| `WHATSAPP_STATUS_BROWSER_MODE` | `connect` or `launch` | `launch` |
| `CHROME_HOST` | Chrome debugging host (connect mode) | `localhost` |
| `CHROME_PORT` | Chrome debugging port (connect mode) | `9222` |
| `WHATSAPP_STATUS_HEADLESS` | Run headless (launch mode) | `true` |
| `WHATSAPP_STATUS_BROWSER_CHANNEL` | Playwright channel for launch mode (`chromium` or `chrome`) | `chromium` |
| `WHATSAPP_STATUS_PROFILE_DIR` | Persistent Playwright profile dir for launch mode | `logs/whatsapp_status/playwright-profile` |
| `WHATSAPP_STATUS_CONFIRMATION_TIMEOUT` | Seconds to wait for confirmation | `60` |
| `WHATSAPP_STATUS_OWNER_PHONE` | Phone to send QR code to when not authenticated (see TOOLS.md) | `+917484906010` |
| `WHATSAPP_STATUS_GATEWAY_HOST` | Gateway host for sending QR to owner | `localhost` |
| `WHATSAPP_STATUS_GATEWAY_PORT` | Gateway port | `18789` |
| `WHATSAPP_STATUS_GATEWAY_TOKEN` | Bearer token for gateway (optional; else from openclaw.json) | — |

**Launch mode (default, autonomous):** Playwright launches a **persistent** Chromium profile, so WhatsApp Web login can survive across service runs. No manual Chrome or CDP port is required. When not authenticated, the service can send the WhatsApp Web QR code to the **owner phone number** (from TOOLS.md) via the OpenClaw gateway so the owner can scan and log in. Set `WHATSAPP_STATUS_OWNER_PHONE` and ensure the gateway is running for QR delivery.

**Connect mode (optional):** To use an existing Chrome with WhatsApp Web already open, set `WHATSAPP_STATUS_BROWSER_MODE=connect`, start Chrome with `./scripts/start-chrome-cdp.sh`, and run the CLI. The service disconnects after each run and leaves the external Chrome window open. For headless CDP runs, start Chrome with `CHROME_HEADLESS=1`; the script applies a normal Chrome user agent so WhatsApp Web does not fall back to the unsupported-browser page. See [Browser automation for OpenClaw services](../../docs/chrome-cdp-services.md).

## CLI

From the OpenClaw repo root (so `services` is importable):

```bash
# Text status
python -m services.whatsapp_status set-text "Hello world"

# Image status with optional caption
python -m services.whatsapp_status set-image /path/to/image.jpg --caption "My caption"

# First-time login/bootstrap with the same persistent profile
WHATSAPP_STATUS_HEADLESS=false python -m services.whatsapp_status set-text "Bootstrap"
```

Exit code 0 on success, 1 on failure. Output is the result message.

## Confirmation rule

The service now treats the `My status` card as the source of truth:

- `Sending...` means the post is still in flight.
- `Today at ...` or `Yesterday at ...` on the same card means WhatsApp finalized the post.
- The service waits up to `WHATSAPP_STATUS_CONFIRMATION_TIMEOUT` seconds for that timestamped state before failing.

For image statuses, the card may not echo the caption text. The finalized timestamp is still the confirmation signal.

## OpenClaw integration

- The AI can run the CLI via `exec` when the user asks to set a WhatsApp status (text or image).
- Add a skill or tool description that tells the agent to run:
  - `python -m services.whatsapp_status set-text "<text>"` for text status,
  - `python -m services.whatsapp_status set-image <path> [--caption "..."]` for image status.
- Ensure Playwright is installed (`pip install playwright && playwright install chromium`).

## Dependencies

- Python 3.8+
- Playwright: `pip install playwright` then `playwright install chromium`

## Setup and testing

**Using the project venv** (recommended):

```bash
# From OpenClaw repo root
python3 -m venv .venv
.venv/bin/pip install playwright
.venv/bin/playwright install chromium

# Run CLI (launch mode; first run may require QR login)
.venv/bin/python -m services.whatsapp_status set-text "Test"

# Recommended one-time bootstrap if the persistent profile is not logged in yet
WHATSAPP_STATUS_HEADLESS=false .venv/bin/python -m services.whatsapp_status set-text "Bootstrap"

# After login is stored in the persistent profile, headless runs can post autonomously
WHATSAPP_STATUS_HEADLESS=true .venv/bin/python -m services.whatsapp_status set-text "Daily status"

# Run unit tests
.venv/bin/python -m unittest discover -s services/whatsapp_status/tests -v
```

**E2E with connect mode** (full status flow):

1. Start Chrome with debugging:  
   `./scripts/start-chrome-cdp.sh`
2. In that browser, open [web.whatsapp.com](https://web.whatsapp.com) and log in (scan QR).
3. Run:  
   `WHATSAPP_STATUS_BROWSER_MODE=connect .venv/bin/python -m services.whatsapp_status set-text "Hello"`  
   The service attaches to that Chrome and posts the status.

**Headless connect mode** (authenticated CDP session, no picker UI):

```bash
CHROME_PORT=9223 CHROME_HEADLESS=1 ./scripts/start-chrome-cdp.sh
WHATSAPP_STATUS_BROWSER_MODE=connect CHROME_PORT=9223 .venv/bin/python -m services.whatsapp_status set-image /absolute/path/to/image.png --caption "Fresh arrivals today."
```

The image flow does not use the native file picker. It writes the file path directly into WhatsApp Web's hidden `input[type="file"]`, which is what makes the same flow work in headless mode.

If Chrome is not running in connect mode, you get:  
`Chrome is not running. For connect mode, start Chrome with: --remote-debugging-port=9222`

## Selectors

WhatsApp Web selectors are in `adapters/selectors.py`. Current WhatsApp Web uses a two-step flow on existing accounts: `Add Status` first, then a mode picker (`Text` or `Photos & videos`) before the actual composer. Prefer `aria-label` and `data-icon` fallbacks where stable.

## Archive

One-off debugging scripts and DOM snapshots are kept under `services/whatsapp_status/archive/`. They are intentionally outside the production service path.

## Headless readiness

Headless mode is designed to work from the same persistent profile directory on every run.

1. Run once with `WHATSAPP_STATUS_HEADLESS=false` using the target `WHATSAPP_STATUS_PROFILE_DIR`.
2. Log in to WhatsApp Web in that launched profile, or scan the QR code delivered by the gateway.
3. Reuse the same profile dir for scheduled or autonomous headless runs.

If you point headless mode at a fresh empty profile, the service should correctly fail with `AUTH_FAILED` instead of pretending the status was posted.

If you prefer CDP instead of Playwright launch mode, use `CHROME_HEADLESS=1 ./scripts/start-chrome-cdp.sh`. On macOS this prefers Chrome for Testing when available, because the default Chrome app can reject remote debugging on the main profile.
