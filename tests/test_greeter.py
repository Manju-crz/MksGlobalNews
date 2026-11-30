import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import call, patch

from mks07_audioGreeter.audioGreeter import generate_greeting_audio


class GreeterTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.root = Path(self.temporary_directory.name)
        self.groups_filename = "sample_duration_groups.json"
        self.groups_file = self.root / self.groups_filename
        self.template = self.root / "Welcome_Text.txt"
        self.template.write_text("Welcome!\n<headlines>\nEnd.", encoding="utf-8")
        self.patches = [
            patch("mks06_videographer.GoogleOperator.DUMPS_FOLDER", self.root),
            patch("mks07_audioGreeter.audioGreeter.WELCOME_TEMPLATE_PATH", self.template),
        ]
        for active_patch in self.patches:
            active_patch.start()
            self.addCleanup(active_patch.stop)

    def write_groups(self, groups):
        self.groups_file.write_text(json.dumps(groups), encoding="utf-8")

    def test_generates_one_audio_per_group_with_headlines_in_record_order(self):
        self.write_groups({
            "group1": {
                "records": ["2 : 01:23", "1 : 00:45"],
                "headlines": ["Second headline", "First headline"],
            },
            "group2": {"records": ["3 : 01:00"], "headlines": ["Third headline"]},
        })
        output_folder = self.root / "AudioGreet_sample"
        with patch(
            "mks07_audioGreeter.audioGreeter.text_to_mp3",
            side_effect=lambda text, output_path: output_path,
        ) as synthesize:
            paths = generate_greeting_audio(self.groups_filename)

        self.assertEqual(
            synthesize.call_args_list,
            [
                call(
                    "Welcome!\nSecond headline\nFirst headline\nEnd.",
                    output_path=output_folder / "Audio_Group1.mp3",
                ),
                call(
                    "Welcome!\nThird headline\nEnd.",
                    output_path=output_folder / "Audio_Group2.mp3",
                ),
            ],
        )
        self.assertEqual(
            paths,
            [output_folder / "Audio_Group1.mp3", output_folder / "Audio_Group2.mp3"],
        )
        self.assertTrue(output_folder.is_dir())

    def test_rejects_bad_groups_or_template_before_synthesis(self):
        cases = [
            ({"group1": {"records": ["invalid"], "headlines": ["Headline"]}}, "Invalid record duration"),
            ({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]},
              "group2": {"records": [], "headlines": []}}, "group2"),
            ({"../outside": {"records": ["1 : 01:00"], "headlines": ["One"]}}, "group"),
            ({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]},
              "group2": {"records": ["1 : 02:00"], "headlines": ["One"]}}, "Record 1"),
        ]
        for groups, message in cases:
            with self.subTest(groups=groups):
                self.write_groups(groups)
                with (
                    patch("mks07_audioGreeter.audioGreeter.text_to_mp3") as synthesize,
                    self.assertRaisesRegex(ValueError, message),
                ):
                    generate_greeting_audio(self.groups_filename)
                synthesize.assert_not_called()

        self.write_groups({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]}})
        self.template.write_text("No placeholder", encoding="utf-8")
        with (
            patch("mks07_audioGreeter.audioGreeter.text_to_mp3") as synthesize,
            self.assertRaisesRegex(ValueError, "<headlines>"),
        ):
            generate_greeting_audio(self.groups_filename)
        synthesize.assert_not_called()

    def test_missing_headline_is_reported_before_any_synthesis(self):
        self.write_groups({
            "group1": {"records": ["1 : 01:00"], "headlines": ["One"]},
            "group2": {"records": ["3 : 01:00"], "headlines": []},
        })
        with (
            patch("mks07_audioGreeter.audioGreeter.text_to_mp3") as synthesize,
            self.assertRaisesRegex(ValueError, "one headline per record"),
        ):
            generate_greeting_audio(self.groups_filename)
        synthesize.assert_not_called()

    def test_reports_speech_utility_failure(self):
        self.write_groups({"group1": {"records": ["1 : 01:00"], "headlines": ["One"]}})
        with (
            patch(
                "mks07_audioGreeter.audioGreeter.text_to_mp3",
                side_effect=RuntimeError("speech generation failed"),
            ),
            self.assertRaisesRegex(RuntimeError, "speech generation failed"),
        ):
            generate_greeting_audio(self.groups_filename)


if __name__ == "__main__":
    unittest.main()
