#!/usr/bin/env python3
"""Encode a validated contiguous PNG sequence with FFmpeg; audio is optional."""
from __future__ import annotations

import argparse
from fractions import Fraction
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from frame_manifest import build_manifest, discover_frames, sha256


def video_command(sequence: Path, output: Path, count: int, fps: int,
                  audio: Path | None, audio_start: float, crf: int,
                  preset: str) -> list[str]:
    command = ["ffmpeg", "-hide_banner", "-loglevel", "warning", "-y",
               "-framerate", str(fps), "-start_number", "0",
               "-i", str(sequence / "%06d.png")]
    if audio is not None:
        command.extend(["-ss", f"{audio_start:.9f}", "-i", str(audio),
                        "-map", "0:v:0", "-map", "1:a:0",
                        "-af", f"apad,atrim=duration={count / fps:.9f}",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000"])
    else:
        command.extend(["-map", "0:v:0", "-an"])
    command.extend(["-frames:v", str(count), "-r", str(fps),
                    "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
                    "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
                    "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-colorspace", "bt709", "-color_range", "tv",
                    "-movflags", "+faststart", str(output)])
    return command


def check_received_manifests(directory: Path, actual: dict) -> None:
    by_path = {(directory / item["file"]).resolve(): item for item in actual["frames"]}
    covered: set[Path] = set()
    identities = set()
    for manifest_path in sorted(directory.rglob("manifest.json")):
        receipt = json.loads(manifest_path.read_text(encoding="utf-8"))
        identities.add((receipt.get("git_sha"), receipt.get("fps"),
                        receipt.get("width"), receipt.get("height")))
        for item in receipt.get("frames", []):
            path = (manifest_path.parent / item["file"]).resolve()
            if path not in by_path:
                raise ValueError(f"Manifest references an unexpected/missing PNG: {path}")
            if path in covered:
                raise ValueError(f"Two manifests claim the same PNG: {path}")
            observed = by_path[path]
            if (item["frame"], item["sha256"], item["bytes"]) != (observed["frame"], observed["sha256"], observed["bytes"]):
                raise ValueError(f"Frame digest/identity mismatch: {path}")
            covered.add(path)
    if covered != set(by_path):
        raise ValueError(f"PNG manifest coverage mismatch: {len(covered)} of {len(by_path)} covered")
    if len(identities) != 1:
        raise ValueError(f"Mixed source/render identities: {identities}")
    identity = next(iter(identities))
    if actual.get("git_sha") and identity[0] != actual["git_sha"]:
        raise ValueError("Received frames do not match this checkout's commit")


def inspect_video(path: Path, count: int, fps: int, width: int, height: int) -> dict:
    result = subprocess.run(["ffprobe", "-v", "error", "-count_frames",
                             "-show_entries", "stream=codec_type,width,height,avg_frame_rate,nb_read_frames,nb_frames,duration:format=duration,size",
                             "-of", "json", str(path)], text=True, capture_output=True, check=True)
    probe = json.loads(result.stdout)
    videos = [s for s in probe.get("streams", []) if s.get("codec_type") == "video"]
    if len(videos) != 1:
        raise ValueError("Output does not contain exactly one video stream")
    stream = videos[0]
    if int(stream.get("nb_read_frames", -1)) != count:
        raise ValueError(f"Decoded frame count mismatch: {stream}")
    if (stream.get("width"), stream.get("height")) != (width, height):
        raise ValueError(f"Output dimensions mismatch: {stream}")
    if Fraction(stream["avg_frame_rate"]) != fps:
        raise ValueError(f"Output frame rate mismatch: {stream}")
    return probe


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--end", type=int, default=3000, help="Exclusive end frame")
    parser.add_argument("--fps", type=int, default=60)
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--audio", type=Path)
    parser.add_argument("--audio-start", type=float, default=0.0)
    parser.add_argument("--crf", type=int, default=18)
    parser.add_argument("--preset", choices=["veryfast", "fast", "medium", "slow"], default="medium")
    parser.add_argument("--require-manifests", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="Print numeric/command plan; do not read or encode media")
    args = parser.parse_args()
    if not (0 <= args.start < args.end <= 3000) or args.fps <= 0:
        parser.error("Invalid frame range or FPS")
    count = args.end - args.start
    if args.dry_run:
        print(json.dumps({"start": args.start, "end_exclusive": args.end,
                          "frame_count": count, "duration": count / args.fps,
                          "command": video_command(Path("SEQUENCE"), args.output, count, args.fps,
                                                   args.audio, args.audio_start, args.crf, args.preset)}, indent=2))
        return
    if args.audio and not args.audio.is_file():
        parser.error(f"Audio file missing: {args.audio}")
    manifest = build_manifest(args.frames, list(range(args.start, args.end)), args.width, args.height, args.fps)
    if args.require_manifests:
        check_received_manifests(args.frames, manifest)
    frames = discover_frames(args.frames)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="xa-don-sequence-", dir=args.output.parent) as temp:
        sequence = Path(temp)
        for local_index, global_index in enumerate(range(args.start, args.end)):
            source, target = frames[global_index].resolve(), sequence / f"{local_index:06d}.png"
            try:
                os.link(source, target)
            except OSError:
                shutil.copyfile(source, target)
        subprocess.run(video_command(sequence, args.output, count, args.fps,
                                     args.audio, args.audio_start, args.crf, args.preset), check=True)
    probe = inspect_video(args.output, count, args.fps, args.width, args.height)
    manifest["audio"] = str(args.audio) if args.audio else None
    manifest["audio_start"] = args.audio_start if args.audio else None
    manifest["video_sha256"] = sha256(args.output)
    manifest["ffprobe"] = probe
    manifest["ffmpeg_version"] = subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0]
    args.output.with_suffix(".json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"video": str(args.output), "frame_count": count,
                      "duration_seconds": count / args.fps, "audio": bool(args.audio),
                      "decoded": True, "sha256": manifest["video_sha256"]}))


if __name__ == "__main__":
    main()
