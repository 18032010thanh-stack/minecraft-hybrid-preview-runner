#!/usr/bin/env python3
"""Export delivery previews from the five completed, mastered MP4 files.

Usage:
    python delivery_tools/make_preview_boards.py --input FINAL_FOLDER --output PREVIEWS

The input folder must contain MASTER_INDEX.json and its five final MP4s. This
tool decodes selected existing video frames; it does not render new animation,
generate artwork, consult reference media, or alter the videos. Film sheets
retain the complete 1080x1920 decoded frame in each of four columns. The poster
uses exact 9:16 resizing with small side padding; neither export crops a frame.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont, __version__ as PILLOW_VERSION


FPS = 30
WIDTH, HEIGHT = 1080, 1920
SHEET_HEADER, SHEET_TIMES, SHEET_FOOTER = 190, 88, 220
SHEET_SIZE = (4320, SHEET_HEADER + SHEET_TIMES + HEIGHT + SHEET_FOOTER)
POSTER_SIZE = (2400, 3100)
POSTER_HEADER, POSTER_CELL_W, POSTER_CELL_H = 120, 800, 1490
# 792:1408 is exactly 9:16. Four pixels of padding on each side of an 800px cell.
POSTER_PORTRAIT = (792, 1408)
DARK, PANEL = (15, 21, 30), (23, 30, 40)
WHITE, MUTED, LINE = (244, 246, 249), (175, 188, 202), (64, 76, 91)
JPEG_SETTINGS = {"quality": 94, "subsampling": 0, "optimize": True, "progressive": True}

FILMS = {
    "01": {"title": "CARRY EACH OTHER", "times": [4, 11.5, 27, 36.5], "poster_index": 3,
           "beats": [
               ("A hurried crossing", "The traveler passes a quiet repairer."),
               ("The bridge gives way", "A fall turns haste into a need for help."),
               ("A shared lift", "Both take hold of the replacement board."),
               ("Across, together", "The repaired bridge carries them both.")]},
    "02": {"title": "FIND THE RHYTHM", "times": [6, 15, 28, 37.5], "poster_index": 2,
           "beats": [
               ("Different strokes", "Two rowers work without a shared rhythm."),
               ("A beat to follow", "A quiet tap creates a common starting point."),
               ("Through the lock", "Matched strokes turn effort into progress."),
               ("A shared finish", "A small salute marks what changed.")]},
    "03": {"title": "NOT WASTED", "times": [6, 9, 22, 33.5], "poster_index": 3,
           "beats": [
               ("Reaching too high", "The growing vessel demands a steadier touch."),
               ("The form collapses", "The failed shape falls back onto the wheel."),
               ("Made from what remains", "Patient hands give the clay another form."),
               ("Room for something new", "A flower finds its place in the finished bowl.")]},
    "04": {"title": "THE WAY BACK", "times": [5.5, 13, 26.6, 34], "poster_index": 3,
           "beats": [
               ("A reason to turn back", "A spilled bag interrupts the rush."),
               ("Picking up the pieces", "The courier recovers the scattered belongings."),
               ("A second chance to arrive", "The offered scooter keeps the delivery moving."),
               ("Kindness reaches home", "The plant reaches the window garden.")]},
    "05": {"title": "KEEP THE BEAT", "times": [5, 18.6, 23, 38.7], "poster_index": 3,
           "beats": [
               ("Practice in an empty plaza", "The performer keeps time without an audience."),
               ("A broken stick", "A sudden interruption leaves the rhythm hanging."),
               ("A new way to play", "Empty hands restart the beat."),
               ("An audience, at last", "The performer bows to the gathered listeners.")]},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def run(args):
    command = [str(value) for value in args]
    result = subprocess.run(command, capture_output=True, timeout=180)
    if result.returncode:
        raise RuntimeError(f"{command[0]} failed: " + result.stderr.decode("utf-8", "replace")[-6000:])
    return result


def stamp(seconds):
    millis = round(float(seconds) * 1000)
    return f"{millis // 60000:02d}:{millis // 1000 % 60:02d}.{millis % 1000:03d}"


def text(draw, xy, value, font, fill=WHITE):
    draw.text(xy, value, font=font, fill=fill, anchor="lt")


def wrapped(draw, xy, value, font, width, fill=MUTED, spacing=9):
    words, lines, line = value.split(), [], ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if line and draw.textlength(candidate, font=font) > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    line_height = font.getbbox("Ag")[3] - font.getbbox("Ag")[1] + spacing
    for index, line in enumerate(lines):
        text(draw, (xy[0], xy[1] + index * line_height), line, font, fill)
    return len(lines) * line_height


def inspect_input(path):
    args = ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]
    probe = json.loads(run(args).stdout)
    videos = [s for s in probe["streams"] if s["codec_type"] == "video"]
    audios = [s for s in probe["streams"] if s["codec_type"] == "audio"]
    require(len(videos) == 1 and len(audios) >= 1, "Expected a final movie with video and mastered audio")
    video = videos[0]
    require((video["width"], video["height"]) == (WIDTH, HEIGHT), "Expected native 1080x1920 input")
    require(Fraction(video["avg_frame_rate"]) == FPS, "Expected 30 fps input")
    require(video.get("sample_aspect_ratio", "1:1") in ("1:1", "N/A"), "Input has nonsquare pixels")
    duration = float(video.get("duration", probe["format"]["duration"]))
    require(abs(duration - 40) < 1 / FPS, "Expected a complete 40-second film")
    if video.get("nb_frames") not in (None, "N/A"):
        require(int(video["nb_frames"]) == 1200, "Expected 1200 native frames")
    return {"width": WIDTH, "height": HEIGHT, "fps": FPS, "duration_seconds": duration,
            "codec": video["codec_name"], "audio_streams": len(audios),
            "probe_command": [str(value) for value in args]}


def extract_frames(video, episode, times, temporary):
    indices = [round(float(t) * FPS) for t in times]
    require(all(abs(n / FPS - t) < 1e-8 for n, t in zip(indices, times)), "Requested time is not on the 30 fps frame grid")
    pattern = temporary / f"EP{episode}_%02d.png"
    select = "+".join(f"eq(n\\,{n})" for n in indices)
    filters = f"select={select},format=rgb24,showinfo"
    args = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "info", "-xerror", "-y",
            "-i", video, "-map", "0:v:0", "-an", "-sn", "-dn", "-vf", filters,
            "-fps_mode", "passthrough", "-frames:v", str(len(indices)), "-c:v", "png",
            "-pix_fmt", "rgb24", "-compression_level", "3", pattern]
    log = run(args).stderr.decode("utf-8", "replace")
    matches = re.findall(r"\bn:\s*(\d+)\s+pts:\s*(-?\d+)\s+pts_time:\s*([-+\d.eE]+)", log)
    require(len(matches) == len(indices), f"EP{episode}: selected frame timestamps are incomplete")
    images, records = [], []
    for order, (frame_index, requested, match) in enumerate(zip(indices, times, matches), 1):
        selected_order, pts, actual = int(match[0]), int(match[1]), float(match[2])
        require(selected_order == order - 1, "Selected frame order changed")
        require(abs(actual - requested) < 1e-4, f"EP{episode}: actual decoded timestamp differs from requested time")
        png = temporary / f"EP{episode}_{order:02d}.png"
        with Image.open(png) as source:
            require(source.size == (WIDTH, HEIGHT), "Frame dimensions changed during extraction")
            image = source.convert("RGB")
        images.append(image)
        records.append({"requested_seconds": requested, "decoded_pts_seconds": actual,
                        "decoded_pts": pts, "production_frame_zero_based": frame_index,
                        "decoded_png_sha256": sha(png),
                        "decoded_rgb_sha256": hashlib.sha256(image.tobytes()).hexdigest(),
                        "dimensions": [WIDTH, HEIGHT]})
    return images, records, [str(value) for value in args]


def save_jpeg(image, path):
    image.save(path, "JPEG", **JPEG_SETTINGS)
    return {"filename": path.name, "sha256": sha(path), "bytes": path.stat().st_size,
            "width": image.width, "height": image.height}


def make_sheet(episode, film, frames, font, bold):
    board = Image.new("RGB", SHEET_SIZE, DARK)
    draw = ImageDraw.Draw(board)
    text(draw, (60, 38), f"EP{episode}  {film['title']}", bold(74))
    text(draw, (64, 132), "Four moments from the finished film", font(32), MUTED)
    right = "40 SECONDS  /  ORIGINAL SHORT"
    text(draw, (SHEET_SIZE[0] - 60 - draw.textlength(right, font=font(30)), 68), right, font(30), MUTED)
    image_y = SHEET_HEADER + SHEET_TIMES
    for column, (frame, seconds, beat) in enumerate(zip(frames, film["times"], film["beats"])):
        x = column * WIDTH
        draw.rectangle((x, SHEET_HEADER, x + WIDTH - 1, image_y - 1), fill=PANEL)
        text(draw, (x + 42, SHEET_HEADER + 28), f"{column + 1:02d}   /   {stamp(seconds)}", font(31))
        board.paste(frame, (x, image_y))
        footer_y = image_y + HEIGHT
        text(draw, (x + 42, footer_y + 34), beat[0], bold(40))
        used = wrapped(draw, (x + 42, footer_y + 104), beat[1], font(31), WIDTH - 84)
        require(104 + used < SHEET_FOOTER, "A story beat exceeds the footer")
    return board


def make_poster(portraits, font, bold):
    poster = Image.new("RGB", POSTER_SIZE, DARK)
    draw = ImageDraw.Draw(poster)
    text(draw, (40, 25), "FIVE ORIGINAL SHORTS", bold(46))
    text(draw, (42, 82), "Small choices. Shared moments.", font(24), MUTED)
    header_right = "5 FILMS  /  40 SECONDS EACH"
    text(draw, (POSTER_SIZE[0] - 42 - draw.textlength(header_right, font=font(25)), 48), header_right, font(25), MUTED)
    placements = []
    for index, (episode, film) in enumerate(FILMS.items()):
        x, y = index % 3 * POSTER_CELL_W, POSTER_HEADER + index // 3 * POSTER_CELL_H
        portrait = portraits[episode].resize(POSTER_PORTRAIT, Image.Resampling.LANCZOS)
        poster.paste(portrait, (x + 4, y))
        label_y = y + POSTER_PORTRAIT[1]
        seconds = film["times"][film["poster_index"]]
        text(draw, (x + 26, label_y + 12), f"EPISODE {episode}   /   {stamp(seconds)}", font(19), MUTED)
        text(draw, (x + 26, label_y + 43), film["title"], bold(31))
        placements.append({"episode": episode, "seconds": seconds, "cell": [index // 3, index % 3],
                           "portrait_box": [x + 4, y, x + 4 + 792, y + 1408], "crop": False})
    x, y = 1600, POSTER_HEADER + POSTER_CELL_H
    draw.rectangle((x, y, x + 799, y + POSTER_CELL_H - 1), fill=PANEL)
    text(draw, (x + 66, y + 170), "THE COLLECTION", font(24), MUTED)
    text(draw, (x + 62, y + 240), "STICKMAN", bold(72))
    text(draw, (x + 62, y + 330), "STORIES", bold(72))
    wrapped(draw, (x + 66, y + 465), "Five original films about help, patience and finding a way forward.", font(31), 660)
    draw.line((x + 66, y + 610, x + 730, y + 610), fill=LINE, width=2)
    for order, (episode, film) in enumerate(FILMS.items()):
        text(draw, (x + 66, y + 665 + order * 67), f"{episode}   {film['title']}", font(27))
    text(draw, (x + 66, y + 1058), "40 seconds per film", font(31), MUTED)
    text(draw, (x + 66, y + 1110), "1080 × 1920  /  30 fps", font(29), MUTED)
    wrapped(draw, (x + 66, y + 1240), "Selected frames from the finished films.", font(26), 650)
    return poster, placements


def execute(input_dir, output, regular_path, bold_path):
    input_dir, output = input_dir.resolve(), output.resolve()
    direct = input_dir / "MASTER_INDEX.json"
    candidates = [direct] if direct.is_file() else sorted(input_dir.rglob("MASTER_INDEX.json"))
    require(len(candidates) == 1, "Expected exactly one MASTER_INDEX.json in the final input folder")
    index_path = candidates[0]
    index = json.loads(index_path.read_text())
    records = {str(item["episode"]).zfill(2): item for item in index["episodes"]}
    require(len(index["episodes"]) == 5 and set(records) == set(FILMS), "Expected five distinct mastered films")
    require(regular_path.is_file() and bold_path.is_file(), "Supply existing TrueType font paths with --font and --font-bold")
    font = lambda size: ImageFont.truetype(str(regular_path), size)
    bold = lambda size: ImageFont.truetype(str(bold_path), size)
    output.mkdir(parents=True, exist_ok=True)
    receipt = {"stage": "FINAL_MP4_PREVIEW_EXPORT", "created_utc": datetime.now(timezone.utc).isoformat(),
               "master_index_path": str(index_path), "master_index_sha256": sha(index_path),
               "export_tool_sha256": sha(Path(__file__)), "pillow_version": PILLOW_VERSION,
               "ffmpeg_version": run(["ffmpeg", "-version"]).stdout.decode().splitlines()[0],
               "fonts": [{"path": str(p), "sha256": sha(p)} for p in (regular_path, bold_path)],
               "settings": {"jpeg": JPEG_SETTINGS, "sheet_size": list(SHEET_SIZE),
                            "sheet_frame_size": [WIDTH, HEIGHT], "sheet_frame_resizing": False,
                            "poster_size": list(POSTER_SIZE), "poster_portrait_size": list(POSTER_PORTRAIT),
                            "poster_resampling": "Pillow LANCZOS", "poster_aspect_ratio": "9:16 exactly",
                            "frame_crop": False, "new_animation_rendered": False,
                            "source": "Decoded pixels from final indexed MP4s; JPEG exports are lossy at quality 94."},
               "episodes": [], "outputs": []}
    portraits = {}
    with tempfile.TemporaryDirectory(prefix="stickman-final-preview-") as temporary:
        for episode, film in FILMS.items():
            record = records[episode]
            base = index_path.parent.resolve()
            video = (base / record["filename"]).resolve()
            require(video.is_relative_to(base) and video.suffix.lower() == ".mp4", "Invalid indexed video path")
            require(video.name.startswith(f"EP{episode}_"), "Indexed video episode mismatch")
            input_sha = sha(video)
            require(input_sha == record["sha256"], f"EP{episode}: final MP4 checksum differs from MASTER_INDEX")
            profile = inspect_input(video)
            frames, extracted, command = extract_frames(video, episode, film["times"], Path(temporary))
            slug = re.sub(r"[^A-Z0-9]+", "_", film["title"]).strip("_")
            target = output / f"EP{episode}_{slug}_PREVIEW.jpg"
            exported = save_jpeg(make_sheet(episode, film, frames, font, bold), target)
            receipt["outputs"].append(exported)
            receipt["episodes"].append({"episode": episode, "title": film["title"],
                                        "input_video_path": str(video), "input_video_sha256": input_sha,
                                        "input_profile": profile, "frames": extracted,
                                        "story_beats": film["beats"], "ffmpeg_command": command,
                                        "temporary_png_files_retained": False, "preview": exported})
            portraits[episode] = frames[film["poster_index"]].copy()
            print(f"EP{episode}: {target.name}", flush=True)
    poster, placements = make_poster(portraits, font, bold)
    receipt["outputs"].append(save_jpeg(poster, output / "FIVE_STICKMAN_FILMS_POSTER.jpg"))
    receipt["poster_frames"] = placements
    receipt_path = output / "PREVIEW_EXPORT_RECEIPT.json"
    receipt_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    return receipt_path


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", required=True, type=Path, dest="input_dir")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--font", type=Path, default=Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
    parser.add_argument("--font-bold", type=Path, default=Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
    args = parser.parse_args()
    print(execute(args.input_dir, args.output, args.font, args.font_bold))


if __name__ == "__main__":
    main()
