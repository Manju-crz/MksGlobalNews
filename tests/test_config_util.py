import unittest
from unittest.mock import patch

from util.configUtil import ConfigUtil


class ConfigUtilTests(unittest.TestCase):
    def test_reads_max_recording_minutes_from_app_config(self):
        with patch(
            "util.configUtil.configUtil.ConfigUtil.get_app_config",
            return_value={"MaxRecordingMinutes": 2.5},
        ):
            self.assertEqual(ConfigUtil.get_max_recording_minutes(), 2.5)

    def test_requires_a_positive_finite_max_recording_duration(self):
        for value in (None, True, 0, -1, "8", float("inf"), float("nan"), 10**400, 1e308):
            with self.subTest(value=value):
                config = {} if value is None else {"MaxRecordingMinutes": value}
                with (
                    patch(
                        "util.configUtil.configUtil.ConfigUtil.get_app_config",
                        return_value=config,
                    ),
                    self.assertRaisesRegex(ValueError, "MaxRecordingMinutes"),
                ):
                    ConfigUtil.get_max_recording_minutes()

    def test_reads_the_image_preview_wait_from_app_config(self):
        with patch(
            "util.configUtil.configUtil.ConfigUtil.get_app_config",
            return_value={"ImagePreviewWaitSeconds": 2.5},
        ):
            self.assertEqual(
                ConfigUtil.get_image_preview_wait_seconds(),
                2.5,
            )

    def test_requires_an_image_preview_wait_setting(self):
        with patch(
            "util.configUtil.configUtil.ConfigUtil.get_app_config",
            return_value={},
        ):
            with self.assertRaisesRegex(
                ValueError,
                "ImagePreviewWaitSeconds",
            ):
                ConfigUtil.get_image_preview_wait_seconds()

    def test_rejects_invalid_image_preview_wait_values(self):
        for value in (True, -1, "3", float("inf")):
            with self.subTest(value=value):
                with (
                    patch(
                        "util.configUtil.configUtil.ConfigUtil.get_app_config",
                        return_value={"ImagePreviewWaitSeconds": value},
                    ),
                    self.assertRaisesRegex(
                        ValueError,
                        "ImagePreviewWaitSeconds",
                    ),
                ):
                    ConfigUtil.get_image_preview_wait_seconds()


if __name__ == "__main__":
    unittest.main()
