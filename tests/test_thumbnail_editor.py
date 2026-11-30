import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

from util.thumbnailEditor import create_thumbnail


class ThumbnailEditorTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.background = self.root / "background.png"
        self.overlay = self.root / "overlay.png"
        self.output = self.root / "output" / "thumbnail.png"

    def test_scales_and_positions_overlay_without_distorting_it(self):
        Image.new("RGB", (1000, 600), "blue").save(self.background)
        Image.new("RGBA", (800, 400), "red").save(self.overlay)

        self.assertEqual(create_thumbnail(self.background, self.overlay, self.output), self.output)

        with Image.open(self.output) as result:
            self.assertEqual(result.size, (1000, 600))
            self.assertEqual(result.getpixel((20, 476)), (255, 0, 0, 255))
            self.assertEqual(result.getpixel((244, 587)), (255, 0, 0, 255))
            for point in ((19, 476), (245, 476), (20, 475), (20, 588)):
                self.assertEqual(result.getpixel(point), (0, 0, 255, 255))

    def test_alpha_overlay_and_jpeg_output(self):
        Image.new("RGBA", (100, 100), (0, 0, 255, 255)).save(self.background)
        Image.new("RGBA", (10, 10), (255, 0, 0, 128)).save(self.overlay)

        create_thumbnail(self.background, self.overlay, self.output)
        with Image.open(self.output) as result:
            self.assertEqual(result.getpixel((2, 83)), (128, 0, 127, 255))
            self.assertEqual(result.getpixel((16, 97)), (128, 0, 127, 255))
            self.assertEqual(result.getpixel((17, 83)), (0, 0, 255, 255))

        jpeg = self.root / "thumbnail.jpg"
        create_thumbnail(self.background, self.overlay, jpeg)
        with Image.open(jpeg) as result:
            self.assertEqual(result.format, "JPEG")
            self.assertEqual(result.size, (100, 100))

    def test_portrait_overlay_is_limited_by_background_height(self):
        Image.new("RGB", (1000, 600), "blue").save(self.background)
        Image.new("RGB", (200, 800), "red").save(self.overlay)

        create_thumbnail(self.background, self.overlay, self.output)

        with Image.open(self.output) as result:
            self.assertEqual(result.getpixel((20, 453)), (255, 0, 0, 255))
            self.assertEqual(result.getpixel((20, 587)), (255, 0, 0, 255))
            self.assertEqual(result.getpixel((20, 452)), (0, 0, 255, 255))
            self.assertEqual(result.getpixel((20, 588)), (0, 0, 255, 255))

    def test_jpeg_flattens_transparent_background_to_white(self):
        Image.new("RGBA", (100, 100), (0, 0, 0, 0)).save(self.background)
        Image.new("RGB", (10, 10), "red").save(self.overlay)
        jpeg = self.root / "thumbnail.jpg"

        create_thumbnail(self.background, self.overlay, jpeg)

        with Image.open(jpeg) as result:
            self.assertEqual(result.getpixel((50, 50)), (255, 255, 255))

    def test_title_is_wrapped_and_highlighted_without_hiding_banner(self):
        Image.new("RGB", (640, 360), "blue").save(self.background)
        Image.new("RGB", (100, 100), "red").save(self.overlay)
        title = "A Long Headline With Important News And AnExtraordinarilyLongUnbrokenWord"
        original_draw = ImageDraw.ImageDraw.multiline_text

        with patch.object(ImageDraw.ImageDraw, "multiline_text", autospec=True,
                          side_effect=original_draw) as draw_text:
            create_thumbnail(self.background, self.overlay, self.output, title=title)

        rendered_text = draw_text.call_args.args[2]
        self.assertEqual("".join(rendered_text.split()), "".join(title.split()))
        self.assertIn("\n", rendered_text)
        with Image.open(self.output) as result:
            self.assertEqual(result.getpixel((12, 299)), (255, 0, 0, 255))
            center = result.crop((64, 97, 576, 263))
            self.assertGreater(sum(1 for r, g, b, _ in center.getdata() if r > 200 and g > 200 and b > 200), 0)
            self.assertNotEqual(result.getpixel((320, 180)), (0, 0, 255, 255))

    def test_empty_title_is_rejected(self):
        Image.new("RGB", (200, 100), "blue").save(self.background)
        Image.new("RGB", (20, 20), "red").save(self.overlay)
        with self.assertRaisesRegex(ValueError, "title must not be empty"):
            create_thumbnail(self.background, self.overlay, self.output, title=" ")
        self.assertFalse(self.output.exists())

    def test_exif_orientation_is_applied_to_background(self):
        exif = Image.Exif()
        exif[274] = 6
        background = self.root / "background.jpg"
        Image.new("RGB", (40, 20), "blue").save(background, exif=exif)
        Image.new("RGB", (5, 5), "red").save(self.overlay)

        create_thumbnail(background, self.overlay, self.output)

        with Image.open(self.output) as result:
            self.assertEqual(result.size, (20, 40))

    def test_rejects_input_overwrites_and_missing_images(self):
        Image.new("RGB", (100, 100), "blue").save(self.background)
        Image.new("RGB", (20, 20), "red").save(self.overlay)
        with self.assertRaisesRegex(ValueError, "must not overwrite"):
            create_thumbnail(self.background, self.overlay, self.background)
        with self.assertRaisesRegex(ValueError, "PNG or JPEG"):
            create_thumbnail(self.background, self.overlay, self.root / "output.gif")
        with self.assertRaises(FileNotFoundError):
            create_thumbnail(self.background, self.root / "missing.png", self.output)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
