import json
import os

from playwright.sync_api import Page

from .chatGptOperator import askGpt_and_Submit_WithoutLogin
from .chatGptPage import click_chatgpt_copy_button, wait_for_summary_results
from util.playwrightUtil.browser_utility import BrowserUtility

CHATGPT_URL = "https://chatgpt.com/"
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUMPS_FOLDER = os.path.join(PROJECT_ROOT, "Dumps_MaithiliNews")


def _resolve_dump_path(filename: str) -> str:
    if (
        not filename
        or os.path.basename(filename) != filename
        or filename in (".", "..")
        or not filename.lower().endswith(".json")
    ):
        raise ValueError("Filename must be a plain .json filename")
    return os.path.join(DUMPS_FOLDER, filename)


def _resolve_articles_folder(timestamp: str) -> str:
    if (
        not timestamp
        or os.path.basename(timestamp) != timestamp
        or timestamp in (".", "..")
    ):
        raise ValueError("timestamp must be a plain folder name")
    return os.path.join(DUMPS_FOLDER, f"Articles_{timestamp}")


def write_articles(
    timestamp: str,
    segregated_headlines_file: str,
    group_numbers: list[int] | None = None,
) -> None:
    """Submit prompts for all groups or selected group numbers."""
    input_path = _resolve_dump_path(segregated_headlines_file)
    output_folder = _resolve_articles_folder(timestamp)

    with open(input_path, "r", encoding="utf-8") as input_file:
        grouped_headlines = json.load(input_file)
    if not isinstance(grouped_headlines, dict):
        raise ValueError("Expected a JSON object of grouped headlines")

    instructions_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "ArticleInstructions.txt",
    )
    with open(instructions_path, "r", encoding="utf-8") as instructions_file:
        article_instructions = instructions_file.read()

    os.makedirs(output_folder, exist_ok=True)
    selected_group_numbers = (
        range(1, len(grouped_headlines) + 1)
        if group_numbers is None
        else group_numbers
    )
    for group_number in selected_group_numbers:
        group_id = str(group_number)
        group = grouped_headlines.get(group_id)
        if not isinstance(group, dict):
            raise ValueError(
                f"Expected headline group {group_id} in {input_path}"
            )

        sources = group.get("sources")
        headlines = group.get("headlines")
        if (
            not isinstance(sources, list)
            or not all(isinstance(source, str) for source in sources)
        ):
            raise ValueError(
                f"Invalid sources list for headline group {group_id}"
            )
        if (
            not isinstance(headlines, list)
            or not all(isinstance(headline, str) for headline in headlines)
        ):
            raise ValueError(
                f"Invalid headlines list for headline group {group_id}"
            )

        prompt_message = (
            article_instructions
            .replace("<sources>", ", ".join(sources))
            .replace(
                "<headlines>",
                json.dumps(headlines, ensure_ascii=False, indent=2),
            )
        )

        browser = BrowserUtility()
        failure_screenshot_attempted = False
        try:
            page: Page = browser.launch_browser(
                url=CHATGPT_URL,
                headless=False,
                browser_type="chromium",
            )
            browser.context.grant_permissions(
                ["clipboard-read", "clipboard-write"],
                origin="https://chatgpt.com",
            )
            page.bring_to_front()
            askGpt_and_Submit_WithoutLogin(page, prompt_message)
            page.wait_for_timeout(20000)  # Wait for the summary to be generated

            if wait_for_summary_results(page):
                click_chatgpt_copy_button(page)
            else:
                raise TimeoutError(
                    f"Timeout waiting for summary results for group {group_id}"
                )
            copied_article = page.evaluate(
                "() => navigator.clipboard.readText()"
            )
            if not isinstance(copied_article, str) or not copied_article.strip():
                raise ValueError(
                    f"ChatGPT copied an empty article for group {group_id}"
                )
            article_path = os.path.join(
                output_folder,
                f"article_{group_id}.txt",
            )
            with open(article_path, "w", encoding="utf-8") as article_file:
                article_file.write(copied_article)
        except Exception:
            try:
                browser.capture_failure_screenshot()
            except Exception as screenshot_error:
                print(
                    "Error capturing failure screenshot: "
                    f"{screenshot_error}"
                )
            failure_screenshot_attempted = True
            raise
        finally:
            browser.quit_browser(
                capture_failure=not failure_screenshot_attempted
            )


def retry_incomplete_articles(
    timestamp: str,
    segregated_headlines_file: str,
) -> None:
    """Retry article groups whose saved response starts with the prompt leak."""
    input_path = _resolve_dump_path(segregated_headlines_file)
    output_folder = _resolve_articles_folder(timestamp)

    with open(input_path, "r", encoding="utf-8") as input_file:
        grouped_headlines = json.load(input_file)
    if not isinstance(grouped_headlines, dict):
        raise ValueError("Expected a JSON object of grouped headlines")

    for group_number in range(1, len(grouped_headlines) + 1):
        article_path = os.path.join(
            output_folder,
            f"article_{group_number}.txt",
        )
        if not os.path.isfile(article_path):
            continue

        with open(article_path, "r", encoding="utf-8") as article_file:
            first_line = article_file.readline()
        if "I found some headlines given below" not in first_line:
            continue

        with open(article_path, "w", encoding="utf-8"):
            pass
        write_articles(
            timestamp,
            segregated_headlines_file,
            group_numbers=[group_number],
        )


def delete_incomplete_articles(timestamp: str) -> None:
    """Delete article files whose first line still contains the prompt leak."""
    output_folder = _resolve_articles_folder(timestamp)
    if not os.path.isdir(output_folder):
        return

    for filename in os.listdir(output_folder):
        if not filename.startswith("article_") or not filename.endswith(".txt"):
            continue
        group_number = filename[len("article_") : -len(".txt")]
        if not group_number.isascii() or not group_number.isdigit():
            continue

        article_path = os.path.join(output_folder, filename)
        if not os.path.isfile(article_path):
            continue
        with open(article_path, "r", encoding="utf-8") as article_file:
            first_line = article_file.readline()
        if "I found some headlines given below" in first_line:
            os.remove(article_path)


