"""EP16 R07 original storm-to-sunrise art direction.
Deterministic geometric weather, rendered by the existing native Blender Cycles
atlas. No generated imagery, textures, external footage or simulation cache.
All weather is driven by global time, including across independent render jobs.
"""
from math import sin, cos, pi, exp, hypot, floor, atan2
from src.ep16 import ease, ground, story_time, play_time, N_FRAMES, evaluate_frame
from src.motion import clamp

W,H=1080,1920
THUNDER=(10.85,14.75,19.25,22.25,24.15,40.25,44.10)
def mix(a,b,u):return tuple(x+(y-x)*u for x,y in zip(a,b))
def rgb(a):return tuple(int(clamp(x,0,255)) for x in a)
def pulse(t,s,rise=.06,fall=.48):
    return ease(s,s+rise,t)*(1-ease(s+rise,s+rise+fall,t))
def state(t):
    # The prize triggers the clear sky. There is deliberately NO sunrise
    # during the earlier recovery or final climb.
    warm=ease(46.,48.35,t);dark=1-warm
    rain=(.23+.77*ease(4.2,9.2,t))*(1-.66*ease(27.,31.,t))*dark
    fog=(.95-.63*ease(5.5,12.5,t)+.24*ease(18.,20.,t)*(1-ease(25.,29.,t)))*dark
    funnel=ease(16.7,19.,t)*(1-ease(25.6,29.,t))*dark
    lava=ease(27.,31.2,t)*(1-ease(40.,43.,t))
    wind=(.22+.74*ease(5.,11.,t)-.25*ease(26.,31.,t))*dark
    flash=max(pulse(t,s) for s in THUNDER)*dark
    return dict(warm=warm,dark=dark,rain=rain,fog=fog,twister=funnel,lava=lava,wind=wind,flash=flash)
def rnd(i,j):
    # Stable integer hash, independent of Python process hash seed.
    n=((i+32768)*374761393+(j+32768)*668265263)&0xffffffff
    n=((n^(n>>13))*1274126177)&0xffffffff
    return ((n^(n>>16))&0xffffffff)/4294967295.
def noise(x,y,seed=0):
    i,j=floor(x),floor(y);u,v=x-i,y-j;u=u*u*(3-2*u);v=v*v*(3-2*v)
    a=rnd(i+seed*109,j+seed*67);b=rnd(i+1+seed*109,j+seed*67)
    c=rnd(i+seed*109,j+1+seed*67);d=rnd(i+1+seed*109,j+1+seed*67)
    return (a+(b-a)*u)*(1-v)+(c+(d-c)*u)*v
def sky_field(x,y,t,camx,w,sunx,suny):
    q=clamp(y/H)
    a=noise((x+camx*.12+t*35)/365,y/220,2)
    b=noise((x+camx*.17+t*63)/155,y/104,5)
    c=noise((x+camx*.21+t*91)/75,y/59,9)
    cloud=clamp(.59*a+.28*b+.13*c)
    horizon=exp(-((y-1030)/320)**2)
    storm=mix((12,20,34),(78,94,111),clamp(.14+.72*q+.24*horizon))
    storm=mix(storm,(4,10,24),clamp((cloud-.30)*1.28)*(1-.25*horizon))
    storm=mix(storm,(126,145,155),w['fog']*horizon*.66)
    # Distant volcanic red glow belongs to the eruption, not the sun.
    hot=exp(-((x-volcano_x(camx))/450)**2-((y-890)/430)**2)*w['lava']
    storm=mix(storm,(159,69,43),hot*.76)
    storm=mix(storm,(175,193,210),w['flash']*.25)
    warm=mix((44,83,130),(255,210,143),clamp(q*1.6))
    warm=mix(warm,(255,240,195),.23*horizon)
    warm=mix(warm,(255,240,205),max(0.,cloud-.56)*.55)
    dx,dy=x-sunx,y-suny;rr=hypot(dx,dy)
    glow=.94*exp(-(max(0.,rr-88)/175)**2)
    warm=mix(warm,(255,239,181),glow)
    # Broad, softly feathered god rays, not a hard polygon/starburst.
    ang=atan2(dy,dx);ray=0.
    if dy>0:
        for aa,ww in ((.55,.055),(.83,.082),(1.12,.047),(1.50,.071),(1.96,.085),(2.29,.048),(2.59,.060)):
            ray+=exp(-((ang-aa)/ww)**2)
    warm=mix(warm,(255,244,200),min(.48,ray*.40)*exp(-rr/1600))
    return rgb(mix(storm,warm,w['warm']))
def mountain_fog(col,layer,w):
    # Depth-dependent aerial perspective: distant peaks dissolve first.
    amount=w['fog']*(.70,.57,.40,.17)[layer]+w['rain']*.07*(4-layer)/4
    haze=mix((104,127,140),(121,98,99),w['lava']*.48)
    return mix(col,haze,clamp(amount))
def bolt(t,w,camx,poly,line):
    if w['flash']<.025:return
    e=max(s for s in THUNDER if s<=t)
    idx=THUNDER.index(e);x=525+250*(rnd(idx,11)-.5)-camx*.025
    pts=[(x,360),(x-21,464),(x+43,504),(x+2,616),(x+65,635),(x+36,748)]
    for j,(a,b) in enumerate(zip(pts,pts[1:])):
        line(a,b,5.5*w['flash']+1.4,mix((93,123,149),(223,238,250),w['flash']),-3.75+j*.0001)
    for a,b in zip([pts[2],(x+118,560),(x+103,619)],[(x+118,560),(x+103,619),(x+142,689)]):
        line(a,b,2.1*w['flash']+.6,mix((84,115,141),(177,212,238),w['flash']),-3.742)
def volcano_x(camx):return 1715-.62*(camx+100)
def hazards(f,w,out,poly,line,path,disc):
    t=f['time'];camx,camy=f['camera']
    def quad(p,c,z):
        if all(0<=x<=W and 0<=y<=H for x,y in p):
            out.append((p,tuple(rgb(cc) for cc in c),z))
        else:poly(p,rgb(tuple(sum(cc[k] for cc in c)/len(c) for k in range(3))),z)
    # Cratered mountain in the distance, integrated into the moving ridges.
    # The fixed distant volcano moves out of shot naturally as the camera advances.
    vx=volcano_x(camx);vy=735;v=w['lava'];warm=w['warm']
    cone=mix(mix((29,38,53),(53,37,43),v), (127,113,112),warm)
    p=[(vx-450,1320),(vx-337,1160),(vx-245,1035),(vx-182,939),(vx-99,837),
       (vx-59,vy-7),(vx-21,vy+12),(vx+20,vy+12),(vx+59,vy-3),(vx+117,852),
       (vx+190,957),(vx+312,1135),(vx+430,1320)]
    poly(p,cone,-2.35)
    poly([(vx-59,vy-7),(vx-21,vy+12),(vx-115,922),(vx-192,1050),(vx-337,1160),(vx-450,1320)],
         mix(cone,(12,19,30),.30),-2.34)
    poly([(vx+59,vy-3),(vx+20,vy+12),(vx+95,934),(vx+161,1078),(vx+430,1320),(vx+312,1135),(vx+117,852)],
         mix(cone,mix((100,65,56),(198,146,100),warm),.35+.2*v),-2.33)
    poly([(vx-59,vy-7),(vx-21,vy+12),(vx+20,vy+12),(vx+59,vy-3),(vx+44,vy+28),(vx-45,vy+27)],
         mix((18,22,34),(226,78,21),v),-2.32)
    if v>.005:
        # Broad lava channels hugging the mountain, with moving hot fronts.
        flows=[[(vx-26,vy+20),(vx-48,805),(vx-95,857),(vx-76,914),(vx-135,976),(vx-187,1060),(vx-213,1140),(vx-284,1258)],
               [(vx+23,vy+20),(vx+67,811),(vx+53,860),(vx+101,921),(vx+98,976),(vx+154,1060),(vx+236,1175),(vx+283,1285)]]
        for j,pts in enumerate(flows):
            path(pts,15*v+2,mix(cone,(139,37,17),v),-2.312+j*.0001)
            path(pts,7*v+1,mix(cone,(255,137,38),v),-2.308+j*.0001)
            for i,(a,b) in enumerate(zip(pts,pts[1:])):
                u=(t*.78+i*.37+j*.2)%1.
                q=(a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u)
                end=(q[0]+(b[0]-a[0])*.13,q[1]+(b[1]-a[1])*.13)
                line(q,end,3.5*v,mix((173,73,24),(255,229,114),v),-2.306)
        # Wind-bent ash column: one connected, shaded plume, not circles.
        nr,nc=18,10;grid=[];cols=[]
        for j in range(nr+1):
            u=j/nr;y=vy+5-u*(475+44*sin(t*.66))
            center=vx-155*u*u+24*u*sin(t*1.45+u*7)
            wid=(19+180*u**.82)*v*(.9+.11*sin(t*2.1+u*12))
            row=[];crow=[]
            for i in range(nc+1):
                k=2*i/nc-1;xx=center+k*wid
                val=noise((xx-t*19)/82,y/74,13)
                smoke=mix((40,31,43),(111,81,82),clamp(.25+.63*val-.16*abs(k)))
                smoke=mix(smoke,(170,77,42),v*(1-u)**3*.48)
                crow.append(mix((57,52,65),smoke,clamp(v*.9+.1)))
                row.append((xx,y))
            grid.append(row);cols.append(crow)
        for j in range(nr):
            for i in range(nc):
                quad([grid[j][i],grid[j][i+1],grid[j+1][i+1],grid[j+1][i]],
                     [cols[j][i],cols[j][i+1],cols[j+1][i+1],cols[j+1][i]],-2.29+j*.00005)
        # Animated fiery ejecta in the distant crater only, no harm imagery.
        for i in range(50):
            u=(t*(.47+.22*rnd(i,31))+rnd(i,37))%1
            dx=(rnd(i,38)-.5)*465;hh=55+205*rnd(i,40)
            xx=vx+dx*u-40*u*u;yy=vy-hh*sin(pi*u)+u*u*66
            rr=v*(1-u)*(.9+2.8*rnd(i,42))
            if rr>.25:
                line((xx-5*u,yy+6*u),(xx,yy),rr,mix((160,48,22),(255,205,90),1-u),-2.275)
                disc(xx,yy,rr*.8,(255,172,65),-2.274,10)
    # Twister during the rollback. A rotating, bent taper with changing
    # per-corner density. The lower tip is behind the near mountain range.
    a=w['twister']
    if a>.003:
        rows,cols=26,14;points=[];colors=[]
        cx=280-25*sin(t*.4);yt,yb=395,1205
        for j in range(rows+1):
            u=j/rows;y=yt+(yb-yt)*u
            bend=(74*sin(u*2.8+t*.58)+55*u*u)*u
            wid=(222*(1-u)**1.45+25+28*exp(-((u-.85)/.10)**2))*a
            center=cx+bend
            row=[];cr=[]
            for i in range(cols+1):
                q=2*i/cols-1
                # Sinuous rotating ribbons break up the silhouette.
                theta=t*3.7+u*27.+q*3.1
                x=center+q*wid*(1+.065*sin(theta))
                edge=1-abs(q)**2
                val=clamp(.23+.38*edge+.17*sin(theta)+.15*noise(q*4+t*.6,u*11,23))
                cc=mix((12,22,39),(116,137,154),val)
                cc=mix(cc,(136,153,163),w['fog']*.20)
                row.append((x,y));cr.append(cc)
            points.append(row);colors.append(cr)
        for j in range(rows):
            for i in range(cols):
                quad([points[j][i],points[j][i+1],points[j+1][i+1],points[j+1][i]],
                     [colors[j][i],colors[j][i+1],colors[j+1][i+1],colors[j+1][i]],-2.22+j*.00005)
        for i in range(47):
            u=(t*(.13+.11*rnd(i,53))+rnd(i,54))%1.
            ph=t*3.45+i*2.399+u*5.7;wid=(222*(1-u)**1.45+25)*a
            xx=cx+(74*sin(u*2.8+t*.58)+55*u*u)*u+(wid+22+65*rnd(i,56))*cos(ph)
            yy=yt+(yb-yt)*u+17*sin(ph)
            L=4+18*rnd(i,57);col=mix((48,62,79),(127,146,159),rnd(i,59)*a)
            line((xx,yy),(xx+L*sin(ph),yy-4*cos(ph)),1.2+1.5*rnd(i,58),col,-2.18)
def rain_and_wind(f,w,poly,line,disc):
    t=f['time'];r=w['rain'];wind=w['wind'];camx=f['camera'][0];pr=f['project']
    # Back rain is in front of scenery but behind the actual character.
    # Every drop follows a global, reproducible continuous trajectory.
    if r>.004:
        for i in range(210):
            if rnd(i,101)>r:continue
            speed=860+580*rnd(i,102);v=(rnd(i,103)+t*speed/1800)%1.
            y=v*1800-100;drift=(.23+.35*wind+.10*sin(t*.83))
            x=((rnd(i,104)*1450+(t*speed*.25+y)*drift-camx*.14)%1450)-185
            L=19+51*rnd(i,105);L*=.60+.40*r
            c=mix((72,98,124),(163,190,203),rnd(i,106)*.83)
            c=mix(c,(180,111,89),w['lava']*.25)
            # Slight darkening as the drop enters/exits at the frame boundary.
            k=clamp(v*18)*clamp((1-v)*18)
            c=mix((35,49,69),c,k*(.55+.45*r))
            line((x-L*drift,y-L),(x,y),1.45+1.35*rnd(i,107),c,-.07+i*.000001)
        # Ground contact splashes, tightly tied to the sloping path.
        for i in range(18):
            wx=camx-505+1020*rnd(i,108);x,y=pr((wx,ground(wx)))
            u=(t*(1.4+1.3*rnd(i,109))+rnd(i,110))%1.;a=r*(1-u)
            for side in (-1,1):
                line((x+side*2,y+1),(x+side*(4+13*u),y-4*sin(pi*u)),max(.8,1.8*a),
                     mix((43,65,86),(151,185,196),a),-.061)
    if wind>.30:
        # Fast flecks and horizontal gust strokes in the side margins.
        for i in range(25):
            if rnd(i,112)>wind:continue
            u=(t*(.42+.55*rnd(i,113))+rnd(i,114))%1.
            x=-140+1360*u;y=780+640*rnd(i,115)+28*sin(u*8+i)
            if 145<x<985 and y>920:continue
            l=30+80*rnd(i,116);c=mix((54,77,100),(142,168,183),wind*.48)
            line((x-l,y-8),(x,y),1.1+1.2*rnd(i,117),c,-.045)
def qa():
    ss=[state(story_time(i/60)) for i in range(N_FRAMES)]
    assert all(s['warm']==0. for s in ss[:1650])
    assert ss[0]['fog']>.9 and max(s['rain'] for s in ss)>.95
    assert max(s['twister'] for s in ss)>.95 and max(s['lava'] for s in ss)>.95
    assert ss[-1]['warm']==1 and max(ss[-1][k] for k in ('fog','rain','wind','twister','lava','flash'))<1e-8
    assert all(all(0<=v<=1 for v in s.values()) for s in ss)
    # No cone, plume or lava can intersect the frame in the final approach.
    assert all(volcano_x(evaluate_frame(n)['camera'][0])+440<0 for n in range(1440,N_FRAMES))
    return {'weather_frames':len(ss),'sunrise_frame':1650,'volcano_offscreen_from_frame':1440,
            'opening_fog':ss[0]['fog'],'peak_rain':max(s['rain'] for s in ss),
            'peak_twister':max(s['twister'] for s in ss),'peak_eruption':max(s['lava'] for s in ss)}
if __name__=='__main__':
    import json
    print(json.dumps(qa(),indent=2))
