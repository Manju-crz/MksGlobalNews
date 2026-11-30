import time

from playwright.sync_api import (
    Locator,
    Page,
    TimeoutError as PlaywrightTimeoutError,
)

from util.configUtil.configUtil import ConfigUtil
from .DeadlineActions import DeadlineActions

DUCKDUCKGO_SEARCH_FIELD_SELECTOR = 'textarea[data-mode="search"]'
DUCKDUCKGO_WEB_RESULTS_SELECTOR = 'div[data-testid="web-vertical"]'
DUCKDUCKGO_IMAGES_TAB_SELECTOR = "//a[strong[text()='Images']]"
DUCKDUCKGO_IMAGES_RESULTS_SELECTOR = 'div[data-testid="zci-images"]'
DUCKDUCKGO_PROMO_CLOSE_SELECTOR = (
    'button[data-testid="serp-popover-promo-close"] svg'
)
DUCKDUCKGO_IMAGE_SELECTOR = (
    "//li/figure/div/img[contains(@src,'duckduckgo')]"
)
DUCKDUCKGO_LOAD_TIMEOUT_MS = 30_000
DUCKDUCKGO_PROMO_CLOSE_TIMEOUT_MS = 5_000
DUCKDUCKGO_IMAGE_ACTION_TIMEOUT_MS = 30_000


class DuckDuckGoPage(DeadlineActions):
    def __init__(self, page: Page) -> None:
        self.page = page

    def search_duckduckgo(
        self,
        search_text: str,
        deadline: float | None = None,
    ) -> bool:
        search_text = search_text[: ConfigUtil.get_duckduckgo_max_search_chars()]
        print(f"DuckDuckGo search text ({len(search_text)} chars): {search_text}")
        search_field = self.page.locator(DUCKDUCKGO_SEARCH_FIELD_SELECTOR)
        if not self._run_with_deadline(
            search_field.fill,
            deadline,
            search_text,
            max_timeout_ms=DUCKDUCKGO_IMAGE_ACTION_TIMEOUT_MS,
        ):
            return False
        if not self._run_with_deadline(
            search_field.press,
            deadline,
            "Enter",
            max_timeout_ms=DUCKDUCKGO_IMAGE_ACTION_TIMEOUT_MS,
        ):
            return False

        return self._run_with_deadline(
            self.page.locator(DUCKDUCKGO_WEB_RESULTS_SELECTOR).first.wait_for,
            deadline,
            state="visible",
            max_timeout_ms=DUCKDUCKGO_LOAD_TIMEOUT_MS,
        )

    search = search_duckduckgo

    def navigate_to_images(self, deadline: float | None = None) -> bool:
        images_tab = self.page.locator(DUCKDUCKGO_IMAGES_TAB_SELECTOR)
        if not self._run_with_deadline(
            images_tab.click,
            deadline,
            max_timeout_ms=DUCKDUCKGO_IMAGE_ACTION_TIMEOUT_MS,
        ):
            return False
        if not self._run_with_deadline(
            self.page.locator(DUCKDUCKGO_IMAGES_RESULTS_SELECTOR).wait_for,
            deadline,
            state="visible",
            max_timeout_ms=DUCKDUCKGO_LOAD_TIMEOUT_MS,
        ):
            return False
        return self._dismiss_images_promo_if_present(deadline)

    def _dismiss_images_promo_if_present(
        self,
        deadline: float | None = None,
    ) -> bool:
        close_icon = self.page.locator(DUCKDUCKGO_PROMO_CLOSE_SELECTOR)
        timeout_ms = self._remaining_timeout_ms(
            deadline,
            DUCKDUCKGO_PROMO_CLOSE_TIMEOUT_MS,
        )
        if timeout_ms == 0:
            return False
        deadline_limited = (
            deadline is not None
            and timeout_ms < DUCKDUCKGO_PROMO_CLOSE_TIMEOUT_MS
        )
        try:
            close_icon.wait_for(
                state="visible",
                timeout=timeout_ms,
            )
        except PlaywrightTimeoutError:
            if deadline_limited:
                return False
            return deadline is None or time.monotonic() < deadline

        if not self._run_with_deadline(
            close_icon.scroll_into_view_if_needed,
            deadline,
            max_timeout_ms=DUCKDUCKGO_PROMO_CLOSE_TIMEOUT_MS,
        ):
            return False
        bounding_box = close_icon.bounding_box()
        if bounding_box is None:
            raise RuntimeError(
                "DuckDuckGo images promo close icon has no visible position"
            )

        self.page.mouse.move(
            bounding_box["x"] + bounding_box["width"] / 2,
            bounding_box["y"] + bounding_box["height"] / 2,
            steps=10,
        )
        return self._run_with_deadline(
            close_icon.click,
            deadline,
            max_timeout_ms=DUCKDUCKGO_PROMO_CLOSE_TIMEOUT_MS,
        )

    def find_images(self) -> list[Locator]:
        return self.page.locator(DUCKDUCKGO_IMAGE_SELECTOR).all()

    def click_images(
        self,
        image_locators: list[Locator],
        deadline: float | None = None,
    ) -> bool:
        wait_seconds = ConfigUtil.get_image_preview_wait_seconds()
        for image_locator in image_locators:
            if not self._run_with_deadline(
                image_locator.click,
                deadline,
                max_timeout_ms=DUCKDUCKGO_IMAGE_ACTION_TIMEOUT_MS,
            ):
                return False

            remaining_seconds = (
                None if deadline is None else deadline - time.monotonic()
            )
            if remaining_seconds is not None and remaining_seconds <= 0:
                return False
            time.sleep(
                wait_seconds
                if remaining_seconds is None
                else min(wait_seconds, remaining_seconds)
            )
            if deadline is not None and time.monotonic() >= deadline:
                return False
        return True


