import asyncio
import os
import tempfile
import uuid
from pathlib import Path
from typing import Optional

import edge_tts


async def _synthesize_to_mp3(
    text: str,
    output_file: Path,
    voice: str = "en-IN-NeerjaNeural",
    rate: str = "+0%",
    volume: str = "+0%",
    pitch: str = "+0Hz",
) -> Path:
    """Async worker that streams neural TTS audio from Edge's service into an MP3 file."""
    output_file.parent.mkdir(parents=True, exist_ok=True)
    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=rate,
        volume=volume,
        pitch=pitch,
    )
    await communicate.save(str(output_file))
    return output_file


def text_to_mp3(
    text: str,
    voice: str = "en-IN-NeerjaNeural",
    output_path: Optional[str | os.PathLike] = None,
    rate: str = "+0%",
    volume: str = "+0%",
    pitch: str = "+0Hz",
) -> Path:
    """
    Convert `text` into an MP3 voiceover and return the MP3 file path.

    Args:
        text: Non-empty text string to synthesize.
        voice: Edge neural voice name (default: 'en-IN-NeerjaNeural').
        output_path: Optional target file path. If omitted, creates an MP3 in the temp directory.
        rate: Speaking rate offset, e.g. '+15%' or '-10%'.
        volume: Volume offset, e.g. '+20%' or '-10%'.
        pitch: Pitch offset, e.g. '+10Hz' or '-10Hz'.

    Returns:
        pathlib.Path pointing to the saved MP3 file.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("`text` must be a non-empty string.")

    if output_path is not None:
        target_path = Path(output_path)
        if target_path.suffix.lower() != ".mp3":
            target_path = target_path.with_suffix(".mp3")
    else:
        target_path = (
            Path(tempfile.gettempdir())
            / f"voiceover_{uuid.uuid4().hex}.mp3"
        )

    coro = _synthesize_to_mp3(
        text=text.strip(),
        output_file=target_path,
        voice=voice,
        rate=rate,
        volume=volume,
        pitch=pitch,
    )

    # Handles both standard scripts and environments where an event loop is already running
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    else:
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, coro).result()


# --- Example Usage ---
if __name__ == "__main__":
    # 1. Pass only text -> returns Path to generated MP3 file
    mp3_file = text_to_mp3("Welcome to Bengaluru! Your voiceover file is ready.")
    print("Generated MP3:", mp3_file.resolve())

    # 2. Optional customization (e.g. Hindi or custom output path)
    custom_mp3 = text_to_mp3(
        text="नमस्ते, यह एक परीक्षण ऑडियो है।",
        voice="hi-IN-SwaraNeural",
        output_path="output/hindi_sample.mp3",
        rate="+5%",
    )
    print("Saved custom MP3:", custom_mp3.resolve())
