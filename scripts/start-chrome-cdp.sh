#!/usr/bin/env bash
# Start Chrome with remote debugging for OpenClaw services (IndiaMart + WhatsApp Status).
# Use the same Chrome profile so both services see your logged-in sessions.
# See: docs/chrome-cdp-services.md

set -e

PORT="${CHROME_PORT:-9222}"
USER_DATA_DIR="${CHROME_USER_DATA_DIR:-}"
HEADLESS="${CHROME_HEADLESS:-0}"
CHROME_BIN="${CHROME_BIN:-}"
CHROME_LANGUAGE="${CHROME_LANGUAGE:-en-GB}"
CHROME_WINDOW_SIZE="${CHROME_WINDOW_SIZE:-1440,900}"
CHROME_UA="${CHROME_UA:-Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36}"

find_chrome_for_testing() {
  case "$(uname -s)" in
    Darwin)
      ls -d /tmp/puppeteer-browsers/chrome/*/chrome-mac-arm64/Google\ Chrome\ for\ Testing.app/Contents/MacOS/Google\ Chrome\ for\ Testing 2>/dev/null | tail -n 1
      ;;
    Linux)
      ls -d /tmp/puppeteer-browsers/chrome/*/chrome-linux64/chrome 2>/dev/null | tail -n 1
      ;;
  esac
}

case "$(uname -s)" in
  Darwin)
    if [[ -z "$CHROME_BIN" ]]; then
      CHROME_BIN="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
      if [[ "$HEADLESS" == "1" || "$HEADLESS" == "true" ]]; then
        CFT_BIN="$(find_chrome_for_testing)"
        if [[ -n "$CFT_BIN" ]]; then
          CHROME_BIN="$CFT_BIN"
        fi
      fi
    fi
    if [[ -z "$USER_DATA_DIR" ]]; then
      USER_DATA_DIR="$HOME/Library/Application Support/Google/Chrome"
    fi
    ;;
  Linux)
    if [[ -z "$CHROME_BIN" ]]; then
      if command -v google-chrome &>/dev/null; then
        CHROME_BIN="google-chrome"
      elif command -v chromium &>/dev/null; then
        CHROME_BIN="chromium"
      else
        CFT_BIN="$(find_chrome_for_testing)"
        if [[ -n "$CFT_BIN" ]]; then
          CHROME_BIN="$CFT_BIN"
        else
          echo "Install Google Chrome, Chromium, or Chrome for Testing." >&2
          exit 1
        fi
      fi
    fi
    if [[ -z "$USER_DATA_DIR" ]]; then
      USER_DATA_DIR="$HOME/.config/google-chrome"
    fi
    ;;
  *)
    echo "Unsupported OS. Start Chrome manually with --remote-debugging-port=$PORT" >&2
    exit 1
    ;;
esac

if [[ -z "$CHROME_BIN" ]]; then
  echo "Chrome binary not found." >&2
  exit 1
fi

args=(
  "--remote-debugging-port=$PORT"
  "--user-data-dir=$USER_DATA_DIR"
)

if [[ "$HEADLESS" == "1" || "$HEADLESS" == "true" ]]; then
  args+=(
    "--headless=new"
    "--disable-blink-features=AutomationControlled"
    "--window-size=$CHROME_WINDOW_SIZE"
    "--lang=$CHROME_LANGUAGE"
    "--user-agent=$CHROME_UA"
    "about:blank"
  )
fi

exec "$CHROME_BIN" "${args[@]}"
