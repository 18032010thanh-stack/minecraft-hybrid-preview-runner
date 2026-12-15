"""Deterministic semantic motion controls for original short-film acting."""
from copy import deepcopy
from dataclasses import dataclass
import math
from .rig import Pose


def clamp(v,a=0,b=1):return max(a,min(b,v))
def ease(t):t=clamp(t);return t*t*(3-2*t)
def smooth(t):t=clamp(t);return t*t*t*(t*(6*t-15)+10)
def lerp(a,b,t):return a+(b-a)*t

def progress(t,a,b):return clamp((t-a)/(b-a))
def cadence(t,on_twos=True,fps=30):return math.floor(t*fps/(2 if on_twos else 1))*(2 if on_twos else 1)/fps

def blend(a,b,t):
    if isinstance(a,(int,float)):return lerp(a,b,t)
    if isinstance(a,(tuple,list)):return tuple(blend(x,y,t) for x,y in zip(a,b))
    if isinstance(a,dict):return {k:blend(v,b.get(k,v),t) for k,v in a.items()}
    return a if t<1 else b

@dataclass
class Key:
    time:float
    pose:Pose
    interpolation:str='smooth'

class PoseTrack:
    def __init__(self,keys):self.keys=sorted(keys,key=lambda k:k.time)
    def sample(self,t):
        if t<=self.keys[0].time:return deepcopy(self.keys[0].pose)
        for a,b in zip(self.keys,self.keys[1:]):
            if a.time<=t<b.time:
                u=progress(t,a.time,b.time)
                u=0 if a.interpolation=='hold' else (u if a.interpolation=='linear' else smooth(u))
                result=deepcopy(a.pose)
                for field in ('center','radius','head_angle','head_offset','body_lean','squash','hands','feet','hip','gaze','blink','knee_bend'):
                    setattr(result,field,blend(getattr(a.pose,field),getattr(b.pose,field),u))
                # Emotional beats and phonemes switch intentionally, not as RGB morphs.
                result.expression=a.pose.expression;result.mouth=a.pose.mouth;result.foreground_hand=a.pose.foreground_hand
                return result
        return deepcopy(self.keys[-1].pose)


def blink(t,phase=0):
    u=(t+phase)%3.7
    if 3.48<u<3.58:return ease((u-3.48)/.1)
    if 3.58<=u<3.70:return 1-ease((u-3.58)/.12)
    return 0


def walking(t,center=(650,900),radius=120,speed=180,phase=0):
    stride=.36*radius;period=max(.35,4*stride/max(1,abs(speed)));cycle=(t/period+phase)%1
    p=Pose(center=(center[0],center[1]+radius*.018*(1-math.cos(4*math.pi*cycle))),radius=radius)
    for side,offset in [('L',0),('R',.5)]:
        u=(cycle+offset)%1
        if u<.5:relx=.36*(1-4*u);lift=0
        else:
            q=(u-.5)*2;relx=lerp(-.36,.36,ease(q));lift=.28*math.sin(math.pi*q)
        base=-.15 if side=='L' else .15
        p.feet[side]=(base+relx,4.04-lift);p.knee_bend[side]=lift*(1 if side=='L' else -1)
    swing=math.sin(math.tau*cycle)
    p.hands={'L':(-.67+.23*swing,2.32),'R':(.67-.23*swing,2.32)}
    p.head_angle=.018*math.sin(math.tau*cycle);p.blink=blink(t)
    return p


def reach(pose,side,target,start,end,t,anticipation=.12):
    p=deepcopy(pose);a=p.hands[side];u=progress(t,start,end)
    if u<anticipation:
        q=ease(u/anticipation);p.hands[side]=(a[0]-(target[0]-a[0])*.06*q,a[1]-(target[1]-a[1])*.06*q)
    else:p.hands[side]=blend(a,target,smooth((u-anticipation)/(1-anticipation)))
    p.foreground_hand=side;return p


def recoil(pose,t,impact,amount=.16,settle=.48):
    p=deepcopy(pose);u=t-impact
    if 0<=u<settle:
        envelope=math.exp(-6*u/settle);wave=math.sin(14*u/settle)
        p.center=(p.center[0]-p.radius*amount*wave*envelope,p.center[1]+p.radius*amount*.25*envelope)
        p.head_angle+=amount*wave*envelope;p.squash=(1+amount*.25*envelope,1-amount*.16*envelope)
    return p


def jump(pose,t,start,duration=.68,height=100):
    p=deepcopy(pose);u=progress(t,start,start+duration)
    if start<=t<=start+duration:
        p.center=(p.center[0],p.center[1]-4*height*u*(1-u));p.feet={k:(v[0],v[1]-.25*math.sin(math.pi*u)) for k,v in p.feet.items()};p.knee_bend={'L':.24*math.sin(math.pi*u),'R':-.24*math.sin(math.pi*u)}
    return recoil(p,t,start+duration,.12,.3)


def speech_mouth(t,cues):
    for start,end,pattern in cues:
        if start<=t<end:
            syllables=pattern.split();return syllables[int((t-start)*9)%len(syllables)]
    return ''
