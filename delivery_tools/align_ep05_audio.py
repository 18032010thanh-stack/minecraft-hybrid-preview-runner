#!/usr/bin/env python3
"""Move only EP05's 17 clap effects into existing hand contact; copy all video."""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

import numpy as np

import master_audio as master

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from stickman import ep05

SPEC = importlib.util.spec_from_file_location("stickman_original_audio", ROOT / "tools/audio.py")
native_audio = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(native_audio)


def canonical(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def read(path: Path) -> dict:
    return json.loads(path.read_text())


def shifted_events(original: list[dict], shift: float) -> tuple[list[dict], list[dict]]:
    """Keep enumeration order: the original mixer seeds each Foley event by index."""
    result = copy.deepcopy(original)
    changes = []
    for index, (before, after) in enumerate(zip(original, result)):
        if before["type"] == "clap":
            after["time"] = round(float(before["time"]) + shift, 8)
            master.require(0 <= after["time"] < master.DURATION, "Clap shift exceeds soundtrack")
            changes.append({"event_index": index, "foley_rng_seed": 701000 + 10000 * 5 + index,
                            "original_time_seconds": before["time"], "aligned_time_seconds": after["time"],
                            "unchanged_fields": {k: v for k, v in before.items() if k != "time"}})
        expected = dict(before)
        if before["type"] == "clap":
            expected["time"] = after["time"]
        master.require(after == expected, "A non-time event field changed")
    return result, changes


def child_hand_contact(t: float) -> dict:
    """Capture the actual rig points without constructing or rendering a frame."""
    captured = []
    original_draw = ep05.draw_actor

    def capture(canvas, camera, points, **kwargs):
        captured.append((copy.deepcopy(points), dict(kwargs)))

    ep05.draw_actor = capture
    try:
        ep05._spectator(None, None, t, -205, .73, level=0, clapping=True, z=1,
                        clap_weight=ep05.ease(26.6, 27.1, t))
    finally:
        ep05.draw_actor = original_draw
    master.require(len(captured) == 1, "Expected one child spectator pose")
    points, settings = captured[0]
    left, right = points["wrist_l"], points["wrist_r"]
    errors = {k: points["_meta"]["reach_errors"][k] for k in ("wrist_l", "wrist_r")}
    master.require(all(abs(v) <= 1e-8 for v in errors.values()), "Clap hands were clipped by IK")
    master.require(settings["body_scale"] == .73, "Child scale changed")
    return {"time_seconds": t, "wrist_l": left, "wrist_r": right,
            "wrist_center_gap_world_units": math.dist(left, right),
            "hand_contact_diameter_world_units": 16 * .73,
            "clap_weight": ep05.ease(26.6, 27.1, t), "wrist_reach_errors": errors}


def contact_proof(changes: list[dict]) -> list[dict]:
    rows = []
    for change in changes:
        old = child_hand_contact(float(change["original_time_seconds"]))
        new = child_hand_contact(float(change["aligned_time_seconds"]))
        frame = round(float(change["aligned_time_seconds"]) * master.FPS)
        nearest = child_hand_contact(frame / master.FPS)
        threshold = new["hand_contact_diameter_world_units"]
        master.require(old["wrist_center_gap_world_units"] > threshold, "Original clap unexpectedly already contacted")
        master.require(new["wrist_center_gap_world_units"] <= threshold, "Shifted clap misses actual child hand contact")
        master.require(nearest["wrist_center_gap_world_units"] <= threshold, "Nearest native frame misses clap contact")
        rows.append({"event_index": change["event_index"], "original": old, "aligned": new,
                     "nearest_native_frame": frame, "nearest_native_frame_pose": nearest})
    return rows


def verify_parent(base: Path, request: dict) -> tuple[dict, list[dict], dict]:
    index_path = master.source_file(base, "MASTER_INDEX.json")
    master.require(master.sha(index_path) == request["parent_index_sha256"], "Parent master index hash mismatch")
    index = read(index_path)
    master.require(index["stage"] == "AUDIO_MASTER_TECHNICAL_CANDIDATE", "Unexpected parent master stage")
    context = index["context"]
    master.require(str(context["post_run_id"]) == str(request["parent_run_id"]) and
                   context["post_source_commit"] == request["parent_commit"], "Parent master provenance mismatch")
    records = index["episodes"]
    master.require(len(records) == 5 and {r["episode"] for r in records} == master.EPISODES,
                   "Expected exactly five distinct parent films")
    checks = []
    for record in records:
        ep = record["episode"]
        receipt = master.source_file(base, f"EP{ep}_MASTER_RECEIPT.json")
        master.require(read(receipt) == record, f"EP{ep} parent receipt disagrees with index")
        video = master.source_file(base, record["filename"])
        wav = master.source_file(base, record["preserved_original_wav"])
        score = master.source_file(base, record["mastered_wav"])
        audio_receipt = wav.with_suffix(".audio.json")
        for path, digest in ((video, record["sha256"]), (wav, record["original_wav_sha256"]),
                             (score, record["mastered_wav_sha256"]),
                             (audio_receipt, record["original_audio_receipt_sha256"])):
            master.require(path.is_file() and master.sha(path) == digest, f"Parent file hash mismatch: {path.name}")
        checks.append({"episode": ep, "filename": record["filename"], "mp4_sha256": record["sha256"],
                       "original_wav": record["preserved_original_wav"], "original_wav_sha256": record["original_wav_sha256"],
                       "mastered_wav_sha256": record["mastered_wav_sha256"],
                       "master_receipt_sha256": master.sha(receipt)})
    ep_record = next(r for r in records if r["episode"] == "05")
    return index, checks, ep_record


def execute(input_dir: Path, request_path: Path, out: Path) -> dict:
    began = time.perf_counter()
    started_utc = master.utc()
    request = read(request_path)
    input_dir, out = input_dir.resolve(), out.resolve()
    master.require(input_dir != out and not out.is_relative_to(input_dir), "Output must be separate from parent artifact")
    master.require(not out.exists() or not any(out.iterdir()), "Alignment output must start empty")
    master.require(request["episode"] == "05" and float(request["clap_shift_seconds"]) == .12,
                   "Only the approved EP05 +0.12-second clap correction is supported")
    master.require(int(request["expected_clap_count"]) == 17 and int(request["expected_event_count"]) == 104,
                   "Unexpected authored event scope")
    master.require(request["parent_artifact_name"] == f"stickman-audio-mastered-{int(request['parent_run_id'])}",
                   "Unexpected parent artifact name")
    master.require(int(request["parent_artifact_id"]) == 16908015167, "Unexpected parent artifact ID")
    master.require(re.fullmatch(r"[0-9a-f]{40}", request["parent_commit"]) is not None, "Invalid parent commit")
    master.require(float(request["gain_db"]) == 5 and float(request["limit_dbfs"]) == -2,
                   "Do not change the approved mastering preset")
    indices = list(input_dir.rglob("MASTER_INDEX.json"))
    master.require(len(indices) == 1, "Expected exactly one parent master index")
    base = indices[0].parent
    index, parent_checks, original_record = verify_parent(base, request)
    generator_sha = master.sha(ROOT / "tools/audio.py")
    helper_sha = master.sha(Path(__file__))
    master_helper_sha = master.sha(Path(master.__file__))
    master.require(generator_sha == request["original_generator_sha256"], "Original generator changed")
    master.require(master_helper_sha == request["master_helper_sha256"] == index["context"]["post_tool_sha256"],
                   "Tested mastering helper changed")
    pose_source = {}
    for name in ("stickman/ep05.py", "stickman/art.py", "stickman/rig.py", "tools/audio.py"):
        digest = master.sha(ROOT / name)
        master.require(digest == original_record["native_input_source_sha256"][name], f"Frozen source changed: {name}")
        pose_source[name] = digest
    original_wav = master.source_file(base, original_record["preserved_original_wav"])
    original_audio = read(original_wav.with_suffix(".audio.json"))
    master.require(original_audio["generator_sha256"] == generator_sha, "Original audio generator provenance mismatch")
    frozen_data = canonical(ep05.AUDIO)
    original_events = native_audio.normalize_events(ep05.AUDIO, master.DURATION)
    master.require(original_events == original_audio["events"] and len(original_events) == 104,
                   "Original event schedule differs from parent score")
    aligned_events, changes = shifted_events(original_events, float(request["clap_shift_seconds"]))
    master.require(len(changes) == 17, "Expected exactly 17 clap corrections")
    master.require([e["time"] for e in original_events if e["type"] == "clap"] == ep05.CLAPS,
                   "Original clap schedule differs from native child phase")
    hand_contacts = contact_proof(changes)
    out.mkdir(parents=True, exist_ok=True)
    timings = {"parent_and_contact_verification_seconds": round(time.perf_counter() - began, 4)}
    phase = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="ep05-clap-audio-", dir=out.parent) as work_dir:
        reproduced = Path(work_dir) / "EP05_REPRODUCED_ORIGINAL_SCORE.wav"
        reproduced_receipt = native_audio.generate("05", reproduced, master.DURATION)
        master.require(master.sha(reproduced) == original_record["original_wav_sha256"],
                       "Unmodified generator did not exactly reproduce the parent original PCM WAV")
        master.require(reproduced_receipt["events"] == original_events, "Reproduction changed event order")
        normalizer = native_audio.normalize_events
        normalize_calls = []

        def align_normalizer(data, duration):
            events = normalizer(data, duration)
            master.require(events == original_events, "Unexpected schedule inside alignment adapter")
            shifted, actual_changes = shifted_events(events, float(request["clap_shift_seconds"]))
            master.require(actual_changes == changes, "Alignment adapter scope changed")
            normalize_calls.append(1)
            return shifted  # Deliberately do not sort: original event-index seeds stay fixed.

        aligned_wav = out / "EP05_ALIGNED_SCORE.wav"
        native_audio.normalize_events = align_normalizer
        try:
            aligned_audio = native_audio.generate("05", aligned_wav, master.DURATION)
        finally:
            native_audio.normalize_events = normalizer
        master.require(len(normalize_calls) == 1 and native_audio.normalize_events is normalizer,
                       "Original normalizer was not restored")
        master.require(canonical(ep05.AUDIO) == frozen_data, "Episode AUDIO data was mutated")
        master.require(aligned_audio["event_count"] == 104 and aligned_audio["events"] == aligned_events,
                       "Generated alignment changed event count/order/content")
        master.require(canonical(aligned_audio["silence_windows"]) == canonical(original_audio["silence_windows"]),
                       "Authored silence schedule changed")
        source_samples = master.original_pcm(reproduced)
        aligned_samples = master.original_pcm(aligned_wav)
        affected = np.zeros(master.SAMPLES, dtype=np.bool_)
        for row in changes:
            event = original_events[row["event_index"]]
            sound = native_audio.foley("clap", np.random.default_rng(row["foley_rng_seed"]),
                                       event.get("duration"), float(event.get("pitch", 0)))
            first = round(row["original_time_seconds"] * master.SAMPLE_RATE)
            last = round((row["aligned_time_seconds"] + .039) * master.SAMPLE_RATE) + len(sound)
            affected[first:min(last, master.SAMPLES)] = True
        master.require(np.array_equal(source_samples[~affected], aligned_samples[~affected]),
                       "PCM changed outside the 17 moved clap/echo windows")
        quiet_checks = []
        for start, end in original_audio["silence_windows"]:
            a, b = round(start * master.SAMPLE_RATE), round(end * master.SAMPLE_RATE)
            master.require(np.array_equal(source_samples[a:b], aligned_samples[a:b]), "Authored quiet PCM changed")
            quiet_checks.append({"start_seconds": start, "end_seconds": end, "raw_pcm_exactly_unchanged": True})
    timings["original_reproduction_and_aligned_generation_seconds"] = round(time.perf_counter() - phase, 4)
    alignment_context = {"alignment_source_commit": os.environ.get("GITHUB_SHA", "LOCAL_UNCOMMITTED_CHECK"),
                         "alignment_run_id": os.environ.get("GITHUB_RUN_ID"), "alignment_tool_sha256": helper_sha,
                         "alignment_request_sha256": master.sha(request_path), "alignment_affects_episodes": ["05"],
                         "parent_post_source_commit": request["parent_commit"], "parent_post_run_id": str(request["parent_run_id"]),
                         "parent_master_artifact_id": int(request["parent_artifact_id"]),
                         "parent_master_index_sha256": request["parent_index_sha256"]}
    aligned_audio["alignment_adapter"] = {**alignment_context, "original_generator_sha256": generator_sha,
                                          "normalizer_original_order_retained": True, "clap_shift_seconds": .12,
                                          "changed_event_count": 17, "unchanged_event_count": 87,
                                          "original_wav_sha256": original_record["original_wav_sha256"]}
    master.write_json(aligned_wav.with_suffix(".audio.json"), aligned_audio)
    phase = time.perf_counter()
    mastered_wav = out / "EP05_MASTERED_SCORE.wav"
    chain = master.master_wav(aligned_wav, mastered_wav, float(request["gain_db"]), float(request["limit_dbfs"]))
    mastered_samples = master.decoded_audio(mastered_wav)
    master.require(len(mastered_samples) == master.SAMPLES, "Aligned master sample length changed")
    timing = master.timing_windows(aligned_samples, mastered_samples, aligned_audio)
    clap_timing = []
    for event in aligned_events:
        if event["type"] == "clap":
            checks = master.timing_windows(aligned_samples, mastered_samples, {"events": [event]})["event_window_checks"]
            master.require(len(checks) == 1, "Aligned clap timing correlation was unavailable")
            clap_timing.extend(checks)
    timing.update(source_for_timing="EP05_ALIGNED_SCORE.wav", all_17_aligned_clap_windows=clap_timing)
    timings["master_and_timing_seconds"] = round(time.perf_counter() - phase, 4)
    phase = time.perf_counter()
    parent_video = master.source_file(base, original_record["filename"])
    parent_video_hash = master.video_stream_sha(parent_video)
    master.require(parent_video_hash == original_record["native_encoded_video_sha256_after"], "Parent video stream hash mismatch")
    final = out / original_record["filename"]
    master.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror", "-y", "-i", parent_video,
                "-i", mastered_wav, "-map", "0:v:0", "-map", "1:a:0", "-map_metadata", "0", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "256k", "-ar", str(master.SAMPLE_RATE), "-ac", "2",
                "-frames:v", str(master.FRAMES), "-t", "40.000000000", "-video_track_timescale", "30000",
                "-movflags", "+faststart", final])
    final_video_hash = master.video_stream_sha(final)
    master.require(final_video_hash == parent_video_hash, "Clap alignment changed the encoded native video stream")
    final_profile = master.probe(final, count_frames=True)
    final_loudness = master.loudness(final)
    aac_samples = master.decoded_audio(final)
    master.require(master.SAMPLES <= len(aac_samples) < master.SAMPLES + 1024, "Unexpected final AAC padding")
    timings["mux_and_final_stream_frame_audio_verification_seconds"] = round(time.perf_counter() - phase, 4)
    # No untouched parent file is copied into this patch or written in place.
    for item in parent_checks:
        master.require(master.sha(master.source_file(base, item["filename"])) == item["mp4_sha256"], "Parent MP4 changed in place")
        master.require(master.sha(master.source_file(base, item["original_wav"])) == item["original_wav_sha256"], "Parent original WAV changed")
    proof = {"status": "PASS_EP05_CLAP_AUDIO_ALIGNMENT", "started_utc": started_utc,
             "completed_utc": master.utc(), "context": alignment_context, "request": request,
             "original_generator_sha256": generator_sha, "alignment_helper_sha256": helper_sha,
             "master_helper_sha256": master_helper_sha, "native_pose_source_sha256": pose_source,
             "parent_files_verified": parent_checks, "original_pcm_reproduced_exactly": True,
             "original_wav_sha256": original_record["original_wav_sha256"],
             "original_event_count": 104, "aligned_event_count": 104, "changed_clap_count": 17,
             "unchanged_event_count": 87, "event_order_and_rng_seeds_preserved": True,
             "changes": changes, "actual_child_contact_checks": hand_contacts,
             "samples_outside_moved_clap_windows_exactly_unchanged": True,
             "outside_window_samples_per_channel": int(np.count_nonzero(~affected)),
             "authored_quiet_checks": quiet_checks, "master_timing_validation": timing,
             "parent_native_video_stream_sha256": parent_video_hash,
             "aligned_native_video_stream_sha256": final_video_hash, "native_video_stream_unchanged": True,
             "image_rendering": False, "image_reencoding": False, "final_validation": final_profile,
             "final_aac_loudness": final_loudness, "timings": timings,
             "subjective_audio_review": "Not performed: this is event/pose, PCM, timing and media verification."}
    proof_path = out / "EP05_CLAP_ALIGNMENT_PROOF.json"
    master.write_json(proof_path, proof)
    new_record = copy.deepcopy(original_record)
    context = {**copy.deepcopy(index["context"]), **alignment_context}
    new_record.update(sha256=master.sha(final), bytes=final.stat().st_size, context=context,
                      pre_alignment_mp4_sha256=original_record["sha256"],
                      aligned_wav="EP05_ALIGNED_SCORE.wav", aligned_wav_sha256=master.sha(aligned_wav),
                      aligned_audio_receipt_sha256=master.sha(aligned_wav.with_suffix(".audio.json")),
                      aligned_wav_loudness=master.loudness(aligned_wav),
                      mastered_wav_sha256=master.sha(mastered_wav), filter=chain,
                      native_encoded_video_sha256_before=parent_video_hash,
                      native_encoded_video_sha256_after=final_video_hash,
                      video_identity_scope="All native video is unchanged from the parent mastered film; only 17 EP05 clap effects move by +0.12 seconds before remastering.",
                      validation=final_profile, final_aac_loudness=final_loudness,
                      final_aac_decoded_samples_per_channel=len(aac_samples),
                      aac_codec_padding_samples_beyond_container_duration=len(aac_samples)-master.SAMPLES,
                      final_aac_sample_peak_dbfs=master.db(float(np.max(np.abs(aac_samples)))),
                      mastered_wav_sample_peak_dbfs=master.db(float(np.max(np.abs(mastered_samples)))),
                      timing_validation=timing, timings=timings, completed_utc=master.utc(),
                      audio_alignment={"status": proof["status"], "shift_seconds": .12, "clap_count": 17,
                                       "proof_path": proof_path.name, "proof_sha256": master.sha(proof_path),
                                       "original_generator_sha256": generator_sha, "alignment_helper_sha256": helper_sha})
    new_index = copy.deepcopy(index)
    new_index["episodes"] = [new_record if r["episode"] == "05" else copy.deepcopy(r) for r in index["episodes"]]
    for before, after in zip(index["episodes"], new_index["episodes"]):
        if before["episode"] != "05":
            master.require(before == after, "An untouched film record changed")
    new_index.update(context=context, alignment_status=proof["status"],
                     alignment_started_utc=started_utc, alignment_completed_utc=master.utc(),
                     alignment_elapsed_seconds=round(time.perf_counter()-began, 4),
                     alignment_patch_includes_only_episode="05",
                     alignment_proof={"path": proof_path.name, "sha256": master.sha(proof_path)})
    shutil.copyfile(indices[0], out / "PRE_ALIGNMENT_MASTER_INDEX.json")
    master.write_json(out / "EP05_MASTER_RECEIPT.json", new_record)
    master.write_json(out / "MASTER_INDEX.json", new_index)
    expected = {original_record["filename"], "EP05_ALIGNED_SCORE.wav", "EP05_ALIGNED_SCORE.audio.json",
                "EP05_MASTERED_SCORE.wav", "EP05_MASTER_RECEIPT.json", "MASTER_INDEX.json",
                "PRE_ALIGNMENT_MASTER_INDEX.json", "EP05_CLAP_ALIGNMENT_PROOF.json"}
    master.require({p.name for p in out.iterdir()} == expected, "Unexpected file in the bounded alignment patch")
    master.require(master.sha(ROOT / "tools/audio.py") == generator_sha and canonical(ep05.AUDIO) == frozen_data,
                   "Frozen generator or AUDIO data changed during alignment")
    summary = {"status": proof["status"], "files": sorted(expected), "original_pcm_reproduced_exactly": True,
               "changed_clap_count": 17, "unchanged_event_count": 87, "native_video_stream_unchanged": True,
               "final_aac_loudness": final_loudness, "elapsed_seconds": new_index["alignment_elapsed_seconds"]}
    print(json.dumps(summary), flush=True)
    return new_index


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, dest="input_dir")
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    execute(args.input_dir, args.request, args.out)


if __name__ == "__main__":
    main()
