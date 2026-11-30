import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, call, patch

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError, sync_playwright

from mks03_articulator.chatGptPage import CHATGPT_COPY_SELECTOR, CHATGPT_DEFAULT_COPY_SELECTOR
from mks10_youtuber.youtube_metadata import generate_title_and_description


class YouTubeMetadataTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.request_file = Path(temporary.name) / "DescriptionReq.txt"
        self.request_file.write_text("Write the description.", encoding="utf-8")
        request_patch = patch(
            "mks10_youtuber.youtube_metadata.DESCRIPTION_REQUEST_PATH",
            self.request_file,
        )
        request_patch.start()
        self.addCleanup(request_patch.stop)

    def test_submits_both_prompts_and_returns_title_and_clipboard_description(self):
        browser = Mock()
        page = browser.launch_browser.return_value
        title_buttons = Mock()
        description_buttons = Mock()
        title_buttons.count.return_value = 0
        description_buttons.count.return_value = 1
        page.locator.side_effect = {
            CHATGPT_DEFAULT_COPY_SELECTOR: title_buttons,
            CHATGPT_COPY_SELECTOR: description_buttons,
        }.get
        page.evaluate.side_effect = ["previous clipboard", None, "Description\n#news"]
        events = Mock()
        with (
            patch("mks10_youtuber.youtube_metadata.BrowserUtility", return_value=browser),
            patch("mks10_youtuber.youtube_metadata.askGpt_and_Submit_WithoutLogin") as submit,
            patch("mks10_youtuber.youtube_metadata.click_copy_response_default_button", return_value="“Title”") as title,
            patch("mks10_youtuber.youtube_metadata.wait_for_summary_results", return_value=True) as wait,
            patch("mks10_youtuber.youtube_metadata.click_chatgpt_copy_button") as copy,
            patch("mks10_youtuber.youtube_metadata.time.sleep") as sleep,
        ):
            for name, mock in (("submit", submit), ("delay", page.wait_for_timeout),
                               ("find_title", title_buttons.nth.return_value.wait_for),
                               ("title", title), ("wait", wait), ("copy", copy),
                               ("quit", browser.quit_browser), ("sleep", sleep)):
                events.attach_mock(mock, name)
            self.assertEqual(
                generate_title_and_description("Make a title from headlines."),
                ("Title", "Description\n#news"),
            )

        self.assertEqual(submit.call_args_list, [
            call(page, "Make a title from headlines."),
            call(page, "Write the description."),
        ])
        self.assertEqual([entry[0] for entry in events.mock_calls], [
            "delay", "submit", "delay", "find_title", "title", "delay",
            "submit", "wait", "copy", "quit", "sleep"
        ])
        self.assertEqual(page.wait_for_timeout.call_args_list, [call(2000), call(10000), call(2000)])
        sleep.assert_called_once_with(3)
        title.assert_called_once_with(page)
        self.assertGreater(wait.call_args.kwargs["timeout_seconds"], 0)
        self.assertLessEqual(wait.call_args.kwargs["timeout_seconds"], 10)
        title_buttons.nth.assert_called_once_with(0)
        description_buttons.nth.assert_called_once_with(1)
        browser.context.grant_permissions.assert_called_once_with(
            ["clipboard-read", "clipboard-write"], origin="https://chatgpt.com"
        )
        browser.quit_browser.assert_called_once_with()

    def test_invalid_prompts_fail_without_opening_browser(self):
        with patch("mks10_youtuber.youtube_metadata.BrowserUtility") as browser:
            with self.assertRaisesRegex(ValueError, "title_prompt"):
                generate_title_and_description("  ")
            self.request_file.write_text(" ", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Description prompt is empty"):
                generate_title_and_description("Title prompt")
            self.request_file.unlink()
            with self.assertRaises(FileNotFoundError):
                generate_title_and_description("Title prompt")
        browser.assert_not_called()

    def test_description_timeout_does_not_copy_and_closes_browser(self):
        browser = Mock()
        with (
            patch("mks10_youtuber.youtube_metadata.BrowserUtility", return_value=browser),
            patch("mks10_youtuber.youtube_metadata.askGpt_and_Submit_WithoutLogin"),
            patch("mks10_youtuber.youtube_metadata.click_copy_response_default_button", return_value="Title"),
            patch("mks10_youtuber.youtube_metadata.wait_for_summary_results", return_value=False),
            patch("mks10_youtuber.youtube_metadata.click_chatgpt_copy_button") as copy,
            self.assertRaisesRegex(TimeoutError, "description"),
        ):
            generate_title_and_description("Title prompt")
        copy.assert_not_called()
        browser.quit_browser.assert_called_once_with()

    def test_title_response_timeout_stops_before_description_prompt(self):
        browser = Mock()
        page = browser.launch_browser.return_value
        response = page.locator.return_value.nth.return_value
        response.wait_for.side_effect = PlaywrightTimeoutError("response timed out")
        with (
            patch("mks10_youtuber.youtube_metadata.BrowserUtility", return_value=browser),
            patch("mks10_youtuber.youtube_metadata.askGpt_and_Submit_WithoutLogin") as submit,
            patch("mks10_youtuber.youtube_metadata.click_copy_response_default_button") as title,
            patch("mks10_youtuber.youtube_metadata.time.sleep") as sleep,
            self.assertRaisesRegex(PlaywrightTimeoutError, "response timed out"),
        ):
            generate_title_and_description("Title prompt")
        self.assertEqual(submit.call_count, 1)
        title.assert_not_called()
        self.assertEqual(response.wait_for.call_count, 1)
        page.reload.assert_not_called()
        self.assertLessEqual(response.wait_for.call_args.kwargs["timeout"], 10000)
        browser.quit_browser.assert_called_once_with()
        sleep.assert_called_once_with(3)

    def test_failed_copy_restores_previous_clipboard_and_closes_browser(self):
        browser = Mock()
        page = browser.launch_browser.return_value
        page.evaluate.side_effect = ["previous clipboard", None, None]
        with (
            patch("mks10_youtuber.youtube_metadata.BrowserUtility", return_value=browser),
            patch("mks10_youtuber.youtube_metadata.askGpt_and_Submit_WithoutLogin"),
            patch("mks10_youtuber.youtube_metadata.click_copy_response_default_button", return_value="Title"),
            patch("mks10_youtuber.youtube_metadata.wait_for_summary_results", return_value=True),
            patch("mks10_youtuber.youtube_metadata.click_chatgpt_copy_button", side_effect=RuntimeError("copy failed")),
            self.assertRaisesRegex(RuntimeError, "copy failed"),
        ):
            generate_title_and_description("Title prompt")
        page.evaluate.assert_any_call(
            "(text) => navigator.clipboard.writeText(text)", "previous clipboard"
        )
        browser.quit_browser.assert_called_once_with()

    def test_description_clipboard_timeout_restores_previous_value(self):
        browser = Mock()
        page = browser.launch_browser.return_value
        page.evaluate.side_effect = ["previous clipboard", None, None]
        with (
            patch("mks10_youtuber.youtube_metadata.BrowserUtility", return_value=browser),
            patch("mks10_youtuber.youtube_metadata.askGpt_and_Submit_WithoutLogin"),
            patch("mks10_youtuber.youtube_metadata.click_copy_response_default_button", return_value="Title"),
            patch("mks10_youtuber.youtube_metadata.wait_for_summary_results", return_value=True),
            patch("mks10_youtuber.youtube_metadata.click_chatgpt_copy_button"),
            patch("mks10_youtuber.youtube_metadata.wait_for_copied_text", side_effect=TimeoutError("copy timeout")),
            patch("mks10_youtuber.youtube_metadata.time.sleep"),
            self.assertRaisesRegex(TimeoutError, "copy timeout"),
        ):
            generate_title_and_description("Title prompt")
        page.evaluate.assert_any_call(
            "(text) => navigator.clipboard.writeText(text)", "previous clipboard"
        )
        browser.quit_browser.assert_called_once_with()

    def test_real_browser_copies_title_and_description(self):
        with sync_playwright() as playwright:
            chromium = playwright.chromium.launch(headless=True)
            try:
                page = chromium.new_page()
                page.set_content(
                    """<form>
                    <textarea name="prompt"></textarea>
                    <button type="submit" aria-label="Send message">Send</button>
                    </form>
                    <button data-stop-label="Stop generating" aria-disabled="true"></button>
                    <main></main>
                    <script>
                    let clipboard = 'old';
                    Object.defineProperty(navigator, 'clipboard', {
                        value: {
                            readText: async () => clipboard,
                            writeText: async text => { clipboard = text; }
                        }
                    });
                    let count = 0;
                    document.querySelector('form').addEventListener('submit', event => {
                        event.preventDefault();
                        const prompt = document.querySelector('textarea').value;
                        if ((count === 0 && prompt !== 'Title prompt') ||
                            (count === 1 && prompt !== 'Write the description.')) {
                            throw new Error('Unexpected prompt');
                        }
                        count++;
                        document.querySelector('[data-stop-label]').setAttribute('aria-disabled', 'false');
                        setTimeout(() => {
                            const p = document.createElement('p');
                            p.setAttribute('data-d-component', 'text');
                            p.innerHTML = count === 1
                                ? '<span data-d-component="text"><span>“Short</span> <span>title”</span></span>'
                                : '<span data-d-component="text">Long description</span>';
                            document.querySelector('main').appendChild(p);
                            const copy = document.createElement('button');
                            const isTitle = count === 1;
                            copy.setAttribute('aria-label', isTitle ? 'Copy response' : 'Copy');
                            copy.textContent = 'Copy';
                            copy.onclick = () => setTimeout(() => navigator.clipboard.writeText(
                                isTitle ? '“Short title”' : 'Description\\n#news'
                            ), 200);
                            document.querySelector('main').appendChild(copy);
                            document.querySelector('[data-stop-label]').setAttribute('aria-disabled', 'true');
                        }, 100);
                    });
                    </script>"""
                )
                browser = Mock()
                browser.launch_browser.return_value = page
                with patch("mks10_youtuber.youtube_metadata.BrowserUtility", return_value=browser):
                    self.assertEqual(
                        generate_title_and_description("Title prompt"),
                        ("Short title", "Description\n#news"),
                    )
                browser.quit_browser.assert_called_once_with()
            finally:
                chromium.close()


if __name__ == "__main__":
    unittest.main()
