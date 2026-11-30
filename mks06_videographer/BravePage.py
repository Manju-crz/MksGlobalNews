import time

from playwright.sync_api import Locator, Page, TimeoutError as PlaywrightTimeoutError
from util.configUtil import ConfigUtil
from .DeadlineActions import DeadlineActions

BRAVE_SEARCH_FIELD_SELECTOR = 'textarea[id="searchbox"]'
BRAVE_ANSWER_SELECTOR = 'div[class^="chatllm-answer"]'
BRAVE_PRIMARY_TABS_SELECTOR = 'ul[id="primary-tabs"] a'
BRAVE_IMAGES_LAYOUT_SELECTOR = 'div[class^="images-layout"]'
BRAVE_IMAGE_RESULTS_SELECTOR = (
    '//button[div[img[@crossorigin="anonymous"]]]'
)
BRAVE_IMAGE_CLOSE_SELECTOR = 'button[aria-label="Close"]'
BRAVE_ELEMENT_TIMEOUT_SECONDS = 30
BRAVE_IMAGES_LAYOUT_POLL_SECONDS = 0.1


class BravePage(DeadlineActions):
    def __init__(self, page: Page) -> None:
        self.page = page

    def search_brave(
        self, search_text: str, deadline: float | None = None
    ) -> bool:
        search_field = self.page.locator(BRAVE_SEARCH_FIELD_SELECTOR)
        if deadline is None:
            search_field.fill(search_text)
            search_field.press("Enter")
        elif not (
            self._run_with_deadline(
                search_field.fill, deadline, search_text,
                max_timeout_ms=BRAVE_ELEMENT_TIMEOUT_SECONDS * 1000,
            )
            and self._run_with_deadline(
                search_field.press, deadline, "Enter",
                max_timeout_ms=BRAVE_ELEMENT_TIMEOUT_SECONDS * 1000,
            )
        ):
            return False
        return self._run_with_deadline(
            self.page.locator(BRAVE_ANSWER_SELECTOR).first.wait_for,
            deadline,
            state="visible",
            max_timeout_ms=BRAVE_ELEMENT_TIMEOUT_SECONDS * 1000,
        )

    search = search_brave

    def navigate_to_images(self, deadline: float | None = None) -> bool:
        tabs = self.page.locator(BRAVE_PRIMARY_TABS_SELECTOR)
        images_tab = None
        for index in range(tabs.count()):
            if deadline is not None and time.monotonic() >= deadline:
                return False
            candidate = tabs.nth(index)
            spans = candidate.locator("span")
            span_texts = spans.all_inner_texts()
            if (
                any(text.strip() == "Images" for text in span_texts)
                and candidate.is_visible()
                and self._is_enabled_before_deadline(candidate, deadline)
            ):
                images_tab = candidate
                break

        if images_tab is None:
            if deadline is not None and time.monotonic() >= deadline:
                return False
            raise LookupError("Could not find a visible, enabled Images tab")

        if deadline is None:
            images_tab.click()
        elif not self._run_with_deadline(
            images_tab.click, deadline,
            max_timeout_ms=BRAVE_ELEMENT_TIMEOUT_SECONDS * 1000,
        ):
            return False
        return self._wait_for_any_visible_and_enabled(
            BRAVE_IMAGES_LAYOUT_SELECTOR, deadline
        )

    def find_images(self) -> list[Locator]:
        return self.page.locator(BRAVE_IMAGE_RESULTS_SELECTOR).all()

    def click_and_close_images(
        self,
        image_locators: list[Locator],
        deadline: float | None = None,
    ) -> bool:
        wait_seconds = ConfigUtil.get_image_preview_wait_seconds()
        for image_locator in image_locators:
            if not self._run_with_deadline(
                image_locator.scroll_into_view_if_needed, deadline,
                max_timeout_ms=BRAVE_ELEMENT_TIMEOUT_SECONDS * 1000,
            ):
                return False
            timeout_ms = self._remaining_timeout_ms(
                deadline, BRAVE_ELEMENT_TIMEOUT_SECONDS * 1000
            )
            if timeout_ms == 0:
                return False
            try:
                bounding_box = image_locator.bounding_box(timeout=timeout_ms)
            except PlaywrightTimeoutError:
                if deadline is not None and (
                    timeout_ms < BRAVE_ELEMENT_TIMEOUT_SECONDS * 1000
                    or time.monotonic() >= deadline
                ):
                    return False
                raise
            if deadline is not None and time.monotonic() >= deadline:
                return False
            if bounding_box is None:
                raise RuntimeError("Brave image has no visible position")
            x = bounding_box["x"] + bounding_box["width"] / 2
            y = bounding_box["y"] + bounding_box["height"] / 2
            self.page.mouse.move(x, y)
            if deadline is not None and time.monotonic() >= deadline:
                return False
            self.page.mouse.click(x, y)

            close_button = self.page.locator(BRAVE_IMAGE_CLOSE_SELECTOR)
            if not self._run_with_deadline(
                close_button.wait_for, deadline, state="visible",
                max_timeout_ms=BRAVE_ELEMENT_TIMEOUT_SECONDS * 1000,
            ):
                return False
            remaining = None if deadline is None else deadline - time.monotonic()
            if remaining is not None and remaining <= 0:
                return False
            time.sleep(wait_seconds if remaining is None else min(wait_seconds, remaining))
            if deadline is not None and time.monotonic() >= deadline:
                return False
            if deadline is None:
                close_button.click()
            elif not self._run_with_deadline(
                close_button.click, deadline,
                max_timeout_ms=BRAVE_ELEMENT_TIMEOUT_SECONDS * 1000,
            ):
                return False
        return True

    click_images = click_and_close_images

    def _wait_for_any_visible_and_enabled(
        self, selector: str, deadline: float | None = None
    ) -> bool:
        elements = self.page.locator(selector)
        result_deadline = time.monotonic() + BRAVE_ELEMENT_TIMEOUT_SECONDS
        if deadline is not None:
            result_deadline = min(result_deadline, deadline)

        while True:
            if deadline is not None and time.monotonic() >= deadline:
                return False
            for index in range(elements.count()):
                element = elements.nth(index)
                if element.is_visible() and self._is_enabled_before_deadline(
                    element, deadline
                ):
                    return deadline is None or time.monotonic() < deadline

            remaining_seconds = result_deadline - time.monotonic()
            if remaining_seconds <= 0:
                if deadline is not None and time.monotonic() >= deadline:
                    return False
                raise TimeoutError(
                    f"No visible and enabled element found for {selector}"
                )
            time.sleep(
                min(BRAVE_IMAGES_LAYOUT_POLL_SECONDS, remaining_seconds)
            )
