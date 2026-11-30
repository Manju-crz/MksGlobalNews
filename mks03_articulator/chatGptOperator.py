from playwright.sync_api import Page

from .chatGptPage import (
    ask_chatGpt,
    click_chatgpt_submit,
    click_send_message_button,
    enter_chatgpt_input,
)


def send_text_and_submit_in_project(page: Page, input_text: str) -> None:
    """Fill the ChatGPT composer with text and submit it."""
    enter_chatgpt_input(page, input_text)
    click_chatgpt_submit(page)


def askGpt_and_Submit_WithoutLogin(page: Page, input_text: str) -> None:
    """Fill the ChatGPT composer with text and submit it."""
    ask_chatGpt(page, input_text)
    click_send_message_button(page)

