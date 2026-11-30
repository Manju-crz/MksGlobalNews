import unittest
import tempfile
from pathlib import Path
from unittest.mock import Mock, call, patch

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from mks06_videographer.ImageRecording import record_headline
from mks06_videographer import BraveOperator, GoogleOperator


class ImageRecordingTests(unittest.TestCase):
    def setUp(self):
        sleep_patch = patch("mks06_videographer.ImageRecording.time.sleep")
        sleep_patch.start()
        self.addCleanup(sleep_patch.stop)

    def test_waits_five_seconds_after_search_before_opening_images(self):
        clock = [100.0]
        events = Mock()
        browser = Mock()
        browser.quit_browser.return_value = None
        search_page = Mock()
        search_page.find_images.return_value = [Mock()]
        search_page.click_images.return_value = False
        events.attach_mock(search_page, "search_page")
        with (
            patch(
                "mks06_videographer.ImageRecording.ConfigUtil.get_max_recording_minutes",
                return_value=8,
            ),
            patch("mks06_videographer.ImageRecording.BrowserUtility", return_value=browser),
            patch(
                "mks06_videographer.ImageRecording.time.monotonic",
                side_effect=lambda: clock[0],
            ),
            patch(
                "mks06_videographer.ImageRecording.time.sleep",
                side_effect=lambda seconds: clock.__setitem__(0, clock[0] + seconds),
            ) as sleep,
        ):
            events.attach_mock(sleep, "sleep")
            record_headline(1, "Headline", 10, Path("videos"), "url", Mock(return_value=search_page))

        self.assertEqual(
            events.mock_calls[:3],
            [call.search_page.search("Headline", 110.0),
             call.sleep(5),
             call.search_page.navigate_to_images(110.0)],
        )

    def test_short_remaining_duration_stops_before_images(self):
        for duration in (2, 4, 5):
            with self.subTest(duration=duration):
                clock = [100.0]
                browser = Mock()
                browser.quit_browser.return_value = None
                search_page = Mock()
                search_page.click_images.return_value = False
                with (
                    patch(
                        "mks06_videographer.ImageRecording.ConfigUtil.get_max_recording_minutes",
                        return_value=8,
                    ),
                    patch("mks06_videographer.ImageRecording.BrowserUtility", return_value=browser),
                    patch(
                        "mks06_videographer.ImageRecording.time.monotonic",
                        side_effect=lambda: clock[0],
                    ),
                    patch(
                        "mks06_videographer.ImageRecording.time.sleep",
                        side_effect=lambda seconds: clock.__setitem__(0, clock[0] + seconds),
                    ) as sleep,
                ):
                    record_headline(
                        1, "Headline", duration, Path("videos"), "url",
                        Mock(return_value=search_page),
                    )
                sleep.assert_called_once_with(duration)
                search_page.navigate_to_images.assert_not_called()
                browser.quit_browser.assert_called_once()

    def test_does_not_wait_if_search_reaches_the_deadline(self):
        clock = [100.0]
        browser = Mock()
        browser.quit_browser.return_value = None
        search_page = Mock()
        search_page.search.side_effect = lambda *args: clock.__setitem__(0, 105.0) or True
        with (
            patch(
                "mks06_videographer.ImageRecording.ConfigUtil.get_max_recording_minutes",
                return_value=8,
            ),
            patch("mks06_videographer.ImageRecording.BrowserUtility", return_value=browser),
            patch(
                "mks06_videographer.ImageRecording.time.monotonic",
                side_effect=lambda: clock[0],
            ),
            patch("mks06_videographer.ImageRecording.time.sleep") as sleep,
        ):
            record_headline(1, "Headline", 5, Path("videos"), "url", Mock(return_value=search_page))
        sleep.assert_not_called()
        search_page.navigate_to_images.assert_not_called()
        browser.quit_browser.assert_called_once()

    def test_both_operators_close_each_record_before_starting_the_next(self):
        for module, name in [(GoogleOperator, "google"), (BraveOperator, "brave")]:
            with self.subTest(engine=name), tempfile.TemporaryDirectory() as temporary_directory:
                root = Path(temporary_directory)
                events = Mock()
                browsers = [Mock(), Mock()]
                pages = [Mock(), Mock()]
                for index, browser in enumerate(browsers):
                    events.attach_mock(browser, f"browser{index}")
                    browser.quit_browser.return_value = Path(f"recording{index}.webm")
                    pages[index].find_images.return_value = [Mock()]
                    pages[index].click_images.return_value = False

                with (
                    patch.object(module, "DUMPS_FOLDER", root),
                    patch.object(
                        module, "_resolve_duration_groups_file",
                        return_value=(root / "sample_duration_groups.json", "sample"),
                    ),
                    patch.object(
                        module, "read_duration_group_record_items",
                        return_value=[(1, "Long", 600), (2, "Short", 60)],
                    ),
                    patch.object(module, f"{name.capitalize()}Page", side_effect=pages),
                    patch(
                        "mks06_videographer.ImageRecording.BrowserUtility",
                        side_effect=browsers,
                    ),
                    patch(
                        "mks06_videographer.ImageRecording.ConfigUtil.get_max_recording_minutes",
                        return_value=2,
                    ),
                    patch(
                        "mks06_videographer.ImageRecording.time.monotonic",
                        side_effect=[100.0] * 5 + [200.0] * 5,
                    ),
                    patch(
                        "mks06_videographer.ImageRecording.convert_recording_to_mp4",
                    ) as convert,
                ):
                    module.search_images_for_duration_groups("sample_duration_groups.json")

                folder = root / "ScreenRecordings_sample"
                self.assertEqual(
                    [entry[0] for entry in events.mock_calls],
                    ["browser0.launch_browser", "browser0.quit_browser",
                     "browser1.launch_browser", "browser1.quit_browser"],
                )
                self.assertEqual(browsers[0].launch_browser.call_args.kwargs["deadline"], 220)
                self.assertEqual(browsers[1].launch_browser.call_args.kwargs["deadline"], 260)
                self.assertEqual(
                    convert.call_args_list,
                    [call(Path("recording0.webm"), folder / "screenrec_1.mp4"),
                     call(Path("recording1.webm"), folder / "screenrec_2.mp4")],
                )

    def test_records_repeated_clicks_with_configured_and_shorter_durations(self):
        for duration, budget in [(30, 30), (120, 120), (600, 120)]:
            with self.subTest(duration=duration):
                browser = Mock()
                page = browser.launch_browser.return_value
                browser.quit_browser.return_value = Path("recording.webm")
                search_page = Mock()
                images = [Mock()]
                search_page.find_images.return_value = images
                search_page.click_images.side_effect = [True, False]
                factory = Mock(return_value=search_page)
                folder = Path("videos")
                with (
                    patch(
                        "mks06_videographer.ImageRecording.ConfigUtil.get_max_recording_minutes",
                        return_value=2,
                    ),
                    patch(
                        "mks06_videographer.ImageRecording.BrowserUtility",
                        return_value=browser,
                    ),
                    patch(
                        "mks06_videographer.ImageRecording.time.monotonic",
                        side_effect=[100.0] * 6,
                    ),
                    patch(
                        "mks06_videographer.ImageRecording.convert_recording_to_mp4",
                    ) as convert,
                ):
                    record_headline(7, "Headline", duration, folder, "url", factory)

                deadline = 100.0 + budget
                browser.launch_browser.assert_called_once_with(
                    url="url", headless=False, browser_type="chromium",
                    record_video_dir=folder, deadline=deadline,
                )
                search_page.search.assert_called_once_with("Headline", deadline)
                search_page.navigate_to_images.assert_called_once_with(deadline)
                self.assertEqual(
                    search_page.click_images.call_args_list,
                    [call(images, deadline), call(images, deadline)],
                )
                browser.quit_browser.assert_called_once_with(video=page.video)
                convert.assert_called_once_with(
                    Path("recording.webm"), folder / "screenrec_7.mp4"
                )

    def test_deadline_closes_browser_and_unexpected_timeout_is_raised(self):
        for at_deadline in (True, False):
            with self.subTest(at_deadline=at_deadline):
                browser = Mock()
                browser.launch_browser.side_effect = PlaywrightTimeoutError("timeout")
                browser.quit_browser.return_value = None
                now = 220.0 if at_deadline else 101.0
                with (
                    patch(
                        "mks06_videographer.ImageRecording.ConfigUtil.get_max_recording_minutes",
                        return_value=2,
                    ),
                    patch(
                        "mks06_videographer.ImageRecording.BrowserUtility",
                        return_value=browser,
                    ),
                    patch(
                        "mks06_videographer.ImageRecording.time.monotonic",
                        side_effect=[100.0, now],
                    ),
                ):
                    if at_deadline:
                        record_headline(1, "Headline", 600, Path("videos"), "url", Mock())
                    else:
                        with self.assertRaises(PlaywrightTimeoutError):
                            record_headline(1, "Headline", 600, Path("videos"), "url", Mock())
                browser.quit_browser.assert_called_once_with(video=None)

    def test_waits_until_deadline_if_no_images_are_found(self):
        browser = Mock()
        page = browser.launch_browser.return_value
        browser.quit_browser.return_value = None
        search_page = Mock()
        search_page.find_images.return_value = []
        with (
            patch(
                "mks06_videographer.ImageRecording.ConfigUtil.get_max_recording_minutes",
                return_value=2,
            ),
            patch("mks06_videographer.ImageRecording.BrowserUtility", return_value=browser),
            patch(
                "mks06_videographer.ImageRecording.time.monotonic",
                side_effect=[100.0] * 6 + [105.0],
            ),
        ):
            record_headline(1, "Headline", 5, Path("videos"), "url", Mock(return_value=search_page))
        page.wait_for_timeout.assert_called_once_with(250)
        search_page.click_images.assert_not_called()
        browser.quit_browser.assert_called_once_with(video=page.video)
