"""Approved EP16 R08 native 1080x1920 production. Only raster scale and typography scale differ from the reviewed preview."""
import argparse,subprocess,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from src.ep16 import evaluate_frame,N_FRAMES,SUMMIT
from src.ep16_ep01_fx import apply as ep01_fx
def main():
    p=argparse.ArgumentParser();p.add_argument('--frames');p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=N_FRAMES);p.add_argument('--out',type=Path,required=True);p.add_argument('--save-scene',action='store_true');a=p.parse_args()
    ns=[int(x) for x in a.frames.split(',')] if a.frames else list(range(a.start,a.end));assert ns and all(0<=n<N_FRAMES for n in ns)
    a.out.mkdir(parents=True,exist_ok=True);plates=a.out/'plates';plates.mkdir(exist_ok=True)
    cmd=['blender','-b','-t','4','--python-exit-code','1','--python','tools/ep16_blender_final.py','--','--frames',','.join(map(str,ns)),'--out',str(plates),'--samples','4']
    if a.save_scene:cmd+=['--save-scene']
    subprocess.run(cmd,check=True)
    receipt=json.loads((plates/'atlas.json').read_text());assert receipt['engine']=='CYCLES' and receipt['width']==1080 and receipt['height']==1920
    assert [r['frame'] for r in receipt['frames']]==ns
    font=Path(json.loads(Path('assets_manifest.json').read_text())['font']['path'])
    scale=8/3
    def px(x):return round(x*scale)
    fonts={k:ImageFont.truetype(str(font),px(k)) for k in [10,11,12,15,18,22,26,30,35,39,46]}
    def text(d,msg,y,size,color=(244,244,238),stroke=1):
        d.text((px(202),px(y)),msg,fill=color,font=fonts[size],anchor='mt',stroke_width=px(stroke),stroke_fill=(12,20,31))
    def title(d,t):
        d.text((px(18),px(18)),'WILLFORGE',font=fonts[12],fill=(223,231,235),stroke_width=px(1),stroke_fill=(12,20,31))
        if t<3.8:
            text(d,'THE WEIGHT',65,46,(255,247,224),2)
            text(d,'ROLL THE STONE. WIN THE CUP.',126,18,(255,222,160),1)
            text(d,'SUMMIT CHALLENGE',247,15,(255,230,169),1)
        elif t>=47.5:
            text(d,'VICTORY',65,46,(255,224,139),2)
            text(d,'THE STORM IS OVER.',125,18,(255,243,207),1)
        elif t>=46.:
            text(d,'REWARD UNLOCKED',69,30,(255,237,193),2)
            text(d,'THE STONE REACHED THE SUMMIT.',125,15,(248,229,191),1)
        elif t>=43.5:
            text(d,'THE FINAL PUSH',78,35,(255,224,139),2)
        else:
            events=[(3.8,8,'THROUGH THE FOG.',30),(8,16.7,'AGAINST THE STORM.',30),(16.7,19.5,'THE WIND GETS STRONGER.',26),(19.5,23,'BACKWARDS.',39),(23,26.3,'NOT THE END.',35),(26.3,31,'ONE MORE STEP.',35),(31,38,'THROUGH THE FIRE.',30),(38,46,'KEEP GOING.',39)]
            for a,b,msg,size in events:
                if a<=t<b:
                    text(d,msg,78,size,(255,165,142) if 19.5<=t<23 else (255,245,219),2)
                    break
    atlas=None;name=None;records=[]
    for r in receipt['frames']:
        if name!=r['atlas']:
            if atlas:atlas.close()
            name=r['atlas'];atlas=Image.open(plates/name).convert('RGB')
        n=r['frame'];im=atlas.crop(tuple(r['box']));assert im.size==(1080,1920)
        f=evaluate_frame(n);im=ep01_fx(im,f);d=ImageDraw.Draw(im);title(d,f['time'])
        # Discreet progress cue is distance to summit, not a workout counter.
        x0,x1,y=map(px,(66,339,674));d.rounded_rectangle((x0,y,x1,y+px(4)),radius=px(2),fill=(67,69,75))
        end=round(x0+(x1-x0)*f['anchor']/SUMMIT)
        if end>x0:d.rounded_rectangle((x0,y,end,y+px(4)),radius=px(2),fill=(255,184,105))
        text(d,'CHALLENGE COMPLETE' if f['reward_held'] else 'THE SUMMIT',686,11,(255,221,137) if f['reward_held'] else (196,206,215))
        canvas=im
        path=a.out/f'{n:06d}.png';canvas.save(path,compress_level=2)
        records.append({'frame':n,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    if atlas:atlas.close()
    del receipt['frames'];(a.out/'receipt.json').write_text(json.dumps(receipt,indent=2))
    (a.out/'manifest.json').write_text(json.dumps({'frames':records,'width':1080,'height':1920,'fps':60},indent=2))
    if a.save_scene:
        import shutil
        shutil.copy2(plates/'EP16_BLENDER_ATLAS.blend',a.out/'EP16_BLENDER_ATLAS.blend')
    import shutil
    shutil.rmtree(plates)
if __name__=='__main__':main()
