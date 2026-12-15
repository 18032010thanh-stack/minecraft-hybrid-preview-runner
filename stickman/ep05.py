"""KEEP THE BEAT — original 40 second musical story, native Blender geometry."""
from math import sin,cos,pi,hypot,floor
from .art import Canvas,Camera,mix,ease,clamp,rnd
from .rig import pose,walk,draw_actor,transform_pose
from .world import sky,city,ground,sparks,dust
ID='05';TITLE='KEEP THE BEAT';DURATION=40.0;FPS=30
SHOTS=[
 {'start':0.,'end':4.5,'purpose':'An empty plaza; effort without an audience.'},
 {'start':4.5,'end':9.,'purpose':'Practice: offbeats become a controlled rhythm.'},
 {'start':9.,'end':14.,'purpose':'A listener stops and a real performance begins.'},
 {'start':14.,'end':18.8,'purpose':'Confidence builds; the right stick snaps at contact.'},
 {'start':18.8,'end':22.,'purpose':'The silence lasts; a visible choice to continue.'},
 {'start':22.,'end':26.5,'purpose':'The performer finds a new sound using their palms.'},
 {'start':26.5,'end':34.5,'purpose':'Listener and crowd join; shared rhythm fills the plaza.'},
 {'start':34.5,'end':37.2,'purpose':'A final flourishing rhythm, then a clean held ending.'},
 {'start':37.2,'end':40.,'purpose':'Shared bow; what broke changed the performance.'},
]

# All percussive sounds are paired to native hand/stick contacts at these times.
HITS=[]
for t,hand,kind,amp in [(1.2,0,'tom',.42),(2.45,1,'rim',.33),(3.5,0,'tom',.48),(4.1,1,'rim',.36)]:
    HITS.append({'time':t,'hand':hand,'type':kind,'strength':amp,'pan':-.15 if hand==0 else .15})
for start,end,step in [(4.9,8.7,.5),(9.3,13.8,.375),(14.2,18.4,.3)]:
    k=0;t=start
    while t<end-.001:
        HITS.append({'time':round(t,5),'hand':k%2,'type':'tom' if k%2==0 else 'rim','strength':.48+.12*(k%3==0),'pan':-.16 if k%2==0 else .16});t+=step;k+=1
HITS.append({'time':18.4,'hand':1,'type':'snap','strength':.7,'pan':.18})
for start,end,step in [(22.15,26.45,.5),(26.65,34.4,.3),(34.65,36.9,.1875)]:
    k=0;t=start
    while t<end-.001:
        HITS.append({'time':round(t,5),'hand':k%2,'type':'palm' if k%2==0 else 'rim','strength':.52+.17*(k%4==0),'pan':-.17 if k%2==0 else .17});t+=step;k+=1
HITS.sort(key=lambda e:e['time'])
CLAPS=[round(26.95+i*.6,5) for i in range(17)]
AUDIO={'mood':'empty plaza, resilient intimate percussion, shared warm finale','bpm':100,'key':'D minor to F major','silence_windows':[[18.55,21.8]],'events':HITS+[{'time':t,'type':'clap','strength':.3+.015*i,'pan':-.5+.06*(i%15)} for i,t in enumerate(CLAPS)]+[{'time':38.1,'type':'applause','strength':.35,'pan':0}]}

def _shot(t):return next(i for i,s in enumerate(SHOTS) if t<s['end'])

def _hand(t,hand,palms):
    target=(57 if hand==0 else 99,145)
    rest=(19 if hand==0 else 65,197 if hand==0 else 203)
    contact=target if palms else (target[0]-18,target[1]+34)
    high=(rest[0]-7,rest[1]+48)
    candidates=[e for e in HITS if e['hand']==hand and abs(e['time']-t)<.28]
    if candidates:
        hit=min(candidates,key=lambda e:abs(e['time']-t));delta=t-hit['time']
        if delta<-.07:pt=mix(rest,high,ease(-.28,-.07,delta))
        elif delta<=0:pt=mix(high,contact,ease(-.07,0,delta))
        else:pt=mix(contact,rest,ease(0,.23,delta))
        phase=delta
    else:pt=rest;phase=99.
    if not palms:
        # At the exact contact instant the stick tip meets the drum membrane.
        tip=(pt[0]+18,pt[1]-34)
    else:tip=pt
    return pt,tip,phase

def _drums(c,cam,t):
    # Perspective shell: rounded top, dark near face, bright metal rim and lugs.
    c.wr(cam,33,30,90,114,(87,68,52),.9)
    c.wpoly(cam,[(33,30),(123,30),(137,39),(137,140),(123,144),(33,144)],(83,69,59),.91)
    c.wr(cam,35,32,14,109,(133,94,58),.92);c.wr(cam,111,32,10,109,(53,50,51),.93)
    sx,sy=cam.p((78,145));c.ellipse(sx,sy,50*cam.scale,12*cam.scale,(9,19,31),1.02)
    c.ellipse(sx,sy-1.5*cam.scale,47*cam.scale,10*cam.scale,(178,187,184),1.03)
    c.ellipse(sx,sy-2.3*cam.scale,43*cam.scale,8*cam.scale,(219,218,201),1.04)
    for x in [39,59,80,101,120]:
        c.wl(cam,(x,133),(x,46),2.8,(168,178,180),.98)
        c.wr(cam,x-2,122,4,10,(213,216,210),.99)
    for a,b in [((40,35),(26,8)),((113,35),(132,8))]:c.wl(cam,a,b,6,(114,133,144),.95)
    c.wl(cam,(32,28),(123,28),6,(171,179,177),1.0)
    # Two realistic planted stool legs and a warm wood seat.
    c.wl(cam,(-38,104),(-51,8),7,(53,68,81),.3);c.wl(cam,(7,104),(17,8),7,(80,95,107),.31)
    c.wr(cam,-49,102,68,11,(131,95,61),.32);c.wr(cam,-47,112,64,4,(198,147,87),.33)

def _plaza(c,cam,t,warm):
    sky(c,t,palette='night',sun=warm*.8,camera_x=cam.cx);city(c,cam,t,palette='warm' if warm>.7 else 'night',base=1000)
    # A sagging festoon links both sides of the actual performance plaza.
    wire=[(-650+i*65,590-96*(1-((-650+i*65)/650)**2)) for i in range(21)]
    c.wp(cam,wire,1.8,(11,25,39),-3.8)
    for i in range(1,20,2):
        x,y=wire[i];c.wl(cam,(x,y),(x,y-9),2.2,(32,43,52),-3.79)
        sx,sy=cam.p((x,y-13));c.glow(sx,sy,22*cam.scale,(255,207,134),strength=.12,z=-3.78,rings=4)
        c.wd(cam,x,y-13,4,(244,207,144),-3.77,n=16)
    # Artisan storefronts, arched windows, brickwork and street furniture.
    for x,hue in [(-435,(47,63,78)),(300,(50,64,73))]:
        c.wr(cam,x,0,270,390,hue,-3.4)
        c.wr(cam,x+9,0,252,381,mix(hue,(17,29,43),.26),-3.3)
        for i in range(5):
            c.wl(cam,(x,30+i*73),(x+270,30+i*73),1.1,(27,44,59),-3.2)
        for k in range(2):
            wx=x+34+k*114;c.wr(cam,wx,135,86,178,(9,25,42),-3.0)
            c.wr(cam,wx+7,143,72,164,mix((37,71,90),(233,171,89),warm),-2.99)
            c.wl(cam,(wx+43,143),(wx+43,310),4,(22,42,57),-2.98)
            c.wl(cam,(wx+7,225),(wx+79,225),4,(22,42,57),-2.97)
            c.wr(cam,wx-5,130,97,7,(93,111,118),-2.96)
        c.wr(cam,x-6,386,282,11,(105,121,129),-2.9)
    for x in [-255,240]:
        c.wl(cam,(x,0),(x,368),7,(49,70,84),-2.5)
        c.wr(cam,x-27,360,54,9,(127,135,130),-2.45)
        c.wpoly(cam,[(x-23,360),(x-15,403),(x+15,403),(x+23,360)],(65,87,100),-2.44)
        c.wr(cam,x-15,366,30,30,mix((211,184,130),(255,215,127),warm),-2.43)
        c.wr(cam,x-29,403,58,6,(90,111,120),-2.42)
        # Deliberately soft floor pool, not a flat full-screen flash.
        sx,sy=cam.p((x,3));c.ellipse(sx,sy,112*cam.scale,14*cam.scale,mix((39,56,71),(103,87,61),warm),-1.8)
    ground(c,cam,t,theme='warm' if warm>.7 else 'stone',depth=600)
    # Pavement edge lights, chalk-free detailed round performance mat.
    sx,sy=cam.p((46,0));c.ellipse(sx,sy+5*cam.scale,150*cam.scale,19*cam.scale,(23,36,48),-.7)
    c.ellipse(sx,sy+3*cam.scale,145*cam.scale,15*cam.scale,(41,58,69),-.69)
    c.wl(cam,(-150,4),(195,4),1.4,(119,141,147),-.68)
    for x in [-1120,-730,-340,50,440,830,1220]:
        c.wl(cam,(x,-13),(x+42,-13),3.5,mix((125,163,184),(230,198,129),warm),-.65)

def _spectator(c,cam,t,x,scale,level=0,clapping=False,z=0,walking=False,face=1,phase_shift=0,settle=0,clap_weight=1):
    hip=(x,170);h1=(x-25,132);h2=(x+25,136)
    if clapping:
        phase=(t-26.95+phase_shift)% .6;gap=20*(1-ease(0,.16,phase))+20*ease(.20,.47,phase)
        if clap_weight>=1:h1=(x+11-gap,225);h2=(x+15+gap,225)
        else:h1=mix(h1,(x+11-gap,225),clap_weight);h2=mix(h2,(x+15+gap,225),clap_weight)
    standing=pose(hip,.02,[(x-15,10),(x+15,10)],[h1,h2],face=1 if walking and settle else face)
    p=walk(x,face=face,energy=.32) if walking else standing
    if walking and settle>0:
        # Deceleration ends with a supported settling step and a gradual turn.
        # The entire pose, including knee, hip and hands, shares this transition;
        # there is no one-frame replacement at the end of the entrance.
        p={k:mix(v,standing[k],settle) if k!='_meta' else dict(v) for k,v in p.items()}
        p['_meta']['face']=mix(face,1,settle)
    if scale!=1:
        p={k:((v[0]-x)*scale+x,v[1]*scale+level) if k!='_meta' else v for k,v in p.items()}
        p['_meta']=dict(p['_meta']);p['_meta']['floor']=level
    draw_actor(c,cam,p,color=(181,196,204) if z<1 else (240,241,233),accent=(240,178,91),z=z,head_radius=25*scale,shadow=False,body_scale=scale)

def frame(t):
    t=clamp(t,0,DURATION-1/FPS);sc=_shot(t);c=Canvas()
    if sc==0:cam=Camera(cx=28+15*ease(0,4.5,t),scale=1.62+.16*ease(0,4.5,t),sy=1450)
    elif sc==1:cam=Camera(cx=58,scale=2.35,sy=1510)
    elif sc==2:cam=Camera(cx=1,scale=1.63,sy=1450)
    elif sc==3:cam=Camera(cx=60+8*sin(t*.45),scale=2.30,sy=1520)
    elif sc==4:cam=Camera(cx=36,scale=2.48,sy=1550)
    elif sc==5:cam=Camera(cx=48,scale=2.1,sy=1500)
    elif sc==6:cam=Camera(cx=13,scale=1.55+.035*sin(t*.3),sy=1460)
    elif sc==7:cam=Camera(cx=36,scale=1.9,sy=1490)
    else:cam=Camera(cx=12,scale=mix(1.7,1.4,ease(37.2,39.8,t)),sy=1450)
    warm=ease(26,38,t);_plaza(c,cam,t,warm)
    # The gathering audience is staged behind the instrument and hero.
    for j in range(16):
        entry=26.8+j*.31
        if t<entry:continue
        target=-310+j*43;direction=1 if j<8 else -1
        progress=ease(entry,entry+1.6,t);x=mix(-730 if direction==1 else 730,target,progress)
        settle=ease(entry+1.12,entry+1.6,t)
        _spectator(c,cam,t,x,.54+.13*rnd(j,16),level=38,z=-.15+j*.003,clapping=settle>0,walking=progress<1,face=direction if progress<1 else 1,phase_shift=.012*(j%4),settle=settle)
    if 10<t<16.5:
        x=560-1240*ease(10,16.5,t);p=walk(x,energy=.55,face=-1)
        draw_actor(c,cam,p,color=(119,141,156),accent=(137,152,156),z=-.2)
    if t>=10.2:
        # Establish the first listener in the wide shot, before the 14 s cut.
        entry=ease(10.2,12.7,t);x=mix(-580,-205,entry)
        _spectator(c,cam,t,x,.73,0,clapping=t>=26.6,z=1,walking=entry<1,settle=ease(12.22,12.7,t),clap_weight=ease(26.6,27.1,t))
    _drums(c,cam,t)
    palms=t>=21.8;left,ltip,ldelta=_hand(t,0,palms);right,rtip,rdelta=_hand(t,1,palms)
    if 18.55<=t<21.8:
        left=mix((19,197),(-29,153),ease(18.55,19.4,t));right=mix((81,179),(57,153),ease(18.55,19.4,t))
        left=mix(left,(19,197),ease(20.85,21.8,t));right=mix(right,(65,203),ease(21.15,21.8,t))
        ltip=(left[0]+18,left[1]-34);rtip=(right[0]+9,right[1]-17)
    hip=(-17,123+1.8*sin(t*5)*float(t<18.4 or 22<t<37))
    lean=.14+.025*sin(t*3);head_tilt=.035
    if sc==4:lean=.18+.1*ease(19,20,t);head_tilt=.2*ease(18.8,20.5,t)
    feet=[(-53,10),(21,10)]
    if t>=37.2:
        stand=ease(37.2,37.8,t);bow=ease(38.1,38.65,t)*(1-.65*ease(39.25,39.95,t))
        hip=mix(hip,(-17,160),stand);lean=.03+.58*bow;head_tilt=.18*bow
        left=mix(left,(-12+60*bow,161-10*bow),stand);right=mix(right,(33+70*bow,168-16*bow),stand)
    p=pose(hip,lean,feet,[left,right],head_tilt,face=1)
    draw_actor(c,cam,p,color=(246,249,249),accent=(94,209,220),z=2)
    if t<21.0:
        for i,(hand,tip) in enumerate([(p['wrist_l'],ltip),(p['wrist_r'],rtip)]):
            if t>=(20.7 if i==0 else 21.0):continue
            c.wl(cam,hand,tip,5.3,(17,26,34),2.8);c.wl(cam,hand,tip,3.4,(216,177,112),2.81)
    for at,origin,landing,length in [(20.7,(-29,153),(-10,11),38),(21.0,(57,153),(132,12),19)]:
        if t<at:continue
        u=clamp((t-at)/.72);x=mix(origin[0],landing[0],u);y=mix(origin[1],landing[1],u*u)
        a=mix(-1.1,.08,u)
        c.wl(cam,(x,y),(x+length*cos(a),y+length*sin(a)),3.4,(205,164,107),2.8)
    if 18.4<=t<19.8:
        age=t-18.4;ox=99+70*age;oy=145+90*age-170*age*age
        angle=age*13;c.wl(cam,(ox,oy),(ox+22*cos(angle),oy+22*sin(angle)),3.6,(228,185,112),4)
        sparks(c,cam,(99,145),t,age,count=10,color=(239,201,132))
    if 21.5<t<22.2:
        # The broken tip is placed beside the drum; the choice is visible.
        c.wl(cam,(139,12),(166,14),3.5,(190,153,103),2)
    if palms:
        c.wl(cam,(139,12),(166,14),3.5,(190,153,103),2)
    for tip,delta in [(ltip,ldelta),(rtip,rdelta)]:
        if 0<=delta<.10:
            sx,sy=cam.p(tip);fade=1-delta/.1
            c.ellipse(sx,sy,cam.scale*(8+40*delta),cam.scale*2.1,mix((100,123,130),(247,240,213),fade*.7),4,n=24)
    if .5<t<3.8:
        c.text('KEEP THE BEAT',540,260,46,(226,235,239))
        c.text('05',540,205,22,(113,157,177))
    if t>38.6:c.text('STILL PLAYING.',540,353,40,(246,222,172))
    current=[e for e in HITS if abs(e['time']-t)<=1/60+1e-6]
    contact=[]
    for e in current:
        key='l' if e['hand']==0 else 'r';tip=ltip if key=='l' else rtip;target=(57 if key=='l' else 99,145)
        contact.append({'hand':key,'type':e['type'],'target':target,'tip':tip,'error':hypot(tip[0]-target[0],tip[1]-target[1])})
    c.meta={'episode':ID,'time':t,'shot':sc,'action':SHOTS[sc]['purpose'],'actor_bounds':[cam.p(p['head']),cam.p(p['ankle_l']),cam.p(p['ankle_r'])],'hand_contacts':contact,'reach_errors':p['_meta']['reach_errors'],'palms':palms,'camera':{'cx':cam.cx,'cy':cam.cy,'scale':cam.scale},'audio_hits':[e['time'] for e in current]}
    return c
