"""Production composite: actual Blender actor and rope render + unchanged approved
native Skia backdrop/UI/weather. No reference-video image pixels used."""
import argparse,hashlib,json,sys,subprocess,time,shutil
from pathlib import Path
from PIL import Image,ImageFilter
import numpy as np
import skia
import render as original
from render import paint,line_path,rgba,smooth,clamp
from render_ep02_park import ParkPreviewRenderer
from src import ep03
from rooftop_ep03 import rooftop
SCENE_SCALE=1.055
SCENE_GROUND=1508.
def scene_xy(x,y):return (540+(x-540)*SCENE_SCALE,SCENE_GROUND+(y-1570)*SCENE_SCALE)
class Episode03(ParkPreviewRenderer):
    def background(self,winter):return rooftop(self,winter)
    def asset(self,c,name,rect_,tint=None,alpha=1.,src=None,**kw):
        if getattr(self,"_park_background_active",False) and name=="bar":return
        return super().asset(c,name,rect_,tint=tint,alpha=alpha,src=src,**kw)
    def winter_surface(self,c,t):
        q=smooth(38.,40.,t);top=round(72+104*q)
        p=skia.Paint(AntiAlias=True)
        p.setShader(skia.GradientShader.MakeLinear([(0,1570),(0,1620)],[rgba((top,top+1,top+3)),rgba((round(26+14*q),)*3),rgba((10,10,10))],[0,.6,1]))
        c.drawRect(skia.Rect.MakeLTRB(0,1570,1080,1620),p)
    def rain_surface(self,c,t,actors):
        # Wet rubber court: soft lamp reflection and sparse impact rings.
        c.save();c.clipRect(skia.Rect.MakeLTRB(0,1567,1080,1780))
        p=skia.Paint(AntiAlias=True)
        p.setShader(skia.GradientShader.MakeLinear([(0,1567),(0,1780)],[rgba((31,41,52),.72),rgba((11,16,23),.12)]))
        c.drawRect(skia.Rect.MakeLTRB(0,1567,1080,1780),p)
        for x in (108,972):
            self.radial(c,x,1585,148,(155,116,66),.19)
            for k in range(8):
                y=1580+k*13;w=12+k*3
                c.drawLine(x-w,y,x+w,y,paint((147,113,72),.12*(1-k/10),1.3,blur=1.2))
        for a in actors:
            age=a.get("impact_age",100.)
            if age<.23:
                x=a["points"]["pelvis"][0];q=age/.23
                for side in (-1,1):
                    xx=x+side*(18+q*22);yy=1573+2*q
                    c.drawOval(skia.Rect.MakeLTRB(xx-7-15*q,yy-2-3*q,xx+7+15*q,yy+2+3*q),paint((155,178,195),.34*(1-q),1.1))
        c.restore()
    def headers(self,c,f):
        original.Renderer.headers(self,c,f)
        self.text(c,"WILLFORGE",540,111,25,tracking=8,target_width=258,color=(184,187,192),glow=0)
        lab={1:"SINGLE UNDER",30:"CROSSOVER TRIPLE",100:"QUAD FOOT SWITCH",365:"QUADRUPLE UNDER"}[f["day"]]
        if f["day"]==365 and f["time"]>=39.44:lab="CROSSOVER QUAD BURST"
        self.text(c,lab,900,527,26,tracking=3,max_width=303,color=(212,75,85),glow=4)
    def captions(self,c,f):
        t=f["time"]
        for start,end,who,label in ep03.CONFIG["captions"]:
            if not start<=t<end:continue
            alpha=min(smooth(start,start+.10,t),1-smooth(end-.12,end,t))
            if end>=original.N_FRAMES/60-1e-5:alpha=smooth(start,start+.12,t)
            if who=="global":
                self.text(c,label,540,635,44 if t<3 else 64,tracking=4,max_width=860,red_words=["YOU?"],alpha=alpha,glow=7,reveal=clamp((t-start)/.22))
            else:
                actor=next(a for a in f["actors"] if a["name"]==who)
                hx,hy=scene_xy(*actor["points"]["head"])
                cx=clamp(hx,174,906)
                anchor_y=scene_xy(0,1120 if f["day"]==365 else 1170)[1]-72
                self.text(c,label,cx,anchor_y,34,tracking=3,max_width=330,red_words=["TOMORROW.","STOP.","LIMITS.","GIVEN."],alpha=alpha,glow=7,reveal=clamp((t-start)/.18))
    def draw_frame(self,n,im,out):
        f=ep03.evaluate_frame(n);t=f["time"];surf=skia.Surface(1080,1920);c=surf.getCanvas();c.clear(skia.ColorBLACK)
        c.saveLayerAlpha(None,round(f["scene_alpha"]*255))
        c.save();c.translate(540,SCENE_GROUND);c.scale(SCENE_SCALE,SCENE_SCALE);c.translate(-540,-1570)
        c.drawImage(self.background(f["day"]==365),0,0)
        if f["day"]==100:self.rain_surface(c,t,f["actors"])
        if f["day"]==365:
            self.winter_surface(c,t)
            pulse=smooth(39.25,39.44,t)*(1-smooth(39.68,40.4,t))
            self.radial(c,900,1320,325,(89,52,42),.12*pulse)
        # Modest ground shadows and original-style soft glow under Blender
        # shapes. The visible white core and the continuous rope are Blender.
        for a in f["actors"]:
            x=a["points"]["pelvis"][0];h=a.get("jump_height",0.)
            spread=40+min(24,h*.16)
            c.drawOval(skia.Rect.MakeLTRB(x-spread,1568,x+spread,1576),paint((4,4,5),max(.09,.42*(1-h/245)),blur=3+h*.026))
            if a.get("ground_contact"):
                for side in ("l","r"):
                    fx,fy=a["points"]["ankle_"+side]
                    c.drawOval(skia.Rect.MakeLTRB(fx-16,1569,fx+16,1575),paint((6,6,7),.37,blur=2))
        for a in f["actors"]:
            strain=a.get("strain",0.)
            if strain>.01:
                for side in ("l","r"):
                    w=a["points"]["wrist_"+side];el=a["points"]["elbow_"+side]
                    pts=[w,(w[0]+.60*(el[0]-w[0]),w[1]+.60*(el[1]-w[1]))]
                    c.drawPath(line_path(pts),paint((151,18,34),.35*strain,24,8))
        pixels=np.asarray(im)
        mask=np.minimum(pixels[:,:,:3].min(axis=2),pixels[:,:,3])
        alpha=Image.fromarray(np.where(mask>190,pixels[:,:,3],0).astype(np.uint8))
        glow=Image.new("RGBA",im.size,(235,235,235,0))
        glow.putalpha(alpha.filter(ImageFilter.GaussianBlur(8)).point(lambda x:round(x*.13)))
        gl=skia.Image.fromarray(np.asarray(glow),colorType=skia.ColorType.kRGBA_8888_ColorType,alphaType=skia.AlphaType.kUnpremul_AlphaType)
        fg=skia.Image.fromarray(np.asarray(im),colorType=skia.ColorType.kRGBA_8888_ColorType,alphaType=skia.AlphaType.kUnpremul_AlphaType)
        c.drawImage(gl,0,920);c.drawImage(fg,0,920)
        for a in f["actors"]:
            ph=a.get("phone",{})
            if ph.get("visible"):
                c.save();c.translate(*ph["center"]);c.rotate(ph["angle"]);w,h=ph["size"]
                self.asset(c,"phone",(-w/2,-h/2,w/2,h/2));c.restore()
        c.restore() # end scene transform; original screen-space UI remains fixed
        self.headers(c,f);self.captions(c,f);self.weather(c,f)
        for x,y,sx,sy in [(40,40,1,1),(1040,40,-1,1),(40,1880,1,-1),(1040,1880,-1,-1)]:
            c.drawPath(line_path([(x,y+28*sy),(x,y),(x+28*sx,y)]),paint((48,48,48),.85,1))
        c.restore();self.cards(c,f)
        surf.makeImageSnapshot().save(str(out/f"{n:06d}.png"),skia.kPNG)
def main():
    p=argparse.ArgumentParser();p.add_argument("--frames");p.add_argument("--start",type=int,default=0);p.add_argument("--end",type=int,default=ep03.N_FRAMES);p.add_argument("--step",type=int,default=1);p.add_argument("--output",type=Path,required=True);p.add_argument("--save-scene",action="store_true");p.add_argument("--samples",type=int,default=4);a=p.parse_args()
    ns=[int(x) for x in a.frames.split(",")] if a.frames else list(range(a.start,a.end,a.step))
    assert ns and all(0<=n<ep03.N_FRAMES for n in ns)
    a.output.mkdir(parents=True,exist_ok=True);temp=a.output/"blender_layers";temp.mkdir(exist_ok=True)
    cmd=["blender","-b","-t","4","--python-exit-code","1","--python","tools/ep03_blender.py","--","--frames",",".join(map(str,ns)),"--out",str(temp),"--samples",str(a.samples)]
    if a.save_scene:cmd+=["--save-scene"]
    subprocess.run(cmd,check=True)
    receipt=json.loads((temp/"atlas.json").read_text());assert [r["frame"] for r in receipt["frames"]]==ns
    renderer=Episode03(1,1);current=None;atlas=None;records=[]
    for r in receipt["frames"]:
        if current!=r["atlas"]:
            if atlas is not None:atlas.close()
            current=r["atlas"];atlas=Image.open(temp/current).convert("RGBA")
        n=r["frame"];im=atlas.crop(r["box"]);assert im.size==(1080,720)
        # Actual Blender alpha must contain a substantial nonzero silhouette.
        assert im.getchannel("A").getbbox(),("empty Blender tile",n)
        renderer.draw_frame(n,im,a.output)
        path=a.output/f"{n:06d}.png"
        records.append({"frame":n,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"bytes":path.stat().st_size})
    if atlas:atlas.close()
    if a.save_scene:shutil.copy2(temp/"EP03_BLENDER_ATLAS.blend",a.output/"EP03_BLENDER_ATLAS.blend")
    del receipt["frames"]
    (a.output/"blender_receipt.json").write_text(json.dumps(receipt,indent=2))
    (a.output/"render_manifest.json").write_text(json.dumps({"fps":60,"width":1080,"height":1920,"frames":records,"engine":"Blender Cycles planar actors + native 2D rooftop compositor"},indent=2))
    shutil.rmtree(temp)
    print("EP03_COMPOSITE_COMPLETE",len(ns),flush=True)
if __name__=="__main__":main()
