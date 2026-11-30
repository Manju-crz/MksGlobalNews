"""
PNG Image Compressor

Compresses a PNG image to a user-specified maximum file size.

Requirements:
    pip install Pillow
"""

from PIL import Image
from pathlib import Path
import os
import argparse


def compress_png(
    input_file: str,
    target_size_mb: float,
    output_file: str = None
) -> str:
    """
    Compress a PNG image to approximately the requested target size.

    Parameters:
        input_file     : Path to the input PNG file.
        target_size_mb : Maximum desired file size in MB (e.g., 2.0 for 2MB).
        output_file    : Path for the compressed PNG file (required).

    Returns:
        Path of the compressed image.
    """

    input_path = Path(input_file)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Input image not found: {input_path}"
        )

    if input_path.suffix.lower() != ".png":
        raise ValueError("Input file must be a PNG image.")

    if target_size_mb <= 0:
        raise ValueError("Target size must be greater than 0 MB.")

    if output_file is None:
        raise ValueError("Output file path is required.")

    target_size_bytes = target_size_mb * 1024 * 1024  # Convert MB to bytes
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Check if input file is already within target size
    input_size_bytes = input_path.stat().st_size
    input_size_mb = input_size_bytes / (1024 * 1024)

    print(f"Input file      : {input_path}")
    print(f"Original size   : {input_size_mb:.2f} MB")
    print(f"Target size     : {target_size_mb} MB")

    if input_size_bytes <= target_size_bytes:
        print("Input file is already within target size. No compression needed.")
        
        # Copy input file to output location
        import shutil
        shutil.copy2(input_path, output_path)
        
        print(f"File copied to    : {output_path}")
        return str(output_path)

    # Open image for compression
    image = Image.open(input_path)
    print(f"Image dimensions: {image.width} x {image.height}")

    # Convert modes that can cause unnecessarily large PNGs
    if image.mode not in ("RGB", "RGBA", "L", "P"):
        image = image.convert("RGBA")

    # ---------------------------------------------------------
    # First attempt: Pillow's maximum PNG compression
    # ---------------------------------------------------------
    image.save(
        output_file,
        format="PNG",
        optimize=True,
        compress_level=9
    )

    current_size = output_path.stat().st_size

    print(
        f"Initial compressed size: "
        f"{current_size / (1024 * 1024):.2f} MB"
    )

    # If already within target, we're done
    if current_size <= target_size_bytes:
        print("Target size achieved.")
        return str(output_path)

    # ---------------------------------------------------------
    # PNG itself is lossless.
    #
    # Therefore, if maximum lossless compression is still
    # larger than the target, we progressively reduce the
    # image dimensions.
    # ---------------------------------------------------------

    original_width = image.width
    original_height = image.height

    # Try progressively smaller dimensions
    scale_factors = [
        0.95,
        0.90,
        0.85,
        0.80,
        0.75,
        0.70,
        0.65,
        0.60,
        0.55,
        0.50,
        0.45,
        0.40,
        0.35,
        0.30,
        0.25
    ]

    best_size = current_size
    best_dimensions = (original_width, original_height)

    for scale in scale_factors:

        new_width = max(1, int(original_width * scale))
        new_height = max(1, int(original_height * scale))

        resized_image = image.resize(
            (new_width, new_height),
            Image.Resampling.LANCZOS
        )

        resized_image.save(
            output_file,
            format="PNG",
            optimize=True,
            compress_level=9
        )

        current_size = output_path.stat().st_size

        print(
            f"Trying {new_width}x{new_height} -> "
            f"{current_size / (1024 * 1024):.2f} MB"
        )

        # Keep track of smallest result
        if current_size < best_size:
            best_size = current_size
            best_dimensions = (new_width, new_height)

        # Target achieved
        if current_size <= target_size_bytes:
            print("\nTarget size achieved.")
            print(f"Final size      : {current_size / (1024 * 1024):.2f} MB")
            print(f"Final dimensions: {new_width} x {new_height}")
            print(f"Output file     : {output_path}")

            return str(output_path)

    # ---------------------------------------------------------
    # Target could not be reached
    # ---------------------------------------------------------

    print("\nWARNING: Target size could not be achieved.")
    print(f"Best size       : {best_size / (1024 * 1024):.2f} MB")
    print(
        f"Best dimensions : "
        f"{best_dimensions[0]} x {best_dimensions[1]}"
    )
    print(f"Output file     : {output_path}")

    return str(output_path)


def main():
    parser = argparse.ArgumentParser(
        description="Compress a PNG image to a target file size."
    )

    parser.add_argument(
        "input_file",
        help="Input PNG file"
    )

    parser.add_argument(
        "-o",
        "--output",
        required=True,
        help="Output PNG file (required)"
    )

    parser.add_argument(
        "-s",
        "--size",
        type=float,
        required=True,
        help="Target maximum size in MB (e.g., 2.0 for 2MB)"
    )

    args = parser.parse_args()

    compress_png(
        input_file=args.input_file,
        target_size_mb=args.size,
        output_file=args.output
    )


# Test the compression functionality
if __name__ == "__main__":
    import sys
    
    # Check if command-line arguments were provided
    if len(sys.argv) > 1:
        # Run the argparse-based main function
        main()
    else:
        # Run the test case when no arguments provided
        test_input = r"C:\DATA\VS_Code_Notes\MksGlobalNews\dumps\generated_images\2026_09_22_01_21_Group1.png"
        test_output = r"C:\DATA\VS_Code_Notes\MksGlobalNews\dumps\generated_images\2026_09_22_01_21_Group1_compressed.png"
        test_target_size = 2.0  # 2 MB
        
        print("=" * 80)
        print("TESTING PNG COMPRESSION")
        print("=" * 80)
        
        try:
            result = compress_png(
                input_file=test_input,
                target_size_mb=test_target_size,
                output_file=test_output
            )
            print(f"\n✅ Compression completed successfully!")
            print(f"Output file: {result}")
        except Exception as e:
            print(f"\n❌ Compression failed: {e}")


if __name__ == "__main__":
    main()
