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
    if episode=='06':
        for a,z in [('from src import ep04','from src import ep06 as ep04'),('from src.ep04_geometry import TOP,H','from src.ep06_geometry import TOP,H'),('SHIFT=-120','SHIFT=-205')]:r=replace(r,a,z)
        b=replace(b,'from src import ep04','from src import ep06 as ep04');b=replace(b,'from src.ep04_geometry import shapes,TOP,H,W','from src.ep06_geometry import shapes,TOP,H,W')
        i=r.index('        t=f[\'time\'];events=');j=r.index('\n        for start,end,x,label',i)
        r=r[:i]+"        t=f['time'];events=[(.65,2.8,540,'SAME START.'),(5.2,8.0,180,'I CAN DO IT LATER.'),(12.9,15.5,180,'MOTIVATION LEFT.'),(17.0,19.4,540,'SHOW UP AGAIN.'),(23.0,26.3,900,'NO EXCUSES.'),(30.2,33.4,900,'BEYOND THE LIMIT.'),(46.3,50.,540,'WHICH ONE ARE YOU?')]"+r[j:]
        i=r.index('        # Speed/impact accent');j=r.index('        arr=np.asarray(im);alpha=',i)
        r=r[:i]+'''        # Vertical speed is driven by the actual pelvis trajectory; short, dim
        # motion streaks and a contact ring appear only on actual acceleration/landing.
        if n>0:
            prev=ep04.evaluate_frame(n-1)
            old={a['name']:a for a in prev['actors']} if prev['day']==f['day'] else {}
            for a in f['actors']:
                if a['name']=='motivation' or a['name'] not in old:continue
                p=a['points'];q=old[a['name']]['points'];speed=q['pelvis'][1]-p['pelvis'][1]
                if speed>5:
                    amount=min(.30,(speed-5)/55)
                    for key in ('head','chest','pelvis'):
                        x,y=p[key];xx,yy=q[key];c.drawLine(x,y,xx+(xx-x)*.65,yy+(yy-y)*.65,paint((228,226,230),amount,11,blur=3))
                if a['contacts'] and not old[a['name']]['contacts']:
                    x=(p['ankle_l'][0]+p['ankle_r'][0])/2
                    c.drawOval(skia.Rect.MakeLTRB(x-35,1566,x+35,1578),skia.Paint(Color=rgba((193,185,170),.32),AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=2))
'''+r[j:]
        r=replace(r,'        # Stone pathway, no rooftop parapet. Floor is at world 1570.','''        # Three exercise stations, restrained flat matte markings on existing court.
        for x in (180,540,900):
            c.drawPath(line_path([(x-130,1567),(x+130,1567),(x+155,1620),(x-155,1620),(x-130,1567)]),paint((91,94,98),.28,2))
        # Stone pathway, no rooftop parapet. Floor is at world 1570.''')
    for a,z in [
      ('s=skia.Surface(1080,1920);c=s.getCanvas();c.clear(rgba((6,6,7)))','s=skia.Surface(405,720);c=s.getCanvas();c.clear(rgba((6,6,7)));c.scale(.375,.375)'),
      ('surf=skia.Surface(1080,1920);c=surf.getCanvas();c.clear(skia.ColorBLACK)','surf=skia.Surface(560,720);c=surf.getCanvas();c.clear(skia.ColorBLACK);c.translate(77,0);c.scale(.375,.375);c.clipRect(skia.Rect.MakeLTRB(0,0,1080,1920))'),
      ("c.drawImage(self.background(f['day']==365),0,0)","c.drawImageRect(self.background(f['day']==365),skia.Rect.MakeWH(1080,1920))"),
      ('GaussianBlur(8)','GaussianBlur(3)'),
      ('c.drawImage(skia.Image.fromarray(np.asarray(layer),colorType=skia.ColorType.kRGBA_8888_ColorType,alphaType=skia.AlphaType.kUnpremul_AlphaType),0,TOP)','c.drawImageRect(skia.Image.fromarray(np.asarray(layer),colorType=skia.ColorType.kRGBA_8888_ColorType,alphaType=skia.AlphaType.kUnpremul_AlphaType),skia.Rect.MakeXYWH(0,TOP,1080,H))'),
      ("'tools/ep04_blender.py'","'tools/ep06_preview_blender_runtime.py'"),
      ('im.size==(1080,H)','im.size==(405,180)'),
      ("'width':1080,'height':1920","'width':560,'height':720")]:r=replace(r,a,z)
    b=replace(b,'s.render.resolution_x=tw;s.render.resolution_y=th','s.render.resolution_x=round(tw*.375);s.render.resolution_y=round(th*.375)')
    b=replace(b,'[i%cols*W,i//cols*H,(i%cols+1)*W,(i//cols+1)*H]','[i%cols*405,i//cols*180,(i%cols+1)*405,(i//cols+1)*180]')
    b=replace(b,'"width":W,"height":H','"width":405,"height":180')
    compile(r,'render_ep06_preview_runtime.py','exec');compile(b,'ep06_preview_blender_runtime.py','exec')
    assert 'skia.Surface(1080,1920)' not in r and 'resolution_x=tw;' not in b
    return r,b

def main():
    p=argparse.ArgumentParser();p.add_argument('--episode',choices=['06'],required=True);p.add_argument('--start',type=int,required=True);p.add_argument('--end',type=int,required=True);p.add_argument('--output',required=True);p.add_argument('--check',action='store_true');a=p.parse_args()
    r,b=source(a.episode)
    if a.check:return
    assert 0<=a.start<a.end<=3000
    rp=ROOT/'render_ep06_preview_runtime.py';bp=ROOT/'tools/ep06_preview_blender_runtime.py'
    rp.write_text(r);bp.write_text(b)
    try:
        subprocess.run([sys.executable,str(rp),'--start',str(a.start),'--end',str(a.end),'--output',a.output,'--samples','2'],cwd=ROOT,check=True)
    finally:
        rp.unlink(missing_ok=True);bp.unlink(missing_ok=True)
if __name__=='__main__':main()
