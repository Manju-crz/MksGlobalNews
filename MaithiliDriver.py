"""
MaithiliDriver.py - Main entry point for the MksGlobalNews scraper application
"""

import os
import shutil
import sys
import time
from pathlib import Path
from mks03_articulator.articlesWriter import (
    retry_incomplete_articles,
    write_articles,
    delete_incomplete_articles
)
from mks04_vocaler.vocalGenerator import generate_audio_for_articles
from mks05_audioGrouper import create_duration_groups
from mks06_videographer.GoogleOperator import (
    search_images_for_duration_groups,
)
from mks06_videographer.BraveOperator import (
    search_images_for_duration_groups as search_brave_images_for_duration_groups,
)
from mks06_videographer.DuckDuckGoOperator import (
    search_images_for_duration_groups as search_duckduckgo_images_for_duration_groups,
)
from mks07_audioGreeter.audioGreeter import generate_greeting_audio
from mks08_imageGreeter.imageGreeter import generate_greeting_images
from mks09_videoEditor.videoEditor import generate_group_videos
from mks10_youtuber.ytOperator import generate_group_metadata, upload_group_videos
from util.filesystemUtil import JsonUtil
from util.configUtil import ConfigUtil
from mediaGen.audioGenerator import generate_audio_for_article
from mediaGen.picsGenerator import generate_image_for_article
from mediaGen.videoGenerator import create_video
from mediaGen.videosMerger import merge_videos
from driverutil.pngImageCompressor import compress_png
from util.youtubeUtil.upload_video import upload_video
from util.youtubeUtil.upload_video import upload_single_video
from util.llmUtil.TitleThumbnailConstructor import generate_youtube_assets

# Shared project paths used by the pipeline methods.
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DUMPS_FOLDER = Path(PROJECT_ROOT) / "Dumps_MaithiliNews"


def _is_pipeline_step_enabled(
    config: dict[str, object], setting: str, default: bool = True
) -> bool:
    enabled = config.get(setting, default)
    if not isinstance(enabled, bool):
        raise ValueError(f"{setting} must be a boolean in Config.json")
    return enabled


def _clear_dumps_folder() -> None:
    DUMPS_FOLDER.mkdir(parents=True, exist_ok=True)
    print(f"Clearing existing data from: {DUMPS_FOLDER}")
    for path in DUMPS_FOLDER.iterdir():
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink()


# Add the project root to the path
sys.path.insert(0, PROJECT_ROOT)

from mks01_scrapers.utils.NewsScraper import run_news_scraper
from mks01_scrapers.coordinator import scrape_all_headlines
from mks02_segregator import segregate_headlines
from scripter.summarizer import process_and_transform_json
from scripter.conciser import group_paired_articles, consolidate_grouped_articles
from util.dateTimeUtil.date_time_util import DateTimeUtil

def main():
    
    start_time = time.perf_counter()

    #timestamp = "2026_11_28_21_52"
    timestamp = DateTimeUtil.get_timestamp_string()
    headlines_file = f"{timestamp}_headlines.json"
    segregated_headlines_file = f"{timestamp}_segregated_headlines.json"
    duration_groups_file = f"{timestamp}_duration_groups.json"

    config = ConfigUtil.get_app_config()
    run_scraping = _is_pipeline_step_enabled(config, "ScrapeHeadlines")
    run_segregation = _is_pipeline_step_enabled(config, "SegregateHeadlines")
    run_article_writing = _is_pipeline_step_enabled(config, "WriteArticles")
    run_audio_generation = _is_pipeline_step_enabled(config, "GenerateAudio")
    run_duration_grouping = _is_pipeline_step_enabled(config, "GroupDuration")
    run_greeting_generation = _is_pipeline_step_enabled(config, "GenerateGreetings")
    run_greeting_image_generation = _is_pipeline_step_enabled(config, "GenerateGreetingImages")
    run_final_video_generation = _is_pipeline_step_enabled(config, "GenerateFinalVideos")
    run_youtube_metadata_generation = _is_pipeline_step_enabled(config, "GenerateYouTubeMetadata")
    run_youtube_upload = _is_pipeline_step_enabled(config, "UploadYouTubeVideos")
    clear_dumps_before_run = _is_pipeline_step_enabled(
        config, "ClearDumpsBeforeRun", default=False
    )
    run_google_recording = _is_pipeline_step_enabled(config, "RecordGoogle")
    run_brave_recording = _is_pipeline_step_enabled(config, "RecordBrave")
    run_duckduckgo_recording = _is_pipeline_step_enabled(config,"RecordDuckDuckGo")

    if clear_dumps_before_run:
        _clear_dumps_folder()

    if run_scraping:
        scrape_all_headlines(headlines_file)
    if run_segregation:
        segregate_headlines(headlines_file, segregated_headlines_file)
    if run_article_writing:
        write_articles(timestamp, segregated_headlines_file)
        retry_incomplete_articles(timestamp, segregated_headlines_file)
        delete_incomplete_articles(timestamp)
    if run_audio_generation:
        generate_audio_for_articles(timestamp)
    if run_duration_grouping:
        create_duration_groups(timestamp, duration_groups_file)
    if run_google_recording:
        search_images_for_duration_groups(duration_groups_file)
    if run_brave_recording:
        search_brave_images_for_duration_groups(duration_groups_file)
    if run_duckduckgo_recording:
        search_duckduckgo_images_for_duration_groups(duration_groups_file,timestamp)
    if run_greeting_generation:
        generate_greeting_audio(duration_groups_file)
    if run_greeting_image_generation:
        generate_greeting_images(duration_groups_file)
    if run_final_video_generation:
        generate_group_videos(duration_groups_file)
    if run_youtube_metadata_generation:
        generate_group_metadata(duration_groups_file)
    if run_youtube_upload:
        upload_group_videos(duration_groups_file)
        
    elapsed_seconds = int(time.perf_counter() - start_time)
    hours, remainder = divmod(elapsed_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    print(
        f"Total pipeline execution time: {hours} hours, "
        f"{minutes} minutes, {seconds} seconds"
    )
    

if __name__ == "__main__":
    main()



