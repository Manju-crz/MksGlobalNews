import unittest
from unittest.mock import Mock, call, patch

from mks03_articulator.chatGptOperator import (
    askGpt_and_Submit_WithoutLogin,
    send_text_and_submit_in_project,
)


class ChatGPTOperatorTests(unittest.TestCase):
    def test_enters_text_before_clicking_submit(self):
        page = Mock()
        operation_order = Mock()

        with (
            patch(
                "mks03_articulator.chatGptOperator.enter_chatgpt_input"
            ) as enter_text,
            patch(
                "mks03_articulator.chatGptOperator.click_chatgpt_submit"
            ) as submit,
        ):
            operation_order.attach_mock(enter_text, "enter_text")
            operation_order.attach_mock(submit, "submit")
            send_text_and_submit_in_project(page, "Submit this prompt")

        self.assertEqual(
            operation_order.mock_calls,
            [
                call.enter_text(page, "Submit this prompt"),
                call.submit(page),
            ],
        )

    def test_without_login_method_enters_text_before_clicking_send(self):
        page = Mock()
        operation_order = Mock()

        with (
            patch(
                "mks03_articulator.chatGptOperator.ask_chatGpt"
            ) as enter_text,
            patch(
                "mks03_articulator.chatGptOperator.click_send_message_button"
            ) as submit,
        ):
            operation_order.attach_mock(enter_text, "enter_text")
            operation_order.attach_mock(submit, "submit")
            askGpt_and_Submit_WithoutLogin(page, "Submit this prompt")

        self.assertEqual(
            operation_order.mock_calls,
            [
                call.enter_text(page, "Submit this prompt"),
                call.submit(page),
            ],
        )


if __name__ == "__main__":
    unittest.main()
