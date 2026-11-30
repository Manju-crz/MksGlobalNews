"""Generate MP3 voiceovers for the timestamped Maithili article set."""

import re
from pathlib import Path

from .text_to_mp3 import text_to_mp3

DUMPS_FOLDER = Path(__file__).resolve().parent.parent / "Dumps_MaithiliNews"

_DATE_PATTERN = (
    r"(?:"
    r"(?:January|February|March|April|May|June|July|August|September|"
    r"October|November|December)\s+\d{1,2},?\s+\d{4}"
    r"|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
    r"|\d{4}-\d{1,2}-\d{1,2}"
    r")"
)
_DATELINE_PATTERN = re.compile(
    rf"^(?:(?:date|published)\s*:\s*|.{{1,80}}(?:\||,)\s*)?"
    rf"{_DATE_PATTERN}[.:]?$",
    re.IGNORECASE,
)
_ARTICLE_FILENAME_PATTERN = re.compile(r"^article_(\d+)\.txt$", re.IGNORECASE)


def _article_text_for_narration(article_text: str) -> str:
    """Remove the headline and, when present, its following date/dateline."""
    lines = article_text.splitlines()
    headline_index = next(
        (index for index, line in enumerate(lines) if line.strip()),
        None,
    )
    if headline_index is None:
        return ""

    content_start = headline_index + 1
    dateline_index = next(
        (index for index in range(content_start, len(lines)) if lines[index].strip()),
        None,
    )
    if (
        dateline_index is not None
        and _DATELINE_PATTERN.fullmatch(lines[dateline_index].strip())
    ):
        content_start = dateline_index + 1

    return "\n".join(lines[content_start:]).strip()


def generate_audio_for_articles(timestamp: str) -> list[Path]:
    """Read each article for ``timestamp`` and save its narration as an MP3."""
    if (
        not timestamp
        or timestamp in (".", "..")
        or "/" in timestamp
        or "\\" in timestamp
    ):
        raise ValueError("timestamp must be a plain folder name")

    articles_folder = DUMPS_FOLDER / f"Articles_{timestamp}"
    audio_folder = DUMPS_FOLDER / f"Audio_{timestamp}"
    if not articles_folder.is_dir():
        raise FileNotFoundError(f"Articles folder not found: {articles_folder}")

    numbered_articles = []
    for article_path in articles_folder.iterdir():
        match = _ARTICLE_FILENAME_PATTERN.fullmatch(article_path.name)
        if match and article_path.is_file():
            numbered_articles.append((int(match.group(1)), article_path))
    numbered_articles.sort(key=lambda item: item[0])

    if not numbered_articles:
        raise FileNotFoundError(
            f"No numbered article files found in {articles_folder}"
        )

    audio_folder.mkdir(parents=True, exist_ok=True)
    generated_files = []
    for record_number, article_path in numbered_articles:
        article_text = article_path.read_text(encoding="utf-8")
        narration_text = _article_text_for_narration(article_text)
        if not narration_text:
            raise ValueError(f"No narration text found in {article_path}")

        output_path = audio_folder / f"Audio_{record_number}.mp3"
        generated_files.append(
            text_to_mp3(narration_text, output_path=output_path)
        )

    return generated_files