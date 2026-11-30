"""Generate a DuckDuckGo Images screenshot for each duration group."""

import argparse
import re
import time
from pathlib import Path

from mks06_videographer.DuckDuckGoOperator import DUCKDUCKGO_URL
from mks06_videographer.DuckDuckGoPage import (
    DUCKDUCKGO_IMAGES_RESULTS_SELECTOR,
    DuckDuckGoPage,
)
from mks06_videographer.GoogleOperator import (
    _read_group_record_items,
    _resolve_duration_groups_file,
)
from mks06_videographer.ImageRecording import POST_SEARCH_WAIT_SECONDS
from util.playwrightUtil.browser_utility import BrowserUtility


def generate_greeting_images(duration_groups_filename: str) -> list[Path]:
    """Search the headlines in each group and save an images-page screenshot."""
    groups_path, timestamp = _resolve_duration_groups_file(duration_groups_filename)
    groups = _read_group_record_items(groups_path)
    searches: list[tuple[str, str]] = []
    for group_name, records in groups.items():
        match = re.fullmatch(r"group([1-9]\d*)", group_name)
        if match is None:
            raise ValueError(f"Invalid group name: {group_name!r}")
        if not records:
            raise ValueError(f"{group_name} must contain at least one record")
        headlines = [headline for _, headline, _ in records]
        searches.append((match.group(1), " ".join(headlines)))

    image_folder = groups_path.parent / f"ImageGreet_{timestamp}"
    image_folder.mkdir(parents=True, exist_ok=True)
    generated_files: list[Path] = []
    for group_number, search_text in searches:
        output_path = image_folder / f"Image_Group{group_number}.png"
        browser = BrowserUtility()
        try:
            page = browser.launch_browser(
                url=DUCKDUCKGO_URL, headless=False, browser_type="chromium"
            )
            search_page = DuckDuckGoPage(page)
            if not search_page.search(search_text):
                raise RuntimeError(f"DuckDuckGo search failed for group{group_number}")
            time.sleep(POST_SEARCH_WAIT_SECONDS)
            if not search_page.navigate_to_images():
                raise RuntimeError(
                    f"DuckDuckGo Images navigation failed for group{group_number}"
                )
            time.sleep(3)
            page.evaluate(
                """() => {
                    const root = document.scrollingElement;
                    if (!root) throw new Error("Page has no scrolling element");
                    window.scrollTo({
                        top: (root.scrollHeight - root.clientHeight) * 0.25,
                        behavior: "instant"
                    });
                }"""
            )
            page.wait_for_function(
                """selector => Array.from(document.querySelectorAll(selector + " img"))
                    .some(img => {
                        const rect = img.getBoundingClientRect();
                        return rect.bottom > 0 && rect.top < window.innerHeight
                            && rect.right > 0 && rect.left < window.innerWidth
                            && img.complete && img.naturalWidth > 0;
                    })""",
                arg=DUCKDUCKGO_IMAGES_RESULTS_SELECTOR,
                timeout=30_000,
            )
            page.screenshot(path=output_path)
            generated_files.append(output_path)
        finally:
            browser.quit_browser()

    return generated_files


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate group greeting images.")
    parser.add_argument(
        "duration_groups_filename",
        help="Name of the timestamped duration groups JSON file",
    )
    args = parser.parse_args()
    for image_path in generate_greeting_images(args.duration_groups_filename):
        print(f"Generated greeting image: {image_path}")


if __name__ == "__main__":
    main()
