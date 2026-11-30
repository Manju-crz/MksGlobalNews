import re

from playwright.sync_api import Locator, Page

from util.configUtil import ConfigUtil


def _is_within_time_limit(
    time_text: str,
    time_limit_hours: int,
    include_minutes_ago: bool,
) -> bool:
    time_text = time_text.strip().lower()

    mins_match = re.search(r"(\d+)\s*mins?\s*ago", time_text)
    if mins_match:
        return include_minutes_ago

    hrs_match = re.search(r"(\d+)\s*hrs?\s*ago", time_text)
    return bool(hrs_match and int(hrs_match.group(1)) <= time_limit_hours)


def get_recent_bbc_cards(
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
        print("Finding all news card elements...")
        card_elements = page.locator('div[data-testid="card-text-wrapper"]').all()
        print(f"Found {len(card_elements)} total card elements")

        filtered_cards = []
        for index, card in enumerate(card_elements):
            try:
                metadata = card.locator(
                    'span[data-testid="card-metadata-lastupdated"]'
                )
                time_text = metadata.text_content(timeout=metadata_timeout_ms)

                if _is_within_time_limit(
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
        print(f"Error finding news cards: {e}")
        return []


def extract_recent_bbc_headlines(
    page: Page,
    time_limit_hours: int | None = None,
    metadata_timeout_seconds: float | None = None,
) -> list[str]:
    headlines = []
    for index, card in enumerate(
        get_recent_bbc_cards(
            page,
            time_limit_hours,
            metadata_timeout_seconds,
        ),
        start=1,
    ):
        try:
            headline = card.locator(
                'h2[data-testid="card-headline"]'
            ).text_content(timeout=3000)
            if headline and headline.strip():
                headlines.append(headline.strip())
            else:
                print(f"Card {index}: Headline is empty")
        except Exception as e:
            print(f"Card {index}: Could not read headline - {e}")

    return headlines
