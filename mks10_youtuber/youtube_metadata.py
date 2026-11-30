"""Generate a title and description in a ChatGPT browser conversation."""

import time
from pathlib import Path

from playwright.sync_api import Page

from mks03_articulator.articlesWriter import CHATGPT_URL
from mks03_articulator.chatGptOperator import askGpt_and_Submit_WithoutLogin
from mks03_articulator.chatGptPage import (
    CHATGPT_COPY_SELECTOR,
    CHATGPT_DEFAULT_COPY_SELECTOR,
    click_chatgpt_copy_button,
    click_copy_response_default_button,
    normalize_short_response_text,
    wait_for_copied_text,
    wait_for_summary_results,
)
from util.playwrightUtil.browser_utility import BrowserUtility

DESCRIPTION_REQUEST_PATH = Path(__file__).resolve().parent / "DescriptionReq.txt"
RESPONSE_TIMEOUT_SECONDS = 10


def _remaining_seconds(deadline: float) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("Timeout waiting for the new ChatGPT response")
    return remaining


def _wait_for_new_response(
    page: Page, selector: str, previous_copy_count: int, deadline: float
) -> None:
    page.locator(selector).nth(previous_copy_count).wait_for(
        state="visible", timeout=max(1, int(_remaining_seconds(deadline) * 1000))
    )


def _copy_description(page: Page) -> str:
    previous_clipboard = page.evaluate("() => navigator.clipboard.readText()")
    copied = False
    try:
        page.evaluate("() => navigator.clipboard.writeText('')")
        click_chatgpt_copy_button(page)
        description = wait_for_copied_text(page)
        copied = True
        return description
    finally:
        if not copied:
            page.evaluate("(text) => navigator.clipboard.writeText(text)", previous_clipboard)


def generate_title_and_description(title_prompt: str) -> tuple[str, str]:
    """Submit two prompts and return the short title and copied description."""
    if not isinstance(title_prompt, str):
        raise TypeError("title_prompt must be a string")
    if not title_prompt.strip():
        raise ValueError("title_prompt must not be empty")
    description_prompt = DESCRIPTION_REQUEST_PATH.read_text(encoding="utf-8")
    if not description_prompt.strip():
        raise ValueError(f"Description prompt is empty: {DESCRIPTION_REQUEST_PATH}")

    browser = BrowserUtility()
    try:
        page = browser.launch_browser(
            url=CHATGPT_URL, headless=False, browser_type="chromium"
        )
        if browser.context is None:
            raise RuntimeError("Browser context is unavailable")
        browser.context.grant_permissions(
            ["clipboard-read", "clipboard-write"], origin=CHATGPT_URL.rstrip("/")
        )
        page.bring_to_front()
        page.wait_for_timeout(2_000)

        copy_count = page.locator(CHATGPT_DEFAULT_COPY_SELECTOR).count()
        askGpt_and_Submit_WithoutLogin(page, title_prompt)
        page.wait_for_timeout(RESPONSE_TIMEOUT_SECONDS * 1000)
        deadline = time.monotonic() + RESPONSE_TIMEOUT_SECONDS
        _wait_for_new_response(page, CHATGPT_DEFAULT_COPY_SELECTOR, copy_count, deadline)
        title = normalize_short_response_text(click_copy_response_default_button(page))
        page.wait_for_timeout(2000)
        copy_count = page.locator(CHATGPT_COPY_SELECTOR).count()
        askGpt_and_Submit_WithoutLogin(page, description_prompt)
        deadline = time.monotonic() + RESPONSE_TIMEOUT_SECONDS
        _wait_for_new_response(page, CHATGPT_COPY_SELECTOR, copy_count, deadline)
        if not wait_for_summary_results(page, timeout_seconds=_remaining_seconds(deadline)):
            raise TimeoutError("Timeout waiting for the ChatGPT description")
        description = _copy_description(page)
        return title, description
    finally:
        browser.quit_browser()
        time.sleep(3)
