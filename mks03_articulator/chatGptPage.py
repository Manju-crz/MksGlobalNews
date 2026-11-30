import time

from playwright.sync_api import Locator, Page

CHATGPT_INPUT_SELECTOR = (
    '[data-composer-input] '
    '[contenteditable="true"][role="textbox"][data-composer-markdown]'
)
CHATGPT_SUBMIT_SELECTOR = '//button[@type="submit"][@aria-label="Send"]'
STOP_GENERATING_SELECTOR = '//button[@data-stop-label="Stop generating"]'
SHORT_RESPONSE_SELECTOR = '//p[@data-d-component="text"]/span[@data-d-component="text"]'
CHATGPT_COPY_SELECTOR = '//button[@aria-label="Copy"]'
CHATGPT_DEFAULT_COPY_SELECTOR = '//button[@aria-label="Copy response"]'
SUMMARY_RESULT_TIMEOUT_SECONDS = 59
SUMMARY_RESULT_POLL_INTERVAL_SECONDS = 1
CLIPBOARD_TIMEOUT_SECONDS = 5
CLIPBOARD_POLL_INTERVAL_MS = 100


def enter_chatgpt_input(page: Page, input_text: str) -> None:
    """Fill the ChatGPT composer using stable DOM attributes."""
    if not isinstance(input_text, str):
        raise TypeError("input_text must be a string")
    if not input_text.strip():
        raise ValueError("input_text must not be empty")

    input_field = page.locator(CHATGPT_INPUT_SELECTOR)
    input_field.wait_for(state="visible")
    input_field.fill(input_text)


def click_chatgpt_submit(page: Page) -> None:
    """Click the ChatGPT composer submit button."""
    submit_button = page.locator(CHATGPT_SUBMIT_SELECTOR)
    submit_button.wait_for(state="visible")
    submit_button.click()



def ask_chatGpt(page: Page, input_text: str) -> None:
    """Fill the ChatGPT composer with text and submit it."""
    input_field = page.locator('//textarea[@name="prompt"]')
    input_field.wait_for(state="visible")
    input_field.fill(input_text)

def click_send_message_button(page: Page) -> None:
    """Click the ChatGPT composer submit button."""
    submit_button = page.locator(
        '//button[@type="submit"][@aria-label="Send message"]'
    )
    submit_button.wait_for(state="visible")
    submit_button.click()


def click_chatgpt_copy_button(page: Page) -> None:
    """Force-hover and click the last matching ChatGPT copy button."""
    copy_button = page.locator(CHATGPT_COPY_SELECTOR).last
    copy_button.wait_for(state="visible")
    copy_button.hover(force=True)
    copy_button.click(force=True)


def wait_for_copied_text(page: Page) -> str:
    """Wait for non-empty clipboard text and return the value that was read."""
    deadline = time.monotonic() + CLIPBOARD_TIMEOUT_SECONDS
    while True:
        text = page.evaluate("() => navigator.clipboard.readText()")
        if not isinstance(text, str):
            raise TypeError("Clipboard text must be a string")
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Timeout waiting for ChatGPT to copy response text")
        if text.strip():
            return text
        page.wait_for_timeout(min(CLIPBOARD_POLL_INTERVAL_MS, remaining * 1000))


def _scroll_down_halfway(button: Locator) -> None:
    button.evaluate(
        """button => {
            const root = document.scrollingElement;
            let container = button.parentElement;
            while (container && container !== root && container !== document.body) {
                const overflow = getComputedStyle(container).overflowY;
                if ((overflow === "auto" || overflow === "scroll") &&
                    container.scrollHeight > container.clientHeight) {
                    container.scrollBy({
                        top: (container.scrollHeight - container.clientHeight) / 2,
                        behavior: "instant"
                    });
                    return;
                }
                container = container.parentElement;
            }
            if (root && root.scrollHeight > root.clientHeight &&
                !["hidden", "clip"].includes(getComputedStyle(root).overflowY)) {
                root.scrollBy({
                    top: (root.scrollHeight - root.clientHeight) / 2,
                    behavior: "instant"
                });
            }
        }"""
    )


def click_copy_response_default_button(page: Page) -> str:
    """Click the last default copy button and return the first line of text."""
    previous_clipboard = page.evaluate("() => navigator.clipboard.readText()")
    copied = False
    try:
        page.evaluate("() => navigator.clipboard.writeText('')")
        copy_buttons = page.locator(CHATGPT_DEFAULT_COPY_SELECTOR)
        print(f"ChatGPT Copy response buttons found: {copy_buttons.count()}")
        copy_button = copy_buttons.last
        copy_button.wait_for(state="visible")
        _scroll_down_halfway(copy_button)
        copy_button.hover(force=True)
        copy_button.click(force=True)
        text = wait_for_copied_text(page).splitlines()[0].strip()
        if not text:
            raise ValueError("ChatGPT copied an empty first line")
        copied = True
        return text
    finally:
        if not copied:
            page.evaluate("(text) => navigator.clipboard.writeText(text)", previous_clipboard)


def wait_for_summary_results(
    page: Page, timeout_seconds: float = SUMMARY_RESULT_TIMEOUT_SECONDS
) -> bool:
    """Wait for the latest Stop generating button to be disabled."""
    stop_generating_button = page.locator(STOP_GENERATING_SELECTOR)
    deadline = time.monotonic() + timeout_seconds

    while True:
        is_disabled = stop_generating_button.evaluate_all(
            "(buttons) => buttons.length > 0 && "
            "buttons[buttons.length - 1].getAttribute('aria-disabled') === 'true'"
        )
        current_time = time.monotonic()
        if is_disabled and current_time <= deadline:
            return True

        remaining_seconds = deadline - current_time
        if remaining_seconds <= 0:
            return False

        time.sleep(
            min(SUMMARY_RESULT_POLL_INTERVAL_SECONDS, remaining_seconds)
        )


def normalize_short_response_text(text: str) -> str:
    """Remove surrounding whitespace and matching double quotes from a short response."""
    text = text.strip()
    if len(text) >= 2 and (text[0], text[-1]) in {("“", "”"), ('"', '"')}:
        text = text[1:-1].strip()
    if not text:
        raise ValueError("ChatGPT returned an empty short response")
    return text


def get_short_response_text(page: Page, timeout_seconds: float | None = None) -> str:
    """Read the latest visible short response after generation finishes.

    On a reused conversation, call after the new response has appeared.
    """
    deadline = None if timeout_seconds is None else time.monotonic() + timeout_seconds

    def remaining_seconds() -> float:
        if deadline is None:
            return SUMMARY_RESULT_TIMEOUT_SECONDS
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Timeout waiting for the ChatGPT response to finish")
        return remaining

    response = page.locator(SHORT_RESPONSE_SELECTOR).last
    if deadline is None:
        response.wait_for(state="visible")
    else:
        response.wait_for(state="visible", timeout=max(1, int(remaining_seconds() * 1000)))
    if not wait_for_summary_results(page, timeout_seconds=remaining_seconds()):
        raise TimeoutError("Timeout waiting for the ChatGPT response to finish")
    if deadline is None:
        text = response.inner_text()
    else:
        text = response.inner_text(timeout=max(1, int(remaining_seconds() * 1000)))
    return normalize_short_response_text(text)

