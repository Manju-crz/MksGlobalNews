import unittest
from unittest.mock import Mock
from unittest.mock import patch

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError, sync_playwright

from mks03_articulator.chatGptPage import (
    CHATGPT_INPUT_SELECTOR,
    CHATGPT_SUBMIT_SELECTOR,
    STOP_GENERATING_SELECTOR,
    SHORT_RESPONSE_SELECTOR,
    _scroll_down_halfway,
    ask_chatGpt,
    click_chatgpt_copy_button,
    click_copy_response_default_button,
    click_chatgpt_submit,
    click_send_message_button,
    enter_chatgpt_input,
    get_short_response_text,
    wait_for_summary_results,
)


class ChatGPTInputTests(unittest.TestCase):
    def test_reads_latest_short_response_and_removes_only_matching_quotes(self):
        response = Mock()
        page = Mock()
        page.locator.return_value.last = response
        cases = [
            ("  “News & updates”  ", "News & updates"),
            ('"News & updates"', "News & updates"),
            ("“Unmatched quotation", "“Unmatched quotation"),
            ("A headline's text", "A headline's text"),
        ]
        with patch("mks03_articulator.chatGptPage.wait_for_summary_results", return_value=True):
            for raw, expected in cases:
                with self.subTest(raw=raw):
                    response.inner_text.return_value = raw
                    self.assertEqual(get_short_response_text(page), expected)
        page.locator.assert_called_with(SHORT_RESPONSE_SELECTOR)

    def test_short_response_reports_timeout_or_empty_content(self):
        page = Mock()
        response = page.locator.return_value.last
        with (
            patch("mks03_articulator.chatGptPage.wait_for_summary_results", return_value=False),
            self.assertRaisesRegex(TimeoutError, "response to finish"),
        ):
            get_short_response_text(page)
        response.inner_text.assert_not_called()
        response.inner_text.return_value = "“ ”"
        with (
            patch("mks03_articulator.chatGptPage.wait_for_summary_results", return_value=True),
            self.assertRaisesRegex(ValueError, "empty short response"),
        ):
            get_short_response_text(page)

    def test_short_response_uses_one_shared_timeout(self):
        page = Mock()
        response = page.locator.return_value.last
        response.inner_text.return_value = "Title"
        clock = [0.0]
        response.wait_for.side_effect = lambda **kwargs: clock.__setitem__(0, 3.0)

        def finish_generation(page, timeout_seconds):
            self.assertEqual(timeout_seconds, 7.0)
            clock[0] = 8.0
            return True

        with (
            patch("mks03_articulator.chatGptPage.time.monotonic", side_effect=lambda: clock[0]),
            patch("mks03_articulator.chatGptPage.wait_for_summary_results", side_effect=finish_generation),
        ):
            self.assertEqual(get_short_response_text(page, timeout_seconds=10), "Title")
        response.wait_for.assert_called_once_with(state="visible", timeout=10000)
        response.inner_text.assert_called_once_with(timeout=2000)

    def test_older_disabled_button_does_not_finish_new_response(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                page.set_content(
                    '<button data-stop-label="Stop generating" aria-disabled="true"></button>'
                    '<button data-stop-label="Stop generating" aria-disabled="false"></button>'
                )
                self.assertFalse(wait_for_summary_results(page, timeout_seconds=0.1))
                page.locator(STOP_GENERATING_SELECTOR).last.evaluate(
                    "(button) => button.setAttribute('aria-disabled', 'true')"
                )
                self.assertTrue(wait_for_summary_results(page, timeout_seconds=1))
            finally:
                browser.close()

    def test_short_response_does_not_read_text_after_timeout(self):
        page = Mock()
        response = page.locator.return_value.last
        clock = [0.0]

        def finish_too_late(page, timeout_seconds):
            clock[0] = 11.0
            return True

        with (
            patch("mks03_articulator.chatGptPage.time.monotonic", side_effect=lambda: clock[0]),
            patch("mks03_articulator.chatGptPage.wait_for_summary_results", side_effect=finish_too_late),
            self.assertRaisesRegex(TimeoutError, "response to finish"),
        ):
            get_short_response_text(page, timeout_seconds=10)
        response.inner_text.assert_not_called()

    def test_reads_complete_streamed_nested_words_from_latest_response(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                page.set_content(
                    '<button data-stop-label="Stop generating" aria-disabled="false"></button>'
                    '<p data-d-component="text"><span data-d-component="text">Older response</span></p>'
                    '<p data-d-component="text"><span data-d-component="text" id="response">'
                    '<span data-d-streaming-word>“First</span></span></p>'
                    '<p data-d-component="text"><span>Unrelated text</span></p>'
                    "<script>"
                    "setTimeout(() => {"
                    "document.getElementById('response').innerHTML = "
                    "'<span data-d-streaming-word>“First</span><!--it--> "
                    "<span data-d-streaming-word>headline</span> "
                    "<span data-d-streaming-word>&amp;</span> "
                    "<span data-d-streaming-word>updates”</span>';"
                    "document.querySelector('button').setAttribute('aria-disabled', 'true');"
                    "}, 200);"
                    "</script>"
                )
                self.assertEqual(
                    get_short_response_text(page), "First headline & updates"
                )
            finally:
                browser.close()

    def test_fills_the_static_composer_locator(self):
        input_field = Mock()
        page = Mock()
        page.locator.return_value = input_field

        enter_chatgpt_input(page, "Write a news summary.")

        page.locator.assert_called_once_with(CHATGPT_INPUT_SELECTOR)
        input_field.wait_for.assert_called_once_with(state="visible")
        input_field.fill.assert_called_once_with("Write a news summary.")

    def test_rejects_empty_input(self):
        with self.assertRaises(ValueError):
            enter_chatgpt_input(Mock(), "  ")

    def test_clicks_the_submit_button(self):
        submit_button = Mock()
        page = Mock()
        page.locator.return_value = submit_button

        click_chatgpt_submit(page)

        page.locator.assert_called_once_with(CHATGPT_SUBMIT_SELECTOR)
        submit_button.wait_for.assert_called_once_with(state="visible")
        submit_button.click.assert_called_once_with()

    def test_ask_chatgpt_fills_the_prompt_textarea(self):
        input_field = Mock()
        page = Mock()
        page.locator.return_value = input_field

        ask_chatGpt(page, "Write a news summary.")

        page.locator.assert_called_once_with('//textarea[@name="prompt"]')
        input_field.wait_for.assert_called_once_with(state="visible")
        input_field.fill.assert_called_once_with("Write a news summary.")

    def test_clicks_the_send_message_button(self):
        submit_button = Mock()
        page = Mock()
        page.locator.return_value = submit_button

        click_send_message_button(page)

        page.locator.assert_called_once_with(
            '//button[@type="submit"][@aria-label="Send message"]'
        )
        submit_button.wait_for.assert_called_once_with(state="visible")
        submit_button.click.assert_called_once_with()

    def test_clicks_the_last_chatgpt_copy_button(self):
        copy_button = Mock()
        page = Mock()
        page.locator.return_value.last = copy_button

        click_chatgpt_copy_button(page)

        page.locator.assert_called_once_with('//button[@aria-label="Copy"]')
        copy_button.wait_for.assert_called_once_with(state="visible")
        copy_button.hover.assert_called_once_with(force=True)
        copy_button.click.assert_called_once_with(force=True)

    def test_clicks_the_last_default_copy_response_button(self):
        page = Mock()
        copy_button = page.locator.return_value.last
        page.locator.return_value.count.return_value = 2
        page.evaluate.side_effect = ["Previous clipboard", None, "  Copied response  \r\n#news"]

        events = Mock()
        with patch("builtins.print") as print_result:
            events.attach_mock(print_result, "print")
            events.attach_mock(copy_button.click, "click")
            self.assertEqual(click_copy_response_default_button(page), "Copied response")

        page.locator.assert_called_once_with('//button[@aria-label="Copy response"]')
        print_result.assert_called_once_with("ChatGPT Copy response buttons found: 2")
        self.assertEqual([entry[0] for entry in events.mock_calls], ["print", "click"])
        copy_button.wait_for.assert_called_once_with(state="visible")
        copy_button.scroll_into_view_if_needed.assert_not_called()
        page.mouse.wheel.assert_not_called()
        copy_button.hover.assert_called_once_with(force=True)
        copy_button.click.assert_called_once_with(force=True)
        page.wait_for_function.assert_not_called()

    def test_default_copy_restores_clipboard_if_copy_fails(self):
        page = Mock()
        page.evaluate.side_effect = ["Previous clipboard", None, None]
        page.locator.return_value.last.click.side_effect = RuntimeError("Copy failed")

        with self.assertRaisesRegex(RuntimeError, "Copy failed"):
            click_copy_response_default_button(page)

        page.evaluate.assert_any_call(
            "(text) => navigator.clipboard.writeText(text)", "Previous clipboard"
        )

    def test_default_copy_hovers_before_force_clicking(self):
        page = Mock()
        copy_button = page.locator.return_value.last
        page.evaluate.side_effect = ["Previous clipboard", None, "Copied response"]
        events = Mock()
        events.attach_mock(copy_button.evaluate, "scroll")
        events.attach_mock(copy_button.hover, "hover")
        events.attach_mock(copy_button.click, "click")

        self.assertEqual(click_copy_response_default_button(page), "Copied response")
        self.assertEqual([entry[0] for entry in events.mock_calls],
                         ["scroll", "hover", "click"])
        copy_button.hover.assert_called_once_with(force=True)
        copy_button.click.assert_called_once_with(force=True)

    def test_default_copy_fails_after_one_visibility_timeout(self):
        page = Mock()
        copy_button = page.locator.return_value.last
        copy_button.wait_for.side_effect = PlaywrightTimeoutError("not visible")
        page.evaluate.side_effect = ["Previous clipboard", None, None]

        with self.assertRaisesRegex(PlaywrightTimeoutError, "not visible"):
            click_copy_response_default_button(page)

        copy_button.wait_for.assert_called_once_with(state="visible")
        page.reload.assert_not_called()
        page.wait_for_timeout.assert_not_called()
        copy_button.click.assert_not_called()
        page.evaluate.assert_any_call(
            "(text) => navigator.clipboard.writeText(text)", "Previous clipboard"
        )

    def test_default_copy_rejects_empty_first_line(self):
        page = Mock()
        page.evaluate.side_effect = ["Previous clipboard", None, " \nSecond line", None]

        with self.assertRaisesRegex(ValueError, "empty first line"):
            click_copy_response_default_button(page)
        page.evaluate.assert_any_call(
            "(text) => navigator.clipboard.writeText(text)", "Previous clipboard"
        )

    def test_default_copy_times_out_and_restores_clipboard(self):
        page = Mock()
        clock = [0.0]

        def evaluate(expression, *args):
            if expression == "() => navigator.clipboard.readText()":
                return "Previous clipboard" if clock[0] == 0 and not page.locator.called else " "
            return None

        page.evaluate.side_effect = evaluate
        page.wait_for_timeout.side_effect = lambda ms: clock.__setitem__(0, clock[0] + ms / 1000)
        with (
            patch("mks03_articulator.chatGptPage.time.monotonic", side_effect=lambda: clock[0]),
            self.assertRaisesRegex(TimeoutError, "copy response text"),
        ):
            click_copy_response_default_button(page)
        self.assertAlmostEqual(clock[0], 5.0)
        page.evaluate.assert_any_call(
            "(text) => navigator.clipboard.writeText(text)", "Previous clipboard"
        )

    def test_default_copy_reads_response_from_clipboard_in_browser(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                page.set_content(
                    '<button aria-label="Copy response" id="older">Old copy</button>'
                    '<button aria-label="Copy response">Copy</button>'
                    '<script>'
                    "let clipboard = 'previous';"
                    "Object.defineProperty(navigator, 'clipboard', {value: {"
                    "readText: async () => clipboard,"
                    "writeText: async text => { clipboard = text; }"
                    "}});"
                    "document.getElementById('older').onclick = () => "
                    "navigator.clipboard.writeText('Old response');"
                    "document.querySelectorAll('button')[1].onclick = () => setTimeout(() => "
                    "navigator.clipboard.writeText('Copied response\\n#news'), 200);"
                    '</script>'
                )
                self.assertEqual(
                    click_copy_response_default_button(page), "Copied response"
                )
            finally:
                browser.close()

    def test_scrolls_half_the_available_distance_only_when_scrollable(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={"width": 800, "height": 600})
                page.set_content(
                    '<main id="conversation" style="height:500px;overflow-y:auto">'
                    '<div style="height:3000px">'
                    '<button aria-label="Copy response">Copy</button>'
                    '</div></main>'
                )
                button = page.locator('[aria-label="Copy response"]')
                container = page.locator("#conversation")
                _scroll_down_halfway(button)
                self.assertEqual(container.evaluate("el => el.scrollTop"), 1250)
                _scroll_down_halfway(button)
                self.assertEqual(container.evaluate("el => el.scrollTop"), 2500)

                page.set_content('<button aria-label="Copy response">Copy</button>')
                _scroll_down_halfway(page.locator('[aria-label="Copy response"]'))
                self.assertEqual(page.evaluate("() => window.scrollY"), 0)

                page.set_content(
                    '<div style="height:3000px">'
                    '<button aria-label="Copy response">Copy</button></div>'
                )
                _scroll_down_halfway(page.locator('[aria-label="Copy response"]'))
                self.assertEqual(page.evaluate("() => window.scrollY"), page.evaluate(
                    "() => (document.scrollingElement.scrollHeight - "
                    "document.scrollingElement.clientHeight) / 2"
                ))
            finally:
                browser.close()

    def test_waits_until_stop_generating_button_is_disabled(self):
        page = Mock()
        stop_generating_button = page.locator.return_value
        stop_generating_button.evaluate_all.return_value = True

        self.assertTrue(wait_for_summary_results(page))

        page.locator.assert_called_once_with(STOP_GENERATING_SELECTOR)
        stop_generating_button.evaluate_all.assert_called_once_with(
            "(buttons) => buttons.length > 0 && "
            "buttons[buttons.length - 1].getAttribute('aria-disabled') === 'true'"
        )

    def test_waits_one_second_before_rechecking(self):
        page = Mock()
        stop_generating_button = page.locator.return_value
        stop_generating_button.evaluate_all.side_effect = [False, True]

        with patch("mks03_articulator.chatGptPage.time.sleep") as sleep:
            self.assertTrue(wait_for_summary_results(page))

        sleep.assert_called_once_with(1)
        self.assertEqual(stop_generating_button.evaluate_all.call_count, 2)

    def test_returns_false_after_59_seconds_without_disabled_button(self):
        page = Mock()
        stop_generating_button = page.locator.return_value
        stop_generating_button.evaluate_all.return_value = False
        elapsed_seconds = [0.0]

        def advance_clock(seconds):
            elapsed_seconds[0] += seconds

        with (
            patch(
                "mks03_articulator.chatGptPage.time.monotonic",
                side_effect=lambda: elapsed_seconds[0],
            ),
            patch(
                "mks03_articulator.chatGptPage.time.sleep",
                side_effect=advance_clock,
            ) as sleep,
        ):
            self.assertFalse(wait_for_summary_results(page))

        self.assertEqual(stop_generating_button.evaluate_all.call_count, 60)
        self.assertEqual(sleep.call_count, 59)


if __name__ == "__main__":
    unittest.main()
