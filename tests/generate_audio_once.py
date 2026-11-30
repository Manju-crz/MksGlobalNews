"""Generate the Maithili Global News closure voiceover."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from mks04_vocaler import text_to_mp3


def main() -> None:
    text = (PROJECT_ROOT / "data" / "MaithiliGlobalNews_ClosureStatement.txt").read_text(
        encoding="utf-8"
    )
    audio_path = text_to_mp3(
        text,
        output_path=PROJECT_ROOT / "data" / "MaithiliGlobalNews_CloserAudio.mp3",
    )
    print(f"Audio saved to: {audio_path.resolve()}")


if __name__ == "__main__":
    main()
