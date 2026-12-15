"""Check every native PNG and make shard receipt."""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image,ImageDraw
p=argparse.ArgumentParser();p.add_argument('--frames',type=Path,required=True);p.add_argument('--start',type=int,required=True);p.add_argument('--end',type=int,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
m=json.loads((a.frames/'manifest.json').read_text());r=json.loads((a.frames/'receipt.json').read_text())
assert r['engine']=='CYCLES' and r['samples']==4 and [r['width'],r['height']]==[1080,1920]
assert [m['width'],m['height'],m['fps']]==[1080,1920,60]
assert [q['frame'] for q in m['frames']]==list(range(a.start,a.end))
assert sorted(int(x.stem) for x in a.frames.glob('*.png'))==list(range(a.start,a.end))
for q in m['frames']:
    f=a.frames/f'{q["frame"]:06d}.png'
    assert hashlib.sha256(f.read_bytes()).hexdigest()==q['sha256']
    with Image.open(f) as im:assert im.size==(1080,1920)
a.out.mkdir(parents=True,exist_ok=True)
(a.out/'manifest.json').write_text(json.dumps(m,indent=2))
(a.out/'receipt.json').write_text(json.dumps(r,indent=2))
s=Image.new('RGB',(4*180,344),(18,22,29));d=ImageDraw.Draw(s)
for i,n in enumerate(a.start+(a.end-a.start-1)*j//3 for j in range(4)):
    with Image.open(a.frames/f'{n:06d}.png') as im:s.paste(im.resize((180,320),Image.Resampling.LANCZOS),(i*180,24))
    d.text((i*180+4,4),f'Frame {n}',fill='white')
s.save(a.out/'SHARD_PROOF.jpg',quality=93)
print('Verified native 1080x1920 Cycles frames',a.start,a.end)
