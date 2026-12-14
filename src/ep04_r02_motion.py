"""EP04 R02 variable cadence and visible right-to-left departure.
Preserves the original skeleton dimensions, chapter cuts and planted geometry.
"""
from math import sin, cos, pi
from src.motion import clamp, smooth, two_bone

# R04: continuous cadence, not sets. Each rate transition is smooth and
# integrated exactly; no stopped phase or resets within a chapter.
RATE_KNOTS = {
    (1,'discipline'): ((0,1.40),(1.5,1.95),(4.3,2.25),(6.9,1.30),(9.2,1.75),(12,2.45)),
    (1,'obsession'): ((0,2.55),(1.4,4.25),(3.2,5.55),(5.0,3.05),(7.3,2.40),(9.4,4.20),(12,5.80)),
    (30,'discipline'): ((0,1.35),(2.3,2.25),(5.3,1.40),(8.0,1.95),(10,2.65)),
    (30,'obsession'): ((0,2.45),(2.0,3.85),(4.7,2.25),(7.4,3.10),(10,4.35)),
    (100,'discipline'): ((0,1.18),(2.2,1.75),(4.7,1.20),(7.5,2.05)),
    (100,'obsession'): ((0,1.55),(1.8,2.65),(4.3,1.85),(6.0,2.35),(7.5,3.05)),
    (365,'discipline'): ((0,1.05),(3.5,1.60),(7.0,1.22),(11.0,1.82),(15.3,1.45),(20.5,2.25)),
    (365,'obsession'): ((0,.88),(3.5,1.25),(6.8,1.05),(10.2,1.45),(13.8,1.20),(17.3,1.68),(20.5,1.95)),
}

def rep_clock(name,day,t):
    if name == 'motivation':return max(0.,t)/.82 if day==1 else 0.
    t=max(0.,t);knots=RATE_KNOTS[day,name];done=0.
    for (a,r),(b,s) in zip(knots,knots[1:]):
        dt=b-a;u=clamp((t-a)/dt)
        done+=dt*(r*u+(s-r)*(u**3-.5*u**4))
        if t<=b:return done
    return done+(t-knots[-1][0])*knots[-1][1]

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
