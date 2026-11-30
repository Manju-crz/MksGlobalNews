"""Assemble a final news video for each duration group."""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from mks04_vocaler.vocalGenerator import _article_text_for_narration
from mks06_videographer.GoogleOperator import (
    _read_group_record_durations,
    _resolve_duration_groups_file,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_FOLDER = PROJECT_ROOT / "data"
FONT_PATH = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "arial.ttf"
WIDTH = 1920
HEIGHT = 1080
FPS = 30
INTRO_SECONDS = 7


def _run(command: list[str], cwd: Path | None = None) -> str:
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(
            f"{Path(command[0]).name} failed:\n{result.stderr.strip()}"
        )
    return result.stdout


def _media_info(ffprobe: str, path: Path) -> tuple[float, set[str]]:
    info = json.loads(_run([
        ffprobe, "-v", "error", "-show_entries",
        "format=duration:stream=codec_type", "-of", "json", str(path),
    ]))
    try:
        duration = float(info["format"]["duration"])
        stream_types = {stream["codec_type"] for stream in info["streams"]}
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"Unable to read media duration or streams: {path}") from error
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(f"Invalid media duration for {path}: {duration}")
    return duration, stream_types


def _require_file(path: Path) -> Path:
    if not path.is_file():
        raise FileNotFoundError(f"Required file not found: {path}")
    return path


def _render_segment(
    ffmpeg: str,
    ffprobe: str,
    workdir: Path,
    output: Path,
    visual: Path,
    audio: Path | None = None,
    *,
    image: bool = False,
    ticker: str | None = None,
    intro_image: Path | None = None,
) -> None:
    if intro_image is not None and not image:
        raise ValueError("An intro image can only be used with an image segment")
    if audio is None:
        duration, visual_streams = _media_info(ffprobe, visual)
        if "video" not in visual_streams:
            raise ValueError(f"No video stream in {visual}")
        audio_input = "0:a:0"
        use_silence = "audio" not in visual_streams
    else:
        duration, audio_streams = _media_info(ffprobe, audio)
        if "audio" not in audio_streams:
            raise ValueError(f"No audio stream in {audio}")
        if not image:
            _, visual_streams = _media_info(ffprobe, visual)
            if "video" not in visual_streams:
                raise ValueError(f"No video stream in {visual}")
        audio_input = "2:a:0" if intro_image is not None else "1:a:0"
        use_silence = False

    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
    if intro_image is not None:
        command += ["-loop", "1", "-framerate", str(FPS), "-i", str(intro_image)]
    if image:
        command += ["-loop", "1", "-framerate", str(FPS)]
    elif audio is not None:
        command += ["-stream_loop", "-1"]
    command += ["-i", str(visual)]
    if audio is not None:
        command += ["-i", str(audio)]
    elif use_silence:
        command += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
        audio_input = "1:a:0"

    video_filter = (
        f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,"
        f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,"
        f"setsar=1,fps={FPS},format=yuv420p"
    )
    if ticker is not None:
        (workdir / "ticker.txt").write_text(" ".join(ticker.split()), encoding="utf-8")
        video_filter += (
            ",drawtext=fontfile=font.ttf:textfile=ticker.txt:expansion=none:"
            f"fontsize={max(16, HEIGHT // 30)}:fontcolor=white:"
            "box=1:boxcolor=black@0.7:boxborderw=6:"
            f"x=w-(w+text_w)*t/{duration:.9f}:y=h-text_h-20-h*0.05"
        )
    if intro_image is not None:
        command += [
            "-filter_complex",
            f"[0:v]{video_filter}[intro];[1:v]{video_filter}[greeting];"
            f"[intro][greeting]overlay=enable='gte(t,{INTRO_SECONDS})':"
            "shortest=1,format=yuv420p[video]",
            "-map", "[video]",
        ]
    else:
        command += ["-map", "0:v:0", "-vf", video_filter]
    command += [
        "-map", audio_input,
        "-t", f"{duration:.9f}", "-c:v", "libx264", "-preset", "medium",
        "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac",
        "-ar", "44100", "-ac", "2", "-b:a", "192k",
        "-movflags", "+faststart", str(output),
    ]
    _run(command, cwd=workdir)


def generate_group_videos(duration_groups_filename: str) -> list[Path]:
    """Render group greetings, article segments, and closing media to MP4 files."""
    groups_path, timestamp = _resolve_duration_groups_file(duration_groups_filename)
    groups = _read_group_record_durations(groups_path)
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if ffmpeg is None or ffprobe is None:
        raise RuntimeError("FFmpeg and FFprobe must be installed and available on PATH")
    _require_file(FONT_PATH)
    intro_image = _require_file(DATA_FOLDER / "Maithili Global English News Intro.png")
    switch_over = _require_file(DATA_FOLDER / "Maithili Global News Switch Over.mp4")
    closure = _require_file(DATA_FOLDER / "Maithili Global News Closure.mp4")
    root = groups_path.parent
    prepared = []
    for group_name, records in groups.items():
        match = re.fullmatch(r"group([1-9]\d*)", group_name)
        if match is None:
            raise ValueError(f"Invalid group name: {group_name!r}")
        if not records:
            raise ValueError(f"{group_name} must contain at least one record")
        group_number = match.group(1)
        greeting_audio = _require_file(
            root / f"AudioGreet_{timestamp}" / f"Audio_Group{group_number}.mp3"
        )
        greeting_image = _require_file(
            root / f"ImageGreet_{timestamp}" / f"Image_Group{group_number}.png"
        )
        articles = []
        for record_number, _ in records:
            article_path = _require_file(
                root / f"Articles_{timestamp}" / f"article_{record_number}.txt"
            )
            text = _article_text_for_narration(article_path.read_text(encoding="utf-8"))
            if not text:
                raise ValueError(f"No article text found in {article_path}")
            audio = _require_file(
                root / f"Audio_{timestamp}" / f"Audio_{record_number}.mp3"
            )
            recording = _require_file(
                root / f"ScreenRecordings_{timestamp}" / f"screenrec_{record_number}.mp4"
            )
            articles.append((audio, recording, text))
        prepared.append((group_number, greeting_audio, greeting_image, articles))

    output_folder = root / f"FinalVideos_{timestamp}"
    output_folder.mkdir(parents=True, exist_ok=True)
    results = []
    for group_number, greeting_audio, greeting_image, articles in prepared:
        output = output_folder / f"MaithiliGlobalEnglishNews_Group{group_number}.mp4"
        with tempfile.TemporaryDirectory(prefix="video_editor_", dir=output_folder) as tmp:
            workdir = Path(tmp)
            shutil.copyfile(FONT_PATH, workdir / "font.ttf")
            greeting = workdir / "greeting.mp4"
            _render_segment(
                ffmpeg, ffprobe, workdir, greeting, greeting_image,
                greeting_audio, image=True, intro_image=intro_image,
            )
            switch_segment = workdir / "switch.mp4"
            _render_segment(ffmpeg, ffprobe, workdir, switch_segment, switch_over)
            segments = [greeting, switch_segment]
            for index, (audio, recording, text) in enumerate(articles):
                if index:
                    segments.append(switch_segment)
                segment = workdir / f"article_{index}.mp4"
                _render_segment(
                    ffmpeg, ffprobe, workdir, segment, recording, audio, ticker=text
                )
                segments.append(segment)
            closure_segment = workdir / "closure.mp4"
            _render_segment(ffmpeg, ffprobe, workdir, closure_segment, closure)
            segments.append(closure_segment)
            concat_file = workdir / "segments.txt"
            concat_file.write_text(
                "".join(f"file '{segment.name}'\n" for segment in segments),
                encoding="utf-8",
            )
            completed = workdir / "final.mp4"
            _run([
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-f", "concat", "-safe", "1", "-i", str(concat_file),
                "-c", "copy", "-movflags", "+faststart", str(completed),
            ], cwd=workdir)
            completed.replace(output)
        results.append(output)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate final videos for duration groups.")
    parser.add_argument("duration_groups_filename", help="Timestamped duration groups JSON filename")
    args = parser.parse_args()
    for output in generate_group_videos(args.duration_groups_filename):
        print(f"Generated video: {output}")


if __name__ == "__main__":
    main()
