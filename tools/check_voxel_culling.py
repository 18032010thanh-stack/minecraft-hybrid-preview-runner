"""Build-only Blender checks for native voxel culling.

Run: blender --background --factory-startup --python tools/check_voxel_culling.py
Uses authored test materials and geometry; performs no rendering or file download.
"""
from pathlib import Path
import json
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.standalone import trees


materials = {}


def test_material(name):
    if name in materials:
        return materials[name]
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get('Principled BSDF')
    if name == 'alpha':
        shader.inputs['Alpha'].default_value = .5
    elif name == 'transmissive':
        shader.inputs['Transmission Weight'].default_value = .8
    elif name == 'linked_alpha':
        value = material.node_tree.nodes.new('ShaderNodeValue')
        value.outputs[0].default_value = 1
        material.node_tree.links.new(value.outputs[0], shader.inputs['Alpha'])
    materials[name] = material
    return material


def mesh_surface(obj, omit_interface=False):
    result = []
    for polygon in obj.data.polygons:
        corners = tuple(tuple(obj.data.vertices[v].co) for v in polygon.vertices)
        if omit_interface and all(point[0] == .5 for point in corners):
            continue
        uvs = tuple(tuple(obj.data.uv_layers.active.data[loop].uv) for loop in polygon.loop_indices)
        material = obj.data.materials[polygon.material_index].name
        result.append((corners, uvs, material))
    return sorted(result)


def build_pair(name, second='right', enabled=True):
    batch = trees.Voxels(name, cull_solids=enabled)
    # Six distinct face assignments also exercise material-index preservation.
    batch.add((0,0,0), faces=['bottom','top','front','left','back','side'])
    batch.add((1,0,0), faces=second)
    return batch.finish()


original_texture = trees.texture
checks = []
try:
    trees.texture = test_material
    baseline = build_pair('Baseline', enabled=False)
    candidate = build_pair('Candidate')
    assert len(baseline.data.polygons) == 12
    assert len(candidate.data.polygons) == 10
    assert candidate['solid_faces_before'] == 12
    assert candidate['solid_faces_culled'] == 2
    assert candidate['solid_faces_kept'] == 10
    assert mesh_surface(candidate) == mesh_surface(baseline, omit_interface=True)
    checks.append({'case':'opaque_pair', 'before_faces':12, 'after_faces':10,
                   'external_geometry_uv_materials_identical':True})
    for second in ('alpha','transmissive','linked_alpha'):
        candidate = build_pair(second, second=second)
        assert len(candidate.data.polygons) == 12, second
        assert candidate['solid_faces_culled'] == 0, second
        checks.append({'case':second, 'before_faces':12, 'after_faces':12})
    assert bpy.context.scene['solid_faces_before'] == 60
    assert bpy.context.scene['solid_faces_culled'] == 2
    assert bpy.context.scene['solid_faces_kept'] == 58
finally:
    trees.texture = original_texture

print('VOXEL_CULLING_PREFLIGHT=' + json.dumps({
    'status':'BUILD_ONLY_PASS', 'blender_version':bpy.app.version_string,
    'production_rendered':False, 'visual_approval':False, 'checks':checks,
}, sort_keys=True))
