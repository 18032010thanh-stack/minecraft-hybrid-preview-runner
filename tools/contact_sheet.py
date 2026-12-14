#!/usr/bin/env python3
"""Create a labelled overview plus a complete linked gallery of rendered PNGs."""
from __future__ import annotations

import argparse
import html
import math
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from frame_manifest import discover_frames


def sampled_indices(length: int, limit: int) -> list[int]:
    if length <= limit:
        return list(range(length))
    if limit < 2:
        return [0]
    return [round(i * (length - 1) / (limit - 1)) for i in range(limit)]


def make_contact_sheet(directory: Path, output: Path, columns: int = 5,
                       thumb_width: int = 180, max_frames: int = 30,
                       title: str = "Rendered frames", gallery: Path | None = None) -> None:
    frames = sorted(discover_frames(directory).items())
    if not frames:
        raise ValueError(f"No frame PNGs in {directory}")
    if columns < 1 or thumb_width < 20 or max_frames < 1:
        raise ValueError("Invalid contact-sheet dimensions")
    chosen = [frames[i] for i in sampled_indices(len(frames), max_frames)]
    thumb_height = round(thumb_width * 16 / 9)
    pad, header, label = 12, 56, 28
    rows = math.ceil(len(chosen) / columns)
    canvas = Image.new("RGB", (columns * (thumb_width + pad) + pad,
                                header + rows * (thumb_height + label + pad) + pad), "#15191f")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=16)
    title_font = ImageFont.load_default(size=19)
    draw.text((pad, 10), title, fill="#ffffff", font=title_font)
    draw.text((pad, 34), f"Showing {len(chosen)} of {len(frames)} PNGs; full gallery accompanies this sheet.",
              fill="#aeb9c7", font=font)
    for position, (index, path) in enumerate(chosen):
        left = pad + (position % columns) * (thumb_width + pad)
        top = header + (position // columns) * (thumb_height + label + pad)
        with Image.open(path) as source:
            thumb = ImageOps.contain(source.convert("RGB"), (thumb_width, thumb_height), Image.Resampling.LANCZOS)
        canvas.paste(thumb, (left + (thumb_width - thumb.width) // 2,
                            top + (thumb_height - thumb.height) // 2))
        draw.text((left, top + thumb_height + 4), f"{index:06d} | {index / 60:.3f}s", fill="white", font=font)
    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output, "JPEG", quality=92, subsampling=0)
    gallery = gallery or output.with_name("gallery.html")
    gallery.parent.mkdir(parents=True, exist_ok=True)
    cards = []
    for index, path in frames:
        relative = Path(os.path.relpath(path, gallery.parent)).as_posix()
        safe = html.escape(relative, quote=True)
        cards.append(f'<a href="{safe}"><img loading="lazy" src="{safe}" alt="Frame {index:06d}"><span>{index:06d} · {index / 60:.3f}s · PNG</span></a>')
    gallery.write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'
                       + html.escape(title) + '</title><style>body{margin:24px;background:#15191f;color:#fff;font:16px system-ui}main{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:12px}a{color:#dce8ff;text-decoration:none}img{width:100%;display:block}span{display:block;padding:6px}</style><h1>'
                       + html.escape(title) + f'</h1><p>All {len(frames)} original rendered PNGs. Click a frame for full resolution.</p><main>'
                       + ''.join(cards) + '</main></html>', encoding="utf-8")
    print(f"Contact sheet: {output}; gallery: {gallery}; original frames: {len(frames)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--columns", type=int, default=5)
    parser.add_argument("--thumb-width", type=int, default=180)
    parser.add_argument("--max-frames", type=int, default=30)
    parser.add_argument("--title", default="Rendered frames")
    parser.add_argument("--gallery", type=Path)
    args = parser.parse_args()
    make_contact_sheet(args.input, args.output, args.columns, args.thumb_width,
                       args.max_frames, args.title, args.gallery)


if __name__ == "__main__":
    main()
