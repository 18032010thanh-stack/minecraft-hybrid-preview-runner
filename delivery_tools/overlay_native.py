#!/usr/bin/env python3
"""Apply the bounded EP05 native repair by packet copy, with full pixel proofs."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile
import time

from master_audio import run, sha, require, write_json, source_file, utc

ROOT = Path(__file__).resolve().parents[1]
PATCH_SPANS = [(300, 420), (420, 480), (780, 900), (900, 1020)]
REPAIR_SPANS = [(300, 480), (780, 1020)]
PRESERVED_SPANS = [(0, 300), (480, 780), (1020, 1200)]


def ids(spans):
    return [frame for start, end in spans for frame in range(start, end)]


def profile(path: Path, frames: int) -> dict:
    raw = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_data_hash", "sha256", "-of", "json", path]).stdout)
    streams = [stream for stream in raw["streams"] if stream["codec_type"] == "video"]
    require(len(streams) == 1, "Expected one native video stream")
    video = streams[0]
    require((int(video["width"]), int(video["height"]), int(video["nb_frames"])) == (1080, 1920, frames), "Native span dimensions/count changed")
    require(video["codec_name"] == "h264" and video["pix_fmt"] == "yuv420p", "Unexpected native video codec")
    for key in ("avg_frame_rate", "r_frame_rate"):
        numerator, denominator = map(int, video[key].split("/"))
        require(numerator == 30 * denominator, f"Non-CFR30 {key}")
    for key in ("color_space", "color_transfer", "color_primaries"):
        require(video.get(key) == "bt709", f"Missing BT.709 {key}")
    require(video.get("color_range") == "tv", "Native video range changed")
    require(abs(float(video["duration"]) - frames / 30) < 1 / 600, "Native span duration changed")
    require(abs(float(video.get("start_time", 0))) < 1 / 600, "Native span start shifted")
    require(video.get("extradata_hash"), "Missing H.264 header hash")
    return {"frames": frames, "fps": 30, "width": 1080, "height": 1920,
            "duration_seconds": float(video["duration"]), "h264_extradata_sha256": video["extradata_hash"]}


def packets(path: Path) -> list[dict]:
    raw = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_packets",
                         "-show_data_hash", "sha256", "-show_entries", "packet=pts,dts,flags,data_hash", "-of", "json", path]).stdout)
    rows = raw["packets"]
    require(all(re.fullmatch(r"SHA256:[0-9a-fA-F]{64}", row.get("data_hash", "")) for row in rows), "Missing encoded packet hashes")
    return rows


def decoded_md5(path: Path) -> list[str]:
    result = run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror", "-i", path,
                  "-map", "0:v:0", "-an", "-f", "framemd5", "-"], timeout=240)
    values = []
    for line in result.stdout.decode().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        value = line.rsplit(",", 1)[-1].strip()
        require(re.fullmatch(r"[0-9a-f]{32}", value) is not None, "Invalid decoded frame checksum")
        values.append(value)
    return values


def copy_span(source: Path, target: Path, start: int, end: int) -> None:
    require(start % 60 == 0 and end % 60 == 0 and end > start, "Splice must align to the closed two-second GOP")
    run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror", "-y",
         "-ss", f"{start / 30:.9f}", "-i", source, "-map", "0:v:0", "-an", "-c:v", "copy",
         "-frames:v", str(end - start), "-avoid_negative_ts", "disabled", "-video_track_timescale", "30000",
         "-movflags", "+faststart", target])


def concat_file(path: Path) -> str:
    return "file '" + str(path.resolve()).replace("'", "'\\''") + "'\n"


def validate_equivalence(base_source: dict, patch_source: dict, request: dict) -> tuple[Path, dict]:
    checkpoint = ROOT / "checkpoints/R03/ep05.py"
    report_path = ROOT / request.get("geometry_equivalence_path", "qa/EP05_R04_GEOMETRY_EQUIVALENCE.json")
    report = json.loads(report_path.read_text())
    require(sha(checkpoint) == base_source["stickman/ep05.py"], "R03 EP05 checkpoint does not match native source")
    require(report["status"] == "PASS_EXACT_NATIVE_GEOMETRY_EQUIVALENCE", "Geometry equivalence did not pass")
    require(report["base_commit"] == request["source_commit"], "Equivalence base commit mismatch")
    require(report["base_episode_sha256"] == base_source["stickman/ep05.py"], "Equivalence base episode hash mismatch")
    require(report["patch_episode_sha256"] == patch_source["stickman/ep05.py"], "Equivalence patch episode hash mismatch")
    require(report["preserved_ranges"] == [list(span) for span in PRESERVED_SPANS] and report["preserved_frame_count"] == 780,
            "Equivalence does not cover all 780 preserved frames")
    require(report["patch_ranges"] == [list(span) for span in REPAIR_SPANS], "Equivalence repair bounds changed")
    require(report["preserved_geometry_and_labels_exactly_equal"] is True and report["audio_and_shot_timeline_unchanged"] is True,
            "Preserved geometry, audio or shot timeline changed")
    require(report["native_profile"] == {"width": 1080, "height": 1920, "fps": 30, "frames": 1200}, "Equivalence native profile mismatch")
    require(re.fullmatch(r"[0-9a-f]{64}", report["preserved_geometry_sequence_sha256"]) is not None, "Missing exact geometry sequence digest")
    allowed = set(ids(REPAIR_SPANS))
    changed = ids(report["changed_ranges"])
    require(0 < len(changed) == report["changed_frame_count"] <= 420 and set(changed).issubset(allowed), "Geometry changed beyond bounded repair")
    for key, expected in base_source.items():
        if key != "stickman/ep05.py":
            require(patch_source.get(key) == expected, f"Unapproved original source change: {key}")
    for key, expected in report["source_sha256"].items():
        require(patch_source.get(key) == expected and sha(ROOT / key) == expected, f"Equivalence source map mismatch: {key}")
    return report_path, report


def execute(base_dir: Path, patch_dir: Path, request_path: Path, out: Path) -> dict:
    started = time.perf_counter()
    request = json.loads(request_path.read_text())
    require(request["patch_ranges"] == [list(span) for span in PATCH_SPANS], "Expected the four approved repair chunks")
    indices = list(base_dir.rglob("ASSEMBLY_INDEX.json"))
    require(len(indices) == 1, "Expected one original native index")
    index_path = indices[0]; base = index_path.parent.resolve(); out = out.resolve()
    require(base != out and not out.is_relative_to(base) and not base.is_relative_to(out), "Overlay output must be separate from the baseline")
    index = json.loads(index_path.read_text())
    require(index["stage"] == "FULL_NATIVE_TECHNICAL_CANDIDATE", "Baseline is not a full native candidate")
    require(index["github_sha"] == request["source_commit"] and str(index["github_run_id"]) == str(request["source_run_id"]), "Baseline provenance mismatch")
    require(len(index["episodes"]) == 5 and {item["episode"] for item in index["episodes"]} == {"01", "02", "03", "04", "05"}, "Baseline must contain exactly five films")
    for item in index["episodes"]:
        require(sha(source_file(base, item["filename"])) == item["sha256"], f"Baseline MP4 checksum mismatch: EP{item['episode']}")
        require(sha(source_file(base, f"EP{item['episode']}_ORIGINAL_SCORE.wav")) == item["audio"]["wav_sha256"], "Baseline WAV checksum mismatch")
    original = next(item for item in index["episodes"] if item["episode"] == "05")
    base_video = source_file(base, original["filename"])
    base_profile = profile(base_video, 1200)
    base_packets = packets(base_video)
    require(len(base_packets) == 1200, "Baseline packet count changed")
    patch_items = {}; patch_source = None
    for path in sorted(patch_dir.rglob("chunk.json")):
        chunk = json.loads(path.read_text()); span = (int(chunk["start"]), int(chunk["end"]))
        require(chunk["episode"] == "05" and span in PATCH_SPANS and span not in patch_items, "Unexpected or duplicated repair shard")
        require(chunk["github_sha"] == request["patch_source_commit"] and str(chunk["github_run_id"]) == str(request["patch_run_id"]), "Patch commit/run mismatch")
        video = source_file(path.parent, chunk["video_path"])
        require(sha(video) == chunk["video_sha256"], "Patch video checksum mismatch")
        manifest_path = source_file(path.parent, "manifest.json"); receipt_path = source_file(path.parent, "receipt.json")
        require(sha(manifest_path) == chunk["native_manifest_sha256"] and sha(receipt_path) == chunk["native_receipt_sha256"], "Patch native receipt identity mismatch")
        manifest = json.loads(manifest_path.read_text()); receipt = json.loads(receipt_path.read_text())
        require(manifest.get("complete") is True and [row["frame"] for row in manifest["frames"]] == list(range(*span)), "Incomplete native patch frames")
        require(manifest["source_commit"] == request["patch_source_commit"] and str(manifest["run_id"]) == str(request["patch_run_id"]), "Patch manifest provenance mismatch")
        require(receipt["source_commit"] == request["patch_source_commit"] and str(receipt["run_id"]) == str(request["patch_run_id"]) and receipt["exit_code"] == 0, "Patch renderer provenance or completion mismatch")
        require(receipt["engine"] == "CYCLES" and receipt["samples"] == 16 and receipt["blender"].startswith("4.0.2"), "Native patch render profile changed")
        require((manifest["width"], manifest["height"], manifest["fps"]) == (1080, 1920, 30), "Patch native dimensions changed")
        require(chunk["source_sha256"] == manifest["source_sha256"] == receipt["source_sha256"], "Patch source maps disagree")
        if patch_source is None: patch_source = chunk["source_sha256"]
        require(patch_source == chunk["source_sha256"], "Mixed patch source identities")
        current_profile = profile(video, span[1] - span[0])
        require(current_profile["h264_extradata_sha256"] == base_profile["h264_extradata_sha256"], "H.264 headers differ; packet-copy splice cannot proceed")
        current_packets = packets(video)
        require(len(current_packets) == span[1] - span[0] and "K" in current_packets[0]["flags"], "Patch is not a complete keyframe-aligned span")
        patch_items[span] = {"video": video, "chunk": chunk, "packets": current_packets}
    require(set(patch_items) == set(PATCH_SPANS), "One or more approved repair chunks are missing")
    equivalence_path, equivalence = validate_equivalence(original["source_sha256"], patch_source, request)
    base_frames = decoded_md5(base_video)
    require(len(base_frames) == 1200, "Baseline decoded frame count changed")
    expected_frames = list(base_frames)
    expected_packets = [packet["data_hash"] for packet in base_packets]
    for span, item in patch_items.items():
        frame_hashes = decoded_md5(item["video"])
        require(len(frame_hashes) == span[1] - span[0], "Patch decoded frame count changed")
        expected_frames[span[0]:span[1]] = frame_hashes
        expected_packets[span[0]:span[1]] = [packet["data_hash"] for packet in item["packets"]]

    out.mkdir(parents=True, exist_ok=True)
    # Copy only canonical movie/audio/receipt files. Local transport ZIPs and
    # download scratch files are not part of the native production provenance.
    for item in index["episodes"]:
        episode = item["episode"]
        names = [item["filename"], f"EP{episode}_ORIGINAL_SCORE.wav",
                 f"EP{episode}_ORIGINAL_SCORE.audio.json", f"EP{episode}_ASSEMBLY_RECEIPT.json"]
        for name in names:
            shutil.copyfile(source_file(base, name), out / name)
    shutil.copyfile(index_path, out / "BASE_ASSEMBLY_INDEX.json")
    shutil.copyfile(source_file(base, "EP05_ASSEMBLY_RECEIPT.json"), out / "BASE_EP05_ASSEMBLY_RECEIPT.json")
    shutil.copyfile(equivalence_path, out / "EP05_R04_GEOMETRY_EQUIVALENCE.json")
    output_video = out / original["filename"]
    with tempfile.TemporaryDirectory(prefix="stickman-native-overlay-") as temporary:
        temp = Path(temporary); parts = []
        for start, end in sorted(PRESERVED_SPANS + PATCH_SPANS):
            if (start, end) in patch_items:
                part = patch_items[(start, end)]["video"]
            else:
                require("K" in base_packets[start]["flags"], f"Baseline splice {start} is not a keyframe")
                part = temp / f"base_{start}_{end}.mp4"
                copy_span(base_video, part, start, end)
                profile(part, end - start)
                require([p["data_hash"] for p in packets(part)] == [p["data_hash"] for p in base_packets[start:end]], "Base span packet payload changed during extraction")
            parts.append(part)
        listing = temp / "concat.txt"; listing.write_text("".join(concat_file(part) for part in parts))
        run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror", "-y", "-f", "concat", "-safe", "0",
             "-auto_convert", "0", "-i", listing, "-i", base_video, "-map", "0:v:0", "-map", "1:a:0", "-map_metadata", "1",
             "-c:v", "copy", "-c:a", "copy", "-frames:v", "1200", "-t", "40.000000000", "-video_track_timescale", "30000",
             "-movflags", "+faststart", output_video])
    output_profile = profile(output_video, 1200)
    actual_packets = [packet["data_hash"] for packet in packets(output_video)]
    require(actual_packets == expected_packets, "Encoded packet payloads changed during the bounded overlay")
    actual_frames = decoded_md5(output_video)
    require(actual_frames == expected_frames and len(actual_frames) == 1200, "Decoded pixels changed outside their declared base/patch sources")
    for item in index["episodes"]:
        if item["episode"] != "05":
            require(sha(out / item["filename"]) == item["sha256"], "An unaffected episode changed")
    proof = {"status": "PASS_EXACT_ENCODED_AND_DECODED_OVERLAY", "base_decoded_md5": base_frames,
             "expected_output_decoded_md5": expected_frames, "actual_output_decoded_md5": actual_frames,
             "expected_packet_sha256": expected_packets, "actual_packet_sha256": actual_packets,
             "preserved_ranges": PRESERVED_SPANS, "preserved_frame_count": 780,
             "patch_ranges": PATCH_SPANS, "patch_frame_count": 420, "total_frames": 1200}
    write_json(out / "EP05_OVERLAY_PIXEL_PROOF.json", proof)
    provenance = {"base_source_commit": request["source_commit"], "base_run_id": str(request["source_run_id"]),
                  "patch_source_commit": request["patch_source_commit"], "patch_run_id": str(request["patch_run_id"]),
                  "base_index_sha256": sha(index_path), "base_mp4_sha256": original["sha256"], "output_mp4_sha256": sha(output_video),
                  "geometry_equivalence_path": "EP05_R04_GEOMETRY_EQUIVALENCE.json", "geometry_equivalence_sha256": sha(equivalence_path),
                  "pixel_proof_path": "EP05_OVERLAY_PIXEL_PROOF.json", "pixel_proof_sha256": sha(out / "EP05_OVERLAY_PIXEL_PROOF.json"),
                  "preserved_frames_exact": 780, "patch_frames_exact": 420, "encoded_packet_payloads_unchanged": True,
                  "image_reencoding": False, "completed_utc": utc(), "elapsed_seconds": round(time.perf_counter() - started, 4)}
    range_provenance = [{"start": start, "end": end, "origin": "patch" if (start, end) in REPAIR_SPANS else "base",
                         "source_commit": request["patch_source_commit"] if (start, end) in REPAIR_SPANS else request["source_commit"],
                         "run_id": str(request["patch_run_id"] if (start, end) in REPAIR_SPANS else request["source_run_id"])}
                        for start, end in sorted(PRESERVED_SPANS + REPAIR_SPANS)]
    repaired = copy.deepcopy(original)
    repaired["base_shards"] = repaired.pop("shards")
    repaired.update({"sha256": sha(output_video), "bytes": output_video.stat().st_size, "source_sha256": patch_source,
                     "base_source_sha256": original["source_sha256"], "base_mp4_sha256": original["sha256"],
                     "provenance_range": range_provenance, "overlay_provenance": provenance,
                     "status": "TECHNICAL_NATIVE_REPAIR_CANDIDATE_PENDING_REVIEW"})
    index["episodes"] = [repaired if item["episode"] == "05" else item for item in index["episodes"]]
    index["stage"] = "MIXED_NATIVE_BOUNDED_REPAIR"; index["provenance"] = provenance
    write_json(out / "EP05_ASSEMBLY_RECEIPT.json", repaired)
    write_json(out / "EP05_OVERLAY_RECEIPT.json", {"provenance": provenance, "provenance_range": range_provenance,
                                               "validation": output_profile, "geometry_equivalence": equivalence,
                                               "patch_shards": [{"start": span[0], "end": span[1], "video_sha256": item["chunk"]["video_sha256"]} for span, item in sorted(patch_items.items())],
                                               "aesthetic_approval": False})
    write_json(out / "ASSEMBLY_INDEX.json", index)
    return provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, type=Path)
    parser.add_argument("--patches", required=True, type=Path)
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(execute(args.base, args.patches, args.request, args.out), indent=2), flush=True)


if __name__ == "__main__":
    main()
