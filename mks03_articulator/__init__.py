"""Helpers for entering prompts into the ChatGPT interface."""

from .chatGptOperator import (
    askGpt_and_Submit_WithoutLogin,
    send_text_and_submit_in_project,
)
from .chatGptPage import click_chatgpt_submit, enter_chatgpt_input

__all__ = [
    "askGpt_and_Submit_WithoutLogin",
    "click_chatgpt_submit",
    "enter_chatgpt_input",
    "send_text_and_submit_in_project",
]
