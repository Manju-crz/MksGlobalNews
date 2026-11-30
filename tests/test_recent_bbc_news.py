import unittest
from unittest.mock import patch

from mks01_scrapers.recent_bbc_news import extract_recent_bbc_headlines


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
        if "lastupdated" in selector:
            return FakeTextLocator(self.updated)
        if "card-headline" in selector:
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
        if selector != 'div[data-testid="card-text-wrapper"]':
            raise AssertionError(f"Unexpected selector: {selector}")
        return FakeCardsLocator(self.cards)


class RecentBBCNewsTests(unittest.TestCase):
    def test_extracts_only_headlines_within_requested_time_limit(self):
        page = FakePage(
            [
                FakeCard("Within limit", "2 hrs ago"),
                FakeCard("Outside limit", "4 hrs ago"),
                FakeCard("Recent minutes", "30 mins ago"),
            ]
        )

        with patch(
            "mks01_scrapers.recent_bbc_news.ConfigUtil.should_include_minutes_ago",
            return_value=True,
        ):
            headlines = extract_recent_bbc_headlines(page, time_limit_hours=3)

        self.assertEqual(headlines, ["Within limit", "Recent minutes"])


if __name__ == "__main__":
    unittest.main()
