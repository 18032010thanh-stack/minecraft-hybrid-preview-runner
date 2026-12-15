#!/usr/bin/env python3
"""Prove untouched frame geometry is identical before mixed-commit pixel reuse.

This evaluates native scene geometry only. It does not render any images locally.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from stickman import ep05 as current

BASE_COMMIT = '2172fb133047ac87e5812f2198e27234f37b8775'
PATCH_RANGES = [(300, 480), (780, 1020)]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def spans(frames):
    result=[]
    for n in frames:
        if not result or n != result[-1][1]: result.append([n,n+1])
        else: result[-1][1]=n+1
    return result

def verify():
    started=time.monotonic()
    base_path=ROOT/'checkpoints/R03/ep05.py'
    expected_current_sha=sha(ROOT/'stickman/ep05.py')
    expected_base_sha=sha(base_path)
    spec=importlib.util.spec_from_file_location('stickman.ep05_r03_checkpoint', base_path)
    base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
    if base.AUDIO != current.AUDIO or base.HITS != current.HITS:
        raise ValueError('The bounded visual repair must not change the authored audio timeline')
    if (base.FPS,base.DURATION,base.SHOTS) != (current.FPS,current.DURATION,current.SHOTS):
        raise ValueError('The repair must preserve the original shot timeline')
    changed=[];preserved=[];equal=[];digest=hashlib.sha256()
    for n in range(1200):
        before=base.frame(n/30);after=current.frame(n/30)
        a=(before.shapes,before.labels);b=(after.shapes,after.labels)
        same=a==b
        allowed=any(start<=n<end for start,end in PATCH_RANGES)
        if not same and not allowed:
            raise ValueError(f'Geometry changed outside explicitly repaired frame ranges: {n}')
        if not same: changed.append(n)
        else: equal.append(n)
        if not allowed:
            preserved.append(n)
            raw=json.dumps(a,separators=(',',':'),allow_nan=False).encode()
            digest.update(n.to_bytes(4,'big'));digest.update(hashlib.sha256(raw).digest())
        if n%200==199:print(f'Exact geometry comparison: {n+1}/1200 frames evaluated',flush=True)
    if sha(ROOT/'stickman/ep05.py')!=expected_current_sha or sha(base_path)!=expected_base_sha:
        raise ValueError('Source changed while equivalence was being evaluated; rerun against a frozen snapshot')
    if not changed: raise ValueError('No geometry changed in the purported repair')
    result={'status':'PASS_EXACT_NATIVE_GEOMETRY_EQUIVALENCE','base_commit':BASE_COMMIT,
            'base_episode_sha256':sha(base_path),'patch_episode_sha256':sha(ROOT/'stickman/ep05.py'),
            'native_profile':{'width':1080,'height':1920,'fps':30,'frames':1200},
            'patch_ranges':PATCH_RANGES,'range_semantics':'start inclusive, end exclusive',
            'preserved_frame_count':len(preserved),'preserved_ranges':spans(preserved),
            'preserved_geometry_and_labels_exactly_equal':True,
            'preserved_geometry_sequence_sha256':digest.hexdigest(),
            'changed_frame_count':len(changed),'changed_ranges':spans(changed),
            'total_identical_geometry_frames':len(equal),'audio_and_shot_timeline_unchanged':True,
            'source_sha256':{str(p.relative_to(ROOT)):sha(p) for p in sorted((ROOT/'stickman').glob('*.py'))},
            'elapsed_seconds':time.monotonic()-started,
            'scope':'Exact ordered polygon coordinates, per-vertex colors, z depths and labels for every reused frame. Separate encoded/decoded pixel checks are mandatory during overlay assembly.',
            'aesthetic_approval':False}
    out=ROOT/'qa/EP05_R04_GEOMETRY_EQUIVALENCE.json'
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='source_sha256'},indent=2))
    return result

if __name__=='__main__': verify()
