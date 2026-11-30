import json
import tempfile
import unittest
from unittest.mock import Mock, patch

from mks01_scrapers.coordinator import ScraperHandler, scrape_all_headlines


class ScraperCoordinatorTests(unittest.TestCase):
    def test_scrapes_enabled_source_and_saves_source_tagged_headlines(self):
        prepare_page = Mock()
        extract_headlines = Mock(return_value=["A headline"])
        handler = ScraperHandler(
            prepare_page,
            extract_headlines,
        )

        with (
            tempfile.TemporaryDirectory() as output_folder,
            patch(
                "mks01_scrapers.coordinator.SCRAPER_HANDLERS",
                {"bbc": handler},
            ),
            patch("mks01_scrapers.coordinator.DUMPS_FOLDER", output_folder),
            patch("mks01_scrapers.coordinator.BrowserUtility") as browser_utility,
            patch(
                "mks01_scrapers.coordinator.ConfigUtil.get_time_limit_hours",
                return_value=4,
            ),
            patch(
                "mks01_scrapers.coordinator.ConfigUtil.get_metadata_timeout_seconds",
                return_value=2,
            ),
            patch(
                "mks01_scrapers.coordinator.ConfigUtil.get_scraping_websites",
                return_value={
                    "bbc": {
                        "url": "https://configured.example/",
                        "enable": True,
                    }
                },
            ),
        ):
            headlines = scrape_all_headlines("headlines.json")

            output_path = f"{output_folder}\\headlines.json"
            with open(output_path, "r", encoding="utf-8") as output_file:
                saved_headlines = json.load(output_file)

        page = browser_utility.return_value.launch_browser.return_value
        prepare_page.assert_called_once_with(page)
        browser_utility.return_value.launch_browser.assert_called_once_with(
            url="https://configured.example/",
            headless=False,
            browser_type="chromium",
        )
        browser_utility.return_value.quit_browser.assert_called_once_with()
        extract_headlines.assert_called_once_with(
            page,
            time_limit_hours=4,
            metadata_timeout_seconds=2,
        )
        expected = [{"source": "bbc", "headline": "A headline"}]
        self.assertEqual(headlines, expected)
        self.assertEqual(saved_headlines, expected)

    def test_skips_sources_disabled_in_config(self):
        handler = ScraperHandler(
            Mock(),
            Mock(),
        )

        with (
            tempfile.TemporaryDirectory() as output_folder,
            patch(
                "mks01_scrapers.coordinator.SCRAPER_HANDLERS",
                {"bbc": handler},
            ),
            patch("mks01_scrapers.coordinator.DUMPS_FOLDER", output_folder),
            patch("mks01_scrapers.coordinator.BrowserUtility") as browser_utility,
            patch(
                "mks01_scrapers.coordinator.ConfigUtil.get_time_limit_hours",
                return_value=4,
            ),
            patch(
                "mks01_scrapers.coordinator.ConfigUtil.get_metadata_timeout_seconds",
                return_value=2,
            ),
            patch(
                "mks01_scrapers.coordinator.ConfigUtil.get_scraping_websites",
                return_value={
                    "bbc": {
                        "url": "https://configured.example/",
                        "enable": False,
                    }
                },
            ),
        ):
            headlines = scrape_all_headlines("headlines.json")

        self.assertEqual(headlines, [])
        browser_utility.assert_not_called()

    def test_captures_screenshot_when_source_scraping_fails(self):
        handler = ScraperHandler(
            Mock(),
            Mock(side_effect=RuntimeError("scraping failed")),
        )

        with (
            tempfile.TemporaryDirectory() as output_folder,
            patch(
                "mks01_scrapers.coordinator.SCRAPER_HANDLERS",
                {"bbc": handler},
            ),
            patch("mks01_scrapers.coordinator.DUMPS_FOLDER", output_folder),
            patch("mks01_scrapers.coordinator.BrowserUtility") as browser_utility,
            patch(
                "mks01_scrapers.coordinator.ConfigUtil.get_time_limit_hours",
                return_value=4,
            ),
            patch(
                "mks01_scrapers.coordinator.ConfigUtil.get_metadata_timeout_seconds",
                return_value=2,
            ),
            patch(
                "mks01_scrapers.coordinator.ConfigUtil.get_scraping_websites",
                return_value={
                    "bbc": {
                        "url": "https://configured.example/",
                        "enable": True,
                    }
                },
            ),
        ):
            headlines = scrape_all_headlines("headlines.json")

        self.assertEqual(headlines, [])
        browser_utility.return_value.capture_failure_screenshot.assert_called_once_with()
        browser_utility.return_value.quit_browser.assert_called_once_with()

    def test_reuses_supplied_browser_page_without_closing_browser(self):
        prepare_page = Mock()
        extract_headlines = Mock(return_value=["A headline"])
        handler = ScraperHandler(prepare_page, extract_headlines)
        browser_utility = Mock()
        page = browser_utility.context.new_page.return_value

        with (
            tempfile.TemporaryDirectory() as output_folder,
            patch(
                "mks01_scrapers.coordinator.SCRAPER_HANDLERS",
                {"bbc": handler, "apnews": handler},
            ),
            patch("mks01_scrapers.coordinator.DUMPS_FOLDER", output_folder),
            patch(
                "mks01_scrapers.coordinator.ConfigUtil.get_time_limit_hours",
                return_value=4,
            ),
            patch(
                "mks01_scrapers.coordinator.ConfigUtil.get_metadata_timeout_seconds",
                return_value=2,
            ),
            patch(
                "mks01_scrapers.coordinator.ConfigUtil.get_scraping_websites",
                return_value={
                    "bbc": {
                        "url": "https://bbc.example/",
                        "enable": True,
                    },
                    "apnews": {
                        "url": "https://apnews.example/",
                        "enable": True,
                    },
                },
            ),
        ):
            headlines = scrape_all_headlines(
                "headlines.json",
                browser_utility=browser_utility,
            )

        browser_utility.context.new_page.assert_called_once_with()
        self.assertEqual(
            [call.args[0] for call in page.goto.call_args_list],
            ["https://bbc.example/", "https://apnews.example/"],
        )
        self.assertEqual(prepare_page.call_count, 2)
        self.assertEqual(extract_headlines.call_count, 2)
        browser_utility.quit_browser.assert_not_called()
        self.assertEqual(len(headlines), 2)


if __name__ == "__main__":
    unittest.main()
