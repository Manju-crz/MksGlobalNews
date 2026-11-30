"""Generate group metadata and thumbnails, then upload videos separately."""

import json
import os
import re
import tempfile
from pathlib import Path

from mks06_videographer.GoogleOperator import (
    _read_group_record_items,
    _resolve_duration_groups_file,
)
from mks10_youtuber.youtube_metadata import generate_title_and_description
from mks10_youtuber.youtube_upload import PostUploadError, UploadedVideo, upload_group_video_details
from util.thumbnailEditor import create_thumbnail

TITLE_REQUEST_PATH = Path(__file__).resolve().parent / "TitleRequestText.txt"
HEADLINES_PLACEHOLDER = "<headlines>"
BANNER_PATH = Path(__file__).resolve().parent.parent / "data" / "Maithili Global English News Banner.png"


def _load_metadata(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as file:
        metadata = json.load(file)
    if not isinstance(metadata, dict):
        raise ValueError(f"Uploaded videos file must contain an object: {path}")
    return metadata


def _save_metadata(
    path: Path, metadata: dict[str, dict], video: UploadedVideo | None = None
) -> None:
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
            json.dump(metadata, temporary, ensure_ascii=False, indent=2)
            temporary.write("\n")
        os.replace(temporary_path, path)
    except OSError as error:
        if video is not None:
            raise RuntimeError(
                f"Video {video.video_id} was uploaded to {video.url}, but its record "
                f"could not be saved to {path}. Do not re-upload the video."
            ) from error
        raise
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def _group_numbers(groups: dict) -> dict[str, str]:
    numbers = {}
    for group_name, records in groups.items():
        match = re.fullmatch(r"group([1-9]\d*)", group_name)
        if match is None:
            raise ValueError(f"Invalid group name: {group_name!r}")
        if not records:
            raise ValueError(f"{group_name} must contain at least one record")
        numbers[group_name] = match.group(1)
    return numbers


def _validate_entry(group_name: str, entry: object) -> tuple[str, str, bool]:
    if not isinstance(entry, dict):
        raise ValueError(f"Metadata for {group_name} must be an object")
    title = entry.get("title")
    description = entry.get("Desription")
    if not isinstance(title, str) or not title.strip():
        raise ValueError(f"Metadata for {group_name} must contain a title")
    if not isinstance(description, str) or not description.strip():
        raise ValueError(f"Metadata for {group_name} must contain a Desription")
    video_id, url = entry.get("Video_ID"), entry.get("URL")
    for key, value in (("Video_ID", video_id), ("URL", url)):
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{key} for {group_name} must be a string")
    has_id = bool(video_id and video_id.strip())
    has_url = bool(url and url.strip())
    if has_id != has_url:
        raise ValueError(
            f"{group_name} has only one of Video_ID and URL; verify the existing "
            "upload before updating the metadata file. Do not re-upload blindly."
        )
    return title, description, has_id


def generate_group_metadata(
    duration_groups_filename: str,
) -> dict[str, tuple[str, str]]:
    """Generate and save titles, descriptions, and thumbnails without uploading."""
    groups_path, timestamp = _resolve_duration_groups_file(duration_groups_filename)
    groups = _read_group_record_items(groups_path)
    numbers = _group_numbers(groups)
    metadata_path = groups_path.parent / f"UploadedVideos_{timestamp}.json"
    metadata = _load_metadata(metadata_path)
    template = TITLE_REQUEST_PATH.read_text(encoding="utf-8")
    if HEADLINES_PLACEHOLDER not in template:
        raise ValueError(f"Title request must contain {HEADLINES_PLACEHOLDER}")

    if not BANNER_PATH.is_file():
        raise FileNotFoundError(f"Thumbnail banner not found: {BANNER_PATH}")
    images = {
        group: groups_path.parent / f"ImageGreet_{timestamp}" / f"Image_Group{number}.png"
        for group, number in numbers.items()
    }
    for group_name, image in images.items():
        if not image.is_file():
            raise FileNotFoundError(f"Greeting image for {group_name} not found: {image}")
        if group_name in metadata:
            _validate_entry(group_name, metadata[group_name])

    results: dict[str, tuple[str, str]] = {}
    for group_name, records in groups.items():
        if group_name in metadata:
            title, description, _ = _validate_entry(group_name, metadata[group_name])
        else:
            headlines = "\n".join(headline for _, headline, _ in records)
            prompt = template.replace(HEADLINES_PLACEHOLDER, headlines)
            title, description = generate_title_and_description(prompt)
            entry = {"title": title, "Desription": description}
            _validate_entry(group_name, entry)
            metadata[group_name] = entry
            _save_metadata(metadata_path, metadata)
        results[group_name] = (title, description)
        print(f"{group_name}\nTitle: {title}\nDescription: {description}")
        create_thumbnail(
            images[group_name],
            BANNER_PATH,
            groups_path.parent / f"Thumbnails_{timestamp}" / f"Thumbnail_{group_name}.png",
            title=title,
        )
    return results


def upload_group_videos(duration_groups_filename: str) -> None:
    """Upload groups without recorded YouTube IDs and URLs, saving each immediately."""
    groups_path, timestamp = _resolve_duration_groups_file(duration_groups_filename)
    groups = _read_group_record_items(groups_path)
    numbers = _group_numbers(groups)
    metadata_path = groups_path.parent / f"UploadedVideos_{timestamp}.json"
    if not metadata_path.is_file():
        raise FileNotFoundError(f"YouTube metadata file not found: {metadata_path}")
    metadata = _load_metadata(metadata_path)
    entries = {}
    for group_name in groups:
        if group_name not in metadata:
            raise ValueError(f"Metadata for {group_name} not found in {metadata_path}")
        entries[group_name] = _validate_entry(group_name, metadata[group_name])

    for group_name, number in numbers.items():
        title, description, already_uploaded = entries[group_name]
        if already_uploaded:
            print(f"{group_name} already uploaded; skipping.")
            continue
        video_path = (
            groups_path.parent / f"FinalVideos_{timestamp}"
            / f"MaithiliGlobalEnglishNews_Group{number}.mp4"
        )
        thumbnail = groups_path.parent / f"Thumbnails_{timestamp}" / f"Thumbnail_{group_name}.png"
        post_upload_error = None
        try:
            video = upload_group_video_details(
                video_path, group_name, title, description, thumbnail_file=thumbnail
            )
        except PostUploadError as error:
            video = error.video
            post_upload_error = error
        metadata[group_name]["Video_ID"] = video.video_id
        metadata[group_name]["URL"] = video.url
        _save_metadata(metadata_path, metadata, video)
        print(f"{group_name} YouTube URL: {video.url}")
        if post_upload_error is not None:
            raise post_upload_error
