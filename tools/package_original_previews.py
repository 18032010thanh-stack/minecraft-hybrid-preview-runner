"""Cloud-side Foley, encoding, contact sheets and machine-readable media checks."""

import argparse
import hashlib
import json
import math
import shutil
import struct
import subprocess
import wave
from pathlib import Path
from random import Random
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT/"specs/original_preview_pair.json").read_text(encoding="utf-8"))
FPS = SPEC["fps"]
RATE = 48000
TAU = math.tau

# Time, duration, start frequency, end frequency, peak amplitude, noise fraction.
CUES = {
    "A": [(1.17, .12, 630, 210, .24, .21), (1.21, 1.44, 115, 138, .11, .32),
          (2.56, .43, 270, 100, .15, .75), (3.13, 2.95, 150, 245, .13, .56),
          (5.39, .26, 170, 66, .16, .64), (6.12, .35, 320, 95, .13, .73),
          (7.34, .30, 310, 235, .075, .20), (8.03, .32, 735, 602, .15, .13)],
    "B": [(.68, .17, 170, 93, .12, .63), (1.53, .19, 150, 92, .15, .60),
          (2.04, .30, 130, 72, .25, .76), (2.68, .38, 116, 48, .24, .56),
          (2.77, .38, 480, 212, .12, .72), (3.48, .15, 125, 73, .10, .58),
          (4.24, .24, 175, 82, .14, .63), (5.55, .26, 169, 64, .27, .55),
          (6.26, .14, 147, 76, .115, .73), (6.71, .15, 155, 79, .14, .65),
          (7.20, .14, 143, 72, .105, .73), (7.66, .14, 162, 84, .12, .67),
          (8.22, .34, 441, 299, .10, .08)]
}


def command(*args):
    subprocess.run([str(s) for s in args], check=True)


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def foley(video, dest, duration):
    random = Random(421 if video == "A" else 627)
    samples = [0.0]*round(duration*RATE)
    for when, length, start, end, amp, noise in CUES[video]:
        n = round(length*RATE)
        for i in range(n):
            u = i/n
            seconds = i/RATE
            clipped_edges = min(1, u*22, (1-u)*13)
            shape = clipped_edges*math.exp(-u*(.46 if length > 1 else 3.6))
            freq_phase = TAU*seconds*(start+(end-start)*u/2)
            tone = math.sin(freq_phase)*.73+math.sin(freq_phase*2.02)*.27
            flutter = (.63+.37*math.sin(TAU*(13+19*u)*seconds)) if length > 1 else 1
            j = round(when*RATE)+i
            if j < len(samples):
                samples[j] += amp*shape*flutter*((1-noise)*tone+noise*random.uniform(-1, 1))
    with wave.open(str(dest), "wb") as audio:
        audio.setparams((1, 2, RATE, len(samples), "NONE", "not compressed"))
        audio.writeframes(b"".join(struct.pack("<h", round(max(-1, min(1, v))*32767)) for v in samples))


def probe(path, expected):
    result = subprocess.check_output(["ffprobe", "-v", "error", "-count_frames",
                                      "-show_entries", "stream=codec_type,width,height,avg_frame_rate,nb_read_frames,color_space,color_range,duration,codec_name",
                                      "-show_format", "-of", "json", str(path)], text=True)
    data = json.loads(result)
    picture = next(s for s in data["streams"] if s["codec_type"] == "video")
    sound = next(s for s in data["streams"] if s["codec_type"] == "audio")
    if ([picture["width"], picture["height"]] != SPEC["size"] or picture["avg_frame_rate"] != f"{FPS}/1"
            or int(picture["nb_read_frames"]) != expected or picture.get("color_space") != "bt709"
            or picture.get("color_range") != "tv" or sound["codec_name"] != "aac"
            or abs(float(sound["duration"])-expected/FPS) > .09):
        raise RuntimeError(f"Unexpected preview streams in {path.name}: {data['streams']}")
    return {"file": path.name, "sha256": digest(path), "frame_count": expected, "seconds": expected/FPS,
            "size": SPEC["size"], "fps": FPS, "video": picture, "audio": sound}


def package(raw, delivery):
    delivery.mkdir(parents=True, exist_ok=True)
    metrics = {"clips": {}, "runner": {}}
    started = perf_counter()
    outputs = []
    for video, spec in SPEC["videos"].items():
        started_clip = perf_counter()
        frames = raw/f"frames-{video}"
        all_indices = {int(path.stem) for path in frames.glob("[0-9][0-9][0-9][0-9][0-9].png")}
        if all_indices != set(range(spec["frames"])):
            raise ValueError(f"Unexpected frame coverage for {video}")
        wav = raw/f"foley-{video}.wav"
        foley(video, wav, spec["frames"]/FPS)
        path = delivery/(spec["file"]+".mp4")
        label = f"{video}   {spec['title'].upper()}"
        title = (f"drawtext=font=DejaVu Sans:text='{label}':fontsize=44:fontcolor=white:"
                 "x=66:y=104:box=1:boxcolor=0x233137@0.92:boxborderw=20:enable='lt(t,1.18)'")
        command("ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-framerate", FPS, "-i", frames/"%05d.png",
                "-i", wav, "-vf", title+",scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-c:a", "aac", "-b:a", "160k",
                "-af", "apad", "-t", f"{spec['frames']/FPS:.9f}", "-color_range", "tv",
                "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
                "-movflags", "+faststart", path)
        outputs.append(path)
        metrics["clips"][video] = probe(path, spec["frames"])
        selector = "+".join(f"eq(n,{i})" for i in spec["stills"])
        mode = "2D" if video == "A" else "HYBRID"
        command("ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", path,
                "-vf", f"select='{selector}',scale=262:466,tile=4x2:padding=8:margin=8",
                "-frames:v", 1, "-q:v", 2, delivery/f"VIDEO_{video}_CONTACT_SHEET.jpg")
        shutil.copy2(frames/f"{spec['representative']:05}.png", delivery/f"VIDEO_{video}_{mode}_STILL.png")
        for source in (raw/(spec["file"]+".blend"), raw/f"render-{video}.json"):
            shutil.copy2(source, delivery)
        metrics["runner"][video] = json.loads((raw/f"render-{video}.json").read_text(encoding="utf-8"))
        metrics["runner"][video]["package_sec"] = perf_counter()-started_clip
    listing = delivery/"concat.txt"
    listing.write_text("".join(f"file '{file.name}'\n" for file in outputs), encoding="ascii")
    combined = delivery/"TWO_ORIGINAL_VIDEOS_COMBINED_PREVIEW.mp4"
    command("ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", 0, "-i", listing,
            "-c", "copy", "-movflags", "+faststart", combined)
    listing.unlink()
    metrics["combined"] = probe(combined, sum(s["frames"] for s in SPEC["videos"].values()))
    metrics["package_wall_sec"] = perf_counter()-started
    (delivery/"PREVIEW_MEDIA_RECEIPT.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path)
    parser.add_argument("delivery", type=Path)
    args = parser.parse_args()
    package(args.frames, args.delivery)
