import time
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from moviepy import VideoFileClip
from playwright.sync_api import (
    Locator,
    Page,
    TimeoutError as PlaywrightTimeoutError,
    Video,
)

from util.configUtil import ConfigUtil
from util.playwrightUtil.browser_utility import BrowserUtility

POST_SEARCH_WAIT_SECONDS = 5


class ImageSearchPage(Protocol):
    def search(self, headline: str, deadline: float | None = None, /) -> bool: ...
    def navigate_to_images(self, deadline: float | None = None, /) -> bool: ...
    def find_images(self) -> list[Locator]: ...
    def click_images(
        self, image_locators: list[Locator], deadline: float | None = None, /
    ) -> bool: ...


def convert_recording_to_mp4(recording_path: Path, output_path: Path) -> None:
    clip = VideoFileClip(str(recording_path))
    try:
        clip.write_videofile(
            str(output_path),
            codec="libx264",
            audio_codec="aac",
            logger=None,
        )
    finally:
        clip.close()
    recording_path.unlink()


def record_headline(
    record_number: int,
    headline: str,
    duration_seconds: int,
    videos_folder: Path,
    url: str,
    page_factory: Callable[[Page], ImageSearchPage],
) -> None:
    max_recording_seconds = ConfigUtil.get_max_recording_minutes() * 60
    deadline = time.monotonic() + min(duration_seconds, max_recording_seconds)
    browser = BrowserUtility()
    video: Video | None = None
    try:
        page = browser.launch_browser(
            url=url,
            headless=False,
            browser_type="chromium",
            record_video_dir=videos_folder,
            deadline=deadline,
        )
        video = page.video
        if video is None:
            raise RuntimeError("Browser video recording is unavailable")
        if time.monotonic() >= deadline:
            return

        search_page = page_factory(page)
        if not search_page.search(headline, deadline):
            return
        remaining_seconds = deadline - time.monotonic()
        if remaining_seconds <= 0:
            return
        time.sleep(min(POST_SEARCH_WAIT_SECONDS, remaining_seconds))
        if time.monotonic() >= deadline:
            return
        if not search_page.navigate_to_images(deadline):
            return

        while time.monotonic() < deadline:
            images = search_page.find_images()
            if not images:
                remaining_ms = int((deadline - time.monotonic()) * 1000)
                if remaining_ms <= 0:
                    break
                page.wait_for_timeout(min(250, remaining_ms))
                continue
            if not search_page.click_images(images, deadline):
                break
    except PlaywrightTimeoutError:
        if time.monotonic() < deadline:
            raise
    finally:
        recording_path = browser.quit_browser(video=video)
        if recording_path is not None:
            convert_recording_to_mp4(
                Path(recording_path), videos_folder / f"screenrec_{record_number}.mp4"
            )
