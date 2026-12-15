"""Preview-only native Blender plates plus licensed inherited Anton typography.
405x720 raster within 560x720 canvas, no 1080p output.
"""
import argparse,subprocess,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from src.ep16 import evaluate_frame,N_FRAMES
def main():
    p=argparse.ArgumentParser();p.add_argument('--frames');p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=N_FRAMES);p.add_argument('--out',type=Path,required=True);p.add_argument('--save-scene',action='store_true');a=p.parse_args()
    ns=[int(x) for x in a.frames.split(',')] if a.frames else list(range(a.start,a.end));assert ns and all(0<=n<N_FRAMES for n in ns)
    a.out.mkdir(parents=True,exist_ok=True);plates=a.out/'plates';plates.mkdir(exist_ok=True)
    cmd=['blender','-b','-t','4','--python-exit-code','1','--python','tools/ep16_blender.py','--','--frames',','.join(map(str,ns)),'--out',str(plates),'--samples','2']
    if a.save_scene:cmd+=['--save-scene']
    subprocess.run(cmd,check=True)
    receipt=json.loads((plates/'atlas.json').read_text());assert receipt['engine']=='CYCLES' and receipt['width']==405 and receipt['height']==720
    assert [r['frame'] for r in receipt['frames']]==ns
    font=Path(json.loads(Path('assets_manifest.json').read_text())['font']['path'])
    fonts={k:ImageFont.truetype(str(font),k) for k in [10,12,15,22,30,39]}
    def text(d,msg,y,size,color=(232,232,230)):
        d.text((202,y),msg,fill=color,font=fonts[size],anchor='mt')
    def title(d,t):
        text(d,'W I L L F O R G E',28,12,(166,174,183))
        text(d,'THE WEIGHT',55,39)
        text(d,'ONE MORE STEP',111,15,(188,193,200))
        events=[(0,4,'THE ROAD AHEAD',22),(4,12,'IT WILL NOT MOVE ITSELF.',22),(12,19.5,'EVERY STEP COSTS.',22),(19.5,24,'BACK TO THE BOTTOM?',22),(24,28,'NOT THE END.',30),(28,36,'ONE MORE STEP.',30),(36,46,'KEEP GOING.',30),(46,50,'YOU CARRIED THE WEIGHT.',22)]
        for start,end,msg,size in events:
            if start<=t<end:
                text(d,msg,178,size,(221,214,199) if t>=46 else (226,228,231))
                break
    atlas=None;name=None;records=[]
    for r in receipt['frames']:
        if name!=r['atlas']:
            if atlas:atlas.close()
            name=r['atlas'];atlas=Image.open(plates/name).convert('RGB')
        n=r['frame'];im=atlas.crop(tuple(r['box']));assert im.size==(405,720)
        f=evaluate_frame(n);d=ImageDraw.Draw(im);title(d,f['time'])
        # Discreet progress cue is distance to summit, not a workout counter.
        x0,x1,y=85,320,675;d.rounded_rectangle((x0,y,x1,y+4),radius=2,fill=(67,69,75))
        end=round(x0+(x1-x0)*f['anchor']/2010)
        if end>x0:d.rounded_rectangle((x0,y,end,y+4),radius=2,fill=(208,175,119))
        text(d,'SUMMIT',687,10,(165,170,178))
        canvas=Image.new('RGB',(560,720));canvas.paste(im,(77,0))
        path=a.out/f'{n:06d}.png';canvas.save(path,compress_level=2)
        records.append({'frame':n,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    if atlas:atlas.close()
    del receipt['frames'];(a.out/'receipt.json').write_text(json.dumps(receipt,indent=2))
    (a.out/'manifest.json').write_text(json.dumps({'frames':records,'width':560,'height':720,'fps':60},indent=2))
    if a.save_scene:
        import shutil
        shutil.copy2(plates/'EP16_BLENDER_ATLAS.blend',a.out/'EP16_BLENDER_ATLAS.blend')
    import shutil
    shutil.rmtree(plates)
if __name__=='__main__':main()
