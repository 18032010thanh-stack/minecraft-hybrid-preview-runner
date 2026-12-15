"""EP17 native 405x720 Blender raster in 560x720 review. No final authorization."""
import argparse,subprocess,json,hashlib,shutil
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from src.ep17 import evaluate_frame,N_FRAMES,CUTS
def main():
    p=argparse.ArgumentParser();p.add_argument('--frames');p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=N_FRAMES);p.add_argument('--out',type=Path,required=True);p.add_argument('--save-scene',action='store_true');a=p.parse_args()
    ns=[int(x) for x in a.frames.split(',')] if a.frames else list(range(a.start,a.end));assert ns and all(0<=n<N_FRAMES for n in ns)
    a.out.mkdir(parents=True,exist_ok=True);plates=a.out/'plates';plates.mkdir(exist_ok=True)
    cmd=['blender','-b','-t','4','--python-exit-code','1','--python','tools/ep17_blender.py','--','--frames',','.join(map(str,ns)),'--out',str(plates),'--samples','4']
    if a.save_scene:cmd+=['--save-scene']
    subprocess.run(cmd,check=True)
    receipt=json.loads((plates/'atlas.json').read_text());assert receipt['engine']=='CYCLES' and receipt['width']==405 and receipt['height']==720
    assert [r['frame'] for r in receipt['frames']]==ns
    font=Path(json.loads(Path('assets_manifest.json').read_text())['font']['path'])
    fonts={k:ImageFont.truetype(str(font),k) for k in [10,12,15,18,24,28,32,38,42]}
    headings=['THE LAST LIGHT','CROSS THE HARBOR','CLIMB','NO WAY BACK','THE FINAL CROSSING','RESTORE THE POWER','LET THERE BE LIGHT']
    subs=['THE CITY WENT DARK.','KEEP MOVING.','ONE RUNG AT A TIME.','HOLD ON.','ONE LAST RUN.','THE LIGHT IS IN YOUR HANDS.','YOU BROUGHT IT BACK.']
    labels=['FIND THE CORE','HARBOR','TOWER','BROKEN BRIDGE','ROOFTOPS','BEACON STATION','POWER RESTORED']
    def text(d,msg,y,size,col,stroke=1):
        d.text((202,y),msg,fill=col,font=fonts[size],anchor='mt',stroke_width=stroke,stroke_fill=(9,21,34))
    atlas=None;name=None;records=[]
    for r in receipt['frames']:
        if name!=r['atlas']:
            if atlas:atlas.close()
            name=r['atlas'];atlas=Image.open(plates/name).convert('RGB')
        n=r['frame'];im=atlas.crop(tuple(r['box']));assert im.size==(405,720)
        f=evaluate_frame(n);d=ImageDraw.Draw(im);sc=f['scene'];s=f['local']
        d.text((18,18),'WILLFORGE',font=fonts[12],fill=(223,231,235),stroke_width=1,stroke_fill=(12,20,31))
        if sc in (0,6) or s<3.4:
            text(d,headings[sc],68,38 if sc in (0,6) else 28,(255,225,155) if sc==6 else (246,247,240),2)
            text(d,subs[sc],122,15,(244,203,127) if sc in (0,6) else (187,217,224))
        elif sc==5 and s>=11.2:text(d,'POWER ONLINE',76,32,(255,218,123),2)
        # Discrete milestones; not invented repetitions.
        for i in range(7):
            x=47+i*45;d.rounded_rectangle((x,674,x+37,678),radius=2,fill=(255,194,93) if i<=sc else (68,86,99))
        text(d,labels[sc],689,10,(255,223,152) if sc==6 else (206,221,228))
        canvas=Image.new('RGB',(560,720));canvas.paste(im,(77,0))
        path=a.out/f'{n:06d}.png';canvas.save(path,compress_level=2)
        records.append({'frame':n,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    if atlas:atlas.close()
    del receipt['frames'];(a.out/'receipt.json').write_text(json.dumps(receipt,indent=2))
    (a.out/'manifest.json').write_text(json.dumps({'frames':records,'width':560,'height':720,'fps':60},indent=2))
    if a.save_scene:shutil.copy2(plates/'EP17_BLENDER_ATLAS.blend',a.out/'EP17_BLENDER_ATLAS.blend')
    shutil.rmtree(plates)
if __name__=='__main__':main()
