"""Bridge Test. A lit voxel set with the supplied native 2D hero."""

from math import pi, sin
from pathlib import Path
import os
from random import Random

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

from ...common.native_contours import reset_scene
from .. import native as draw

from .motion import blend, blink, ease, progress
from .rig import HeroRig, Pose

FACES = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
         (3, 7, 6, 2), (0, 4, 7, 3), (1, 2, 6, 5)]
CORNERS = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
           (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
TEXTURES = ("cobblestone", "dirt", "grass_block_side", "grass_block_top",
            "oak_log", "oak_log_top", "stone_bricks")
STEPS = {
    "L": ((1.28, 1.64, -1.67), (2.98, 3.29, -1.94), (3.65, 3.98, -2.53),
          (5.12, 5.49, -1.57), (6.35, 6.72, .10), (7.16, 7.53, 1.14)),
    "R": ((.76, 1.13, -1.14), (3.29, 3.55, -1.53), (4.01, 4.30, -2.05),
          (4.68, 5.04, -1.15), (5.94, 6.32, -.38), (6.76, 7.12, .78),
          (7.54, 7.79, 1.52)),
}


def planted_foot(side, t):
    x, y = (-1.99, -.40) if side == "L" else (-1.58, -.26)
    for start, end, target in STEPS[side]:
        if t < start:
            break
        if t < end:
            u = progress(t, start, end)
            return blend(x, target, ease(u)), y, .21*sin(pi*u)
        x = target
    return x, y, 0


def colored_material(name, rgb, roughness=1):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*[draw.linear(c) for c in rgb], 1)
    shader.inputs["Roughness"].default_value = roughness
    material.diffuse_color = shader.inputs["Base Color"].default_value
    return material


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


class Bridge:
    def __init__(self, width, height, fps):
        self.width, self.height = width, height
        self.scene = reset_scene(width, height, fps)
        self.scene.render.engine = "BLENDER_EEVEE_NEXT"
        self.scene.eevee.taa_render_samples = 12
        self.scene["preview_title"] = "B | Bridge Test"
        self.scene["character_source"] = "src/ideas/original/rig.py"
        self.scene.camera.data.type = "PERSP"
        self.scene.camera.data.sensor_fit = "VERTICAL"
        self.scene.camera.data.lens = 34
        self.scene.camera.data.clip_start = .15
        self.meshes = {}
        self.materials = {name: vanilla_material(name, name) for name in TEXTURES}
        self.materials.update(
            grass_block_top=vanilla_material("grass top", "grass_block_top", (145,189,89)),
            grass_block_side=vanilla_material("grass side", "grass_block_side_composited"),
            sand=vanilla_material("sand", "sand"),
            water=vanilla_material("water", "water_still_frame", (63,118,228)),
            moss=vanilla_material("oak leaves", "oak_leaves_opaque", (119,171,47)),
            needles=vanilla_material("oak leaves dark", "oak_leaves_opaque", (119,171,47)),
            cloud=draw.material((245,248,255)),
            sky=draw.material((120,169,255)))
        self.hero = HeroRig("BridgeHero")
        self.build_valley()
        self.sand = self.block("Loose sand", (0, 0, 0), (1, 1, 1), "sand")
        self.stone = self.block("Solid bridge tile", (-2.63, -.11, .46), (1, 1, 1), "cobblestone")
        self.dust = [self.block(f"Sand grain {i}", (0, 0, 0), (.07, .07, .07), "sand") for i in range(16)]
        self.wakes = [self.block(f"Shallow-water glint {i}", (0, 0, 0), (.3, .012, .01), "cloud")
                      for i in range(7)]
        self.light()

    def block(self, name, center, size, material, top=None, bottom=None):
        key = (material, top, bottom, tuple(size))
        if key not in self.meshes:
            mesh = bpy.data.meshes.new("Shared block "+material)
            mesh.from_pydata([(x/2, y/2, z/2) for x, y, z in CORNERS], [], FACES)
            mesh.update()
            for variant in (bottom or material, top or material, material):
                mesh.materials.append(self.materials[variant])
            uv = mesh.uv_layers.new(name="Face UV")
            for face in mesh.polygons:
                face.material_index = min(2, face.index)
                for loop in face.loop_indices:
                    vertex = mesh.vertices[mesh.loops[loop].vertex_index].co
                    x,y,z = (v+.5 for v in vertex)
                    if face.index in (0,1): xy = (x*size[0], y*size[1])
                    elif face.index in (2,3): xy = ((x if face.index==2 else 1-x)*size[0], z*size[2])
                    else: xy = ((y if face.index==5 else 1-y)*size[1], z*size[2])
                    uv.data[loop].uv = xy
            self.meshes[key] = mesh
        obj = bpy.data.objects.new(name, self.meshes[key])
        self.scene.collection.objects.link(obj)
        obj.location, obj.scale = center, size
        return obj

    def build_valley(self):
        random = Random(33)
        # Leave a single block of empty space between the two grass banks.
        banks = list(range(-8, 0))+[1, 2]+list(range(5, 14))
        for x in banks:
            for y in range(-2, 5):
                self.block("Grass cap", (x, y, -.5), (1, 1, 1), "grass_block_side", "grass_block_top", "dirt")
                if x in (-1, 1, 2, 5) or y == -2:
                    self.block("Exposed bank", (x, y, -1.5), (1, 1, 1), "dirt")
                    self.block("Bank rock", (x, y, -2.5), (1, 1, 1), "cobblestone")
        self.block("Creek bed", (0, 1.5, -2.9), (1, 16, .30), "cobblestone")
        self.block("Creek surface", (0, 1.5, -2.62), (1.01, 17, .014), "water")
        self.block("Wider creek bed", (3.5, 1.5, -2.9), (2, 16, .30), "cobblestone")
        self.block("Wider creek surface", (3.5, 1.5, -2.62), (2.01, 17, .014), "water")
        for x in (-6, -5, -4, 2, 5, 6, 7, 8, 9, 10, 11, 12):
            for y in range(3, 11):
                top = int(max(0, min(5, (y-2)*(.65+.3*sin(x*.73)) + random.uniform(-.65, .65))))
                if top:
                    for level in range(top):
                        self.block("Dirt bluff", (x, y, level-.5), (1, 1, 1), "dirt")
                    self.block("Grass bluff rim", (x, y, top-.5), (1, 1, 1),
                               "grass_block_side", "grass_block_top", "dirt")
        for x, y, height in ((-4, 3, 3), (-7, 1, 0), (2, 4, 2), (5, 3, 2), (8, 5, 4), (-5, 7, 5)):
            for level in range(3):
                self.block("Oak log", (x, y, height+level+.5), (1,1,1), "oak_log", "oak_log_top", "oak_log_top")
            for level, radius in ((2,1),(3,1),(4,0)):
                for dx in range(-radius,radius+1):
                    for dy in range(-radius,radius+1):
                        if level==2 and dx==dy==0: continue
                        self.block("Oak leaves", (x+dx,y+dy,height+level+.5), (1,1,1), "moss")
        for x, height in enumerate((1, 2, 3, 2, 2, 3, 4, 3, 2, 2, 1, 1), start=-4):
            for y in (9,10):
                for level in range(height):
                    self.block("Far ridge voxel", (x,y,level-.5), (1,1,1),
                               "grass_block_side" if level==height-1 else "dirt",
                               "grass_block_top" if level==height-1 else "dirt", "dirt")
        for x, y, z in ((-6, -1.0, 0), (-3, 1.3, 0), (-1.42, 1.75, 0), (2.15, 1.25, 0),
                        (2.36, -.7, 0), (5.1, -.4, 0), (6.6, 1.4, 0)):
            for dx in (-.11, 0, .13):
                tuft = random.uniform(.18, .48)
                self.block("Pixel grass blade", (x+dx, y, z+tuft/2), (.085, .075, tuft), "moss")
        self.block("Far sky", (0, 26, 10), (72, .1, 52), "sky")
        for x, y, z, w in ((-8, 20, 8, 5), (1, 24, 10, 6), (11, 23, 8, 4), (-1, 23, 6, 3)):
            self.block("Block cloud", (x, y, z), (w, .45, .32), "cloud")
            self.block("Cloud tier", (x+.85, y, z+.32), (w*.57, .35, .32), "cloud")

    def light(self):
        background = self.scene.world.node_tree.nodes.get("Background")
        background.inputs["Color"].default_value = (.39, .53, .66, 1)
        background.inputs["Strength"].default_value = .63
        sun = bpy.data.lights.new("Late-afternoon sun", "SUN")
        sun.energy, sun.angle, sun.color = 1.8, .05, (1, 1, 1)
        sun_obj = bpy.data.objects.new(sun.name, sun)
        self.scene.collection.objects.link(sun_obj)
        sun_obj.rotation_euler = Vector((-.68, .35, -1)).to_track_quat("-Z", "Y").to_euler()
        fill = bpy.data.lights.new("Diffuse sky fill", "SUN")
        fill.energy, fill.angle, fill.color = .55, .40, (1, 1, 1)
        fill_obj = bpy.data.objects.new(fill.name, fill)
        self.scene.collection.objects.link(fill_obj)
        fill_obj.rotation_euler = Vector((.45, -.4, -1)).to_track_quat("-Z", "Y").to_euler()

    def pixel(self, point):
        projected = world_to_camera_view(self.scene, self.scene.camera, Vector(point))
        return projected.x*1080, (1-projected.y)*1920, projected.z

    def update(self, t):
        def at(a, b):
            return ease(progress(t, a, b))

        camera = self.scene.camera
        if 2.28 <= t < 3.19:
            camera.location = (2.8, -5.85, 3.7)
            target, camera.data.lens = (-.08, .04, -.84), 42
        else:
            u = at(6.32, 8.47)
            camera.location = (2.66+1.55*u, -7.55-.4*u, 3.20+.24*u)
            target, camera.data.lens = (-.67+2.25*u, .05, .67), 36-3*u
        camera.rotation_euler = (Vector(target)-camera.location).to_track_quat("-Z", "Y").to_euler()
        self.scene.view_layers[0].update()

        stone_x = -.12+0.12*at(5.27, 5.56)
        stone_lift = at(4.10, 4.71)*(1-at(5.28, 5.56))
        self.stone.location = (-2.63+(stone_x+2.63)*at(4.71, 5.28), -.11, -.50+.96*(1-at(5.28, 5.56))+.64*stone_lift)
        self.sand.location = (-1.15+1.15*at(.86, 1.99), -.12, 1.13-.64*at(1.37, 2.05))
        if t >= 2.05:
            f = progress(t, 2.05, 2.73)
            self.sand.location.z = .49-2.70*f*f
        for i, grain in enumerate(self.dust):
            u = progress(t, 2.62, 3.12)
            grain.hide_render = not 2.62 <= t < 3.12
            angle = i*2.399
            grain.location = (.35*u*sin(angle), -.12+.60*u*sin(angle+pi/2),
                              -2.55+(1.05+.24*sin(i))*u*(1-u))
        for i, wake in enumerate(self.wakes):
            wake.location = (.13*sin(i*4), -.4+1.33*i+.06*sin(t*2+i), -2.60)
            wake.scale.x = .14+.16*(.5+.5*sin(t*4+i))

        x = -1.80+.37*at(.67, 1.90)-.31*at(2.91, 3.35)-.55*at(3.48, 4.20)+.89*at(4.55, 5.45)
        x += .92*at(5.96, 6.51)+.87*at(6.54, 7.16)+.90*at(7.19, 7.73)
        passing = 5.94 <= t < 7.75
        step = .5+.5*sin((t-5.94)*8.6)
        launch = max(0, sin((t-5.94)*8.6))
        left, right = (planted_foot(side, t) for side in ("L", "R"))
        anchor = (x, -.35, 0)
        head_z = 1.55-.21*at(3.60, 4.30)+.21*at(4.40, 4.94)+(.035*launch if passing else 0)
        hx, hy, _ = self.pixel((x, -.36, head_z))
        _, hy2, _ = self.pixel((x, -.36, head_z+.33))
        _, _, depth = self.pixel(anchor)
        p = Pose(center=(hx, hy), radius=abs(hy2-hy), head_angle=-.05+.17*at(2.80, 3.29)-.12*at(4.22, 4.85),
                 expression=("smile" if t<1.48 else "determined" if t<2.08 else "shock" if t<3.23
                             else "skeptical" if t<3.66 else "determined" if t<5.63
                             else "worry" if t<6.85 else "grin" if t<8.13 else "skeptical"),
                 gaze=(.75, .83 if 2.04<t<3.42 or t>7.75 else .16),
                 face_view="three_quarter" if t<7.82 else "front", foreground_hand="R", blink=blink(t, 1.5))
        p.foot_pins = {side: (px, py-5) for side, contact in (("L", left), ("R", right))
                       for px, py, _ in [self.pixel(contact)]}
        if .07 <= t < 2.12 or 4.11 <= t < 5.59:
            cube = self.sand if t < 2.12 else self.stone
            px, py, cube_depth = self.pixel(cube.location+Vector((-.45, -.44, .14)))
            neutral = (hx+.74*p.radius, hy+2.03*p.radius)
            enter = 1 if cube == self.sand else at(4.11, 4.32)
            leaving = 1-at(2.05, 2.12) if cube == self.sand else 1-at(5.49, 5.59)
            p.hand_pins["R"] = blend(neutral, (px, py), enter*leaving)
            depth = min(depth, cube_depth+.015)
        elif passing:
            p.hands = {"L": (-.97-.3*step, 1.07), "R": (.91+.22*step, 1.06)}
            p.knee_bend = {"L": .16*step, "R": -.12*(1-step)}
        elif t >= 7.75:
            p.hands = {"L": (-.71, 2.25), "R": (.73+at(8.11, 8.6)*.45, 2.29-at(8.11, 8.6)*.91)}
        self.hero.update(p)
        self.hero.billboard_to_camera(camera, depth=depth-.025)
        # Preserve the puppet's draw order at this camera distance. The layer
        # separation remains under two centimeters and leaves its design intact.
        self.hero.root.matrix_world @= Matrix.Diagonal((1, 1, 24, 1))
