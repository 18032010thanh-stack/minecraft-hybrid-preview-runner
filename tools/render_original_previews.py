"""Blender entry point for two original preview clips and their source snapshots."""

import argparse
import json
import os
import sys
from pathlib import Path
from time import perf_counter

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.ideas.original.preview_bridge import Bridge
from src.ideas.original.preview_receipt import Receipt

SPEC = json.loads((ROOT/"specs/original_preview_pair.json").read_text(encoding="utf-8"))


def create(video):
    production = {"A": Receipt, "B": Bridge}[video](*SPEC["size"], SPEC["fps"])
    scene = production.scene
    scene.frame_start = 1
    scene.frame_end = SPEC["videos"][video]["frames"]
    scene.render.use_file_extension = False
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 12
    for start, _, description in SPEC["videos"][video]["shots"]:
        scene.timeline_markers.new(description.split(".")[0], frame=start+1)
    return production


def open_editable(video):
    """Run from Blender's Python console to scrub the original semantic rig."""
    production = create(video)

    def preview_frame(scene, _depsgraph=None):
        production.update((scene.frame_current-1)/SPEC["fps"])

    handlers = bpy.app.handlers.frame_change_pre
    handlers[:] = [handler for handler in handlers if handler.__name__ != "preview_frame"]
    handlers.append(preview_frame)
    production.scene.frame_set(1)
    return production


def render(video, dest, mode, start=None, end=None, stills=None):
    spec = SPEC["videos"][video]
    started = perf_counter()
    production = create(video)
    scene = production.scene
    production.update(0)
    build_sec = perf_counter()-started
    output = dest/f"frames-{video}"
    output.mkdir(parents=True, exist_ok=True)
    canary = list(range(spec["canary"][0], spec["canary"][1]+1))
    canary_set = set(canary)
    remaining = [i for i in range(spec["frames"]) if i not in canary_set]
    ranges = {"canary": [("canary", canary)], "full": [("full", range(spec["frames"]))],
              "both": [("canary", canary), ("production", remaining)]}[mode]
    if start is not None:
        if not 0 <= start <= end < spec["frames"]:
            raise ValueError("Requested shard is outside the preview")
        ranges = [("shard", range(start, end+1))]
    if stills is not None:
        if start is not None or not stills or len(stills) > 16 or len(set(stills)) != len(stills):
            raise ValueError("A still batch needs up to sixteen distinct frames")
        if any(not 0 <= frame < spec["frames"] for frame in stills):
            raise ValueError("Requested still is outside the preview")
        ranges = [("stills", stills)]
    if stills is None and mode != "canary" and start in (None, 0):
        bpy.ops.file.pack_all()
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(dest/(spec["file"]+".blend")))
    receipt = {"video": video, "build_sec": build_sec, "engine": scene.render.engine,
               "fps": SPEC["fps"], "size": SPEC["size"], "stages": {}, "frames": []}
    for label, frame_numbers in ranges:
        stage_start = perf_counter()
        for i in frame_numbers:
            path = output/f"{i:05}.png"
            frame_start = perf_counter()
            scene.frame_set(i+1)
            production.update(i/SPEC["fps"])
            scene.render.filepath = str(path.with_suffix(".partial.png"))
            bpy.ops.render.render(write_still=True)
            if not Path(scene.render.filepath).is_file():
                raise RuntimeError(f"Blender produced no output for {video} frame {i}")
            os.replace(scene.render.filepath, path)
            receipt["frames"].append({"index": i, "seconds": round(perf_counter()-frame_start, 4),
                                      "bytes": path.stat().st_size})
        receipt["stages"][label] = {"seconds": perf_counter()-stage_start, "frames": len(frame_numbers)}
        (dest/f"render-{video}.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("video", choices=("A", "B"))
    parser.add_argument("dest", type=Path)
    parser.add_argument("--mode", choices=("canary", "full", "both"), default="both")
    parser.add_argument("--start", type=int)
    parser.add_argument("--end", type=int)
    parser.add_argument("--stills", type=lambda value: tuple(int(item) for item in value.split(",")))
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    args.dest = args.dest.resolve()
    args.dest.mkdir(parents=True, exist_ok=True)
    if (args.start is None) != (args.end is None):
        parser.error("--start and --end must be supplied together")
    render(args.video, args.dest, args.mode, args.start, args.end, args.stills)


if __name__ == "__main__":
    main()
