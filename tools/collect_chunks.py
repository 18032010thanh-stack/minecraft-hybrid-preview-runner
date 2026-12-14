#!/usr/bin/env python3
"""Select complete chunks from the latest attempt while reusing earlier successes."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil


def select_latest(candidates: list[tuple[Path, dict]]) -> list[tuple[Path, dict]]:
    selected: dict[tuple[int, int], tuple[Path, dict]] = {}
    identities = set()
    for path, receipt in candidates:
        first, last = int(receipt["first_frame"]), int(receipt["last_frame"])
        if last < first or int(receipt["frame_count"]) != last - first + 1:
            raise ValueError(f"Invalid contiguous chunk receipt: {path}")
        if len(receipt.get("frames", [])) != receipt["frame_count"]:
            raise ValueError(f"Receipt frame list is incomplete: {path}")
        identity = (receipt.get("git_sha"), receipt.get("fps"), receipt.get("width"), receipt.get("height"))
        identities.add(identity)
        key = (first, last)
        attempt = int(receipt.get("run_attempt") or 1)
        current = selected.get(key)
        if current is None or attempt > int(current[1].get("run_attempt") or 1):
            selected[key] = (path, receipt)
        elif attempt == int(current[1].get("run_attempt") or 1):
            if receipt["frames"] != current[1]["frames"]:
                raise ValueError(f"Conflicting chunks for the same range/attempt: {path}")
    if len(identities) != 1:
        raise ValueError(f"Incompatible chunk inputs: {identities}")
    return [selected[key] for key in sorted(selected)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    candidates = [(path, json.loads(path.read_text(encoding="utf-8")))
                  for path in args.input.rglob("manifest.json")]
    if not candidates:
        raise SystemExit("No uploaded chunk manifests found")
    selected = select_latest(candidates)
    if args.output.exists() and any(args.output.iterdir()):
        raise SystemExit("Selection output must be empty to avoid stale frames")
    args.output.mkdir(parents=True, exist_ok=True)
    report = []
    for manifest_path, receipt in selected:
        chunk = args.output / f"chunk-{receipt['first_frame']:06d}-{receipt['last_frame']:06d}"
        chunk.mkdir()
        for item in receipt["frames"]:
            source = (manifest_path.parent / item["file"]).resolve()
            if not source.is_relative_to(manifest_path.parent.resolve()):
                raise ValueError(f"Frame path escapes artifact: {source}")
            target = chunk / item["file"]
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(source, target)
            except OSError:
                shutil.copyfile(source, target)
        (chunk / "manifest.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        report.append({"first_frame": receipt["first_frame"], "last_frame": receipt["last_frame"],
                       "run_attempt": receipt.get("run_attempt"), "source": str(manifest_path)})
    (args.output / "selected_chunks.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"chunks_selected": len(selected), "candidates": len(candidates)}))


if __name__ == "__main__":
    main()
