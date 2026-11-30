import unittest
import tempfile
from pathlib import Path
from unittest.mock import Mock, call, patch

from mks06_videographer.DuckDuckGoOperator import (
    DUCKDUCKGO_URL,
    _search_headline,
    search_images_for_duration_groups,
)
from mks06_videographer.ImageRecording import convert_recording_to_mp4


class DuckDuckGoOperatorTests(unittest.TestCase):
    def setUp(self):
        self.config = {"MaxRecordingMinutes": 8}
        config_patch = patch(
            "util.configUtil.configUtil.ConfigUtil.get_app_config",
            return_value=self.config,
        )
        config_patch.start()
        self.addCleanup(config_patch.stop)
        sleep_patch = patch("mks06_videographer.ImageRecording.time.sleep")
        sleep_patch.start()
        self.addCleanup(sleep_patch.stop)

    def test_runs_one_search_and_image_pass_for_each_headline(self):
        browsers = [Mock(), Mock()]
        pages = [Mock(), Mock()]
        browsers[0].launch_browser.return_value = pages[0]
        browsers[1].launch_browser.return_value = pages[1]
        browsers[0].quit_browser.return_value = Path("recording-one.webm")
        browsers[1].quit_browser.return_value = Path("recording-two.webm")
        duckduckgo_pages = [Mock(), Mock()]
        for duckduckgo_page in duckduckgo_pages:
            duckduckgo_page.search.return_value = True
            duckduckgo_page.navigate_to_images.return_value = True
            duckduckgo_page.click_images.return_value = False
        image_sets = [[Mock()], [Mock(), Mock()]]
        duckduckgo_pages[0].find_images.return_value = image_sets[0]
        duckduckgo_pages[1].find_images.return_value = image_sets[1]

        with tempfile.TemporaryDirectory() as temporary_directory:
            dumps_folder = Path(temporary_directory)
            videos_folder = dumps_folder / "ScreenRecordings_sample"
            with (
                patch(
                    "mks06_videographer.DuckDuckGoOperator.DUMPS_FOLDER",
                    dumps_folder,
                ),
                patch(
                    "mks06_videographer.DuckDuckGoOperator."
                    "read_duration_group_record_items",
                    return_value=[
                        (1, "Headline one", 600),
                        (2, "Headline two", 100),
                    ],
                ),
                patch(
                    "mks06_videographer.ImageRecording.time.monotonic",
                    side_effect=[100.0] * 5 + [200.0] * 5,
                ),
                patch(
                    "mks06_videographer.ImageRecording.BrowserUtility",
                    side_effect=browsers,
                ),
                patch(
                    "mks06_videographer.DuckDuckGoOperator.DuckDuckGoPage",
                    side_effect=duckduckgo_pages,
                ) as page_factory,
                patch(
                    "mks06_videographer.ImageRecording."
                    "convert_recording_to_mp4",
                ) as convert_recording,
            ):
                search_images_for_duration_groups("groups.json", "sample")

            self.assertEqual(
                [
                    call(
                        url=DUCKDUCKGO_URL,
                        headless=False,
                        browser_type="chromium",
                        record_video_dir=videos_folder,
                        deadline=580.0,
                    ),
                    call(
                        url=DUCKDUCKGO_URL,
                        headless=False,
                        browser_type="chromium",
                        record_video_dir=videos_folder,
                        deadline=300.0,
                    ),
                ],
                [
                    browsers[0].launch_browser.call_args,
                    browsers[1].launch_browser.call_args,
                ],
            )
            self.assertEqual(
                convert_recording.call_args_list,
                [
                    call(
                        Path("recording-one.webm"),
                        videos_folder / "screenrec_1.mp4",
                    ),
                    call(
                        Path("recording-two.webm"),
                        videos_folder / "screenrec_2.mp4",
                    ),
                ],
            )

        self.assertEqual(page_factory.call_args_list, [call(pages[0]), call(pages[1])])
        for index, headline in enumerate(("Headline one", "Headline two")):
            duckduckgo_pages[index].search.assert_called_once_with(
                headline,
                (580.0, 300.0)[index],
            )
            duckduckgo_pages[index].navigate_to_images.assert_called_once_with(
                (580.0, 300.0)[index]
            )
            duckduckgo_pages[index].click_images.assert_called_once_with(
                image_sets[index],
                (580.0, 300.0)[index],
            )
            browsers[index].quit_browser.assert_called_once_with(
                video=pages[index].video
            )
            pages[index].wait_for_timeout.assert_not_called()

    def test_recording_deadline_uses_duration_up_to_eight_minutes(self):
        for duration, budget in [(1, 1), (479, 479), (480, 480), (481, 480)]:
            with self.subTest(duration=duration):
                browser = Mock()
                page = Mock()
                browser.launch_browser.return_value = page
                browser.quit_browser.return_value = None
                with (
                    patch(
                        "mks06_videographer.ImageRecording.BrowserUtility",
                        return_value=browser,
                    ),
                    patch(
                        "mks06_videographer.ImageRecording.time.monotonic",
                        side_effect=[100.0, 100.0 + budget],
                    ),
                ):
                    _search_headline(1, "Headline", duration, Path("videos"))

                self.assertEqual(
                    browser.launch_browser.call_args.kwargs["deadline"],
                    100.0 + budget,
                )
                browser.quit_browser.assert_called_once_with(video=page.video)

    def test_recording_deadline_respects_configured_limit(self):
        self.config["MaxRecordingMinutes"] = 2
        for duration, budget in [(119, 119), (120, 120), (121, 120)]:
            with self.subTest(duration=duration):
                browser = Mock()
                browser.quit_browser.return_value = None
                with (
                    patch(
                        "mks06_videographer.ImageRecording.BrowserUtility",
                        return_value=browser,
                    ),
                    patch(
                        "mks06_videographer.ImageRecording.time.monotonic",
                        side_effect=[100.0, 100.0 + budget],
                    ),
                ):
                    _search_headline(1, "Headline", duration, Path("videos"))
                self.assertEqual(
                    browser.launch_browser.call_args.kwargs["deadline"],
                    100.0 + budget,
                )
                browser.quit_browser.assert_called_once()

    def test_closes_capped_recording_before_starting_next_record(self):
        events = Mock()
        browsers = [Mock(), Mock()]
        for index, browser in enumerate(browsers):
            events.attach_mock(browser, f"browser{index}")
            browser.quit_browser.return_value = None

        with tempfile.TemporaryDirectory() as temporary_directory:
            with (
                patch(
                    "mks06_videographer.DuckDuckGoOperator.DUMPS_FOLDER",
                    Path(temporary_directory),
                ),
                patch(
                    "mks06_videographer.DuckDuckGoOperator."
                    "read_duration_group_record_items",
                    return_value=[(1, "Long", 600), (2, "Short", 60)],
                ),
                patch(
                    "mks06_videographer.ImageRecording.BrowserUtility",
                    side_effect=browsers,
                ),
                patch(
                    "mks06_videographer.ImageRecording.time.monotonic",
                    side_effect=[100.0, 580.0, 600.0, 660.0],
                ),
            ):
                search_images_for_duration_groups("groups.json", "sample")

        self.assertEqual(
            [entry[0] for entry in events.mock_calls],
            [
                "browser0.launch_browser",
                "browser0.quit_browser",
                "browser1.launch_browser",
                "browser1.quit_browser",
            ],
        )

    def test_converts_video_and_removes_playwright_recording_after_success(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            recording_path = Path(temporary_directory) / "recording.webm"
            output_path = Path(temporary_directory) / "screenrec_1.mp4"
            recording_path.touch()
            clip = Mock()
            clip.write_videofile.side_effect = (
                lambda output, **_: Path(output).touch()
            )

            with patch(
                "mks06_videographer.ImageRecording.VideoFileClip",
                return_value=clip,
            ) as video_file_clip:
                convert_recording_to_mp4(recording_path, output_path)

            video_file_clip.assert_called_once_with(str(recording_path))
            clip.write_videofile.assert_called_once_with(
                str(output_path),
                codec="libx264",
                audio_codec="aac",
                logger=None,
            )
            clip.close.assert_called_once_with()
            self.assertTrue(output_path.is_file())
            self.assertFalse(recording_path.exists())

    def test_cycles_through_images_until_the_record_deadline(self):
            browser = Mock()
            page = Mock()
            browser.launch_browser.return_value = page
            browser.quit_browser.return_value = Path("recording.webm")
            duckduckgo_page = Mock()
            duckduckgo_page.search.return_value = True
            duckduckgo_page.navigate_to_images.return_value = True
            images = [Mock()]
            duckduckgo_page.find_images.return_value = images
            duckduckgo_page.click_images.side_effect = [True, True, False]

            with tempfile.TemporaryDirectory() as temporary_directory:
                videos_folder = Path(temporary_directory)
                with (
                    patch(
                        "mks06_videographer.ImageRecording.BrowserUtility",
                        return_value=browser,
                    ),
                    patch(
                        "mks06_videographer.DuckDuckGoOperator.DuckDuckGoPage",
                        return_value=duckduckgo_page,
                    ),
                    patch(
                        "mks06_videographer.ImageRecording.time.monotonic",
                        side_effect=[100.0] * 7,
                    ),
                    patch(
                        "mks06_videographer.ImageRecording."
                        "convert_recording_to_mp4",
                    ) as convert_recording,
                ):
                    _search_headline(7, "Headline", 5, videos_folder)

                self.assertEqual(duckduckgo_page.find_images.call_count, 3)
                self.assertEqual(
                    duckduckgo_page.click_images.call_args_list,
                    [call(images, 105.0), call(images, 105.0), call(images, 105.0)],
                )
                browser.quit_browser.assert_called_once_with(video=page.video)
                convert_recording.assert_called_once_with(
                    Path("recording.webm"),
                    videos_folder / "screenrec_7.mp4",
                )

    def test_keeps_recording_until_deadline_when_no_images_are_found(self):
            browser = Mock()
            page = Mock()
            browser.launch_browser.return_value = page
            browser.quit_browser.return_value = Path("recording.webm")
            duckduckgo_page = Mock()
            duckduckgo_page.search.return_value = True
            duckduckgo_page.navigate_to_images.return_value = True
            duckduckgo_page.find_images.return_value = []

            with tempfile.TemporaryDirectory() as temporary_directory:
                videos_folder = Path(temporary_directory)
                with (
                    patch(
                        "mks06_videographer.ImageRecording.BrowserUtility",
                        return_value=browser,
                    ),
                    patch(
                        "mks06_videographer.DuckDuckGoOperator.DuckDuckGoPage",
                        return_value=duckduckgo_page,
                    ),
                    patch(
                        "mks06_videographer.ImageRecording.time.monotonic",
                        side_effect=[100.0] * 6 + [105.0],
                    ),
                    patch(
                        "mks06_videographer.ImageRecording."
                        "convert_recording_to_mp4",
                    ),
                ):
                    _search_headline(8, "Headline", 5, videos_folder)

                page.wait_for_timeout.assert_called_once_with(250)
                duckduckgo_page.find_images.assert_called_once_with()
                duckduckgo_page.click_images.assert_not_called()
                browser.quit_browser.assert_called_once_with(video=page.video)


if __name__ == "__main__":
    unittest.main()
