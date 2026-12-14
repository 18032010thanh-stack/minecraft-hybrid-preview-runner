"""Recompose the ten verified Blender proof layers, no second Blender render.
R07 foreground edge fix must not change the previous visual proof above y=1678.
"""
import hashlib,json
from pathlib import Path
from PIL import Image
import numpy as np
import render_ep03 as locked
import render_ep03_r07 as r07
from src import ep03

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
original=Path('out/original-proof');out=Path('out/reproof')
(out/'r07').mkdir(parents=True,exist_ok=True)
receipt=json.loads((original/'receipt.json').read_text())
assert receipt['blender']=='4.0.2' and receipt['engine']=='CYCLES' and receipt['samples']==4
assert receipt['shared_actor_layers'] and receipt['approved_pose_unchanged'] and len(receipt['frames'])==10
locked.SCENE_GROUND=r07.GROUND
renderer=r07.Episode07(1,1)
rows=[]
for row in receipt['frames']:
    n=row['frame'];name=f'{n:06d}.png'
    layer=original/'actor'/name;old=original/'r07'/name
    assert sha(layer)==row['actor_sha256'] and sha(old)==row['r07_sha256']
    before=json.dumps(ep03.evaluate_frame(n),sort_keys=True)
    assert hashlib.sha256(before.encode()).hexdigest()==row['pose_sha256']
    with Image.open(layer) as im:
        assert im.size==(1080,720)
        renderer.draw_frame(n,im.convert('RGBA'),out/'r07')
    assert before==json.dumps(ep03.evaluate_frame(n),sort_keys=True)
    new=out/'r07'/name
    with Image.open(old) as im: aa=np.asarray(im.convert('RGB')).copy()
    with Image.open(new) as im: bb=np.asarray(im.convert('RGB')).copy()
    assert aa.shape==bb.shape==(1920,1080,3)
    # Whole visible action/UI/weather above foreground fade must be identical.
    assert np.array_equal(aa[:1678],bb[:1678]), ('unexpected non-floor edit',n)
    # Fade must reach black before the canvas ends at y=1829, independent
    # of day or scene alpha. Bottom UI corners are excluded from these rows.
    assert int(bb[1828].max())<=1 and int(bb[1829].max())<=1, ('bottom edge',n)
    assert np.all(bb[1678:1829]<=aa[1678:1829]+0), ('foreground got brighter',n)
    # Require the sharp edge removed on frames with visible environment.
    old_step=float(np.abs(aa[1828].astype(np.int16)-aa[1829].astype(np.int16)).mean())
    new_step=float(np.abs(bb[1828].astype(np.int16)-bb[1829].astype(np.int16)).mean())
    assert new_step<=1.0
    rows.append(dict(row,r07_sha256=sha(new),original_r07_sha256=row['r07_sha256'],above_fade_pixel_identity=True,old_edge_luma_step=old_step,new_edge_luma_step=new_step))
(out/'receipt.json').write_text(json.dumps(dict(receipt,frames=rows,mode='verified reused Blender proof / floor fade',reused_actor_artifact=16627398945,reused_actor_run=49000509508,foreground_fade_world_y=[1780,1918]),indent=2))
print(json.dumps({'status':'PASS','frames':len(rows),'original_blender_layers_reused':True,'all_above_fade_identical':True,'max_bottom_edge_step':max(r['new_edge_luma_step'] for r in rows)}))
