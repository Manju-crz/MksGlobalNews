import unittest
from unittest.mock import patch

from mks01_scrapers.recent_cbc_news import extract_recent_cbc_headlines


class FakeTextLocator:
    def __init__(self, value):
        self.value = value

    def text_content(self, **_kwargs):
        return self.value


class FakeCard:
    def __init__(self, headline, updated):
        self.headline = headline
        self.updated = updated

    def locator(self, selector):
        if selector == "time.timeStamp":
            return FakeTextLocator(self.updated)
        if selector == "h3.headline":
            return FakeTextLocator(self.headline)
        raise AssertionError(f"Unexpected selector: {selector}")


class FakeCardsLocator:
    def __init__(self, cards):
        self.cards = cards

    def all(self):
        return self.cards


class FakePage:
    def __init__(self, cards):
        self.cards = cards

    def locator(self, selector):
        if selector != "div.contentWrapper":
            raise AssertionError(f"Unexpected selector: {selector}")
        return FakeCardsLocator(self.cards)


class RecentCBCNewsTests(unittest.TestCase):
    def test_extracts_headlines_within_requested_time_limit(self):
        page = FakePage(
            [
                FakeCard("Within limit", "2 hours ago"),
                FakeCard("Outside limit", "7 hours ago"),
                FakeCard("Recent minutes", "30 minutes ago"),
            ]
        )

        with patch(
            "mks01_scrapers.recent_cbc_news.ConfigUtil.should_include_minutes_ago",
            return_value=True,
        ):
            headlines = extract_recent_cbc_headlines(page, time_limit_hours=3)

        self.assertEqual(headlines, ["Within limit", "Recent minutes"])


if __name__ == "__main__":
    unittest.main()
