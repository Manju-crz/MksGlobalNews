import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import MaithiliDriver


class MaithiliDriverTests(unittest.TestCase):
    def test_clears_dump_files_and_folders_before_pipeline_when_enabled(self):
        config = {
            name: False for name in (
                "ScrapeHeadlines", "SegregateHeadlines", "WriteArticles",
                "GenerateAudio", "GroupDuration", "GenerateGreetings",
                "GenerateGreetingImages", "GenerateFinalVideos",
                "GenerateYouTubeMetadata", "RecordGoogle", "RecordBrave",
                "RecordDuckDuckGo", "UploadYouTubeVideos",
            )
        }
        config["ClearDumpsBeforeRun"] = True
        with tempfile.TemporaryDirectory() as temporary_directory:
            dumps_folder = Path(temporary_directory)
            (dumps_folder / "old.json").write_text("old", encoding="utf-8")
            nested_folder = dumps_folder / "old_run"
            nested_folder.mkdir()
            (nested_folder / "video.mp4").write_bytes(b"old")
            config["ScrapeHeadlines"] = True
            with (
                patch("MaithiliDriver.DUMPS_FOLDER", dumps_folder),
                patch("MaithiliDriver.ConfigUtil.get_app_config", return_value=config),
                patch(
                    "MaithiliDriver.scrape_all_headlines",
                    side_effect=lambda _: self.assertEqual(
                        list(dumps_folder.iterdir()), []
                    ),
                ),
            ):
                MaithiliDriver.main()
            self.assertEqual(list(dumps_folder.iterdir()), [])

    def test_preserves_dump_contents_when_clear_flag_is_disabled(self):
        config = {
            name: False for name in (
                "ScrapeHeadlines", "SegregateHeadlines", "WriteArticles",
                "GenerateAudio", "GroupDuration", "GenerateGreetings",
                "GenerateGreetingImages", "GenerateFinalVideos",
                "GenerateYouTubeMetadata", "RecordGoogle", "RecordBrave",
                "RecordDuckDuckGo", "UploadYouTubeVideos",
            )
        }
        config["ClearDumpsBeforeRun"] = False
        with tempfile.TemporaryDirectory() as temporary_directory:
            dumps_folder = Path(temporary_directory)
            old_file = dumps_folder / "old.json"
            old_file.write_text("old", encoding="utf-8")
            with (
                patch("MaithiliDriver.DUMPS_FOLDER", dumps_folder),
                patch("MaithiliDriver.ConfigUtil.get_app_config", return_value=config),
            ):
                MaithiliDriver.main()
            self.assertEqual(old_file.read_text(encoding="utf-8"), "old")

    def test_prints_total_execution_time_after_pipeline_stages(self):
        config = {
            name: False for name in (
                "ScrapeHeadlines", "SegregateHeadlines", "WriteArticles",
                "GenerateAudio", "GroupDuration", "GenerateGreetings",
                "GenerateGreetingImages", "GenerateFinalVideos",
                "GenerateYouTubeMetadata", "RecordGoogle", "RecordBrave",
                "RecordDuckDuckGo", "UploadYouTubeVideos",
            )
        }
        config["GenerateYouTubeMetadata"] = True
        events = Mock()
        with (
            patch("MaithiliDriver.ConfigUtil.get_app_config", return_value=config),
            patch("MaithiliDriver.time.perf_counter", side_effect=[100.0, 3823.5]),
            patch("MaithiliDriver.generate_group_metadata") as metadata,
            patch("builtins.print") as print_result,
        ):
            events.attach_mock(metadata, "metadata")
            events.attach_mock(print_result, "print")
            MaithiliDriver.main()
        self.assertEqual([event[0] for event in events.mock_calls], ["metadata", "print"])
        print_result.assert_called_once_with(
            "Total pipeline execution time: 1 hours, 2 minutes, 3 seconds"
        )

    def test_youtube_stages_are_independently_controlled_and_ordered(self):
        disabled = {
            name: False for name in (
                "ScrapeHeadlines", "SegregateHeadlines", "WriteArticles",
                "GenerateAudio", "GroupDuration", "GenerateGreetings",
                "GenerateGreetingImages", "GenerateFinalVideos",
                "GenerateYouTubeMetadata", "RecordGoogle", "RecordBrave",
                "RecordDuckDuckGo", "UploadYouTubeVideos",
            )
        }
        for metadata_flag, upload_flag in ((False, False), (True, False),
                                            (False, True), (True, True)):
            with self.subTest(metadata=metadata_flag, upload=upload_flag):
                config = {**disabled, "GenerateYouTubeMetadata": metadata_flag,
                          "UploadYouTubeVideos": upload_flag}
                events = []
                with (
                    patch("MaithiliDriver.ConfigUtil.get_app_config", return_value=config),
                    patch("MaithiliDriver.generate_group_metadata",
                          side_effect=lambda filename: events.append(("metadata", filename))),
                    patch("MaithiliDriver.upload_group_videos",
                          side_effect=lambda filename: events.append(("upload", filename))),
                ):
                    MaithiliDriver.main()
                filename = "2026_11_28_21_52_duration_groups.json"
                expected = ([("metadata", filename)] if metadata_flag else [])
                if upload_flag:
                    expected.append(("upload", filename))
                self.assertEqual(events, expected)

        with (
            patch("MaithiliDriver.ConfigUtil.get_app_config",
                  return_value={**disabled, "UploadYouTubeVideos": "true"}),
            self.assertRaisesRegex(ValueError, "UploadYouTubeVideos must be a boolean"),
        ):
            MaithiliDriver.main()
        del disabled["UploadYouTubeVideos"]
        with (
            patch("MaithiliDriver.ConfigUtil.get_app_config", return_value=disabled),
            patch("MaithiliDriver.upload_group_videos") as upload,
        ):
            MaithiliDriver.main()
        upload.assert_not_called()

    def test_opens_chatgpt_only_after_scraping_and_segregation(self):
        events = []
        with (
            patch(
                "MaithiliDriver.ConfigUtil.get_app_config",
                return_value={
                    "ScrapeHeadlines": True,
                    "SegregateHeadlines": True,
                    "WriteArticles": True,
                    "GenerateAudio": False,
                    "GroupDuration": False,
                    "GenerateGreetings": False,
                    "GenerateGreetingImages": False,
                    "RecordGoogle": False,
                    "RecordBrave": False,
                    "RecordDuckDuckGo": False,
                },
            ),
            patch(
                "MaithiliDriver.scrape_all_headlines",
                side_effect=lambda filename: events.append(
                    ("scrape", filename)
                ) or [],
            ) as coordinator,
            patch(
                "MaithiliDriver.segregate_headlines",
                side_effect=lambda headlines_file, segregated_file: events.append(
                    ("segregate", headlines_file, segregated_file)
                ) or {},
            ) as segregator,
            patch(
                "MaithiliDriver.write_articles",
                side_effect=lambda timestamp, segregated_file: events.append(
                    ("write", timestamp, segregated_file)
                ),
            ) as submit_to_chatgpt,
            patch(
                "MaithiliDriver.retry_incomplete_articles",
                side_effect=lambda timestamp, segregated_file: events.append(
                    ("retry", timestamp, segregated_file)
                ),
            ) as retry_articles,
        ):
            MaithiliDriver.main()

        coordinator.assert_called_once()
        headlines_file = coordinator.call_args.args[0]
        timestamp = headlines_file.removesuffix("_headlines.json")
        segregated_file = headlines_file.replace(
            "_headlines.json",
            "_segregated_headlines.json",
        )
        segregator.assert_called_once_with(headlines_file, segregated_file)
        submit_to_chatgpt.assert_called_once_with(timestamp, segregated_file)
        retry_articles.assert_called_once_with(timestamp, segregated_file)
        self.assertEqual(
            [event[0] for event in events],
            ["scrape", "segregate", "write", "retry"],
        )

    def test_runs_each_stage_only_when_its_config_flag_is_true(self):
        stage_settings = [
            ("ScrapeHeadlines", "scrape"),
            ("SegregateHeadlines", "segregate"),
            ("WriteArticles", "write"),
        ]

        for enabled_setting, expected_stage in stage_settings:
            with self.subTest(setting=enabled_setting):
                config = {
                    "ScrapeHeadlines": False,
                    "SegregateHeadlines": False,
                    "WriteArticles": False,
                    "GenerateAudio": False,
                    "GroupDuration": False,
                    "GenerateGreetings": False,
                    "GenerateGreetingImages": False,
                    "RecordGoogle": False,
                    "RecordBrave": False,
                    "RecordDuckDuckGo": False,
                }
                config[enabled_setting] = True
                events = []

                with (
                    patch(
                        "MaithiliDriver.ConfigUtil.get_app_config",
                        return_value=config,
                    ),
                    patch(
                        "MaithiliDriver.scrape_all_headlines",
                        side_effect=lambda filename: events.append("scrape"),
                    ),
                    patch(
                        "MaithiliDriver.segregate_headlines",
                        side_effect=lambda headlines_file, segregated_file: (
                            events.append("segregate")
                        ),
                    ),
                    patch(
                        "MaithiliDriver.write_articles",
                        side_effect=lambda timestamp, segregated_file: (
                            events.append("write")
                        ),
                    ),
                    patch(
                        "MaithiliDriver.retry_incomplete_articles",
                        side_effect=lambda timestamp, segregated_file: (
                            events.append("retry")
                        ),
                    ),
                ):
                    MaithiliDriver.main()

                expected_events = [expected_stage]
                if expected_stage == "write":
                    expected_events.append("retry")
                self.assertEqual(events, expected_events)

    def test_groups_audio_after_generation_using_timestamp_and_filename(self):
        events = []
        with (
            patch(
                "MaithiliDriver.ConfigUtil.get_app_config",
                return_value={
                    "ScrapeHeadlines": False,
                    "SegregateHeadlines": False,
                    "WriteArticles": False,
                    "GenerateAudio": True,
                    "GroupDuration": True,
                    "GenerateGreetings": True,
                    "GenerateGreetingImages": True,
                    "GenerateFinalVideos": True,
                    "GenerateYouTubeMetadata": True,
                    "RecordGoogle": True,
                    "RecordBrave": True,
                    "RecordDuckDuckGo": True,
                },
            ),
            patch(
                "MaithiliDriver.generate_audio_for_articles",
                side_effect=lambda timestamp: events.append(
                    ("generate_audio", timestamp)
                ),
            ),
            patch(
                "MaithiliDriver.create_duration_groups",
                side_effect=lambda timestamp, filename: events.append(
                    ("group_audio", timestamp, filename)
                ),
            ) as group_audio,
            patch(
                "MaithiliDriver.generate_greeting_audio",
                side_effect=lambda filename: events.append(("greetings", filename)),
            ) as generate_greetings,
            patch(
                "MaithiliDriver.generate_greeting_images",
                side_effect=lambda filename: events.append(("greeting_images", filename)),
            ) as generate_greeting_images,
            patch(
                "MaithiliDriver.search_images_for_duration_groups",
                side_effect=lambda filename: events.append(
                    ("google_images", filename)
                ),
            ) as google_images,
            patch(
                "MaithiliDriver.search_brave_images_for_duration_groups",
                side_effect=lambda filename: events.append(
                    ("brave_images", filename)
                ),
            ) as brave_images,
            patch(
                "MaithiliDriver.search_duckduckgo_images_for_duration_groups",
                side_effect=lambda filename, timestamp: events.append(
                    ("duckduckgo_images", filename, timestamp)
                ),
            ) as duckduckgo_images,
            patch(
                "MaithiliDriver.generate_group_videos",
                side_effect=lambda filename: events.append(("final_videos", filename)),
            ) as generate_videos,
            patch(
                "MaithiliDriver.generate_group_metadata",
                side_effect=lambda filename: events.append(("youtube_metadata", filename)),
            ) as generate_metadata,
        ):
            MaithiliDriver.main()

        timestamp = "2026_11_24_11_11"
        group_audio.assert_called_once_with(
            timestamp,
            f"{timestamp}_duration_groups.json",
        )
        generate_greetings.assert_called_once_with(
            f"{timestamp}_duration_groups.json"
        )
        generate_greeting_images.assert_called_once_with(
            f"{timestamp}_duration_groups.json"
        )
        google_images.assert_called_once_with(
            f"{timestamp}_duration_groups.json"
        )
        brave_images.assert_called_once_with(
            f"{timestamp}_duration_groups.json"
        )
        duckduckgo_images.assert_called_once_with(
            f"{timestamp}_duration_groups.json",
            timestamp,
        )
        generate_videos.assert_called_once_with(f"{timestamp}_duration_groups.json")
        generate_metadata.assert_called_once_with(f"{timestamp}_duration_groups.json")
        self.assertEqual(
            events,
            [
                ("generate_audio", timestamp),
                ("group_audio", timestamp, f"{timestamp}_duration_groups.json"),
                ("google_images", f"{timestamp}_duration_groups.json"),
                ("brave_images", f"{timestamp}_duration_groups.json"),
                (
                    "duckduckgo_images",
                    f"{timestamp}_duration_groups.json",
                    timestamp,
                ),
                ("greetings", f"{timestamp}_duration_groups.json"),
                ("greeting_images", f"{timestamp}_duration_groups.json"),
                ("final_videos", f"{timestamp}_duration_groups.json"),
                ("youtube_metadata", f"{timestamp}_duration_groups.json"),
            ],
        )

    def test_greetings_flag_controls_independent_generation(self):
        config = {
            "ScrapeHeadlines": False,
            "SegregateHeadlines": False,
            "WriteArticles": False,
            "GenerateAudio": False,
            "GroupDuration": False,
            "GenerateGreetingImages": False,
            "RecordGoogle": False,
            "RecordBrave": False,
            "RecordDuckDuckGo": False,
        }
        for flag in (False, True, "true"):
            with self.subTest(flag=flag):
                settings = config.copy()
                if flag is not None:
                    settings["GenerateGreetings"] = flag
                with (
                    patch("MaithiliDriver.ConfigUtil.get_app_config", return_value=settings),
                    patch("MaithiliDriver.generate_greeting_audio") as generate,
                ):
                    if flag == "true":
                        with self.assertRaisesRegex(
                            ValueError, "GenerateGreetings must be a boolean"
                        ):
                            MaithiliDriver.main()
                    else:
                        MaithiliDriver.main()

                    if flag is True:
                        generate.assert_called_once_with(
                            "2026_11_24_11_11_duration_groups.json"
                        )
                    else:
                        generate.assert_not_called()

    def test_greeting_image_flag_controls_independent_generation(self):
        config = {
            "ScrapeHeadlines": False,
            "SegregateHeadlines": False,
            "WriteArticles": False,
            "GenerateAudio": False,
            "GroupDuration": False,
            "GenerateGreetings": False,
            "RecordGoogle": False,
            "RecordBrave": False,
            "RecordDuckDuckGo": False,
        }
        for flag in (False, True, "true"):
            with self.subTest(flag=flag):
                settings = config.copy()
                if flag is not None:
                    settings["GenerateGreetingImages"] = flag
                with (
                    patch("MaithiliDriver.ConfigUtil.get_app_config", return_value=settings),
                    patch("MaithiliDriver.generate_greeting_images") as generate,
                ):
                    if flag == "true":
                        with self.assertRaisesRegex(
                            ValueError, "GenerateGreetingImages must be a boolean"
                        ):
                            MaithiliDriver.main()
                    else:
                        MaithiliDriver.main()

                    if flag is True:
                        generate.assert_called_once_with(
                            "2026_11_24_11_11_duration_groups.json"
                        )
                    else:
                        generate.assert_not_called()

    def test_final_video_flag_controls_independent_generation(self):
        config = {
            "ScrapeHeadlines": False,
            "SegregateHeadlines": False,
            "WriteArticles": False,
            "GenerateAudio": False,
            "GroupDuration": False,
            "GenerateGreetings": False,
            "GenerateGreetingImages": False,
            "RecordGoogle": False,
            "RecordBrave": False,
            "RecordDuckDuckGo": False,
        }
        for flag in (None, False, True, "true"):
            with self.subTest(flag=flag):
                settings = config.copy()
                if flag is not None:
                    settings["GenerateFinalVideos"] = flag
                with (
                    patch("MaithiliDriver.ConfigUtil.get_app_config", return_value=settings),
                    patch("MaithiliDriver.generate_group_videos") as generate,
                ):
                    if flag == "true":
                        with self.assertRaisesRegex(
                            ValueError, "GenerateFinalVideos must be a boolean"
                        ):
                            MaithiliDriver.main()
                    else:
                        MaithiliDriver.main()
                    if flag is True:
                        generate.assert_called_once_with(
                            "2026_11_24_11_11_duration_groups.json"
                        )
                    else:
                        generate.assert_not_called()

    def test_youtube_metadata_flag_controls_independent_generation(self):
        config = {
            "ScrapeHeadlines": False,
            "SegregateHeadlines": False,
            "WriteArticles": False,
            "GenerateAudio": False,
            "GroupDuration": False,
            "GenerateGreetings": False,
            "GenerateGreetingImages": False,
            "GenerateFinalVideos": False,
            "RecordGoogle": False,
            "RecordBrave": False,
            "RecordDuckDuckGo": False,
        }
        for flag in (None, False, True, "true"):
            with self.subTest(flag=flag):
                settings = config.copy()
                if flag is not None:
                    settings["GenerateYouTubeMetadata"] = flag
                with (
                    patch("MaithiliDriver.ConfigUtil.get_app_config", return_value=settings),
                    patch("MaithiliDriver.generate_group_metadata") as generate,
                ):
                    if flag == "true":
                        with self.assertRaisesRegex(
                            ValueError, "GenerateYouTubeMetadata must be a boolean"
                        ):
                            MaithiliDriver.main()
                    else:
                        MaithiliDriver.main()
                    if flag is True:
                        generate.assert_called_once_with(
                            "2026_11_24_11_11_duration_groups.json"
                        )
                    else:
                        generate.assert_not_called()

    def test_rejects_non_boolean_pipeline_settings(self):
        with patch(
            "MaithiliDriver.ConfigUtil.get_app_config",
            return_value={
                "ScrapeHeadlines": "true",
                "SegregateHeadlines": True,
                "WriteArticles": True,
            },
        ):
            with self.assertRaisesRegex(
                ValueError,
                "ScrapeHeadlines must be a boolean in Config.json",
            ):
                MaithiliDriver.main()


if __name__ == "__main__":
    unittest.main()
