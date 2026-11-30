"""Generate a welcome voiceover for each duration group."""

import argparse
import re
from pathlib import Path

from mks04_vocaler import text_to_mp3
from mks06_videographer.GoogleOperator import (
    _read_group_record_items,
    _resolve_duration_groups_file,
)

WELCOME_TEMPLATE_PATH = Path(__file__).resolve().parent / "Welcome_Text.txt"
_GROUP_NAME_PATTERN = re.compile(r"group([1-9]\d*)")
_HEADLINES_PLACEHOLDER = "<headlines>"


def generate_greeting_audio(duration_groups_filename: str) -> list[Path]:
    """Generate an MP3 with the headline list for each duration group."""
    groups_path, timestamp = _resolve_duration_groups_file(duration_groups_filename)
    groups = _read_group_record_items(groups_path)
    template = WELCOME_TEMPLATE_PATH.read_text(encoding="utf-8")
    if _HEADLINES_PLACEHOLDER not in template:
        raise ValueError(f"Welcome template must contain {_HEADLINES_PLACEHOLDER}")

    greetings: list[tuple[str, str]] = []
    for group_name, records in groups.items():
        match = _GROUP_NAME_PATTERN.fullmatch(group_name)
        if match is None:
            raise ValueError(f"Invalid group name: {group_name!r}")
        if not records:
            raise ValueError(f"{group_name} must contain at least one record")
        headlines = [headline for _, headline, _ in records]
        welcome_text = template.replace(_HEADLINES_PLACEHOLDER, "\n".join(headlines))
        greetings.append((match.group(1), welcome_text))

    audio_folder = groups_path.parent / f"AudioGreet_{timestamp}"
    audio_folder.mkdir(parents=True, exist_ok=True)
    generated_files: list[Path] = []
    for group_number, welcome_text in greetings:
        output_path = audio_folder / f"Audio_Group{group_number}.mp3"
        generated_files.append(text_to_mp3(welcome_text, output_path=output_path))

    return generated_files


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate group greeting audio.")
    parser.add_argument(
        "duration_groups_filename",
        help="Name of the timestamped duration groups JSON file",
    )
    args = parser.parse_args()
    for audio_path in generate_greeting_audio(args.duration_groups_filename):
        print(f"Generated greeting audio: {audio_path}")


if __name__ == "__main__":
    main()
