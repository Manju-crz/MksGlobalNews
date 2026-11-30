"""Upload a group video using the existing YouTube utility."""

from pathlib import Path
from typing import NamedTuple

from util.youtubeUtil.upload_video import (
    PLAYLIST_TITLE,
    get_thumbnail_mime_type,
    upload_single_video,
)


class UploadedVideo(NamedTuple):
    video_id: str
    url: str


class PostUploadError(RuntimeError):
    def __init__(self, message: str, video: UploadedVideo):
        super().__init__(message)
        self.video = video


def upload_group_video_details(
    video_file: str | Path, group_name: str, title: str, description: str,
    *, thumbnail_file: str | Path | None = None,
) -> UploadedVideo:
    """Upload a group video and return its YouTube ID and URL."""
    video_path = Path(video_file)
    if not video_path.is_file():
        raise FileNotFoundError(f"Final video for {group_name} not found: {video_path}")

    thumbnail_path = None if thumbnail_file is None else Path(thumbnail_file)
    if thumbnail_path is not None:
        if not thumbnail_path.is_file():
            raise FileNotFoundError(f"Thumbnail for {group_name} not found: {thumbnail_path}")
        get_thumbnail_mime_type(str(thumbnail_path))
        if thumbnail_path.stat().st_size > 50 * 1024 * 1024:
            raise ValueError(f"Thumbnail for {group_name} is larger than 50 MB: {thumbnail_path}")

    upload = upload_single_video(
        video_file=str(video_path),
        title=title,
        description=description,
        privacy_status="public",
        thumbnail_file=str(thumbnail_path) if thumbnail_path is not None else None,
        add_to_playlist=True,
        playlist_title=PLAYLIST_TITLE,
        self_declared_made_for_kids=False,
        has_paid_product_placement=False,
        contains_synthetic_media=True,
    )
    if not upload.get("success"):
        raise RuntimeError(f"YouTube upload failed for {group_name}: {upload.get('error')}")
    url = upload.get("url")
    if not isinstance(url, str) or not url.strip():
        raise RuntimeError(
            f"YouTube upload for {group_name} returned no URL "
            f"(video ID: {upload.get('video_id')})"
        )
    video_id = upload.get("video_id")
    if not isinstance(video_id, str) or not video_id.strip():
        raise RuntimeError(
            f"Video for {group_name} was uploaded to {url}, but no video ID was returned. "
            "Do not re-upload the video."
        )
    video = UploadedVideo(video_id=video_id, url=url)
    failed = []
    if thumbnail_path is not None and not upload.get("thumbnail_uploaded"):
        failed.append("thumbnail upload")
    if not upload.get("playlist_added"):
        failed.append("playlist addition")
    if failed:
        raise PostUploadError(
            f"Video for {group_name} was uploaded to {url}, but "
            f"{' and '.join(failed)} failed (video ID: {video_id}). "
            "Do not re-upload the video; update the existing video.",
            video,
        )
    return video


def upload_group_video(
    video_file: str | Path, group_name: str, title: str, description: str,
    *, thumbnail_file: str | Path | None = None,
) -> str:
    """Upload a group video publicly and return its YouTube URL."""
    return upload_group_video_details(
        video_file, group_name, title, description, thumbnail_file=thumbnail_file
    ).url
