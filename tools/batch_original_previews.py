"""Use Render Control V2 to plan independent preview shards and join verified media."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import perf_counter

from PIL import Image
from package_original_previews import ROOT, SPEC, FPS, command, digest, foley, probe

sys.path.insert(0, str(ROOT))
from render_control import renderctl

SCENE = {"A": "receipt", "B": "bridge"}
CODE = ("src/common/native_contours.py", "src/ideas/native.py", "src/ideas/original/rig.py",
        "src/ideas/original/motion.py", "src/ideas/original/preview_costumes.py", "tools/render_original_previews.py",
        "tools/package_original_previews.py", "tools/batch_original_previews.py",
        "specs/original_preview_pair.json", "runtime.json")


def make_batches():
    manifest = ROOT/".preview-renderctl.json"
    shots = []
    selected = os.environ.get("PREVIEW_VIDEO_SELECTION", "AB")
    if selected not in ("A", "B", "AB"):
        raise ValueError("Unknown preview scope")
    for video, spec in SPEC["videos"].items():
        if video not in selected:
            continue
        begin, end = spec["canary"]
        textures = SPEC["provenance"]["textureless"]["files"] if video == "B" else []
        closure = [f"src/ideas/original/preview_{SCENE[video]}.py"]
        if video == "B":
            closure.append("src/ideas/original/contact_proof07.py")
        closure.extend(f"assets/textureless/assets/minecraft/textures/block/{n}.png" for n in textures)
        for part, bounds in (("before", [0, begin-1]), ("canary", [begin, end]),
                             ("after", [end+1, spec["frames"]-1])):
            shots.append({"id": f"{video}-{part}", "frames": bounds, "range_mode": "independent",
                          "dependencies": closure, "seconds_per_frame": 1.8 if video == "A" else 15.35,
                          "startup_seconds": 18,
                          "command": ["xvfb-run", "-a", "blender", "-b", "--factory-startup", "-t", "4",
                                      "--python-exit-code", "1", "--python", "tools/render_original_previews.py",
                                      "--", video, "{out}", "--start", "{start}", "--end", "{end}"]})
    limits = {"runners": 8, "batch_seconds": 580, "runner_setup_seconds": 65, "matrix_cap": 16,
              "chunk_timeout_seconds": 840, "job_timeout_seconds": 1250, "deadline_reserve_seconds": 160}
    content = {"schema": "renderctl/1", "authorized": True, "stage": "preview", "fps": "30/1",
               "size": SPEC["size"], "runtime": json.loads((ROOT/"runtime.json").read_text())["runtime"],
               "quality_identity": "A workbench8 flat, B eevee12 Mesa CPU, Standard scene color, 1080x1920",
               "shared_dependencies": CODE, "limits": limits}
    all_matrices = {}
    try:
        for stage, is_canary in (("canary", True), ("production", False)):
            content["shots"] = [shot for shot in shots if shot["id"].endswith("-canary") == is_canary]
            content["limits"] = dict(limits, batch_seconds=430 if is_canary else limits["batch_seconds"])
            renderctl.write(manifest, content)
            lock = renderctl.freeze(manifest)
            plan = renderctl.make_plan(lock)
            renderctl.validate_plan(lock, plan)
            all_matrices[stage] = {"include": [
                {"id": stage+"-"+batch["id"],
                 "chunks": json.dumps(batch["chunks"], separators=(",", ":")),
                 "lock": lock["lock_id"]} for batch in plan["batches"]]}
    finally:
        manifest.unlink(missing_ok=True)
    for stage, matrix in all_matrices.items():
        print(f"{stage}: {len(matrix['include'])} jobs")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            for stage, matrix in all_matrices.items():
                output.write(f"{stage}={json.dumps(matrix, separators=(',', ':'))}\n")
    print(json.dumps(all_matrices, separators=(",", ":")))


def video_check(path, count):
    stream = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames",
                        "-select_streams", "v:0", "-show_streams", "-of", "json", str(path)]))["streams"][0]
    if (int(stream["nb_read_frames"]) != count or stream["avg_frame_rate"] != f"{FPS}/1"
            or [stream["width"], stream["height"]] != SPEC["size"]
            or stream["color_space"] != "bt709"):
        raise RuntimeError(f"Shard stream validation failed for {path.name}")


def render_chunks(work, dest):
    chunks = json.loads(os.environ["PREVIEW_CHUNKS"])
    dest.mkdir(parents=True, exist_ok=True)
    source = os.environ["GITHUB_SHA"]
    for chunk in chunks:
        video = chunk["shot"].split("-")[0]
        first, last = chunk["start"], chunk["end"]
        spec = SPEC["videos"][video]
        name = f"{video}-{first:05}-{last:05}"
        raw = work/name
        result = dest/name
        result.mkdir()
        wall = perf_counter()
        command("xvfb-run", "-a", "blender", "-b", "--factory-startup", "-t", "4",
                "--python-exit-code", "1", "--python", "tools/render_original_previews.py", "--",
                video, raw, "--start", first, "--end", last)
        frames = raw/f"frames-{video}"
        frame_count = last-first+1
        if len(list(frames.glob("*.png"))) != frame_count:
            raise RuntimeError(f"Incomplete frame range {name}")
        filters = ["scale=out_color_matrix=bt709:out_range=tv", "format=yuv420p"]
        label_end = 1.18-first/FPS
        if label_end > 0:
            label = f"{video}   {spec['title'].upper()}"
            filters.insert(0, f"drawtext=font=DejaVu Sans:text='{label}':fontsize=44:fontcolor=white:"
                             f"x=66:y=104:box=1:boxcolor=0x233137@0.92:boxborderw=20:enable='lt(t,{label_end:.6f})'")
        clip = result/"video.mp4"
        command("ffmpeg", "-y", "-v", "error", "-framerate", FPS, "-start_number", first,
                "-i", frames/"%05d.png", "-frames:v", frame_count, "-vf", ",".join(filters),
                "-c:v", "libx264", "-preset", "fast", "-threads", 4, "-crf", 16, "-an",
                "-color_range", "tv", "-colorspace", "bt709", "-color_trc", "bt709",
                "-color_primaries", "bt709", clip)
        video_check(clip, frame_count)
        for frame in spec["stills"]:
            if first <= frame <= last:
                shutil.copy2(frames/f"{frame:05}.png", result/f"frame-{frame:05}.png")
        if first == 0:
            shutil.copy2(raw/(spec["file"]+".blend"), result/(spec["file"]+".blend"))
        renderctl.write(result/"shard.json", {"video": video, "start": first, "end": last, "source": source,
            "lock": os.environ["PREVIEW_LOCK"], "run": os.environ["GITHUB_RUN_ID"], "sha256": digest(clip),
            "wall_sec": perf_counter()-wall, "render": renderctl.read(raw/f"render-{video}.json")})


def join_shards(roots, destination):
    destination.mkdir(parents=True, exist_ok=True)
    receipts = [(renderctl.read(path), path.parent) for path in roots.rglob("shard.json")]
    metrics = {"clips": {}, "shards": [metadata for metadata, _ in receipts]}
    full = []
    for video, spec in SPEC["videos"].items():
        shards = sorted((item for item in receipts if item[0]["video"] == video),
                        key=lambda item: item[0]["start"])
        if len({m["source"] for m, _ in shards}) != 1:
            raise ValueError(f"Mixed source commits or missing shards within {video}")
        cursor = 0
        for meta, folder in shards:
            if meta["start"] != cursor or digest(folder/"video.mp4") != meta["sha256"]:
                raise ValueError(f"Invalid shard coverage or digest for {video} at {cursor}")
            cursor = meta["end"]+1
        if cursor != spec["frames"]:
            raise ValueError(f"Incomplete shards for {video}")
        file_map = {p.name: p for _, folder in shards for p in folder.iterdir() if p.name != "video.mp4"}
        listing = roots/f"join-{video}.ffconcat"
        listing.write_text("".join(
            f"file '{(folder/'video.mp4').resolve().as_posix()}'\n"
            f"duration {(meta['end']-meta['start']+1)/FPS:.9f}\n"
            for meta, folder in shards), encoding="utf-8")
        wav = roots/f"foley-{video}.wav"
        foley(video, wav, spec["frames"]/FPS)
        output = destination/(spec["file"]+".mp4")
        command("ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", 0, "-i", listing,
                "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", output)
        metrics["clips"][video] = probe(output, spec["frames"])
        full.append(output)
        sheet = Image.new("RGB", (1088, 956), (235, 236, 230))
        for i, frame in enumerate(spec["stills"]):
            with Image.open(file_map[f"frame-{frame:05}.png"]) as still:
                thumb = still.resize((262, 466), Image.Resampling.LANCZOS)
                sheet.paste(thumb, (8+(i%4)*270, 8+(i//4)*474))
        sheet.save(destination/f"VIDEO_{video}_CONTACT_SHEET.jpg", quality=92)
        suffix = "2D" if video == "A" else "HYBRID"
        shutil.copy2(file_map[f"frame-{spec['representative']:05}.png"], destination/f"VIDEO_{video}_{suffix}_STILL.png")
        shutil.copy2(file_map[spec["file"]+".blend"], destination)
    joined = destination/"TWO_ORIGINAL_VIDEOS_COMBINED_PREVIEW.mp4"
    order = destination/"combined.ffconcat"
    order.write_text("".join(f"file '{p.name}'\nduration {spec['frames']/FPS:.9f}\n"
                             for p, spec in zip(full, SPEC["videos"].values())), encoding="utf-8")
    command("ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", 0, "-i", order,
            "-c", "copy", "-movflags", "+faststart", joined)
    order.unlink()
    metrics["combined"] = probe(joined, sum(spec["frames"] for spec in SPEC["videos"].values()))
    renderctl.write(destination/"PREVIEW_MEDIA_RECEIPT.json", metrics)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    sub.add_parser("plan")
    for name in ("render", "join"):
        s = sub.add_parser(name)
        s.add_argument("source", type=Path)
        s.add_argument("output", type=Path)
    opt = parser.parse_args()
    if opt.mode == "plan":
        make_batches()
    elif opt.mode == "render":
        render_chunks(opt.source, opt.output)
    else:
        join_shards(opt.source, opt.output)
