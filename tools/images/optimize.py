"""Convert PNG, JPEG, and GIF images to WebP files that fit the site's image budget.

Each image gets a .webp file next to it. The long edge shrinks to at most 1600 px and never grows.
Quality starts at 82 and steps down by 2 until the file is under --max-kib, 180 KiB by default.
Transparency and XMP metadata, such as a "made with AI" label, carry over. EXIF rotation is
applied to the pixels, and other EXIF data, such as a GPS position, is dropped. Animated images
fail, because a still WebP would drop the animation. The original stays, so delete it once every
link points at the .webp file. A rerun skips an image whose .webp file is newer, so delete the
.webp file to convert it again.

Usage:
    python tools/images/optimize.py [--max-kib 180] PATH [PATH ...]
    python tools/images/optimize.py docs/images docs/diagrams
"""

from __future__ import annotations

import argparse
import io
import os
import sys
from pathlib import Path

from PIL import Image, ImageOps

SOURCE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif"}
MAX_EDGE = 1600
QUALITIES = range(82, 0, -2)


def kib(size: int) -> str:
    return f"{size / 1024:,.1f} KiB"


def sources(paths: list[Path]) -> list[Path]:
    files = [file for path in paths for file in (sorted(path.rglob("*")) if path.is_dir() else [path])]
    return [file for file in files if file.is_file() and file.suffix.lower() in SOURCE_SUFFIXES]


def encode(source: Path, max_bytes: int) -> tuple[bytes, int, tuple[int, int]]:
    """The WebP bytes at the highest quality step under max_bytes, that quality, and the new size."""
    with Image.open(source) as original:
        if getattr(original, "is_animated", False):
            raise ValueError(f"{source.as_posix()} is animated. Use a video, or export one frame as PNG.")
        alpha = original.mode in ("RGBA", "LA", "PA") or "transparency" in original.info
        image = ImageOps.exif_transpose(original).convert("RGBA" if alpha else "RGB")
    image.thumbnail((MAX_EDGE, MAX_EDGE), Image.Resampling.LANCZOS, reducing_gap=None)
    for quality in QUALITIES:
        buffer = io.BytesIO()
        image.save(buffer, "WEBP", quality=quality, method=6, xmp=image.info.get("xmp", ""))
        if buffer.tell() < max_bytes:
            return buffer.getvalue(), quality, image.size
    raise ValueError(f"{source.as_posix()} stays over {kib(max_bytes)} even at quality {quality}.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert PNG, JPEG, and GIF images to WebP.")
    parser.add_argument("paths", nargs="+", type=Path, help="image files, or directories to search")
    parser.add_argument("--max-kib", type=int, default=180, help="size cap for each .webp file, in KiB")
    args = parser.parse_args()
    if missing := [path.as_posix() for path in args.paths if not path.exists()]:
        parser.error(f"no such file or directory: {', '.join(missing)}")
    failed = 0
    for source in sources(args.paths):
        target = source.with_suffix(".webp")
        if target.exists() and target.stat().st_mtime >= source.stat().st_mtime:
            print(f"up to date  {target.as_posix()}")
            continue
        try:
            data, quality, (width, height) = encode(source, args.max_kib * 1024)
        except ValueError as error:
            print(f"FAILED  {error}")
            failed += 1
            continue
        temp = target.with_name(target.name + ".tmp")
        temp.write_bytes(data)
        os.replace(temp, target)
        old, new = kib(source.stat().st_size), kib(len(data))
        print(f"{old:>12} -> {new:>10}  q{quality:<3} {width}x{height}  {target.as_posix()}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
