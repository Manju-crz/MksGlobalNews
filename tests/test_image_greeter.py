import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import ANY, Mock, call, patch

from PIL import Image
from playwright.sync_api import sync_playwright

from mks08_imageGreeter.imageGreeter import generate_greeting_images


class ImageGreeterTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.root = Path(self.temporary_directory.name)
        self.groups_filename = "sample_duration_groups.json"
        self.groups_file = self.root / self.groups_filename
        dumps_patch = patch(
            "mks06_videographer.GoogleOperator.DUMPS_FOLDER", self.root
        )
        dumps_patch.start()
        self.addCleanup(dumps_patch.stop)

    def write_groups(self, groups):
        self.groups_file.write_text(json.dumps(groups), encoding="utf-8")

    def test_searches_each_group_and_closes_browser_before_next(self):
        self.write_groups({
            "group1": {
                "records": ["2 : 01:23", "1 : 00:45"],
                "headlines": ["Second headline", "First headline"],
            },
            "group3": {"records": ["3 : 01:00"], "headlines": ["Third headline"]},
        })
        browsers = [Mock(), Mock()]
        searches = [Mock(), Mock()]
        events = Mock()
        for index, browser in enumerate(browsers):
            events.attach_mock(browser, f"browser{index}")
            events.attach_mock(searches[index], f"search{index}")
        folder = self.root / "ImageGreet_sample"
        with (
            patch("mks08_imageGreeter.imageGreeter.BrowserUtility", side_effect=browsers),
            patch("mks08_imageGreeter.imageGreeter.DuckDuckGoPage", side_effect=searches),
            patch("mks08_imageGreeter.imageGreeter.time.sleep") as sleep,
        ):
            events.attach_mock(sleep, "sleep")
            paths = generate_greeting_images(self.groups_filename)

        self.assertEqual(paths, [folder / "Image_Group1.png", folder / "Image_Group3.png"])
        searches[0].search.assert_called_once_with("Second headline First headline")
        searches[1].search.assert_called_once_with("Third headline")
        self.assertEqual(sleep.call_args_list, [call(5), call(3), call(5), call(3)])
        for index, group in enumerate((1, 3)):
            searches[index].navigate_to_images.assert_called_once_with()
            browsers[index].launch_browser.return_value.screenshot.assert_called_once_with(
                path=folder / f"Image_Group{group}.png"
            )
            browsers[index].quit_browser.assert_called_once_with()
            group_events = events.mock_calls[
                events.mock_calls.index(getattr(call, f"search{index}").navigate_to_images()):
                events.mock_calls.index(getattr(call, f"browser{index}").quit_browser())
            ]
            self.assertLess(group_events.index(call.sleep(3)), group_events.index(
                getattr(call, f"browser{index}").launch_browser().evaluate(ANY)
            ))
            self.assertLess(group_events.index(
                getattr(call, f"browser{index}").launch_browser().evaluate(ANY)
            ), group_events.index(
                getattr(call, f"browser{index}").launch_browser().screenshot(
                    path=folder / f"Image_Group{group}.png"
                )
            ))
        self.assertLess(
            events.mock_calls.index(call.browser0.quit_browser()),
            events.mock_calls.index(
                call.browser1.launch_browser(
                    url="https://duckduckgo.com/", headless=False, browser_type="chromium"
                )
            ),
        )

    def test_bad_input_is_rejected_before_launching_browser(self):
        for groups, exception in [
            ({"group1": {"records": ["invalid"], "headlines": ["One"]}}, ValueError),
            ({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]},
              "group2": {"records": [], "headlines": []}}, ValueError),
            ({"../outside": {"records": ["1 : 01:00"], "headlines": ["One"]}}, ValueError),
            ({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]},
              "group2": {"records": ["3 : 01:00"], "headlines": []}}, ValueError),
        ]:
            with self.subTest(groups=groups):
                self.write_groups(groups)
                with (
                    patch("mks08_imageGreeter.imageGreeter.BrowserUtility") as browser,
                    self.assertRaises(exception),
                ):
                    generate_greeting_images(self.groups_filename)
                browser.assert_not_called()

    def test_closes_browser_and_propagates_screenshot_failure(self):
        self.write_groups({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]}})
        browser = Mock()
        browser.launch_browser.return_value.screenshot.side_effect = OSError("disk full")
        with (
            patch("mks08_imageGreeter.imageGreeter.BrowserUtility", return_value=browser),
            patch("mks08_imageGreeter.imageGreeter.DuckDuckGoPage"),
            patch("mks08_imageGreeter.imageGreeter.time.sleep"),
            self.assertRaisesRegex(OSError, "disk full"),
        ):
            generate_greeting_images(self.groups_filename)
        browser.quit_browser.assert_called_once_with()

    def test_failed_search_or_navigation_closes_browser_without_screenshot(self):
        self.write_groups({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]}})
        for failed_action in ("search", "navigate_to_images"):
            with self.subTest(failed_action=failed_action):
                browser = Mock()
                search = Mock()
                getattr(search, failed_action).return_value = False
                with (
                    patch("mks08_imageGreeter.imageGreeter.BrowserUtility", return_value=browser),
                    patch("mks08_imageGreeter.imageGreeter.DuckDuckGoPage", return_value=search),
                    patch("mks08_imageGreeter.imageGreeter.time.sleep"),
                    self.assertRaisesRegex(RuntimeError, "group1"),
                ):
                    generate_greeting_images(self.groups_filename)
                browser.launch_browser.return_value.screenshot.assert_not_called()
                browser.quit_browser.assert_called_once_with()

    def test_scrolls_to_quarter_and_captures_visible_viewport(self):
        self.write_groups({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]}})
        with sync_playwright() as playwright:
            chromium = playwright.chromium.launch(headless=True)
            try:
                page = chromium.new_page(viewport={"width": 800, "height": 600})
                page.set_content(
                    '<html><body style="margin:0;height:2600px">'
                    '<div data-testid="zci-images">'
                    '<img style="position:absolute;top:550px;width:100px;height:100px" '
                    'src="data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' '
                    'width=\'100\' height=\'100\'%3E%3Crect width=\'100\' height=\'100\' '
                    'fill=\'red\'/%3E%3C/svg%3E">'
                    "</div></body></html>"
                )
                browser = Mock()
                browser.launch_browser.return_value = page
                with (
                    patch("mks08_imageGreeter.imageGreeter.BrowserUtility", return_value=browser),
                    patch("mks08_imageGreeter.imageGreeter.DuckDuckGoPage"),
                    patch("mks08_imageGreeter.imageGreeter.time.sleep"),
                ):
                    paths = generate_greeting_images(self.groups_filename)

                self.assertEqual(page.evaluate("window.scrollY"), 500)
                self.assertTrue(paths[0].is_file())
                with Image.open(paths[0]) as image:
                    self.assertEqual(image.size, (800, 600))
                    self.assertEqual(image.convert("RGB").getpixel((50, 100)), (255, 0, 0))
                browser.quit_browser.assert_called_once_with()
            finally:
                chromium.close()


if __name__ == "__main__":
    unittest.main()
