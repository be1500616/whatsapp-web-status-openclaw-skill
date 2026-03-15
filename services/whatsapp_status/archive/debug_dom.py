"""
Connect to Chrome on 9222, go to WhatsApp Web, dump DOM selectors for debugging.
Run: python debug_dom.py (from repo root, with Chrome already on 9222 and WhatsApp open)
"""
import sys
from pathlib import Path
_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(_root))

from playwright.sync_api import sync_playwright

def main():
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp("http://localhost:9222")
        if browser.contexts:
            ctx = browser.contexts[0]
            pages = ctx.pages
        else:
            ctx = browser.new_context()
            pages = []
        if not pages:
            page = ctx.new_page()
        else:
            page = pages[0]
        # Ensure we're on WhatsApp Web
        if "whatsapp" not in (page.url or ""):
            page.goto("https://web.whatsapp.com", wait_until="networkidle")
            page.wait_for_timeout(8000)
        else:
            page.reload(wait_until="networkidle")
            page.wait_for_timeout(8000)

        out = []
        # Click Status tab to open status panel, then dump again
        try:
            for sel in ['[data-icon="status"]', '[aria-label="Status"]', 'span:has-text("Status")']:
                try:
                    page.click(sel, timeout=5000)
                    break
                except Exception:
                    continue
            page.wait_for_timeout(3000)
            out.append("=== AFTER CLICKING STATUS TAB ===")
            out.append("body text snippet (status panel): " + str(page.evaluate("() => document.body ? document.body.innerText.slice(0, 1200) : ''")))
            icons_after = page.evaluate("""() => {
                const els = document.querySelectorAll('[data-icon]');
                return Array.from(els).slice(0, 80).map(e => e.getAttribute('data-icon'));
            }""")
            out.append("data-icon (after): " + str(icons_after))
            aria_after = page.evaluate("""() => {
                const els = document.querySelectorAll('[aria-label]');
                return Array.from(els).slice(0, 80).map(e => e.getAttribute('aria-label'));
            }""")
            out.append("aria-label (after): " + str(aria_after))
        except Exception as e:
            out.append("Status tab click failed: " + str(e))

            # Click "Add Status" to open composer, then dump
        try:
            page.click('[aria-label="Add Status"]', timeout=5000)
            page.wait_for_timeout(2000)
            # Photos & videos tab (for image flow)
            try:
                page.click('[aria-label="Photos & videos"]', timeout=3000)
                page.wait_for_timeout(2000)
            except Exception:
                pass
            file_inputs = page.evaluate("""() => {
                const els = document.querySelectorAll('input[type="file"]');
                return Array.from(els).map(e => ({ accept: e.getAttribute('accept'), name: e.getAttribute('name'), id: e.id }));
            }""")
            out.append("file inputs (after Add Status + Photos): " + str(file_inputs))
            out.append("\n=== AFTER CLICKING ADD STATUS (composer open) ===")
            out.append("body text (first 600): " + str(page.evaluate("() => document.body ? document.body.innerText.slice(0, 600) : ''")))
            ce_count = page.evaluate("""() => {
                const els = document.querySelectorAll('div[contenteditable="true"]');
                return els.length;
            }""")
            out.append("contenteditable count: " + str(ce_count))
            ce_info = page.evaluate("""() => {
                const els = document.querySelectorAll('div[contenteditable="true"]');
                return Array.from(els).slice(0, 10).map(e => ({
                    ariaLabel: e.getAttribute('aria-label'),
                    dataTab: e.getAttribute('data-tab'),
                    placeholder: e.getAttribute('aria-placeholder'),
                    parent: e.parentElement ? e.parentElement.getAttribute('aria-label') || e.parentElement.className.slice(0, 80) : null
                }));
            }""")
            out.append("contenteditable info: " + str(ce_info))
            # Click "Text" tab to get text composer
            try:
                page.click('[aria-label="Text"]', timeout=5000)
                page.wait_for_timeout(2000)
                ce_count2 = page.evaluate("""() => document.querySelectorAll('div[contenteditable="true"]').length""")
                ce_info2 = page.evaluate("""() => {
                    const els = document.querySelectorAll('div[contenteditable="true"]');
                    return Array.from(els).slice(0, 10).map(e => ({
                        ariaLabel: e.getAttribute('aria-label'),
                        dataTab: e.getAttribute('data-tab'),
                        placeholder: e.getAttribute('aria-placeholder')
                    }));
                }""")
                out.append("After Text tab click - contenteditable count: " + str(ce_count2) + " info: " + str(ce_info2))
            except Exception as e3:
                out.append("Text tab click failed: " + str(e3))
        except Exception as e2:
            out.append("Add Status click failed: " + str(e2))

        out.append("\n=== data-icon values (main) ===")
        out.append("=== data-icon values ===")
        icons = page.evaluate("""() => {
            const els = document.querySelectorAll('[data-icon]');
            return Array.from(els).slice(0, 80).map(e => e.getAttribute('data-icon'));
        }""")
        out.append(str(icons))

        out.append("\n=== data-testid values ===")
        testids = page.evaluate("""() => {
            const els = document.querySelectorAll('[data-testid]');
            return Array.from(els).slice(0, 50).map(e => e.getAttribute('data-testid'));
        }""")
        out.append(str(testids))

        out.append("\n=== aria-label (status, menu, search, chat, new) ===")
        aria = page.evaluate("""() => {
            const els = document.querySelectorAll('[aria-label]');
            return Array.from(els).slice(0, 60).map(e => e.getAttribute('aria-label'));
        }""")
        out.append(str(aria))

        out.append("\n=== body text snippet (first 800 chars) ===")
        body_text = page.evaluate("() => document.body ? document.body.innerText.slice(0, 800) : ''")
        out.append(str(body_text))

        out.append("\n=== contenteditable divs ===")
        ce = page.evaluate("""() => {
            const els = document.querySelectorAll('div[contenteditable="true"]');
            return els.length;
        }""")
        out.append(str(ce))

        out.append("\n=== role=textbox / searchbox ===")
        roles = page.evaluate("""() => {
            const els = document.querySelectorAll('[role="textbox"], [role="searchbox"], [role="button"]');
            return Array.from(els).slice(0, 30).map(e => ({ role: e.getAttribute('role'), label: e.getAttribute('aria-label'), tag: e.tagName }));
        }""")
        out.append(str(roles))

        result = "\n".join(out)
        print(result)
        out_path = Path(__file__).parent / "debug_dom_output.txt"
        out_path.write_text(result, encoding="utf-8")
        print(f"\nWrote {out_path}")
        browser.close()

if __name__ == "__main__":
    main()
