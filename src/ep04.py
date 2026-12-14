"""EP04: original four-chapter push-up story, on the locked EP01 2.5D identity.
Coordinates in source world pixels, before fixed side-view projection. No video pixels.
Each upper/lower arm uses the original analytic two-bone solver. Leg lengths 84/84.
This is stylized choreography, not exercise instruction or a physical simulation.
"""
from math import sin, cos, pi, hypot, asin, atan2, sqrt
from src.motion import HEAD_RADIUS, LINE_WIDTH, UPPER_ARM, LOWER_ARM, CENTRES, FULL_CHAINS, two_bone, clamp, smooth
from src.ep04_r02_motion import rep_clock, standing_pose, turn_progress, head_progress, walk_clock, TURN_START, TURN_END, WALK_END, SPEED
FPS=60;N_FRAMES=3000;GROUND=1570.;SOLE=1559.;SX=.76
DAYS=(1,30,100,365);STARTS=(0.,12.,22.,29.5)
# Four beats at estimated 130 BPM = 1.846s; each state has a separate cadence.
BEAT=60/130
MOTIVATION_PERIOD=.82
BASES={1:(0,0,0),30:(3,1654,4820),100:(3,6398,19221),365:(3,23861,73504)}
SKILLS={1:('PUSH-UPS','STANDARD','FAST PUSH-UPS'),30:('QUIT','DIAMOND','EXPLOSIVE'),100:('LEFT','ARCHER','CLAP PUSH-UPS'),365:('LEFT','ONE ARM','90-DEGREE PUSH-UPS')}
NAMES=tuple(CENTRES)
def lerp(a,b,u):return a+(b-a)*u
def add(a,b):return (a[0]+b[0],a[1]+b[1])
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def v(a,l):return (cos(a)*l,sin(a)*l)
def ang(a,b):return atan2(b[1]-a[1],b[0]-a[0])
def mixang(a,b,u):return a+((b-a+pi)%(2*pi)-pi)*u
def dist(a,b):return hypot(b[0]-a[0],b[1]-a[1])
def arm(s,w,side='l'):return two_bone(s,w,side,UPPER_ARM,LOWER_ARM)
def cycle(phase):
    # Controlled eccentric stroke, a fast powerful press, short apex dwell.
    q=phase%1.
    if q<.57:return smooth(q/.57)
    return 1-smooth((q-.57)/.43)
def build(s,theta,ankles,wrists,elbows=None,knees=None,spread=6.):
    # Direction from shoulder to feet; neck/head point along opposite axis.
    hip=add(s,v(theta,92));neck=add(s,v(theta,-12));head=add(s,v(theta,-50));p={'head':head,'neck':neck,'chest':s,'pelvis':hip}
    for side,off in [('l',-spread),('r',spread)]:
        sh=add(s,(off,0));hp=add(hip,(off,0));an=ankles[side];wr=wrists[side]
        p.update({'shoulder_'+side:sh,'hip_'+side:hp,'ankle_'+side:an,'wrist_'+side:wr,'elbow_'+side:elbows[side] if elbows else arm(sh,wr),'knee_'+side:knees[side] if knees else two_bone(hp,an,'l',84,84)})
    return p

def exercise(name,day,t):
    i=NAMES.index(name);phase=rep_clock(name,day,t)%1.;q=cycle(phase)
    # Front/side orthographic projection: fixed planted feet and palms in all ground reps.
    height=140-76*q
    hand_x=55.;foot_x=-192.
    if day==100 and name=='discipline':height=112-57*q
    # body points toward the feet (left and down); axis is screen-space.
    th=pi-asin(height/260.)
    sx=foot_x-260*cos(th);sy=SOLE-height
    s=(sx,sy);ankles={k:(foot_x+o,SOLE) for k,o in [('l',-6),('r',6)]}
    wrists={k:(hand_x+o,SOLE) for k,o in [('l',-6),('r',6)]};knees={k:add(add(s,(o,0)),v(th,176)) for k,o in [('l',-6),('r',6)]}
    elbows=None;contacts=['wrist_l','wrist_r','ankle_l','ankle_r'];state=SKILLS[day][i]
    if day==30 and name=='discipline':
        # Diamond hand placement. The rear palm shares the near palm's anchor.
        wrists={'l':(hand_x-2,SOLE),'r':(hand_x+2,SOLE)}
    if day==100 and name=='discipline':
        # Archer: lateral loading projected into side-view, one arm extended.
        # Alternating dominant side, one hand forward and one farther back.
        wrists={'l':(-58.,SOLE),'r':(104.,SOLE)}
        elbows={'l':arm(add(s,(-6,0)),wrists['l'],'l'),'r':arm(add(s,(6,0)),wrists['r'],'r')}
    if day==365 and name=='discipline':
        # One-hand support, other arm reaches back along torso; no limb hidden.
        free='l';support='r' if free=='l' else 'l';off=-6 if free=='l' else 6
        sh=add(s,(off,0));e=add(sh,v(th-.12,77));w=add(e,v(th+.36,78));wrists[free]=w
        elbows={free:e,support:arm(add(s,((-6 if support=='l' else 6),0)),wrists[support])};contacts.remove('wrist_'+free)
    if day in (30,100) and name=='obsession':
        # Release after the concentric stroke. Whole body rises; hands converge for clap.
        z=smooth((phase-.74)/.12)*(1-smooth((phase-.86)/.14));lift=(22 if day==30 else 30)*z
        s=add(s,(0,-lift));ankles={k:add(p,(0,-lift)) for k,p in ankles.items()};knees={k:add(p,(0,-lift)) for k,p in knees.items()}
        if z>0:
            wrists={k:(hand_x+o*(1-z),SOLE-lift-(14 if day==30 else 28)*z) for k,o in [('l',-6),('r',6)]};contacts=[]
    if day==365 and name=='obsession':
        # Bent-arm planche to handstand: fixed palms; straight body axis rotates
        # from horizontal to vertical. This changes action, not just rate.
        # At top the head is below the shoulder, feet high above the ground.
        q=smooth(phase/.54) if phase<.54 else 1-smooth((phase-.54)/.46);th=pi+pi/2*(1-q);height=145-66*q
        s=(hand_x+67*q,SOLE-height);ankles={k:add(add(s,(o,0)),v(th,260)) for k,o in [('l',-6),('r',6)]};knees={k:add(add(s,(o,0)),v(th,176)) for k,o in [('l',-6),('r',6)]};wrists={k:(hand_x+o,SOLE) for k,o in [('l',-6),('r',6)]};contacts=['wrist_l','wrist_r']
    p=build(s,th,ankles,wrists,elbows,knees)
    return p,contacts,state

def standing(x,t,walking=False,yaw=0.,head_yaw=None,lower=0.):
    return standing_pose(x,t,walking,yaw,SOLE,build,head_yaw,lower)

def rise(t):
    # Joint-angle blend from the exact top push-up pose to upright, retaining
    # all bone lengths. Knees tuck and hips rise while the feet stay grounded.
    a,_,_=exercise('motivation',1,3*MOTIVATION_PERIOD);b=standing(-55,0)
    u=smooth(clamp(t/1.65));root=tuple(lerp(x,y,u) for x,y in zip(a['pelvis'],b['pelvis']));p={'pelvis':root}
    theta=mixang(ang(a['pelvis'],a['chest']),ang(b['pelvis'],b['chest']),u);s=add(root,v(theta,92));p['chest']=s;p['neck']=add(s,v(theta,12));p['head']=add(p['neck'],v(mixang(ang(a['neck'],a['head']),ang(b['neck'],b['head']),u),38))
    for k,o in [('l',-6),('r',6)]:
        p['hip_'+k]=add(root,(o,0));p['shoulder_'+k]=add(s,(o,0))
        for start,mid,end,l1,l2 in [('hip','knee','ankle',84,84),('shoulder','elbow','wrist',77,78)]:
            ks,km,ke=[z+'_'+k for z in (start,mid,end)];p[km]=add(p[ks],v(mixang(ang(a[ks],a[km]),ang(b[ks],b[km]),u),l1));p[ke]=add(p[km],v(mixang(ang(a[km],a[ke]),ang(b[km],b[ke]),u),l2))
    # Prevent planted limbs sinking while rotating from horizontal to vertical.
    dy=SOLE-max(p[k][1] for k in ['ankle_l','ankle_r','wrist_l','wrist_r']);p={k:(x,y+dy) for k,(x,y) in p.items()};return p

def actor(name,day,local):
    i=NAMES.index(name);phone=False;face=1.;headface=1.;lower=0.
    if name=='motivation':
        if day>=100:return None
        if day==1:
            end=3*MOTIVATION_PERIOD
            if local<end:p,contacts,state=exercise(name,day,local)
            elif local<end+1.65:p=rise(local-end);contacts=[];state='RISE'
            else:p=standing(-55,0);phone=True;contacts=['ankle_l','ankle_r'];state='PHONE'
        else:
            if local>=WALK_END:return None
            yaw=turn_progress(local);hyaw=head_progress(local);face=cos(pi*yaw);headface=cos(pi*hyaw);lower=smooth((local-.34)/.36)
            t=max(0.,local-TURN_END);x=-55-SPEED*walk_clock(t)
            p=standing(x,t,t>0,yaw,hyaw,lower);phone=True
            contacts=[k for k in ('ankle_l','ankle_r') if abs(p[k][1]-SOLE)<1e-6]
            state='PHONE' if local<TURN_START else 'TURN LEFT' if local<TURN_END else 'WALK AWAY'
    else:p,contacts,state=exercise(name,day,local)
    world=p;cx=CENTRES[name];p={k:(cx+SX*x,y) for k,(x,y) in world.items()}
    rec={'name':name,'state':state,'points':p,'world':world,'chains':FULL_CHAINS,'head_radius':HEAD_RADIUS,'line_width':LINE_WIDTH,'contacts':contacts,'phone':{'visible':phone},'facing':face,'head_facing':headface,'strain':0.,'ground_contact':bool(contacts)}
    if phone:rec['phone'].update(center=(p['wrist_r'][0]+9*face*(1-lower),p['wrist_r'][1]-10+18*lower),size=(32,49),angle=18*face*(1-lower)-8*face*lower)
    return rec

def evaluate_frame(n):
    assert 0<=n<N_FRAMES
    t=n/60;idx=max(i for i,s in enumerate(STARTS) if t>=s);day=DAYS[idx];local=t-STARTS[idx];actors=[a for name in NAMES if (a:=actor(name,day,local)) is not None]
    counts={name:BASES[day][i]+(min(3,int(rep_clock(name,day,local)+1e-9)) if i==0 and day==1 else 0 if i==0 else int(rep_clock(name,day,local)+1e-9)) for i,name in enumerate(NAMES)}
    alpha=smooth(clamp(t/.22));cards=[]
    for i,start in enumerate(STARTS[1:],1):
        # Fade through black on beat; new chapter title appears just before cut.
        if start-.52<=t<start:alpha=min(alpha,1-smooth((t-(start-.52))/.24));cards=[{'text':f'{DAYS[i]} DAYS LATER','alpha':smooth(clamp((t-(start-.32))/.12))}]
        if start<=t<start+.38:alpha=min(alpha,smooth((t-start)/.38));cards=[{'text':f'{DAYS[i]} DAYS LATER','alpha':1-smooth((t-start)/.38)}]
    return {'time':t,'day':day,'local':local,'actors':actors,'counters':counts,'scene_alpha':alpha,'cards':cards,'weather':'rain' if day==100 else 'snow' if day==365 else 'none'}

if __name__=='__main__':
    import json
    maxbone=0.;maxfloor=0.;maxcontact=0.;absent=0;walk=0;last_counts=None;states=set();maxdelta=0.;last={};prevday=None
    for n in range(N_FRAMES):
        f=evaluate_frame(n);assert len(f['actors'])>=2
        if last_counts:assert all(f['counters'][k]>=last_counts[k] for k in NAMES)
        last_counts=f['counters'];cur={}
        if not any(a['name']=='motivation' for a in f['actors']):absent+=1
        for a in f['actors']:
            p=a['world'];states.add(a['state']);walk+=a['state']=='WALK AWAY'
            for k in ['l','r']:
                for u,vv,l in [('shoulder','elbow',77),('elbow','wrist',78),('hip','knee',84),('knee','ankle',84)]:maxbone=max(maxbone,abs(dist(p[u+'_'+k],p[vv+'_'+k])-l))
            maxfloor=max(maxfloor,max(y-SOLE for x,y in p.values()),p['head'][1]+HEAD_RADIUS-GROUND)
            for k in a['contacts']:maxcontact=max(maxcontact,abs(p[k][1]-SOLE))
            cur[a['name']]=a['points']
            if prevday==f['day'] and a['name'] in last:
                maxdelta=max(maxdelta,max(dist(a['points'][k],last[a['name']][k]) for k in a['points']))
        last=cur;prevday=f['day']
    assert maxbone<1e-7,(maxbone,);assert maxfloor<1e-6,maxfloor;assert maxcontact<1e-6,maxcontact
    assert absent>1700 and walk>140
    assert 'TURN LEFT' in states
    m0=actor('motivation',30,TURN_START-.01);m1=actor('motivation',30,TURN_END+.01)
    assert m0['facing']>.99 and m1['facing']<-.99
    assert m0['phone']['center'][0]>m0['points']['chest'][0]
    assert m1['head_facing']<-.99 and m1['points']['head'][0]<m1['points']['neck'][0]
    lead=actor('motivation',30,.80)
    assert lead['head_facing']<-.8 and lead['facing']>.3
    last_actor=actor('motivation',30,WALK_END-1/FPS)
    assert max(x for x,y in last_actor['points'].values())+HEAD_RADIUS<0
    for day in DAYS:
        for name in NAMES[1:]:
            assert rep_clock(name,day,2)>0
            assert abs(rep_clock(name,day,2)-2*rep_clock(name,day,1))>.01
    from src.ep04_r02_motion import RATE_KNOTS
    peaks={};minimum={};max_frozen=0
    for (day,name),knots in RATE_KNOTS.items():
        key=str(day)+'_'+name
        peaks[key]=max(r for t,r in knots);minimum[key]=min(r for t,r in knots)
        assert minimum[key]>0
        last_phase=rep_clock(name,day,0.);frozen=0
        for n in range(1,round(knots[-1][0]*FPS)+1):
            phase=rep_clock(name,day,n/FPS)
            assert phase>last_phase
            last_phase=phase
        assert abs(rep_clock(name,day,knots[-1][0])-rep_clock(name,day,0))>1
    assert peaks['1_obsession']>5. and peaks['365_obsession']>1.8
    assert maxdelta<65.,maxdelta
    print(json.dumps({'peak_reps_per_second':peaks,'minimum_reps_per_second':minimum,'continuous_phase':True,'frames':N_FRAMES,'max_bone_error':maxbone,'max_floor_penetration':maxfloor,'max_contact_error':maxcontact,'max_visible_frame_joint_delta_px':maxdelta,'motivation_absent_frames':absent,'walk_frames':walk,'states':sorted(states),'final_counters':last_counts,'scope':'analytic geometry only; visual/motion proof required'},indent=2))
