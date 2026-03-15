---
name: whatsapp-status
description: Set WhatsApp status (text or image) via WhatsApp Web automation. Use when the user asks to set, post, or update their WhatsApp status with text or an image.
metadata:
  openclaw:
    emoji: "📱"
---

# WhatsApp Status

When a **human asks to set a WhatsApp status** (text or image), use this
service. It supports headed CDP, headless CDP, and launch mode. The current
working confirmation rule is the `My status` card in WhatsApp Web itself.

## When to use

- User says: "set my WhatsApp status to …", "post … as my status", "update my status with …", "put this image on my WhatsApp status", "post this picture as my status", or similar.
- You have either: **text** to post, or an **image file path** (and optional caption). For images, **always use an absolute path**.

## How to run (OpenClaw agent)

From the **OpenClaw repo root** (so `services` is on the Python path).

Preferred runtime order:

1. **Connect mode with CDP** when a reusable authenticated Chrome profile is available.
2. **Headless CDP** for autonomous runs with the same authenticated profile.
3. **Launch mode** only when CDP is not available.

For connect mode, start Chrome with the helper script instead of hand-rolling
flags:

```bash
./scripts/start-chrome-cdp.sh
```

For headless connect mode:

```bash
CHROME_PORT=9223 CHROME_HEADLESS=1 ./scripts/start-chrome-cdp.sh
```

**Text status:**
```bash
WHATSAPP_STATUS_BROWSER_MODE=connect python -m services.whatsapp_status set-text "The exact text to post"
```

**Image status (use absolute path):**
```bash
WHATSAPP_STATUS_BROWSER_MODE=connect python -m services.whatsapp_status set-image /absolute/path/to/image.jpg
```
With caption:
```bash
WHATSAPP_STATUS_BROWSER_MODE=connect python -m services.whatsapp_status set-image /absolute/path/to/image.jpg --caption "Optional caption"
```
Supported image types include JPG and PNG. If the user provides a relative path or a path in the workspace, resolve it to an **absolute path** before calling the CLI.

For headless CDP runs, add `CHROME_PORT=9223` (or the chosen port) to the
service command as well.

## Requirements

- **Playwright** installed: `pip install playwright` then `playwright install chromium`.
- **Browser mode** (choose one):
  - **Launch (default):** Service launches persistent Playwright Chromium. Use when CDP is unavailable.
  - **Connect (recommended):** Start Chrome with `./scripts/start-chrome-cdp.sh`, log in to [web.whatsapp.com](https://web.whatsapp.com), then set `WHATSAPP_STATUS_BROWSER_MODE=connect`.
  - **Headless connect (best for AI automation):** `CHROME_PORT=9223 CHROME_HEADLESS=1 ./scripts/start-chrome-cdp.sh`, then run the service with `WHATSAPP_STATUS_BROWSER_MODE=connect CHROME_PORT=9223`.

## When not authenticated

If WhatsApp Web is not logged in, the service **sends the QR code to the owner’s phone** (the number in **TOOLS.md** → "Owner WhatsApp (for clarification pings)") so the owner can scan and log in. Tell the user: "WhatsApp wasn’t logged in; the QR code was sent to the owner. Please scan it to log in, then try again."

Owner number can be overridden with `WHATSAPP_STATUS_OWNER_PHONE`. Gateway (for sending the QR) uses OpenClaw gateway from config; ensure the gateway is running so the QR can be delivered.

## Confirmation and debugging

- **Exit 0 + message:** Status posted and confirmed. Tell the user it’s done.
- **Exit 1:** Report the printed message (e.g. not authenticated, file not found, confirmation timeout, "Send button not found"). If the message says the QR was sent to the owner, tell the user to scan it and try again.
- **Do not trust composer success alone.** The post is only confirmed when the `My status` card changes from `Sending...` to a timestamp such as `Today at 6:12 pm` or `Yesterday at ...`.
- For image status, the card may not show the caption text. A new timestamp on `My status` is still the correct confirmation signal.
- If debugging is needed, inspect the WhatsApp Web DOM on the status panel first. The two most important checks are:
  - `button[aria-label="Add Status"]` opens the mode picker.
  - The `My status` card gets a finalized timestamp after send.

## Resilience

The service uses multiple selectors and fallbacks for WhatsApp Web's current
UI (`Status` → `Add Status` → `Text` or `Photos & videos`). For image status
it writes directly to WhatsApp Web's hidden `input[type="file"]`, so there is
no native file-picker dependency and the same flow works in headless mode.

## Product flow

If the user wants a product status:

1. Use the product catalogue skill to locate the product copy and image.
2. Keep the caption short.
3. Use an **absolute** image path.
4. Prefer image + caption for products unless the user asked for text only.

## Service location

- Code: `services/whatsapp_status/`
- Details: `services/whatsapp_status/README.md`
