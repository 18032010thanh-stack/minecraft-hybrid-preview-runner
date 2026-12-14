#!/usr/bin/env python3
"""Validate rendered PNGs and record their global frame identities."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import subprocess

from PIL import Image

FRAME_NAME = re.compile(r"^(\d{6})\.png$")


def discover_frames(directory: Path) -> dict[int, Path]:
    frames: dict[int, Path] = {}
    for path in sorted(directory.rglob("*.png")):
        match = FRAME_NAME.fullmatch(path.name)
        if match is None:
            continue
        index = int(match.group(1))
        if index in frames:
            raise ValueError(f"Duplicate global frame {index}: {frames[index]} and {path}")
        frames[index] = path
    return frames


def validate_coverage(actual: set[int], expected: set[int]) -> None:
    missing, extra = sorted(expected - actual), sorted(actual - expected)
    if missing or extra:
        raise ValueError(f"Frame coverage mismatch: missing={missing[:20]}, extra={extra[:20]}")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def package_version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def build_manifest(directory: Path, expected: list[int] | None = None,
                   width: int | None = 1080, height: int | None = 1920,
                   fps: int = 60) -> dict:
    frames = discover_frames(directory)
    if not frames:
        raise ValueError(f"No six-digit PNG frames found below {directory}")
    if expected is not None:
        validate_coverage(set(frames), set(expected))
    dimensions = None
    records = []
    for index, path in sorted(frames.items()):
        with Image.open(path) as im:
            size = im.size
            if im.format != "PNG":
                raise ValueError(f"Expected PNG: {path}")
            im.verify()
        if dimensions is None:
            dimensions = size
        if size != dimensions:
            raise ValueError(f"Mixed dimensions: {path} is {size}, expected {dimensions}")
        if width is not None and height is not None and size != (width, height):
            raise ValueError(f"Wrong frame dimensions: {path} is {size}, expected {(width, height)}")
        records.append({"frame": index, "time_seconds": index / fps,
                        "file": path.relative_to(directory).as_posix(),
                        "bytes": path.stat().st_size, "sha256": sha256(path)})
    try:
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        head = None
    return {"schema": 1, "frame_indexing": "global, zero-based", "fps": fps,
            "frame_count": len(records), "first_frame": records[0]["frame"],
            "last_frame": records[-1]["frame"], "width": dimensions[0],
            "height": dimensions[1], "git_sha": head,
            "run_id": os.environ.get("GITHUB_RUN_ID"),
            "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
            "job": os.environ.get("GITHUB_JOB"),
            "runtime": {"python": platform.python_version(),
                        "platform": platform.platform(),
                        "runner_image": os.environ.get("ImageVersion"),
                        "skia-python": package_version("skia-python"),
                        "Pillow": package_version("Pillow"),
                        "numpy": package_version("numpy")},
            "frames": records}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--frames", help="Comma-separated global frame indices")
    parser.add_argument("--start", type=int)
    parser.add_argument("--end", type=int, help="Exclusive end")
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    args = parser.parse_args()
    expected = None
    if args.frames:
        expected = [int(item) for item in args.frames.split(",")]
    elif args.start is not None and args.end is not None:
        expected = list(range(args.start, args.end))
    elif args.start is not None or args.end is not None:
        parser.error("--start and --end must be supplied together")
    result = build_manifest(args.input, expected, args.width, args.height)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("frame_count", "first_frame", "last_frame", "width", "height")}))


if __name__ == "__main__":
    main()
