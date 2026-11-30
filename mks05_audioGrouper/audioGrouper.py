"""Measure timestamped MP3 files and group record numbers by total duration."""

import json
import math
import re
from pathlib import Path

from moviepy import AudioFileClip
from util.configUtil import ConfigUtil

DUMPS_FOLDER = Path(__file__).resolve().parent.parent / "Dumps_MaithiliNews"

_AUDIO_FILENAME_PATTERN = re.compile(r"^Audio_(\d+)\.mp3$", re.IGNORECASE)


def _read_group_limits() -> tuple[int, int]:
    config = ConfigUtil.get_app_config()
    minimum_minutes = config.get("MinAudioGroupMins")
    maximum_minutes = config.get("MaxAudioGroupMins")

    for setting, value in (
        ("MinAudioGroupMins", minimum_minutes),
        ("MaxAudioGroupMins", maximum_minutes),
    ):
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(
                f"{setting} must be a positive integer in Config.json"
            )

    if minimum_minutes > maximum_minutes:
        raise ValueError(
            "MinAudioGroupMins cannot exceed MaxAudioGroupMins in Config.json"
        )

    return minimum_minutes * 60, maximum_minutes * 60


def _read_duration_seconds(audio_path: Path) -> int:
    with AudioFileClip(str(audio_path)) as audio_clip:
        duration = audio_clip.duration

    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(f"Invalid audio duration for {audio_path}: {duration}")

    return round(duration)


def _read_article_headline(timestamp: str, record_number: int) -> str:
    article_path = DUMPS_FOLDER / f"Articles_{timestamp}" / f"article_{record_number}.txt"
    with article_path.open("r", encoding="utf-8") as article_file:
        headline = article_file.readline().strip()
    if not headline:
        raise ValueError(f"Article headline is empty: {article_path}")
    return headline


def _pack_records(
    durations_by_record: dict[int, int],
    minimum_group_seconds: int,
    maximum_group_seconds: int,
) -> list[list[tuple[int, int]]]:
    groups: list[list[tuple[int, int]]] = []
    group_durations: list[int] = []

    sorted_records = sorted(
        durations_by_record.items(),
        key=lambda item: (-item[1], item[0]),
    )
    for record_number, duration in sorted_records:
        if duration > maximum_group_seconds:
            groups.append([(record_number, duration)])
            group_durations.append(duration)
            continue

        candidates = [
            (
                group_duration + duration < minimum_group_seconds,
                maximum_group_seconds - (group_duration + duration),
                group_index,
            )
            for group_index, group_duration in enumerate(group_durations)
            if group_duration <= maximum_group_seconds
            and group_duration + duration <= maximum_group_seconds
        ]
        if not candidates:
            groups.append([(record_number, duration)])
            group_durations.append(duration)
            continue

        _, _, group_index = min(candidates)
        groups[group_index].append((record_number, duration))
        group_durations[group_index] += duration

    while True:
        possible_moves = []
        for target_index, target_group in enumerate(groups):
            target_duration = sum(duration for _, duration in target_group)
            if target_duration >= minimum_group_seconds:
                continue

            for source_index, source_group in enumerate(groups):
                if source_index == target_index:
                    continue
                source_duration = sum(duration for _, duration in source_group)
                if source_duration > maximum_group_seconds:
                    continue

                for record_number, duration in source_group:
                    new_target_duration = target_duration + duration
                    new_source_duration = source_duration - duration
                    if (
                        minimum_group_seconds
                        <= new_target_duration
                        <= maximum_group_seconds
                        and new_source_duration >= minimum_group_seconds
                    ):
                        possible_moves.append(
                            (
                                maximum_group_seconds - new_target_duration,
                                maximum_group_seconds - new_source_duration,
                                target_index,
                                source_index,
                                record_number,
                            )
                        )

        if not possible_moves:
            break

        _, _, target_index, source_index, record_number = min(possible_moves)
        record_index = next(
            index
            for index, (candidate_number, _) in enumerate(groups[source_index])
            if candidate_number == record_number
        )
        groups[target_index].append(groups[source_index].pop(record_index))

    groups.sort(key=lambda group: min(record_number for record_number, _ in group))
    return groups


def create_duration_groups(
    timestamp: str,
    duration_groups_file: str,
) -> Path:
    """Write JSON groups using the duration limits configured in Config.json."""
    if (
        not timestamp
        or timestamp in (".", "..")
        or "/" in timestamp
        or "\\" in timestamp
    ):
        raise ValueError("timestamp must be a plain folder name")
    if (
        not duration_groups_file
        or duration_groups_file in (".", "..")
        or "/" in duration_groups_file
        or "\\" in duration_groups_file
        or ":" in duration_groups_file
        or Path(duration_groups_file).suffix.lower() != ".json"
    ):
        raise ValueError("duration_groups_file must be a plain .json filename")

    minimum_group_seconds, maximum_group_seconds = _read_group_limits()
    audio_folder = DUMPS_FOLDER / f"Audio_{timestamp}"
    if not audio_folder.is_dir():
        raise FileNotFoundError(f"Audio folder not found: {audio_folder}")

    audio_files: dict[int, Path] = {}
    for audio_path in audio_folder.iterdir():
        match = _AUDIO_FILENAME_PATTERN.fullmatch(audio_path.name)
        if match and audio_path.is_file():
            record_number = int(match.group(1))
            if record_number in audio_files:
                raise ValueError(
                    f"Multiple audio files found for record {record_number}"
                )
            audio_files[record_number] = audio_path

    if not audio_files:
        raise FileNotFoundError(f"No numbered MP3 files found in {audio_folder}")

    durations_by_record = {
        record_number: _read_duration_seconds(audio_path)
        for record_number, audio_path in sorted(audio_files.items())
    }
    packed_groups = _pack_records(
        durations_by_record,
        minimum_group_seconds,
        maximum_group_seconds,
    )
    groups_json = {}
    for group_number, group in enumerate(packed_groups, start=1):
        records = sorted(group, key=lambda item: item[0])
        groups_json[f"group{group_number}"] = {
            "records": [
                f"{record_number} : {duration // 60:02d}:{duration % 60:02d}"
                for record_number, duration in records
            ],
            "headlines": [
                _read_article_headline(timestamp, record_number)
                for record_number, _ in records
            ],
        }

    output_path = DUMPS_FOLDER / duration_groups_file
    with output_path.open("w", encoding="utf-8") as output_file:
        json.dump(groups_json, output_file, indent=2)
        output_file.write("\n")

    return output_path
