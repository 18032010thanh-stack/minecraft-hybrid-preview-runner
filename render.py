#!/usr/bin/env python3
"""Deterministic 1080p60 raster renderer for the one-bar reference recreation.

Production images are emitted by the GitHub Actions workflow. No source video
frame, video texture, author project, or previous project code is embedded.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import time
from pathlib import Path

import skia

from src.motion import evaluate, FPS, N_FRAMES

ROOT = Path(__file__).resolve().parent
WIDTH, HEIGHT = 1080, 1920
WHITE = (242, 242, 242)
TEXT_WHITE = (214, 214, 214)
RED = (193, 47, 57)


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def smooth(a, b, t):
    u = clamp((t-a)/(b-a)) if a != b else float(t >= b)
    return u*u*(3-2*u)


def rgba(rgb, alpha=1.0):
    return skia.ColorSetARGB(round(clamp(alpha)*255), *[int(clamp(c, 0, 255)) for c in rgb])


def paint(rgb=WHITE, alpha=1.0, width=None, blur=0):
    p = skia.Paint(AntiAlias=True, Color=rgba(rgb, alpha))
    if width is not None:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(width)
        p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def line_path(points, close=False):
    path = skia.Path()
    if points:
        path.moveTo(*points[0])
        for pt in points[1:]:
            path.lineTo(*pt)
        if close:
            path.close()
    return path


def landscape_path(points, fill=False):
    """Smooth distant terrain from measured silhouette anchors, never a prop."""
    path=skia.Path()
    path.moveTo(*points[0])
    for i in range(1,len(points)-1):
        a,b=points[i],points[i+1]
        path.quadTo(a[0],a[1],(a[0]+b[0])/2,(a[1]+b[1])/2)
    path.lineTo(*points[-1])
    if fill:
        path.lineTo(1080,1580);path.lineTo(0,1580);path.close()
    return path


class Renderer:
    def __init__(self, scale=1.0, motion_samples=1):
        self.scale = scale
        self.motion_samples = motion_samples
        self.typeface = skia.Typeface.MakeFromFile(str(ROOT/'assets/Anton-Regular.ttf'))
        if self.typeface is None:
            raise RuntimeError('Font asset missing or unreadable')
        self.assets = {}
        self.backgrounds = {}
        self.asset_paths = self._asset_paths()
        for name, p in self.asset_paths.items():
            im = skia.Image.open(str(p))
            if im is None:
                raise RuntimeError(f'Cannot decode asset: {p}')
            self.assets[name] = im
        self.fonts = {}
        self.input_hash = self._input_hash()

    def _asset_paths(self):
        aliases = {
            'bar':['bar.png','pull_up_bar.png'],
            'fence':['fence.png','chainlink_fence.png'],
            'lamp':['lamp.png','street_lamp.png'],
            'phone':['phone.png','smartphone.png'],
            'shrub':['shrub.png','low_shrub.png'],
        }
        result = {}
        for name, names in aliases.items():
            for folder in [ROOT/'assets/prepared', ROOT/'assets']:
                for fn in names:
                    p=folder/fn
                    if p.exists():
                        result[name]=p
                        break
                if name in result:
                    break
            if name not in result:
                raise FileNotFoundError(f'Prepared asset required: {name}; no geometry fallback')
        return result

    def _input_hash(self):
        h=hashlib.sha256()
        files=[ROOT/'render.py', ROOT/'src/motion.py', ROOT/'assets/Anton-Regular.ttf']
        files += list(self.asset_paths.values())
        files += sorted((ROOT/'data').glob('*.json'))
        for p in sorted(files):
            h.update(str(p.relative_to(ROOT)).encode())
            h.update(p.read_bytes())
        return h.hexdigest()

    def font(self, capheight):
        if capheight not in self.fonts:
            f=skia.Font(self.typeface,100)
            bounds=skia.Rect()
            f.measureText('H',bounds=bounds)
            f.setSize(100*capheight/bounds.height())
            f.setEdging(skia.Font.Edging.kAntiAlias)
            f.setSubpixel(True)
            self.fonts[capheight]=f
        return self.fonts[capheight]

    def text(self, c, text, cx, top, height, tracking=0, color=TEXT_WHITE,
             red_words=(), target_width=None, max_width=None, alpha=1.0, glow=5,
             reveal=1.0,glow_color=None):
        """Pixel anchored text; colors are assigned before reveal, center stays fixed."""
        if not text or alpha <= 0:
            return
        f=self.font(height)
        bounds=skia.Rect()
        f.measureText('H',bounds=bounds)
        baseline=top-bounds.top()
        widths=[f.measureText(ch) for ch in text]
        total=sum(widths)+tracking*(len(text)-1)
        if total <= 0:
            return
        sx=target_width/total if target_width else 1.0
        if max_width and total*sx > max_width:
            sx=max_width/total
        colors=[color]*len(text)
        for word in red_words:
            start=text.find(word)
            if start >= 0:
                for n in range(start,start+len(word)):
                    colors[n]=RED
        visible=int(math.ceil(len(text)*clamp(reveal)))
        c.save()
        c.translate(cx,0)
        c.scale(sx,1)
        for soft in [True,False] if glow else [False]:
            x=-total/2
            for i,(ch,w) in enumerate(zip(text,widths)):
                if i < visible and ch != ' ':
                    p=paint(glow_color if soft and glow_color else colors[i],alpha*(.23 if soft else 1),blur=glow if soft else 0)
                    c.drawString(ch,x,baseline,f,p)
                x+=w+tracking
        c.restore()

    def asset(self,c,name,rect,tint=None,alpha=1.0,src=None):
        im=self.assets[name]
        p=skia.Paint(AntiAlias=True)
        p.setAlphaf(clamp(alpha))
        if tint:
            p.setColorFilter(skia.ColorFilters.Blend(rgba(tint),skia.BlendMode.kSrcIn))
        if src is None:
            src=skia.Rect.MakeWH(im.width(),im.height())
        c.drawImageRect(im,src,skia.Rect.MakeLTRB(*rect),
                        skia.SamplingOptions(skia.FilterMode.kLinear),p)

    def radial(self,c,cx,cy,radius,rgb,alpha):
        p=skia.Paint(AntiAlias=True)
        p.setShader(skia.GradientShader.MakeRadial((cx,cy),radius,
            [rgba(rgb,alpha),rgba(rgb,0)], [0,1]))
        c.drawCircle(cx,cy,radius,p)

    def background(self,winter):
        if winter in self.backgrounds:
            return self.backgrounds[winter]
        s=skia.Surface(WIDTH,HEIGHT)
        c=s.getCanvas();c.clear(rgba((6,6,6)))
        self.radial(c,540,1200,680,(24,26,31),.55)
        lower=[(0,1238),(45,1286),(100,1257),(150,1276),(196,1288),
               (241,1280),(284,1258),(328,1276),(371,1237),(412,1294),
               (459,1302),(497,1328),(544,1283),(578,1294),(617,1327),
               (665,1335),(705,1291),(748,1272),(789,1300),(832,1306),
               (868,1341),(911,1320),(950,1305),(993,1329),(1033,1301),(1080,1324)]
        c.drawPath(landscape_path(lower,True),paint((10,11,14)))
        if winter:
            upper=[(0,1175),(52,1175),(100,1149),(137,1183),(198,1184),
                   (246,1163),(288,1126),(333,1143),(375,1124),(420,1161),
                   (474,1134),(520,1155),(565,1192),(614,1158),(655,1135),
                   (696,1141),(735,1102),(755,1091),(779,1113),(809,1126),
                   (838,1123),(880,1163),(913,1147),(951,1152),(981,1148),
                   (1015,1129),(1050,1135),(1080,1158)]
            c.drawPath(landscape_path(upper),paint((47,47,47),.76,5))
            c.drawPath(landscape_path(lower),paint((39,39,42),.72,6))
        for x in [190,970]:
            self.radial(c,x,1130,400,(114,77,33),.25)
            cone=line_path([(x-9,1061),(x+10,1061),(x+89,1580),(x-90,1580)],True)
            p=paint((104,78,43),.17)
            c.drawPath(cone,p)
            self.asset(c,'lamp',(x-44,1045,x+12,1582),tint=(57,48,36))
            c.save();c.clipRect(skia.Rect.MakeLTRB(x-12,1055,x+17,1066))
            self.asset(c,'lamp',(x-44,1045,x+12,1582),tint=(239,215,158))
            c.restore()
            self.radial(c,x,1060,35,(223,180,94),.10)
        self.asset(c,'fence',(0,1377,1080,1572),tint=(37,39,41),alpha=.65)
        self.asset(c,'bar',(33,822,1047,1564),tint=(39,39,39))
        c.save();c.clipRect(skia.Rect.MakeLTRB(30,822,1050,834))
        self.asset(c,'bar',(33,822,1047,1564),tint=(79,79,79))
        c.restore()
        c.save();c.clipRect(skia.Rect.MakeLTRB(30,822,1050,824))
        self.asset(c,'bar',(33,822,1047,1564),tint=(116,116,116))
        c.restore()
        if winter:
            c.save();c.clipRect(skia.Rect.MakeLTRB(30,821,1050,824))
            self.asset(c,'bar',(33,822,1047,1564),tint=(151,151,151))
            c.restore()
            p=skia.Paint(AntiAlias=True)
            p.setShader(skia.GradientShader.MakeLinear([(0,1570),(0,1620)],
                [rgba((72,73,76)),rgba((26,26,26)),rgba((10,10,10))],[0,.6,1]))
            c.drawRect(skia.Rect.MakeLTRB(0,1570,1080,1620),p)
            c.drawLine(0,1372,1080,1372,paint((158,158,158),.70,3))
        else:
            c.drawLine(0,1572,1080,1572,paint((48,48,48),.65,1))
        im=s.makeImageSnapshot()
        self.backgrounds[winter]=im
        return im

    def actor(self,c,a,t,opacity=1.0):
        points=a['points'];lw=a.get('line_width',22);r=a.get('head_radius',35.5)
        paths=[line_path([points[k] for k in chain]) for chain in a['chains']]
        strain=a.get('strain',0)
        if strain>.01:
            for side in ('l','r'):
                if f'arm_{side}' in a.get('hidden_limbs',[]):continue
                chain=[points['wrist_'+side],points['elbow_'+side],points['shoulder_'+side]]
                c.drawPath(line_path(chain),paint((150,18,34),opacity*strain*.64,32,12))
        for soft in (True,False):
            pp=paint(WHITE,opacity*(.13 if soft else 1),lw,11 if soft else 0)
            for path in paths:c.drawPath(path,pp)
            c.drawCircle(*points['head'],r,paint(WHITE,opacity*(.13 if soft else 1),blur=11 if soft else 0))
        if strain > .01:
            for side in ['l','r']:
                contact=a.get('contacts',{}).get('left' if side=='l' else 'right',{})
                if f'arm_{side}' in a.get('hidden_limbs',[]):
                    c.drawCircle(*points['shoulder_'+side],8,paint((177,28,43),opacity*strain))
                    continue
                wrist=points.get('wrist_'+side);elbow=points.get('elbow_'+side);shoulder=points.get('shoulder_'+side)
                if wrist and elbow and shoulder:
                    # Red strain belongs to the articulated arm, with a soft halo.
                    offset=3 if side=='r' else -3
                    chain=[(wrist[0]+offset,wrist[1]+3),(elbow[0]+offset,elbow[1]),(shoulder[0]+offset,shoulder[1])]
                    colored_chain=chain if a.get('day',1)==365 else chain[:2]
                    c.drawPath(line_path(colored_chain),paint((153,22,38),opacity*strain,7))
                    c.drawRoundRect(skia.Rect.MakeLTRB(wrist[0]-19,wrist[1]-10,wrist[0]+19,wrist[1]+10),
                                    3,3,paint((153,18,34),opacity*strain))
                    for k in range(3):
                        dx=(k-1)*11
                        c.drawLine(wrist[0]+dx,wrist[1]+5,wrist[0]+dx-2,wrist[1]+19+7*k,
                                   paint((146,20,37),opacity*strain,3))
        phone=a.get('phone') or {}
        if phone.get('visible'):
            center=phone.get('center',(190,1495));angle=phone.get('angle',15)
            size=phone.get('size',(43,67))
            if isinstance(size,(int,float)):size=(size*.6,size)
            c.save();c.translate(*center);c.rotate(angle)
            self.asset(c,'phone',(-size[0]/2,-size[1]/2,size[0]/2,size[1]/2),alpha=opacity)
            c.restore()

    def winter_surface(self,c,t):
        # The source's snow settles into a brighter strip after the 38 s reveal.
        q=smooth(38.,40.,t)
        top=round(72+104*q)
        p=skia.Paint(AntiAlias=True)
        p.setShader(skia.GradientShader.MakeLinear([(0,1570),(0,1620)],
            [rgba((top,top+1,top+3)),rgba((round(26+14*q),)*3),rgba((10,10,10))],[0,.6,1]))
        c.drawRect(skia.Rect.MakeLTRB(0,1570,1080,1620),p)
        c.drawLine(33,823,1047,823,paint((221,221,221),q*.8,3))

    def injury(self,c,frame):
        t=frame['time'];day=frame['day']
        if day < 100:return
        winter=day==365
        pool_progress=smooth(36.6,49.97,t)
        pool_w=175+150*pool_progress if winter else 88
        c.drawOval(skia.Rect.MakeXYWH(900-pool_w/2,1569+7*pool_progress if winter else 1573,pool_w,
                                    18+8*pool_progress if winter else 10),paint((133,17,31),.86))
        for i in range(16 if winter else 12):
            age=((t*(.9+i*.015)+i*.317)%1)
            x=(912 if winter else (818 if i%2 else 988))+math.sin(i*6.32)*7
            y=842+age*720
            c.drawLine(x,y,x-1,y+6+8*age,paint((143,19,36),.35+.4*age,3))
        for arm in frame.get('detached_arms',[]):
            pts=arm.get('points',[])
            if isinstance(pts,dict):pts=list(pts.values())
            alpha=arm.get('alpha',1)
            if len(pts)>1:
                p=line_path(pts)
                c.drawPath(p,paint(WHITE,alpha*.15,arm.get('line_width',22),10))
                c.drawPath(p,paint(WHITE,alpha,arm.get('line_width',22)))
                cut=arm.get('cut_point',pts[0])
                c.drawCircle(*cut,8,paint((177,28,43),alpha))

    def headers(self,c,frame):
        day=frame['day']
        target={1:310,30:400,100:475,365:478}[day]
        self.text(c,f'DAY {day}',540,204,96,tracking=18,target_width=target,glow=10)
        for name,x,width in [('motivation',180,243),('discipline',540,231),('obsession',900,226)]:
            self.text(c,name.upper(),x,387,33,tracking=5,target_width=width,
                      color=RED if name=='obsession' else TEXT_WHITE,glow=7 if name=='obsession' else 3)
            count=frame['counters'][name]
            self.text(c,f'{count:,}',x,440,60,tracking=3.5,color=(236,197,201) if name=='obsession' else (233,233,233),
                      glow=10 if name=='obsession' else 7,glow_color=RED if name=='obsession' else None)

    def captions(self,c,frame):
        t=frame['time']
        actors={a['name']:a for a in frame['actors']}
        events=[
            (6.6,7.6,'motivation',["I'LL NEVER MAKE IT."],['NEVER']),
            (7.8,8.9,'motivation',["I'M NOT GOOD",'ENOUGH.'],['ENOUGH.']),
            (9.1,10.2,'obsession',["I'LL NEVER STOP."],["I'LL NEVER STOP."]),
            (25.9,27.2,'motivation',["IT'S IMPOSSIBLE."],['IMPOSSIBLE.']),
            (27.4,28.8,'motivation',['HE WAS LUCKY.'],['LUCKY.']),
            (37.4,39.4,'motivation',["I'LL START",'TOMORROW.'],['TOMORROW.']),
            (40.3,42.0,'obsession',['NEVER FINISHED.'],['FINISHED.']),
            (42.2,47.5,'obsession',["WHO'S GONNA",'CARRY THE BOATS?'],['BOATS?']),
        ]
        for start,end,who,lines,redwords in events:
            if start<=t<end:
                a=actors[who];head=a['points']['head'];cx=head[0]+(12 if who=='motivation' else -17)
                h=36;spacing=49
                top=head[1]-(165 if len(lines)>1 else 118)
                # Keep a long right-column line inside the reference canvas.
                maxwidth=355 if who=='obsession' else 340
                cx=clamp(cx,maxwidth/2+5,1080-maxwidth/2-5)
                alpha=min(smooth(start,start+.055,t),1-smooth(end-.08,end,t))
                progress=clamp((t-start)/.24)
                total=sum(len(s) for s in lines)
                count=math.ceil(progress*total)
                used=0
                for n,line in enumerate(lines):
                    rev=clamp((count-used)/max(1,len(line)));used+=len(line)
                    self.text(c,line,cx,top+n*spacing,h,tracking=3.8,red_words=redwords,
                              max_width=maxwidth,alpha=alpha,glow=7,reveal=rev)
        if t>=47.7:
            self.text(c,'WHICH ONE ARE YOU?',540,635,66,tracking=4,target_width=805,
                      red_words=['YOU?'],reveal=clamp((t-47.7)/.3),glow=8)

    def weather(self,c,frame):
        t=frame['time'];day=frame['day']
        c.save();c.clipRect(skia.Rect.MakeLTRB(0,140,1080,1574))
        if day==100:
            for i in range(172):
                u=((i*0.61803398875+.187)%1)
                v=((i*.41421356237+.423)%1)
                speed=900+400*((i*.739)%1)
                y=(v*2110+speed*(t-25.2))%2110-130
                x=(u*1240+105*(t-25.2))%1240-80
                length=46+83*((i*.291)%1)
                c.drawLine(x,y,x+length*.14,y+length,
                           paint((189,193,199),(.10+.22*((i*.373)%1))*smooth(200,370,y),.9+((i*.733)%1)))
        elif day==365:
            for i in range(290):
                u=((i*.61803398875+.107)%1)
                v=((i*.41421356237+.379)%1)
                speed=28+88*((i*.719)%1)
                y=(v*1980+speed*(t-36.7))%1980-30
                x=(u*1140+16*math.sin(t*.8+i*.91)+14*(t-36.7))%1140-30
                r=1.1+4.1*((i*.397)%1)
                c.drawCircle(x,y,r,paint((242,244,245),.80+.18*((i*.317)%1)))
        c.restore()

    def cards(self,c,frame):
        for card in frame.get('cards',[]):
            label=card['text'];alpha=card['alpha']
            self.text(c,label,540,920,74,tracking=7,target_width=780 if label.startswith('30 ') else 860,alpha=alpha,glow=4)
            c.drawLine(410,1026,670,1026,paint((145,145,145),alpha*.32,2))

    def render_frame(self,n,output):
        if not 0<=n<N_FRAMES:raise ValueError(f'Frame out of bounds: {n}')
        t=n/FPS;frame=evaluate(t);frame['time']=t
        surf=skia.Surface(round(WIDTH*self.scale),round(HEIGHT*self.scale))
        c=surf.getCanvas();c.scale(self.scale,self.scale);c.clear(skia.ColorBLACK)
        alpha=frame['scene_alpha']
        c.saveLayerAlpha(None,round(alpha*255))
        c.drawImage(self.background(frame['day']==365),0,0)
        if frame['day']==365:self.winter_surface(c,t)
        self.injury(c,frame)
        # Multi-sample pose blur is optional and uses absolute-time evaluations.
        if self.motion_samples>1:
            c.saveLayer(None,None)
            for k in range(self.motion_samples):
                dt=((k+.5)/self.motion_samples-.5)/60*.55
                sub=evaluate(clamp(t+dt,0,(N_FRAMES-1)/FPS))
                exposure=skia.Paint(Alphaf=1/self.motion_samples,BlendMode=skia.BlendMode.kPlus)
                c.saveLayer(None,exposure)
                for a in sub['actors']:self.actor(c,a,t+dt,1)
                c.restore()
            c.restore()
        else:
            for a in frame['actors']:self.actor(c,a,t)
        self.headers(c,frame)
        self.captions(c,frame)
        self.weather(c,frame)
        for x,y,sx,sy in [(40,40,1,1),(1040,40,-1,1),(40,1880,1,-1),(1040,1880,-1,-1)]:
            c.drawPath(line_path([(x,y+28*sy),(x,y),(x+28*sx,y)]),paint((48,48,48),.85,1))
        c.restore()
        self.cards(c,frame)
        path=output/f'{n:06d}.png'
        surf.makeImageSnapshot().save(str(path),skia.kPNG)
        return {'frame':n,'time':t,'day':frame['day'],'counters':frame['counters'],
                'file':path.name,'bytes':path.stat().st_size,
                'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--frames',help='Comma-separated absolute frame numbers')
    parser.add_argument('--start',type=int,default=0)
    parser.add_argument('--end',type=int,default=N_FRAMES)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--scale',type=float,default=1)
    parser.add_argument('--motion-samples',type=int,default=3)
    args=parser.parse_args()
    frames=([int(x) for x in args.frames.split(',')] if args.frames else list(range(args.start,args.end)))
    if not frames or any(n<0 or n>=N_FRAMES for n in frames):raise ValueError('Invalid frame range')
    args.output.mkdir(parents=True,exist_ok=True)
    renderer=Renderer(args.scale,args.motion_samples)
    started=time.monotonic();records=[]
    for i,n in enumerate(frames):
        records.append(renderer.render_frame(n,args.output))
        if i==0 or (i+1)%30==0 or i+1==len(frames):
            print(json.dumps({'completed':i+1,'total':len(frames),'frame':n,'elapsed_seconds':round(time.monotonic()-started,2)}),flush=True)
    manifest={'renderer':'skia-python','renderer_version':skia.__version__,'python':platform.python_version(),
              'fps':FPS,'width':round(WIDTH*args.scale),'height':round(HEIGHT*args.scale),
              'input_sha256':renderer.input_hash,'motion_samples':args.motion_samples,
              'elapsed_seconds':time.monotonic()-started,'frames':records}
    (args.output/'render_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')


if __name__=='__main__':main()
