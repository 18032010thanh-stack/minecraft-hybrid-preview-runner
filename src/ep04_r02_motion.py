"""EP04 R02 variable cadence and visible right-to-left departure.
Preserves the original skeleton dimensions, chapter cuts and planted geometry.
"""
from math import sin, cos, pi
from src.motion import clamp, smooth, two_bone

# Repetitions per second: short accelerating bursts, recovery, and renewed power.
# Derived from the rhythm contrast in EP01, not a literal pull-up speed copy.
RATE_KNOTS = {
    (1, 'discipline'): ((0,1.45),(1,2.0),(3,2.35),(5,1.6),(7.2,1.1),(9.1,1.5),(10.5,2.4),(12,2.1)),
    (1, 'obsession'): ((0,2.3),(.8,3.5),(2.1,4.0),(3.7,3.5),(5.2,2.15),(7.4,1.85),(9.3,3.1),(11.6,3.8),(12,3.4)),
    (30,'discipline'): ((0,1.35),(1.3,2.1),(3.6,2.4),(5.7,1.35),(7.5,1.9),(10,2.35)),
    (30,'obsession'): ((0,2.35),(1.4,3.2),(3.0,3.45),(5.5,1.95),(7.7,2.8),(10,3.35)),
    (100,'discipline'): ((0,1.15),(1.3,1.7),(3.6,1.85),(5.0,1.2),(7.5,1.8)),
    (100,'obsession'): ((0,1.55),(1.0,2.3),(2.8,2.5),(4.4,1.6),(6.1,2.1),(7.5,2.55)),
    (365,'discipline'): ((0,1.15),(1.4,1.7),(3.8,2.15),(6.4,1.25),(9,1.95),(12,2.2),(15,1.4),(18.5,2.3),(20.5,1.8)),
    (365,'obsession'): ((0,.88),(1.5,1.22),(4.0,1.55),(6.5,1.15),(9.3,1.45),(12.1,1.65),(15.0,1.2),(17.5,1.7),(20.5,1.8)),
}

def rep_clock(name, day, t):
    """Continuous integral of linearly interpolated rates: no phase reset."""
    if name == 'motivation':
        return max(0., t)/.82 if day == 1 else 0.
    knots = RATE_KNOTS[day,name]
    t=max(0.,t);cycles=0.
    for (a,r),(b,s) in zip(knots,knots[1:]):
        dt=max(0.,min(t,b)-a)
        cycles += dt*r + .5*(s-r)*dt*dt/(b-a)
        if t <= b:return cycles
    return cycles+(t-knots[-1][0])*knots[-1][1]

TURN_START=.40
TURN_END=1.02
WALK_END=3.90
STEP=.56
STRIDE=80.
SPEED=STRIDE/(STEP*.60)

def turn_progress(local):
    return smooth(clamp((local-TURN_START)/(TURN_END-TURN_START)))

def walk_clock(t):
    # Integral of smoothstep acceleration, matching displacement to gait phase.
    t=max(0.,t);ramp=.24
    if t>=ramp:return t-ramp/2
    u=t/ramp
    return ramp*(u**3-.5*u**4)

def standing_pose(x,t,walking=False,yaw=0.,sole=1559.,build=None):
    """Right-facing phone pose, pivot with two foot lifts, then left walk."""
    yaw=clamp(yaw);face=cos(pi*yaw);front=sin(pi*yaw)
    spread=6.+12.*front
    clock=walk_clock(t) if walking else 0.
    q=clock/STEP
    fade=smooth(clamp(t/.24)) if walking else 0.
    # Near-straight legs at the midpoint prevent a large IK bend-side jump.
    height=(167.9999-6.*abs(face)**2)*(1-fade)+(152.-2.*cos(4*pi*q))*fade
    hipy=sole-height
    theta=pi/2+.060*face+.025*face*fade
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
            w=add(e,vec(-.44-(pi-.88)*yaw,78))
        else:
            a=pi/2-.08*face+.36*sin(2*pi*(q+j*.5))*fade
            e=add(sh,vec(a,77));w=add(e,vec(a+.14*face,78))
        elbows[k]=e;wrists[k]=w
    return build(s,theta,ankles,wrists,elbows,knees,spread=spread)
