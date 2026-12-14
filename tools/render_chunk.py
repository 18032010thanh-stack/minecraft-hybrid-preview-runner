#!/usr/bin/env python3
"""Render one half-open global frame chunk and prepare its immediate artifact."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

from contact_sheet import make_contact_sheet
from frame_manifest import build_manifest


def chunk_range(start: int, end: int, chunk: int, size: int) -> tuple[int, int]:
    if not (0 <= start < end <= 3000) or chunk < 0 or size < 1:
        raise ValueError("Invalid frame range/chunk")
    first = start + chunk * size
    last = min(first + size, end)
    if first >= end:
        raise ValueError("Chunk starts after the shard's last frame")
    return first, last


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=int, required=True)
    parser.add_argument("--end", type=int, required=True)
    parser.add_argument("--chunk", type=int, required=True)
    parser.add_argument("--chunk-size", type=int, default=150)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--renderer", default="render_ep02.py", choices=["render_ep02.py","render_ep02_park.py"])
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    first, last = chunk_range(args.start, args.end, args.chunk, args.chunk_size)
    command = [sys.executable, args.renderer, "--start", str(first), "--end", str(last),
               "--output", str(args.output), "--scale", str(args.scale)]
    if args.dry_run:
        print(json.dumps({"start": first, "end_exclusive": last, "count": last-first, "command": command}))
        return
    args.output.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    subprocess.run(command, check=True)
    elapsed = time.monotonic() - started
    manifest = build_manifest(args.output, list(range(first, last)),
                              round(1080 * args.scale), round(1920 * args.scale))
    manifest["render_elapsed_seconds"] = elapsed
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    make_contact_sheet(args.output, args.output / "contact.jpg",
                       title=f"Frames {first:06d}–{last - 1:06d}")
    print(json.dumps({"start": first, "end_exclusive": last, "frame_count": last-first,
                      "render_elapsed_seconds": elapsed, "artifact_directory": str(args.output)}))


if __name__ == "__main__":
    main()
