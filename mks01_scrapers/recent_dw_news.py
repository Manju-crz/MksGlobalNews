import re

from playwright.sync_api import Locator, Page

from util.configUtil import ConfigUtil


def _is_within_time_limit(
    time_text: str,
    time_limit_hours: int,
    include_minutes_ago: bool,
) -> bool:
    time_text = time_text.strip().lower()

    mins_match = re.search(r"(\d+)\s*(?:minutes?|mins?)\s*ago", time_text)
    if mins_match:
        return include_minutes_ago

    hrs_match = re.search(r"(\d+)\s*hours?\s*ago", time_text)
    return bool(hrs_match and int(hrs_match.group(1)) <= time_limit_hours)


def get_recent_dw_cards(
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
        teaser_cards = page.locator(
            'div.teaser-wrap[data-tracking-list-item="true"]'
        ).all()
        news_item_cards = page.locator(
            'div.news-item[data-tracking-list-item="true"]'
        ).all()
        all_cards = teaser_cards + news_item_cards
        print(f"Found {len(all_cards)} total DW news cards")

        filtered_cards = []
        for index, card in enumerate(all_cards):
            time_text = None
            for selector in ("span.date-time time", "span.timestamp time"):
                try:
                    time_text = card.locator(selector).text_content(
                        timeout=metadata_timeout_ms
                    )
                    if time_text:
                        break
                except Exception:
                    continue

            if time_text and _is_within_time_limit(
                time_text,
                time_limit_hours,
                include_minutes_ago,
            ):
                filtered_cards.append(card)
                print(f"Card {index + 1}: '{time_text}' - INCLUDED")
            elif time_text:
                print(
                    f"Card {index + 1}: '{time_text}' - "
                    f"EXCLUDED (exceeds {time_limit_hours} hours)"
                )
            else:
                print(f"Card {index + 1}: No time metadata found")

        print(f"\nTotal filtered cards: {len(filtered_cards)}")
        return filtered_cards
    except Exception as e:
        print(f"Error finding DW news cards: {e}")
        return []


def extract_recent_dw_headlines(
    page: Page,
    time_limit_hours: int | None = None,
    metadata_timeout_seconds: float | None = None,
) -> list[str]:
    headlines = []
    for index, card in enumerate(
        get_recent_dw_cards(
            page,
            time_limit_hours,
            metadata_timeout_seconds,
        ),
        start=1,
    ):
        headline = None
        for selector in ("h4.title a", "h3 a"):
            try:
                headline = card.locator(selector).text_content(timeout=3000)
                if headline:
                    break
            except Exception:
                continue

        if headline and headline.strip():
            headlines.append(headline.strip())
        else:
            print(f"Card {index}: Could not read headline")

    return headlines
