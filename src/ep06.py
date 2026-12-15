"""WILLFORGE EP06: original squat choreography, EP01 identity / EP04 R04 exit.
World coordinates are the inherited 1080x1920 virtual pixels. Not exercise advice.
"""
from math import sin, cos, pi, hypot, atan2, floor
from src.motion import HEAD_RADIUS, LINE_WIDTH, CENTRES, FULL_CHAINS, two_bone, clamp, smooth
from src.ep04 import actor as ep04_actor, standing, add, v, ang, mixang

FPS=60; N_FRAMES=3000; SOLE=1559.; GROUND=1570.; SX=.76
DAYS=(1,30,100,365); STARTS=(0.,12.,22.,29.5); ENDS=(12.,22.,29.5,50.)
NAMES=tuple(CENTRES)
SKILLS={1:('SQUATS','STANDARD','FAST SQUATS'),30:('QUIT','DEEP SQUATS','JUMP SQUATS'),100:('LEFT','SPLIT SQUATS','SWITCH JUMPS'),365:('LEFT','PISTOL SQUATS','TUCK JUMPS')}
BASES={1:(0,0,0),30:(4,1320,4680),100:(4,5200,17400),365:(4,19800,68300)}
# Positive cycle rates, smoothly integrated over four/five chapter-local knots.
RATES={1:((1.05,1.55,1.20,1.70),(1.85,2.75,2.20,3.20)),30:((1.05,1.55,1.25,1.85),(1.20,1.65,1.45,1.90)),100:((.85,1.25,1.05,1.55),(1.10,1.55,1.35,1.80)),365:((.85,1.20,1.05,1.40,1.65),(1.10,1.48,1.35,1.68,1.86))}

def rep_clock(name,day,t):
    if name=='motivation':return max(0.,t)/1.1 if day==1 else 0.
    i=DAYS.index(day);duration=ENDS[i]-STARTS[i];rs=RATES[day][name=='obsession'];dt=duration/(len(rs)-1);t=max(0.,t);total=0.
    for j,(a,b) in enumerate(zip(rs,rs[1:])):
        u=clamp((t-j*dt)/dt);total+=dt*(a*u+(b-a)*(u**3-.5*u**4))
        if t<=(j+1)*dt:return total
    return total+(t-duration)*rs[-1]

def cycle(p,peak=.57,end=1.):
    if p<peak:return smooth(clamp(p/peak))
    return 1-smooth(clamp((p-peak)/(end-peak)))

def squat_pose(name,day,t):
    count=rep_clock(name,day,t);rep=floor(count+1e-10);p=count%1.;obs=name=='obsession';mode=SKILLS[day][NAMES.index(name)]
    jump=obs and day>=30; split=day==100; pistol=day==365 and not obs
    # Grounded descent and acceleration, then flight/landing for jump modes.
    d=cycle(p,.36 if jump else .57,.55 if jump else 1.) if not jump or p<.55 else 0.
    flight=clamp((p-.55)/.45) if jump else 0.;z=sin(pi*flight)**2 if jump else 0.
    lift=(45. if day==30 else 58. if day==100 else 78.)*z if jump else 0.
    tuck=(90.*z if day==365 and jump else 0.)
    depth=68. if day==1 else 81. if day==30 else 72. if day==100 else 88.
    if name=='motivation':depth=57.
    if pistol:depth=80.
    x0=-55. if name=='motivation' else 0.
    # The torso moves forward while hips sit behind the ankles.
    px=x0-32*d+5*z;hipy=SOLE-(151.-depth*d)-lift
    # Split stance needs a little more flexion to remain reachable.
    if split:hipy+=12.
    theta=pi/2+.08+.50*d+.15*z
    pelvis=(px,hipy);chest=add(pelvis,v(theta,-92));neck=add(chest,v(theta,-12));head=add(neck,v(-pi/2+.16+.20*d,38.))
    pts={'pelvis':pelvis,'chest':chest,'neck':neck,'head':head};contacts=[]
    # Alternate jump-lunge stance only while airborne; endpoints match across cycles.
    polarity=1 if rep%2==0 else -1
    switch=polarity*(1-2*smooth(flight)) if split and jump else 1.
    # Pistol uses one planted foot and the other visibly reaching forward.
    for k,sign in [('l',-1.),('r',1.)]:
        hp=add(pelvis,(sign*6,0));sh=add(chest,(sign*8,0))
        if pistol and k=='l':
            a=pi/2-.48-(pi/2-.59)*d;b=pi/2-.55-(pi/2-.62)*d
            knee=add(hp,v(a,84));ankle=add(knee,v(b,84))
        else:
            footx=x0+sign*(49*switch if split else 22.)
            if pistol:footx=x0+5
            if jump and day==365:footx+=30*z
            ankle=(footx,SOLE-lift-tuck)
            knee=two_bone(hp,ankle,'r',84,84)
            if abs(ankle[1]-SOLE)<1e-7:contacts.append('ankle_'+k)
        # Reach forward during squat; arms swing up during flight, and recoil on landing.
        if jump:
            a=pi/2-.75*d-(1.15 if day==365 else .95)*z; b=a-.35-.30*d
        elif pistol:
            a=pi/2-1.27*d-.20; b=a-.38
        else:
            a=pi/2-.98*d; b=a-.50-.38*d
        a+=sign*.085;b+=sign*.09
        el=add(sh,v(a,77));wr=add(el,v(b,78))
        pts.update({'hip_'+k:hp,'knee_'+k:knee,'ankle_'+k:ankle,'shoulder_'+k:sh,'elbow_'+k:el,'wrist_'+k:wr})
    return pts,contacts,mode,rep,lift+tuck

def blend_to_phone(a,b,u):
    # Interpolate articulated angles, not joint coordinates; maintain fixed lengths.
    u=smooth(clamp(u));p={'pelvis':tuple(x+(y-x)*u for x,y in zip(a['pelvis'],b['pelvis']))}
    p['chest']=add(p['pelvis'],v(mixang(ang(a['pelvis'],a['chest']),ang(b['pelvis'],b['chest']),u),92))
    p['neck']=add(p['chest'],v(mixang(ang(a['chest'],a['neck']),ang(b['chest'],b['neck']),u),12));p['head']=add(p['neck'],v(mixang(ang(a['neck'],a['head']),ang(b['neck'],b['head']),u),38))
    for k in ('l','r'):
        for joint,parent in [('hip','pelvis'),('shoulder','chest')]:
            aa=a[joint+'_'+k];bb=b[joint+'_'+k];dx=aa[0]-a[parent][0];dy=aa[1]-a[parent][1];ex=bb[0]-b[parent][0];ey=bb[1]-b[parent][1];p[joint+'_'+k]=add(p[parent],(dx+(ex-dx)*u,dy+(ey-dy)*u))
        for start,mid,end,l1,l2 in [('hip','knee','ankle',84,84),('shoulder','elbow','wrist',77,78)]:
            x,y,z=[j+'_'+k for j in (start,mid,end)];p[y]=add(p[x],v(mixang(ang(a[x],a[y]),ang(b[x],b[y]),u),l1));p[z]=add(p[y],v(mixang(ang(a[y],a[z]),ang(b[y],b[z]),u),l2))
    dy=SOLE-max(p[k][1] for k in ('ankle_l','ankle_r'));return {k:(x,y+dy) for k,(x,y) in p.items()}

def actor(name,day,t):
    if name=='motivation' and day>=30:return ep04_actor(name,day,t)
    phone=False;lift=0.;rep=0
    if name=='motivation' and t>=4.4:
        if t<5.10:
            a,_,_,_,_=squat_pose(name,day,4.4);p=blend_to_phone(a,standing(-55,0), (t-4.4)/.70);state='RISE'
        else:p=standing(-55,0);state='PHONE';phone=True
        contacts=[k for k in ('ankle_l','ankle_r') if abs(p[k][1]-SOLE)<1e-6]
    else:p,contacts,state,rep,lift=squat_pose(name,day,t)
    cx=CENTRES[name];screen={k:(cx+SX*x,y) for k,(x,y) in p.items()}
    rec={'name':name,'state':state,'points':screen,'world':p,'chains':FULL_CHAINS,'head_radius':HEAD_RADIUS,'line_width':LINE_WIDTH,'contacts':contacts,'phone':{'visible':phone},'facing':1.,'head_facing':1.,'strain':0.,'ground_contact':bool(contacts),'air_lift':lift,'rep':rep}
    if phone:rec['phone'].update(center=(screen['wrist_r'][0]+9,screen['wrist_r'][1]-10),size=(32,49),angle=18.)
    return rec

def evaluate_frame(n):
    assert 0<=n<N_FRAMES
    t=n/FPS;i=max(i for i,s in enumerate(STARTS) if t>=s);day=DAYS[i];local=t-STARTS[i]
    actors=[a for k in NAMES if (a:=actor(k,day,local)) is not None]
    counts={k:BASES[day][j]+(min(4,int(rep_clock(k,day,local)+1e-9)) if j==0 and day==1 else 0 if j==0 else int(rep_clock(k,day,local)+1e-9)) for j,k in enumerate(NAMES)}
    alpha=smooth(clamp(t/.22));cards=[]
    for j,start in enumerate(STARTS[1:],1):
        if start-.52<=t<start:alpha=min(alpha,1-smooth(clamp((t-(start-.52))/.24)));cards=[{'text':f'{DAYS[j]} DAYS LATER','alpha':smooth(clamp((t-(start-.32))/.12))}]
        if start<=t<start+.38:alpha=min(alpha,smooth(clamp((t-start)/.38)));cards=[{'text':f'{DAYS[j]} DAYS LATER','alpha':1-smooth(clamp((t-start)/.38))}]
    return {'time':t,'day':day,'local':local,'actors':actors,'counters':counts,'scene_alpha':alpha,'cards':cards,'weather':'rain' if day==100 else 'snow' if day==365 else 'none'}

def qa():
    import json
    from math import dist
    maxbone=maxfloor=maxstep=0.;minhead=1920.;last={};lastday=None;lastcounts=None;states=set();air={d:0 for d in DAYS};maxheight={d:0. for d in DAYS};ranges={};absent=0
    for n in range(N_FRAMES):
        f=evaluate_frame(n);day=f['day'];cur={}
        if lastcounts:assert all(f['counters'][k]>=lastcounts[k] for k in NAMES)
        lastcounts=f['counters'];assert len(f['actors'])>=2
        absent+=not any(a['name']=='motivation' for a in f['actors'])
        for a in f['actors']:
            name=a['name'];p=a['world'];s=a['points'];states.add(a['state'])
            for k in ('l','r'):
                for x,y,L in [('shoulder','elbow',77),('elbow','wrist',78),('hip','knee',84),('knee','ankle',84)]:maxbone=max(maxbone,abs(dist(p[x+'_'+k],p[y+'_'+k])-L))
            maxfloor=max(maxfloor,max(y-SOLE for x,y in p.values()),p['head'][1]+HEAD_RADIUS-GROUND)
            assert all(abs(p[k][1]-SOLE)<1e-6 for k in a['contacts'])
            if name!='motivation':
                x0=CENTRES[name];assert min(x for x,y in s.values())>=x0-180+LINE_WIDTH/2 and max(x for x,y in s.values())<=x0+180-LINE_WIDTH/2,(n,name,s)
                minhead=min(minhead,s['head'][1]-HEAD_RADIUS)
                key=f'{day}_{name}';bounds=ranges.setdefault(key,[2000.,0.]);bounds[0]=min(bounds[0],s['head'][1]);bounds[1]=max(bounds[1],s['head'][1])
                if name=='obsession' and not a['contacts']:air[day]+=1;maxheight[day]=max(maxheight[day],a['air_lift'])
                if day==365 and name=='discipline':assert a['contacts']==['ankle_r']
            if day==lastday and name in last:maxstep=max(maxstep,max(dist(s[k],last[name][k]) for k in s))
            cur[name]=s
        last=cur;lastday=day
    assert maxbone<1e-7 and maxfloor<1e-6 and maxstep<80. and minhead>1102.,(maxbone,maxfloor,maxstep,minhead)
    assert air[1]==0 and all(air[d]>0 for d in DAYS[1:]) and absent>1500
    assert {'TURN LEFT','WALK AWAY','PISTOL SQUATS','TUCK JUMPS','SWITCH JUMPS'}<=states
    for day in DAYS:
        for name in NAMES[1:]:
            duration=ENDS[DAYS.index(day)]-STARTS[DAYS.index(day)]
            assert all(rep_clock(name,day,(i+1)/FPS)>rep_clock(name,day,i/FPS) for i in range(round(duration*FPS)))
    return {'frames_checked':N_FRAMES,'max_bone_error':maxbone,'floor_penetration_px':maxfloor,'max_joint_step_px':maxstep,'minimum_head_top_px':minhead,'airborne_frames':air,'max_foot_lift_px':maxheight,'head_excursion_px':{k:round(b-a,2) for k,(a,b) in ranges.items()},'continuous_cadence':True,'final_counters':lastcounts,'states':sorted(states),'scope':'analytic QA only, actual visual review required'}

if __name__=='__main__':
    import json
    print(json.dumps(qa(),indent=2))
