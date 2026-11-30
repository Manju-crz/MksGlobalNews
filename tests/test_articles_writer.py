import json
import os
import tempfile
import unittest
from unittest.mock import Mock, call, patch

from mks03_articulator import articlesWriter
from mks03_articulator.articlesWriter import (
    CHATGPT_URL,
    delete_incomplete_articles,
    retry_incomplete_articles,
    write_articles,
)


class ArticlesWriterTests(unittest.TestCase):
    def test_submits_one_instruction_prompt_per_group(self):
        events = []
        grouped_headlines = {
            "1": {
                "headlines": ["Headline one", "Headline two"],
                "sources": ["BBC", "AP News"],
            },
            "2": {
                "headlines": ["Headline three"],
                "sources": ["CBC"],
            },
        }
        copied_articles = [
            "Copied article for group one.",
            "Copied article for group two.",
        ]

        with tempfile.TemporaryDirectory() as output_folder:
            timestamp = "2026_11_24_11_11"
            input_filename = "grouped.json"
            input_path = os.path.join(output_folder, input_filename)
            articles_folder = os.path.join(
                output_folder,
                f"Articles_{timestamp}",
            )
            with open(input_path, "w", encoding="utf-8") as input_file:
                json.dump(grouped_headlines, input_file)

            browsers = [Mock(), Mock()]
            pages = [Mock(), Mock()]
            for index, (browser, page) in enumerate(zip(browsers, pages)):
                browser.launch_browser.side_effect = lambda index=index, **kwargs: (
                    events.append(("open", index)) or pages[index]
                )
                browser.context.grant_permissions.side_effect = (
                    lambda permissions, origin, index=index: events.append(
                        ("permissions", index)
                    )
                )
                browser.quit_browser.side_effect = (
                    lambda capture_failure, index=index: (
                        events.append(("close", index))
                    )
                )
                page.bring_to_front.side_effect = lambda index=index: (
                    events.append(("focus", index))
                )
                page.evaluate.side_effect = lambda script, index=index: (
                    events.append(("clipboard", index)) or copied_articles[index]
                )

            with (
                patch(
                    "mks03_articulator.articlesWriter.DUMPS_FOLDER",
                    output_folder,
                ),
                patch(
                    "mks03_articulator.articlesWriter.BrowserUtility",
                    side_effect=browsers,
                ),
                patch(
                    "mks03_articulator.articlesWriter.askGpt_and_Submit_WithoutLogin"
                ) as submit_prompt,
                patch(
                    "mks03_articulator.articlesWriter.click_chatgpt_copy_button"
                ) as copy_response,
                patch(
                    "mks03_articulator.articlesWriter.wait_for_summary_results",
                    side_effect=lambda page: events.append(
                        ("wait", pages.index(page))
                    ) or True,
                ),
            ):
                submit_prompt.side_effect = lambda page, prompt: events.append(
                    ("submit", pages.index(page), prompt)
                )
                copy_response.side_effect = lambda page: events.append(
                    ("copy", pages.index(page))
                )
                result = write_articles(timestamp, input_filename)

            self.assertIsNone(result)
            for browser in browsers:
                browser.launch_browser.assert_called_once_with(
                    url=CHATGPT_URL,
                    headless=False,
                    browser_type="chromium",
                )
                browser.context.grant_permissions.assert_called_once_with(
                    ["clipboard-read", "clipboard-write"],
                    origin="https://chatgpt.com",
                )
                browser.quit_browser.assert_called_once_with(
                    capture_failure=True
                )
            instructions_path = os.path.join(
                os.path.dirname(os.path.abspath(articlesWriter.__file__)),
                "ArticleInstructions.txt",
            )
            with open(instructions_path, "r", encoding="utf-8") as file:
                instructions = file.read()
            expected_prompts = [
                instructions
                .replace("<sources>", ", ".join(group["sources"]))
                .replace(
                    "<headlines>",
                    json.dumps(group["headlines"], ensure_ascii=False, indent=2),
                )
                for group in grouped_headlines.values()
            ]
            self.assertEqual(
                submit_prompt.call_args_list,
                [
                    call(pages[index], expected_prompts[index])
                    for index in range(len(pages))
                ],
            )
            self.assertEqual(
                copy_response.call_args_list,
                [call(page) for page in pages],
            )
            for page in pages:
                page.evaluate.assert_called_once_with(
                    "() => navigator.clipboard.readText()"
                )

            self.assertTrue(os.path.isdir(articles_folder))
            for group_id, copied_article in zip(
                grouped_headlines,
                copied_articles,
            ):
                article_path = os.path.join(
                    articles_folder,
                    f"article_{group_id}.txt",
                )
                with open(article_path, "r", encoding="utf-8") as article_file:
                    self.assertEqual(article_file.read(), copied_article)

        self.assertEqual(
            events,
            [
                ("open", 0),
                ("permissions", 0),
                ("focus", 0),
                ("submit", 0, expected_prompts[0]),
                ("wait", 0),
                ("copy", 0),
                ("clipboard", 0),
                ("close", 0),
                ("open", 1),
                ("permissions", 1),
                ("focus", 1),
                ("submit", 1, expected_prompts[1]),
                ("wait", 1),
                ("copy", 1),
                ("clipboard", 1),
                ("close", 1),
            ],
        )

    def test_captures_screenshot_when_article_copy_fails(self):
        events = []
        grouped_headlines = {
            "1": {
                "headlines": ["Headline one"],
                "sources": ["BBC"],
            },
        }

        with tempfile.TemporaryDirectory() as output_folder:
            timestamp = "2026_11_24_11_11"
            input_filename = "grouped.json"
            input_path = os.path.join(output_folder, input_filename)
            with open(input_path, "w", encoding="utf-8") as input_file:
                json.dump(grouped_headlines, input_file)

            browser = Mock()
            page = Mock()
            browser.launch_browser.return_value = page
            browser.capture_failure_screenshot.side_effect = lambda: (
                events.append("screenshot")
            )
            browser.quit_browser.side_effect = lambda capture_failure: (
                events.append(("close", capture_failure))
            )

            with (
                patch(
                    "mks03_articulator.articlesWriter.DUMPS_FOLDER",
                    output_folder,
                ),
                patch(
                    "mks03_articulator.articlesWriter.BrowserUtility",
                    return_value=browser,
                ),
                patch(
                    "mks03_articulator.articlesWriter.askGpt_and_Submit_WithoutLogin"
                ),
                patch(
                    "mks03_articulator.articlesWriter.wait_for_summary_results",
                    return_value=True,
                ),
                patch(
                    "mks03_articulator.articlesWriter.click_chatgpt_copy_button",
                    side_effect=RuntimeError("copy failed"),
                ),
            ):
                with self.assertRaisesRegex(RuntimeError, "copy failed"):
                    write_articles(timestamp, input_filename)

            browser.capture_failure_screenshot.assert_called_once_with()
            browser.quit_browser.assert_called_once_with(capture_failure=False)
            self.assertEqual(events, ["screenshot", ("close", False)])

    def test_retries_only_articles_with_prompt_leak_on_first_line(self):
        with tempfile.TemporaryDirectory() as output_folder:
            timestamp = "2026_11_24_11_11"
            input_filename = "grouped.json"
            input_path = os.path.join(output_folder, input_filename)
            articles_folder = os.path.join(
                output_folder,
                f"Articles_{timestamp}",
            )
            os.makedirs(articles_folder)
            with open(input_path, "w", encoding="utf-8") as input_file:
                json.dump({"1": {}, "2": {}, "3": {}}, input_file)

            article_contents = {
                1: "A valid article.\nMore content.",
                2: (
                    "I found some headlines given below\n"
                    "The response was not an article."
                ),
                3: (
                    "An introductory line.\n"
                    "I found some headlines given below"
                ),
            }
            for group_number, content in article_contents.items():
                with open(
                    os.path.join(
                        articles_folder,
                        f"article_{group_number}.txt",
                    ),
                    "w",
                    encoding="utf-8",
                ) as article_file:
                    article_file.write(content)

            def assert_truncated_before_retry(
                retry_timestamp,
                retry_filename,
                *,
                group_numbers,
            ):
                self.assertEqual(retry_timestamp, timestamp)
                self.assertEqual(retry_filename, input_filename)
                self.assertEqual(group_numbers, [2])
                with open(
                    os.path.join(articles_folder, "article_2.txt"),
                    "r",
                    encoding="utf-8",
                ) as article_file:
                    self.assertEqual(article_file.read(), "")

            with (
                patch(
                    "mks03_articulator.articlesWriter.DUMPS_FOLDER",
                    output_folder,
                ),
                patch(
                    "mks03_articulator.articlesWriter.write_articles",
                    side_effect=assert_truncated_before_retry,
                ) as retry_writer,
            ):
                retry_incomplete_articles(timestamp, input_filename)

            retry_writer.assert_called_once_with(
                timestamp,
                input_filename,
                group_numbers=[2],
            )
            for group_number in (1, 3):
                with open(
                    os.path.join(
                        articles_folder,
                        f"article_{group_number}.txt",
                    ),
                    "r",
                    encoding="utf-8",
                ) as article_file:
                    self.assertEqual(
                        article_file.read(),
                        article_contents[group_number],
                    )

    def test_deletes_only_article_files_with_prompt_leak_on_first_line(self):
        with tempfile.TemporaryDirectory() as output_folder:
            timestamp = "2026_11_24_11_11"
            articles_folder = os.path.join(
                output_folder,
                f"Articles_{timestamp}",
            )
            os.makedirs(articles_folder)

            article_contents = {
                "article_1.txt": "I found some headlines given below\nBad.",
                "article_2.txt": (
                    "A valid article.\n"
                    "I found some headlines given below"
                ),
                "article_notes.txt": (
                    "I found some headlines given below\nNot numbered."
                ),
            }
            for filename, content in article_contents.items():
                with open(
                    os.path.join(articles_folder, filename),
                    "w",
                    encoding="utf-8",
                ) as article_file:
                    article_file.write(content)

            with patch(
                "mks03_articulator.articlesWriter.DUMPS_FOLDER",
                output_folder,
            ):
                delete_incomplete_articles(timestamp)

            self.assertFalse(
                os.path.exists(
                    os.path.join(articles_folder, "article_1.txt")
                )
            )
            for filename, content in article_contents.items():
                if filename == "article_1.txt":
                    continue
                with open(
                    os.path.join(articles_folder, filename),
                    "r",
                    encoding="utf-8",
                ) as article_file:
                    self.assertEqual(article_file.read(), content)


if __name__ == "__main__":
    unittest.main()
