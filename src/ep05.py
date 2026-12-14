"""EP05 shadowboxing concept: deterministic original choreography.
Provisional next-episode subject; no human opponent, no reference video pixels.
Preserve EP01 head/stroke/arm identity and EP04 fixed-length leg rig.
"""
from bisect import bisect_right
from math import cos, sin, pi, hypot
from src.motion import HEAD_RADIUS, LINE_WIDTH, CENTRES, FULL_CHAINS, two_bone, clamp, smooth
from src.ep04 import build, add, v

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
SKILLS={1:('FIRST ROUND','JAB / CROSS','FAST COMBO'),30:('GAVE UP','FOOTWORK','COUNTER COMBO'),100:('NO TRAINING','HOOK / CROSS','SLIP AND STRIKE'),365:('NO TRAINING','COMBINATIONS','LIGHTNING COMBO')}
# (local start, sequence of hand/strike, intervals). J=lead jab, C=rear cross,
# H=lead hook, U=rear uppercut, S=defensive slip; S never increments counter.
SETS={
 (1,'motivation'):((.35,'JCJCJ',(.72,.76,.86,.92,1.02)),),
 (1,'discipline'):((.22,'JCJCJC',(.62,.55,.50,.48,.57,.66)),(6.3,'JCJCJC',(.58,.52,.46,.44,.48,.56)),(11.2,'JCHC',(.55,.48,.51,.52))),
 (1,'obsession'):((.23,'JCJCJCHCJCJCUC',(.31,.27,.23,.20,.18,.17,.21,.17,.16,.17,.18,.20,.22,.23)),(4.65,'JCJCHCJCJC',(.32,.26,.22,.19,.18,.21,.19,.18,.18,.21)),(9.7,'JCJCHCJCUCJC',(.25,.22,.20,.18,.19,.17,.16,.19,.18,.17,.18,.20))),
 (30,'discipline'):((.45,'JCSJCJCH',(.55,.50,.54,.47,.48,.53,.50,.56)),(5.65,'JCHCJC',(.50,.45,.48,.45,.43,.50))),
 (30,'obsession'):((.36,'JCSJCHCJCJCUC',(.26,.22,.32,.21,.19,.21,.18,.18,.18,.18,.21,.19,.19)),(4.3,'JCSJCJCHC',(.23,.21,.29,.19,.18,.18,.20,.18,.19)),(7.25,'JCHCJC',(.20,.18,.20,.17,.17,.19))),
 (100,'discipline'):((.40,'JCHCJCUC',(.56,.50,.55,.49,.48,.52,.54,.50)),(5.90,'JCSJCHC',(.50,.47,.52,.43,.45,.49,.48))),
 (100,'obsession'):((.30,'SJCHCUCJCSJC',(.32,.23,.20,.21,.22,.23,.19,.18,.18,.28,.19,.19)),(4.1,'JCJCHCSJCUC',(.24,.21,.19,.18,.20,.18,.27,.19,.18,.20,.19)),(7.65,'SJCHCJCJC',(.27,.21,.19,.20,.18,.17,.17,.18,.19))),
 (365,'discipline'):((.42,'JCHCJCSJC',(.52,.47,.50,.46,.48,.49,.54,.45,.47)),(6.1,'JCHCUCJC',(.48,.44,.48,.43,.49,.44,.43,.46)),(11.3,'JCHC',(.45,.43,.48,.44))),
 (365,'obsession'):((.32,'SJCHCUCJCJC',(.34,.25,.23,.24,.22,.25,.22,.21,.20,.19,.20)),(4.15,'JCSJCHCUCJCJC',(.22,.20,.28,.19,.18,.20,.17,.21,.17,.17,.16,.17,.18)),(8.2,'SJCHCUCJCJCHCJC',(.27,.19,.17,.19,.16,.20,.16,.16,.15,.15,.16,.18,.16,.16,.18)),(12.0,'JCJCHCUCJC',(.17,.16,.15,.15,.17,.15,.19,.16,.16,.19))),
}

def schedule():
    tracks={}
    for key,sets in SETS.items():
        events=[]
        limit=ENDS[DAYS.index(key[0])]-STARTS[DAYS.index(key[0])]
        for start,combo,durations in sets:
            assert len(combo)==len(durations),(key,combo)
            for action,duration in zip(combo,durations):
                assert duration>0 and start+duration<limit-.10,(key,start,duration,limit)
                assert not events or start>=events[-1][1]-1e-9,(key,start)
                events.append((start,start+duration,action))
                start+=duration
        tracks[key]=tuple(events)
    return tracks
TRACKS=schedule()
START_KEYS={k:tuple(x[0] for x in e) for k,e in TRACKS.items()}
IMPACTS={k:tuple(a+(b-a)*.48 for a,b,c in e if c!='S') for k,e in TRACKS.items()}

def envelope(u):
    # Wind-up, sharp acceleration, brief extension, recoil. No constant velocity.
    if u<.18:return -.12*smooth(u/.18)
    if u<.48:return -.12+1.12*smooth((u-.18)/.30)
    if u<.56:return 1.
    return 1-smooth((u-.56)/.44)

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
    action,u,power,ready=pose_input(day,name,t)
    slip=sin(pi*u) if action=='S' else 0.
    active=action in 'JCHU' and bool(action)
    effort=max(0.,power) if active else 0.
    breathing=sin(2*pi*t/(1.65 if name=='obsession' else 2.2))
    idle=1-ready
    # Grounded staggered feet: root leads strike but does not slide in a rest.
    px=9*power*(action!='S')-18*slip
    hipy=SOLE-(148-8*idle-12*slip-4*effort+1.5*breathing*idle)
    theta=pi/2+.05+.17*effort-.22*slip+.07*idle
    pelvis=(px,hipy);chest=add(pelvis,v(theta,-92))
    ankles={'l':(-48.,SOLE),'r':(43.,SOLE)}
    knees={};wrists={};elbows={};strike_side='l' if action in ('J','H') else 'r'
    for k,off in [('l',-8.),('r',8.)]:
        hp=add(pelvis,(off,0));knees[k]=two_bone(hp,ankles[k],'r',84,84)
        sh=add(chest,(off,0));guard=(43. if k=='l' else 59.,-14. if k=='l' else -22.)
        lower=(18. if k=='l' else 28.,123. if k=='l' else 116.)
        dx=guard[0]*ready+lower[0]*idle;dy=guard[1]*ready+lower[1]*idle
        if active and k==strike_side:
            # Uppercut and hook are distinct 2.5D paths, not only faster jabs.
            q=clamp(effort);angle={'J':-.13,'C':-.06,'H':.10-.35*q,'U':.36-1.10*q}[action]
            reach={'J':151.,'C':150.,'H':130.,'U':124.}[action]
            target=v(angle,reach);dx+=(target[0]-guard[0])*q;dy+=(target[1]-guard[1])*q
            dx+=12*min(0.,power)
        wr=add(sh,(dx,dy));wrists[k]=wr;elbows[k]=elbow_down(sh,wr)
    pts=build(chest,theta,ankles,wrists,elbows,knees,spread=8.)
    # Look ahead during strikes; lower the head and guard during fatigue.
    pts['head']=add(pts['neck'],v(-pi/2+.12+.20*idle,38.))
    cx=CENTRES[name];screen={k:(cx+SX*x,y) for k,(x,y) in pts.items()}
    return {'name':name,'state':action or ('GUARD' if ready>.8 else 'REST'),
        'points':screen,'world':pts,'chains':FULL_CHAINS,'head_radius':HEAD_RADIUS,'line_width':LINE_WIDTH,
        'contacts':['ankle_l','ankle_r'],'phone':{'visible':False},'facing':1.,'head_facing':1.,
        'strain':effort,'strike':action,'strike_side':strike_side if active else None,'power':effort,'ground_contact':True}

def evaluate_frame(n):
    assert 0<=n<N_FRAMES
    t=n/FPS;i=max(i for i,s in enumerate(STARTS) if t>=s);day=DAYS[i];local=t-STARTS[i]
    actors=[actor(k,day,local) for k in NAMES]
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
            assert min(x for x,y in s.values())-LINE_WIDTH/2>0 and max(x for x,y in s.values())+LINE_WIDTH/2<1080
            minspan=min(minspan,SOLE-(s['head'][1]-HEAD_RADIUS))
            if lastday==f['day'] and a['name'] in last:
                maxstep=max(maxstep,max(math.dist(s[k],last[a['name']][k]) for k in s))
            cur[a['name']]=s
        last=cur;lastday=f['day']
    assert maxbone<1e-7 and maxfloor<1e-7 and maxstep<75.,(maxbone,maxfloor,maxstep)
    assert minspan>270 and {'J','C','H','U','S','REST','GUARD'}<=states
    for d in DAYS:peak[d]=round(1/min(b-a for a,b,c in TRACKS[d,'obsession'] if c!='S'),3)
    return {'frames_checked':N_FRAMES,'max_bone_error_px':maxbone,'max_floor_penetration_px':maxfloor,'max_joint_step_px':maxstep,'min_standing_silhouette_height_px':minspan,'peak_scheduled_strikes_per_second':peak,'states':sorted(states),'counters':prevcounts,'scope':'analytic prototype only; not visual approval or fitness advice'}

if __name__=='__main__':
    import json
    print(json.dumps(qa(),indent=2))
