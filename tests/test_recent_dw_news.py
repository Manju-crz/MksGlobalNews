import unittest
from unittest.mock import patch

from mks01_scrapers.recent_dw_news import extract_recent_dw_headlines


class FakeTextLocator:
    def __init__(self, value):
        self.value = value

    def text_content(self, **_kwargs):
        return self.value


class FakeCard:
    def __init__(self, headline, updated, card_type):
        self.headline = headline
        self.updated = updated
        self.card_type = card_type

    def locator(self, selector):
        if selector == "span.date-time time" and self.card_type == "teaser":
            return FakeTextLocator(self.updated)
        if selector == "span.timestamp time" and self.card_type == "news":
            return FakeTextLocator(self.updated)
        if selector == "h4.title a" and self.card_type == "teaser":
            return FakeTextLocator(self.headline)
        if selector == "h3 a" and self.card_type == "news":
            return FakeTextLocator(self.headline)
        raise ValueError(f"Unexpected selector for {self.card_type}: {selector}")


class FakeCardsLocator:
    def __init__(self, cards):
        self.cards = cards

    def all(self):
        return self.cards


class FakePage:
    def __init__(self, teaser_cards, news_item_cards):
        self.teaser_cards = teaser_cards
        self.news_item_cards = news_item_cards

    def locator(self, selector):
        if selector == 'div.teaser-wrap[data-tracking-list-item="true"]':
            return FakeCardsLocator(self.teaser_cards)
        if selector == 'div.news-item[data-tracking-list-item="true"]':
            return FakeCardsLocator(self.news_item_cards)
        raise AssertionError(f"Unexpected selector: {selector}")


class RecentDWNewsTests(unittest.TestCase):
    def test_extracts_recent_headlines_from_both_card_types(self):
        page = FakePage(
            [FakeCard("Teaser headline", "45 minutes ago", "teaser")],
            [
                FakeCard("News item headline", "2 hours ago", "news"),
                FakeCard("Old headline", "8 hours ago", "news"),
            ],
        )

        with patch(
            "mks01_scrapers.recent_dw_news.ConfigUtil.should_include_minutes_ago",
            return_value=True,
        ):
            headlines = extract_recent_dw_headlines(page, time_limit_hours=3)

        self.assertEqual(
            headlines,
            ["Teaser headline", "News item headline"],
        )


if __name__ == "__main__":
    unittest.main()
