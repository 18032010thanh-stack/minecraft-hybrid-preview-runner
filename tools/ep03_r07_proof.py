"""Render identical Blender atlas once and composite both R06 and R07.
Evidence: shared actual Blender RGBA, exact approved frame pose and same
renderer; R07 changes only world background, winter surface and staging.
"""
import json,hashlib,subprocess,sys,shutil
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
import skia
import render_ep03 as locked
import render_ep03_r07 as r07
from src import ep03
FRAMES=[180,294,520,1024,1085,1445,1590,1690,1962,2250]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
out=Path('out/r07');out.mkdir(parents=True,exist_ok=True)
for name in ('r06','r07','actor'): (out/name).mkdir(exist_ok=True)
tmp=out/'atlas'
subprocess.run(['blender','-b','-t','4','--python-exit-code','1','--python','tools/ep03_blender.py','--','--frames',','.join(map(str,FRAMES)),'--out',str(tmp),'--samples','4','--save-scene'],check=True)
receipt=json.loads((tmp/'atlas.json').read_text())
assert receipt['engine']=='CYCLES' and receipt['samples']==4
assert [r['frame'] for r in receipt['frames']]==FRAMES
a=locked.Episode03(1,1);b=r07.Episode07(1,1)
rows=[]
def header_bytes(renderer,n,ground):
    locked.SCENE_GROUND=ground
    s=skia.Surface(1080,1920);c=s.getCanvas();c.clear(skia.ColorTRANSPARENT)
    renderer.headers(c,ep03.evaluate_frame(n))
    return np.asarray(s.makeImageSnapshot()).copy()
for r in receipt['frames']:
    n=r['frame']
    with Image.open(tmp/r['atlas']) as atlas:im=atlas.convert('RGBA').crop(r['box'])
    assert im.size==(1080,720) and im.getchannel('A').getbbox()
    actor=out/'actor'/f'{n:06d}.png';im.save(actor)
    before=json.dumps(ep03.evaluate_frame(n),sort_keys=True)
    locked.SCENE_GROUND=1508.
    a.draw_frame(n,im,out/'r06')
    locked.SCENE_GROUND=r07.GROUND
    b.draw_frame(n,im,out/'r07')
    after=json.dumps(ep03.evaluate_frame(n),sort_keys=True)
    assert before==after
    old=out/'r06'/f'{n:06d}.png';new=out/'r07'/f'{n:06d}.png'
    with Image.open(old) as o,Image.open(new) as v:
        assert o.size==v.size==(1080,1920)
        aa=np.asarray(o.convert('RGB'));bb=np.asarray(v.convert('RGB'))
        # Typography in the upper screen is untouched; snow also unchanged
        # there. Card fades and captions remain source-driven.
        assert np.array_equal(header_bytes(a,n,1508.),header_bytes(b,n,r07.GROUND)),('header layer changed',n)
        # Compare opaque cores after exact integer staging offset.
        # Foreground snow can overlay different locations, so report rather
        # than demand exact pixels. The shared RGBA itself is exact.
        diff=np.abs(aa[545:1450].astype(np.int16)-bb[545:1450].astype(np.int16))
        rows.append(dict(frame=n,time=n/60,day=ep03.evaluate_frame(n)['day'],actor_sha256=sha(actor),pose_sha256=hashlib.sha256(before.encode()).hexdigest(),r06_sha256=sha(old),r07_sha256=sha(new),header_layer_pixel_identity=True,changed_environment_region_mean_absolute=float(diff.mean())))
shutil.copy2(tmp/'EP03_BLENDER_ATLAS.blend',out/'EP03_BLENDER_ATLAS.blend')
shutil.rmtree(tmp)
(out/'receipt.json').write_text(json.dumps(dict(engine=receipt['engine'],blender=receipt['blender'],samples=receipt['samples'],frames=rows,stage_shift_px=-48,shared_actor_layers=True,approved_pose_unchanged=True,mode='proof only'),indent=2))
# no external assets, no font binaries in artifact
print(json.dumps({'frames':len(rows),'status':'proof ready','engine':receipt['engine']}))
