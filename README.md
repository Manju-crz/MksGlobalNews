# MksGlobalNews

MksGlobalNews is a Python-based news aggregation and processing pipeline that scrapes major news sources, stores raw article data, transforms it into a flat format, compares articles for similarity, and groups related stories for downstream consolidation or refinement.

The current execution flow is driven by `Driver.py`, which acts as the main orchestration script for the full pipeline.

## Project overview

This project combines several responsibilities:

- Collecting news from multiple publishers
- Saving raw scraped data to timestamped JSON files in the `dumps/` folder
- Normalizing the scraped data into a flat article structure
- Detecting similar articles across sources using similarity scoring
- Grouping and consolidating related stories
- Supporting optional LLM-based summarization and media generation utilities

## Main execution flow

The real workflow is defined in `Driver.py`:

1. Run the scraper
   - Calls `run_news_scraper(...)` from `mks01_scrapers/utils/NewsScraper.py`
   - Scrapes BBC, The Guardian, DW, CBC, and AP News
   - Saves a timestamped JSON dump into `dumps/`

2. Transform raw source-grouped data
   - Calls `process_and_transform_json(...)` from `scripter/summarizer.py`
   - Converts the source-based structure into a flat numbered JSON dataset
   - Example structure becomes:

```python
{
  "1": {
    "headline": "...",
    "article_content": "...",
    "source": "bbc"
  }
}
```

3. Group and consolidate related articles
   - Calls `group_paired_articles(...)` and `consolidate_grouped_articles(...)` from `scripter/conciser.py`
   - Groups similar articles together and writes a refined JSON output file

## How the application runs

`Driver.py` contains the main entry point:

```python
if __name__ == "__main__":
    main()
```

The `main()` function does the following:

```python
news_data, json_filename = run_news_scraper(
    headless=False,
    save_file=True,
    show_sample=True
)
```

This starts the scraping stage and returns:

- `news_data`: the scraped article dictionary
- `json_filename`: the path to the saved raw JSON file

Then it creates an output file path in `dumps/` and runs:

```python
process_and_transform_json(
    input_json_file=json_filename,
    output_json_file=output_file
)
```

After transformation and summarization, it groups and consolidates the data:

```python
groups = group_paired_articles(
    json_file=output_file,
    similarity_threshold=90.0
)

refined_output = os.path.join(dumps_folder, base_filename.replace('.json', '_refined.json'))
refined_articles = consolidate_grouped_articles(
    groups=groups,
    input_file=output_file,
    output_file=refined_output
)
```

## Data flow summary

```text
Scrape sources
   -> raw JSON in dumps/
   -> flatten and normalize
   -> group related articles
   -> write refined JSON
```

## Repository structure

```text
MksGlobalNews/
├── Driver.py                     # Main orchestration entry point
├── README.md                    # Project documentation
├── requirements.txt             # Python package dependencies
├── all_news_data.json           # Generic combined dataset file
├── dumps/                       # Scraped and processed JSON outputs
├── util/                        # Shared utility packages
│   ├── dateTimeUtil/            # Timestamp utilities
│   ├── filesystemUtil/          # JSON and file helpers
│   ├── llmUtil/                 # AI/LLM utilities
│   └── youtubeUtil/             # YouTube integration
├── dumps/                       # Scraped data and generated media outputs
│   ├── generated_audios/
│   ├── generated_images/
│   └── generated_videos/
├── mediaGen/                    # Media generation support modules
├── Reference Documents/         # Reference docs and internal notes
├── scripter/                    # Transformation, comparison, grouping, and processing scripts
├── mks01_scrapers/              # Scraping logic and source-specific tools
└── requirements.txt
```

## Source scraping modules

The scraper system gathers data from multiple publishers, mainly through the modules under `mks01_scrapers/finders/`:

- `BBC.py`
- `TheGuardian.py`
- `DW.py`
- `CBC.py`
- `APNews.py`

These are invoked by `NewsScraper.scrape_all()` in `mks01_scrapers/utils/NewsScraper.py`.

## Processing modules

### `scripter/summarizer.py`

This module:

- transforms grouped source data into a flat dictionary by article number
- extracts only `headline`, `article_content`, and `source`
- summarizes articles with the configured Groq model
- writes results to a transformed JSON output

### `scripter/conciser.py`

This module:

- groups articles that exceed similarity thresholds
- prepares a consolidated or refined dataset
- writes the grouped output to a refined file

## Dependencies

The project depends on:

- `playwright` for browser automation
- `requests` for HTTP requests
- `groq` for LLM access
- `python-dotenv` for environment handling
- `google-generativeai` for Google AI integration
- `sentence-transformers` for text similarity and embedding work
- `gTTS` for text-to-speech
- `moviepy` for video-related automation
- `Pillow` for image handling
- `huggingface_hub` for model ecosystem access

Install them with:

```bash
pip install -r requirements.txt
```

## Environment setup

For features involving LLM APIs or secrets, create a `.env` file in the project root with the required keys, depending on the services used by the utilities in `llmUtil/`.

Example:

```env
GROQ_API_KEY=your_key_here
```

## How to run the project

After all enabled stages complete, `MaithiliDriver.py` prints the total pipeline
execution time in hours, minutes, and seconds.

Set `ClearDumpsBeforeRun` to `true` in `Config.json` to remove all files and
subfolders from `Dumps_MaithiliNews` before the pipeline starts. The folder itself
is preserved; previous run outputs and recordings are deleted. The flag defaults
to `false` when omitted.

The audio grouping step writes each group's record durations and their matching
headlines in the same order, for example:

```json
{
  "group1": {
    "records": ["3 : 16:31", "17 : 12:35"],
    "headlines": ["First headline", "Second headline"]
  }
}
```

The recording and greeting stages read headlines from this JSON. Existing
duration-groups files in the old format must be regenerated with `GroupDuration`
enabled before using them. Grouping requires the matching article files; the
video editor still reads those files for the scrolling article text.

In the Maithili pipeline, image recordings for all three search engines use each record's
duration, capped by the positive `MaxRecordingMinutes` value in `Config.json`
(currently 8 minutes). The browser closes before the next record is processed;
browser startup is included in the time budget. All three engines save recordings
to `Dumps_MaithiliNews/ScreenRecordings_<timestamp>/` as
`screenrec_<record_number>.mp4`.
Enable only one engine per run to avoid overwriting recordings.
After a headline search, the browser waits five seconds before opening Images,
or until the recording deadline if less time remains.

To generate one welcome MP3 per duration group using the headlines and
`mks07_audioGreeter/Welcome_Text.txt`, set `GenerateGreetings` to `true` in
`Config.json` and run `MaithiliDriver.py`. This step runs after duration
grouping and can also use an existing duration-groups file when `GroupDuration`
is `false`. If `GenerateGreetings` is omitted, the step is disabled.

Alternatively, run the greeter directly:

```powershell
python -m mks07_audioGreeter.audioGreeter <timestamp>_duration_groups.json
```

The files are saved as `Dumps_MaithiliNews/AudioGreet_<timestamp>/Audio_GroupN.mp3`.
This command uses Edge TTS and requires an internet connection.

To capture a DuckDuckGo Images screenshot for each duration group through
`MaithiliDriver.py`, set `GenerateGreetingImages` to `true` in `Config.json`.
This step runs after duration grouping and can use an existing duration-groups
file when `GroupDuration` is `false`. If the flag is omitted, the step is
disabled. Alternatively, run it directly:

```powershell
python -m mks08_imageGreeter.imageGreeter <timestamp>_duration_groups.json
```

Each group's headlines are searched together. After opening Images, the greeter
waits three seconds, scrolls 25% of the available distance, and captures the
visible page. PNG files are saved in
`Dumps_MaithiliNews/ImageGreet_<timestamp>/` as `Image_GroupN.png`.

To assemble the final group videos after generating the greeting audio,
greeting images, article audio, and screen recordings, set
`GenerateFinalVideos` to `true` in `Config.json` and run `MaithiliDriver.py`.
This step runs after the other stages and can use existing input files. If the
flag is omitted, the step is disabled. Alternatively, run the editor directly:

```powershell
python -m mks09_videoEditor.videoEditor <timestamp>_duration_groups.json
```

FFmpeg and FFprobe must be on PATH, and the Windows Arial font must be available.
Each group video starts with the greeting audio over the intro image for up to
seven seconds, followed by the group's greeting image for any remaining audio.
The switch-over clip then precedes each narrated recording with scrolling article
text, and the closure clip follows the last recording. Screen recordings are
looped or trimmed to their narration duration. Outputs are saved as
`Dumps_MaithiliNews/FinalVideos_<timestamp>/MaithiliGlobalEnglishNews_GroupN.mp4`.

The reusable `mks10_youtuber.youtube_metadata.generate_title_and_description`
function accepts a title prompt and returns `(title, description)`. It submits
the description request from `mks10_youtuber/DescriptionReq.txt` in the same
ChatGPT conversation and waits at most 10 seconds for each response.
If the default Copy response button is not visible within its wait timeout,
the step raises a timeout without reloading the page.
After the 10-second wait, the page or conversation containing the last matching
button scrolls down by half its scrollable distance when scrolling is available.
The button is then hovered and force-clicked.

`mks10_youtuber.ytOperator.generate_group_metadata` accepts a duration-groups
filename, fills `TitleRequestText.txt` with each group's headlines, and generates
a title and description and a thumbnail for each group. Set
`GenerateYouTubeMetadata` to `true` to run it in the driver. It saves each
group's metadata as it is generated in
`Dumps_MaithiliNews/UploadedVideos_<timestamp>.json` and returns a dictionary
mapping each group name to its `(title, description)`. Existing metadata is
reused on reruns, including previously uploaded entries. The description field
is named `Desription` in this file.

Set `UploadYouTubeVideos` to `true` to run the separate upload stage, after
metadata generation or using previously saved metadata. It defaults to `false`
when omitted. This stage uploads each matching final video as public using
YouTube OAuth, attaches its thumbnail, prints the URL, and immediately saves
the video ID and URL in the same JSON file. Groups with both an ID and URL are
skipped. A group with only one of them stops the stage so the upload can be
checked before risking a duplicate. Missing metadata or thumbnails must be
resolved before the affected video can be uploaded. The reusable
`mks10_youtuber.youtube_upload.upload_group_video` function accepts a video
path, group name, title, description and optional thumbnail path, and returns
the uploaded video's URL.
The uploader requires YouTube OAuth
credentials at `util/youtubeUtil/client_secret.json`. Uploads use the channel authorized by the OAuth token; channel
branding in the upload text is `MaithiliGlobalEnglishNews`.
Group uploads are added to the `Daily News Updates` playlist (created if
needed) and declared not made for kids, without paid promotion, and as
containing altered or synthetic media. These declarations must match the video.
The metadata stage creates
`Dumps_MaithiliNews/Thumbnails_<timestamp>/Thumbnail_groupN.png`
using each `ImageGreet_<timestamp>/Image_GroupN.png` as the background and
`data/Maithili Global English News Banner.png` as the overlay. The generated
title appears in a highlighted box at the center. The upload step attaches the
matching thumbnail to each YouTube video. If thumbnail upload fails after the
video was uploaded, the error includes the video URL so the thumbnail can be
added without uploading the video again. Playlist-addition failures likewise
report the already-uploaded video's URL.

For a non-LLM image collage, call
`util.thumbnailEditor.create_thumbnail(background_image, overlay_image, output_file)`.
Pass `title=...` to add a centered, highlighted title using Windows Arial Bold.
The overlay is 50% larger than the original 15%-maximum sizing, with 2% insets
from the left and bottom. The background keeps its dimensions.
Output can be PNG (preserves transparency) or JPEG (transparent areas use
white). The function creates the output directory if needed, returns its path,
and does not overwrite either input image.

From the project root:

```bash
python Driver.py
```

This runs the complete pipeline:

- scraping all sources
- generating a raw JSON dump
- transforming the scraped data
- comparing article similarity
- grouping related stories
- generating refined output files in `dumps/`

## Important runtime behavior

In `Driver.py`, these parameters control behavior:

```python
run_news_scraper(
    headless=False,
    save_file=True,
    show_sample=True
)
```

- `headless=False`: shows the browser while scraping
- `headless=True`: runs in background mode
- `save_file=True`: writes raw data to JSON
- `show_sample=True`: prints sample output to the console

The transform step also contains:

```python
process_and_transform_json(..., summarize=False)
```

This keeps summarization off by default, but it can be enabled by switching that flag to `True`.

## Output files

The pipeline typically creates files in the `dumps/` folder with names like:

```text
dumps/
├── 2026_09_13_00_25.json
├── 2026_09_13_00_25_transformed.json
├── 2026_09_13_00_25_refined.json
```

These outputs represent:

- raw scraped data
- flattened transformed article data
- refined grouped article set

## Notes

This project is structured as a data-processing pipeline rather than a simple scraper. The key idea is to ingest news from multiple sources, transform it into analyzable form, detect duplicate or highly similar stories, and prepare the data for later summarization, media generation, or editorial review.

## Suggested next steps

- Add safer error handling for scraper failures per source
- Add retry logic for flaky network or browser actions
- Move constants such as thresholds and output paths into a config module
- Add a CLI wrapper so the workflow can be run with arguments instead of editing `Driver.py`
- Add tests for transformation and similarity grouping

## License

This project does not currently declare a license in the repository root. If you plan to distribute or publish it, add a proper license file before broad use.
