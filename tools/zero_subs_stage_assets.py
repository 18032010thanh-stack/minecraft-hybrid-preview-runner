"""Stage dressing from CC0 Poly Haven models and surface scans."""
import math
import os
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


def downloaded(name):
    return Path(os.environ["ZERO_SUBS_ASSETS"])/name


def texture(material, name, tiling):
    path = downloaded(name)/"textures"/f"{name}_diff_1k.jpg"
    image = bpy.data.images.load(str(path),check_existing=True)
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = tiling
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    links.new(coord.outputs["UV"],mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"],tex.inputs["Vector"])
    links.new(tex.outputs["Color"],nodes.get("Principled BSDF").inputs["Base Color"])


def prop(name, location, span, angle=0):
    scene = bpy.context.scene
    before = set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(downloaded(name)/f"{name}_1k.gltf"))
    added = set(scene.objects)-before
    corners = [obj.matrix_world @ Vector(corner) for obj in added if obj.type=="MESH"
               for corner in obj.bound_box]
    if not corners:
        raise RuntimeError(f"No imported geometry: {name}")
    low = Vector(tuple(min(v[axis] for v in corners) for axis in range(3)))
    high = Vector(tuple(max(v[axis] for v in corners) for axis in range(3)))
    anchor = (low+high)/2
    anchor.z = low.z
    group = bpy.data.objects.new(name,None)
    scene.collection.objects.link(group)
    for obj in added:
        if obj.parent not in added:
            world = obj.matrix_world.copy()
            obj.parent = group
            obj.matrix_world = world
    group.matrix_world = (Matrix.Translation(Vector(location))
                          @ Matrix.Rotation(math.radians(angle),4,"Z")
                          @ Matrix.Scale(span/max(high-low),4)
                          @ Matrix.Translation(-anchor))
    return group
