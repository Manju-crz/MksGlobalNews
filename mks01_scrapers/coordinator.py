import json
import os
from dataclasses import dataclass
from typing import Callable

from mks01_scrapers.pages.Page_BBC import BBCPage
from mks01_scrapers.pages.page_APNews import APNewsPage
from mks01_scrapers.pages.Page_CBC import CBCPage
from mks01_scrapers.pages.Page_DW import DWPage
from mks01_scrapers.pages.Page_TheGuardian import TheGuardianPage
from mks01_scrapers.recent_apnews import extract_recent_apnews_headlines
from mks01_scrapers.recent_bbc_news import extract_recent_bbc_headlines
from mks01_scrapers.recent_cbc_news import extract_recent_cbc_headlines
from mks01_scrapers.recent_dw_news import extract_recent_dw_headlines
from mks01_scrapers.recent_guardian_news import (
    extract_recent_guardian_headlines,
)
from util.configUtil import ConfigUtil
from util.playwrightUtil.browser_utility import BrowserUtility

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUMPS_FOLDER = os.path.join(PROJECT_ROOT, "Dumps_MaithiliNews")


@dataclass(frozen=True)
class ScraperHandler:
    prepare_page: Callable
    extract_headlines: Callable


def _prepare_apnews_page(page):
    page_util = APNewsPage(page)
    page_util.wait_for_page_load()
    page_util.scroll_page_after_load()
    page_util.close_notification_bar_if_visible()


def _prepare_bbc_page(page):
    page_util = BBCPage(page)
    page_util.wait_for_page_load()
    page_util.scroll_page_after_load()
    page_util.close_privacy_modal_if_visible()
    page_util.close_survey_popup_if_visible()
    page_util.click_home_link()


def _prepare_cbc_page(page):
    page_util = CBCPage(page)
    page_util.wait_for_page_load()
    page_util.scroll_page_after_load()


def _prepare_dw_page(page):
    page_util = DWPage(page)
    page_util.wait_for_page_load()
    page_util.scroll_page_after_load()
    page_util.close_consent_popup_if_visible()


def _prepare_guardian_page(page):
    page_util = TheGuardianPage(page)
    page_util.wait_for_page_load()
    page_util.scroll_page_after_load()
    page_util.close_privacy_message_if_visible()


SCRAPER_HANDLERS = {
    "bbc": ScraperHandler(
        _prepare_bbc_page,
        extract_recent_bbc_headlines,
    ),
    "apnews": ScraperHandler(
        _prepare_apnews_page,
        extract_recent_apnews_headlines,
    ),
    "cbc": ScraperHandler(
        _prepare_cbc_page,
        extract_recent_cbc_headlines,
    ),
    "dw": ScraperHandler(
        _prepare_dw_page,
        extract_recent_dw_headlines,
    ),
    "theguardian_us": ScraperHandler(
        _prepare_guardian_page,
        extract_recent_guardian_headlines,
    ),
}


def _write_headlines(headlines_file: str, headlines: list[dict[str, str]]) -> str:
    if (
        not headlines_file
        or os.path.basename(headlines_file) != headlines_file
        or headlines_file in (".", "..")
        or not headlines_file.lower().endswith(".json")
    ):
        raise ValueError("headlines_file must be a plain .json filename")

    os.makedirs(DUMPS_FOLDER, exist_ok=True)
    output_path = os.path.join(DUMPS_FOLDER, headlines_file)
    with open(output_path, "w", encoding="utf-8") as output_file:
        json.dump(headlines, output_file, indent=2, ensure_ascii=False)
        output_file.write("\n")
    return output_path


def scrape_all_headlines(
    headlines_file: str,
    browser_utility: BrowserUtility | None = None,
) -> list[dict[str, str]]:
    """Scrape enabled news sources, save source-tagged headlines, and return them."""
    time_limit_hours = ConfigUtil.get_time_limit_hours()
    metadata_timeout_seconds = ConfigUtil.get_metadata_timeout_seconds()
    configured_sources = ConfigUtil.get_scraping_websites()
    headlines = []
    page = None
    owns_browser_utility = browser_utility is None

    try:
        for source_name, source_config in configured_sources.items():
            if not isinstance(source_config, dict):
                print(
                    f"Skipping {source_name}: expected a source settings "
                    "object in Config.json."
                )
                continue
            if source_config.get("enable") is not True:
                print(f"Skipping {source_name}: disabled in Config.json.")
                continue

            handler = SCRAPER_HANDLERS.get(source_name)
            if handler is None:
                print(
                    f"Skipping {source_name}: no scraper handler is "
                    "registered."
                )
                continue

            url = source_config.get("url")
            if not isinstance(url, str) or not url.strip():
                print(
                    f"Skipping {source_name}: missing a valid URL in "
                    "Config.json."
                )
                continue

            try:
                if page is None:
                    if browser_utility is None:
                        browser_utility = BrowserUtility()
                        page = browser_utility.launch_browser(
                            url=url.strip(),
                            headless=False,
                            browser_type="chromium",
                        )
                    else:
                        page = browser_utility.context.new_page()
                        page.set_default_navigation_timeout(60000)
                        page.goto(
                            url.strip(),
                            wait_until="domcontentloaded",
                            timeout=60000,
                        )
                else:
                    page.goto(
                        url.strip(),
                        wait_until="domcontentloaded",
                        timeout=60000,
                    )

                handler.prepare_page(page)
                source_headlines = handler.extract_headlines(
                    page,
                    time_limit_hours=time_limit_hours,
                    metadata_timeout_seconds=metadata_timeout_seconds,
                )
                headlines.extend(
                    {"source": source_name, "headline": headline}
                    for headline in source_headlines
                )
                print(
                    f"Scraped {len(source_headlines)} headlines from "
                    f"{source_name}."
                )
            except Exception as e:
                print(f"{source_name} headline scraping failed: {e}")
                if browser_utility is not None and page is not None:
                    try:
                        browser_utility.capture_failure_screenshot()
                    except Exception as screenshot_error:
                        print(
                            "Error capturing failure screenshot: "
                            f"{screenshot_error}"
                        )
        output_path = _write_headlines(headlines_file, headlines)
    finally:
        if owns_browser_utility and browser_utility is not None:
            browser_utility.quit_browser()

    print(f"Saved {len(headlines)} headlines to {output_path}.")
    return headlines
