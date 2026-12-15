"""Build-only V07 coverage, contact and dependency checks. Never renders.

blender --background --factory-startup --python-exit-code 1 \
  --python tools/check_original07_story.py -- --report /tmp/v07-build.json
"""
from pathlib import Path
import argparse
import json
import math
import statistics
import sys
import time

import bpy

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.ideas.original import piston_story as story
from src.ideas.original.scenes import build
from src.ideas.original.rig import HeroRig, Pose

parser=argparse.ArgumentParser()
parser.add_argument('--report')
parser.add_argument('--frames',default='0,74,90,104,131,144,174,190,250,284,316,330,360,365,400,403,405,407,411,450,486,494,497,498,499,501,505,539,555,573,574,584,600,607,618,636,659')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])

# Exercise every authored time without generating frames or a sampled image.
beats=set()
for frame in range(story.FRAME_COUNT):
    t=frame/story.FPS;p=story.hero_pose(t);bird=story.chicken_pose(t)
    assert 0<=story.extension_at(t)<=1
    assert p.radius==142
    assert all(math.isfinite(v) for point in (p.center,*p.foot_pins.values(),*p.hand_pins.values()) for v in point)
    assert max(y for x,y in p.foot_pins.values())<=story.GROUND_Y+1e-6
    if t<18.05:assert p.foot_pins=={'L':(660,1325),'R':(798,1325)}
    if t>=19.10:assert p.foot_pins=={'L':(860,1325),'R':(998,1325)}
    assert (bird is not None)==(t>=15)
    if 16.60<=t<20.12:assert story.extension_at(t)==0
    beats.add(next(name for a,b,name in story.BEATS if a<=t<b))
assert beats=={name for a,b,name in story.BEATS}

rows=[]
for frame in [int(v) for v in args.frames.split(',')]:
    before=time.perf_counter()
    scene=build(7,frame/story.FPS,{'frame':frame,'width':1080,'height':1920})
    seconds=time.perf_counter()-before
    m=json.loads(scene['proof_metrics'])
    assert scene['story_frame_count']==660 and scene['story_timeline_implemented']
    assert not scene['story_complete'] and not scene['visual_approval'] and not scene['reads_reference_frames']
    assert scene.render.engine=='BLENDER_EEVEE_NEXT'
    if m['hand_contact_expected']:
        assert m['hand_to_lever_world_distance'][m['hand_contact_expected']]<1e-5,m
    if m['piston']['expected_contact']:
        assert abs(m['piston']['silhouette_gap_pixels'])<.01,m
    if m['chicken_beak_held_at_breakpoint']:
        assert m['chicken_beak_to_wire_breakpoint_world_distance']<1e-5,m
    if 330<=frame<450:
        # Endpoint distance exceeds the hand radius plus projected grip radius.
        assert m['hand_to_lever_world_distance']['R']>.34,m
    if frame>=574:
        assert m['chicken_feet_pixels']=={'L':[662,1120],'R':[698,1120]},m
    assert not any(image.source=='MOVIE' for image in bpy.data.images)
    assert all(len(obj.data.polygons)==6 for obj in scene.objects if obj.name.startswith(('PistonBody','PistonMovingHead')))
    row={'frame':frame,'seconds_build_only':seconds,'objects':len(scene.objects),
         'meshes':sum(obj.type=='MESH' for obj in scene.objects),
         'curves':sum(obj.type=='CURVE' for obj in scene.objects),
         'metrics':m}
    rows.append(row)
    print('V07_BUILD_FRAME='+json.dumps({k:row[k] for k in ('frame','seconds_build_only','objects')},sort_keys=True),flush=True)

# Native view changes must remove the far eye or all face features; never fake
# a rear drawing by simply rotating a frontal drawing in its image plane.
rig=HeroRig('ViewPreflight')
for view in ('front','three_quarter','profile','back'):
    rig.update(Pose(face_view=view,facing=-1))
    if view=='profile':assert rig.objects['eye0'].hide_render and not rig.objects['eye1'].hide_render
    if view=='back':
        assert all(obj.hide_render for key,obj in rig.objects.items() if key.startswith(('eye','brow','closed_eye','mouth')))

result={'status':'BUILD_ONLY_PASS','blender_version':bpy.app.version_string,
        'semantic_frames_checked':660,'native_frames_built':len(rows),
        'build_seconds_total':sum(row['seconds_build_only'] for row in rows),
        'build_seconds_median':statistics.median(row['seconds_build_only'] for row in rows),
        'production_frames_rendered':0,'visual_approval':False,'audio_complete':False,
        'checked_cc0_assets':list(story.TEXTURE_FILES),'frames':rows}
if args.report:
    destination=Path(args.report);destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(result,indent=2)+'\n')
print('V07_STORY_PREFLIGHT='+json.dumps({k:v for k,v in result.items() if k!='frames'},sort_keys=True),flush=True)
