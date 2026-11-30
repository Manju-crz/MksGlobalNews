import unittest
from unittest.mock import Mock, call, patch

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from mks06_videographer.BravePage import (
    BRAVE_ANSWER_SELECTOR,
    BRAVE_ELEMENT_TIMEOUT_SECONDS,
    BRAVE_IMAGE_CLOSE_SELECTOR,
    BRAVE_IMAGE_RESULTS_SELECTOR,
    BRAVE_IMAGES_LAYOUT_SELECTOR,
    BRAVE_PRIMARY_TABS_SELECTOR,
    BRAVE_SEARCH_FIELD_SELECTOR,
    BravePage,
)


class BravePageTests(unittest.TestCase):
    def test_searches_by_pressing_enter_and_waits_for_answer(self):
        page = Mock()
        search_field = Mock()
        answer_results = Mock()
        answer = Mock()
        answer_results.first = answer
        page.locator.side_effect = [search_field, answer_results]

        BravePage(page).search_brave("news headline")

        self.assertEqual(
            page.locator.call_args_list,
            [
                call(BRAVE_SEARCH_FIELD_SELECTOR),
                call(BRAVE_ANSWER_SELECTOR),
            ],
        )
        search_field.fill.assert_called_once_with("news headline")
        search_field.press.assert_called_once_with("Enter")
        answer.wait_for.assert_called_once_with(
            state="visible",
            timeout=BRAVE_ELEMENT_TIMEOUT_SECONDS * 1000,
        )

    def test_clicks_images_tab_and_waits_for_any_visible_enabled_layout(self):
        page = Mock()
        tabs = Mock()
        other_tab = Mock()
        images_tab = Mock()
        other_spans = Mock()
        images_spans = Mock()
        other_tab.locator.return_value = other_spans
        images_tab.locator.return_value = images_spans
        other_spans.all_inner_texts.return_value = ["All"]
        images_spans.all_inner_texts.return_value = ["Images"]
        images_tab.is_visible.return_value = True
        images_tab.is_enabled.return_value = True
        tabs.count.return_value = 2
        tabs.nth.side_effect = [other_tab, images_tab]

        layouts = Mock()
        hidden_layout = Mock()
        active_layout = Mock()
        layouts.count.return_value = 2
        layouts.nth.side_effect = [hidden_layout, active_layout]
        hidden_layout.is_visible.return_value = False
        active_layout.is_visible.return_value = True
        active_layout.is_enabled.return_value = True
        page.locator.side_effect = [tabs, layouts]

        with patch(
            "mks06_videographer.BravePage.time.monotonic",
            return_value=10.0,
        ):
            BravePage(page).navigate_to_images()

        self.assertEqual(
            page.locator.call_args_list,
            [
                call(BRAVE_PRIMARY_TABS_SELECTOR),
                call(BRAVE_IMAGES_LAYOUT_SELECTOR),
            ],
        )
        tabs.nth.assert_has_calls([call(0), call(1)])
        images_tab.click.assert_called_once_with()
        layouts.nth.assert_has_calls([call(0), call(1)])

    def test_returns_matching_image_locators(self):
        image_locators = [Mock(), Mock()]
        results = Mock()
        results.all.return_value = image_locators
        page = Mock()
        page.locator.return_value = results

        self.assertEqual(BravePage(page).find_images(), image_locators)

        page.locator.assert_called_once_with(BRAVE_IMAGE_RESULTS_SELECTOR)
        results.all.assert_called_once_with()

    def test_clicks_each_image_and_the_close_button(self):
        images = [Mock(), Mock()]
        images[0].bounding_box.return_value = {
            "x": 10, "y": 20, "width": 100, "height": 80,
        }
        images[1].bounding_box.return_value = {
            "x": 200, "y": 300, "width": 60, "height": 40,
        }
        close_buttons = [Mock(), Mock()]
        page = Mock()
        page.locator.side_effect = close_buttons

        with (
            patch(
                "mks06_videographer.BravePage.ConfigUtil."
                "get_image_preview_wait_seconds",
                return_value=5,
            ) as get_wait_seconds,
            patch("mks06_videographer.BravePage.time.sleep") as sleep,
        ):
            BravePage(page).click_and_close_images(images)

        for image in images:
            image.scroll_into_view_if_needed.assert_called_once_with(timeout=30000)
            image.bounding_box.assert_called_once_with(timeout=30000)
            image.click.assert_not_called()
        self.assertEqual(
            page.mouse.method_calls,
            [call.move(60, 60), call.click(60, 60),
             call.move(230, 320), call.click(230, 320)],
        )
        for close_button in close_buttons:
            close_button.wait_for.assert_called_once_with(
                state="visible", timeout=30000
            )
            close_button.click.assert_called_once_with()
        get_wait_seconds.assert_called_once_with()
        sleep.assert_has_calls([call(5), call(5)])
        page.locator.assert_has_calls(
            [
                call(BRAVE_IMAGE_CLOSE_SELECTOR),
                call(BRAVE_IMAGE_CLOSE_SELECTOR),
            ]
        )

    def test_stops_image_clicks_at_deadline(self):
        images = [Mock(), Mock()]
        images[0].bounding_box.return_value = {
            "x": 0, "y": 0, "width": 20, "height": 20,
        }
        page = Mock()
        clock = [0]
        with (
            patch(
                "mks06_videographer.BravePage.ConfigUtil.get_image_preview_wait_seconds",
                return_value=5,
            ),
            patch(
                "mks06_videographer.BravePage.time.monotonic",
                side_effect=lambda: clock[0],
            ),
            patch(
                "mks06_videographer.BravePage.time.sleep",
                side_effect=lambda _: clock.__setitem__(0, 3),
            ) as sleep,
        ):
            result = BravePage(page).click_and_close_images(images, deadline=3)
        self.assertFalse(result)
        page.mouse.move.assert_called_once_with(10, 10)
        page.mouse.click.assert_called_once_with(10, 10)
        images[1].scroll_into_view_if_needed.assert_not_called()
        sleep.assert_called_once_with(3)

    def test_does_not_click_if_deadline_expires_after_moving_mouse(self):
        image = Mock()
        image.bounding_box.return_value = {
            "x": 0, "y": 0, "width": 20, "height": 20,
        }
        page = Mock()
        clock = [0]
        page.mouse.move.side_effect = lambda *args: clock.__setitem__(0, 3)
        with (
            patch(
                "mks06_videographer.BravePage.ConfigUtil.get_image_preview_wait_seconds",
                return_value=5,
            ),
            patch(
                "mks06_videographer.BravePage.time.monotonic",
                side_effect=lambda: clock[0],
            ),
        ):
            result = BravePage(page).click_and_close_images([image], deadline=3)
        self.assertFalse(result)
        page.mouse.click.assert_not_called()

    def test_rejects_image_without_a_visible_bounding_box(self):
        image = Mock()
        image.bounding_box.return_value = None
        page = Mock()
        with (
            patch(
                "mks06_videographer.BravePage.ConfigUtil.get_image_preview_wait_seconds",
                return_value=5,
            ),
            self.assertRaisesRegex(RuntimeError, "no visible position"),
        ):
            BravePage(page).click_and_close_images([image])
        page.mouse.click.assert_not_called()

    def test_reports_when_image_preview_does_not_open(self):
        image = Mock()
        image.bounding_box.return_value = {
            "x": 0, "y": 0, "width": 20, "height": 20,
        }
        page = Mock()
        close_button = page.locator.return_value
        close_button.wait_for.side_effect = PlaywrightTimeoutError("preview missing")
        with (
            patch(
                "mks06_videographer.BravePage.ConfigUtil.get_image_preview_wait_seconds",
                return_value=5,
            ),
            patch("mks06_videographer.BravePage.time.sleep") as sleep,
            self.assertRaises(PlaywrightTimeoutError),
        ):
            BravePage(page).click_and_close_images([image])
        sleep.assert_not_called()
        close_button.click.assert_not_called()

    def test_search_does_not_start_after_deadline(self):
        page = Mock()
        with patch("mks06_videographer.BravePage.time.monotonic", return_value=3):
            self.assertFalse(BravePage(page).search_brave("headline", deadline=3))
        page.locator.return_value.fill.assert_not_called()

    def test_expired_deadline_does_not_report_missing_images_tab(self):
        page = Mock()
        page.locator.return_value.count.return_value = 0
        with patch("mks06_videographer.BravePage.time.monotonic", return_value=3):
            self.assertFalse(BravePage(page).navigate_to_images(deadline=3))

    def test_search_limits_actions_and_result_wait_to_remaining_time(self):
        page = Mock()
        search_field, results = Mock(), Mock()
        page.locator.side_effect = [search_field, results]
        with patch("mks06_videographer.BravePage.time.monotonic", return_value=100):
            self.assertTrue(BravePage(page).search_brave("headline", 102))
        search_field.fill.assert_called_once_with("headline", timeout=2000)
        search_field.press.assert_called_once_with("Enter", timeout=2000)
        results.first.wait_for.assert_called_once_with(state="visible", timeout=2000)

if __name__ == "__main__":
    unittest.main()
