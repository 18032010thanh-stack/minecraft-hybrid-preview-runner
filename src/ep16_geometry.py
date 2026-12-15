"""Original cliffside road and rolling rock, entirely planar Blender geometry.
Reuses EP01 full chain lengths and white/gray stroke identity; no external art.
"""
from math import sin,cos,pi,hypot,floor
from src.ep16 import S,R,ground,grade
from src.motion import FULL_CHAINS,HEAD_RADIUS,LINE_WIDTH,clamp
TOP=0;H=1920;W=1080
def shapes(f):
    out=[]
    def clip(p):
        for ax,b,sg in ((0,0,1),(0,W,-1),(1,0,1),(1,H,-1)):
            if not p:return []
            q=[];a=p[-1];ia=(a[ax]-b)*sg>=0
            for z in p:
                iz=(z[ax]-b)*sg>=0
                if ia!=iz:
                    u=(b-a[ax])/(z[ax]-a[ax]);q.append(tuple(x+(y-x)*u for x,y in zip(a,z)))
                if iz:q.append(z)
                a=z;ia=iz
            p=q
        return p
    def poly(p,c,z):
        p=clip(p)
        if len(p)>=3:out.append((p,tuple(int(clamp(x,0,255)) for x in c),z))
    def rect(x,y,w,h,c,z):poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],c,z)
    def disc(x,y,r,c,z,n=48):poly([(x+r*cos(i*2*pi/n),y+r*sin(i*2*pi/n)) for i in range(n)],c,z)
    def line(a,b,w,c,z):
        dx=b[0]-a[0];dy=b[1]-a[1];d=hypot(dx,dy)
        if d<1e-7:return
        x=-dy/d*w/2;y=dx/d*w/2
        poly([(a[0]+x,a[1]+y),(b[0]+x,b[1]+y),(b[0]-x,b[1]-y),(a[0]-x,a[1]-y)],c,z)
    def path(p,w,c,z):
        for a,b in zip(p,p[1:]):line(a,b,w,c,z)
        for a in p:disc(*a,w/2,c,z+.0001,20)
    def mix(a,b,t):return tuple(x+(y-x)*t for x,y in zip(a,b))
    t=f['time'];d=f['dawn'];camx,camy=f['camera'];pr=f['project']
    # Layered twilight sky; restrained gradients and muted warm dawn.
    for j in range(60):
        q=j/59;h=q*q
        night=mix((8,12,22),(47,54,66),h);day=mix((17,27,43),(141,108,77),h)
        rect(0,j*32,W,32,mix(night,day,d),-4)
    sunx=850-camx*.046;suny=1100-220*d
    for j in range(9,0,-1):
        rr=55+j*18;col=mix((34,39,52),(95+3*(9-j),77+3*(9-j),63+2*(9-j)),d)
        disc(sunx,suny,rr,col,-3.8+(9-j)*.001,72)
    disc(sunx,suny,65,mix((91,97,113),(243,191,119),d),-3.7,90)
    # Stable world-keyed ridges at three different parallax depths.
    for layer,(base,amp,period,par,night,day) in enumerate([
        (1060,125,520,.13,(30,40,56),(66,75,90)),
        (1160,160,370,.31,(24,31,44),(52,56,68)),
        (1260,132,245,.55,(18,24,35),(38,41,51))]):
        offset=camx*par;start=floor((offset-80)/70)*70;pts=[]
        for i in range(20):
            wx=start+i*70;x=wx-offset
            y=base-amp*(.5+.32*sin(wx/period*2*pi+layer)+.18*sin(wx/97+layer*1.7))
            pts.append((x,y))
        poly(pts+[(pts[-1][0],1920),(pts[0][0],1920)],mix(night,day,d),-3+layer*.25)
        for i in range(len(pts)-1):
            a,b=pts[i:i+2]
            if i%3==0:poly([a,b,(b[0]-18,b[1]+125),(a[0]-8,a[1]+150)],mix(night,mix(day,(18,23,33),.6),d),-2.99+layer*.25)
    # Road grade from the exact same world ground function as the feet.
    worldleft=camx-665/S;worldright=camx+(1080-665)/S
    road=[pr((worldleft+(worldright-worldleft)*i/32,ground(worldleft+(worldright-worldleft)*i/32))) for i in range(33)]
    poly(road+[(1080,1920),(0,1920)],mix((26,29,36),(52,48,43),d),-.9)
    for j,(h,col1,col2) in enumerate([(24,(42,44,51),(81,70,56)),(62,(33,36,44),(65,57,49)),(145,(22,25,33),(44,40,38)),(255,(16,20,28),(31,31,32))]):
        edge=[(x,y+h) for x,y in road]
        poly(edge+[(1080,1920),(0,1920)],mix(col1,col2,d),-.88+j*.02)
    path(road,5,mix((91,96,104),(154,124,87),d),-.65)
    # Anchored strata and gravel, not screen-space swimming noise.
    start=floor(worldleft/82)-1
    for i in range(start,start+15):
        wx=i*82;gx,gy=pr((wx,ground(wx)));r=13+7*sin(i*2.71)
        poly([(gx-r,gy+6),(gx+r*.4,gy+3),(gx+r,gy+12),(gx-r*.7,gy+17)],mix((55,60,68),(103,84,62),d),-.6)
        line((gx-33,gy+83+12*sin(i)),(gx+45,gy+121+16*sin(i+1)),4,mix((61,62,69),(110,90,68),d),-.59)
        line((gx-10,gy+190),(gx+51,gy+228),3,mix((40,43,52),(78,66,55),d),-.58)
    # Boulder contact shadow follows slope. Rotating, faceted original stone.
    x,y=f['stone'];r=R*S;anchor=f['anchor'];gx,gy=pr((anchor,ground(anchor)))
    poly([(gx+122*cos(i*pi/24),gy+10*sin(i*pi/24)+3) for i in range(48)],(15,18,22),-.3)
    disc(x,y,r+3,mix((34,39,48),(57,49,41),d),.02,96)
    disc(x,y,r,mix((92,96,105),(128,109,84),d),.03,96)
    rot=f['rotation'];center=(x+22*cos(rot+.7),y+22*sin(rot+.7))
    for j in range(11):
        a=rot+j*2*pi/11;b=rot+(j+1)*2*pi/11
        p=(x+(r-3)*cos(a),y+(r-3)*sin(a));q=(x+(r-3)*cos(b),y+(r-3)*sin(b))
        k=.35+.30*cos((a+b)/2+2.1)+.16*sin(j*2.3)
        col=mix(mix((62,66,75),(130,135,142),k),mix((86,71,57),(177,150,110),k),d)
        poly([center,p,q],col,.04)
    for j in range(5):
        a=rot+j*2*pi/5+.17
        path([(x+.25*r*cos(a-.3),y+.25*r*sin(a-.3)),(x+.55*r*cos(a),y+.55*r*sin(a)),(x+.85*r*cos(a+.12),y+.85*r*sin(a+.12))],2.5,mix((48,52,61),(73,60,47),d),.05)
    # Same EP01 white silhouette; far arm/leg muted. Joint geometry is native Blender.
    p=f['points'];lw=LINE_WIDTH*S;white=(241,241,241);back=(181,188,197)
    for chain in (FULL_CHAINS[2],FULL_CHAINS[4]):path([p[k] for k in chain],lw,back,.15)
    for chain in (FULL_CHAINS[0],FULL_CHAINS[1],FULL_CHAINS[3],FULL_CHAINS[5]):path([p[k] for k in chain],lw,white,.25)
    disc(*p['head'],HEAD_RADIUS*S,white,.33,72)
    for k in ('l','r'):
        an=p['ankle_'+k];wx=f['world']['ankle_'+k][0];toe=pr((wx+13,f['world']['ankle_'+k][1]+13*grade(wx)))
        path([an,toe],13*S,back if k=='l' else white,.19 if k=='l' else .32)
    # Controlled warm strain accent only in last ascent, not a neon wash.
    if f['state']=='ASCEND':
        for k in ('l','r'):
            e,w=p['elbow_'+k],p['wrist_'+k];path([w,((e[0]+w[0])/2,(e[1]+w[1])/2)],3.7*S,(163,52,63),.35)
    # Sparse dust glints keyed to ground and motion.
    for i in range(10):
        q=(t*1.35+i*.271)%1
        if f['grip']>.5 and f['state'] in ('PUSH','ASCEND','SETBACK'):
            wx=anchor-60-i*13-50*q;xx,yy=pr((wx,ground(wx)-5-30*q))
            disc(xx,yy,1.6+1.8*(1-q),mix((84,79,72),(144,119,85),d),.1,10)
    return out
