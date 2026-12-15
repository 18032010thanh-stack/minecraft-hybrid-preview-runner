"""EP05 shadowboxing concept: deterministic original choreography.
Provisional next-episode subject; no human opponent, no reference video pixels.
Preserve EP01 head/stroke/arm identity and EP04 fixed-length leg rig.
"""
from bisect import bisect_right
from math import cos, sin, pi, hypot
from src.motion import HEAD_RADIUS, LINE_WIDTH, CENTRES, FULL_CHAINS, two_bone, clamp, smooth
from src.ep04 import build, add, v, actor as ep04_actor

FPS=60
N_FRAMES=3000
DAYS=(1,30,100,365)
STARTS=(0.,15.5,25.,36.)
ENDS=(15.5,25.,36.,50.)
SOLE=1559.
GROUND=1570.
SX=.76
NAMES=tuple(CENTRES)
BASES={1:(0,0,0),30:(5,1450,5310),100:(5,4932,18240),365:(5,17130,65250)}
SKILLS={1:('FIRST ROUND','JAB / CROSS','FAST COMBO'),30:('QUIT','FOOTWORK','COUNTER COMBO'),100:('LEFT','HOOK / CROSS','SLIP AND STRIKE'),365:('LEFT','COMBINATIONS','LIGHTNING COMBO')}
# Continuous, smoothly varying combination clock. Rest beats are active guard,
# slip or footwork, not a frozen pose. Fictional cumulative training counts.
COMBOS={
 (1,'discipline'):'JCJCJCR', (1,'obsession'):'JCJCCJCR',
 (30,'discipline'):'JCSJCJR', (30,'obsession'):'JCSJCHCJR',
 (100,'discipline'):'JCHCJUS', (100,'obsession'):'SJCHCUCJCSJC',
 (365,'discipline'):'JCHCUCSJCR', (365,'obsession'):'SJCHCUCJHCUCJC',
}
RATES={1:((1.45,1.95,2.40),(2.05,3.45,4.15)),30:((1.60,2.10,2.50),(2.35,3.55,4.35)),100:((1.80,2.25,2.75),(2.60,3.80,4.50)),365:((1.90,2.55,3.00),(2.80,4.00,4.65))}
def schedule():
    tracks={(1,'motivation'):tuple((a,b,c) for a,b,c in ((.35,1.07,'J'),(1.07,1.83,'C'),(1.83,2.69,'J'),(2.69,3.61,'C'),(3.61,4.63,'J')))}
    for (day,name),combo in COMBOS.items():
        limit=ENDS[DAYS.index(day)]-STARTS[DAYS.index(day)]
        lo,mid,hi=RATES[day][name=='obsession'];start=.10;events=[];j=0
        while start<limit:
            ramp=smooth(start/limit);rate=(lo+(hi-lo)*ramp)*(.86+.14*cos(2*pi*start/4.7))
            rate=max(lo,rate);action=combo[j%len(combo)];duration=(1.35 if action in 'SR' else 1.0)/rate
            events.append((start,start+duration,action));start+=duration;j+=1
        tracks[day,name]=tuple(events)
    return tracks
TRACKS=schedule()
START_KEYS={k:tuple(x[0] for x in e) for k,e in TRACKS.items()}
IMPACTS={k:tuple(a+(b-a)*.48 for a,b,c in e if c in 'JCHU') for k,e in TRACKS.items()}

def envelope(u):
    # Wind-up, sharp acceleration, brief extension, recoil. No constant velocity.
    if u<.16:return -.14*smooth(u/.16)
    if u<.48:return -.14+1.14*smooth((u-.16)/.32)
    return 1-smooth((u-.48)/.52)

def pose_input(day,name,t):
    key=(day,name);events=TRACKS.get(key,())
    if not events:return '',0.,0.,0.
    i=bisect_right(START_KEYS[key],t)-1
    if i>=0 and t<events[i][1]:
        a,b,action=events[i];u=clamp((t-a)/(b-a))
        return action,u,envelope(u),1.
    prev_end=events[i][1] if i>=0 else -10.
    next_start=events[i+1][0] if i+1<len(events) else 100.
    ready=max(smooth((.42-(t-prev_end))/.42),smooth((.42-(next_start-t))/.42))
    return '',0.,0.,ready

def elbow_down(sh,wr):
    a=two_bone(sh,wr,'l',77,78);b=two_bone(sh,wr,'r',77,78)
    return max((a,b),key=lambda p:p[1])

def actor(name,day,t):
    if name=='motivation' and day>=30:
        return ep04_actor(name,day,t)
    action,u,power,ready=pose_input(day,name,t)
    active=action in ('J','C','H','U');effort=max(0.,power) if active else 0.
    slip=sin(pi*u)**2 if action=='S' else 0.
    roll=sin(pi*u)**2 if action=='R' else 0.
    idle=1-ready; trained=name!='motivation'
    side='r' if action in ('J','H') else 'l'
    twist=effort*(1. if side=='l' else -.65)
    if action=='H':twist=-1.15*effort
    if action=='U':twist=.85*effort
    beat=2*pi*t*(.85 if day==1 else 1.20 if day==30 else 1.38 if day==100 else 1.5)
    bounce=sin(beat)*ready;breath=sin(2*pi*t/1.9)
    # Each foot has one swing arc per period; never lift both feet together.
    ankles={}
    for k,base,offset in [('l',-50.,0.),('r',48.,.5)]:
        q=(beat/(2*pi)+offset)%1.;z=sin(pi*q/.32)**2 if trained and day>=30 and q<.32 else 0.
        ankles[k]=(base+23*z,SOLE-15*z)
    contacts=['ankle_'+k for k,p in ankles.items() if abs(p[1]-SOLE)<1e-6]
    px=6*bounce+12*effort-24*slip-12*roll+8*twist+8*min(0.,power)
    hipy=SOLE-(140+2.5*bounce-22*slip-14*roll-8*idle+4*effort+1.5*breath*idle)
    theta=pi/2+.06+.25*effort-.30*slip+.12*roll+.07*idle
    pelvis=(px,hipy);chest=add(pelvis,v(theta,-92))
    neck=add(chest,v(theta,-12));head=add(neck,v(-pi/2+.09+.20*effort-.24*slip+.20*idle,38.))
    pts={'pelvis':pelvis,'chest':chest,'neck':neck,'head':head}
    spread=13.+8.*twist+3.*bounce
    for k,sign in [('l',-1.),('r',1.)]:
        hp=add(pelvis,(sign*(9+3*twist),0));sh=add(chest,(sign*spread,sign*4*twist))
        an=ankles[k];knee=two_bone(hp,an,'r',84,84)
        gx,gy=(55.,-26.) if k=='r' else (47.,-20.)
        dx=gx*ready+12*idle;dy=gy*ready+126*idle
        if active and k==side:
            q=clamp(effort)
            # Jab: long straight. Cross: rear shoulder drive. Hook: bent arm
            # sweeping across chest. Uppercut: distinct low-to-high arc.
            tx,ty={'J':(143.,-12.),'C':(147.,-2.),'H':(88.,-36.),'U':(61.,-117.)}[action]
            dx+=(tx-gx)*q+20*min(0.,power)
            dy+=(ty-gy)*q
            if action=='H':dx+=32*sin(pi*q);dy-=27*sin(pi*q)
            if action=='U':dy+=57*sin(pi*q);dx-=12*sin(pi*q)
        elif active:
            dx-=8*effort;dy-=9*effort
        if action=='S':dx-=9*slip;dy-=15*slip
        if action=='R':dx-=11*roll;dy+=15*roll
        wr=add(sh,(dx,dy));el=elbow_down(sh,wr)
        pts.update({'hip_'+k:hp,'knee_'+k:knee,'ankle_'+k:an,'shoulder_'+k:sh,'elbow_'+k:el,'wrist_'+k:wr})
    cx=CENTRES[name];screen={k:(cx+SX*x,y) for k,(x,y) in pts.items()}
    return {'name':name,'state':action or ('GUARD' if ready>.8 else 'REST'),
        'points':screen,'world':pts,'chains':FULL_CHAINS,'head_radius':HEAD_RADIUS,'line_width':LINE_WIDTH,
        'contacts':contacts,'phone':{'visible':False},'facing':1.,'head_facing':1.,
        'strain':effort,'strike':action,'strike_side':side if active else None,'power':effort,'ground_contact':bool(contacts)}

def evaluate_frame(n):
    assert 0<=n<N_FRAMES
    t=n/FPS;i=max(i for i,s in enumerate(STARTS) if t>=s);day=DAYS[i];local=t-STARTS[i]
    actors=[a for k in NAMES if (a:=actor(k,day,local)) is not None]
    for a in actors:
        a.setdefault('strike_side',None);a.setdefault('strike','');a.setdefault('power',0.)
    counters={k:BASES[day][j]+bisect_right(IMPACTS.get((day,k),()),local+1e-9) for j,k in enumerate(NAMES)}
    alpha=smooth(t/.22);cards=[]
    for j,start in enumerate(STARTS[1:],1):
        if start-.72<=t<start:
            alpha=min(alpha,1-smooth((t-(start-.72))/.24));cards=[{'text':f'{DAYS[j]} DAYS LATER','alpha':smooth((t-(start-.50))/.18)}]
        if start<=t<start+.42:
            alpha=min(alpha,smooth((t-start)/.42));cards=[{'text':f'{DAYS[j]} DAYS LATER','alpha':1-smooth((t-start)/.42)}]
    return {'time':t,'day':day,'local':local,'actors':actors,'counters':counters,'scene_alpha':alpha,'cards':cards,'weather':'rain' if day==100 else 'snow' if day==365 else 'none'}

def qa():
    import math
    maxbone=maxfloor=maxstep=0.;last={};lastday=None;prevcounts=None;states=set();minspan=1e9;peak={}
    for n in range(N_FRAMES):
        f=evaluate_frame(n)
        if prevcounts:assert all(f['counters'][k]>=prevcounts[k] for k in NAMES)
        prevcounts=f['counters'];cur={}
        for a in f['actors']:
            p=a['world'];s=a['points'];states.add(a['state'])
            for k in ('l','r'):
                for x,y,L in [('shoulder','elbow',77),('elbow','wrist',78),('hip','knee',84),('knee','ankle',84)]:
                    maxbone=max(maxbone,abs(math.dist(p[x+'_'+k],p[y+'_'+k])-L))
            maxfloor=max(maxfloor,max(y-SOLE for x,y in p.values()))
            assert all(abs(p[k][1]-SOLE)<1e-7 for k in a['contacts'])
            if a['name']!='motivation' or f['day']==1:
                assert min(x for x,y in s.values())-LINE_WIDTH/2>0 and max(x for x,y in s.values())+LINE_WIDTH/2<1080
                assert a['contacts']
            if a['name']!='motivation':minspan=min(minspan,SOLE-(s['head'][1]-HEAD_RADIUS))
            if lastday==f['day'] and a['name'] in last:
                maxstep=max(maxstep,max(math.dist(s[k],last[a['name']][k]) for k in s))
            cur[a['name']]=s
        last=cur;lastday=f['day']
    assert maxbone<1e-7 and maxfloor<1e-7 and maxstep<85.,(maxbone,maxfloor,maxstep)
    assert minspan>270 and {'J','C','H','U','S','R','REST','GUARD','TURN LEFT','WALK AWAY'}<=states
    for d in DAYS:
        peak[d]=round(1/min(b-a for a,b,c in TRACKS[d,'obsession'] if c in 'JCHU'),3)
        for name in ('discipline','obsession'):
            seq=TRACKS[d,name];assert abs(seq[0][0]-.10)<1e-8
            assert all(abs(a[1]-b[0])<1e-9 for a,b in zip(seq,seq[1:]))
            assert seq[-1][1]>=ENDS[DAYS.index(d)]-STARTS[DAYS.index(d)]
    # Compare wrist-to-shoulder vectors at real apex poses (not just action names).
    apex={}
    for a,b,c in TRACKS[365,'obsession']:
        if c not in 'JCHU' or c in apex:continue
        actor_at=actor('obsession',365,a+(b-a)*.48);side=actor_at['strike_side'];p=actor_at['world'];x,y=p['wrist_'+side];u,v=p['shoulder_'+side];apex[c]=(round(x-u,2),round(y-v,2))
    assert len(apex)==4 and apex['U'][1]<-100 and apex['H'][0]<100 and apex['J'][0]>140 and apex['C'][0]>140

    return {'frames_checked':N_FRAMES,'max_bone_error_px':maxbone,'max_floor_penetration_px':maxfloor,'max_joint_step_px':maxstep,'min_standing_silhouette_height_px':minspan,'peak_scheduled_strikes_per_second':peak,'states':sorted(states),'apex_wrist_vectors':apex,'continuous_combo_tracks':True,'counters':prevcounts,'scope':'analytic R02 full timeline; visual review required'}

if __name__=='__main__':
    import json
    print(json.dumps(qa(),indent=2))
