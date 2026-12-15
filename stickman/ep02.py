"""EP02: two rowers discover a shared rhythm; all props and poses are native geometry."""
from math import sin, cos, pi, hypot, exp
from .art import Canvas, Camera
from .rig import pose, transform_pose, draw_actor
from .world import sky, water

ID="ep02"
TITLE="FIND THE RHYTHM"
DURATION=40.0
FPS=30
PERIOD=1.35
TAPS=[14.6,15.95,17.3,18.65]
SHOTS=[
    dict(start=0.,end=4.5,purpose="One boat, two conflicting tempos, a closed canal lock"),
    dict(start=4.5,end=8.6,purpose="Opposing strokes visibly roll and stall the hull"),
    dict(start=8.6,end=12.5,purpose="Wet blades, frustrated bodies, no useful progress"),
    dict(start=12.5,end=17.,purpose="One rower stops forcing and taps the gunwale"),
    dict(start=17.,end=20.3,purpose="The second rower listens and answers the beat"),
    dict(start=20.3,end=26.,purpose="Matching catches become a smooth accelerating drive"),
    dict(start=26.,end=31.,purpose="The coordinated boat passes the rising lock gate"),
    dict(start=31.,end=35.7,purpose="Last strong strokes carry them into open water"),
    dict(start=35.7,end=40.,purpose="Lift the blades, coast, and share a small salute"),
]
_events=[
    {"time":.7,"type":"oar","strength":.55,"pan":-.4},
    {"time":1.22,"type":"oar","strength":.72,"pan":.4},
    {"time":2.15,"type":"splash","strength":.66,"pan":-.4},
    {"time":3.0,"type":"wood","strength":.5,"pan":.1},
    {"time":4.55,"type":"oar","strength":.72,"pan":-.3},
    {"time":5.1,"type":"splash","strength":.72,"pan":.4},
    {"time":6.0,"type":"oar","strength":.75,"pan":-.3},
    {"time":7.6,"type":"wood","strength":.62,"pan":0},
    {"time":8.8,"type":"splash","strength":.72,"pan":.4},
    {"time":10.3,"type":"oar","strength":.7,"pan":-.3},
    {"time":11.45,"type":"wood","strength":.4,"pan":0},
    {"time":17.0,"type":"metal","strength":.3,"pan":.7},
    {"time":23.8,"type":"bell","strength":.25,"pan":.7},
    {"time":27.8,"type":"rumble","strength":.3,"pan":.5},
    {"time":37.0,"type":"cloth","strength":.3,"pan":0},
    {"time":37.65,"type":"chime","strength":.3,"pan":0},
]
_events = [event for event in _events if event["type"]!="oar"]
for _period,_offset,_pan in [(1.38,0.,-.35),(1.02,.48,.35)]:
    for _n in range(13):
        _time=(_n+.10-_offset)*_period
        if 0<=_time<11:
            _events.append({"time":_time,"type":"oar","strength":.53+.1*(_n%3),"pan":_pan})
_events += [{"time":t,"type":"tap","strength":.46 if t<17 else .58,"pan":-.3} for t in TAPS]
_events += [{"time":20+i*PERIOD+.10*PERIOD,"type":"oar","strength":min(.82,.48+i*.035),"pan":0} for i in range(11)]
_events += [{"time":20+i*PERIOD+.55*PERIOD,"type":"splash","strength":.25,"pan":.12} for i in range(11)]
AUDIO={"mood":"water, brushed bass pulse and spare marimba; clashing accents resolve into an exact 1.35 second shared rowing pulse, luminous dawn ending",
       "quiet":[(12.5,14.4)],"build":[(20.,29.5)],"events":sorted(_events,key=lambda e:e["time"])}
WHITE=(236,247,249)
GRAY=(160,177,195)
TEAL=(83,212,213)
GOLD=(238,171,89)
INK=(8,19,31)

def _cl(x):return max(0.,min(1.,x))
def _e(x):
    x=_cl(x);return x*x*(3-2*x)
def _u(t,a,b):return _e((t-a)/(b-a))
def _l(a,b,u):return a+(b-a)*u
def _v(a,b,u):return (_l(a[0],b[0],u),_l(a[1],b[1],u))
def _col(a,b,u):return tuple(round(_l(x,y,u)) for x,y in zip(a,b))
def _shot(t):return next((i for i,s in enumerate(SHOTS) if s["start"]<=t<s["end"]),8)
def _tr(p,b):
    x,y=p;co,si=cos(b["roll"]),sin(b["roll"])
    return (b["x"]+co*x-si*y,b["y"]+si*x+co*y)
def _ww(c,cam,b,pts,col,z=0):c.wpoly(cam,[_tr(p,b) for p in pts],col,z)
def _line(c,cam,b,a,d,w,col,z=0):c.wl(cam,_tr(a,b),_tr(d,b),w,col,z)
def _disc(c,cam,b,p,r,col,z=0):c.wd(cam,*_tr(p,b),r,col,z)
def _ellipse(c,cam,p,rx,ry,col,z=0):
    x,y=cam.p(p);c.ellipse(x,y,rx*cam.scale,ry*cam.scale,col,z)

def _boat_state(t):
    if t<11:
        x=22*sin(t*.8)+8*sin(t*2.7);roll=.064*sin(t*2.8)+.024*sin(t*1.3);speed=0
    elif t<13:
        q=_u(t,11,13);x=(22*sin(8.8)+8*sin(29.7))*(1-q);roll=(.064*sin(30.8)+.024*sin(14.3))*(1-q);speed=0
    elif t<20:
        x=0;roll=.005*sin(t*2);speed=0
    elif t<34.85:
        s=t-20;x=100*(s-3*(1-exp(-s/3)));speed=100*(1-exp(-s/3))
        roll=.012*sin(2*pi*s/PERIOD)+.004*sin(t*2.2)
    else:
        d=t-34.85;x=100*(14.85-3*(1-exp(-14.85/3)))+100*d-6*d*d;speed=max(0,100-12*d)
        roll=.007*sin(t*2.2)
    return {"x":x,"y":2.6*sin(t*1.8),"roll":roll,"speed":speed}

def _cycle(p,pivot):
    # Projection of a feathered oar: enter, power, exit, recover.
    # The handle is always exactly opposite the blade through its fixed oarlock.
    p=p%1
    if p<.10:
        u=_e(p/.10);bx=pivot[0]+200;by=_l(50,-38,u);lean=-.32;stage="catch"
    elif p<.55:
        u=_e((p-.10)/.45);bx=pivot[0]+_l(200,-200,u);by=-38-7*sin(pi*u);lean=_l(-.32,.48,u);stage="power"
    elif p<.66:
        u=_e((p-.55)/.11);bx=pivot[0]-200;by=_l(-38,50,u);lean=.48;stage="release"
    else:
        u=_e((p-.66)/.34);bx=pivot[0]+_l(-200,200,u);by=50+12*sin(pi*u);lean=_l(.48,-.32,u);stage="recover"
    return (bx,by),lean,stage

def _rowing(t,seat,which):
    pivot=(seat+20,65)
    parked=(pivot[0]-200,45)
    if t<11:
        phase=(t/(1.38 if which==0 else 1.02)+(0 if which==0 else .48))%1
        blade,lean,stage=_cycle(phase,pivot)
    elif t<13:
        phase=(11/(1.38 if which==0 else 1.02)+(0 if which==0 else .48))%1
        start,ln,_=_cycle(phase,pivot);q=_u(t,11,13)
        blade=_v(start,parked,q);lean=_l(ln,.23,q);stage="stopping"
    elif t<19.25:
        blade=parked;lean=.23;phase=None;stage="listening"
    elif t<20:
        q=_u(t,19.25,20);blade=_v(parked,(pivot[0]+200,50),q);lean=_l(.23,-.32,q);phase=None;stage="sets for shared catch"
    elif t<34.85:
        phase=((t-20)/PERIOD)%1;blade,lean,stage=_cycle(phase,pivot)
    else:
        q=_u(t,34.85,36);blade=_v((pivot[0]+200,50),parked,q);lean=_l(-.32,.23,q);phase=None;stage="coasting"
    handle=(pivot[0]-(blade[0]-pivot[0])*.32,pivot[1]-(blade[1]-pivot[1])*.32)
    # Left hand is twelve world units nearer the oarlock along the shaft.
    d=hypot(pivot[0]-handle[0],pivot[1]-handle[1])
    inner=(handle[0]+12*(pivot[0]-handle[0])/d,handle[1]+12*(pivot[1]-handle[1])/d)
    hands=[inner,handle]
    head_tilt=-.07 if which==0 else .07
    tapping=False
    if 13<=t<19.25:
        hands[1]=(seat+35,135)
        beats=TAPS if which==0 else TAPS[2:]
        for bt in beats:
            dt=t-bt
            if -.22<=dt<0:
                hands[1]=(seat+35,_l(158,72,_e((dt+.22)/.22)));tapping=abs(dt)<1/30;break
            if 0<=dt<.25:
                hands[1]=(seat+35,_l(72,135,_e(dt/.25)));tapping=dt<1/30;break
        head_tilt=(-.12 if which else .08)*(.65+.35*sin(t*2))
        stage="taps steady beat" if which==0 else ("answers beat" if t>=17.08 else "listens to partner")
    if 36.2<=t<38.8:
        q=_u(t,36.2,37.0)*(1-_u(t,37.8,38.8))
        k=1 if which==0 else 0
        hands[k]=_v(hands[k],(0,211),q)
        head_tilt=(.14 if which==0 else -.14)*q
        stage="shared small salute"
    p=pose((seat,106),lean,[(seat+42,18),(seat+94,18)],hands,head_tilt=head_tilt,face=1)
    return {"pose":p,"pivot":pivot,"blade":blade,"handle":handle,"inner":inner,"stage":stage,"phase":phase,"tapping":tapping,"seat":seat}

def _banks(c,cam,t,b,warm):
    # Receding warehouses, towpath fixtures and reeds are built from original native forms.
    for i,x in enumerate(range(-900,2500,240)):
        h=310+(i%3)*65
        c.wr(cam,x,90,185,h,_col((25,44,60),(74,91,92),warm*.65),-5)
        c.wpoly(cam,[(x-9,90+h),(x+90,150+h),(x+194,90+h)],_col((18,33,48),(65,75,77),warm*.6),-4.9)
        c.wr(cam,x+130,h+112,23,73,(30,45,56),-5)
        for xx in [x+28,x+111]:
            for yy in [130,235,330]:
                if yy+42>h+90:continue
                c.wr(cam,xx,yy,34,49,(21,38,53),-4.8)
                if (i+yy)%3:
                    c.wr(cam,xx+5,yy+5,24,39,_col((143,121,82),(170,159,118),warm),-4.7)
                    c.wl(cam,(xx+17,yy+5),(xx+17,yy+44),2,(50,68,76),-4.6)
    c.wr(cam,-2000,55,6000,55,_col((33,62,76),(75,99,102),warm*.6),-3)
    c.wl(cam,(-2000,110),(4000,110),5,(104,127,133),-2.9)
    for x in range(-900,2700,150):
        c.wr(cam,x,110,9,65,(35,55,69),-2.8)
        c.wl(cam,(x,165),(x+150,165),3,(49,71,82),-2.7)
    water(c,cam,t,y=-20,left=-3000,right=5000,warm=warm,z=-2.5)
    for x in range(-600,2400,210):
        c.wr(cam,x,-15,15,115,(50,72,81),-1.9)
        c.wr(cam,x-12,94,39,11,(89,108,108),-1.8)
        for j in range(4):
            c.wl(cam,(x-5-j*4,-46-j*15),(x+16+j*4,-46-j*15),1.5,(44,80,97),-1.7)
    for x in [-400,310,990,1560,1780,2120]:
        for j in range(9):
            yy=34+(j%3)*17
            c.wp(cam,[(x+j*9,-20),(x+j*8-4,yy),(x+j*10+11,yy+21)],2.3,_col((43,86,82),(81,122,94),warm*.6),-.9)
    # Rigid lock towers and a vertical lift gate: the opening has visible clearance.
    lift=390*_u(t,16.5,24.5)
    for x in [540,785]:
        c.wr(cam,x,-60,65,675,(41,61,75),-.8)
        c.wr(cam,x-7,599,79,25,(107,128,133),-.6)
        for yy in range(-40,600,72):
            c.wl(cam,(x,yy),(x+65,yy),2,(23,43,60),-.5)
        c.wr(cam,x+14,90,37,395,(23,43,58),-.4)
        c.wl(cam,(x+31,100),(x+31,485),3,(103,125,131),-.3)
    c.wr(cam,533,610,325,38,(50,75,91),-.5)
    c.wl(cam,(540,643),(850,643),4,(138,160,166),-.4)
    # Original gate panel, iron straps and working chain.
    c.wr(cam,600,-30+lift,182,275,(88,69,52),-.2)
    for x in range(606,780,28):
        c.wl(cam,(x,-26+lift),(x,239+lift),2,(50,50,48),-.1)
    for yy in [5,96,195]:
        c.wr(cam,600,yy+lift,182,10,(78,95,102),0)
        for xx in range(612,780,33):c.wd(cam,xx,yy+5+lift,2.6,(146,159,160),.1,n=12)
    for x in [620,762]:
        for yy in range(int(251+lift),611,13):
            c.wl(cam,(x,yy),(x+3,yy+9),2,(140,158,162),.1)
    lamp=(239,103,75) if lift<335 else (131,218,157)
    c.wd(cam,810,535,12,(13,31,45),.2);c.wd(cam,810,535,8,lamp,.3)
    xx,yy=cam.p((692,577))
    if 100<=xx<=980 and 40<=yy<=1880:c.text("LOCK 03",xx,yy,29,(189,206,209),z=.4)
    # Turbulent exit is strongest during the passage, then disperses into wake.
    q=_u(t,23,27)*(1-_u(t,30.2,33))
    if q>0:
        for i in range(22):
            x=775+i*14+25*sin(t*2+i);y=-25-i%4*17+4*sin(t*5+i)
            c.wl(cam,(x-12,y),(x+14+q*10,y),1.5+q,(118,175,187),-.4)
    # Floating mooring buoy, a detail that makes the earlier lack of progress readable.
    buoyx=-330
    c.wl(cam,(buoyx,-20),(buoyx,-63),2,(68,94,102),-.7)
    c.wd(cam,buoyx,-12+2*sin(t*1.9),12,(173,129,77),-.6)
    c.meta["lock"]={"lift":lift,"bottom":-30+lift,"body_clearance":-30+lift-270,"boat_center_x":b["x"]}

def _boat_back(c,cam,b,warm):
    _ellipse(c,cam,(b["x"],-24),295,17,(20,56,75),-.5)
    _ww(c,cam,b,[(-305,59),(-252,-58),(232,-58),(310,55),(276,78),(-285,78)],(9,24,37),.7)
    _ww(c,cam,b,[(-292,59),(-244,-46),(225,-46),(296,55),(270,67),(-280,67)],_col((89,61,45),(126,89,54),warm*.5),.8)
    _ww(c,cam,b,[(-277,66),(-224,14),(219,14),(274,66)],(35,56,69),1.0)
    for x in range(-220,240,46):
        _line(c,cam,b,(x,15),(x+20,59),2,(67,80,83),1.1)
    for seat in [-115,115]:
        _ww(c,cam,b,[(seat-35,96),(seat+38,96),(seat+38,105),(seat-35,105)],(151,107,65),1.4)
        for sx in [seat-22,seat+27]:
            _line(c,cam,b,(sx,20),(sx,98),7,(64,66,61),1.2)
    _line(c,cam,b,(-281,68),(278,68),8,(184,136,80),1.5)
    for sx in [-95,135]:
        _disc(c,cam,b,(sx,65),10,(153,172,177),2.0)
        _disc(c,cam,b,(sx,65),5,(31,49,61),2.1)

def _boat_front(c,cam,b,warm):
    _ww(c,cam,b,[(-292,48),(-244,-46),(225,-46),(296,47),(270,58),(-275,58)],_col((99,63,42),(138,92,52),warm*.5),4)
    for yy in [-26,-3,22]:
        _line(c,cam,b,(-247+int((yy+26)*-.5),yy),(232+int((yy+26)*.8),yy),1.8,(63,50,42),4.1)
    _line(c,cam,b,(-280,59),(278,59),7,(206,158,93),4.2)
    for x in range(-220,250,62):_disc(c,cam,b,(x,39),3.1,(201,161,105),4.3)
    _line(c,cam,b,(282,52),(307,60),5,(163,184,188),4.4)
    _disc(c,cam,b,(305,61),8,(37,66,80),4.5)

def _oar(c,cam,b,d,accent,front=False):
    blade,handle,pivot=d["blade"],d["handle"],d["pivot"]
    dep=4.65 if front else 1.75
    end=_v(handle,blade,1.04)
    _line(c,cam,b,handle,end,10,(12,28,40),dep)
    _line(c,cam,b,handle,end,6,(174,128,77),dep+.01)
    vx,vy=blade[0]-pivot[0],blade[1]-pivot[1];ln=hypot(vx,vy);ux,uy=vx/ln,vy/ln;nx,ny=-uy,ux
    wide=10 if d["stage"] in ("power","catch") else 5.4
    pts=[(blade[0]+ux*a+nx*w,blade[1]+uy*a+ny*w) for a,w in [(-18,-wide),(26,-wide),(36,0),(26,wide),(-18,wide)]]
    _ww(c,cam,b,pts,(14,34,45),dep+.02)
    pts=[(blade[0]+ux*a+nx*w,blade[1]+uy*a+ny*w) for a,w in [(-15,-wide+2),(25,-wide+2),(31,0),(25,wide-2),(-15,wide-2)]]
    _ww(c,cam,b,pts,accent,dep+.03)
    # Hand sleeves are redrawn above the near oar only at actual wrist contacts.
    if front:
        p=d["world_pose"]
        for k in ["wrist_l","wrist_r"]:
            if (13<=c.meta["time"]<19.25 and k=="wrist_r") or (36.2<=c.meta["time"]<38.8 and k=="wrist_l"):continue
            c.wd(cam,*p[k],7.5,GRAY,dep+.08,n=20)

def _spray(c,cam,b,d,t,which):
    bp=_tr(d["blade"],b);phase=d["phase"]
    submerged=bp[1]<-17
    if phase is not None and (submerged or .55<=phase<.71):
        for k in range(6):
            age=(phase-.10)*PERIOD if phase>=.10 else phase*PERIOD
            x=bp[0]+(k-2.5)*8+sin(t*8+k)*6
            y=-18+sin(k*2.1+t*9)*6+(12+4*k)*max(0,sin(pi*_cl(age/.7)))
            c.wd(cam,x,y,1.7+(k%2),(134,199,213),5,n=10)
        _ellipse(c,cam,(bp[0],-20),25+12*sin(pi*phase)**2,3.2,(90,159,181),4.8)
    return submerged,bp

def _camera(t,sh,b):
    if sh==0:return Camera(cx=b["x"]+190,scale=.98,sy=1370)
    if sh==1:return Camera(cx=b["x"]+20,scale=1.42,sy=1280)
    if sh==2:return Camera(cx=b["x"]+20,cy=-10,scale=1.42,sy=1280)
    if sh==3:return Camera(cx=b["x"]+27,scale=1.98,sy=1270)
    if sh==4:
        q=_u(t,18.8,19.25)
        return Camera(cx=b["x"]+_l(2,20,q),scale=_l(1.77,1.42,q),sy=1270)
    if sh==5:return Camera(cx=b["x"]+20,scale=1.42,sy=1280)
    if sh==6:return Camera(cx=b["x"]+58,scale=1.31,sy=1260)
    if sh==7:return Camera(cx=b["x"]+20,scale=1.42,sy=1280)
    return Camera(cx=b["x"]+100,scale=1.21,sy=1250)

def _metrics(c,cam,name,p,d,b):
    intended=p["_meta"]["intended"]
    for key,target in intended.items():
        c.meta["contacts"].append({"actor":name,"joint":key,"target":target,"actual":p[key],"error":hypot(p[key][0]-target[0],p[key][1]-target[1])})
    ps=[cam.p(v) for k,v in p.items() if k!="_meta"];xs=[q[0] for q in ps];ys=[q[1] for q in ps]
    c.meta["actors"][name]={"head":p["head"],"hip":p["hip"],"hands":[p["wrist_l"],p["wrist_r"]],"feet":[p["ankle_l"],p["ankle_r"]],"screen_bounds":[min(xs)-28*cam.scale,min(ys)-28*cam.scale,max(xs)+28*cam.scale,max(ys)+12*cam.scale],"principal":True}
    c.meta["max_reach_error"]=max(c.meta.get("max_reach_error",0),max(p["_meta"]["reach_errors"].values()))
    actual_handle=_tr(d["handle"],b)
    # A free tapping/saluting hand is excluded; the other one remains on the shaft.
    active="wrist_r"
    target=actual_handle
    if 13<=c.meta["time"]<19.25 or (36.2<=c.meta["time"]<38.8 and name=="rower_a"):
        active="wrist_l";target=_tr(d["inner"],b)
    c.meta["oars"][name]={"pivot":_tr(d["pivot"],b),"blade":_tr(d["blade"],b),"handle":actual_handle,"phase":d["phase"],"stage":d["stage"],"grip_joint":active,"grip_error":hypot(p[active][0]-target[0],p[active][1]-target[1])}

def frame(t):
    t=max(0.,min(DURATION-1/FPS,float(t)));sh=_shot(t);b=_boat_state(t);cam=_camera(t,sh,b);c=Canvas();warm=_u(t,18.5,39)
    c.meta={"episode":ID,"time":t,"shot":sh,"action":"","actors":{},"contacts":[],"oars":{},"boat":dict(b),"sync":20<=t<34.85}
    sky(c,t,palette="night",sun=warm*.93,camera_x=cam.cx)
    _banks(c,cam,t,b,warm)
    # Surface trails expose wasted motion first, then a consistent directional wake.
    if t<12:
        for k in range(7):
            _ellipse(c,cam,(b["x"]+sin(t*.9+k)*75,-32-k*7),220+k*9,9+k*1.2,(38+k*3,81+k*3,106+k*3),-.4)
    elif t>20:
        for k in range(12):
            age=k*.12;x=b["x"]-260-k*(9+b["speed"]*.10)
            y=-31-(k%3)*7+3*sin(t*3-k)
            c.wl(cam,(x-23,y),(x+23,y),1.5,(67+k*3,129+k*2,155+k*2),-.3)
    _boat_back(c,cam,b,warm)
    a=_rowing(t,-115,0);d=_rowing(t,115,1)
    for each in [a,d]:
        each["world_pose"]=transform_pose(each["pose"],dx=b["x"],dy=b["y"],angle=b["roll"])
    _oar(c,cam,b,a,TEAL,False)
    draw_actor(c,cam,a["world_pose"],WHITE,TEAL,z=2.2,shadow=False)
    draw_actor(c,cam,d["world_pose"],GRAY,GOLD,z=2.4,shadow=False)
    # A small shoulder sash makes the gray partner identifiable through every pose.
    n=d["world_pose"]["neck"];ch=d["world_pose"]["chest"]
    c.wl(cam,(n[0]-7,n[1]),(ch[0]+18,ch[1]-28),7,GOLD,3.2)
    _boat_front(c,cam,b,warm)
    _oar(c,cam,b,d,GOLD,True)
    for i,each in enumerate([a,d]):
        sub,bp=_spray(c,cam,b,each,t,i)
        each["submerged"]=sub
    if t<3.3:
        c.text(TITLE,540,205,48,(230,240,243),z=10)
        c.text("AN ORIGINAL SHORT",540,270,23,(122,157,178),z=10)
    if t>37.6:c.text("ONE BOAT. ONE RHYTHM.",540,235,43,(245,234,202),z=10)
    c.meta["action"]=a["stage"]+" / "+d["stage"]
    _metrics(c,cam,"rower_a",a["world_pose"],a,b)
    _metrics(c,cam,"rower_b",d["world_pose"],d,b)
    c.meta["blade_water"]=[{"actor":name,"position":_tr(each["blade"],b),"submerged":each["submerged"]} for name,each in [("rower_a",a),("rower_b",d)]]
    if t>36.2:
        p,q=a["world_pose"]["wrist_r"],d["world_pose"]["wrist_l"]
        c.meta["salute_distance"]=hypot(p[0]-q[0],p[1]-q[1])
    return c

