import re

from playwright.sync_api import Locator, Page
from util.configUtil import ConfigUtil


def _has_reading_time(time_text: str) -> bool:
    return bool(re.search(r"\d+\s*mins?\s*read", time_text.strip().lower()))


def get_recent_apnews_cards(
    page: Page,
    metadata_timeout_seconds: float | None = None,
    time_limit_hours: int | None = None,
) -> list[Locator]:
    if metadata_timeout_seconds is None:
        metadata_timeout_seconds = ConfigUtil.get_metadata_timeout_seconds()
    metadata_timeout_ms = int(metadata_timeout_seconds * 1000)
    if time_limit_hours is not None:
        print(
            "AP News cards do not expose publication-age metadata in this "
            f"scraper; the {time_limit_hours}-hour filter cannot be applied."
        )
    try:
        print("Finding all AP News card elements...")
        card_elements = page.locator("div.PagePromo").all()
        print(f"Found {len(card_elements)} total card elements")

        filtered_cards = []
        for index, card in enumerate(card_elements):
            try:
                metadata = card.locator("span.ReadingTime-template")
                time_text = metadata.text_content(timeout=metadata_timeout_ms)

                if time_text and _has_reading_time(time_text):
                    filtered_cards.append(card)
                    print(f"Card {index + 1}: '{time_text}' - INCLUDED")
                else:
                    print(f"Card {index + 1}: '{time_text}' - EXCLUDED")
            except Exception as e:
                print(f"Card {index + 1}: No metadata found or error - {e}")

        print(f"\nTotal filtered cards: {len(filtered_cards)}")
        return filtered_cards
    except Exception as e:
        print(f"Error finding AP News cards: {e}")
        return []


def extract_recent_apnews_headlines(
    page: Page,
    metadata_timeout_seconds: float | None = None,
    time_limit_hours: int | None = None,
) -> list[str]:
    headlines = []
    for index, card in enumerate(
        get_recent_apnews_cards(
            page,
            metadata_timeout_seconds,
            time_limit_hours,
        ),
        start=1,
    ):
        try:
            headline = card.locator(
                "h3.PagePromo-title a span.PagePromoContentIcons-text"
            ).text_content(timeout=3000)
            if headline and headline.strip():
                headlines.append(headline.strip())
            else:
                print(f"Card {index}: Headline is empty")
        except Exception as e:
            print(f"Card {index}: Could not read headline - {e}")

    return headlines
