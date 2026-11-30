import json
import re
from pathlib import Path

from .GooglePage import GooglePage
from .ImageRecording import record_headline

GOOGLE_URL = "https://www.google.com/"
DUMPS_FOLDER = Path(__file__).resolve().parent.parent / "Dumps_MaithiliNews"
_DURATION_GROUPS_SUFFIX = "_duration_groups.json"
_RECORD_DURATION_PATTERN = re.compile(r"(\d+)\s*:\s*(\d+):([0-5]\d)")


def _resolve_duration_groups_file(filename: str) -> tuple[Path, str]:
    if (
        not filename
        or filename in (".", "..")
        or "/" in filename
        or "\\" in filename
        or not filename.lower().endswith(_DURATION_GROUPS_SUFFIX)
    ):
        raise ValueError(
            "duration_groups_filename must be a plain duration groups JSON filename"
        )

    timestamp = filename[: -len(_DURATION_GROUPS_SUFFIX)]
    if not timestamp:
        raise ValueError("duration groups filename must include a timestamp")

    groups_path = DUMPS_FOLDER / filename
    if not groups_path.is_file():
        raise FileNotFoundError(
            f"Duration groups file not found: {groups_path}"
        )
    return groups_path, timestamp


def _read_group_record_items(
    groups_path: Path,
) -> dict[str, list[tuple[int, str, int]]]:
    with groups_path.open("r", encoding="utf-8") as groups_file:
        groups = json.load(groups_file)

    if not isinstance(groups, dict):
        raise ValueError("Duration groups JSON must contain a group object")

    grouped_records: dict[str, list[tuple[int, str, int]]] = {}
    seen_record_numbers: set[int] = set()
    for group_name, group in groups.items():
        if not isinstance(group, dict):
            raise ValueError(
                f"{group_name} must contain records and headlines lists; "
                "regenerate the duration groups file"
            )
        group_records = group.get("records")
        headlines = group.get("headlines")
        if not isinstance(group_records, list) or not isinstance(headlines, list):
            raise ValueError(f"{group_name} must contain records and headlines lists")
        if len(group_records) != len(headlines):
            raise ValueError(f"{group_name} must have one headline per record")

        records: list[tuple[int, str, int]] = []
        for entry, headline in zip(group_records, headlines):
            if not isinstance(entry, str):
                raise ValueError(
                    f"Invalid record duration in {group_name}: {entry!r}"
                )
            match = _RECORD_DURATION_PATTERN.fullmatch(entry.strip())
            if match is None:
                raise ValueError(
                    f"Invalid record duration in {group_name}: {entry!r}"
                )

            record_number = int(match.group(1))
            duration_seconds = (
                int(match.group(2)) * 60 + int(match.group(3))
            )
            if record_number <= 0 or duration_seconds <= 0:
                raise ValueError(
                    f"Invalid record number or duration in {group_name}: "
                    f"{entry!r}"
                )
            if record_number in seen_record_numbers:
                raise ValueError(
                    f"Record {record_number} appears in multiple duration groups"
                )

            if not isinstance(headline, str) or not headline.strip():
                raise ValueError(f"Invalid headline for record {record_number} in {group_name}")
            seen_record_numbers.add(record_number)
            records.append((record_number, headline.strip(), duration_seconds))
        grouped_records[group_name] = records

    if not seen_record_numbers:
        raise ValueError("Duration groups file contains no records")
    return grouped_records


def _read_group_record_durations(
    groups_path: Path,
) -> dict[str, list[tuple[int, int]]]:
    return {
        group_name: [
            (record_number, duration)
            for record_number, _, duration in records
        ]
        for group_name, records in _read_group_record_items(groups_path).items()
    }


def read_duration_group_items(
    duration_groups_filename: str,
) -> list[tuple[str, int]]:
    return [
        (headline, duration_seconds)
        for _, headline, duration_seconds in read_duration_group_record_items(
            duration_groups_filename
        )
    ]


def read_duration_group_record_items(
    duration_groups_filename: str,
) -> list[tuple[int, str, int]]:
    groups_path, _ = _resolve_duration_groups_file(
        duration_groups_filename
    )
    return [
        record
        for records in _read_group_record_items(groups_path).values()
        for record in records
    ]


def read_duration_group_record_headlines(
    duration_groups_filename: str,
) -> list[tuple[int, str]]:
    return [
        (record_number, headline)
        for record_number, headline, _ in read_duration_group_record_items(
            duration_groups_filename
        )
    ]


def read_duration_group_headlines(
    duration_groups_filename: str,
) -> list[str]:
    return [
        headline
        for headline, _ in read_duration_group_items(
            duration_groups_filename
        )
    ]


def search_images_for_duration_groups(
    duration_groups_filename: str,
) -> None:
    """Record Google Images within the configured per-record limit."""
    _, timestamp = _resolve_duration_groups_file(duration_groups_filename)
    records = read_duration_group_record_items(duration_groups_filename)
    videos_folder = DUMPS_FOLDER / f"ScreenRecordings_{timestamp}"
    videos_folder.mkdir(parents=True, exist_ok=True)
    for record_number, headline, duration_seconds in records:
        record_headline(
            record_number, headline, duration_seconds, videos_folder,
            GOOGLE_URL, GooglePage,
        )