import tempfile
import unittest
from pathlib import Path
from unittest.mock import call, patch

from mks06_videographer.BraveOperator import BRAVE_URL, search_images_for_duration_groups


class BraveOperatorTests(unittest.TestCase):
    def test_records_each_record_in_the_timestamped_folder(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            dumps_folder = Path(temporary_directory)
            with (
                patch("mks06_videographer.BraveOperator.DUMPS_FOLDER", dumps_folder),
                patch(
                    "mks06_videographer.BraveOperator._resolve_duration_groups_file",
                    return_value=(dumps_folder / "sample_duration_groups.json", "sample"),
                ),
                patch(
                    "mks06_videographer.BraveOperator.read_duration_group_record_items",
                    return_value=[(1, "First", 600), (2, "Second", 60)],
                ),
                patch("mks06_videographer.BraveOperator.BravePage") as page_factory,
                patch("mks06_videographer.BraveOperator.record_headline") as record,
            ):
                search_images_for_duration_groups("sample_duration_groups.json")

            folder = dumps_folder / "ScreenRecordings_sample"
            self.assertTrue(folder.is_dir())
            self.assertEqual(
                record.call_args_list,
                [
                    call(1, "First", 600, folder, BRAVE_URL, page_factory),
                    call(2, "Second", 60, folder, BRAVE_URL, page_factory),
                ],
            )


if __name__ == "__main__":
    unittest.main()
