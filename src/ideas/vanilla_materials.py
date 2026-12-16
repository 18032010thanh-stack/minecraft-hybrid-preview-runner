"""Shared vanilla block shader from the Bridge reference branch."""
import os
from pathlib import Path

import bpy

from . import native as draw

def vanilla_material(name, file, tint=None):
    root = Path(os.environ["VANILLA_BLOCK_ROOT"])
    path = root / (file + ".png")
    if not path.is_file():
        raise FileNotFoundError(path)
    material = bpy.data.materials.new("Vanilla " + name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(path), check_existing=True)
    tex.interpolation, tex.extension = "Closest", "REPEAT"
    color = tex.outputs["Color"]
    if tint:
        mix = nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1
        mix.inputs[2].default_value = (*(draw.linear(c) for c in tint), 1)
        links.new(color, mix.inputs[1])
        color = mix.outputs["Color"]
    # Directional face brightness like vanilla block rendering.
    geometry = nodes.new("ShaderNodeNewGeometry")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geometry.outputs["Normal"], sep.inputs[0])
    def math_node(op, a, b):
        n = nodes.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a,b)):
            if isinstance(v, (int,float)): n.inputs[i].default_value = v
            else: links.new(v,n.inputs[i])
        return n.outputs[0]
    z, y = sep.outputs["Z"], sep.outputs["Y"]
    shade = math_node("ADD", .6, math_node("MULTIPLY", math_node("ABSOLUTE",y,0), .2))
    shade = math_node("ADD", shade, math_node("MULTIPLY", math_node("MAXIMUM",z,0), .4))
    shade = math_node("SUBTRACT", shade, math_node("MULTIPLY", math_node("MAXIMUM",math_node("MULTIPLY",z,-1),0), .1))
    # Retain real scene shadow cues using a diffuse/emission mix, without metallic gloss.
    diffuse = nodes.new("ShaderNodeBsdfDiffuse")
    links.new(color,diffuse.inputs["Color"])
    emission = nodes.new("ShaderNodeEmission")
    links.new(color,emission.inputs["Color"])
    links.new(shade,emission.inputs["Strength"])
    blend = nodes.new("ShaderNodeMixShader")
    blend.inputs[0].default_value = .78
    links.new(diffuse.outputs[0],blend.inputs[1])
    links.new(emission.outputs[0],blend.inputs[2])
    out = nodes.new("ShaderNodeOutputMaterial")
    links.new(blend.outputs[0],out.inputs["Surface"])
    material["asset_source"] = "Official Minecraft client 26.4, runtime extraction"
    return material
