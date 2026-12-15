#!/usr/bin/env python3
"""Master original WAV scores while preserving every encoded native video packet."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import wave

import numpy as np

FPS = 30
WIDTH, HEIGHT = 1080, 1920
DURATION = 40.0
FRAMES = 1200
SAMPLE_RATE = 48000
SAMPLES = 1920000
EPISODES = {"01", "02", "03", "04", "05"}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def utc() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def run(args, timeout: int = 180) -> subprocess.CompletedProcess:
    result = subprocess.run([str(arg) for arg in args], capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"{args[0]} exited {result.returncode}: " + result.stderr.decode("utf-8", "replace")[-8000:])
    return result


def source_file(base: Path, name: str) -> Path:
    path = (base / name).resolve()
    require(path.is_relative_to(base.resolve()), f"Source path escapes artifact: {name}")
    require(path.is_file(), f"Missing source file: {name}")
    return path


def probe(path: Path, count_frames: bool) -> dict:
    args = ["ffprobe", "-v", "error"]
    if count_frames:
        args += ["-count_frames"]
    args += ["-show_streams", "-show_format", "-of", "json", path]
    data = json.loads(run(args).stdout)
    videos = [stream for stream in data["streams"] if stream["codec_type"] == "video"]
    audios = [stream for stream in data["streams"] if stream["codec_type"] == "audio"]
    require(len(videos) == 1 and len(audios) == 1, "Expected one video and one audio stream")
    video, audio = videos[0], audios[0]
    require((int(video["width"]), int(video["height"])) == (WIDTH, HEIGHT), "Native dimensions changed")
    require(video["codec_name"] == "h264" and video["pix_fmt"] == "yuv420p", "Native codec/profile changed")
    count = int(video["nb_read_frames"] if count_frames else video["nb_frames"])
    require(count == FRAMES, f"Expected 1200 frames, found {count}")
    for field in ("avg_frame_rate", "r_frame_rate"):
        numerator, denominator = map(int, video[field].split("/"))
        require(numerator == FPS * denominator, f"Unexpected {field}")
    for field in ("color_space", "color_transfer", "color_primaries"):
        require(video.get(field) == "bt709", f"Missing native BT.709 {field}")
    require(video.get("color_range") == "tv", "Video range changed")
    require(abs(float(video["duration"]) - DURATION) <= 1 / 600, "Video duration changed")
    require(abs(float(video.get("start_time", 0))) <= 1 / 600, "Video start shifted")
    require(audio["codec_name"] == "aac", "Expected AAC delivery soundtrack")
    require((int(audio["sample_rate"]), int(audio["channels"])) == (SAMPLE_RATE, 2), "Expected 48 kHz stereo")
    require(abs(float(audio["duration"]) - DURATION) <= 2 / SAMPLE_RATE, "Audio container duration changed")
    require(abs(float(audio.get("start_time", 0))) <= 2 / SAMPLE_RATE, "Audio start shifted")
    require(abs(float(data["format"]["duration"]) - DURATION) <= 1 / 600, "MP4 duration changed")
    return {"width": WIDTH, "height": HEIGHT, "fps": FPS, "frames": count,
            "video_duration_seconds": float(video["duration"]), "audio_duration_seconds": float(audio["duration"]),
            "video_start_seconds": float(video.get("start_time", 0)), "audio_start_seconds": float(audio.get("start_time", 0)),
            "video_codec": video["codec_name"], "pixel_format": video["pix_fmt"], "color_space": "bt709", "color_range": "tv",
            "audio_codec": audio["codec_name"], "sample_rate": SAMPLE_RATE, "channels": 2,
            "decoded_video_frame_count_verified": count_frames}


def video_stream_sha(path: Path) -> str:
    result = run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-i", path,
                  "-map", "0:v:0", "-c:v", "copy", "-f", "hash", "-hash", "sha256", "-"])
    match = re.fullmatch(rb"SHA256=([0-9a-fA-F]{64})\s*", result.stdout.strip())
    require(match is not None, "Could not read encoded-video-stream SHA-256")
    return match.group(1).decode().lower()


def original_pcm(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wav:
        require((wav.getframerate(), wav.getnchannels(), wav.getsampwidth(), wav.getnframes()) ==
                (SAMPLE_RATE, 2, 2, SAMPLES), "Original WAV is not exact 40-second PCM16 stereo")
        samples = np.frombuffer(wav.readframes(SAMPLES), dtype="<i2").reshape(-1, 2).astype(np.float32) / 32768.0
    require(float(np.max(np.abs(samples))) < 1, "Original WAV contains clipped samples")
    return samples


def decoded_audio(path: Path) -> np.ndarray:
    result = run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror", "-i", path,
                  "-map", "0:a:0", "-vn", "-c:a", "pcm_f32le", "-ar", str(SAMPLE_RATE), "-ac", "2", "-f", "f32le", "-"])
    require(len(result.stdout) % 8 == 0, "Decoded stereo PCM byte count is invalid")
    samples = np.frombuffer(result.stdout, dtype="<f4").reshape(-1, 2)
    require(np.isfinite(samples).all(), "Non-finite decoded audio")
    require(float(np.max(np.abs(samples))) < 1.0, "Decoded audio contains clipped samples")
    return samples


def db(value: float) -> float:
    return 20 * math.log10(max(value, 1e-12))


def loudness(path: Path) -> dict:
    result = run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", path,
                  "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"])
    summary = result.stderr.decode("utf-8", "replace").rsplit("Summary:", 1)[-1]
    patterns = {"integrated_lufs": r"Integrated loudness:\s*I:\s*([-+\d.]+)\s+LUFS",
                "loudness_range_lu": r"Loudness range:\s*LRA:\s*([-+\d.]+)\s+LU",
                "true_peak_dbtp": r"True peak:\s*Peak:\s*([-+\d.]+)\s+dBFS"}
    measured = {}
    for key, pattern in patterns.items():
        match = re.search(pattern, summary)
        require(match is not None, f"Missing EBU R128 measurement: {key}")
        measured[key] = float(match.group(1))
        require(math.isfinite(measured[key]), f"Non-finite loudness measurement: {key}")
    require(measured["true_peak_dbtp"] < 0, "True peak reaches clipping")
    measured["method"] = "FFmpeg ebur128=peak=true, measured from this file's decoded audio"
    return measured


def timing_windows(original: np.ndarray, mastered: np.ndarray, receipt: dict) -> dict:
    events = [event for event in receipt.get("events", []) if .2 <= float(event["time"]) <= 39.8]
    if len(events) > 6:
        indices = sorted({round(i * (len(events) - 1) / 5) for i in range(6)})
        events = [events[i] for i in indices]
    source_mono = original.mean(axis=1, dtype=np.float64)
    master_mono = mastered.mean(axis=1, dtype=np.float64)
    checks = []
    radius = 512
    for event in events:
        center = round(float(event["time"]) * SAMPLE_RATE)
        start, end = center - 1200, center + 3600
        ref = source_mono[start:end].copy()
        ref -= ref.mean()
        if float(np.sqrt(np.mean(ref * ref))) < 1e-6:
            continue
        target = master_mono[start - radius:end + radius].copy()
        target -= target.mean()
        require(len(target) == len(ref) + 2 * radius, "Timing window extends beyond the soundtrack")
        lag = int(np.argmax(np.correlate(target, ref, mode="valid"))) - radius
        require(abs(lag) <= 2, f"Mastering shifted event at {event['time']} by {lag} samples")
        checks.append({"event_time_seconds": float(event["time"]), "event_type": event.get("type"), "lag_samples": lag})
    quiet = []
    for start, end in receipt.get("silence_windows", []):
        a, b = round(float(start) * SAMPLE_RATE), round(float(end) * SAMPLE_RATE)
        require(0 <= a < b <= SAMPLES, "Invalid authored silence window")
        quiet.append({"start_seconds": start, "end_seconds": end,
                      "original_rms_dbfs": db(float(np.sqrt(np.mean(original[a:b].astype(np.float64) ** 2)))),
                      "mastered_rms_dbfs": db(float(np.sqrt(np.mean(mastered[a:b].astype(np.float64) ** 2))))})
    return {"original_samples_per_channel": len(original), "mastered_samples_per_channel": len(mastered),
            "event_window_checks": checks, "permitted_measurement_tolerance_samples": 2,
            "authored_silence_windows": quiet, "timeline_edits": False}


def mastering_filter(gain_db: float, limit_dbfs: float) -> str:
    ceiling = 10 ** (limit_dbfs / 20)
    return (f"aresample=192000,volume={gain_db:.9g}dB,"
            f"alimiter=limit={ceiling:.12g}:attack=5:release=50:level=false:latency=true,aresample=48000")


def master_wav(source: Path, target: Path, gain_db: float, limit_dbfs: float) -> str:
    target.parent.mkdir(parents=True, exist_ok=True)
    chain = mastering_filter(gain_db, limit_dbfs)
    run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror", "-y", "-i", source,
         "-map", "0:a:0", "-af", chain, "-ar", str(SAMPLE_RATE), "-ac", "2", "-c:a", "pcm_s24le",
         "-t", "40.000000000", target])
    return chain


def execute(input_dir: Path, request_path: Path, out: Path) -> dict:
    started = time.perf_counter()
    started_utc = utc()
    input_dir, out = input_dir.resolve(), out.resolve()
    require(input_dir != out and not out.is_relative_to(input_dir), "Output must be separate from the original artifact")
    request = json.loads(request_path.read_text())
    source_run = str(int(request["source_run_id"]))
    source_commit = str(request["source_commit"])
    require(re.fullmatch(r"[0-9a-f]{40}", source_commit) is not None, "Invalid original source commit")
    require(request["source_artifact_name"] == f"stickman-full-native-candidates-{source_run}", "Unexpected native artifact name")
    gain_db, limit_dbfs = float(request["gain_db"]), float(request["limit_dbfs"])
    require(math.isfinite(gain_db) and 0 <= gain_db <= 12, "Gain must be finite and between 0 and 12 dB")
    require(math.isfinite(limit_dbfs) and -12 <= limit_dbfs <= -1, "Limiter ceiling must retain at least 1 dB of headroom")
    indices = list(input_dir.rglob("ASSEMBLY_INDEX.json"))
    require(len(indices) == 1, "Expected exactly one original ASSEMBLY_INDEX.json")
    index_path = indices[0]
    base = index_path.parent
    index = json.loads(index_path.read_text())
    require(index["stage"] in ("FULL_NATIVE_TECHNICAL_CANDIDATE", "MIXED_NATIVE_BOUNDED_REPAIR"), "Source is not a complete native assembly")
    require(index["github_sha"] == source_commit and str(index["github_run_id"]) == source_run,
            "Original run or commit does not match the request")
    records = index["episodes"]
    require(len(records) == 5 and {str(item["episode"]).zfill(2) for item in records} == EPISODES,
            "Expected exactly five distinct episodes")
    overlay = index.get("provenance") if index["stage"] == "MIXED_NATIVE_BOUNDED_REPAIR" else None
    if index["stage"] == "MIXED_NATIVE_BOUNDED_REPAIR":
        require(isinstance(overlay, dict) and bool(overlay), "Mixed native input is missing explicit overlay provenance")
    if overlay:
        require(overlay["base_source_commit"] == source_commit and str(overlay["base_run_id"]) == source_run, "Overlay baseline provenance mismatch")
        require(overlay["patch_source_commit"] == request["patch_source_commit"] and str(overlay["patch_run_id"]) == str(request["patch_run_id"]), "Overlay patch provenance mismatch")
        require(overlay["preserved_frames_exact"] == 780 and overlay["patch_frames_exact"] == 420 and
                overlay["encoded_packet_payloads_unchanged"] is True and overlay["image_reencoding"] is False, "Overlay proof is incomplete")
        require(sha(source_file(base, "BASE_ASSEMBLY_INDEX.json")) == overlay["base_index_sha256"], "Original base index identity changed")
        for path_key, hash_key in (("geometry_equivalence_path", "geometry_equivalence_sha256"), ("pixel_proof_path", "pixel_proof_sha256")):
            require(sha(source_file(base, overlay[path_key])) == overlay[hash_key], "Overlay proof identity changed")
        proof = json.loads(source_file(base, overlay["pixel_proof_path"]).read_text())
        require(proof["status"] == "PASS_EXACT_ENCODED_AND_DECODED_OVERLAY" and proof["total_frames"] == 1200 and
                proof["actual_output_decoded_md5"] == proof["expected_output_decoded_md5"] and
                proof["actual_packet_sha256"] == proof["expected_packet_sha256"], "Overlay packet or decoded-pixel proof failed")

    validated = []
    for record in sorted(records, key=lambda item: str(item["episode"]).zfill(2)):
        episode = str(record["episode"]).zfill(2)
        filename = str(record["filename"])
        require(filename.startswith(f"EP{episode}_") and filename.endswith("_1080P30.mp4"), "Unexpected native filename")
        video = source_file(base, filename)
        wav = source_file(base, f"EP{episode}_ORIGINAL_SCORE.wav")
        audio_path = source_file(base, f"EP{episode}_ORIGINAL_SCORE.audio.json")
        assembly_path = source_file(base, f"EP{episode}_ASSEMBLY_RECEIPT.json")
        audio = json.loads(audio_path.read_text())
        require(json.loads(assembly_path.read_text()) == record, "Native assembly receipt disagrees with its index")
        require(audio == record["audio"], "Original WAV receipt disagrees with its native index")
        require(sha(video) == record["sha256"], f"EP{episode} original MP4 checksum mismatch")
        require(sha(wav) == audio["wav_sha256"], f"EP{episode} original WAV checksum mismatch")
        require(str(audio["episode"]).zfill(2) == episode, "Original audio episode mismatch")
        if overlay and episode == "05":
            require(record["sha256"] == overlay["output_mp4_sha256"] and record["base_mp4_sha256"] == overlay["base_mp4_sha256"], "Repaired EP05 movie identity mismatch")
            require([(span["start"], span["end"], span["origin"]) for span in record["provenance_range"]] ==
                    [(0, 300, "base"), (300, 480, "patch"), (480, 780, "base"), (780, 1020, "patch"), (1020, 1200, "base")], "Repaired EP05 range provenance changed")
        require((int(audio["sample_rate"]), int(audio["channels"]), int(audio["samples_per_channel"])) ==
                (SAMPLE_RATE, 2, SAMPLES), "Original audio receipt has an unexpected sample profile")
        native_profile = probe(video, count_frames=False)
        validated.append((episode, record, video, wav, audio_path, assembly_path, audio, native_profile))

    out.mkdir(parents=True, exist_ok=True)
    provenance = out / "source_provenance"
    provenance.mkdir(exist_ok=True)
    shutil.copyfile(index_path, provenance / "ASSEMBLY_INDEX.json")
    if overlay:
        for name in ("BASE_ASSEMBLY_INDEX.json", "BASE_EP05_ASSEMBLY_RECEIPT.json", "EP05_R04_GEOMETRY_EQUIVALENCE.json",
                     "EP05_OVERLAY_PIXEL_PROOF.json", "EP05_OVERLAY_RECEIPT.json"):
            shutil.copyfile(source_file(base, name), provenance / name)
    shutil.copyfile(request_path, out / "audio_master_request.json")
    post_commit = os.environ.get("GITHUB_SHA", "LOCAL_UNCOMMITTED_CHECK")
    post_run = os.environ.get("GITHUB_RUN_ID")
    ffmpeg_version = run(["ffmpeg", "-version"]).stdout.decode().splitlines()[0]
    context = {"base_render_source_commit": source_commit, "base_render_run_id": source_run,
               "patch_render_source_commit": overlay["patch_source_commit"] if overlay else None,
               "patch_render_run_id": overlay["patch_run_id"] if overlay else None,
               "base_source_artifact_name": request["source_artifact_name"], "native_input_stage": index["stage"],
               "native_input_index_sha256": sha(index_path), "overlay_provenance": overlay,
               "post_source_commit": post_commit, "post_run_id": post_run,
               "post_tool_sha256": sha(Path(__file__)), "request_sha256": sha(request_path),
               "ffmpeg_version": ffmpeg_version}
    preset = {"gain_db": gain_db, "limiter_dbfs": limit_dbfs, "oversampling_rate": 192000,
              "attack_ms": 5, "release_ms": 50, "automatic_makeup_level": False,
              "latency_compensation": True, "output_sample_rate": SAMPLE_RATE,
              "lossless_master_pcm_bits": 24, "aac_bitrate": "256k", "timeline_edits": False}
    results = []
    for episode, original, video, wav, audio_path, assembly_path, audio, native_profile in validated:
        film_started = time.perf_counter()
        phase = time.perf_counter()
        source_stream_sha = video_stream_sha(video)
        source_samples = original_pcm(wav)
        source_loudness = loudness(wav)
        for source in (wav, audio_path, assembly_path):
            shutil.copyfile(source, provenance / source.name)
        require(sha(provenance / wav.name) == audio["wav_sha256"], "Preserved original WAV checksum changed")
        timings = {"source_verification_seconds": round(time.perf_counter() - phase, 4)}

        phase = time.perf_counter()
        master = out / f"EP{episode}_MASTERED_SCORE.wav"
        chain = master_wav(wav, master, gain_db, limit_dbfs)
        mastered_samples = decoded_audio(master)
        require(len(mastered_samples) == SAMPLES, "Lossless master sample count changed")
        sync = timing_windows(source_samples, mastered_samples, audio)
        timings["lossless_master_and_timing_seconds"] = round(time.perf_counter() - phase, 4)

        phase = time.perf_counter()
        final = out / original["filename"]
        run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror", "-y", "-i", video, "-i", master,
             "-map", "0:v:0", "-map", "1:a:0", "-map_metadata", "0", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
             "-ar", str(SAMPLE_RATE), "-ac", "2", "-frames:v", str(FRAMES), "-t", "40.000000000",
             "-video_track_timescale", "30000", "-movflags", "+faststart", final])
        timings["audio_mux_seconds"] = round(time.perf_counter() - phase, 4)

        phase = time.perf_counter()
        final_stream_sha = video_stream_sha(final)
        require(final_stream_sha == source_stream_sha, f"EP{episode} encoded native video stream changed")
        final_profile = probe(final, count_frames=True)
        final_loudness = loudness(final)
        aac_samples = decoded_audio(final)
        require(SAMPLES <= len(aac_samples) < SAMPLES + 1024, "AAC decoded length exceeds its expected final-frame padding")
        sample_peak = float(np.max(np.abs(aac_samples)))
        timings["final_packet_frame_audio_verification_seconds"] = round(time.perf_counter() - phase, 4)
        timings["film_total_seconds"] = round(time.perf_counter() - film_started, 4)
        record = {"episode": episode, "title": original["title"], "filename": final.name,
                  "sha256": sha(final), "bytes": final.stat().st_size,
                  "status": "TECHNICAL_AUDIO_MASTER_CANDIDATE", "context": context,
                  "native_input_mp4_sha256": original["sha256"], "base_r03_mp4_sha256": original.get("base_mp4_sha256", original["sha256"]),
                  "original_wav_sha256": audio["wav_sha256"], "original_audio_receipt_sha256": sha(audio_path),
                  "native_input_assembly_receipt_sha256": sha(assembly_path), "native_input_source_sha256": original["source_sha256"],
                  "base_source_sha256": original.get("base_source_sha256", original["source_sha256"]),
                  "provenance_range": original.get("provenance_range", [{"start": 0, "end": 1200, "origin": "base", "source_commit": source_commit, "run_id": source_run}]),
                  "preserved_original_wav": str((provenance / wav.name).relative_to(out)),
                  "mastered_wav": master.name, "mastered_wav_sha256": sha(master),
                  "native_encoded_video_sha256_before": source_stream_sha,
                  "native_encoded_video_sha256_after": final_stream_sha, "native_video_stream_unchanged": True,
                  "video_identity_scope": "Native input after any separately verified bounded repair; the audio master changes no video packets.",
                  "video_hash_method": "ffmpeg -map 0:v:0 -c:v copy -f hash -hash sha256",
                  "native_input_profile": native_profile, "validation": final_profile, "preset": preset,
                  "filter": chain, "original_wav_loudness": source_loudness, "final_aac_loudness": final_loudness,
                  "final_aac_decoded_samples_per_channel": len(aac_samples),
                  "aac_codec_padding_samples_beyond_container_duration": len(aac_samples) - SAMPLES,
                  "final_aac_sample_peak_dbfs": db(sample_peak), "mastered_wav_sample_peak_dbfs": db(float(np.max(np.abs(mastered_samples)))),
                  "timing_validation": sync, "timings": timings, "completed_utc": utc(),
                  "aesthetic_approval": "Not implied by technical validation; retain separate image, motion and story/audio review."}
        write_json(out / f"EP{episode}_MASTER_RECEIPT.json", record)
        results.append(record)
        print(json.dumps({"episode": episode, "status": record["status"], "native_video_unchanged": True,
                          "integrated_lufs": final_loudness["integrated_lufs"],
                          "true_peak_dbtp": final_loudness["true_peak_dbtp"], "elapsed_seconds": timings["film_total_seconds"]}), flush=True)

    result = {"stage": "AUDIO_MASTER_TECHNICAL_CANDIDATE", "context": context, "preset": preset,
              "started_utc": started_utc, "completed_utc": utc(), "elapsed_seconds": round(time.perf_counter() - started, 4),
              "episode_count": len(results), "native_video_streams_unchanged": all(item["native_video_stream_unchanged"] for item in results),
              "episodes": results, "subjective_audio_review": "Not performed by this tool.",
              "aesthetic_approval": "Not implied by workflow success or numerical measurements."}
    write_json(out / "MASTER_INDEX.json", result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, dest="input_dir")
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    result = execute(args.input_dir, args.request, args.out)
    print(json.dumps({"stage": result["stage"], "episode_count": result["episode_count"],
                      "native_video_streams_unchanged": result["native_video_streams_unchanged"],
                      "elapsed_seconds": result["elapsed_seconds"]}), flush=True)


if __name__ == "__main__":
    main()
