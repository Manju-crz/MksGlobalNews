import unittest

from mks01_scrapers.recent_apnews import extract_recent_apnews_headlines


class FakeTextLocator:
    def __init__(self, value):
        self.value = value

    def text_content(self, **_kwargs):
        return self.value


class FakeCard:
    def __init__(self, headline, reading_time):
        self.headline = headline
        self.reading_time = reading_time

    def locator(self, selector):
        if selector == "span.ReadingTime-template":
            return FakeTextLocator(self.reading_time)
        if selector == "h3.PagePromo-title a span.PagePromoContentIcons-text":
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
        if selector != "div.PagePromo":
            raise AssertionError(f"Unexpected selector: {selector}")
        return FakeCardsLocator(self.cards)


class RecentAPNewsTests(unittest.TestCase):
    def test_extracts_headlines_from_cards_with_reading_time(self):
        page = FakePage(
            [
                FakeCard("First headline", "5 min read"),
                FakeCard("Second headline", "12 mins read"),
                FakeCard("No reading time", ""),
            ]
        )

        self.assertEqual(
            extract_recent_apnews_headlines(page),
            ["First headline", "Second headline"],
        )


if __name__ == "__main__":
    unittest.main()
