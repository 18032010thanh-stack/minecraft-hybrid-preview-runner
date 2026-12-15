"""Contact-driven planar stick rig with stable two-bone IK.

Signed perpendicular IK and world-planted gait are adapted from user-owned
EP17 at commit7930ed1827ba420443e004462ff016e3092ea122. New poses/story are
authored here; no old frame image, motion cache or narrative is imported.
"""
from math import sin,cos,pi,hypot,sqrt,floor
from .art import mix,ease,clamp

def ik(a,b,l1,l2,side=1):
    dx,dy=b[0]-a[0],b[1]-a[1];d=hypot(dx,dy)
    if not abs(l1-l2)+1e-6<d<l1+l2-1e-6:raise ValueError(('unreachable',a,b,l1,l2,d))
    ex,ey=dx/d,dy/d;q=(l1*l1-l2*l2+d*d)/(2*d);h=sqrt(max(0,l1*l1-q*q))*side
    return a[0]+q*ex-h*ey,a[1]+q*ey+h*ex

def _reachable(a,b,l1,l2):
    d=hypot(b[0]-a[0],b[1]-a[1]);bound=clamp(d,abs(l1-l2)+.002,l1+l2-.002)
    if d<1e-9:return (a[0]+bound,a[1]),bound
    return (a[0]+(b[0]-a[0])*bound/d,a[1]+(b[1]-a[1])*bound/d),abs(d-bound)

def pose(hip=(0,160),lean=0.,feet=None,hands=None,head_tilt=0.,face=1):
    hip=tuple(hip);chest=(hip[0]+92*sin(lean),hip[1]+92*cos(lean))
    neck=(chest[0]+11*sin(lean),chest[1]+11*cos(lean))
    head=(neck[0]+34*sin(head_tilt),neck[1]+34*cos(head_tilt))
    feet=feet if feet is not None else [(hip[0]-21,10),(hip[0]+23,10)]
    hands=hands if hands is not None else [(chest[0]-21,hip[1]+4),(chest[0]+27,hip[1]+9)]
    p={'hip':hip,'chest':chest,'neck':neck,'head':head}
    errors={};intended={}
    for k,i in [('l',0),('r',1)]:
        sg=-1 if i==0 else 1
        hp=(hip[0]+sg*4,hip[1]);sh=(chest[0]+sg*5,chest[1])
        an,err=_reachable(hp,feet[i],82,82);errors['ankle_'+k]=err;intended['ankle_'+k]=tuple(feet[i])
        wr,err=_reachable(sh,hands[i],75,75);errors['wrist_'+k]=err;intended['wrist_'+k]=tuple(hands[i])
        p.update({'hip_'+k:hp,'knee_'+k:ik(hp,an,82,82,face),'ankle_'+k:an,'shoulder_'+k:sh,'elbow_'+k:ik(sh,wr,75,75,-face),'wrist_'+k:wr})
    p['_meta']={'reach_errors':errors,'intended':intended,'face':face,'floor':min(q[1] for q in feet)-10,'contacts':[]}
    return p

def walk(x,t=0,floor=0,face=1,energy=1.0,stride=145):
    phase=x*face/stride;feet=[];contact=[]
    for i,off in enumerate([0,.5]):
        u=phase+off;cycle=int(__import__('math').floor(u));q=u-cycle
        base=(cycle-off+.23)*stride
        swing=ease(.55,1,q)
        ax=face*(base+stride*swing)
        lift=41*max(0,sin(pi*clamp((q-.55)/.45)))**1.45
        feet.append((ax,floor+10+lift))
        if q<=.55:contact.append('ankle_'+('l' if i==0 else 'r'))
    lean=face*(.12+.12*energy);hip=(x,floor+158+3.2*cos(4*pi*phase))
    chest=(hip[0]+92*sin(lean),hip[1]+92*cos(lean));hands=[]
    for i,off in enumerate([0,.5]):
        a=sin(2*pi*(phase+off));b=cos(2*pi*(phase+off))
        hands.append((chest[0]+face*(14-58*a*energy),chest[1]-107+17*b))
    p=pose(hip,lean,feet,hands,head_tilt=.04*face,face=face)
    p['_meta'].update({'floor':floor,'contacts':contact,'phase':phase})
    return p

def transform_pose(points,dx=0,dy=0,angle=0,origin=(0,0)):
    def tr(p):
        x,y=p[0]-origin[0],p[1]-origin[1]
        return origin[0]+dx+x*cos(angle)-y*sin(angle),origin[1]+dy+x*sin(angle)+y*cos(angle)
    out={k:tr(v) for k,v in points.items() if k!='_meta'}
    m=dict(points.get('_meta',{}));m['intended']={k:tr(v) for k,v in m.get('intended',{}).items()};out['_meta']=m
    return out

def draw_actor(canvas,cam,points,color=(245,249,252),accent=(92,205,225),z=2,head_radius=25,shadow=True,body_scale=1):
    p=points;face=p.get('_meta',{}).get('face',1)
    border=(7,14,24);back=mix(color,(99,125,143),.22)
    if shadow:
        a,b=p['ankle_l'],p['ankle_r'];xx=(a[0]+b[0])/2;yy=p.get('_meta',{}).get('floor',min(a[1],b[1])-10)
        sx,sy=cam.p((xx,yy));canvas.ellipse(sx,sy+4*cam.scale,43*cam.scale,7*cam.scale,(9,20,32),z-.7)
    chains=[(['hip_l','knee_l','ankle_l'],back,z),(['shoulder_l','elbow_l','wrist_l'],back,z+.06),(['hip','chest','neck'],color,z+.12),(['hip_r','knee_r','ankle_r'],color,z+.18),(['shoulder_r','elbow_r','wrist_r'],color,z+.24)]
    for keys,c,dep in chains:
        pts=[p[k] for k in keys]
        canvas.wp(cam,pts,19.5*body_scale,border,dep)
        canvas.wp(cam,pts,13.5*body_scale,c,dep+.012)
    # Continuous hip/shoulder skin closes the internal silhouette seams.
    canvas.wd(cam,*p['hip'],7*body_scale,color,z+.205,n=20)
    canvas.wd(cam,*p['chest'],7*body_scale,color,z+.265,n=20)
    for k,c,d in [('l',back,z+.027),('r',color,z+.207)]:
        a=p['ankle_'+k];toe=(a[0]+face*12*body_scale,a[1]-2*body_scale)
        canvas.wp(cam,[a,toe],20*body_scale,border,d)
        canvas.wp(cam,[a,toe],13*body_scale,c,d+.012)
    # No face/logo copied. Head is a deliberately blank round silhouette.
    hx,hy=p['head'];canvas.wd(cam,hx,hy,head_radius+2.5,border,z+.30,n=48)
    canvas.wd(cam,hx,hy,head_radius,color,z+.315,n=48)
    # Small consistent identity: wristband, not copied reference labels.
    a=p['wrist_r'];b=p['elbow_r'];d=hypot(a[0]-b[0],a[1]-b[1])
    if d>0:
        q=(a[0]+(b[0]-a[0])*9*body_scale/d,a[1]+(b[1]-a[1])*9*body_scale/d)
        canvas.wl(cam,a,q,14.3*body_scale,accent,z+.28)
    for k,c,d in [('l',back,z+.09),('r',color,z+.29)]:canvas.wd(cam,*p['wrist_'+k],8*body_scale,c,d,n=20)

