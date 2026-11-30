import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import call, patch

from mks06_videographer.GoogleOperator import (
    GOOGLE_URL,
    read_duration_group_record_items,
    read_duration_group_record_headlines,
    search_images_for_duration_groups,
)


class GoogleOperatorTests(unittest.TestCase):
    def test_records_each_headline_in_the_timestamped_folder(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            dumps_folder = Path(temporary_directory)
            timestamp = "sample"
            duration_groups_filename = f"{timestamp}_duration_groups.json"
            groups_path = dumps_folder / duration_groups_filename
            groups_path.write_text(
                json.dumps(
                    {
                        "group1": {"records": ["1 : 00:05"], "headlines": ["  Headline one  "]},
                        "group2": {"records": ["2 : 00:06"], "headlines": ["Headline two"]},
                    }
                ),
                encoding="utf-8",
            )
            with (
                patch(
                    "mks06_videographer.GoogleOperator.DUMPS_FOLDER",
                    dumps_folder,
                ),
                patch(
                    "mks06_videographer.GoogleOperator.record_headline",
                ) as record_headline,
                patch("mks06_videographer.GoogleOperator.GooglePage") as page_factory,
            ):
                self.assertEqual(
                    read_duration_group_record_headlines(
                        duration_groups_filename
                    ),
                    [(1, "Headline one"), (2, "Headline two")],
                )
                self.assertEqual(
                    read_duration_group_record_items(
                        duration_groups_filename
                    ),
                    [
                        (1, "Headline one", 5),
                        (2, "Headline two", 6),
                    ],
                )
                search_images_for_duration_groups(duration_groups_filename)
            videos_folder = dumps_folder / "ScreenRecordings_sample"
            self.assertTrue(videos_folder.is_dir())
            self.assertEqual(
                record_headline.call_args_list,
                [
                    call(1, "Headline one", 5, videos_folder, GOOGLE_URL, page_factory),
                    call(2, "Headline two", 6, videos_folder, GOOGLE_URL, page_factory),
                ],
            )

    def test_rejects_duration_entries_without_a_record_and_duration(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            dumps_folder = Path(temporary_directory)
            (dumps_folder / "sample_duration_groups.json").write_text(
                json.dumps({"group1": {"records": ["1"], "headlines": ["Headline"]}}),
                encoding="utf-8",
            )

            with (
                patch(
                    "mks06_videographer.GoogleOperator.DUMPS_FOLDER",
                    dumps_folder,
                ),
                patch(
                    "mks06_videographer.GoogleOperator.record_headline"
                ) as record_headline,
                self.assertRaisesRegex(ValueError, "Invalid record duration"),
            ):
                search_images_for_duration_groups(
                    "sample_duration_groups.json"
                )

        record_headline.assert_not_called()

    def test_rejects_legacy_or_invalid_headline_lists(self):
        cases = [
            (["1 : 00:05"], "regenerate"),
            ({"records": ["1 : 00:05"]}, "headlines lists"),
            ({"records": ["1 : 00:05"], "headlines": []}, "one headline per record"),
            ({"records": ["1 : 00:05"], "headlines": ["  "]}, "Invalid headline"),
            ({"records": ["1 : 00:05"], "headlines": [1]}, "Invalid headline"),
        ]
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            path = root / "sample_duration_groups.json"
            for group, message in cases:
                with self.subTest(group=group):
                    path.write_text(json.dumps({"group1": group}), encoding="utf-8")
                    with (
                        patch("mks06_videographer.GoogleOperator.DUMPS_FOLDER", root),
                        self.assertRaisesRegex(ValueError, message),
                    ):
                        read_duration_group_record_items(path.name)


if __name__ == "__main__":
    unittest.main()
