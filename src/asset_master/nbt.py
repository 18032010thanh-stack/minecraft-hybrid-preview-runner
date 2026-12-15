"""Bounded Java big-endian NBT reader and structure-template validation.

Handles uncompressed, gzip and zlib envelopes, all twelve NBT value tags,
modified UTF-8 strings, alternate palettes and retained block/entity NBT.
This is a template reader, not a jigsaw/world-generation simulator.
"""
from __future__ import annotations
from dataclasses import dataclass
import gzip
import io
from pathlib import Path
import struct
import zlib
from .errors import AssetError, UnsupportedAsset
from .packs import resource_id


@dataclass(frozen=True)
class PaletteEntry:
    name: str
    properties: dict


@dataclass(frozen=True)
class BlockRecord:
    position: tuple
    state: int
    nbt: dict | None = None


@dataclass
class Structure:
    size: tuple
    palette: list
    blocks: list
    entities: list
    data_version: int | None
    palette_index: int
    palette_count: int
    source_name: str | None = None


class _Reader:
    def __init__(self, data, *, max_depth, max_items):
        self.data = memoryview(data)
        self.offset = 0
        self.max_depth = max_depth
        self.max_items = max_items
        self.items = 0

    def take(self, n):
        if n < 0 or self.offset + n > len(self.data):
            raise AssetError(f"Truncated NBT at byte {self.offset}, need {n}")
        out = self.data[self.offset:self.offset + n]
        self.offset += n
        return out

    def scalar(self, fmt):
        return struct.unpack(">" + fmt, self.take(struct.calcsize(">" + fmt)))[0]

    def string(self):
        raw = bytes(self.take(self.scalar("H")))
        try:
            # Java DataInput's modified UTF-8 encodes NUL as C0 80 and
            # supplementary characters as UTF-16 surrogate pairs (CESU-8).
            text = raw.replace(b"\xc0\x80", b"\x00").decode("utf-8", "surrogatepass")
            return text.encode("utf-16", "surrogatepass").decode("utf-16", "surrogatepass")
        except UnicodeError as exc:
            raise AssetError(f"Invalid modified UTF-8 at byte {self.offset}") from exc

    def length(self):
        n = self.scalar("i")
        if n < 0 or n > self.max_items:
            raise AssetError(f"Invalid/oversized NBT collection length {n}")
        self.items += n
        if self.items > self.max_items:
            raise AssetError("Total NBT item budget exceeded")
        return n

    def payload(self, tag, depth=0):
        if depth > self.max_depth:
            raise AssetError("NBT nesting limit exceeded")
        scalars = {1: "b", 2: "h", 3: "i", 4: "q", 5: "f", 6: "d"}
        if tag in scalars:
            return self.scalar(scalars[tag])
        if tag == 7:
            return bytes(self.take(self.length()))
        if tag == 8:
            return self.string()
        if tag == 9:
            item_type = self.scalar("B")
            n = self.length()
            if not 0 <= item_type <= 12 or (item_type == 0 and n):
                raise AssetError(f"Invalid list tag {item_type} / count {n}")
            return [self.payload(item_type, depth + 1) for _ in range(n)]
        if tag == 10:
            value = {}
            while True:
                tag_type = self.scalar("B")
                if tag_type == 0:
                    break
                self.items += 1
                if self.items > self.max_items:
                    raise AssetError("Total NBT item budget exceeded")
                name = self.string()
                if name in value:
                    raise AssetError(f"Duplicate NBT compound key {name!r}")
                value[name] = self.payload(tag_type, depth + 1)
            return value
        if tag in (11, 12):
            n = self.length()
            fmt = "i" if tag == 11 else "q"
            width = 4 if tag == 11 else 8
            raw = self.take(n * width)
            return [x[0] for x in struct.iter_unpack(">" + fmt, raw)]
        raise AssetError(f"Unsupported NBT tag {tag} at byte {self.offset}")


def read_nbt(source, *, max_bytes=64 * 1024 * 1024, max_depth=64, max_items=4_000_000):
    if isinstance(source, (str, Path)):
        path = Path(source)
        if path.stat().st_size > max_bytes:
            raise AssetError("NBT file exceeds compressed/read size limit")
        data = path.read_bytes()
    else:
        data = bytes(source)
    if len(data) > max_bytes:
        raise AssetError("NBT input exceeds size limit")
    try:
        if data[:2] == b"\x1f\x8b":
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as fh:
                data = fh.read(max_bytes + 1)
        elif len(data) > 2 and data[0] & 15 == 8 and ((data[0] << 8) + data[1]) % 31 == 0:
            stream = zlib.decompressobj()
            data = stream.decompress(data, max_bytes + 1)
            if not stream.eof or stream.unused_data:
                raise AssetError("Incomplete or trailing zlib NBT data")
    except (EOFError, OSError, zlib.error) as exc:
        raise AssetError(f"Invalid compressed NBT: {exc}") from exc
    if len(data) > max_bytes:
        raise AssetError("Expanded NBT exceeds size limit")
    reader = _Reader(data, max_depth=max_depth, max_items=max_items)
    tag = reader.scalar("B")
    if tag != 10:
        raise UnsupportedAsset(f"Java structure root must be TAG_Compound (10), got {tag}")
    root_name = reader.string()
    result = reader.payload(tag)
    if reader.offset != len(data):
        raise AssetError(f"Trailing bytes after NBT root: {len(data) - reader.offset}")
    return root_name, result


def read_structure(source, *, palette_index=0, source_name=None, **limits):
    _, root = read_nbt(source, **limits)
    size = root.get("size")
    if not isinstance(size, list) or len(size) != 3 or any(type(x) is not int or x <= 0 for x in size):
        raise AssetError("Structure size must contain three positive integers")
    if "palettes" in root:
        palettes = root["palettes"]
    elif "palette" in root:
        palettes = [root["palette"]]
    else:
        raise UnsupportedAsset("No Java structure palette/palettes; region and .schem formats need another adapter")
    if not isinstance(palettes, list) or not palettes or not 0 <= palette_index < len(palettes):
        raise AssetError("Invalid palette selection")
    palette = []
    for entry in palettes[palette_index]:
        if not isinstance(entry, dict) or not isinstance(entry.get("Name"), str):
            raise AssetError("Invalid palette entry")
        name = ":".join(resource_id(entry["Name"]))
        properties = entry.get("Properties", {})
        if not isinstance(properties, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in properties.items()):
            raise AssetError("Palette Properties must be string pairs")
        palette.append(PaletteEntry(name, properties))
    blocks = []
    seen = set()
    raw_blocks = root.get("blocks")
    if not isinstance(raw_blocks, list):
        raise AssetError("Structure blocks list is absent")
    for block in raw_blocks:
        pos = block.get("pos")
        if not isinstance(pos, list) or len(pos) != 3 or any(type(v) is not int for v in pos):
            raise AssetError("Invalid block position")
        if any(v < 0 or v >= size[i] for i, v in enumerate(pos)):
            raise AssetError(f"Block position outside template: {pos}")
        pos = tuple(pos)
        if pos in seen:
            raise AssetError(f"Duplicate block position {pos}")
        seen.add(pos)
        state = block.get("state")
        if type(state) is not int or not 0 <= state < len(palette):
            raise AssetError(f"Invalid palette index {state}")
        nbt = block.get("nbt")
        if nbt is not None and not isinstance(nbt, dict):
            raise AssetError("Block-entity NBT must be a compound")
        blocks.append(BlockRecord(pos, state, nbt))
    entities = root.get("entities", [])
    if not isinstance(entities, list):
        raise AssetError("Structure entities must be a list")
    return Structure(tuple(size), palette, blocks, entities, root.get("DataVersion"),
                     palette_index, len(palettes), source_name)
