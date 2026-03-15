"""
WhatsApp Web selectors (centralized).

WhatsApp Web is a React SPA; selectors may change with updates.
Multiple fallbacks for auth and status flow for resilience.
"""

from typing import Iterator, Tuple


class WhatsAppSelectors:
    """
    Selectors for WhatsApp Web status flow.

    Provides fallback lists for auth and status so the service works across
    WhatsApp Web and WhatsApp Business and minor DOM changes.
    """

    # ---- Auth / landing ----
    QR_OR_LOGIN = '[data-testid="qrcode"]'
    QR_CONTAINER = '[data-testid="qrcode"]'
    MAIN_APP = '[data-testid="default-user"]'
    SIDEBAR_MENU = '[data-icon="menu"]'
    CHAT_LIST = '[data-testid="chat-list"]'
    SEARCH_ICON = '[data-icon="search"]'
    CHAT_ICON = '[data-icon="chat"]'
    PROFILE_PHOTO = '[aria-label="Profile photo"]'

    # ---- Status entry ----
    STATUS_TAB = 'button[aria-label="Updates in Status"], [aria-label="Status"], button[aria-label="Status"]'
    # WhatsApp Web (refreshed) uses "Add Status" aria-label; older builds use "New status" / data-icon
    ADD_STATUS_BUTTON = 'button[aria-label="Add Status"], [aria-label="Add Status"]'
    MY_STATUS = 'button[aria-label="My status"], [role="button"][aria-label="My status"]'
    ADD_STATUS = '[data-icon="status-add"]'
    STATUS_TAB_FALLBACK = '[aria-label="Updates in Status"], button[aria-label*="Updates"], button[aria-label*="Status"], [title="Status"], span:has-text("Status"), [data-icon="status-refreshed"], [data-icon="status-filled-refreshed"]'
    NEW_STATUS_FALLBACK = '[aria-label="New status"], [title="New status"], button:has-text("New status")'
    # Status panel: "My status" card or "Click to add status update" area
    MY_STATUS_IN_PANEL = 'div[role="tabpanel"] span:has-text("My status"), section span:has-text("My status"), button:has-text("My status"), [role="button"]:has-text("My status")'
    NEW_STATUS_IN_PANEL = 'div[role="tabpanel"] button:has-text("New status"), div[role="tabpanel"] span:has-text("New status")'
    # Text "Click to add status update" is the clickable area in current WhatsApp Web
    CLICK_TO_ADD_STATUS = '[aria-label="Add Status"], span:has-text("Click to add status update"), button:has-text("Click to add status update"), [role="button"]:has-text("Click to add status update")'
    # After Add Status, composer shows "Photos & videos" and "Text" tabs
    COMPOSER_TEXT_TAB = '[role="menuitem"][aria-label="Text"], [aria-label="Text"], button:has-text("Text"), [role="button"]:has-text("Text"), div:has-text("Text")'
    COMPOSER_PHOTOS_TAB = '[role="menuitem"][aria-label="Photos & videos"], [aria-label="Photos & videos"], button:has-text("Photos & videos"), [role="button"]:has-text("Photos & videos"), div:has-text("Photos & videos")'

    # ---- Composer ----
    # Status composer: prefer inside Status drawer, then by data-tab, then exclude search box
    TEXT_INPUT = 'div[role="textbox"][aria-placeholder="Type a status"]'
    TEXT_INPUT_DATA_TAB = 'div[contenteditable="true"][data-tab="1"]'
    TEXT_INPUT_FALLBACK = 'div[contenteditable="true"][role="textbox"]:not([aria-label="Search input textbox"])'
    TEXT_INPUT_LEGACY = 'div[contenteditable="true"]'
    PHOTO_BUTTON = '[data-icon="image"]'
    ATTACH_MENU = '[data-icon="attach-menu-plus"]'
    FILE_INPUT = 'input[type="file"][accept*="image"]'
    FILE_INPUT_FALLBACK = 'input[type="file"]'
    SEND_BUTTON = '[role="button"][aria-label="Send"], button[aria-label="Send"], [aria-label="Send"]'
    SEND_STATUS = 'span[data-icon="send"], [data-icon="send"], [data-icon="send-filled"], [data-icon="send-refreshed"]'
    SEND_BUTTON_FALLBACK = '[aria-label="Send"], button[aria-label="Send"], [role="button"]:has([data-icon="send"]), [role="button"]:has([data-icon="send-filled"]), [role="button"]:has([data-icon="send-refreshed"])'

    # ---- Confirmation ----
    # In current WhatsApp Web, status ticks use data-icon="status-dblcheck" / "status-check"
    STATUS_SENT_INDICATOR = '[data-icon="status-dblcheck"], [data-icon="status-check"]'
    CONFIRM_POLL_INTERVAL = 4
    CONFIRM_TIMEOUT_DEFAULT = 60

    def auth_selector_fallbacks(self) -> Iterator[Tuple[str, str]]:
        """Yield (name, selector) for authenticated-state detection (order matters)."""
        yield ("main_app", self.MAIN_APP)
        yield ("sidebar_menu", self.SIDEBAR_MENU)
        yield ("chat_list", self.CHAT_LIST)
        yield ("search_icon", self.SEARCH_ICON)
        yield ("chat_icon", self.CHAT_ICON)
        yield ("profile_photo", self.PROFILE_PHOTO)
        yield ("status_tab", self.STATUS_TAB)
        yield ("status_tab_fallback", self.STATUS_TAB_FALLBACK)
        # Generic: search box or input (main panel loaded)
        yield ("searchbox", '[role="searchbox"]')
        yield ("search_placeholder", '[placeholder*="Search"], [placeholder*="search"]')
