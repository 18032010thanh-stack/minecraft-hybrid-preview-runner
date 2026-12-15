"""One Blender process per shard; crop exact native tiles, never upscale."""
from pathlib import Path
from argparse import ArgumentParser
import sys,os,json,subprocess,time,hashlib,importlib
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))

def main():
    p=ArgumentParser();p.add_argument('--episode',required=True);p.add_argument('--start',type=int)
    p.add_argument('--end',type=int);p.add_argument('--frames');p.add_argument('--out',required=True,type=Path)
    p.add_argument('--samples',type=int,default=4);p.add_argument('--atlas',type=int,default=4);p.add_argument('--save-scene',action='store_true')
    a=p.parse_args();episode=a.episode.zfill(2)
    if not os.environ.get('GITHUB_ACTIONS')=='true':raise SystemExit('Production image rendering is authorized only on GitHub Actions.')
    ep=importlib.import_module('stickman.ep'+episode)
    frames=[int(n) for n in a.frames.split(',')] if a.frames else list(range(a.start,a.end))
    if not frames or len(frames)!=len(set(frames)) or min(frames)<0 or max(frames)>=round(ep.DURATION*30):raise ValueError('Invalid frame list')
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);atlas=out/'native_atlas';atlas.mkdir(exist_ok=True)
    source={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(ROOT.rglob('*.py')) if '__pycache__' not in str(p) and 'out/' not in str(p.relative_to(ROOT))}
    cmd=['blender','-b','--factory-startup','-t',str(min(4,os.cpu_count() or 2)),'--python',str(ROOT/'tools/blender_render.py'),'--','--episode',episode,'--frames',','.join(map(str,frames)),'--out',str(atlas),'--samples',str(a.samples),'--atlas',str(a.atlas)]
    if a.save_scene:cmd.append('--save-scene')
    start=time.monotonic();result=subprocess.run(cmd,cwd=ROOT)
    if not (atlas/'atlas.json').exists():raise RuntimeError('Blender produced no receipt; exit '+str(result.returncode))
    from PIL import Image
    receipt=json.loads((atlas/'atlas.json').read_text());records=[]
    assert receipt['width']==1080 and receipt['height']==1920 and receipt['fps']==30
    grouped={}
    for rec in receipt['frames']:grouped.setdefault(rec['atlas'],[]).append(rec)
    for name,items in grouped.items():
        with Image.open(atlas/name) as img:
            for rec in items:
                tile=img.crop(rec['box']).convert('RGB');assert tile.size==(1080,1920)
                f=out/f'{rec["frame"]:06d}.png';tile.save(f,compress_level=2)
                records.append({'frame':rec['frame'],'path':f.name,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
        (atlas/name).unlink()
    records.sort(key=lambda x:x['frame'])
    for f in atlas.glob('*.blend'):f.rename(out/f.name)
    receipt['wall_s']=time.monotonic()-start;receipt['exit_code']=result.returncode;receipt['source_sha256']=source
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2))
    (out/'manifest.json').write_text(json.dumps({'episode':episode,'title':ep.TITLE,'width':1080,'height':1920,'fps':30,'frames':records,'source_sha256':source,'source_commit':os.environ.get('GITHUB_SHA'),'run_id':os.environ.get('GITHUB_RUN_ID'),'complete':result.returncode==0 and [r['frame'] for r in records]==sorted(frames)},indent=2))
    if result.returncode:raise SystemExit(result.returncode)
    assert [r['frame'] for r in records]==sorted(frames)
    print('NATIVE_RENDER_VERIFIED',episode,len(records),round(receipt['wall_s'],3))
if __name__=='__main__':main()

