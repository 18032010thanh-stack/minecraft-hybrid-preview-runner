"""EP01: an original canal-bridge rescue, authored as deterministic native geometry."""
from math import sin, cos, pi, hypot, atan2
from .art import Canvas, Camera
from .rig import pose, walk, draw_actor, ik
from .world import sky, water, rain, dust

ID = "ep01"
TITLE = "CARRY EACH OTHER"
DURATION = 40.0
FPS = 30
SHOTS = [
    dict(start=0., end=4.4, purpose="Two tempos on a weathered canal bridge"),
    dict(start=4.4, end=8.4, purpose="Quiet repair and an impatient passing traveler"),
    dict(start=8.4, end=12.4, purpose="The damaged board flexes, then gives way"),
    dict(start=12.4, end=16.5, purpose="A look back, a dropped tool, a thrown lifeline"),
    dict(start=16.5, end=23., purpose="Planted feet, several hard pulls, assisted recovery"),
    dict(start=23., end=26.4, purpose="A relieved pause becomes a shared decision"),
    dict(start=26.4, end=32.5, purpose="Carry and lower the replacement board together"),
    dict(start=32.5, end=36.4, purpose="Secure the latch and test the repaired crossing"),
    dict(start=36.4, end=40., purpose="Two people cross into warmer morning light"),
]
AUDIO = {
    "mood": "restrained canal-night felt piano and low strings; fragile pulse becomes a warm two-part melody after rescue",
    "quiet": [(12.4, 13.6), (23.2, 25.0)],
    "build": [(9.0, 11.8), (16.5, 22.7), (35.4, 39.0)],
    "events": [
        {"time":t,"type":typ,"strength":strength,"pan":pan}
        for t,typ,strength,pan in [
            (0.7,"wind",.2,0),(1.1,"step",.32,-.7),(1.65,"step",.4,-.5),(2.2,"step",.4,-.3),
            (3.0,"wood",.35,0),(4.8,"metal",.38,-.2),(5.5,"metal",.42,-.2),(6.4,"metal",.43,-.2),
            (7.1,"step",.52,.2),(7.55,"step",.58,.4),(9.8,"wood",.55,.4),
            (10.75,"crack",.76,.4),(11.2,"snap",.95,.3),(11.8,"splash",.62,.3),
            (14.25,"metal",.48,-.4),(15.0,"whoosh",.45,-.2),(15.7,"rope",.65,.2),
            (17.1,"rope",.58,-.2),(18.4,"rope",.65,-.2),(19.9,"rope",.65,-.2),(21.2,"rope",.7,-.1),
            (22.7,"wood",.6,0),(23.1,"cloth",.25,0),(25.0,"step",.25,-.2),
            (27.0,"wood",.38,-.3),(29.5,"wood",.4,.1),(32.5,"wood",.66,.3),
            (33.6,"metal",.45,.1),(34.1,"metal",.3,.1),(35.55,"step",.36,0),
            (36.15,"step",.38,.1),(36.75,"step",.4,.2),(37.0,"chime",.32,.2),
            (37.35,"step",.38,.3),(37.95,"step",.34,.3),(38.55,"step",.28,.4)
        ]
    ],
}
WHITE=(235,247,249)
GRAY=(150,168,187)
TEAL=(78,206,211)
GOLD=(239,169,88)
INK=(8,18,30)

def _cl(x): return max(0.,min(1.,x))
def _e(x):
    x=_cl(x); return x*x*(3-2*x)
def _l(a,b,u): return a+(b-a)*u
def _v(a,b,u): return (_l(a[0],b[0],u),_l(a[1],b[1],u))
def _color(a,b,u): return tuple(round(_l(x,y,u)) for x,y in zip(a,b))
def _u(t,a,b): return _e((t-a)/(b-a))
def _carry(t):
    travel=_u(t,27.3,30.6);lift=_u(t,26.4,27.3);down=_u(t,30.6,32.5)
    height=_l(_l(45,130,lift),-17,down)
    hip=_l(_l(65,145,lift),65,down)
    lean=_l(_l(.6,.12,lift),.8,down)
    return travel,down,height,hip,lean
def _latch(t):
    a=.9*(1-_u(t,33.1,33.8))
    return (125+35*cos(a),5+35*sin(a))
def _shot(t):
    return next((i for i,s in enumerate(SHOTS) if s["start"]<=t<s["end"]),len(SHOTS)-1)
def _ellipse(c,cam,p,rx,ry,col,z=0):
    x,y=cam.p(p);c.ellipse(x,y,rx*cam.scale,ry*cam.scale,col,z)
def _polyrot(c,cam,pts,p,angle,col,z=0):
    ca,sa=cos(angle),sin(angle)
    c.wpoly(cam,[(p[0]+x*ca-y*sa,p[1]+x*sa+y*ca) for x,y in pts],col,z)

def _plank(c,cam,x,y,length=310,angle=0,z=1):
    points=[(0,0),(length,0),(length,17),(0,17)]
    _polyrot(c,cam,points,(x,y),angle,(117,76,48),z)
    ca,sa=cos(angle),sin(angle)
    def q(a,b): return (x+a*ca-b*sa,y+a*sa+b*ca)
    c.wl(cam,q(0,17),q(length,17),2.3,(195,142,81),z+.02)
    for k in range(3):
        c.wp(cam,[q(12,4+k*4),q(length*.43,6+k*3),q(length-12,5+k*3)],.8,(80,53,41),z+.03)
    for xx in [12,length-12]:
        c.wd(cam,*q(xx,8),2.4,(57,67,77),z+.05,n=12)

def _rope(c,cam,points,z=3):
    c.wp(cam,points,6.8,(17,24,31),z)
    c.wp(cam,points,3.8,(208,177,124),z+.01)

def _bridge(c,cam,t,warm):
    # Canal houses are simple original architecture with cornices, shutters and chimneys.
    for i,(x,w,h) in enumerate([(-1050,190,580),(-820,170,490),(-610,210,650),(560,190,540),(800,210,680)]):
        col=_color((20+i*2,34+i*2,48+i*2),(62,66,65),warm*.45)
        c.wr(cam,x,-170,w,h,col,-5)
        c.wr(cam,x-8,h-170,w+16,12,(43,56,66),-4.9)
        c.wr(cam,x+30,h-168,25,63,(29,39,48),-5)
        for xx in [x+34,x+w-68]:
            for yy in [h-240,h-340,h-440]:
                if yy<0:continue
                c.wr(cam,xx,yy,32,49,(36,52,65),-4.8)
                if (i+round(yy))%3:
                    c.wr(cam,xx+5,yy+5,22,38,_color((155,119,72),(189,153,94),warm),-4.7)
                    c.wl(cam,(xx+16,yy+5),(xx+16,yy+43),2,(46,53,58),-4.6)
    water(c,cam,t,y=-315,left=-2200,right=2200,warm=warm,z=-2.5)
    # Layered stone embankments and heavy riveted piers retain believable weight.
    for side in [-1,1]:
        x=-760 if side<0 else 490
        c.wr(cam,x,-480,260,495,(32,47,59),-2)
        for yy in range(-460,1,65):
            c.wl(cam,(x,yy),(x+260,yy),2,(19,33,47),-1.9)
            for xx in range(int(x)+((yy//65)%2)*60,int(x)+260,115):
                c.wl(cam,(xx,yy),(xx,yy+65),1.4,(23,39,52),-1.9)
        for xx in [x+8,x+245]:
            c.wr(cam,xx,-390,13,415,(58,72,82),-1.7)
            for yy in range(-360,10,65):c.wd(cam,xx+6,yy,3,(114,125,130),-1.6,n=12)
    # Rear railing; missing center panels create the readable cause of the accident.
    for left,right in [(-710,35),(235,750)]:
        c.wl(cam,(left,125),(right,125),7,(53,77,91),-.5)
        c.wl(cam,(left,64),(right,64),4,(42,64,80),-.5)
        for x in range(int(left)+15,int(right),92):
            c.wl(cam,(x,0),(x,125),6,(48,70,83),-.45)
            c.wl(cam,(x,6),(min(x+82,right),115),3,(37,58,73),-.45)
    c.wp(cam,[(35,125),(44,103),(35,80)],7,(79,99,111),-.4)
    c.wp(cam,[(235,125),(227,99),(235,82)],7,(79,99,111),-.4)
    # Metal edge and under-deck diagonals show structure beneath the walkable surface.
    for left,right in [(-710,35),(235,750)]:
        c.wr(cam,left,-29,right-left,29,(58,69,75),.1)
        c.wl(cam,(left,0),(right,0),3,(131,142,146),.15)
        c.wl(cam,(left,-90),(right,-90),8,(27,48,64),-.6)
        for x in range(int(left),int(right),70):
            rr=min(x+70,right)
            _plank(c,cam,x,-17,rr-x,0,.3)
            c.wl(cam,(x,-29),(rr,-90),4,(38,63,78),-.5)
            c.wl(cam,(x,-90),(rr,-29),4,(38,63,78),-.5)
            c.wd(cam,x+8,-16,3.2,(146,155,156),.4,n=12)
    if t<11.2:
        flex=7*_u(t,9.6,11.2)
        _plank(c,cam,35,-17-flex,200,0,.35)
        if t>9.7:
            c.wp(cam,[(122,-2-flex),(129,-13-flex),(139,-5-flex),(146,-16-flex)],2.2,(32,33,34),.5)
    elif t<12.5:
        age=t-11.2
        _plank(c,cam,36+age*55,-10-520*age*age,104,-age*1.8,.4)
        _plank(c,cam,143+age*35,-5-540*age*age,86,age*1.4,.4)
    if t>11.7:
        age=t-11.7
        if age<1.8:
            for i in range(13):
                a=(i/12)*pi
                p=(137+cos(a)*age*100,-315+sin(a)*age*180-age*age*95)
                c.wd(cam,*p,max(1,3-age),(127,186,204),1,n=12)
        _ellipse(c,cam,(135,-315),35+28*min(age,3),4+3*min(age,3),(76,125,145),-.9)
        for x,l in [(85,74),(209,51)]:
            _plank(c,cam,x,-314+2*sin(t*1.8+x),l,.02*sin(t+x),-.7)
    # Anchor post and unmistakable tied rope coil.
    c.wr(cam,-199,0,18,107,(54,71,81),.7)
    c.wpoly(cam,[(-201,0),(-158,0),(-181,35)],(86,108,121),.71)
    c.wd(cam,-190,111,15,(105,128,139),.72)
    for k in range(3):
        c.wp(cam,[(-203,75+k*7),(-194,70+k*7),(-181,76+k*7)],3.1,(197,164,111),.8)
    # Lamps with reflected light and small shore vegetation.
    for x in [-490,470]:
        c.wl(cam,(x,5),(x,268),8,(22,40,55),-.8)
        c.wr(cam,x-18,258,36,53,(37,49,59),-.7)
        c.wr(cam,x-11,267,22,35,_color((230,177,92),(240,202,126),warm),-.6)
        c.wpoly(cam,[(x-24,311),(x,329),(x+24,311)],(18,31,44),-.5)
        xx,yy=cam.p((x,285));c.glow(xx,yy,54*cam.scale,(230,166,71),strength=.10,z=-3)
        for k in range(6):
            c.wl(cam,(x-12-k*3,-335-k*13),(x+12+k*3,-335-k*13),2,(108-k*9,103-k*7,76-k*4),-1.7)
    for x in [-680,705]:
        for j in range(7):
            c.wp(cam,[(x+j*9,-300),(x+j*9-4,-235-j*5),(x+j*9+8,-212-j*4)],2.4,(43,81,76),1)
    # Stored replacement plank disappears only once both people lift it.
    if t<26.4:
        for xx in [-210,-65]:
            c.wp(cam,[(xx,2),(xx,44),(xx+28,44)],4,(55,83,97),-.36)
        _plank(c,cam,-220,45,310,0,-.35)
    if t>=32.5:_plank(c,cam,-40,-17,310,0,.6)
    # The repaired area has a simple metal latch whose state changes visibly.
    if t>=32.0:
        latch=_u(t,33.1,33.8)
        _polyrot(c,cam,[(-5,-3),(40,-3),(40,5),(-5,5)],(125,5),_l(.9,0,latch),(145,165,174),1.1)
        c.wd(cam,125,5,4,(213,223,225),1.2,n=16)

def _traveler_base(t):
    if t<8.4:
        x=_l(-420,80,_u(t,0,8.4));return walk(x,t,energy=1.15,stride=138),"hurrying"
    if t<10.3:
        x=_l(80,130,_u(t,8.4,10.3));return walk(x,t,energy=.6,stride=138),"tests flexing board"
    if t<11.2:
        u=_u(t,10.3,11.2);return pose((130,158-26*u),-.18*u,[(108,10),(163,10-16*u)],[(88,267+34*u),(187,266+18*u)],head_tilt=-.12*u),"loses balance"
    if t<12.0:
        u=_u(t,11.2,12.0);h=(130,_l(132,-65,u))
        return pose(h,-.1,[(144,h[1]-154),(183,h[1]-144)],[_v((88,301),(45,80),u),(168,h[1]+158)],head_tilt=-.1),"falls and catches damaged rail"
    if t<16.1:
        q=_u(t,14.6,15.7);w=(130+2*sin(t*5),-65)
        return pose(w,-.1,[(144,-219),(183,-209)],[(45,80),_v((166,8),(125,100),q)],head_tilt=-.18),"hangs, reaches for rope"
    if t<21.6:
        u=_u(t,16.1,21.6);u=_cl(u+.025*sin(pi*u)*sin((t-16.1)*2*pi/1.35));h=(_l(130,30,u),_l(-65,70,u));lean=_l(-.1,.6,u)
        left=_v((45,80),(20,20),_u(t,19.5,21.6))
        right=_v((125,100),(35,180),u)
        feet=[(h[0]+_l(14,30,u),h[1]-_l(154,135,u)),(h[0]+_l(53,45,u),h[1]-_l(144,95,u))]
        return pose(h,lean,feet,[left,right],head_tilt=-.08),"rope-assisted ascent"
    if t<23.3:
        u=_u(t,21.6,23.3)
        left=(_l(60,-35,_u(t,22.4,23.3)),_l(_l(-65,45,_u(t,21.6,22.6)),10,_u(t,22.6,23.3)))
        right=(_l(75,15,_u(t,21.9,22.8)),_l(_l(-25,40,_u(t,21.6,22.2)),10,_u(t,22.5,23.3)))
        return pose(_v((30,70),(-10,160),u),_l(.6,.03,u),
                    [left,right],
                    [_v((20,20),(-35,180),u),_v((35,180),(32,180),u)]),"pulls knees onto deck and rises"
    if t<24.8:
        q=sin(pi*_cl((t-23.3)/1.5))
        return pose((-10,160),-.025,feet=[(-35,10),(15,10)],hands=[_v((-35,180),(-65,210),q),(32,180)],head_tilt=-.12*q),"relieved acknowledgment"
    if t<26.4:
        return walk(_l(-10,-120,_u(t,24.8,26.4)),t,face=-1,energy=.45,stride=118),"returns for spare board"
    if t<32.5:
        u,down,by,hy,lean=_carry(t);x=_l(-120,0,u);bx=_l(-220,-40,u)
        h=(x,hy);feet=[(x-25,10),(x+20,10)]
        if 27.3<=t<30.6:
            w=walk(x,t,energy=.4,stride=110);feet=[w["ankle_l"],w["ankle_r"]]
        return pose(h,lean,feet,[(bx+116,by+9),(bx+140,by+9)],head_tilt=-.1),"lifts, carries and lowers shared plank"
    if t<34.3:
        return pose((55,80),.8,[(30,10),(80,10)],[_latch(t),(118,83)],head_tilt=.16),"secures replacement-board latch"
    if t<35.4:
        u=_u(t,34.3,35.4);return pose((55,_l(80,160,u)),_l(.8,.02,u),[(30,10),(80,10)],[_v((160,5),(30,180),u),_v((118,83),(85,180),u)]),"stands after testing repair"
    x=_l(55,410,_u(t,35.4,40));return walk(x,t,energy=.62,stride=140),"crosses beside repairer"

def _traveler(t):
    p,action=_traveler_base(t)
    if not 12<=t<23.3:return p,action
    head=p["head"]
    if t<15.7:
        u=_u(t,14.6,15.7);a=_l(-.95,3*pi/4,u);radius=_l(80,85,u)
    elif t<22.7:
        a=3*pi/4;radius=85
    else:
        u=_u(t,22.7,23.3)
        end_head=pose((-10,160),.03)["head"]
        dx,dy=32-end_head[0],180-end_head[1]
        a=_l(3*pi/4,atan2(dy,dx)+2*pi,u);radius=_l(85,hypot(dx,dy),u)
    grip=(head[0]+radius*cos(a),head[1]+radius*sin(a))
    lean=atan2(p["chest"][0]-p["hip"][0],p["chest"][1]-p["hip"][1])
    tilt=atan2(head[0]-p["neck"][0],head[1]-p["neck"][1])
    p=pose(p["hip"],lean,[p["ankle_l"],p["ankle_r"]],[p["wrist_l"],grip],head_tilt=tilt)
    # Pole changes occur on motivated cuts. The loaded arm stays outside the head.
    if 16.5<=t<23.0:p["elbow_r"]=ik(p["shoulder_r"],p["wrist_r"],75,75,1)
    return p,action

def _repairer(t):
    if t<8.4:
        tap=sin(t*7.2)*5 if t>4.4 else sin(t*2)*2
        return pose((-245,82),.58,[(-280,10),(-215,10)],[(-185,32),(-172,49+tap)],head_tilt=.13),"tightens railing shoe"
    if t<11.0:
        u=_u(t,8.4,10.3);return pose((-245,_l(82,160,u)),_l(.58,.04,u),[(-280,10),(-215,10)],[_v((-185,32),(-240,170),u),_v((-172,49),(-188,204),u)],head_tilt=.10),"looks toward cracking board"
    if t<13.8:
        return walk(_l(-245,-140,_u(t,11.0,13.8)),t,energy=.9,stride=126),"runs to the anchor"
    if t<16.1:
        q=_u(t,14.5,15.25)
        return pose((-140,125),-.2,[(-190,10),(-100,10)],[(-90,188),(-70+30*sin(pi*q),195+40*sin(pi*q))],head_tilt=.1),"throws rope and braces"
    if t<21.6:
        q=.5+.5*sin((t-16.1)*2*pi/1.35);h=(-140-10*q,115+5*q)
        return pose(h,-.35,[(-192,10),(-107,10)],[(-99-8*q,181-4*q),(-77-8*q,181-4*q)],head_tilt=.07),"leans back through repeated planted pulls"
    if t<23.3:
        u=_u(t,21.6,23.3)
        return pose((-140,_l(120,160,u)),_l(-.35,.01,u),[(-192,10),(-107,10)],[(-110,180),(-80,188)],head_tilt=.04),"holds until traveler is safe"
    if t<24.8:
        q=sin(pi*_cl((t-23.3)/1.5))
        return pose((-140,160),.02,[(-165,10),(-115,10)],[(-155,165),_v((-105,180),(-65,210),q)],head_tilt=.1*q),"accepts the acknowledgment"
    if t<26.4:
        return walk(_l(-140,-245,_u(t,24.8,26.4)),t,face=-1,energy=.45,stride=118),"returns for spare board"
    if t<32.5:
        u,down,by,hy,lean=_carry(t);x=_l(-245,-95,u);bx=_l(-220,-40,u)
        feet=[(x-30,10),(x+25,10)]
        if 27.3<=t<30.6:
            w=walk(x,t,energy=.4,stride=110);feet=[w["ankle_l"],w["ankle_r"]]
        return pose((x,hy+5*down),lean,feet,[(bx+4,by+9),(bx+25,by+9)],head_tilt=.1),"shares the weight and lowers far end"
    if t<35.4:
        u=_u(t,32.5,34.6);return pose((-95,_l(70,160,u)),_l(.8,.02,u),[(-125,10),(-70,10)],[_v((-36,-8),(-110,175),u),_v((-15,-8),(-55,188),u)],head_tilt=.06),"checks the traveler's repair"
    x=_l(-95,325,_u(t,35.4,40));return walk(x,t,energy=.62,stride=140),"crosses together"

def _camera(t,shot):
    if shot==0:return Camera(cx=-150+40*_u(t,0,4.4),scale=1.28,sy=1320)
    if shot==1:return Camera(cx=-218,scale=2.35,sy=1280)
    if shot==2:return Camera(cx=55+20*_u(t,8.4,12.4),scale=1.85,sy=1180)
    if shot==3:return Camera(cx=-15,scale=1.65,sy=1180)
    if shot==4:return Camera(cx=-12,scale=1.76,sy=1205)
    if shot==5:return Camera(cx=-75-105*_u(t,24.8,26.4),scale=2.22,sy=1450)
    if shot==6:return Camera(cx=-110+170*_u(t,27.3,30.6),scale=1.90,sy=1320)
    if shot==7:return Camera(cx=13+58*_u(t,35.4,36.4),scale=2.05,sy=1270)
    return Camera(cx=95+245*_u(t,36.4,40),scale=1.62,sy=1280)

def _costume(c,cam,p,traveler=False):
    h=p["hip"];ch=p["chest"]
    if traveler:
        x=h[0]-24;y=h[1]+17
        c.wpoly(cam,[(x-18,y+38),(x+12,y+38),(x+16,y-3),(x-18,y-9)],(60,76,90),1.65)
        c.wl(cam,(ch[0]+13,ch[1]-2),(x-8,y+8),5,(180,137,87),3.1)
        n=p["neck"]
        c.wpoly(cam,[(n[0]-9,n[1]+4),(n[0]+10,n[1]+4),(n[0]+19,n[1]-25),(n[0]+6,n[1]-21)],GOLD,3.25)
    else:
        c.wr(cam,h[0]-17,h[1]-8,33,12,(43,86,96),3.1)
        c.wr(cam,h[0]-17,h[1]-30,19,25,(48,103,116),3.12)

def _metrics(c,cam,name,p,active=True):
    intended=p["_meta"].get("intended",{})
    for k,target in intended.items():
        c.meta["contacts"].append(dict(actor=name,joint=k,target=target,actual=p[k],error=hypot(p[k][0]-target[0],p[k][1]-target[1])))
    coords=[cam.p(v) for k,v in p.items() if k!="_meta"]
    xs=[q[0] for q in coords];ys=[q[1] for q in coords]
    c.meta["actors"][name]={"head":p["head"],"hip":p["hip"],"feet":[p["ankle_l"],p["ankle_r"]],"hands":[p["wrist_l"],p["wrist_r"]],"stance_contacts":p["_meta"].get("contacts",[]),"screen_bounds":[min(xs)-28*cam.scale,min(ys)-28*cam.scale,max(xs)+28*cam.scale,max(ys)+12*cam.scale],"principal":active}
    c.meta["max_reach_error"]=max(c.meta.get("max_reach_error",0),max(p["_meta"]["reach_errors"].values()))

def frame(t):
    t=max(0.,min(DURATION-1/FPS,float(t)));sh=_shot(t);cam=_camera(t,sh);c=Canvas()
    warm=_u(t,32.5,39.4)
    c.meta={"episode":ID,"time":t,"shot":sh,"action":"","actors":{},"contacts":[],"bridge_gap":[35,235],"repaired":t>=32.5,"water_level":-315}
    sky(c,t,palette="night",sun=warm*.78,camera_x=cam.cx)
    _bridge(c,cam,t,warm)
    r,ra=_repairer(t);v,va=_traveler(t)
    # Shared board is under both hands during transport, then sits on the existing structure.
    if 26.4<=t<32.5:
        u,d,by,hy,lean=_carry(t)
        _plank(c,cam,_l(-220,-40,u),by,310,0,2.6)
        c.meta["carried_plank"]={"left":_l(-220,-40,u),"bottom":by,"right":_l(-220,-40,u)+310,"grip_height_error":max(abs(p[k][1]-(by+9)) for p in [r,v] for k in ["wrist_l","wrist_r"])}
    if 32.5<=t<34.3:
        q=_latch(t);p=v["wrist_l"]
        c.meta["latch"]={"target":q,"hand":p,"contact_error":hypot(p[0]-q[0],p[1]-q[1])}
    # Rope endpoint uses the actual rig wrist, never a separately animated approximation.
    if 13.8<=t<23.5:
        anchor=(-190,87);grip=r["wrist_r"];_rope(c,cam,[anchor,(-164,105),r["wrist_l"],grip],2.6)
        q=_u(t,14.7,15.7);dest=v["wrist_r"]
        attached=15.7<=t<22.7
        end=_v(grip,dest,q)
        sag=55*(1-q) if t<15.7 else 5
        if t>=22.7:
            release=_u(t,22.7,23.5);last=_traveler(22.7)[0]["wrist_r"]
            end=_v(last,(-45,12),release);sag=5+55*release
        line=[]
        for i in range(22):
            u=i/21;p=_v(grip,end,u)
            line.append((p[0],p[1]+sin(pi*u)*(90*(1-q))-sag*sin(pi*u)))
        _rope(c,cam,line,2.65)
        c.meta["rope"]={"anchor":anchor,"repairer_grip":grip,"traveler_grip":dest,"attached":attached,"end_error":hypot(end[0]-dest[0],end[1]-dest[1]) if attached else None}
    draw_actor(c,cam,r,WHITE,TEAL,z=2,shadow=t<11 or t>23)
    _costume(c,cam,r)
    draw_actor(c,cam,v,GRAY,GOLD,z=2.3,shadow=t<11.2 or t>23.3)
    _costume(c,cam,v,True)
    if t<8.4:
        hand=r["wrist_r"];bolt=(-175,18)
        c.wl(cam,hand,bolt,6,(174,191,195),3.6)
        c.wd(cam,*bolt,7,(71,97,110),3.6,n=16)
        c.wl(cam,(-181,17),(-169,19),3,(198,214,217),3.7)
    elif t<13.7:
        hand=r["wrist_r"];c.wl(cam,hand,(hand[0]+12,hand[1]-42),6,(168,189,196),3.5)
    else:
        # Ballistic tool fall, followed by a persistent prop on the bridge.
        start=_repairer(13.699)[0]["wrist_r"];u=_cl((t-13.7)/.55)
        center=(_l(start[0]+6,-155,u),(start[1]-21)*(1-u*u)+10*u*u)
        angle=(.7+6*(t-13.7)) if u<1 else 0
        a=(center[0]-21*cos(angle),center[1]-21*sin(angle));b=(center[0]+22*cos(angle),center[1]+22*sin(angle))
        c.wl(cam,a,b,6,(130,158,171),1.4)
        c.wd(cam,*a,7,(102,132,146),1.45,n=16)
    if 11.15<t<11.85:
        dust(c,cam,(135,0),t-11.15,amount=.35,z=3.7)
    if t<34.5:rain(c,t,intensity=.22*(1-_u(t,29,34.5)),wind=.4,z=6)
    if t<3.3:
        c.text(TITLE,540,205,47,(227,238,239),z=10)
        c.text("AN ORIGINAL SHORT",540,270,23,(122,155,173),z=10)
    if t>37.15:
        c.text("WE GET FURTHER TOGETHER.",540,230,39,(244,232,202),z=10)
    c.meta["action"]=ra+" / "+va
    # Only the repair close-up intentionally lets the passing traveler leave the frame.
    _metrics(c,cam,"repairer",r,active=sh!=2)
    _metrics(c,cam,"traveler",v,active=sh!=1)
    return c

