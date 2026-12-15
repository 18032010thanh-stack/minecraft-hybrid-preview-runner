"""Editable quad geometry in Blender coordinates (Minecraft x,y,z -> x,-z,y).

Conservative occlusion removes faces only beside explicitly approved opaque,
full-cube neighbours. Structure output is spatially batched, not one object per
block. This never guesses fluid, entity or jigsaw behaviour.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass, field
import math
from .errors import AssetError, MissingAsset, UnsupportedAsset
from .models import canonical_id, stable_hash
from .packs import asset_path

DIRECTIONS = {"east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0),
              "down": (0, -1, 0), "south": (0, 0, 1), "north": (0, 0, -1)}
AIR = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air", "minecraft:structure_void"}
TANGENTS = {"south": ((1, 0, 0), (0, 1, 0)), "north": ((-1, 0, 0), (0, 1, 0)),
            "east": ((0, 0, -1), (0, 1, 0)), "west": ((0, 0, 1), (0, 1, 0)),
            "up": ((1, 0, 0), (0, 0, -1)), "down": ((1, 0, 0), (0, 0, 1))}


def mc_to_blender(point):
    x, y, z = point
    return (x, -z, y)


def _rot(point, axis, angle, origin=(0, 0, 0)):
    p = [point[i] - origin[i] for i in range(3)]
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    if axis == "x":
        p[1], p[2] = c * p[1] - s * p[2], s * p[1] + c * p[2]
    elif axis == "y":
        p[0], p[2] = c * p[0] + s * p[2], -s * p[0] + c * p[2]
    elif axis == "z":
        p[0], p[1] = c * p[0] - s * p[1], s * p[0] + c * p[1]
    else:
        raise AssetError(f"Unknown rotation axis {axis}")
    return tuple(p[i] + origin[i] for i in range(3))


def _state_rot(point, application, origin=(8, 8, 8)):
    point = _rot(point, "x", -application.get("x", 0), origin)
    return _rot(point, "y", -application.get("y", 0), origin)


def _direction(vector):
    for name, axis in DIRECTIONS.items():
        if all(abs(vector[i] - axis[i]) < 1e-6 for i in range(3)):
            return name
    raise AssetError(f"Non-axis direction after blockstate transform: {vector}")


def _corners(a, b, face):
    x0, y0, z0 = a
    x1, y1, z1 = b
    return {
        "south": ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)),
        "north": ((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)),
        "east": ((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)),
        "west": ((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)),
        "up": ((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)),
        "down": ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)),
    }[face]


def _default_uv(a, b, face):
    x0, y0, z0 = a
    x1, y1, z1 = b
    return {"down": (x0, 16 - z1, x1, 16 - z0), "up": (x0, z0, x1, z1),
            "north": (16 - x1, 16 - y1, 16 - x0, 16 - y0),
            "south": (x0, 16 - y1, x1, 16 - y0),
            "west": (z0, 16 - y1, z1, 16 - y0),
            "east": (16 - z1, 16 - y1, 16 - z0, 16 - y0)}[face]


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _face_uv(rect, face, face_rotation, application):
    if len(rect) != 4 or face_rotation not in (0, 90, 180, 270):
        raise AssetError("Face UV must be a four-number rectangle with quarter-turn rotation")
    u0, v0, u1, v1 = [v / 16 for v in rect]
    values = [(u0, 1 - v1), (u1, 1 - v1), (u1, 1 - v0), (u0, 1 - v0)]
    r = face_rotation // 90
    values = [values[(i + r) % 4] for i in range(4)]
    if application.get("uvlock"):
        normal = _state_rot(DIRECTIONS[face], application, (0, 0, 0))
        dest = _direction(normal)
        u, v = (_state_rot(t, application, (0, 0, 0)) for t in TANGENTS[face])
        du, dv = TANGENTS[dest]
        matrix = ((_dot(u, du), _dot(v, du)), (_dot(u, dv), _dot(v, dv)))
        values = [(matrix[0][0] * (x - .5) + matrix[0][1] * (y - .5) + .5,
                   matrix[1][0] * (x - .5) + matrix[1][1] * (y - .5) + .5) for x, y in values]
    return tuple(values)


@dataclass(frozen=True)
class Quad:
    vertices: tuple
    uv: tuple
    texture: str
    tint_index: int = -1
    cull_direction: str | None = None
    shade: bool = True

    def translated(self, offset):
        return Quad(tuple(tuple(v[i] + offset[i] for i in range(3)) for v in self.vertices),
                    self.uv, self.texture, self.tint_index, self.cull_direction, self.shade)


@dataclass
class Geometry:
    quads: list
    full_cube: bool = False
    dependencies: tuple = ()
    key: str = ""

    def to_dict(self):
        return {"schema": "minecraft.asset_master.mesh.v1", "quads": [asdict(q) for q in self.quads],
                "full_cube": self.full_cube, "dependencies": list(self.dependencies), "key": self.key}


@dataclass
class StructurePlan:
    chunks: dict
    blocks_in_template: int
    rendered_blocks: int
    culled_faces: int
    geometry_variants: int
    block_entities: list
    entities: list
    warnings: list


class MeshCompiler:
    def __init__(self, resolver):
        self.resolver = resolver
        self.metrics = resolver.metrics
        self._cache = {}

    def model(self, model, application=None, *, culled=()):
        application = application or {"x": 0, "y": 0, "uvlock": False}
        if model.get("_builtin"):
            raise UnsupportedAsset(f"Builtin {model['_builtin']} needs a dedicated item/entity adapter")
        elements = model.get("elements", [])
        if not isinstance(elements, list):
            raise AssetError("Model elements must be a list")
        quads = []
        dependencies = set(model.get("_dependencies", []))
        full_cube = len(elements) == 1
        for e in elements:
            a, b = e.get("from"), e.get("to")
            if not isinstance(a, list) or not isinstance(b, list) or len(a) != 3 or len(b) != 3:
                raise AssetError("Element from/to must be three coordinates")
            if any(not isinstance(x, (int, float)) or not math.isfinite(x) for x in [*a, *b]):
                raise AssetError("Non-finite element coordinates")
            if any(a[i] > b[i] for i in range(3)):
                raise AssetError("Inverted element bounds")
            rotation = e.get("rotation")
            full_cube &= a == [0, 0, 0] and b == [16, 16, 16] and not rotation and set(e.get("faces", {})) == set(DIRECTIONS)
            for face, settings in e.get("faces", {}).items():
                if face not in DIRECTIONS:
                    raise AssetError(f"Unknown face direction {face}")
                cull = settings.get("cullface")
                if cull:
                    if cull not in DIRECTIONS:
                        raise AssetError(f"Unknown cullface {cull}")
                    cull = _direction(_state_rot(DIRECTIONS[cull], application, (0, 0, 0)))
                if cull in culled:
                    continue
                vertices = _corners(a, b, face)
                if rotation:
                    axis, angle = rotation.get("axis"), rotation.get("angle", 0)
                    origin = rotation.get("origin", [8, 8, 8])
                    if axis not in ("x", "y", "z") or angle not in (-45, -22.5, 0, 22.5, 45):
                        raise UnsupportedAsset(f"Element rotation {rotation!r}")
                    vertices = tuple(_rot(p, axis, angle, origin) for p in vertices)
                    if rotation.get("rescale") and angle:
                        scale = 1 / math.cos(math.radians(angle))
                        axis_i = "xyz".index(axis)
                        vertices = tuple(tuple(origin[i] + (p[i] - origin[i]) * (1 if i == axis_i else scale)
                                               for i in range(3)) for p in vertices)
                vertices = tuple(mc_to_blender(tuple(v / 16 for v in _state_rot(p, application))) for p in vertices)
                uv = _face_uv(settings.get("uv", _default_uv(a, b, face)), face, settings.get("rotation", 0), application)
                texture = self.resolver.texture(settings.get("texture", ""), model)
                path = asset_path("textures", texture, ".png")
                if path not in self.resolver.pack:
                    raise MissingAsset(path)
                dependencies.add(path)
                if path + ".mcmeta" in self.resolver.pack:
                    dependencies.add(path + ".mcmeta")
                quads.append(Quad(vertices, uv, texture, settings.get("tintindex", -1), cull, e.get("shade", True)))
        key = stable_hash([model.get("_content_key"), application, sorted(culled)])
        return Geometry(quads, full_cube, tuple(sorted(dependencies)), key)

    def block(self, name, properties=None, *, position=(0, 0, 0), seed=0, culled=()):
        name = canonical_id(name)
        if name in AIR:
            return Geometry([], key="air")
        applications = self.resolver.blockstate(name, properties, position=position, seed=seed)
        models = [self.resolver.model(a["model"]) for a in applications]
        key = stable_hash([[(m["_content_key"], a) for m, a in zip(models, applications)], sorted(culled)])
        if key in self._cache:
            self.metrics.count("geometry_cache_hits")
            return self._cache[key]
        pieces = [self.model(m, a, culled=culled) for m, a in zip(models, applications)]
        deps = {asset_path("blockstates", name)}
        for p in pieces:
            deps.update(p.dependencies)
        result = Geometry([q for p in pieces for q in p.quads], len(pieces) == 1 and pieces[0].full_cube,
                          tuple(sorted(deps)), key)
        self._cache[key] = result
        self.metrics.count("geometry_variants_compiled")
        return result

    def structure(self, structure, *, opaque_blocks=(), chunk_size=16, seed=0, max_blocks=500_000):
        if len(structure.blocks) > max_blocks:
            raise AssetError(f"Template has {len(structure.blocks)} blocks; exceeds scene budget {max_blocks}")
        if type(chunk_size) is not int or chunk_size < 1:
            raise AssetError("Chunk size must be a positive integer")
        opaque_blocks = {canonical_id(n) for n in opaque_blocks}
        chunks, prototypes, blocks_by_pos, occluders = {}, {}, {}, set()
        block_entities = []
        warnings = []
        culled_faces = 0
        with self.metrics.measure("structure_compile", blocks=len(structure.blocks)) as event:
            for block in structure.blocks:
                entry = structure.palette[block.state]
                if entry.name in AIR:
                    continue
                if block.nbt:
                    block_entities.append({"position": block.position, "state": entry.name, "nbt": block.nbt})
                geometry = self.block(entry.name, entry.properties, position=block.position, seed=seed)
                blocks_by_pos[block.position] = (block, entry, geometry)
                if entry.name in opaque_blocks and geometry.full_cube:
                    occluders.add(block.position)
            rendered_blocks = 0
            for position, (block, entry, original) in blocks_by_pos.items():
                hidden = tuple(name for name, offset in DIRECTIONS.items()
                               if tuple(position[i] + offset[i] for i in range(3)) in occluders)
                geometry = self.block(entry.name, entry.properties, position=position, seed=seed, culled=hidden) if hidden else original
                culled_faces += len(original.quads) - len(geometry.quads)
                if not geometry.quads:
                    continue
                rendered_blocks += 1
                prototypes[geometry.key] = geometry
                key = tuple(v // chunk_size for v in position)
                chunk = chunks.setdefault(key, Geometry([], dependencies=(), key=""))
                offset = mc_to_blender(position)
                chunk.quads.extend(q.translated(offset) for q in geometry.quads)
                chunk.dependencies = tuple(set(chunk.dependencies).union(geometry.dependencies))
            for key, geometry in chunks.items():
                geometry.key = stable_hash([key, [asdict(q) for q in geometry.quads]])
                geometry.dependencies = tuple(sorted(geometry.dependencies))
            if block_entities:
                warnings.append("Block-entity NBT is retained; chests/sign text/skulls and other dynamic renderers are not synthesized.")
            if structure.entities:
                warnings.append("Entity records are retained for ENTITY_MASTER; no entity mesh/rig is implied.")
            event.update({"visible_blocks": rendered_blocks, "mesh_objects_planned": len(chunks),
                          "culled_faces": culled_faces, "geometry_variants": len(prototypes)})
        return StructurePlan(chunks, len(structure.blocks), rendered_blocks, culled_faces,
                             len(prototypes), block_entities, structure.entities, warnings)
