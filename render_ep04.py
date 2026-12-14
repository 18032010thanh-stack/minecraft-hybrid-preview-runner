"""Actual Blender actors + retained licensed Skia 2.5D environment/UI.
New ground-level city park; no roof, no pull-up bar, no generated AI images.
"""
import argparse,hashlib,json,subprocess,shutil,math
from pathlib import Path
from PIL import Image,ImageFilter
import numpy as np,skia
import render as original
from render import paint,rgba,line_path,smooth,clamp
from render_ep02_park import park_details,lamp,railing,tree,rect,line,oval
from rooftop_ep03_r07 import architecture,court,gradient
from src import ep04
from src.ep04_geometry import TOP,H
SHIFT=-120
class Episode04(original.Renderer):
    def background(self,winter):
        if winter in self.backgrounds:return self.backgrounds[winter]
        s=skia.Surface(1080,1920);c=s.getCanvas();c.clear(rgba((6,6,7)))
        self.radial(c,540,1180,800,(30,40,53),.55)
        # City park, a view through trees rather than a bare roof. Reuse the
        # proven facade generator at a different scale and depth arrangement.
        c.save();c.translate(540,1430);c.scale(.85,.85);c.translate(-540,-1520);architecture(c,winter);c.restore()
        p=skia.Paint(AntiAlias=True);p.setShader(skia.GradientShader.MakeLinear([(0,560),(0,1060)],[rgba((6,6,7)),rgba((6,6,7),.87),rgba((6,6,7),0)],[0,.3,1]));c.drawRect(skia.Rect.MakeLTRB(0,0,1080,1060),p)
        # New mature trees and planted garden edge on the ground-level set.
        for x,b,h,w in [(-35,1432,405,230),(350,1435,315,185),(680,1435,360,218),(1100,1432,425,242)]:
            tree(c,x,b,h,w,winter,(18,24,27))
        rect(c,0,1400,1080,172,(19,22,25));park_details(c,winter)
        # Existing EP02 warm lanterns, at different locations and rail layout.
        for x in (110,965):
            self.radial(c,x,1160,360,(136,89,37),.34);self.radial(c,x,1060,75,(196,144,67),.27);lamp(c,x,winter)
        railing(c,winter);court(c,self,winter)
        # Stone pathway, no rooftop parapet. Floor is at world 1570.
        for x in (360,720):line(c,[(x,1586),(540+(x-540)*1.7,1900)],(67,69,72),1,.4)
        for x in (110,965):self.radial(c,x,1584,170,(136,101,55),.18)
        if winter:gradient(c,(0,1570,1080,105),[(84,89,99),(42,48,57),(27,30,35)],[0,.27,1])
        p=skia.Paint(AntiAlias=True);p.setShader(skia.GradientShader.MakeLinear([(0,1740),(0,1919)],[rgba((0,0,0),0),rgba((0,0,0),1)]));c.drawRect(skia.Rect.MakeLTRB(0,1740,1080,1920),p)
        im=s.makeImageSnapshot();self.backgrounds[winter]=im;return im
    def headers(self,c,f):
        super().headers(c,f);self.text(c,'WILLFORGE',540,111,25,tracking=8,target_width=258,color=(184,187,192),glow=0)
        for i,label in enumerate(ep04.SKILLS[f['day']]):self.text(c,label,(180,540,900)[i],527,24,tracking=2.7,max_width=310,color=(193,70,82) if i==2 else (154,158,164),glow=3)
    def captions(self,c,f):
        t=f['time'];events=[(0.65,2.7,540,'SAME CHALLENGE.'),(5.5,8.2,180,'I CAN DO IT LATER.'),(12.6,15.3,180,'MOTIVATION LEFT.'),(17,19.3,540,'KEEP SHOWING UP.'),(23.4,26.8,900,'NO EXCUSES.'),(30.1,33.8,900,'BEYOND THE LIMIT.'),(46.5,50.0,540,'WHICH ONE ARE YOU?')]
        for start,end,x,label in events:
            if start<=t<end:
                a=min(smooth(start,start+.18,t),1-smooth(end-.18,end,t) if end<50 else 1)
                self.text(c,label,x,680 if x==540 else 850,50 if x==540 else 34,tracking=3,max_width=820 if x==540 else 338,red_words=['YOU?','LIMIT.','EXCUSES.'],alpha=a,glow=6)
    def draw_frame(self,n,im,out):
        f=ep04.evaluate_frame(n);t=f['time'];surf=skia.Surface(1080,1920);c=surf.getCanvas();c.clear(skia.ColorBLACK)
        c.saveLayerAlpha(None,round(f['scene_alpha']*255));c.save();c.translate(0,SHIFT)
        c.drawImage(self.background(f['day']==365),0,0)
        if f['day']==100:
            c.save();c.clipRect(skia.Rect.MakeLTRB(0,1566,1080,1770))
            for x in (110,965):self.radial(c,x,1590,160,(139,106,64),.21)
            for k in range(65):
                x=(k*.618%1)*1080;y=1577+(k*.414%1)*115;q=(t*1.8+k*.73)%1
                if q<.35:c.drawOval(skia.Rect.MakeLTRB(x-4-q*9,y-1-q*2,x+4+q*9,y+1+q*2),paint((146,171,191),.21*(1-q/.35),1))
            c.restore()
        for a in f['actors']:
            p=a['points'];xs=[p[k][0] for k in ('head','pelvis','ankle_l','wrist_r')];cx=sum(xs)/4;h=max(20,(max(xs)-min(xs))*.45)
            c.drawOval(skia.Rect.MakeLTRB(cx-h,1564,cx+h,1578),paint((4,5,7),.39,blur=5))
            for k in a['contacts']:
                x,y=p[k];c.drawOval(skia.Rect.MakeLTRB(x-14,1568,x+14,1576),paint((6,7,9),.42,blur=2))
        # Speed/impact accent is driven by actual pose displacement. Draw only
        # short translucent motion streaks behind the true Blender silhouette.
        if n>0:
            prev=ep04.evaluate_frame(n-1)
            old={a['name']:a for a in prev['actors']} if prev['day']==f['day'] else {}
            for a in f['actors']:
                if a['name']=='motivation' or a['name'] not in old:continue
                p=a['points'];q=old[a['name']]['points'];power=math.hypot(p['chest'][0]-q['chest'][0],p['chest'][1]-q['chest'][1])
                if power>5 and p['chest'][1]<q['chest'][1]:
                    amount=min(.32,(power-5)/75)
                    for key in ('head','chest','pelvis'):
                        x,y=p[key];xx,yy=q[key];c.drawLine(x,y,xx+(xx-x)*.8,yy+(yy-y)*.8,paint((228,226,230),amount,9,blur=3))
                for key in ('wrist_r','ankle_r'):
                    if key in a['contacts'] and key not in old[a['name']]['contacts']:
                        x,y=p[key];c.drawOval(skia.Rect.MakeLTRB(x-25,1566,x+25,1575),skia.Paint(Color=rgba((193,185,170),.32),AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=2))
        arr=np.asarray(im);alpha=Image.fromarray(np.where(arr[:,:,:3].min(axis=2)>175,arr[:,:,3],0).astype(np.uint8));glow=Image.new('RGBA',im.size,(235,235,235,0));glow.putalpha(alpha.filter(ImageFilter.GaussianBlur(8)).point(lambda x:round(x*.12)))
        for layer in (glow,im):c.drawImage(skia.Image.fromarray(np.asarray(layer),colorType=skia.ColorType.kRGBA_8888_ColorType,alphaType=skia.AlphaType.kUnpremul_AlphaType),0,TOP)
        for a in f['actors']:
            ph=a['phone']
            if ph['visible']:
                c.save();c.translate(*ph['center']);c.rotate(ph['angle']);w,h=ph['size'];self.asset(c,'phone',(-w/2,-h/2,w/2,h/2));c.restore()
        c.restore();self.headers(c,f);self.captions(c,f);self.weather(c,f);c.restore();self.cards(c,f)
        surf.makeImageSnapshot().save(str(out/f'{n:06d}.png'),skia.kPNG)

def main():
    p=argparse.ArgumentParser();p.add_argument('--frames');p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=ep04.N_FRAMES);p.add_argument('--output',type=Path,required=True);p.add_argument('--save-scene',action='store_true');p.add_argument('--samples',type=int,default=4);a=p.parse_args()
    ns=[int(x) for x in a.frames.split(',')] if a.frames else list(range(a.start,a.end));assert ns and all(0<=n<ep04.N_FRAMES for n in ns)
    a.output.mkdir(parents=True,exist_ok=True);temp=a.output/'blender_layers';temp.mkdir(exist_ok=True)
    cmd=['blender','-b','-t','4','--python-exit-code','1','--python','tools/ep04_blender.py','--','--frames',','.join(map(str,ns)),'--out',str(temp),'--samples',str(a.samples)]
    if a.save_scene:cmd+=['--save-scene']
    subprocess.run(cmd,check=True);receipt=json.loads((temp/'atlas.json').read_text());assert [r['frame'] for r in receipt['frames']]==ns
    renderer=Episode04(1,1);current=None;atlas=None;records=[]
    for r in receipt['frames']:
        if current!=r['atlas']:
            if atlas:atlas.close()
            current=r['atlas'];atlas=Image.open(temp/current).convert('RGBA')
        n=r['frame'];im=atlas.crop(r['box']);assert im.size==(1080,H) and im.getchannel('A').getbbox()
        renderer.draw_frame(n,im,a.output);path=a.output/f'{n:06d}.png';records.append({'frame':n,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size})
    if atlas:atlas.close()
    if a.save_scene:shutil.copy2(temp/'EP04_BLENDER_ATLAS.blend',a.output/'EP04_BLENDER_ATLAS.blend')
    del receipt['frames'];(a.output/'blender_receipt.json').write_text(json.dumps(receipt,indent=2));(a.output/'render_manifest.json').write_text(json.dumps({'fps':60,'width':1080,'height':1920,'frames':records,'engine':'Blender Cycles planar actors + EP02-style city park compositor'},indent=2));shutil.rmtree(temp)
if __name__=='__main__':main()
