import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from util.playwrightUtil.browser_utility import BrowserUtility


class BrowserUtilityTests(unittest.TestCase):
    def test_configures_recording_directory_for_browser_context(self):
        playwright = Mock()
        browser = Mock()
        context = Mock()
        page = Mock()
        playwright.chromium.launch.return_value = browser
        browser.new_context.return_value = context
        context.new_page.return_value = page

        with tempfile.TemporaryDirectory() as video_directory:
            with patch(
                "util.playwrightUtil.browser_utility.sync_playwright"
            ) as sync_playwright, patch(
                "util.playwrightUtil.browser_utility."
                "_get_primary_screen_resolution",
                return_value=(2560, 1440),
            ):
                sync_playwright.return_value.start.return_value = playwright
                utility = BrowserUtility()
                self.assertIs(
                    utility.launch_browser(
                        "https://example.com",
                        record_video_dir=video_directory,
                    ),
                    page,
                )

        browser.new_context.assert_called_once_with(
            viewport=None,
            no_viewport=True,
            record_video_dir=video_directory,
        )
        playwright.chromium.launch.assert_called_once_with(
            headless=False,
            args=[
                "--start-maximized",
                "--window-position=0,0",
                "--window-size=2560,1440",
            ],
        )
        page.goto.assert_called_once_with(
            "https://example.com",
            wait_until="domcontentloaded",
            timeout=60000,
        )

    def test_headless_browser_uses_detected_screen_resolution(self):
        playwright = Mock()
        browser = Mock()
        context = Mock()
        page = Mock()
        playwright.chromium.launch.return_value = browser
        browser.new_context.return_value = context
        context.new_page.return_value = page

        with (
            patch(
                "util.playwrightUtil.browser_utility.sync_playwright"
            ) as sync_playwright,
            patch(
                "util.playwrightUtil.browser_utility."
                "_get_primary_screen_resolution",
                return_value=(2560, 1440),
            ),
        ):
            sync_playwright.return_value.start.return_value = playwright
            BrowserUtility().launch_browser("https://example.com", headless=True)

        browser.new_context.assert_called_once_with(
            viewport={"width": 2560, "height": 1440}
        )

    def test_limits_browser_launch_and_navigation_time_to_deadline(self):
        playwright = Mock()
        browser = Mock()
        context = Mock()
        page = Mock()
        playwright.chromium.launch.return_value = browser
        browser.new_context.return_value = context
        context.new_page.return_value = page
        deadline = 25.0

        with (
            patch(
                "util.playwrightUtil.browser_utility.sync_playwright"
            ) as sync_playwright,
            patch(
                "util.playwrightUtil.browser_utility."
                "_get_primary_screen_resolution",
                return_value=(2560, 1440),
            ),
            patch(
                "util.playwrightUtil.browser_utility.time.monotonic",
                return_value=10.0,
            ),
        ):
            sync_playwright.return_value.start.return_value = playwright
            BrowserUtility().launch_browser(
                "https://example.com",
                deadline=deadline,
            )

        self.assertEqual(
            playwright.chromium.launch.call_args.kwargs["timeout"],
            15_000,
        )
        page.set_default_navigation_timeout.assert_called_once_with(15_000)
        page.goto.assert_called_once_with(
            "https://example.com",
            wait_until="domcontentloaded",
            timeout=15_000,
        )

    def test_saves_failure_screenshot_to_configured_folder(self):
        with tempfile.TemporaryDirectory() as screenshot_folder:
            browser = BrowserUtility()
            browser.page = Mock()
            browser.page.screenshot.side_effect = (
                lambda path, full_page: Path(path).touch()
            )

            with patch(
                "util.playwrightUtil.browser_utility.FAILURE_SCREENSHOTS_FOLDER",
                screenshot_folder,
            ):
                screenshot_path = browser.capture_failure_screenshot()

            self.assertTrue(os.path.isfile(screenshot_path))
            self.assertEqual(os.path.dirname(screenshot_path), screenshot_folder)
            browser.page.screenshot.assert_called_once_with(
                path=screenshot_path,
                full_page=True,
            )

    def test_captures_screenshot_before_quitting_during_exception(self):
        browser = BrowserUtility()
        page = Mock()
        page.video = None
        browser.page = page

        with patch.object(browser, "capture_failure_screenshot") as capture:
            with self.assertRaisesRegex(RuntimeError, "pipeline failed"):
                try:
                    raise RuntimeError("pipeline failed")
                finally:
                    browser.quit_browser()

        capture.assert_called_once_with()
        page.close.assert_called_once_with()

    def test_reads_video_path_after_context_close_before_stopping_playwright(self):
        events = []
        browser = BrowserUtility()
        browser.page = Mock()
        browser.page.close.side_effect = lambda: events.append("page.close")
        browser.context = Mock()
        browser.context.close.side_effect = lambda: events.append("context.close")
        browser.browser = Mock()
        browser.browser.close.side_effect = lambda: events.append("browser.close")
        browser.playwright = Mock()
        browser.playwright.stop.side_effect = lambda: events.append(
            "playwright.stop"
        )
        video = Mock()
        video.path.side_effect = lambda: events.append("video.path") or Path(
            "recording.webm"
        )

        recording_path = browser.quit_browser(
            capture_failure=False,
            video=video,
        )

        self.assertEqual(recording_path, Path("recording.webm"))
        self.assertEqual(
            events,
            [
                "page.close",
                "context.close",
                "video.path",
                "browser.close",
                "playwright.stop",
            ],
        )

    def test_stops_browser_when_recording_path_cannot_be_read(self):
        browser = BrowserUtility()
        browser.page = Mock()
        browser.context = Mock()
        browser_instance = Mock()
        playwright_instance = Mock()
        browser.browser = browser_instance
        browser.playwright = playwright_instance
        video = Mock()
        video.path.side_effect = RuntimeError("recording path unavailable")

        with self.assertRaisesRegex(
            RuntimeError,
            "recording path unavailable",
        ):
            browser.quit_browser(capture_failure=False, video=video)

        browser_instance.close.assert_called_once_with()
        playwright_instance.stop.assert_called_once_with()
        self.assertIsNone(browser.page)
        self.assertIsNone(browser.context)
        self.assertIsNone(browser.browser)
        self.assertIsNone(browser.playwright)


if __name__ == "__main__":
    unittest.main()
