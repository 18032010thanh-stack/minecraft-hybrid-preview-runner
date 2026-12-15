"""Preview-only rendering: 405x720 portrait image inside 560x720 black canvas.
The Blender atlas is rasterized at 37.5% pixel dimensions, never 1080p per frame.
Reuse the established renderer in virtual coordinates without changing the final branch.
"""
import argparse, os, subprocess, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def replace(s,a,b):
    if s.count(a)!=1:raise RuntimeError(f'Expected one match: {a[:100]}')
    return s.replace(a,b)

def source(episode):
    r=(ROOT/'render_ep04.py').read_text();b=(ROOT/'tools/ep04_blender.py').read_text()
    if episode=='05':
        for a,z in [('from src import ep04','from src import ep05 as ep04'),('from src.ep04_geometry import TOP,H','from src.ep05_geometry import TOP,H'),('SHIFT=-120','SHIFT=-220')]:r=replace(r,a,z)
        b=replace(b,'from src import ep04','from src import ep05 as ep04');b=replace(b,'from src.ep04_geometry import shapes,TOP,H,W','from src.ep05_geometry import shapes,TOP,H,W')
        i=r.index('        t=f[\'time\'];events=');j=r.index('\n        for start,end,x,label',i)
        r=r[:i]+"        t=f['time'];events=[(.65,2.8,540,'SAME START.'),(5.1,7.4,180,'NOT TODAY.'),(16.2,18.8,180,'MOTIVATION LEFT.'),(20.2,22.8,540,'SHOW UP AGAIN.'),(26.1,28.6,900,'NO EXCUSES.'),(36.8,39.7,900,'FIND YOUR LIMIT.'),(46.,50.,540,'WHICH ONE ARE YOU?')]"+r[j:]
        i=r.index('        # Speed/impact accent');j=r.index('        arr=np.asarray(im);alpha=',i)
        r=r[:i]+'''        if n>0:
            prev=ep04.evaluate_frame(n-1)
            old={a['name']:a for a in prev['actors']} if prev['day']==f['day'] else {}
            for a in f['actors']:
                if a['name'] not in old or not a['strike_side']:continue
                p=a['points'];q=old[a['name']]['points'];key='wrist_'+a['strike_side'];x,y=p[key];xx,yy=q[key]
                speed=math.hypot(x-xx,y-yy)
                if speed>7 and a['power']>old[a['name']]['power'] and a['name']!='motivation':
                    amount=min(.48,(speed-7)/65)
                    c.drawLine(x,y,xx+(xx-x)*.85,yy+(yy-y)*.85,paint((238,235,240),amount,20,blur=3))
'''+r[j:]
    for a,z in [
      ('s=skia.Surface(1080,1920);c=s.getCanvas();c.clear(rgba((6,6,7)))','s=skia.Surface(405,720);c=s.getCanvas();c.clear(rgba((6,6,7)));c.scale(.375,.375)'),
      ('surf=skia.Surface(1080,1920);c=surf.getCanvas();c.clear(skia.ColorBLACK)','surf=skia.Surface(560,720);c=surf.getCanvas();c.clear(skia.ColorBLACK);c.translate(77,0);c.scale(.375,.375);c.clipRect(skia.Rect.MakeLTRB(0,0,1080,1920))'),
      ("c.drawImage(self.background(f['day']==365),0,0)","c.drawImageRect(self.background(f['day']==365),skia.Rect.MakeWH(1080,1920))"),
      ('GaussianBlur(8)','GaussianBlur(3)'),
      ('c.drawImage(skia.Image.fromarray(np.asarray(layer),colorType=skia.ColorType.kRGBA_8888_ColorType,alphaType=skia.AlphaType.kUnpremul_AlphaType),0,TOP)','c.drawImageRect(skia.Image.fromarray(np.asarray(layer),colorType=skia.ColorType.kRGBA_8888_ColorType,alphaType=skia.AlphaType.kUnpremul_AlphaType),skia.Rect.MakeXYWH(0,TOP,1080,H))'),
      ("'tools/ep04_blender.py'","'tools/preview560_blender_runtime.py'"),
      ('im.size==(1080,H)','im.size==(405,180)'),
      ("'width':1080,'height':1920","'width':560,'height':720")]:r=replace(r,a,z)
    b=replace(b,'s.render.resolution_x=tw;s.render.resolution_y=th','s.render.resolution_x=round(tw*.375);s.render.resolution_y=round(th*.375)')
    b=replace(b,'[i%cols*W,i//cols*H,(i%cols+1)*W,(i//cols+1)*H]','[i%cols*405,i//cols*180,(i%cols+1)*405,(i//cols+1)*180]')
    b=replace(b,'"width":W,"height":H','"width":405,"height":180')
    compile(r,'render_preview560_runtime.py','exec');compile(b,'preview560_blender_runtime.py','exec')
    assert 'skia.Surface(1080,1920)' not in r and 'resolution_x=tw;' not in b
    return r,b

def main():
    p=argparse.ArgumentParser();p.add_argument('--episode',choices=['04','05'],required=True);p.add_argument('--start',type=int,required=True);p.add_argument('--end',type=int,required=True);p.add_argument('--output',required=True);p.add_argument('--check',action='store_true');a=p.parse_args()
    r,b=source(a.episode)
    if a.check:return
    assert 0<=a.start<a.end<=3000
    rp=ROOT/'render_preview560_runtime.py';bp=ROOT/'tools/preview560_blender_runtime.py'
    rp.write_text(r);bp.write_text(b)
    try:
        subprocess.run([sys.executable,str(rp),'--start',str(a.start),'--end',str(a.end),'--output',a.output,'--samples','2'],cwd=ROOT,check=True)
    finally:
        rp.unlink(missing_ok=True);bp.unlink(missing_ok=True)
if __name__=='__main__':main()
