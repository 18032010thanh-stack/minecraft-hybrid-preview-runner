"""Authored native chicken drawings with explicit beak and foot contacts.

Shares the hero's editable mesh/Bezier primitives. No raster artwork or source
recording is read. The side-view silhouette is drawn separately from the hero.
"""
from dataclasses import dataclass, field
import math

from mathutils import Vector

from .. import native as N
from .rig import HeroRig, BLACK, WHITE, _circle


@dataclass
class ChickenPose:
    center:tuple=(920,1223)
    radius:float=60
    facing:int=-1
    squash:tuple=(1,1)
    head_angle:float=0
    wing:float=0
    expression:str='curious'
    foot_pins:dict=field(default_factory=dict)
    beak_pin:tuple|None=None


class ChickenRig(HeroRig):
    BEAK_DEPTH=.80
    FOOT_DEPTH=.61

    def __init__(self,name='OriginalChicken'):
        super().__init__(name)
        self.root['rig_kind']='AUTHORED_NATIVE_CARTOON_CHICKEN'
        self.root['controls']='side view, facing, head angle, beak pin, foot pins, wing, expression'
        self.beak_pixels=None

    def update(self,pose):
        if pose.facing not in (-1,1):raise ValueError('Chicken facing must be -1 or 1')
        self.pose_state=pose
        for obj in self.objects.values():obj.hide_render=True
        r=pose.radius;f=pose.facing;cx,cy=pose.center

        def body(xy):
            x,y=xy
            return cx+f*x*r*pose.squash[0],cy+y*r*pose.squash[1]

        def head_unpinned(xy):
            x,y=xy;c,s=math.cos(pose.head_angle),math.sin(pose.head_angle)
            return body((.72+x*c-y*s,-.35+x*s+y*c))

        beak_local=(.92,.08)
        raw_beak=head_unpinned(beak_local)
        shift=(0,0) if pose.beak_pin is None else tuple(a-b for a,b in zip(pose.beak_pin,raw_beak))

        def head(xy):
            x,y=head_unpinned(xy)
            return x+shift[0],y+shift[1]

        for side,x in (('L',-.32),('R',.30)):
            foot=tuple(pose.foot_pins.get(side,body((x,1.70))))
            hip=body((x,.80));knee=((hip[0]+foot[0])/2,foot[1]-.25*r)
            self._stroke('leg_'+side,[hip,knee,foot],.10*r,self.FOOT_DEPTH)
            self._stroke('toes_'+side,[(foot[0]-.14*r,foot[1]),foot,(foot[0]+.19*r,foot[1])],.08*r,self.FOOT_DEPTH+.001,color=(237,172,47))
            self.foot_pixels[side]=foot
        tail=[body(p) for p in [(-.65,.28),(-1.28,-.22),(-1.17,.32),(-.95,.64)]]
        self._fill('tail',tail,WHITE,.615);self._stroke('tail_outline',tail,.10*r,.616,True)
        torso=[body(p) for p in _circle(0,.35,1,.70,56)]
        self._fill('body',torso,WHITE,.62);self._stroke('body_outline',torso,.11*r,.621,True)
        neck=[body((.18,-.10)),body((.70,.35)),head((.25,.35)),head((-.35,.10))]
        self._fill('neck',neck,WHITE,.63)
        wing=[body(p) for p in [(-.40,.12),(-.16-.30*pose.wing,.55-.78*pose.wing),(.30,.45)]]
        self._stroke('wing',wing,.075*r,.65,color=(89,92,94))
        silhouette=[head(p) for p in _circle(0,0,.52,.54,48)]
        self._fill('head',silhouette,WHITE,.70);self._stroke('head_outline',silhouette,.105*r,.71,True)
        comb=[head(p) for p in [(-.31,-.43),(-.34,-.71),(-.16,-.60),(-.04,-.82),(.08,-.61),(.28,-.70),(.29,-.40)]]
        self._fill('comb',comb,(210,55,46),.72);self._stroke('comb_outline',comb,.065*r,.721,True)
        beak=[head(p) for p in [(.43,-.08),beak_local,(.43,.24)]]
        self._fill('beak',beak,(242,180,48),.79);self._stroke('beak_outline',beak,.065*r,self.BEAK_DEPTH,True)
        wattle=[head(p) for p in _circle(.34,.42,.13,.21,28)]
        self._fill('wattle',wattle,(210,55,46),.73);self._stroke('wattle_outline',wattle,.045*r,.731,True)
        if pose.expression=='bliss':
            eye=[head(p) for p in [(.02,-.07),(.13,-.15),(.25,-.07)]]
            self._stroke('eye_closed',eye,.065*r,.76)
        else:
            eye=[head(p) for p in _circle(.13,-.10,.075,.095,24)]
            self._fill('eye',eye,BLACK,.76)
        self.beak_pixels=head(beak_local)
        self.root['expression']=pose.expression;self.root['facing']=f
        return self

    def beak_world(self):
        return self.root.matrix_world@Vector(N.point(*self.beak_pixels,self.BEAK_DEPTH))

    def foot_world(self,side):
        return self.root.matrix_world@Vector(N.point(*self.foot_pixels[side],self.FOOT_DEPTH))


def body_left_at_y(pose,y):
    """Left silhouette of the drawn body, including its constant ink width."""
    r=pose.radius;cx,cy=pose.center
    normalized=(y-(cy+.35*r*pose.squash[1]))/(.70*r*pose.squash[1])
    if abs(normalized)>1:raise ValueError('Piston contact lies outside chicken torso')
    return cx-r*pose.squash[0]*math.sqrt(max(0,1-normalized*normalized))-.055*r
