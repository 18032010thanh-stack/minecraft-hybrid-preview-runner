"""Frame policy for every picture in VIDEO11; all ranges are half-open.

This is an operational render plan, not a claim of matching source completion.
Native prop pixels are always excluded from the 2D drawing reconstruction.
"""
from pathlib import Path
import json

POLICY=[
 dict(start=0,end=71,shot='intro',technique='HYBRID',props=['chocolate_cake'],mask='tracked cake pixel silhouette; preserve sticker white outline and snow drawing',ready='PROP_CANDIDATE_TRACK_PENDING'),
 dict(start=71,end=110,shot='cake_full',technique='HYBRID',props=['chocolate_cake','carrot_cake'],mask='track two16x16 sprite affine grids; keep card occlusion',ready='PROP_CANDIDATE_TRACK_PENDING'),
 dict(start=110,end=225,shot='cake_rift',technique='HYBRID',props=['chocolate_cake','carrot_cake'],mask='track reduced and moving cake grids as hero walks off left',ready='PROP_CANDIDATE_TRACK_PENDING'),
 dict(start=225,end=310,shot='glass_egg',technique='HYBRID',props=['oak_plank','glass','egg','glass_shards','egg_fragments'],mask='static oak/glass grid plus per-frame fragment/egg pixel silhouettes',ready='GLASS_CANDIDATE_SHARDS_PENDING'),
 dict(start=310,end=384,shot='locator_horse',technique='DRAWN_WITH_GAME_UI',props=[],mask=None,ready='READY_FOR_EXACT_DRAWING_TRACE'),
 dict(start=384,end=476,shot='flail',technique='HYBRID',props=['crafting_table','chain_top','chain_falling','chain_ground'],mask='polygon[(163,1034),(513,1034),(513,1485),(163,1485)] only, fixed native props',ready='F412_HYBRID_CANARY_PENDING'),
 dict(start=476,end=517,shot='milk_card_throw',technique='DRAWN_ONLY',props=[],mask=None,ready='READY_FOR_EXACT_DRAWING_TRACE'),
 dict(start=517,end=595,shot='milk_card_rift',technique='DRAWN_ONLY',props=[],mask=None,ready='READY_FOR_EXACT_DRAWING_TRACE'),
 dict(start=595,end=645,shot='cushion_fort',technique='DRAWN_ONLY',props=[],mask=None,ready='READY_FOR_EXACT_DRAWING_TRACE'),
 dict(start=645,end=677,shot='weapon_trims',technique='HYBRID',props=['emerald_trimmed_sword'],mask='tracked rotated pixel sword only; preserve hands foreground',ready='NATIVE_SWORD_GRID_PENDING'),
 dict(start=677,end=771,shot='wolf_fetch',technique='HYBRID',props=['bow','arrow'],mask='tracked pixel bow/arrow; dog and hero remain drawing',ready='NATIVE_BOW_ARROW_TRACK_PENDING'),
 dict(start=771,end=954,shot='carrot_armor',technique='DRAWN_ONLY',props=[],mask=None,ready='READY_FOR_EXACT_DRAWING_TRACE'),
 dict(start=954,end=1006,shot='shock',technique='DRAWN_ONLY',props=[],mask=None,ready='READY_FOR_EXACT_DRAWING_TRACE'),
]

def policy(frame):
    if not 0<=frame<1006:raise ValueError('VIDEO11 frame outside decoded picture extent')
    return next(p for p in POLICY if p['start']<=frame<p['end'])

def dump(path):
    assert POLICY[0]['start']==0 and POLICY[-1]['end']==1006
    assert all(a['end']==b['start'] for a,b in zip(POLICY,POLICY[1:]))
    payload={'video_id':11,'fps':30,'picture_frames':1006,'picture_duration_seconds':1006/30,'frame_policy':POLICY,'drawing_ready_frames':sum(p['end']-p['start'] for p in POLICY if not p['props']),'hybrid_frames':sum(p['end']-p['start'] for p in POLICY if p['props']),'full_videos_rendered':0,'full_video_qa_pass':False,'final':False,'render_engines':{'drawn':'BLENDER_WORKBENCH FLAT/MATERIAL exact pixel boundaries AA OFF, Standard view','hybrid':'EEVEE canary before scale; Workbench only after all native props use explicit color-cell materials and a GitHub image check'},'blockers':['Native sprite affine motion still needs all-frame tracking','Glass shatter/egg fragment motion not implemented','Exact-cell hybrid f412 GitHub canary not yet reviewed','Source audio cannot be heard by this agent; private mux and audible QA remain parent tasks'],'reference_derivative_provenance':'REFERENCE_DERIVED_RECONSTRUCTION; not CC0/MIT unless a third-party downloaded asset explicitly lists that license'}
    Path(path).write_text(json.dumps(payload,indent=2));return payload
if __name__=='__main__':
    p=Path(__file__).resolve().parents[2]/'specs'/'video11'/'production_policy.json';d=dump(p);print({k:d[k] for k in ['picture_frames','drawing_ready_frames','hybrid_frames']})
