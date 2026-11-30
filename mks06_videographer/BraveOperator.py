from .BravePage import BravePage
from .GoogleOperator import (
    DUMPS_FOLDER,
    _resolve_duration_groups_file,
    read_duration_group_record_items,
)
from .ImageRecording import record_headline

BRAVE_URL = "https://search.brave.com/?lang=en-in"


def search_images_for_duration_groups(
    duration_groups_filename: str,
) -> None:
    """Record Brave Images within the configured per-record limit."""
    _, timestamp = _resolve_duration_groups_file(duration_groups_filename)
    records = read_duration_group_record_items(duration_groups_filename)
    videos_folder = DUMPS_FOLDER / f"ScreenRecordings_{timestamp}"
    videos_folder.mkdir(parents=True, exist_ok=True)
    for record_number, headline, duration_seconds in records:
        record_headline(
            record_number, headline, duration_seconds, videos_folder,
            BRAVE_URL, BravePage,
        )
