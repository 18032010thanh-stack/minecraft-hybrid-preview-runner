"""Bounded meaningful production checks; no local image rendering."""
from pathlib import Path
from argparse import ArgumentParser
import sys,json,hashlib,math,importlib,time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))

def main():
    p=ArgumentParser();p.add_argument('--request',type=Path,default=Path('render_request.json'));a=p.parse_args()
    request=json.loads(a.request.read_text());assert request['mode'] in ['proof','full','recovery']
    jobs=request['jobs'];assert jobs and len(jobs)<=80
    labels=set();mods={};coverage={};started=time.monotonic()
    for job in jobs:
        ep=str(job['episode']).zfill(2);assert ep in ['01','02','03','04','05']
        if ep not in mods:mods[ep]=importlib.import_module('stickman.ep'+ep)
        module=mods[ep];assert module.FPS==30 and 30<=module.DURATION<=55
        frame_list=[int(n) for n in job['frames'].split(',')] if job.get('frames') else list(range(job['start'],job['end']))
        assert frame_list and min(frame_list)>=0 and max(frame_list)<round(module.DURATION*30)
        label=job['label'];assert label not in labels;labels.add(label)
        previous=coverage.setdefault(ep,set());assert not previous.intersection(frame_list),('duplicate_dispatch',ep,label);previous.update(frame_list)
        # All requested instants must evaluate, no hidden last-frame failure.
        checks=frame_list if len(frame_list)<30 else sorted(set(frame_list[::5]+[frame_list[-1]]))
        for n in checks:
            c=module.frame(n/30);assert len(c.shapes)>80,('empty_scene',ep,n)
            assert c.meta.get('shot') is not None and c.meta.get('action'),('missing_intent',ep,n)
            for pts,col,z in c.shapes:
                assert len(pts)>=3 and math.isfinite(z) and z<20
                assert all(math.isfinite(x+y) for x,y in pts)
            for lab in c.labels:assert lab['size']>=12
    for ep,mod in mods.items():
        assert all(s['end']>s['start'] for s in mod.SHOTS)
        assert abs(mod.SHOTS[0]['start'])<1e-9 and abs(mod.SHOTS[-1]['end']-mod.DURATION)<1e-6
        for one,two in zip(mod.SHOTS,mod.SHOTS[1:]):assert abs(one['end']-two['start'])<1e-6
    if request['mode']=='full':
        assert set(coverage)=={'01','02','03','04','05'}
        for ep,mod in mods.items():assert coverage[ep]==set(range(round(mod.DURATION*30))),('incomplete_full',ep)
    out=ROOT/'out/check';out.mkdir(parents=True,exist_ok=True)
    result={'status':'analytical_preflight_passed','mode':request['mode'],'jobs':len(jobs),'requested_unique_frames':{ep:len(fr) for ep,fr in coverage.items()},'elapsed_s':time.monotonic()-started,'quality_status':'UNASSESSED until native image, moving image and full audio review','source_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'stickman').glob('*.py'))}}
    (out/'PREFLIGHT.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
