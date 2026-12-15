"""EP05 original shadowboxing geometry, using the inherited planar mesh method.
Clips at tile borders before atlas packing so departing actor cannot leak.
"""
from math import sin,cos,pi,hypot
WHITE=(242,242,242);BACK=(194,199,204);RED=(161,37,51)
TOP=1100;H=480;W=1080

def clip(pts):
    for axis,bound,sign in [(0,0,1),(0,W,-1),(1,TOP,1),(1,TOP+H,-1)]:
        if not pts:return []
        out=[];a=pts[-1];ina=(a[axis]-bound)*sign>=0
        for b in pts:
            inb=(b[axis]-bound)*sign>=0
            if ina!=inb:
                u=(bound-a[axis])/(b[axis]-a[axis]);out.append(tuple(x+u*(y-x) for x,y in zip(a,b)))
            if inb:out.append(b)
            a=b;ina=inb
        pts=out
    return pts

def shapes(frame):
    result=[]
    def poly(pts,c,z):
        pts=clip(pts)
        if len(pts)>=3:result.append((pts,c,z))
    def disc(x,y,r,c,z,n=32):poly([(x+r*cos(2*pi*i/n),y+r*sin(2*pi*i/n)) for i in range(n)],c,z)
    def seg(a,b,w,c,z):
        dx=b[0]-a[0];dy=b[1]-a[1];d=hypot(dx,dy);r=w/2
        if d<1e-7:disc(*a,r,c,z);return
        xx=-dy/d*r;yy=dx/d*r
        poly([(a[0]+xx,a[1]+yy),(b[0]+xx,b[1]+yy),(b[0]-xx,b[1]-yy),(a[0]-xx,a[1]-yy)],c,z)
    def path(pts,w,c,z):
        for a,b in zip(pts,pts[1:]):seg(a,b,w,c,z)
        for p in pts:disc(*p,w/2,c,z+.0001,24)
    for a in frame['actors']:
        p=a['points'];lw=a['line_width'];r=a['head_radius'];
        # Separate side-view limbs by virtual depth, not a new rig.
        for chain in [a['chains'][2],a['chains'][4]]:path([p[k] for k in chain],lw,BACK,.15)
        for chain in [a['chains'][0],a['chains'][1],a['chains'][3],a['chains'][5]]:path([p[k] for k in chain],lw,WHITE,.25)
        disc(*p['head'],r,WHITE,.33,72)
        # Profile follows the head during the inherited leftward exit.
        face=a['head_facing'];x,y=p['head'];side=1 if face>=0 else -1
        if abs(face)>.03:poly([(x+side*(r-4),y-5),(x+side*(r+5*abs(face)),y+1),(x+side*(r-4),y+7)],WHITE,.34)
        for k in ('l','r'):
            x,y=p['ankle_'+k];dx=17*a['facing'];path([(x-4*a['facing'],y+1),(x+dx,y+1)],13,BACK if k=='l' else WHITE,.24 if k=='l' else .31)
            if not a['phone']['visible']:
                x,y=p['wrist_'+k];color=BACK if k=='l' else WHITE
                disc(x,y,17.,color,.35 if k=='l' else .38,32)
                if a['name']=='obsession' and frame['day']>=100:
                    disc(x,y,12.,RED,.39,24)
                    # Subtle cuff marks help distinguish the fists at preview scale.
                    ex,ey=p['elbow_'+k];d=max(.001,hypot(ex-x,ey-y));cx=x+13*(ex-x)/d;cy=y+13*(ey-y)/d
                    disc(cx,cy,8.,RED,.39,24)
        # Phone is composited from the previously licensed prepared asset,
        # with anchor supplied by same articulated wrist state.
    return result
