import math
import time

from playwright.sync_api import (
    Locator,
    Page,
    TimeoutError as PlaywrightTimeoutError,
    expect,
)
from util.configUtil import ConfigUtil
from .DeadlineActions import DeadlineActions

GOOGLE_RESULTS_TIMEOUT_MS = 30_000
GOOGLE_SEARCH_FIELD_SELECTOR = 'textarea[aria-label="Search"]'
GOOGLE_SEARCH_BUTTON_SELECTOR = (
    'button[aria-label="Google Search"], input[aria-label="Google Search"]'
)
GOOGLE_LOADED_SELECTOR = 'div[data-loaded="1"]'
GOOGLE_IMAGES_TAB_SELECTOR = "//a[div[span[text()='Images']]]"
GOOGLE_IMAGES_VIEWER_SELECTOR = 'div[data-viewer-group="1"]'
GOOGLE_IMAGE_RESULTS_SELECTOR = "//div[div]/img"
GOOGLE_IMAGE_CLOSE_SELECTOR = (
    'div[__is_owner="true"] button[aria-label="Close"]'
)


class GooglePage(DeadlineActions):
    def __init__(self, page: Page) -> None:
        self.page = page

    def search_google(
        self, search_text: str, deadline: float | None = None
    ) -> bool:
        search_field = self.page.locator(GOOGLE_SEARCH_FIELD_SELECTOR)
        search_button = self.page.locator(GOOGLE_SEARCH_BUTTON_SELECTOR).last
        if deadline is None:
            search_field.fill(search_text)
            search_button.click()
        elif not (
            self._run_with_deadline(
                search_field.fill, deadline, search_text,
                max_timeout_ms=GOOGLE_RESULTS_TIMEOUT_MS,
            )
            and self._run_with_deadline(
                search_button.click, deadline,
                max_timeout_ms=GOOGLE_RESULTS_TIMEOUT_MS,
            )
        ):
            return False

        return self._wait_for_visible_and_enabled(GOOGLE_LOADED_SELECTOR, deadline)

    search = search_google

    def navigate_to_images(self, deadline: float | None = None) -> bool:
        images_tab = self.page.locator(GOOGLE_IMAGES_TAB_SELECTOR)
        if deadline is None:
            images_tab.click()
        elif not self._run_with_deadline(
            images_tab.click, deadline, max_timeout_ms=GOOGLE_RESULTS_TIMEOUT_MS
        ):
            return False
        return self._wait_for_visible_and_enabled(GOOGLE_IMAGES_VIEWER_SELECTOR, deadline)

    def find_images(self) -> list[Locator]:
        return self.page.locator(GOOGLE_IMAGE_RESULTS_SELECTOR).all()

    def click_and_close_images(
        self,
        image_locators: list[Locator],
        stop_at: float | None = None,
    ) -> bool:
        configured_wait_seconds = (
            ConfigUtil.get_image_preview_wait_seconds()
        )
        for image_locator in image_locators:
            if not self._click_before_deadline(image_locator, stop_at):
                return False

            wait_seconds = configured_wait_seconds
            if stop_at is not None:
                remaining_seconds = stop_at - time.monotonic()
                if remaining_seconds <= 0:
                    return False
                wait_seconds = min(wait_seconds, remaining_seconds)
            time.sleep(wait_seconds)

            if stop_at is not None and time.monotonic() >= stop_at:
                return False

            close_buttons = self.page.locator(GOOGLE_IMAGE_CLOSE_SELECTOR)
            for index in range(close_buttons.count()):
                close_button = close_buttons.nth(index)
                if close_button.is_visible() and self._is_enabled_before_deadline(
                    close_button, stop_at
                ):
                    if (
                        stop_at is not None
                        and time.monotonic() >= stop_at
                    ):
                        return False
                    if not self._click_before_deadline(close_button, stop_at):
                        return False
                    break
            else:
                if stop_at is not None and time.monotonic() >= stop_at:
                    return False
                raise TimeoutError(
                    "No visible and enabled Google Images close button found"
                )
        return True

    click_images = click_and_close_images

    @staticmethod
    def _click_before_deadline(
        locator: Locator,
        stop_at: float | None,
    ) -> bool:
        if stop_at is None:
            locator.click()
            return True

        remaining_seconds = stop_at - time.monotonic()
        if remaining_seconds <= 0:
            return False

        try:
            locator.click(timeout=max(1, math.ceil(remaining_seconds * 1000)))
        except PlaywrightTimeoutError:
            if time.monotonic() >= stop_at:
                return False
            raise

        return time.monotonic() < stop_at

    def _wait_for_visible_and_enabled(
        self, selector: str, deadline: float | None = None
    ) -> bool:
        element = self.page.locator(selector)
        result_deadline = time.monotonic() + GOOGLE_RESULTS_TIMEOUT_MS / 1000
        deadline_limited = deadline is not None and deadline <= result_deadline
        if deadline is not None:
            result_deadline = min(result_deadline, deadline)
        timeout_ms = self._remaining_timeout_ms(
            deadline, GOOGLE_RESULTS_TIMEOUT_MS
        )
        if timeout_ms == 0:
            return False
        try:
            expect(element).to_be_visible(timeout=timeout_ms)
            remaining_timeout_ms = int(
                (result_deadline - time.monotonic()) * 1000
            )
            if remaining_timeout_ms <= 0:
                if deadline_limited:
                    return False
                remaining_timeout_ms = 1
            expect(element).to_be_enabled(timeout=remaining_timeout_ms)
        except AssertionError:
            if deadline_limited or (
                deadline is not None and time.monotonic() >= deadline
            ):
                return False
            raise
        return deadline is None or time.monotonic() < deadline