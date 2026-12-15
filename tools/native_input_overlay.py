"""Install only verified native data, preserving the checkout's public overrides.

The authenticated private-artifact receiver runs first. This second boundary
accepts only fixed asset paths and numbered V01/V05/V06 foreground JSON files;
it never installs code, keys, certificates, reference video or Git metadata.
No Blender import or render is needed for this preflight.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import time

PROJECT = Path(__file__).resolve().parents[1]
DEPENDENCIES = json.loads((PROJECT / "docs/native_input_dependencies.json").read_text())
ASSETS = {item["path"]: item for item in DEPENDENCIES["assets"]}
FRAME_COUNTS = {1: 269, 5: 734, 6: 489}
MANIFEST = "MANIFEST.private.json"
FORMAT = "minecraft-private-artifact-v1"
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_JSON_BYTES = 16 * 1024 * 1024
MAX_TOTAL_BYTES = 128 * 1024 * 1024
KNOWN_APPEARANCE_GAPS = {
    1: set(),
    5: {"note_block", "painting_match_video05"},
    6: {"ZOMBIE_SKIN_MATCH", "EXACT_AUTUMN_MOD_BIOME"},
}


def digest(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def foreground_path(video, frame):
    if video not in FRAME_COUNTS or type(frame) is not int or not 0 <= frame < FRAME_COUNTS[video]:
        raise ValueError("Native foreground frame is outside the authorized video range")
    family = "drawn" if video == 1 else "standalone"
    return f"src/{family}/data/video{video:02d}/{frame:06d}.json.gz"


def allowed_path(name):
    if not isinstance(name, str):
        return False
    path = PurePosixPath(name)
    if (not name or "\\" in name or "\0" in name or path.is_absolute()
            or any(part in ("", ".", "..") for part in name.split("/"))
            or path.as_posix() != name):
        return False
    if name in ASSETS:
        return path.suffix in (".png", ".hdr") and name.startswith("assets/")
    match = re.fullmatch(r"src/(drawn|standalone)/data/video(01|05|06)/(\d{6})\.json\.gz", name)
    if not match:
        return False
    video, frame = int(match[2]), int(match[3])
    return frame < FRAME_COUNTS[video] and name == foreground_path(video, frame)


def child(root, name):
    """Reject symlinks and special files in either the input or destination tree."""
    path = root
    parts = PurePosixPath(name).parts
    for index, part in enumerate(parts):
        path = path / part
        try:
            mode = path.lstat().st_mode
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(mode) or (index < len(parts) - 1 and not stat.S_ISDIR(mode)):
            raise ValueError("Native input path contains a symlink or non-directory")
        if index == len(parts) - 1 and not stat.S_ISREG(mode):
            raise ValueError("Native input must be a regular file")
    return path


def _asset_matches(path, name):
    record = ASSETS[name]
    if path.stat().st_size != record["bytes"] or digest(path) != record["sha256"]:
        raise ValueError("Native asset differs from the approved dependency: " + name)


def _private_files(root):
    manifest_path = child(root, MANIFEST)
    if not manifest_path.is_file() or manifest_path.stat().st_size > 1024 * 1024:
        raise ValueError("Verified private manifest is required")
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("format") != FORMAT or not isinstance(manifest.get("files"), list):
        raise ValueError("Invalid verified private manifest")
    records = {}
    for record in manifest["files"]:
        if (not isinstance(record, dict) or set(record) != {"path", "size", "sha256"}
                or not allowed_path(record["path"]) or record["path"] in records
                or type(record["size"]) is not int or not 0 < record["size"] <= MAX_FILE_BYTES
                or not isinstance(record["sha256"], str)
                or not re.fullmatch(r"[0-9a-f]{64}", record["sha256"])):
            raise ValueError("Private native bundle contains an unsafe or unapproved path/record")
        records[record["path"]] = record
    if not records or sum(record["size"] for record in records.values()) > MAX_TOTAL_BYTES:
        raise ValueError("Private native bundle is empty or exceeds its size bound")
    directory_allowlist = set()
    for name in list(ASSETS) + [foreground_path(video, 0) for video in FRAME_COUNTS]:
        directory_allowlist.update(parent.as_posix() for parent in PurePosixPath(name).parents if parent.as_posix() != ".")
    actual = set()
    for directory, directories, files in os.walk(root, followlinks=False):
        base = Path(directory)
        for name in directories:
            path = base / name
            if path.is_symlink() or path.relative_to(root).as_posix() not in directory_allowlist:
                raise ValueError("Private native bundle contains an unapproved directory")
        for name in files:
            relative = (base / name).relative_to(root).as_posix()
            path = child(root, relative)
            if relative == MANIFEST:
                continue
            actual.add(relative)
            record = records.get(relative)
            if record is None or path.stat().st_size != record["size"] or digest(path) != record["sha256"]:
                raise ValueError("Private native input differs from its verified manifest")
            if relative in ASSETS:
                _asset_matches(path, relative)
    if actual != set(records):
        raise ValueError("Private native manifest has missing files")
    return records


def _foreground_record(path, video, frame):
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError("Foreground exceeds its compressed size bound")
    try:
        with gzip.open(path, "rb") as stream:
            raw = stream.read(MAX_JSON_BYTES + 1)
        if len(raw) > MAX_JSON_BYTES:
            raise ValueError("Foreground exceeds its decoded size bound")
        data = json.loads(raw)
    except (OSError, EOFError, json.JSONDecodeError) as error:
        raise ValueError("Foreground is not valid native JSON geometry") from error
    if (not isinstance(data, dict) or data.get("schema") != "native-drawing-foreground/2"
            or type(data.get("source_frame")) is not int or data["source_frame"] != frame
            or data.get("source_fps") != 30 or data.get("size") != [1080, 1920]
            or data.get("video_id", video) != video
            or data.get("raster_planes") is not False
            or data.get("minecraft_background_included") is not False
            or not isinstance(data.get("shapes"), list)
            or not isinstance(data.get("source_decoded_sha256"), str)
            or not re.fullmatch(r"[0-9a-f]{64}", data["source_decoded_sha256"])):
        raise ValueError("Foreground metadata does not match the requested native frame")
    if not data["shapes"] and data.get("mask_pixels", 0) != 0:
        raise ValueError("Foreground claims an actor mask but contains no geometry")
    return {"path": foreground_path(video, frame), "frame": frame,
            "sha256": digest(path), "source_decoded_sha256": data["source_decoded_sha256"],
            "shape_count": len(data["shapes"])}


def prepare_native_inputs(checkout, private_input, video, frames):
    """Validate everything first, then copy only absent approved data files."""
    started = time.monotonic()
    checkout = Path(checkout).resolve(strict=True)
    frames = list(frames)
    if not frames or len(frames) != len(set(frames)):
        raise ValueError("Explicit unique native frames are required")
    required_foregrounds = [foreground_path(video, frame) for frame in frames]
    required_assets = [name for name, record in ASSETS.items() if video in record["videos"]]
    source = Path(private_input).resolve(strict=True) if private_input else None
    records, copies, preserved = {}, [], []
    if source is not None:
        if not source.is_dir() or source == checkout or checkout in source.parents or source in checkout.parents:
            raise ValueError("Verified private input must be outside the checkout")
        records = _private_files(source)
        tracked = set(subprocess.check_output(["git", "-C", str(checkout), "ls-files", "-z"], text=True).split("\0"))
        for name, record in records.items():
            target = child(checkout, name)
            if target.exists():
                if name in tracked:
                    preserved.append(name)
                elif target.stat().st_size != record["size"] or digest(target) != record["sha256"]:
                    raise ValueError("Conflicting untracked native data; stage from the merged checkout: " + name)
            else:
                copies.append(name)

    def resolved(name):
        target = child(checkout, name)
        if target.is_file():
            return target
        if name in records:
            return child(source, name)
        raise ValueError("Missing requested native foreground or required asset: " + name)

    # All requested frames and the video's complete asset union must pass before
    # any overlay writes or expensive Blender scene construction can happen.
    foregrounds = [_foreground_record(resolved(name), video, frame)
                   for frame, name in zip(frames, required_foregrounds)]
    for name in required_assets:
        _asset_matches(resolved(name), name)
    for name in copies:
        target = child(checkout, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive creation preserves every existing checkout override.
        with target.open("xb") as output, child(source, name).open("rb") as input_stream:
            os.chmod(target, 0o600)
            shutil.copyfileobj(input_stream, output, 1024 * 1024)
        if digest(target) != records[name]["sha256"]:
            raise ValueError("Private native file changed during overlay")
    return {"status": "NATIVE_INPUT_PREFLIGHT_PASS_NOT_VISUAL_APPROVAL", "video": video,
            "private_manifest_rechecked": source is not None,
            "private_files_verified": len(records), "files_installed": len(copies),
            "public_overrides_preserved": preserved, "required_assets_verified": len(required_assets),
            "dependency_manifest_sha256": digest(PROJECT / 'docs/native_input_dependencies.json'),
            "foregrounds": foregrounds, "seconds": round(time.monotonic() - started, 6)}


def validate_built_scene(scene, video, foreground):
    """Stop a successful technical render from concealing a missing actor layer."""
    if (scene.get("drawing_frame") != foreground["frame"]
            or scene.get("drawing_sha256") != foreground["source_decoded_sha256"]
            or scene.get("foreground_status") == "MISSING_EXACT_FRAME_DRAWING"
            or scene.get("unresolved_drawing_frame") is not None):
        raise ValueError("Builder did not load the verified requested foreground")
    drawing_count = sum(obj.name.startswith("NativeDrawing_") for obj in scene.objects)
    if drawing_count != foreground["shape_count"]:
        raise ValueError("Builder omitted native foreground geometry")
    missing = set(filter(None, scene.get("missing_asset_names", "").split(",")))
    missing.update(json.loads(scene.get("missing_texture_assets", "[]")))
    unexpected = missing - KNOWN_APPEARANCE_GAPS[video]
    if unexpected:
        raise ValueError("Builder used an undeclared asset fallback: " + ", ".join(sorted(unexpected)))
    return sorted(missing)
