import unittest
from unittest.mock import patch

from mks01_scrapers.recent_guardian_news import extract_recent_guardian_headlines


class FakeTextLocator:
    def __init__(self, value):
        self.value = value

    def text_content(self, **_kwargs):
        return self.value


class FakeParentLocator:
    def __init__(self, card):
        self.first = card

    def count(self):
        return 1


class FakeCard:
    def __init__(self, headline, updated):
        self.headline = headline
        self.updated = updated

    def locator(self, selector):
        if selector == "footer time":
            return FakeTextLocator(self.updated)
        if selector == "h3.card-headline span.headline-text":
            return FakeTextLocator(self.headline)
        raise AssertionError(f"Unexpected selector: {selector}")


class FakeHeadlineLocator(FakeTextLocator):
    def __init__(self, card):
        super().__init__(card.headline)
        self.card = card

    def locator(self, selector):
        if selector != "xpath=ancestor::div[.//footer//time][1]":
            raise AssertionError(f"Unexpected selector: {selector}")
        return FakeParentLocator(self.card)


class FakeHeadlinesLocator:
    def __init__(self, cards):
        self.cards = cards

    def all(self):
        return [FakeHeadlineLocator(card) for card in self.cards]


class FakePage:
    def __init__(self, cards):
        self.cards = cards

    def locator(self, selector):
        if selector != "h3.card-headline":
            raise AssertionError(f"Unexpected selector: {selector}")
        return FakeHeadlinesLocator(self.cards)


class RecentGuardianNewsTests(unittest.TestCase):
    def test_extracts_recent_headlines_with_guardian_time_formats(self):
        page = FakePage(
            [
                FakeCard("Recent minutes", "15m ago"),
                FakeCard("Within limit", "2h ago"),
                FakeCard("Outside limit", "7h ago"),
            ]
        )

        with patch(
            "mks01_scrapers.recent_guardian_news.ConfigUtil.should_include_minutes_ago",
            return_value=True,
        ):
            headlines = extract_recent_guardian_headlines(
                page,
                time_limit_hours=3,
            )

        self.assertEqual(headlines, ["Recent minutes", "Within limit"])


if __name__ == "__main__":
    unittest.main()
