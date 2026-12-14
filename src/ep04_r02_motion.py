"""EP04 R02 variable cadence and visible right-to-left departure.
Preserves the original skeleton dimensions, chapter cuts and planted geometry.
"""
from math import sin, cos, pi
from src.motion import clamp, smooth, two_bone

# Discrete EP01-style sets: distinct explosive bursts and real pauses at the top.
# Values are cycle durations in seconds, not playback speed multipliers.
SETS = {
    (1,'discipline'): ((.22,(.48,.43,.40,.39,.43,.52,.65,.80)),(5.30,(.76,.65,.55,.47,.42)),(9.15,(.51,.45,.39,.36,.36,.40))),
    (1,'obsession'): ((.22,(.23,.20,.18,.165,.16,.16,.17,.18,.16,.15,.16,.17,.19,.21,.24,.26)),(4.10,(.39,.33,.28,.25,.22,.19,.18,.17,.16,.17,.18,.22)),(8.75,(.28,.24,.21,.19,.18,.17,.16,.16,.17,.18,.18,.19,.21,.24))),
    (30,'discipline'): ((.30,(.48,.44,.40,.37,.37,.40,.48)),(4.65,(.70,.57,.49,.43,.38)),(7.85,(.46,.39,.36,.34,.36))),
    (30,'obsession'): ((.25,(.28,.24,.21,.19,.18,.18,.19,.20,.21,.23,.25)),(3.65,(.35,.29,.24,.22,.20,.19,.20,.23)),(7.05,(.27,.23,.21,.19,.18,.18,.19,.21,.24,.28))),
    (100,'discipline'): ((.25,(.72,.63,.55,.49,.45,.47)),(4.30,(.64,.54,.47,.42,.45))),
    (100,'obsession'): ((.25,(.43,.37,.32,.29,.27,.25,.25,.27)),(3.50,(.39,.34,.30,.27,.25,.24,.25,.28)),(6.25,(.34,.29,.25,.24))),
    (365,'discipline'): ((.35,(.92,.82,.73,.65,.58,.56)),(6.15,(.80,.65,.56,.49,.46,.46,.50)),(12.00,(.73,.60,.51,.47,.45,.43,.45)),(17.20,(.63,.54,.47,.43,.42,.44))),
    (365,'obsession'): ((.28,(1.30,1.12,.98,.88)),(5.50,(1.02,.85,.76,.72)),(10.05,(.82,.73,.65,.59,.56,.55)),(15.20,(.72,.66,.58,.54,.51,.49,.48,.49,.52))),
}

def rep_clock(name, day, t):
    if name == 'motivation':return max(0.,t)/.82 if day==1 else 0.
    done=0
    for start,durations in SETS[day,name]:
        if t<=start:return float(done)
        for duration in durations:
            if t<start+duration-1e-10:return done+(t-start)/duration
            start+=duration;done+=1
    return float(done)

TURN_START=.38
TURN_END=1.25
WALK_END=3.90
STEP=.52
STRIDE=84.
SPEED=STRIDE/(STEP*.60)

def turn_progress(local):
    # The head leads; shoulders and hips follow after a short anticipation.
    return smooth(clamp((local-.66)/(TURN_END-.66)))

def head_progress(local):
    return smooth(clamp((local-TURN_START)/.46))

def walk_clock(t):
    # Integral of smoothstep acceleration, matching displacement to gait phase.
    t=max(0.,t);ramp=.24
    if t>=ramp:return t-ramp/2
    u=t/ramp
    return ramp*(u**3-.5*u**4)

def standing_pose(x,t,walking=False,yaw=0.,sole=1559.,build=None,head_yaw=None,lower=0.):
    """Right-facing phone pose, pivot with two foot lifts, then left walk."""
    yaw=clamp(yaw);face=cos(pi*yaw);front=sin(pi*yaw);gaze=cos(pi*(yaw if head_yaw is None else head_yaw))
    spread=6.+12.*front
    clock=walk_clock(t) if walking else 0.
    q=clock/STEP
    fade=smooth(clamp(t/.24)) if walking else 0.
    # Near-straight legs at the midpoint prevent a large IK bend-side jump.
    height=(167.9999-6.*abs(face)**2)*(1-fade)+(152.-2.*cos(4*pi*q))*fade
    hipy=sole-height
    theta=pi/2+.095*face+.055*face*fade
    s=(x-92*cos(theta),hipy-92*sin(theta))
    ankles={};knees={};wrists={};elbows={}
    def vec(a,l):return (cos(a)*l,sin(a)*l)
    def add(a,b):return a[0]+b[0],a[1]+b[1]
    for j,k in enumerate(('l','r')):
        off=(-spread,spread)[j];u=(q+j*.5)%1
        dx=off*1.35*abs(face)
        lift=-10*sin(pi*clamp(yaw*2-j))
        if walking:
            if u<.60:target=-STRIDE/2+STRIDE*u/.60;dy=0.
            else:
                f=(u-.60)/.40;target=STRIDE/2-STRIDE*smooth(f);dy=-28*sin(pi*f)
            dx+=(target-dx)*fade;lift=dy*fade
        # Keep foot targets within fixed leg reach even at the pivot midpoint.
        an=(x+off+dx,sole+lift);hp=(x+off,hipy)
        ankles[k]=an;knees[k]=two_bone(hp,an,'r' if face>=0 else 'l',84,84)
        sh=(s[0]+off,s[1])
        if k=='r':
            e=add(sh,vec(pi/2-.14*face,77))
            # Phone sweeps visibly from forward right across the chest to left.
            w=add(e,vec((-.44-(pi-.88)*yaw)*(1-lower)+(pi/2-.38*face)*lower,78))
        else:
            a=pi/2-.08*face+.36*sin(2*pi*(q+j*.5))*fade
            e=add(sh,vec(a,77));w=add(e,vec(a+.14*face,78))
        elbows[k]=e;wrists[k]=w
    p=build(s,theta,ankles,wrists,elbows,knees,spread=spread)
    # The round silhouette alone cannot indicate which way the head points.
    # A directional neck/head tilt precedes the torso turn, keeping the 38px neck.
    p['head']=add(p['neck'],vec(-pi/2+.29*gaze,38.))
    return p
