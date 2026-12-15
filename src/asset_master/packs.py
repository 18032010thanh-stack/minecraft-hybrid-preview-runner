"""ZIP/directory indexes, bounded reads and content-addressed selective cache.

Opening a ZIP indexes the central directory only. ``audit(verify_crc=True)``
streams all members without extracting them. Audio decoding is a separate gate.
"""
from __future__ import annotations
from collections import Counter
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
import zipfile
from .errors import AssetError, MissingAsset
from .metrics import Metrics

MAX_MEMBER_BYTES = 128 * 1024 * 1024


def safe_path(name):
    if not isinstance(name, str) or not name or "\\" in name or "\0" in name:
        raise AssetError(f"Unsafe resource path: {name!r}")
    p = PurePosixPath(name)
    if p.is_absolute() or any(c in ("..", ".", "") for c in name.split("/")):
        raise AssetError(f"Unsafe resource path: {name!r}")
    if ":" in p.parts[0]:
        raise AssetError(f"Unsafe resource path: {name!r}")
    return str(p)


def resource_id(value, default_namespace="minecraft"):
    if not isinstance(value, str):
        raise AssetError("Resource ID must be a string")
    namespace, path = value.split(":", 1) if ":" in value else (default_namespace, value)
    if not re.fullmatch(r"[a-z0-9_.-]+", namespace) or not re.fullmatch(r"[a-z0-9_./-]+", path):
        raise AssetError(f"Invalid resource ID {value!r}")
    return namespace, safe_path(path)


def asset_path(kind, name, suffix=".json"):
    namespace, path = resource_id(name)
    return f"assets/{namespace}/{kind}/{path}{suffix}"


def _file_sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for data in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(data)
    return h.hexdigest()


class AssetPack:
    def __init__(self, path, *, prefix=None, max_member_bytes=MAX_MEMBER_BYTES, metrics=None):
        self.path = Path(path).resolve(strict=True)
        self.metrics = metrics or Metrics()
        self.max_member_bytes = max_member_bytes
        self.used = {}
        self.zip = None
        self.raw = {}
        self.duplicate_names = []
        self.unsafe_names = []
        self.case_collisions = []
        self._sha256 = None
        with self.metrics.measure("pack_index", source=self.path.name):
            if self.path.is_dir():
                for p in self.path.rglob("*"):
                    if p.is_symlink():
                        self.unsafe_names.append(str(p.relative_to(self.path)))
                    elif p.is_file():
                        self.raw[str(p.relative_to(self.path).as_posix())] = p
            else:
                self.zip = zipfile.ZipFile(self.path)
                for info in self.zip.infolist():
                    if info.is_dir():
                        continue
                    try:
                        safe_path(info.filename)
                        if stat.S_ISLNK(info.external_attr >> 16):
                            raise AssetError("Symlink member")
                    except AssetError:
                        self.unsafe_names.append(info.filename)
                    if info.filename in self.raw:
                        self.duplicate_names.append(info.filename)
                    self.raw[info.filename] = info
            folded = {}
            for name in self.raw:
                old = folded.setdefault(name.casefold(), name)
                if old != name:
                    self.case_collisions.append([old, name])
            if prefix is None:
                roots = set()
                for name in self.raw:
                    m = re.search(r"(?:^|/)(assets|data)/[^/]+/", name)
                    if m:
                        roots.add(name[:m.start()] + ("/" if m.start() else ""))
                if len(roots) > 1:
                    raise AssetError(f"Multiple pack roots; select prefix explicitly: {sorted(roots)}")
                prefix = next(iter(roots), "")
            if prefix:
                prefix = safe_path(prefix.rstrip("/")) + "/"
            self.prefix = prefix or ""
            self.entries = {name[len(self.prefix):]: value for name, value in self.raw.items()
                            if name.startswith(self.prefix)}

    @classmethod
    def open(cls, path, **kwargs):
        return cls(path, **kwargs)

    def close(self):
        if self.zip:
            self.zip.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def __contains__(self, name):
        return name in self.entries

    def names(self):
        return sorted(self.entries)

    def _check_integrity_metadata(self):
        if self.unsafe_names or self.duplicate_names:
            raise AssetError(f"Unsafe/ambiguous archive: unsafe={self.unsafe_names[:3]}, "
                             f"duplicates={self.duplicate_names[:3]}")

    def read_bytes(self, name):
        self._check_integrity_metadata()
        name = safe_path(name)
        if name not in self.entries:
            raise MissingAsset(f"{self.path.name}: missing {name}")
        ref = self.entries[name]
        size = ref.file_size if self.zip else ref.stat().st_size
        if size > self.max_member_bytes:
            raise AssetError(f"Member exceeds read limit ({size} bytes): {name}")
        if self.zip:
            with self.zip.open(ref) as fh:
                value = fh.read(self.max_member_bytes + 1)
        else:
            if not ref.resolve().is_relative_to(self.path):
                raise AssetError("Resource escaped its pack")
            value = ref.read_bytes()
        if len(value) != size or len(value) > self.max_member_bytes:
            raise AssetError(f"Size mismatch: {name}")
        self.used[name] = hashlib.sha256(value).hexdigest()
        self.metrics.count("resource_read_bytes", len(value))
        return value

    def read_json(self, name):
        try:
            return json.loads(self.read_bytes(name).decode("utf-8-sig"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise AssetError(f"Invalid JSON {name}: {exc}") from exc

    def materialize_selected(self, names, cache):
        """Only requested files. Same bytes share one cache entry across packs."""
        cache = Path(cache)
        result = {}
        with self.metrics.measure("selective_materialization", requested=len(names)):
            for name in names:
                data = self.read_bytes(name)
                digest = hashlib.sha256(data).hexdigest()
                suffix = Path(name).suffix.lower()
                target = cache / digest[:2] / (digest + suffix)
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists() and _file_sha256(target) == digest:
                    self.metrics.count("cache_reused_files")
                else:
                    fd, temp = tempfile.mkstemp(prefix=".asset-", dir=target.parent)
                    try:
                        with os.fdopen(fd, "wb") as fh:
                            fh.write(data)
                        os.replace(temp, target)
                    finally:
                        if os.path.exists(temp):
                            os.unlink(temp)
                    self.metrics.count("cache_created_files")
                    self.metrics.count("cache_created_bytes", len(data))
                result[name] = str(target.resolve())
        return result

    def audit(self, *, verify_crc=False, expected=None):
        counts = Counter()
        namespace_counts = Counter()
        unpacked = 0
        bad_members = []
        crc_checked = 0
        with self.metrics.measure("zip_audit" if self.zip else "directory_audit", crc_requested=verify_crc) as ev:
            for name, ref in self.entries.items():
                unpacked += ref.file_size if self.zip else ref.stat().st_size
                counts["files"] += 1
                if name.endswith(".ogg"):
                    counts["ogg_files"] += 1
                if name.endswith(".nbt"):
                    counts["nbt_files"] += 1
                m = re.match(r"(assets|data)/([^/]+)/(.+)", name)
                if not m:
                    continue
                root, namespace, tail = m.groups()
                namespace_counts[namespace] += 1
                rules = {
                    "block_definitions": root == "assets" and tail.startswith("blockstates/") and tail.endswith(".json"),
                    "block_models": root == "assets" and tail.startswith("models/block/") and tail.endswith(".json"),
                    "item_definitions": root == "assets" and tail.startswith("items/") and tail.endswith(".json"),
                    "item_models": root == "assets" and tail.startswith("models/item/") and tail.endswith(".json"),
                    "textures": root == "assets" and tail.startswith("textures/") and tail.endswith(".png"),
                    "particle_definitions": root == "assets" and tail.startswith("particles/") and tail.endswith(".json"),
                    "equipment_definitions": root == "assets" and tail.startswith("equipment/") and tail.endswith(".json"),
                    "structures": root == "data" and (tail.startswith("structure/") or tail.startswith("structures/")) and tail.endswith(".nbt"),
                    "biomes": root == "data" and tail.startswith("worldgen/biome/") and tail.endswith(".json"),
                    "configured_features": root == "data" and tail.startswith("worldgen/configured_feature/") and tail.endswith(".json"),
                    "placed_features": root == "data" and tail.startswith("worldgen/placed_feature/") and tail.endswith(".json"),
                    "structure_definitions": root == "data" and tail.startswith("worldgen/structure/") and tail.endswith(".json"),
                }
                for key, match in rules.items():
                    if match:
                        counts[key] += 1
                        if namespace == "minecraft":
                            counts["minecraft_" + key] += 1
                for group in ("block", "item", "entity", "particle", "gui", "environment"):
                    if root == "assets" and tail.startswith(f"textures/{group}/") and tail.endswith(".png"):
                        counts["texture_" + group] += 1
            if self.zip and verify_crc:
                # Include every physical entry, not merely selected logical root.
                # Limits stop a corrupt/bomb archive before enormous expansion.
                total_limit = max(2 * 1024**3, self.path.stat().st_size * 100)
                streamed = 0
                for info in self.zip.infolist():
                    if info.is_dir():
                        continue
                    try:
                        if info.file_size > self.max_member_bytes:
                            raise AssetError("Member exceeds audit size limit")
                        with self.zip.open(info) as fh:
                            size = 0
                            while True:
                                chunk = fh.read(1024 * 1024)
                                if not chunk:
                                    break
                                size += len(chunk)
                                streamed += len(chunk)
                                if size > self.max_member_bytes or streamed > total_limit:
                                    raise AssetError("Audit expansion limit exceeded")
                        if size != info.file_size:
                            raise AssetError("Uncompressed size mismatch")
                        crc_checked += 1
                    except (OSError, RuntimeError, zipfile.BadZipFile, AssetError) as exc:
                        bad_members.append({"name": info.filename, "error": str(exc)})
                        if streamed > total_limit:
                            break
                self._sha256 = _file_sha256(self.path)
            metadata = self.read_json("pack.mcmeta") if "pack.mcmeta" in self and not self.unsafe_names and not self.duplicate_names else None
            comparison = {k: {"reported": v, "actual": counts.get(k, 0), "matches": v == counts.get(k, 0)}
                          for k, v in (expected or {}).items()}
            result = {
                "source_filename": self.path.name,
                "source_sha256": self._sha256,
                "kind": "zip" if self.zip else "directory",
                "root_prefix": self.prefix,
                "archive_file_entries": len([i for i in self.zip.infolist() if not i.is_dir()]) if self.zip else counts["files"],
                "source_bytes": self.path.stat().st_size if self.zip else unpacked,
                "uncompressed_bytes": unpacked,
                "counts": dict(counts), "namespace_file_counts": dict(namespace_counts),
                "pack_metadata": metadata, "reported_comparison": comparison,
                "unsafe_names": self.unsafe_names, "duplicate_names": self.duplicate_names,
                "case_collisions": self.case_collisions,
                "crc_requested": verify_crc, "crc_checked_members": crc_checked,
                "crc_bad_members": bad_members,
                "crc_status": ("pass" if not bad_members and crc_checked == counts["files"] and not self.unsafe_names and not self.duplicate_names else "fail") if self.zip and verify_crc else "not_checked",
                "ogg_decode_status": "not_checked", "rights_status": "not_inferred_from_archive",
                "compatibility_status": "requires_targeted_import_and_GitHub_render",
            }
            ev["files"] = counts["files"]
        return result


class PackStack:
    """Highest-priority pack first; roots and namespaces remain explicit."""
    def __init__(self, packs):
        self.packs = list(packs)
        if not self.packs:
            raise AssetError("PackStack requires at least one pack")
        self.metrics = self.packs[0].metrics

    def __contains__(self, name):
        return any(name in p for p in self.packs)

    def owner(self, name):
        for pack in self.packs:
            if name in pack:
                return pack
        raise MissingAsset(name)

    def read_bytes(self, name):
        return self.owner(name).read_bytes(name)

    def read_json(self, name):
        return self.owner(name).read_json(name)

    def names(self):
        return sorted(set().union(*(p.names() for p in self.packs)))

    @property
    def used(self):
        result = {}
        for pack in reversed(self.packs):
            result.update(pack.used)
        return result

    def materialize_selected(self, names, cache):
        result = {}
        for name in names:
            result.update(self.owner(name).materialize_selected([name], cache))
        return result
