import unittest
from unittest.mock import patch

from util.llmUtil.similarityCheckerUtil import compare_texts_batch


class SimilarityCheckerUtilTests(unittest.TestCase):
    def test_batch_comparison_encodes_once_and_returns_pairwise_percentages(self):
        with (
            patch(
                "util.llmUtil.similarityCheckerUtil._load_model"
            ) as load_model,
            patch(
                "util.llmUtil.similarityCheckerUtil.util.cos_sim",
                return_value=[[1.0, 0.82], [0.82, 1.0]],
            ) as cosine_similarity,
        ):
            load_model.return_value.encode.return_value = object()
            similarities = compare_texts_batch(["First", "Second"])

        load_model.return_value.encode.assert_called_once_with(
            ["First", "Second"],
            convert_to_tensor=True,
            show_progress_bar=True,
        )
        cosine_similarity.assert_called_once()
        self.assertEqual(similarities, [(0, 1, 82.0)])


if __name__ == "__main__":
    unittest.main()
