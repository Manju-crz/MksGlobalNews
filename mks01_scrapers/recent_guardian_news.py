import re

from playwright.sync_api import Locator, Page

from util.configUtil import ConfigUtil


def _is_within_time_limit(
    time_text: str,
    time_limit_hours: int,
    include_minutes_ago: bool,
) -> bool:
    time_text = time_text.strip().lower()

    mins_match = re.search(r"(\d+)m\s*ago", time_text)
    if mins_match:
        return include_minutes_ago

    hrs_match = re.search(r"(\d+)h\s*ago", time_text)
    return bool(hrs_match and int(hrs_match.group(1)) <= time_limit_hours)


def get_recent_guardian_cards(
    page: Page,
    time_limit_hours: int | None = None,
    metadata_timeout_seconds: float | None = None,
) -> list[Locator]:
    if time_limit_hours is None:
        time_limit_hours = ConfigUtil.get_time_limit_hours()
    if metadata_timeout_seconds is None:
        metadata_timeout_seconds = ConfigUtil.get_metadata_timeout_seconds()
    metadata_timeout_ms = int(metadata_timeout_seconds * 1000)
    include_minutes_ago = ConfigUtil.should_include_minutes_ago()

    try:
        print("Finding The Guardian headline elements...")
        headline_elements = page.locator("h3.card-headline").all()
        card_elements = []
        seen_headlines = set()

        for headline in headline_elements:
            try:
                headline_text = headline.text_content(timeout=2000)
                if (
                    not headline_text
                    or not headline_text.strip()
                    or headline_text.lower() == "none"
                    or headline_text in seen_headlines
                ):
                    continue

                seen_headlines.add(headline_text)
                parent = headline.locator(
                    "xpath=ancestor::div[.//footer//time][1]"
                )
                if parent.count() > 0:
                    card_elements.append(parent.first)
            except Exception as e:
                print(f"Could not identify Guardian card: {e}")

        print(f"Found {len(card_elements)} total card elements")
        filtered_cards = []
        for index, card in enumerate(card_elements):
            try:
                time_text = card.locator("footer time").text_content(
                    timeout=metadata_timeout_ms
                )
                if time_text and _is_within_time_limit(
                    time_text,
                    time_limit_hours,
                    include_minutes_ago,
                ):
                    filtered_cards.append(card)
                    print(f"Card {index + 1}: '{time_text}' - INCLUDED")
                else:
                    print(
                        f"Card {index + 1}: '{time_text}' - "
                        f"EXCLUDED (exceeds {time_limit_hours} hours)"
                    )
            except Exception as e:
                print(f"Card {index + 1}: No metadata found or error - {e}")

        print(f"\nTotal filtered cards: {len(filtered_cards)}")
        return filtered_cards
    except Exception as e:
        print(f"Error finding The Guardian news cards: {e}")
        return []


def extract_recent_guardian_headlines(
    page: Page,
    time_limit_hours: int | None = None,
    metadata_timeout_seconds: float | None = None,
) -> list[str]:
    headlines = []
    for index, card in enumerate(
        get_recent_guardian_cards(
            page,
            time_limit_hours,
            metadata_timeout_seconds,
        ),
        start=1,
    ):
        try:
            headline = card.locator(
                "h3.card-headline span.headline-text"
            ).text_content(timeout=3000)
            if headline and headline.strip():
                headlines.append(headline.strip())
            else:
                print(f"Card {index}: Headline is empty")
        except Exception as e:
            print(f"Card {index}: Could not read headline - {e}")

    return headlines
