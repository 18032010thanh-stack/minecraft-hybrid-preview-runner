"""Build-only contact invariants; no rendering, reference reads or asset downloads."""
from copy import deepcopy
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.ideas import native as N
from src.ideas.original.rig import HeroRig, Pose


def snapshot(rig):
    result = []
    for key,obj in sorted(rig.objects.items()):
        if obj.hide_render:
            continue
        if obj.type == 'MESH':
            geometry = tuple(tuple(v.co) for v in obj.data.vertices)
        else:
            geometry = tuple(tuple(p.co) for p in obj.data.splines[0].bezier_points)
        result.append((key,geometry,tuple(obj.location)))
    return tuple(result)


def near(actual, expected):
    assert (Vector(actual)-Vector(expected)).length < 1e-6, (actual,expected)


pose = Pose(center=(715,750), radius=142, foreground_hand='R')
rig = HeroRig('ContactPreflight').update(pose)
before = snapshot(rig)
pinned = deepcopy(pose)
pinned.hand_pins = dict(rig.hand_pixels)
pinned.foot_pins = dict(rig.foot_pixels)
rig.update(pinned)
assert snapshot(rig) == before
assert rig.hand_depths == {'L':.17, 'R':.54}
near(rig.hand_world('L'), N.point(*rig.hand_pixels['L'],.17))
near(rig.hand_world('R'), N.point(*rig.hand_pixels['R'],.54))

pinned.hand_pins['R'] = (918,1130)
pinned.foot_pins = {'L':(660,1325),'R':(798,1325)}
for center,radius,squash in [((715,750),142,(1,1)),
                             ((760,780),160,(1.12,.88)),
                             ((680,730),120,(.85,1.15))]:
    pinned.center,pinned.radius,pinned.squash = center,radius,squash
    rig.update(pinned)
    assert rig.hand_pixels['R'] == (918,1130)
    assert rig.foot_pixels == pinned.foot_pins
    near(rig.hand_world('R'), N.point(918,1130,.54))
    near(rig.foot_world('L'), N.point(660,1325,.07))
    near(rig.foot_world('R'), N.point(798,1325,.07))

rig.root.matrix_world = Matrix.Translation((2,-3,1)) @ Matrix.Rotation(.23,4,'Z')
near(rig.hand_world('R'), rig.root.matrix_world @ Vector(N.point(918,1130,.54)))
near(rig.foot_world('L'), rig.root.matrix_world @ Vector(N.point(660,1325,.07)))
before = snapshot(rig)
objects = len(rig.objects)
rig.update(pinned)
assert snapshot(rig) == before
assert len(rig.objects) == objects
invalid = deepcopy(pinned)
invalid.foot_pins['L'] = (float('nan'),1325)
try:
    rig.update(invalid)
except ValueError:
    pass
else:
    raise AssertionError('Non-finite contact pin must fail')
assert Pose().hand_pins == {} and Pose().foot_pins == {}
print('ORIGINAL_CONTACT_PREFLIGHT=' + json.dumps({
    'status':'BUILD_ONLY_PASS','blender_version':bpy.app.version_string,
    'default_geometry_preserved_by_equivalent_pins':True,
    'fixed_contacts_survive_body_motion':True,'rear_hand_depth_correct':True,
    'world_transform_applied_once':True,'same_frame_geometry_repeatable':True,
    'production_rendered':False,'visual_approval':False,
}, sort_keys=True))
