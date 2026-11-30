import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mks05_audioGrouper.audioGrouper import create_duration_groups
from mks06_videographer.GoogleOperator import read_duration_group_record_items
from mks07_audioGreeter.audioGreeter import generate_greeting_audio
from mks08_imageGreeter.imageGreeter import generate_greeting_images


class AudioGrouperTests(unittest.TestCase):
    def write_articles(self, dumps_folder, timestamp, record_numbers):
        articles = dumps_folder / f"Articles_{timestamp}"
        articles.mkdir()
        for number in record_numbers:
            (articles / f"article_{number}.txt").write_text(
                f"  Headline {number}  \nArticle body", encoding="utf-8"
            )

    def test_groups_records_by_duration_and_writes_json_in_dumps(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            dumps_folder = Path(temporary_directory)
            timestamp = "2026_11_24_11_11"
            audio_folder = dumps_folder / f"Audio_{timestamp}"
            audio_folder.mkdir()
            durations = {
                1: 16 * 60 + 7,
                17: 9 * 60,
                3: 8 * 60,
                4: 26 * 60,
                5: 13 * 60,
                6: 12 * 60,
            }
            for record_number in durations:
                (audio_folder / f"Audio_{record_number}.mp3").touch()
            self.write_articles(dumps_folder, timestamp, durations)
            (audio_folder / "notes.mp3").touch()

            def read_duration(audio_path):
                record_number = int(audio_path.stem.split("_")[1])
                return durations[record_number]

            with (
                patch(
                    "mks05_audioGrouper.audioGrouper.DUMPS_FOLDER",
                    dumps_folder,
                ),
                patch(
                    "mks05_audioGrouper.audioGrouper._read_duration_seconds",
                    side_effect=read_duration,
                ),
                patch(
                    "mks05_audioGrouper.audioGrouper.ConfigUtil.get_app_config",
                    return_value={
                        "MinAudioGroupMins": 15,
                        "MaxAudioGroupMins": 25,
                    },
                ),
            ):
                output_path = create_duration_groups(
                    timestamp,
                    f"{timestamp}_duration_groups.json",
                )

            self.assertEqual(
                output_path,
                dumps_folder / f"{timestamp}_duration_groups.json",
            )
            with output_path.open(encoding="utf-8") as output_file:
                groups = json.load(output_file)
            self.assertEqual(
                groups,
                {
                    "group1": {"records": ["1 : 16:07"], "headlines": ["Headline 1"]},
                    "group2": {
                        "records": ["3 : 08:00", "17 : 09:00"],
                        "headlines": ["Headline 3", "Headline 17"],
                    },
                    "group3": {"records": ["4 : 26:00"], "headlines": ["Headline 4"]},
                    "group4": {
                        "records": ["5 : 13:00", "6 : 12:00"],
                        "headlines": ["Headline 5", "Headline 6"],
                    },
                },
            )

    def test_uses_configured_minimum_and_maximum_minutes(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            dumps_folder = Path(temporary_directory)
            timestamp = "configured"
            audio_folder = dumps_folder / f"Audio_{timestamp}"
            audio_folder.mkdir()
            for record_number in (1, 2):
                (audio_folder / f"Audio_{record_number}.mp3").touch()
            self.write_articles(dumps_folder, timestamp, (1, 2))

            def read_duration(audio_path):
                return {1: 16, 2: 14}[int(audio_path.stem.split("_")[1])] * 60

            with (
                patch(
                    "mks05_audioGrouper.audioGrouper.DUMPS_FOLDER",
                    dumps_folder,
                ),
                patch(
                    "mks05_audioGrouper.audioGrouper._read_duration_seconds",
                    side_effect=read_duration,
                ),
                patch(
                    "mks05_audioGrouper.audioGrouper.ConfigUtil.get_app_config",
                    return_value={
                        "MinAudioGroupMins": 15,
                        "MaxAudioGroupMins": 30,
                    },
                ),
            ):
                output_path = create_duration_groups(timestamp, "groups.json")

            with output_path.open(encoding="utf-8") as output_file:
                self.assertEqual(
                    json.load(output_file),
                    {"group1": {
                        "records": ["1 : 16:00", "2 : 14:00"],
                        "headlines": ["Headline 1", "Headline 2"],
                    }},
                )

    def test_uses_configured_minimum_when_rebalancing(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            dumps_folder = Path(temporary_directory)
            timestamp = "configured-minimum"
            audio_folder = dumps_folder / f"Audio_{timestamp}"
            audio_folder.mkdir()
            for record_number in (1, 2, 3):
                (audio_folder / f"Audio_{record_number}.mp3").touch()
            self.write_articles(dumps_folder, timestamp, (1, 2, 3))

            def read_duration(audio_path):
                return {1: 16, 2: 9, 3: 8}[
                    int(audio_path.stem.split("_")[1])
                ] * 60

            with (
                patch(
                    "mks05_audioGrouper.audioGrouper.DUMPS_FOLDER",
                    dumps_folder,
                ),
                patch(
                    "mks05_audioGrouper.audioGrouper._read_duration_seconds",
                    side_effect=read_duration,
                ),
                patch(
                    "mks05_audioGrouper.audioGrouper.ConfigUtil.get_app_config",
                    return_value={
                        "MinAudioGroupMins": 17,
                        "MaxAudioGroupMins": 25,
                    },
                ),
            ):
                output_path = create_duration_groups(timestamp, "groups.json")

            with output_path.open(encoding="utf-8") as output_file:
                self.assertEqual(
                    json.load(output_file),
                    {
                        "group1": {
                            "records": ["1 : 16:00", "2 : 09:00"],
                            "headlines": ["Headline 1", "Headline 2"],
                        },
                        "group2": {"records": ["3 : 08:00"], "headlines": ["Headline 3"]},
                    },
                )

    def test_missing_or_empty_headline_does_not_replace_existing_groups(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "Audio_sample").mkdir()
            (root / "Audio_sample" / "Audio_1.mp3").touch()
            (root / "Articles_sample").mkdir()
            article = root / "Articles_sample" / "article_1.txt"
            output = root / "sample_duration_groups.json"
            output.write_text("existing", encoding="utf-8")
            with (
                patch("mks05_audioGrouper.audioGrouper.DUMPS_FOLDER", root),
                patch("mks05_audioGrouper.audioGrouper._read_duration_seconds", return_value=60),
                patch("mks05_audioGrouper.audioGrouper._read_group_limits", return_value=(60, 120)),
            ):
                with self.assertRaises(FileNotFoundError):
                    create_duration_groups("sample", output.name)
                article.write_text("  \nbody", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "headline is empty"):
                    create_duration_groups("sample", output.name)
            self.assertEqual(output.read_text(encoding="utf-8"), "existing")

    def test_downstream_stages_use_saved_headlines_without_article_files(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "Audio_sample").mkdir()
            for number in (1, 2):
                (root / "Audio_sample" / f"Audio_{number}.mp3").touch()
            self.write_articles(root, "sample", (1, 2))
            template = root / "welcome.txt"
            template.write_text("Welcome\n<headlines>", encoding="utf-8")
            with (
                patch("mks05_audioGrouper.audioGrouper.DUMPS_FOLDER", root),
                patch("mks06_videographer.GoogleOperator.DUMPS_FOLDER", root),
                patch("mks05_audioGrouper.audioGrouper._read_duration_seconds", return_value=60),
                patch("mks05_audioGrouper.audioGrouper._read_group_limits", return_value=(60, 120)),
                patch("mks07_audioGreeter.audioGreeter.WELCOME_TEMPLATE_PATH", template),
                patch(
                    "mks07_audioGreeter.audioGreeter.text_to_mp3",
                    side_effect=lambda text, output_path: output_path,
                ) as speech,
                patch("mks08_imageGreeter.imageGreeter.BrowserUtility"),
                patch("mks08_imageGreeter.imageGreeter.DuckDuckGoPage") as search_page,
                patch("mks08_imageGreeter.imageGreeter.time.sleep"),
            ):
                groups = create_duration_groups("sample", "sample_duration_groups.json")
                for number in (1, 2):
                    (root / "Articles_sample" / f"article_{number}.txt").unlink()
                self.assertEqual(
                    read_duration_group_record_items(groups.name),
                    [(1, "Headline 1", 60), (2, "Headline 2", 60)],
                )
                generate_greeting_audio(groups.name)
                generate_greeting_images(groups.name)

            speech.assert_called_once_with(
                "Welcome\nHeadline 1\nHeadline 2",
                output_path=root / "AudioGreet_sample" / "Audio_Group1.mp3",
            )
            search_page.return_value.search.assert_called_once_with("Headline 1 Headline 2")

    def test_requires_valid_duration_limits_in_config(self):
        with (
            patch(
                "mks05_audioGrouper.audioGrouper.ConfigUtil.get_app_config",
                return_value={"MinAudioGroupMins": 15},
            ),
            self.assertRaisesRegex(ValueError, "MaxAudioGroupMins"),
        ):
            create_duration_groups("today", "groups.json")

    def test_rejects_non_json_output_filename(self):
        with self.assertRaisesRegex(ValueError, "plain .json filename"):
            create_duration_groups("today", "../groups.json")


if __name__ == "__main__":
    unittest.main()
