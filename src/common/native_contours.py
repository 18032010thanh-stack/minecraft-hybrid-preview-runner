"""Recreate traced drawings as actual Blender 2D curve geometry."""
import gzip
import json
from pathlib import Path

import bpy


def srgb_linear(value):
    s = value / 255.0
    return s / 12.92 if s <= .04045 else ((s + .055) / 1.055) ** 2.4


def material(rgb):
    name = 'ink_' + '_'.join(map(str, rgb))
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*[srgb_linear(v) for v in rgb], 1)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    emit = nodes.new('ShaderNodeEmission')
    emit.inputs['Color'].default_value = mat.diffuse_color
    output = nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(emit.outputs[0], output.inputs['Surface'])
    return mat


def reset_scene(width=1080, height=1920, fps=30):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for group in (bpy.data.curves, bpy.data.meshes, bpy.data.materials):
        for item in list(group):
            if item.users == 0:
                group.remove(item)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.film_transparent = False
    scene.render.fps = fps
    scene.render.fps_base = 1
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'Medium High Contrast' if False else 'None'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.world.color = (1,1,1)
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (1,1,1,1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value = 1
    camera_data = bpy.data.cameras.new('DrawingCamera')
    camera_data.type = 'ORTHO'
    camera_data.ortho_scale = height / 100
    camera_data.clip_start = .01
    camera_data.clip_end = 200
    camera = bpy.data.objects.new('DrawingCamera', camera_data)
    scene.collection.objects.link(camera)
    camera.location = (0,0,50)
    camera.rotation_euler = (0,0,0)
    scene.camera = camera
    return scene


def build_contours(data_path):
    with gzip.open(data_path, 'rt') as handle:
        data = json.load(handle)
    width, height = data['size']
    scene = reset_scene(width, height, int(data['source_fps']))
    for number, shape in enumerate(data['shapes']):
        curve = bpy.data.curves.new(f'InkRegion_{number:03d}', 'CURVE')
        curve.dimensions = '2D'
        curve.fill_mode = 'BOTH'
        curve.resolution_u = 1
        for loop in shape['loops']:
            spline = curve.splines.new('POLY')
            spline.points.add(len(loop)-1)
            values = []
            for x, y in loop:
                values.extend(((x+.5-width/2)/100, (height/2-y-.5)/100, 0, 1))
            spline.points.foreach_set('co', values)
            spline.use_cyclic_u = True
        obj = bpy.data.objects.new(curve.name, curve)
        scene.collection.objects.link(obj)
        # Regions are disjoint. Tiny separation avoids coplanar overlaps on edges.
        obj.location.z = number * .00001
        obj.data.materials.append(material(shape['rgb']))
    scene['source_frame'] = data['source_frame']
    scene['source_decoded_sha256'] = data['source_decoded_sha256']
    scene['reconstruction_method'] = 'Closed native vector contours; no raster planes'
    return scene
