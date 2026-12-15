"""Original cliffside road and rolling rock, entirely planar Blender geometry.
Reuses EP01 full chain lengths and white/gray stroke identity; no external art.
"""
from math import sin,cos,pi,hypot,floor,exp
from src.ep16 import S,R,SCREEN_X,ground,grade,ease,PRIZE_AT
from src.motion import FULL_CHAINS,HEAD_RADIUS,LINE_WIDTH,clamp
TOP=0;H=1920;W=1080
# Fixed irregular Voronoi surface cells, clipped to the rolling collider.
# Distinct stone patches rotate with the rock, not a radial wheel pattern.
SITES=((-0.72,-0.38),(-0.26,-0.68),(0.31,-0.77),(0.70,-0.36),(-0.77,0.20),(-0.33,0.07),(0.17,-0.27),(0.52,0.22),(-0.39,0.59),(0.04,0.72),(0.34,0.39),(0.82,0.60),(0.02,0.13))
ROCK_TONES=(.34,.62,.75,.49,.27,.52,.68,.42,.22,.32,.46,.29,.58)
def rock_cells():
    rim=[(cos(i*2*pi/96),sin(i*2*pi/96)) for i in range(96)]
    cells=[]
    for j,(a,b) in enumerate(SITES):
        poly=rim[:]
        for k,(c,d) in enumerate(SITES):
            if k==j:continue
            nx,ny=c-a,d-b;lim=(c*c+d*d-a*a-b*b)/2
            q=[];prev=poly[-1];pv=lim-nx*prev[0]-ny*prev[1]
            for pt in poly:
                cv=lim-nx*pt[0]-ny*pt[1]
                if (pv>=0)!=(cv>=0):
                    u=pv/(pv-cv);q.append((prev[0]+u*(pt[0]-prev[0]),prev[1]+u*(pt[1]-prev[1])))
                if cv>=0:q.append(pt)
                prev=pt;pv=cv
            poly=q
            if not poly:break
        cells.append(poly)
    return cells
ROCK_CELLS=rock_cells()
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
        if len(p)>=3:
            c=tuple(int(clamp(x,0,255)) for x in c)
            if -.95<=z<=-.4:
                # Continuous shading down the cliff face, not a hard black band.
                c=tuple(tuple(int(v*(1-.57*clamp((y-1450)/470))) for v in c) for x,y in p)
            out.append((p,c,z))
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
    # Art direction R04: teal-blue twilight -> bruised crimson setback ->
    # radiant amber summit. Every layer is Blender geometry, world keyed.
    storm=ease(17.9,20.0,t)*(1-ease(23.8,28.0,t))
    def mood(night,day,red=None):
        c=mix(night,day,d)
        return mix(c,red,storm) if red is not None else c
    def sample(stops,q):
        q=clamp(q)
        for (a,c),(b,z) in zip(stops,stops[1:]):
            if q<=b:return mix(c,z,(q-a)/(b-a))
        return stops[-1][1]
    night_sky=((0,(7,18,38)),(.27,(19,49,78)),(.48,(40,88,111)),(.65,(109,139,148)),(.82,(238,150,98)),(1,(107,79,79)))
    day_sky=((0,(20,26,54)),(.25,(68,66,108)),(.47,(156,98,119)),(.62,(246,152,101)),(.82,(255,208,133)),(1,(176,105,70)))
    red_sky=((0,(16,13,30)),(.27,(42,26,54)),(.5,(105,44,65)),(.7,(183,75,67)),(1,(102,41,51)))
    def sky(q):return mood(sample(night_sky,q),sample(day_sky,q),sample(red_sky,q))
    # A continuous per-corner sky color field: radial light is blended
    # with the LOCAL atmospheric gradient, so there is no solid halo ring.
    sunx=790-.047*camx;suny=690-125*d+18*storm
    glow=mood((255,181,117),(255,219,148),(228,98,77))
    def sky_vertex(x,y):
        rr=hypot(x-sunx,y-suny)
        strength=.83*exp(-(max(0.,rr-118)/112)**2)
        return tuple(int(clamp(v,0,255)) for v in mix(sky(y/H),glow,strength))
    nx,ny=24,40
    table=[[sky_vertex(i*W/nx,j*H/ny) for i in range(nx+1)] for j in range(ny+1)]
    for j in range(ny):
        for i in range(nx):
            x=i*W/nx;y=j*H/ny;xx=(i+1)*W/nx;yy=(j+1)*H/ny
            out.append(([(x,y),(xx,y),(xx,yy),(x,yy)],(table[j][i],table[j][i+1],table[j+1][i+1],table[j+1][i]),-4))
    disc(sunx,suny,151,mood((255,215,171),(255,242,194),(231,118,91)),-3.86,128)
    # Long broken clouds are softly tinted toward the sun. They do not cover
    # the central character; offsets follow the world rather than the screen.
    for i,(wx,y,w,h) in enumerate(((190,425,250,24),(850,465,335,39),(470,585,190,23),(1170,525,220,29),(-90,710,360,44),(1360,350,275,21))):
        xx=((wx-camx*.085+180)%1560)-180
        top=[(xx+w*q,y-h*(.22+.65*sin(pi*q))*(.86+.14*sin(i*4+q*17))) for q in [k/16 for k in range(17)]]
        bot=[(xx+w*q,y+h*(.22+.26*sin(pi*q))) for q in [k/16 for k in range(16,-1,-1)]]
        c=mood((49,79,108),(115,79,111),(66,32,54))
        poly(top+bot,mix(sky(y/H),c,.43),-3.81+i*.0004)
        poly([(x,z+2.6*sin(pi*k/16)) for k,(x,z) in enumerate(bot)]+[(x,z) for x,z in reversed(bot)],mix(sky(y/H),mood((149,152,154),(253,181,123),(162,67,67)),.35),-3.80+i*.0004)
    # Four depth bands with irregular crags and facets. The distant layer
    # is light and desaturated; the near layer remains dark behind the hero.
    bands=[
        (1025,230,285,.10,(108,143,157),(187,139,133),(102,57,73)),
        (1125,278,230,.24,(66,110,132),(141,102,106),(79,44,62)),
        (1210,251,185,.43,(34,72,96),(89,71,86),(56,31,48)),
        (1315,238,155,.68,(18,40,61),(47,43,57),(34,23,39))]
    def noise(i,k):return .5+.5*sin(i*2.173+k*5.137+sin(i*.791+k)*2.04)
    for layer,(basey,amp,spacing,par,night,day,red) in enumerate(bands):
        offset=camx*par;first=floor((offset-2*spacing)/spacing)
        pts=[]
        for j in range(first,first+int(W/spacing)+7):
            wx=j*spacing;val=basey-amp*(.19+.80*noise(j,layer))
            pts.append((wx-offset,val))
            pts.append((wx+spacing*.43-offset,val+amp*(.26+.20*noise(j,layer+8))))
        z=-3.55+layer*.53
        col=mood(night,day,red)
        poly(pts+[(pts[-1][0],H),(pts[0][0],H)],col,z)
        for j in range(0,len(pts)-2,2):
            peak,valley,nxt=pts[j:j+3]
            dx=valley[0]-peak[0];dy=valley[1]-peak[1]
            low=(peak[0]-spacing*.16,peak[1]+amp*1.42)
            fold=(valley[0]+spacing*.14,basey+amp*.60)
            shadow=mix(col,mood((9,22,40),(34,27,47),(24,15,30)),.36+.08*layer)
            lit=mix(col,mood((165,181,181),(240,175,125),(172,76,75)),.26 if layer<2 else .19)
            poly([peak,valley,fold,low],shadow,z+.007)
            poly([peak,(peak[0]-spacing*.40,peak[1]+amp*.85),low],lit,z+.012)
            # Broken edge highlights; no uniform repeating neon outlines.
            if layer<2:
                u=(peak[0]+dx*.32,peak[1]+dy*.32)
                line(peak,u,2.5,lit,z+.016)
                if layer==0 and noise(j+first,9)>.33:
                    ridge=(peak[0]-spacing*.28,peak[1]+amp*.48)
                    poly([peak,u,(peak[0]-spacing*.06,peak[1]+amp*.31),ridge],mood((179,191,192),(242,200,166),(167,103,113)),z+.021)
    # The path is the top edge of a fractured cliff, not a highway. Its
    # contact line uses exactly the same ground and projection as the actor.
    worldleft=camx-SCREEN_X/S;worldright=camx+(W-SCREEN_X)/S
    road=[pr((worldleft+(worldright-worldleft)*i/48,ground(worldleft+(worldright-worldleft)*i/48))) for i in range(49)]
    earth=mood((24,36,49),(69,45,38),(37,24,36))
    poly(road+[(W,H),(0,H)],earth,-.93)
    # Offset lower cliff bands are irregular world-space strata.
    for j,(h,night,day,red) in enumerate([(26,(58,71,80),(122,82,53),(81,39,49)),(70,(44,54,66),(91,60,46),(62,31,45)),(165,(28,39,53),(63,43,40),(40,27,40)),(330,(15,25,39),(36,29,34),(25,20,32))]):
        edge=[(x,y+h+(10+j*7)*sin((worldleft+(worldright-worldleft)*i/48)/78+j*1.83)) for i,(x,y) in enumerate(road)]
        poly(edge+[(W,H),(0,H)],mood(night,day,red),-.90+j*.03)
    path(road,5.0,mood((122,173,185),(245,180,104),(225,115,98)),-.68)
    # Large fractured planes, tapering seams, and stable gravel at the lip.
    for i in range(floor(worldleft/100)-2,floor(worldright/100)+3):
        wx=i*100;gx,gy=pr((wx,ground(wx)));v=11+9*noise(i,14)
        c=mood((37,52,67),(95,63,46),(54,30,43))
        poly([(gx-48,gy+39),(gx+26,gy+30+v),(gx+57,gy+134+v),(gx-26,gy+192)],mix(earth,c,.72),-.58)
        poly([(gx-26,gy+192),(gx+57,gy+134+v),(gx+83,gy+291),(gx-38,gy+338)],mix(earth,c,.31),-.57)
        path([(gx-49,gy+43),(gx+24,gy+31+v),(gx+45,gy+99)],2.5,mood((75,95,108),(152,102,65),(107,53,56)),-.54)
        r=9+8*noise(i,18)
        poly([(gx-r,gy+8),(gx-r*.30,gy+2),(gx+r*.85,gy+6),(gx+r,gy+13),(gx-r*.4,gy+18)],mood((86,117,130),(181,125,76),(139,64,61)),-.53)
    # Boulder contact shadow follows slope. Rotating, faceted original stone.
    x,y=f['stone'];r=R*S;anchor=f['anchor'];gx,gy=pr((anchor,ground(anchor)))
    poly([(gx+122*cos(i*pi/24),gy+10*sin(i*pi/24)+3) for i in range(48)],(15,18,22),-.3)
    disc(x,y,r+4,mood((19,30,49),(64,44,34),(48,24,37)),.02,112)
    disc(x,y,r,mood((80,109,130),(158,116,79),(112,63,72)),.03,112)
    rot=f['rotation'];co,si=cos(rot),sin(rot)
    def rotate(p,scale=1.):
        a,b=p;return (x+r*scale*(a*co-b*si),y+r*scale*(a*si+b*co))
    for j,cell in enumerate(ROCK_CELLS):
        sx,sy=rotate(SITES[j]);light=clamp(.48+.30*(y-sy)/r+.14*(x-sx)/r)
        tone=clamp(ROCK_TONES[j]*.62+light*.38)
        col=mood(mix((31,49,70),(148,179,190),tone),mix((67,49,43),(231,179,113),tone),mix((46,25,45),(161,87,87),tone))
        poly([rotate(p,.992) for p in cell],col,.04)
    # A few short mineral veins, rotated together with the facet texture.
    for j,vein in enumerate([((-0.63,-0.36),(-0.39,-0.27),(-0.17,-0.39),(.10,-.28)),((-.42,.53),(-.18,.39),(.14,.51),(.28,.32)),((.45,-.47),(.55,-.14),(.43,.08))]):
        path([rotate(p) for p in vein],1.8,mix((52,56,65),(81,66,51),d),.052)
    # Grazing highlight reads as solid rock, not separate illuminated sectors.
    for j in range(10):
        ang=-2.55+j*.15;aa=(x+(r-3)*cos(ang),y+(r-3)*sin(ang));bb=(x+(r-3)*cos(ang+.14),y+(r-3)*sin(ang+.14))
        line(aa,bb,4.2,mood((238,205,153),(255,223,162),(240,137,110)),.06)
    # Same EP01 white silhouette; far arm/leg muted. Joint geometry is native Blender.
    p=f['points'];lw=LINE_WIDTH*S;white=mood((249,249,244),(255,245,217),(255,235,229));back=mood((157,190,203),(192,161,135),(184,137,143))
    # Thin deep silhouette outline prevents bright sky from swallowing limbs.
    for i,chain in enumerate(FULL_CHAINS):path([p[k] for k in chain],lw+7,(10,19,32),.105+i*.0002)
    disc(*p['head'],HEAD_RADIUS*S+4,(10,19,32),.29,72)
    for chain in (FULL_CHAINS[2],FULL_CHAINS[4]):path([p[k] for k in chain],lw,back,.15)
    for chain in (FULL_CHAINS[0],FULL_CHAINS[1],FULL_CHAINS[3],FULL_CHAINS[5]):path([p[k] for k in chain],lw,white,.25)
    disc(*p['head'],HEAD_RADIUS*S,white,.33,72)
    # Warm rim only on the source-facing edge of the head.
    rr=HEAD_RADIUS*S-1;hx,hy=p['head'];angles=[-1.55+i*.11 for i in range(14)]
    path([(hx+rr*cos(a),hy+rr*sin(a)) for a in angles],2.3,mood((186,224,226),(255,209,139),(255,155,131)),.345)
    for k in ('l','r'):
        an=p['ankle_'+k];wx=f['world']['ankle_'+k][0];toe=pr((wx+13,f['world']['ankle_'+k][1]+13*grade(wx)))
        path([an,toe],13*S,back if k=='l' else white,.19 if k=='l' else .32)
    # Controlled warm strain accent only in last ascent, not a neon wash.
    if f['state']=='ASCEND':
        for k in ('l','r'):
            e,w=p['elbow_'+k],p['wrist_'+k];path([w,((e[0]+w[0])/2,(e[1]+w[1])/2)],3.7*S,(163,52,63),.35)
    # Sparse dust glints keyed to ground and motion.
    for i in range(18):
        q=(t*1.35+i*.271)%1
        if f['grip']>.5 and f['state'] in ('PUSH','ASCEND','SETBACK'):
            wx=anchor-60-i*13-50*q;xx,yy=pr((wx,ground(wx)-5-30*q))
            disc(xx,yy,1.3+2.5*(1-q),mood((154,185,190),(242,177,96),(220,112,91)),.1,12)
            if i%3==0:line((xx-12*(1-q),yy+4),(xx,yy),1.7,mood((88,145,160),(189,115,69),(169,67,67)),.095)
    # Reward station, located in the adjacent lane behind the path. A gold
    # pressure plate at the finish powers the trophy lift. Fixed world anchors.
    def cup(gx,gy,k,z,lit=1.):
        gold=(255,196,76);bright=(255,239,161);dark=(153,88,30);mid=(218,139,38)
        def pp(points,c,depth=0.):poly([(gx+x*k,gy+y*k) for x,y in points],c,z+depth)
        def ln(a,b,w,c,depth=0.):line((gx+a[0]*k,gy+a[1]*k),(gx+b[0]*k,gy+b[1]*k),w*k,c,z+depth)
        # Open handles, recognizable flared bowl, narrow stem and stepped base.
        for side in (-1,1):
            chain=[(side*30,-78),(side*50,-76),(side*52,-59),(side*44,-43),(side*25,-36)]
            for a,b in zip(chain,chain[1:]):ln(a,b,7,dark,.001)
            for a,b in zip(chain,chain[1:]):ln(a,b,4,gold,.002)
        pp([(-34,-88),(34,-88),(28,-49),(15,-30),(-15,-30),(-28,-49)],gold,.004)
        pp([(0,-88),(34,-88),(28,-49),(15,-30),(0,-30)],mid,.005)
        pp([(-29,-83),(-20,-81),(-16,-51),(-7,-37),(-14,-39),(-24,-52)],bright,.007)
        pp([(-35,-91),(35,-91),(35,-84),(-35,-84)],bright,.008)
        pp([(-8,-30),(8,-30),(6,10),(-6,10)],gold,.009)
        pp([(-18,8),(18,8),(22,15),(-22,15)],gold,.010)
        pp([(-27,15),(27,15),(27,24),(-27,24)],dark,.011)
        pp([(-24,15),(24,15),(24,19),(-24,19)],bright,.012)
        # One raised diamond on the bowl, no decorative text baked in.
        pp([(0,-75),(10,-61),(0,-47),(-10,-61)],(255,247,194),.013)
    if t<3.8:
        # A compact objective emblem, visibly a goal cue rather than a prop.
        u=ease(0,.40,t)*(1-ease(3.48,3.80,t));k=.82*u
        if k>.01:
            gx,gy=540,520
            disc(gx,gy-20*k,84*u,(18,34,51),-.14,72)
            disc(gx,gy-20*k,79*u,(91,72,46),-.13,72)
            disc(gx,gy-20*k,75*u,(29,39,49),-.12,72)
            cup(gx,gy,k,-.10)
            # Little locked-goal symbol next to the cup.
            lx=gx+62*u;ly=gy+34*u
            disc(lx,ly,19*u,(13,24,35),-.07,32)
            rect(lx-10*u,ly-4*u,20*u,14*u,(243,181,78),-.06)
            path([(lx-6*u,ly-4*u),(lx-6*u,ly-11*u),(lx+6*u,ly-11*u),(lx+6*u,ly-4*u)],3*u,(243,181,78),-.05)
    if t>=40.:
        px,py=pr((2010.,ground(2010.)))
        unlock=f['reward_unlocked'];rim=mix((104,78,47),(255,207,96),unlock)
        # Level finish plate is painted into the road, with inlaid contact line.
        poly([(px-205,py+3),(px+205,py+3),(px+219,py+19),(px-219,py+19)],(70,53,37),-.36)
        line((px-199,py+5),(px+199,py+5),5,rim,-.35)
        for side in (-1,1):line((px+side*203,py-10),(px+side*203,py+18),4,rim,-.34)
        gx,gy=pr(PRIZE_AT);base=pr((PRIZE_AT[0],ground(PRIZE_AT[0])));top=gy+24*S
        # Stone plinth in the rear lane; a gold circuit connects it to the pad.
        line((base[0],base[1]+13),(px,py+13),3,rim,-.32)
        rect(gx-40*S,top,80*S,max(0.,base[1]-top), (48,43,45),-.29)
        rect(gx-46*S,top,92*S,12*S,rim,-.28)
        rect(gx-8*S,top+18*S,16*S,max(0.,base[1]-top-22*S),rim,-.27)
        if not f['reward_held']:
            # Cup sits in a closed display until the stone reaches the plate.
            cup(gx,gy,S,-.23)
            if unlock<.999:
                # Sliding gold gate halves, never obscure the entire silhouette.
                shift=unlock*75*S
                for side in (-1,1):
                    xx=gx+side*(37*S+shift)
                    path([(xx,gy-108*S),(xx,gy+24*S)],5*S,rim,-.20)
                    line((xx,gy-108*S),(gx+side*shift,gy-108*S),4*S,rim,-.20)
                # Lock icon at the top of the protective cage.
                lx=gx;ly=gy-110*S-42*S*unlock
                if unlock<.8:
                    rect(lx-11*S,ly-5*S,22*S,16*S,rim,-.19)
                    path([(lx-7*S,ly-5*S),(lx-7*S,ly-13*S),(lx+7*S,ly-13*S),(lx+7*S,ly-5*S)],3*S,rim,-.18)
        else:
            gx,gy=pr(f['prize_world']);cup(gx,gy,S,.40)
            # Fingers wrap around the stem; the cup remains attached to the wrist.
            disc(gx,gy,LINE_WIDTH*S*.45,white,.425,28)
            celebration=ease(47.50,48.15,t)*(1-.48*ease(49.4,50.,t))
            for i in range(14):
                ang=i*2*pi/14;rad=(65+35*sin(i*2.37)+45*celebration)*S
                xx=gx+rad*cos(ang);yy=gy-45*S+rad*sin(ang)
                rr=(2.5+2*sin(i*2.13+t*4)**2)*S*celebration
                if rr>.2:
                    poly([(xx,yy-rr*2),(xx+rr,yy),(xx,yy+rr*2),(xx-rr,yy)],(255,221,131),.43)
    return out
