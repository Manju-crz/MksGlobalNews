import tempfile
import unittest
from pathlib import Path
from unittest.mock import call, patch

from mks04_vocaler.vocalGenerator import generate_audio_for_articles


class VocalGeneratorTests(unittest.TestCase):
    def test_generates_numbered_audio_with_headlines_and_datelines_removed(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            dumps_folder = Path(temporary_directory)
            timestamp = "2026_11_24_11_11"
            articles_folder = dumps_folder / f"Articles_{timestamp}"
            articles_folder.mkdir()
            (articles_folder / "article_10.txt").write_text(
                "Headline ten\n\nDate: November 24, 2026\n\nArticle ten.",
                encoding="utf-8",
            )
            (articles_folder / "article_2.txt").write_text(
                "Headline two\n\nBenghazi, Libya | November 25, 2026\n\n"
                "Article two.",
                encoding="utf-8",
            )
            (articles_folder / "article_notes.txt").write_text(
                "Not a numbered article.",
                encoding="utf-8",
            )

            def return_output_path(text, *, output_path):
                self.assertIsInstance(text, str)
                return Path(output_path)

            with (
                patch(
                    "mks04_vocaler.vocalGenerator.DUMPS_FOLDER",
                    dumps_folder,
                ),
                patch(
                    "mks04_vocaler.vocalGenerator.text_to_mp3",
                    side_effect=return_output_path,
                ) as synthesize,
            ):
                generated_files = generate_audio_for_articles(timestamp)

            audio_folder = dumps_folder / f"Audio_{timestamp}"
            self.assertEqual(
                synthesize.call_args_list,
                [
                    call(
                        "Article two.",
                        output_path=audio_folder / "Audio_2.mp3",
                    ),
                    call(
                        "Article ten.",
                        output_path=audio_folder / "Audio_10.mp3",
                    ),
                ],
            )
            self.assertEqual(
                generated_files,
                [
                    audio_folder / "Audio_2.mp3",
                    audio_folder / "Audio_10.mp3",
                ],
            )

    def test_keeps_second_line_when_it_is_content_with_a_date(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            dumps_folder = Path(temporary_directory)
            timestamp = "today"
            articles_folder = dumps_folder / f"Articles_{timestamp}"
            articles_folder.mkdir()
            (articles_folder / "article_1.txt").write_text(
                "Headline\n\nThe event was announced on November 23, 2026.\n"
                "More article text.",
                encoding="utf-8",
            )

            with (
                patch(
                    "mks04_vocaler.vocalGenerator.DUMPS_FOLDER",
                    dumps_folder,
                ),
                patch(
                    "mks04_vocaler.vocalGenerator.text_to_mp3",
                    return_value=dumps_folder / "audio.mp3",
                ) as synthesize,
            ):
                generate_audio_for_articles(timestamp)

            synthesize.assert_called_once_with(
                "The event was announced on November 23, 2026.\n"
                "More article text.",
                output_path=dumps_folder
                / f"Audio_{timestamp}"
                / "Audio_1.mp3",
            )


if __name__ == "__main__":
    unittest.main()
