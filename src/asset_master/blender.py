"""Blender 4.3 adapter; never invokes a renderer.

Call set_frame(zero_based_frame, fps) before rendering animated textures.
Production rendering stays in the project's GitHub Actions workflow.
"""
from __future__ import annotations
import hashlib
from pathlib import Path
import bpy
from .errors import AssetError, MissingAsset, UnsupportedAsset
from .geometry import MeshCompiler, Geometry, Quad, mc_to_blender
from .materials import TextureAnimation
from .models import ModelResolver, stable_hash
from .nbt import read_structure
from .packs import asset_path, resource_id


class BlenderAssetMaster:
    def __init__(self, pack, *, cache, tints=None, rights=None):
        self.pack, self.cache = pack, Path(cache)
        self.tints, self.rights = tints or {}, rights
        self.resolver = ModelResolver(pack)
        self.compiler = MeshCompiler(self.resolver)
        self.metrics = pack.metrics
        self.material_cache, self.mesh_cache, self.structure_cache = {}, {}, {}
        self.animations = []
        self.frame, self.fps = 0, 30

    def _require_render_rights(self, source_path):
        if self.rights is None:
            raise AssetError("Supply evidenced Rights before creating render materials")
        rights = self.rights(source_path) if callable(self.rights) else self.rights
        rights.require("render")

    def _image(self, texture):
        path = asset_path("textures", texture, ".png")
        self._require_render_rights(path)
        local = self.pack.materialize_selected([path], self.cache / "source")[path]
        image = bpy.data.images.load(local, check_existing=True)
        image.colorspace_settings.name = "sRGB"
        return image, path

    def _texture_node(self, nodes, links, image, animation=None):
        node = nodes.new("ShaderNodeTexImage")
        node.image, node.interpolation, node.extension = image, "Closest", "CLIP"
        if not animation:
            return node, None
        uv = nodes.new("ShaderNodeTexCoord")
        scale, add = nodes.new("ShaderNodeVectorMath"), nodes.new("ShaderNodeVectorMath")
        scale.operation, add.operation = "MULTIPLY", "ADD"
        links.new(uv.outputs["UV"], scale.inputs[0])
        links.new(scale.outputs[0], add.inputs[0])
        links.new(add.outputs[0], node.inputs["Vector"])
        return node, (scale, add)

    def material(self, texture, tint_index=-1, shade=True):
        key = (texture, tint_index, shade)
        if key in self.material_cache:
            return self.material_cache[key]
        tint = (1, 1, 1, 1)
        if tint_index >= 0:
            tint = self.tints.get((texture, tint_index), self.tints.get(texture, self.tints.get(tint_index)))
            if tint is None:
                raise UnsupportedAsset(f"Explicit biome/item tint required: {texture}, index {tint_index}")
            tint = tuple(tint) + (1,) if len(tint) == 3 else tuple(tint)
        image, path = self._image(texture)
        animation = None
        if path + ".mcmeta" in self.pack:
            metadata = self.pack.read_json(path + ".mcmeta")
            if "animation" in metadata:
                animation = TextureAnimation.parse(metadata, *image.size)
        mat = bpy.data.materials.new("AM_" + stable_hash([self.pack.used[path], tint, shade])[:16])
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bsdf = nodes.get("Principled BSDF")
        bsdf.inputs["Roughness"].default_value = 1
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0
        tex, mapping = self._texture_node(nodes, links, image, animation)
        color, alpha = tex.outputs["Color"], tex.outputs["Alpha"]
        if animation:
            entry = {"animation": animation, "current": mapping}
            if animation.interpolate:
                next_tex, next_mapping = self._texture_node(nodes, links, image, animation)
                blend, amix = nodes.new("ShaderNodeMixRGB"), nodes.new("ShaderNodeMixRGB")
                blend.blend_type = amix.blend_type = "MIX"
                links.new(color, blend.inputs[1])
                links.new(next_tex.outputs["Color"], blend.inputs[2])
                links.new(alpha, amix.inputs[1])
                links.new(next_tex.outputs["Alpha"], amix.inputs[2])
                color, alpha = blend.outputs[0], amix.outputs[0]
                entry.update({"next": next_mapping, "blend": blend, "alpha_blend": amix})
            self.animations.append(entry)
        if tint != (1, 1, 1, 1):
            multiply = nodes.new("ShaderNodeMixRGB")
            multiply.blend_type = "MULTIPLY"
            multiply.inputs[0].default_value = 1
            multiply.inputs[2].default_value = tint
            links.new(color, multiply.inputs[1])
            color = multiply.outputs[0]
        links.new(color, bsdf.inputs["Base Color"])
        links.new(alpha, bsdf.inputs["Alpha"])
        if not shade:
            links.new(color, bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 1
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"
        mat.use_backface_culling = False
        mat["asset_master_texture"] = texture
        mat["asset_master_source_sha256"] = self.pack.used[path]
        self.material_cache[key] = mat
        self.set_frame(self.frame, self.fps)
        return mat

    def set_frame(self, frame, fps=30):
        if fps <= 0:
            raise AssetError("fps must be positive")
        self.frame, self.fps = frame, fps
        for entry in self.animations:
            animation = entry["animation"]
            index, next_index, fraction = animation.at_tick(frame * 20 / fps)
            scale, offset = animation.uv_transform(index)
            entry["current"][0].inputs[1].default_value = scale
            entry["current"][1].inputs[1].default_value = offset
            if "next" in entry:
                scale, offset = animation.uv_transform(next_index)
                entry["next"][0].inputs[1].default_value = scale
                entry["next"][1].inputs[1].default_value = offset
                entry["blend"].inputs[0].default_value = fraction
                entry["alpha_blend"].inputs[0].default_value = fraction

    def _mesh(self, geometry):
        if geometry.key in self.mesh_cache:
            self.metrics.count("blender_mesh_reused")
            return self.mesh_cache[geometry.key]
        with self.metrics.measure("blender_mesh_conversion", quads=len(geometry.quads)):
            mesh = bpy.data.meshes.new("AM_mesh_" + geometry.key[:16])
            vertices, faces, slots, vertex_lookup = [], [], {}, {}
            for quad in geometry.quads:
                face = []
                for vertex in quad.vertices:
                    key = tuple(round(v, 8) for v in vertex)
                    if key not in vertex_lookup:
                        vertex_lookup[key] = len(vertices)
                        vertices.append(vertex)
                    face.append(vertex_lookup[key])
                faces.append(face)
                material_key = (quad.texture, quad.tint_index, quad.shade)
                if material_key not in slots:
                    slots[material_key] = len(slots)
                    mesh.materials.append(self.material(*material_key))
            mesh.from_pydata(vertices, [], faces)
            mesh.update()
            uv_layer = mesh.uv_layers.new(name="UVMap")
            for polygon, quad in zip(mesh.polygons, geometry.quads):
                polygon.material_index = slots[(quad.texture, quad.tint_index, quad.shade)]
                polygon.use_smooth = False
                for loop_index, uv in zip(polygon.loop_indices, quad.uv):
                    uv_layer.data[loop_index].uv = uv
            mesh["asset_master_key"] = geometry.key
            self.mesh_cache[geometry.key] = mesh
            self.metrics.count("blender_mesh_converted")
            return mesh

    def _object(self, geometry, name, collection=None):
        ob = bpy.data.objects.new(name, self._mesh(geometry))
        (collection or bpy.context.scene.collection).objects.link(ob)
        ob["asset_master_status"] = "CANDIDATE_REQUIRES_GITHUB_RENDER_QA"
        self.metrics.count("blender_objects_created")
        return ob

    def import_block(self, name, properties=None, *, position=(0, 0, 0), seed=0, collection=None):
        geometry = self.compiler.block(name, properties, position=position, seed=seed)
        ob = self._object(geometry, "AM_block_" + name, collection)
        ob.location = mc_to_blender(position)
        return ob

    def import_item(self, name, *, collection=None):
        model = self.resolver.item(name)
        geometry = self._sprite(model) if model.get("_builtin") == "generated" else self.compiler.model(model)
        ob = self._object(geometry, "AM_item_" + name, collection)
        ob["asset_master_display_transforms"] = str(model.get("display", {}))
        return ob

    def _sprite(self, model):
        quads, deps = [], set(model.get("_dependencies", []))
        for layer in range(5):
            variable = "layer" + str(layer)
            if variable not in model.get("textures", {}):
                continue
            texture = self.resolver.texture("#" + variable, model)
            image, path = self._image(texture)
            if path + ".mcmeta" in self.pack:
                raise UnsupportedAsset("Animated generated-item silhouette needs a frame-aware extrusion adapter")
            width, height = image.size
            if width * height > 1024 * 1024:
                raise AssetError("Generated item exceeds pixel extrusion budget")
            rgba = list(image.pixels)
            def opaque(x, y):
                return 0 <= x < width and 0 <= y < height and rgba[(y * width + x) * 4 + 3] > .1
            near, far = 7.5 / 16 - layer * .001, 8.5 / 16 + layer * .001
            front_back = [(((0, 0, near), (0, 1, near), (1, 1, near), (1, 0, near)), ((0, 0), (0, 1), (1, 1), (1, 0))),
                          (((0, 0, far), (1, 0, far), (1, 1, far), (0, 1, far)), ((0, 0), (1, 0), (1, 1), (0, 1)))]
            for vertices, uv in front_back:
                quads.append(Quad(tuple(mc_to_blender(v) for v in vertices), uv, texture))
            for y in range(height):
                for x in range(width):
                    if not opaque(x, y):
                        continue
                    x0, x1, y0, y1 = x / width, (x + 1) / width, y / height, (y + 1) / height
                    edges = [(-1, 0, ((x0, y0, near), (x0, y0, far), (x0, y1, far), (x0, y1, near))),
                             (1, 0, ((x1, y0, far), (x1, y0, near), (x1, y1, near), (x1, y1, far))),
                             (0, -1, ((x0, y0, near), (x1, y0, near), (x1, y0, far), (x0, y0, far))),
                             (0, 1, ((x0, y1, far), (x1, y1, far), (x1, y1, near), (x0, y1, near)))]
                    for dx, dy, vertices in edges:
                        if not opaque(x + dx, y + dy):
                            uv = ((x + .5) / width, (y + .5) / height)
                            quads.append(Quad(tuple(mc_to_blender(v) for v in vertices), (uv,) * 4, texture))
            deps.add(path)
        if not quads:
            raise AssetError("Generated item has no layers")
        return Geometry(quads, dependencies=tuple(sorted(deps)), key=stable_hash([model, sorted(self.pack.used.items())]))

    def import_structure(self, name, *, position=(0, 0, 0), palette_index=0, seed=0,
                         opaque_blocks=(), chunk_size=16, allow_incomplete=False, collection=None):
        namespace, value = resource_id(name)
        paths = [f"data/{namespace}/structure/{value}.nbt", f"data/{namespace}/structures/{value}.nbt"]
        found = [p for p in paths if p in self.pack]
        if len(found) != 1:
            raise MissingAsset(f"Expected one structure template: {paths}; found {found}")
        path = found[0]
        self._require_render_rights(path)
        raw = self.pack.read_bytes(path)
        key = stable_hash([hashlib.sha256(raw).hexdigest(), palette_index, seed, sorted(opaque_blocks), chunk_size])
        if key in self.structure_cache:
            group, plan = self.structure_cache[key]
            if plan.warnings and not allow_incomplete:
                raise UnsupportedAsset("; ".join(plan.warnings))
            self.metrics.count("structure_collection_reused")
        else:
            with self.metrics.measure("structure_import", structure=name):
                structure = read_structure(raw, palette_index=palette_index, source_name=name)
                plan = self.compiler.structure(structure, opaque_blocks=opaque_blocks, chunk_size=chunk_size, seed=seed)
                if plan.warnings and not allow_incomplete:
                    raise UnsupportedAsset("; ".join(plan.warnings))
                group = bpy.data.collections.new("AM_structure_" + key[:16])
                for coord, geometry in plan.chunks.items():
                    self._object(geometry, "chunk_" + "_".join(map(str, coord)), group)
                self.structure_cache[key] = (group, plan)
        ob = bpy.data.objects.new("AM_structure_" + name, None)
        ob.instance_type, ob.instance_collection = "COLLECTION", group
        ob.location = mc_to_blender(position)
        (collection or bpy.context.scene.collection).objects.link(ob)
        ob["asset_master_status"] = "CANDIDATE_REQUIRES_GITHUB_RENDER_QA"
        return ob, plan
