"""EP02 native 2D park detail-only preview. Base motion and renderer untouched."""
from pathlib import Path
import hashlib
import skia
import render as original
from src import ep02
from render_ep02 import EpisodeRenderer
from render import paint,line_path

def fill(c,pts,col,alpha=1.):
    c.drawPath(line_path(pts,True),paint(col,alpha))

def line(c,pts,col,w=2,alpha=1.):
    c.drawPath(line_path(pts),paint(col,alpha,w))

def rect(c,x,y,w,h,col,alpha=1.):
    c.drawRect(skia.Rect.MakeXYWH(x,y,w,h),paint(col,alpha))

def oval(c,x,y,w,h,col,alpha=1.):
    c.drawOval(skia.Rect.MakeXYWH(x,y,w,h),paint(col,alpha))

def tree(c,x,base,h,w,winter,shade):
    # Small original-palette flat silhouettes. No new skyline or 3D scene.
    trunk=(21,22,24) if winter else (17,19,20)
    line(c,[(x,base),(x-3,base-h*.47),(x+1,base-h*.82)],trunk,7)
    line(c,[(x-2,base-h*.39),(x-w*.28,base-h*.65),(x-w*.38,base-h*.72)],trunk,4)
    line(c,[(x,base-h*.51),(x+w*.22,base-h*.70),(x+w*.31,base-h*.79)],trunk,4)
    if winter:
        for side in (-1,1):
            line(c,[(x+side*w*.18,base-h*.62),(x+side*w*.35,base-h*.88)],(26,27,29),2)
        return
    top=base-h
    p=skia.Path();p.moveTo(x-w*.46,top+h*.38)
    p.cubicTo(x-w*.65,top+h*.24,x-w*.42,top+h*.08,x-w*.19,top+h*.12)
    p.cubicTo(x-w*.18,top-h*.015,x+w*.11,top-h*.02,x+w*.20,top+h*.085)
    p.cubicTo(x+w*.49,top+h*.025,x+w*.63,top+h*.27,x+w*.42,top+h*.37)
    p.cubicTo(x+w*.53,top+h*.50,x+w*.23,top+h*.54,x+w*.07,top+h*.48)
    p.cubicTo(x-w*.13,top+h*.61,x-w*.40,top+h*.55,x-w*.46,top+h*.38);p.close()
    c.drawPath(p,paint(shade,.93))

def park_details(c,winter):
    # Add only restrained silhouettes within the existing lower terrain band.
    for x,b,h,w,shade in [(59,1382,155,112,(15,17,19)),(315,1390,144,100,(14,16,18)),
                          (712,1392,164,119,(15,17,19)),(1043,1380,147,108,(15,17,19))]:
        tree(c,x,b,h,w,winter,shade)
    # Preserve the original silhouette contour; tiny low planting clumps.
    for x,y,w,h in [(81,1401,103,31),(297,1411,118,29),(688,1405,129,36),(1020,1403,108,31)]:
        col=(22,23,25) if winter else (16,18,19)
        for k,(ox,oy,rx,ry) in enumerate([(-.29,.18,.33,.54),(0,0,.40,.75),(.31,.24,.31,.53)]):
            oval(c,x+w*ox-w*rx/2,y-h+h*oy,w*rx,h*ry,col,.9)
    # Small far bench. Flat, subtle, no extra text and no competition with actors.
    wood=(29,28,27) if winter else (27,25,23)
    metal=(25,26,28)
    oval(c,476,1498,126,8,(9,10,11),.48)
    for x in (488,587):
        line(c,[(x,1500),(x,1450),(x,1420)],metal,4)
    for yy in (1420,1430,1440):
        rect(c,480,yy,124,7,wood,.92)
        line(c,[(481,yy),(603,yy)],(39,35,29),1,.58)
    rect(c,475,1451,134,7,wood)
    # A very thin suggestion of a walkway behind the rail, not a new floor.
    line(c,[(0,1535),(1080,1535)],(35,35,36),1,.32)

def lamp(c,x,winter):
    # Original emitter center and original beam/glow remain exactly x,1060.
    # New curved shepherd's-hook lantern: a different 2D silhouette.
    post=x-39
    dark=(50,44,36);edge=(68,57,42);cap=(57,48,36)
    p=skia.Path();p.moveTo(post,1581);p.lineTo(post,1060)
    p.cubicTo(post,1033,post+15,1022,x-8,1024)
    p.cubicTo(x+4,1025,x+7,1034,x+4,1040)
    c.drawPath(p,paint(dark,1,9))
    p2=skia.Path();p2.moveTo(post-2,1579);p2.lineTo(post-2,1061)
    p2.cubicTo(post-2,1037,post+13,1026,x-9,1026)
    c.drawPath(p2,paint(edge,.67,1.5))
    rect(c,post-7,1558,14,23,dark)
    rect(c,post-10,1576,20,5,dark)
    rect(c,x-1,1038,3,7,edge)
    fill(c,[(x-17,1049),(x-10,1041),(x+10,1041),(x+17,1049)],cap)
    fill(c,[(x-12,1049),(x+12,1049),(x+8,1071),(x-8,1071)],(102,81,49))
    fill(c,[(x-9,1051),(x+9,1051),(x+6,1068),(x-6,1068)],(222,192,133))
    line(c,[(x-12,1049),(x-8,1071),(x+8,1071),(x+12,1049)],cap,2.6)
    line(c,[(x,1050),(x,1071)],(83,66,44),1.7)
    rect(c,x-10,1071,20,3,cap)
    if winter:
        line(c,[(x-10,1041),(x+10,1041)],(102,102,102),1.7,.70)

def railing(c,winter):
    # Replace chain-link mesh with slender park railings. Same extent, depth,
    # subdued grey palette and original winter snow cap.
    dark=(35,37,39);mid=(42,44,46);highlight=(51,53,54)
    for x in range(24,1080,36):
        # A sparse straight vertical pattern, with very small rounded heads.
        line(c,[(x,1402),(x,1561)],dark,3.5,.75)
        oval(c,x-2.8,1397,5.6,7,mid,.68)
    for yy,thick in [(1379,5),(1405,3.1),(1552,3.0),(1569,4.5)]:
        line(c,[(0,yy),(1080,yy)],mid,thick,.76)
    for x in (0,180,360,540,720,900,1080):
        rect(c,x-4,1376,8,197,dark,.97)
        rect(c,x-5.5,1374,11,5,mid,.94)
        line(c,[(x-2,1381),(x-2,1568)],highlight,1,.45)
    line(c,[(0,1377),(1080,1377)],highlight,1,.62)
    if winter:
        line(c,[(0,1374),(1080,1374)],(117,118,120),1.8,.65)

class ParkPreviewRenderer(EpisodeRenderer):
    def _input_hash(self):
        return hashlib.sha256((super()._input_hash()+hashlib.sha256(Path(__file__).read_bytes()).hexdigest()).encode()).hexdigest()
    def headers(self,c,frame):
        super().headers(c,frame)
        # Channel wordmark. Small, fixed, and separate from the DAY title.
        self.text(c,"WILLFORGE",540,111,25,tracking=8,target_width=258,
                  color=(184,187,192),glow=0)
    def background(self,winter):
        # Let the exact original background method own all other layers.
        # Restrict substitution hooks to its execution; actor props unaffected.
        self._park_background_active=True
        self._park_winter=winter
        self._park_details_inserted=False
        try:
            result=super().background(winter)
            return result
        finally:
            self._park_background_active=False
    def radial(self,c,cx,cy,radius,rgb,alpha):
        # Immediately before the first original lamp glow, after both original
        # horizon silhouettes, insert subtle park details behind lamp/fence.
        if getattr(self,"_park_background_active",False) and not self._park_details_inserted and (cx,cy,radius)==(190,1130,400):
            park_details(c,self._park_winter)
            self._park_details_inserted=True
        return super().radial(c,cx,cy,radius,rgb,alpha)
    def asset(self,c,name,rect_,tint=None,alpha=1.,src=None,**kwargs):
        if getattr(self,"_park_background_active",False):
            if name=="lamp":
                if tint==(57,48,36):
                    c.save()
                    c.clipRect(skia.Rect.MakeLTRB(0,1000,1080,1583))
                    lamp(c,rect_[0]+44,self._park_winter)
                    c.restore()
                # The new lantern includes its own bright window; skip only the
                # original clipped lamp highlight. Original radial glow stays.
                return
            if name=="fence":
                railing(c,self._park_winter);return
        return super().asset(c,name,rect_,tint=tint,alpha=alpha,src=src,**kwargs)

def main():
    original.Renderer=ParkPreviewRenderer
    original.evaluate=ep02.evaluate
    original.N_FRAMES=ep02.N_FRAMES
    original.main()
if __name__=="__main__":main()
