from pathlib import Path

from .DuckDuckGoPage import DuckDuckGoPage
from .GoogleOperator import read_duration_group_record_items
from .ImageRecording import record_headline

DUCKDUCKGO_URL = "https://duckduckgo.com/"
DUMPS_FOLDER = Path(__file__).resolve().parent.parent / "Dumps_MaithiliNews"


def _search_headline(
    record_number: int,
    headline: str,
    duration_seconds: int,
    videos_folder: Path,
) -> None:
    record_headline(
        record_number, headline, duration_seconds, videos_folder,
        DUCKDUCKGO_URL, DuckDuckGoPage,
    )


def search_images_for_duration_groups(
    duration_groups_filename: str,
    timestamp: str,
) -> None:
    """Record DuckDuckGo Images within the configured per-record limit."""
    if (
        not timestamp
        or timestamp in (".", "..")
        or "/" in timestamp
        or "\\" in timestamp
    ):
        raise ValueError("timestamp must be a plain folder name")

    videos_folder = DUMPS_FOLDER / f"ScreenRecordings_{timestamp}"
    videos_folder.mkdir(parents=True, exist_ok=True)
    record_items = read_duration_group_record_items(duration_groups_filename)
    for record_number, headline, duration_seconds in record_items:
        _search_headline(
            record_number,
            headline,
            duration_seconds,
            videos_folder,
        )
