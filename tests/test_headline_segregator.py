import json
import os
import tempfile
import unittest
from unittest.mock import patch

from mks02_segregator import segregate_headlines


class HeadlineSegregatorTests(unittest.TestCase):
    def test_groups_connected_headlines_and_keeps_unmatched_singletons(self):
        headline_records = [
            {"source": "BBC", "headline": "First headline"},
            {"source": "AP News", "headline": "Second headline"},
            {"source": "CBC", "headline": "Third headline"},
            {"source": "DW", "headline": "Unmatched headline"},
        ]
        similarity_pairs = [
            (0, 1, 80.0),
            (1, 2, 88.0),
            (0, 2, 79.9),
            (2, 3, 10.0),
        ]

        with tempfile.TemporaryDirectory() as output_folder:
            input_path = os.path.join(output_folder, "headlines.json")
            with open(input_path, "w", encoding="utf-8") as input_file:
                json.dump(headline_records, input_file)

            with (
                patch(
                    "mks02_segregator.headline_segregator.DUMPS_FOLDER",
                    output_folder,
                ),
                patch(
                    "mks02_segregator.headline_segregator.compare_texts_batch",
                    return_value=similarity_pairs,
                ) as compare_texts,
                patch(
                    "mks02_segregator.headline_segregator.ConfigUtil."
                    "get_minimum_headline_similarity_percent",
                    return_value=80,
                ),
            ):
                groups = segregate_headlines(
                    "headlines.json",
                    "segregated_headlines.json",
                )

            with open(
                os.path.join(output_folder, "segregated_headlines.json"),
                "r",
                encoding="utf-8",
            ) as output_file:
                saved_groups = json.load(output_file)

        compare_texts.assert_called_once_with(
            [record["headline"] for record in headline_records]
        )
        expected = {
            "1": {
                "headlines": [
                    "First headline",
                    "Second headline",
                    "Third headline",
                ],
                "sources": ["BBC", "AP News", "CBC"],
            },
            "2": {
                "headlines": ["Unmatched headline"],
                "sources": ["DW"],
            },
        }
        self.assertEqual(groups, expected)
        self.assertEqual(saved_groups, expected)

    def test_single_headline_is_written_as_a_singleton_group(self):
        with tempfile.TemporaryDirectory() as output_folder:
            input_path = os.path.join(output_folder, "headlines.json")
            with open(input_path, "w", encoding="utf-8") as input_file:
                json.dump(
                    [{"source": "BBC", "headline": "Only headline"}],
                    input_file,
                )

            with (
                patch(
                    "mks02_segregator.headline_segregator.DUMPS_FOLDER",
                    output_folder,
                ),
                patch(
                    "mks02_segregator.headline_segregator.compare_texts_batch"
                ) as compare_texts,
                patch(
                    "mks02_segregator.headline_segregator.ConfigUtil."
                    "get_minimum_headline_similarity_percent",
                    return_value=80,
                ),
            ):
                groups = segregate_headlines(
                    "headlines.json",
                    "segregated_headlines.json",
                )

        compare_texts.assert_not_called()
        self.assertEqual(
            groups,
            {
                "1": {
                    "headlines": ["Only headline"],
                    "sources": ["BBC"],
                }
            },
        )

    def test_uses_similarity_threshold_from_config(self):
        headline_records = [
            {"source": "BBC", "headline": "First headline"},
            {"source": "AP News", "headline": "Similar headline"},
        ]

        with tempfile.TemporaryDirectory() as output_folder:
            input_path = os.path.join(output_folder, "headlines.json")
            with open(input_path, "w", encoding="utf-8") as input_file:
                json.dump(headline_records, input_file)

            with (
                patch(
                    "mks02_segregator.headline_segregator.DUMPS_FOLDER",
                    output_folder,
                ),
                patch(
                    "mks02_segregator.headline_segregator.compare_texts_batch",
                    return_value=[(0, 1, 75.0)],
                ),
                patch(
                    "mks02_segregator.headline_segregator.ConfigUtil."
                    "get_minimum_headline_similarity_percent",
                    return_value=75.0,
                ),
            ):
                groups = segregate_headlines(
                    "headlines.json",
                    "segregated_headlines.json",
                )

        self.assertEqual(
            groups,
            {
                "1": {
                    "headlines": ["First headline", "Similar headline"],
                    "sources": ["BBC", "AP News"],
                }
            },
        )


if __name__ == "__main__":
    unittest.main()
