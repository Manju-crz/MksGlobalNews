import unittest
from unittest.mock import Mock, call, patch

from mks06_videographer.GooglePage import (
    GOOGLE_LOADED_SELECTOR,
    GOOGLE_IMAGES_TAB_SELECTOR,
    GOOGLE_IMAGES_VIEWER_SELECTOR,
    GOOGLE_IMAGE_RESULTS_SELECTOR,
    GOOGLE_IMAGE_CLOSE_SELECTOR,
    GOOGLE_RESULTS_TIMEOUT_MS,
    GOOGLE_SEARCH_FIELD_SELECTOR,
    GooglePage,
)


class GooglePageTests(unittest.TestCase):
    def test_searches_and_waits_for_loaded_element_to_be_visible_and_enabled(self):
        page = Mock()
        search_field = Mock()
        search_button_selector = Mock()
        search_button = Mock()
        search_button_selector.last = search_button
        loaded_element = Mock()
        page.locator.side_effect = [
            search_field,
            search_button_selector,
            loaded_element,
        ]
        expectation = Mock()

        with (
            patch(
                "mks06_videographer.GooglePage.expect",
                return_value=expectation,
            ) as expect_locator,
            patch(
                "mks06_videographer.GooglePage.time.monotonic",
                side_effect=[100.0, 105.0],
            ),
        ):
            GooglePage(page).search_google("latest news")

        self.assertEqual(
            page.locator.call_args_list,
            [
                call(GOOGLE_SEARCH_FIELD_SELECTOR),
                call(
                    'button[aria-label="Google Search"], '
                    'input[aria-label="Google Search"]'
                ),
                call(GOOGLE_LOADED_SELECTOR),
            ],
        )
        search_field.fill.assert_called_once_with("latest news")
        search_button.click.assert_called_once_with()
        expect_locator.assert_has_calls(
            [call(loaded_element), call(loaded_element)]
        )
        expectation.to_be_visible.assert_called_once_with(
            timeout=GOOGLE_RESULTS_TIMEOUT_MS
        )
        expectation.to_be_enabled.assert_called_once_with(timeout=25_000)

    def test_navigates_to_images_and_waits_for_viewer_to_be_visible_and_enabled(self):
        page = Mock()
        images_tab = Mock()
        viewer = Mock()
        page.locator.side_effect = [images_tab, viewer]
        expectation = Mock()

        with (
            patch(
                "mks06_videographer.GooglePage.expect",
                return_value=expectation,
            ) as expect_locator,
            patch(
                "mks06_videographer.GooglePage.time.monotonic",
                side_effect=[100.0, 105.0],
            ),
        ):
            GooglePage(page).navigate_to_images()

        self.assertEqual(
            page.locator.call_args_list,
            [
                call(GOOGLE_IMAGES_TAB_SELECTOR),
                call(GOOGLE_IMAGES_VIEWER_SELECTOR),
            ],
        )
        images_tab.click.assert_called_once_with()
        expect_locator.assert_has_calls([call(viewer), call(viewer)])
        expectation.to_be_visible.assert_called_once_with(
            timeout=GOOGLE_RESULTS_TIMEOUT_MS
        )
        expectation.to_be_enabled.assert_called_once_with(timeout=25_000)

    def test_returns_all_image_locators(self):
        image_locators = [Mock(), Mock()]
        image_results = Mock()
        image_results.all.return_value = image_locators
        page = Mock()
        page.locator.return_value = image_results

        images = GooglePage(page).find_images()

        page.locator.assert_called_once_with(GOOGLE_IMAGE_RESULTS_SELECTOR)
        image_results.all.assert_called_once_with()
        self.assertEqual(images, image_locators)

    def test_clicks_each_image_and_only_closes_with_a_visible_enabled_icon(self):
        image_locators = [Mock(), Mock()]
        close_button_groups = [Mock(), Mock()]
        disabled_close_buttons = [Mock(), Mock()]
        active_close_buttons = [Mock(), Mock()]
        page = Mock()
        page.locator.side_effect = close_button_groups

        for group, disabled_button, active_button in zip(
            close_button_groups,
            disabled_close_buttons,
            active_close_buttons,
        ):
            group.count.return_value = 3
            group.nth.side_effect = [disabled_button, active_button]
            disabled_button.is_visible.return_value = True
            disabled_button.is_enabled.return_value = False
            active_button.is_visible.return_value = True
            active_button.is_enabled.return_value = True

        with (
            patch(
                "mks06_videographer.GooglePage.ConfigUtil."
                "get_image_preview_wait_seconds",
                return_value=7,
            ) as get_wait_seconds,
            patch("mks06_videographer.GooglePage.time.sleep") as sleep,
        ):
            GooglePage(page).click_and_close_images(image_locators)

        for image_locator in image_locators:
            image_locator.click.assert_called_once_with()
        get_wait_seconds.assert_called_once_with()
        sleep.assert_has_calls([call(7), call(7)])
        self.assertEqual(
            page.locator.call_args_list,
            [
                call(GOOGLE_IMAGE_CLOSE_SELECTOR),
                call(GOOGLE_IMAGE_CLOSE_SELECTOR),
            ],
        )
        for group, disabled_button, active_button in zip(
            close_button_groups,
            disabled_close_buttons,
            active_close_buttons,
        ):
            self.assertEqual(group.nth.call_args_list, [call(0), call(1)])
            disabled_button.click.assert_not_called()
            active_button.click.assert_called_once_with()

    def test_raises_when_no_visible_enabled_close_icon_is_available(self):
        image_locator = Mock()
        close_buttons = Mock()
        close_button = Mock()
        close_buttons.count.return_value = 1
        close_buttons.nth.return_value = close_button
        close_button.is_visible.return_value = True
        close_button.is_enabled.return_value = False
        page = Mock()
        page.locator.return_value = close_buttons

        with (
            patch("mks06_videographer.GooglePage.time.sleep"),
            self.assertRaisesRegex(
                TimeoutError,
                "No visible and enabled Google Images close button found",
            ),
        ):
            GooglePage(page).click_and_close_images([image_locator])

        close_button.click.assert_not_called()

    def test_stops_clicking_images_at_the_supplied_deadline(self):
        image_locator = Mock()
        page = Mock()

        with (
            patch(
                "mks06_videographer.GooglePage.ConfigUtil."
                "get_image_preview_wait_seconds",
                return_value=3,
            ),
            patch(
                "mks06_videographer.GooglePage.time.monotonic",
                side_effect=[0.0, 0.0, 0.0, 1.5],
            ),
            patch("mks06_videographer.GooglePage.time.sleep") as sleep,
        ):
            completed = GooglePage(page).click_and_close_images(
                [image_locator],
                stop_at=1.5,
            )

        self.assertFalse(completed)
        image_locator.click.assert_called_once_with(timeout=1500)
        sleep.assert_called_once_with(1.5)
        page.locator.assert_not_called()

    def test_search_does_not_start_after_deadline(self):
        page = Mock()
        with patch("mks06_videographer.GooglePage.time.monotonic", return_value=3):
            self.assertFalse(GooglePage(page).search_google("headline", deadline=3))
        page.locator.return_value.fill.assert_not_called()

    def test_search_limits_actions_and_result_wait_to_remaining_time(self):
        page = Mock()
        search_field, buttons, result = Mock(), Mock(), Mock()
        page.locator.side_effect = [search_field, buttons, result]
        expectation = Mock()
        with (
            patch("mks06_videographer.GooglePage.time.monotonic", return_value=100),
            patch("mks06_videographer.GooglePage.expect", return_value=expectation),
        ):
            self.assertTrue(GooglePage(page).search_google("headline", 102))
        search_field.fill.assert_called_once_with("headline", timeout=2000)
        buttons.last.click.assert_called_once_with(timeout=2000)
        expectation.to_be_visible.assert_called_once_with(timeout=2000)
        expectation.to_be_enabled.assert_called_once_with(timeout=2000)

    def test_deadline_limited_result_timeout_stops_without_error(self):
        expectation = Mock()
        expectation.to_be_visible.side_effect = AssertionError("timed out")
        with (
            patch("mks06_videographer.GooglePage.time.monotonic", return_value=100),
            patch("mks06_videographer.GooglePage.expect", return_value=expectation),
        ):
            self.assertFalse(GooglePage(Mock()).navigate_to_images(102))


if __name__ == "__main__":
    unittest.main()
