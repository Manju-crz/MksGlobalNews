import unittest
from unittest.mock import Mock, call, patch

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from mks06_videographer.DuckDuckGoPage import (
    DUCKDUCKGO_IMAGE_SELECTOR,
    DUCKDUCKGO_IMAGES_RESULTS_SELECTOR,
    DUCKDUCKGO_IMAGES_TAB_SELECTOR,
    DUCKDUCKGO_LOAD_TIMEOUT_MS,
    DUCKDUCKGO_PROMO_CLOSE_SELECTOR,
    DUCKDUCKGO_PROMO_CLOSE_TIMEOUT_MS,
    DUCKDUCKGO_SEARCH_FIELD_SELECTOR,
    DUCKDUCKGO_WEB_RESULTS_SELECTOR,
    DUCKDUCKGO_IMAGE_ACTION_TIMEOUT_MS,
    DuckDuckGoPage,
)


class DuckDuckGoPageTests(unittest.TestCase):
    def test_searches_by_pressing_enter_and_waits_for_web_results(self):
        page = Mock()
        search_field = Mock()
        result_collection = Mock()
        first_result = Mock()
        result_collection.first = first_result
        page.locator.side_effect = [search_field, result_collection]

        DuckDuckGoPage(page).search_duckduckgo("headline text")

        self.assertEqual(
            page.locator.call_args_list,
            [
                call(DUCKDUCKGO_SEARCH_FIELD_SELECTOR),
                call(DUCKDUCKGO_WEB_RESULTS_SELECTOR),
            ],
        )
        search_field.fill.assert_called_once_with(
            "headline text",
            timeout=DUCKDUCKGO_IMAGE_ACTION_TIMEOUT_MS,
        )
        search_field.press.assert_called_once_with(
            "Enter",
            timeout=DUCKDUCKGO_IMAGE_ACTION_TIMEOUT_MS,
        )
        first_result.wait_for.assert_called_once_with(
            state="visible",
            timeout=DUCKDUCKGO_LOAD_TIMEOUT_MS,
        )

    def test_navigates_to_images_and_waits_for_image_results(self):
        page = Mock()
        images_tab = Mock()
        image_results = Mock()
        close_icon = Mock()
        close_icon.bounding_box.return_value = {
            "x": 20,
            "y": 30,
            "width": 10,
            "height": 8,
        }
        page.locator.side_effect = [images_tab, image_results, close_icon]

        DuckDuckGoPage(page).navigate_to_images()

        self.assertEqual(
            page.locator.call_args_list,
            [
                call(DUCKDUCKGO_IMAGES_TAB_SELECTOR),
                call(DUCKDUCKGO_IMAGES_RESULTS_SELECTOR),
                call(DUCKDUCKGO_PROMO_CLOSE_SELECTOR),
            ],
        )
        images_tab.click.assert_called_once_with(
            timeout=DUCKDUCKGO_IMAGE_ACTION_TIMEOUT_MS
        )
        image_results.wait_for.assert_called_once_with(
            state="visible",
            timeout=DUCKDUCKGO_LOAD_TIMEOUT_MS,
        )
        close_icon.wait_for.assert_called_once_with(
            state="visible",
            timeout=DUCKDUCKGO_PROMO_CLOSE_TIMEOUT_MS,
        )
        close_icon.scroll_into_view_if_needed.assert_called_once_with(
            timeout=DUCKDUCKGO_PROMO_CLOSE_TIMEOUT_MS
        )
        page.mouse.move.assert_called_once_with(25, 34, steps=10)
        close_icon.click.assert_called_once_with(
            timeout=DUCKDUCKGO_PROMO_CLOSE_TIMEOUT_MS
        )

    def test_continues_when_images_promo_does_not_appear(self):
        page = Mock()
        images_tab = Mock()
        image_results = Mock()
        close_icon = Mock()
        close_icon.wait_for.side_effect = PlaywrightTimeoutError(
            "promo did not appear"
        )
        page.locator.side_effect = [images_tab, image_results, close_icon]

        DuckDuckGoPage(page).navigate_to_images()

        close_icon.wait_for.assert_called_once_with(
            state="visible",
            timeout=DUCKDUCKGO_PROMO_CLOSE_TIMEOUT_MS,
        )
        page.mouse.move.assert_not_called()
        close_icon.click.assert_not_called()

    def test_returns_matching_image_locators(self):
        image_locators = [Mock(), Mock()]
        results = Mock()
        results.all.return_value = image_locators
        page = Mock()
        page.locator.return_value = results

        self.assertEqual(DuckDuckGoPage(page).find_images(), image_locators)

        page.locator.assert_called_once_with(DUCKDUCKGO_IMAGE_SELECTOR)
        results.all.assert_called_once_with()

    def test_clicks_images_with_configured_wait_without_close_button(self):
        image_locators = [Mock(), Mock()]
        page = Mock()

        with (
            patch(
                "mks06_videographer.DuckDuckGoPage.ConfigUtil."
                "get_image_preview_wait_seconds",
                return_value=5,
            ) as get_wait_seconds,
            patch("mks06_videographer.DuckDuckGoPage.time.sleep") as sleep,
        ):
            DuckDuckGoPage(page).click_images(image_locators)

        for image_locator in image_locators:
            image_locator.click.assert_called_once_with(
                timeout=DUCKDUCKGO_IMAGE_ACTION_TIMEOUT_MS
            )
        get_wait_seconds.assert_called_once_with()
        sleep.assert_has_calls([call(5), call(5)])
        page.locator.assert_not_called()

    def test_stops_clicking_images_at_the_deadline(self):
        image_locators = [Mock(), Mock()]
        page = Mock()

        with (
            patch(
                "mks06_videographer.DuckDuckGoPage.ConfigUtil."
                "get_image_preview_wait_seconds",
                return_value=5,
            ),
            patch(
                "mks06_videographer.DuckDuckGoPage.time.monotonic",
                side_effect=[0, 0, 0, 3],
            ),
            patch("mks06_videographer.DuckDuckGoPage.time.sleep") as sleep,
        ):
            result = DuckDuckGoPage(page).click_images(
                image_locators,
                deadline=3,
            )

        self.assertFalse(result)
        image_locators[0].click.assert_called_once_with(timeout=3000)
        image_locators[1].click.assert_not_called()
        sleep.assert_called_once_with(3)


if __name__ == "__main__":
    unittest.main()
