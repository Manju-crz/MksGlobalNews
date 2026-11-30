"""Create a thumbnail by placing a small image over a background."""

import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

FONT_PATH = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "arialbd.ttf"


def _draw_title(image: Image.Image, title: str) -> None:
    words = title.split()
    if not words:
        raise ValueError("Thumbnail title must not be empty")

    width, height = image.size
    padding = max(1, int(min(width, height) * 0.02))
    max_width = int(width * 0.84) - 2 * padding
    max_height = int(height * 0.46) - 2 * padding
    if max_width < 1 or max_height < 1:
        raise ValueError("Image is too small to display a thumbnail title")

    layer = Image.new("RGBA", image.size)
    draw = ImageDraw.Draw(layer)
    max_font_size = max(1, int(min(width * 0.09, height * 0.14)))
    for font_size in range(max_font_size, 0, -1):
        font = ImageFont.truetype(str(FONT_PATH), font_size)
        lines: list[str] = []
        current = ""
        for word in words:
            if current and draw.textlength(f"{current} {word}", font=font) <= max_width:
                current += f" {word}"
                continue
            if current:
                lines.append(current)
                current = ""
            for character in word:
                if draw.textlength(current + character, font=font) > max_width:
                    if not current:
                        break
                    lines.append(current)
                    current = character
                else:
                    current += character
            else:
                continue
            break
        else:
            if current:
                lines.append(current)
            text = "\n".join(lines)
            spacing = max(1, font_size // 5)
            left, top, right, bottom = draw.multiline_textbbox(
                (0, 0), text, font=font, spacing=spacing, align="center"
            )
            text_width, text_height = right - left, bottom - top
            if text_width <= max_width and text_height <= max_height:
                x = (width - text_width) / 2
                y = (height - text_height) / 2
                draw.rounded_rectangle(
                    (x - padding, y - padding, x + text_width + padding, y + text_height + padding),
                    radius=padding,
                    fill=(0, 0, 0, 220),
                    outline=(255, 215, 0, 255),
                    width=max(1, padding // 5),
                )
                draw.multiline_text(
                    (x - left, y - top), text, font=font, fill="white",
                    spacing=spacing, align="center",
                )
                image.alpha_composite(layer)
                return
    raise ValueError("Thumbnail title does not fit within the image")


def create_thumbnail(
    background_image: str | Path, overlay_image: str | Path, output_file: str | Path,
    *, title: str | None = None,
) -> Path:
    """Save a collage with the overlay inset at the bottom left.

    The overlay is 50% larger than the original 15%-maximum sizing. The left
    and bottom insets are 2% of the respective background dimensions.
    PNG preserves transparency; JPEG uses a white background for transparency.
    When provided, title is centered in a highlighted box.
    """
    background_path = Path(background_image)
    overlay_path = Path(overlay_image)
    output_path = Path(output_file)
    if output_path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
        raise ValueError("Thumbnail output must be a PNG or JPEG file")
    for source in (background_path, overlay_path):
        if output_path.resolve() == source.resolve() or (
            output_path.exists() and source.exists() and output_path.samefile(source)
        ):
            raise ValueError("Thumbnail output must not overwrite an input image")

    with Image.open(background_path) as source:
        background = ImageOps.exif_transpose(source).convert("RGBA")
    with Image.open(overlay_path) as source:
        overlay = ImageOps.exif_transpose(source).convert("RGBA")

    width, height = background.size
    if title is not None:
        _draw_title(background, title)
    original_size = overlay.copy()
    original_size.thumbnail(
        (max(1, int(width * 0.15)), max(1, int(height * 0.15))),
        Image.Resampling.LANCZOS,
    )
    x = int(width * 0.02)
    bottom_inset = int(height * 0.02)
    overlay = overlay.resize(
        (max(1, round(original_size.width * 1.5)),
         max(1, round(original_size.height * 1.5))),
        Image.Resampling.LANCZOS,
    )
    overlay.thumbnail((width - x, height - bottom_inset), Image.Resampling.LANCZOS)
    y = height - bottom_inset - overlay.height
    background.alpha_composite(overlay, dest=(x, y))

    if output_path.suffix.lower() in {".jpg", ".jpeg"}:
        flattened = Image.new("RGB", background.size, "white")
        flattened.paste(background, mask=background.getchannel("A"))
        background = flattened
    output_path.parent.mkdir(parents=True, exist_ok=True)
    background.save(output_path)
    return output_path
