import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from mks09_videoEditor import videoEditor


@unittest.skipUnless(
    shutil.which("ffmpeg") and shutil.which("ffprobe"),
    "FFmpeg and FFprobe are required for video editor tests",
)
class VideoEditorTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.data = self.root / "data"
        self.data.mkdir()
        self.groups_filename = "sample_duration_groups.json"
        (self.root / self.groups_filename).write_text(
            json.dumps({"group1": {
                "records": ["1 : 00:01", "2 : 00:01"],
                "headlines": ["First headline", "Second headline"],
            }}), encoding="utf-8"
        )
        for folder in ("AudioGreet", "ImageGreet", "Audio", "Articles", "ScreenRecordings"):
            (self.root / f"{folder}_sample").mkdir()
        Image.new("RGB", (320, 180), "cyan").save(
            self.data / "Maithili Global English News Intro.png"
        )
        Image.new("RGB", (320, 180), "red").save(
            self.root / "ImageGreet_sample" / "Image_Group1.png"
        )
        self._audio(self.root / "AudioGreet_sample" / "Audio_Group1.mp3", 0.7, 400)
        self._audio(self.root / "Audio_sample" / "Audio_1.mp3", 1.8, 600)
        self._audio(self.root / "Audio_sample" / "Audio_2.mp3", 0.7, 700)
        self._video(self.data / "Maithili Global News Switch Over.mp4", "green", 0.6, 300)
        self._video(self.data / "Maithili Global News Closure.mp4", "purple", 0.6, 800)
        self._video(
            self.root / "ScreenRecordings_sample" / "screenrec_1.mp4",
            "blue", 0.6, alternate=True,
        )
        self._video(self.root / "ScreenRecordings_sample" / "screenrec_2.mp4", "yellow", 1.5)
        (self.root / "Articles_sample" / "article_1.txt").write_text(
            "Headline\n\nNovember 24, 2026\n\nFirst news story.\nMore content.",
            encoding="utf-8",
        )
        (self.root / "Articles_sample" / "article_2.txt").write_text(
            "Headline\n\nSecond news story.", encoding="utf-8"
        )
        for name, value in (
            ("mks06_videographer.GoogleOperator.DUMPS_FOLDER", self.root),
            ("mks09_videoEditor.videoEditor.DATA_FOLDER", self.data),
            ("mks09_videoEditor.videoEditor.WIDTH", 320),
            ("mks09_videoEditor.videoEditor.HEIGHT", 180),
            ("mks09_videoEditor.videoEditor.FPS", 10),
        ):
            active_patch = patch(name, value)
            active_patch.start()
            self.addCleanup(active_patch.stop)

    def _audio(self, path, duration, frequency):
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
             "-i", f"sine=frequency={frequency}:sample_rate=44100:duration={duration}",
             "-c:a", "libmp3lame", str(path)],
            check=True, capture_output=True,
        )

    def _video(self, path, color, duration, frequency=None, alternate=False):
        command = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
            "-i", f"color={color}:size=320x180:rate=10:duration={duration}",
        ]
        if frequency:
            command += [
                "-f", "lavfi", "-i",
                f"sine=frequency={frequency}:sample_rate=44100:duration={duration}",
            ]
        if alternate:
            command += [
                "-vf",
                "drawbox=x=0:y=0:w=iw:h=ih:color=red:t=fill:enable='gte(t,0.3)'",
            ]
        command += ["-c:v", "libx264", "-pix_fmt", "yuv420p"]
        if frequency:
            command += ["-c:a", "aac"]
        command.append(str(path))
        subprocess.run(
            command, check=True, capture_output=True,
        )

    def _audio_frequency(self, path, at):
        import array
        samples = subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", str(at), "-i",
             str(path), "-t", "0.2", "-f", "s16le", "-ac", "1", "-ar", "8000", "-"],
            check=True, capture_output=True,
        ).stdout
        values = array.array("h")
        values.frombytes(samples)
        crossings = sum(a <= 0 < b for a, b in zip(values, values[1:]))
        return crossings / (len(values) / 8000)

    def _frame(self, path, at):
        result = subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", str(at), "-i",
             str(path), "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
            check=True, capture_output=True,
        )
        from io import BytesIO
        with Image.open(BytesIO(result.stdout)) as image:
            return image.convert("RGB")

    def test_creates_ordered_video_and_loops_recording_to_audio_duration(self):
        with patch(
            "mks09_videoEditor.videoEditor._render_segment",
            wraps=videoEditor._render_segment,
        ) as render:
            outputs = videoEditor.generate_group_videos(self.groups_filename)
        self.assertEqual(
            [entry.kwargs["ticker"] for entry in render.call_args_list if "ticker" in entry.kwargs],
            ["First news story.\nMore content.", "Second news story."],
        )
        output = self.root / "FinalVideos_sample" / "MaithiliGlobalEnglishNews_Group1.mp4"
        self.assertEqual(outputs, [output])
        ffprobe = shutil.which("ffprobe")
        self.assertIsNotNone(ffprobe)
        greeting, _ = videoEditor._media_info(
            ffprobe, self.root / "AudioGreet_sample" / "Audio_Group1.mp3"
        )
        first_audio, _ = videoEditor._media_info(
            ffprobe, self.root / "Audio_sample" / "Audio_1.mp3"
        )
        second_audio, _ = videoEditor._media_info(
            ffprobe, self.root / "Audio_sample" / "Audio_2.mp3"
        )
        duration, streams = videoEditor._media_info(ffprobe, output)
        self.assertEqual(streams, {"video", "audio"})
        self.assertAlmostEqual(
            duration, greeting + 0.6 + first_audio + 0.6 + second_audio + 0.6,
            delta=0.16,
        )

        intro_pixel = self._frame(output, 0.25).getpixel((160, 50))
        self.assertLess(intro_pixel[0], min(intro_pixel[1:]))
        for at, channel in [
            (greeting + 0.25, 1),
            (greeting + 0.6 + 0.15, 2),
            (greeting + 0.6 + 0.45, 0),
            (greeting + 0.6 + 0.75, 2),
            (greeting + 0.6 + 1.35, 2),
            (greeting + 0.6 + first_audio + 0.25, 1),
        ]:
            with self.subTest(time=at):
                pixel = self._frame(output, at).getpixel((160, 50))
                self.assertEqual(pixel.index(max(pixel)), channel)
        for at, frequency in [
            (0.2, 400),
            (greeting + 0.2, 300),
            (greeting + 0.6 + 0.3, 600),
            (greeting + 0.6 + first_audio + 0.25, 300),
            (greeting + 1.2 + first_audio + 0.3, 700),
            (greeting + 1.2 + first_audio + second_audio + 0.3, 800),
        ]:
            with self.subTest(audio_time=at):
                self.assertAlmostEqual(self._audio_frequency(output, at), frequency, delta=30)
        frame = self._frame(output, greeting + 0.6 + 0.9)
        white_rows = [
            y for y in range(100, 180) for x in range(320)
            if min(frame.getpixel((x, y))) > 180
        ]
        self.assertTrue(white_rows)
        self.assertLessEqual(max(white_rows), 150)

    def test_long_greeting_switches_image_after_seven_seconds_without_restarting_audio(self):
        greeting_audio = self.root / "AudioGreet_sample" / "Audio_Group1.mp3"
        self._audio(greeting_audio, 8.5, 400)
        outputs = videoEditor.generate_group_videos(self.groups_filename)
        output = outputs[0]
        before = self._frame(output, 6.9).getpixel((160, 50))
        after = self._frame(output, 7.0).getpixel((160, 50))
        self.assertLess(before[0], min(before[1:]))
        self.assertGreater(after[0], max(after[1:]))
        for at in (6.8, 7.0, 7.2):
            with self.subTest(time=at):
                self.assertAlmostEqual(self._audio_frequency(output, at), 400, delta=30)

    def test_generates_separate_outputs_for_each_group(self):
        (self.root / self.groups_filename).write_text(
            json.dumps({
                "group1": {"records": ["1 : 00:01"], "headlines": ["First headline"]},
                "group2": {"records": ["2 : 00:01"], "headlines": ["Second headline"]},
            }),
            encoding="utf-8",
        )
        shutil.copyfile(
            self.root / "AudioGreet_sample" / "Audio_Group1.mp3",
            self.root / "AudioGreet_sample" / "Audio_Group2.mp3",
        )
        shutil.copyfile(
            self.root / "ImageGreet_sample" / "Image_Group1.png",
            self.root / "ImageGreet_sample" / "Image_Group2.png",
        )
        outputs = videoEditor.generate_group_videos(self.groups_filename)
        self.assertEqual(
            [path.name for path in outputs],
            ["MaithiliGlobalEnglishNews_Group1.mp4", "MaithiliGlobalEnglishNews_Group2.mp4"],
        )
        self.assertTrue(all(path.is_file() for path in outputs))
        ffprobe = shutil.which("ffprobe")
        self.assertIsNotNone(ffprobe)
        greeting, _ = videoEditor._media_info(
            ffprobe, self.root / "AudioGreet_sample" / "Audio_Group1.mp3"
        )
        for output, record_number in zip(outputs, (1, 2)):
            audio, _ = videoEditor._media_info(
                ffprobe, self.root / "Audio_sample" / f"Audio_{record_number}.mp3"
            )
            duration, _ = videoEditor._media_info(ffprobe, output)
            self.assertAlmostEqual(duration, greeting + 0.6 + audio + 0.6, delta=0.16)

    def test_missing_input_fails_before_creating_output(self):
        (self.root / "Audio_sample" / "Audio_2.mp3").unlink()
        with self.assertRaisesRegex(FileNotFoundError, "Audio_2.mp3"):
            videoEditor.generate_group_videos(self.groups_filename)
        self.assertFalse((self.root / "FinalVideos_sample").exists())

    def test_missing_intro_fails_before_creating_output(self):
        (self.data / "Maithili Global English News Intro.png").unlink()
        with self.assertRaisesRegex(FileNotFoundError, "Intro.png"):
            videoEditor.generate_group_videos(self.groups_filename)
        self.assertFalse((self.root / "FinalVideos_sample").exists())

    def test_render_failure_preserves_existing_output(self):
        folder = self.root / "FinalVideos_sample"
        folder.mkdir()
        output = folder / "MaithiliGlobalEnglishNews_Group1.mp4"
        output.write_bytes(b"existing video")
        with (
            patch("mks09_videoEditor.videoEditor._run", side_effect=RuntimeError("ffmpeg failed")),
            self.assertRaisesRegex(RuntimeError, "ffmpeg failed"),
        ):
            videoEditor.generate_group_videos(self.groups_filename)
        self.assertEqual(output.read_bytes(), b"existing video")
        self.assertEqual(list(folder.iterdir()), [output])


if __name__ == "__main__":
    unittest.main()
