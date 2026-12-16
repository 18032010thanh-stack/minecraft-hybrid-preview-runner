"""Reusable Blender-native 2D puppet for ORIGINAL shorts, authored from ratios.

This module reads no video, image, contour recording, or per-frame reference.
Each eye, mouth, limb and pose is a native mesh/Bezier controlled analytically.
Minecraft props attach to world-space controls without flattening their depth.
"""
from dataclasses import dataclass,field
import math
import bpy
from mathutils import Vector,Matrix
from mathutils.geometry import tessellate_polygon
from .. import native as N

BLACK=(0,0,0);WHITE=(255,255,255);ORANGE=(255,158,65)

@dataclass
class Pose:
    center:tuple=(700,900)
    radius:float=126
    head_angle:float=0
    body_lean:float=0
    squash:tuple=(1,1)
    hands:dict=field(default_factory=lambda:{'L':(-.72,2.30),'R':(.72,2.33)})
    feet:dict=field(default_factory=lambda:{'L':(-.57,4.04),'R':(.63,4.08)})
    hip:tuple=(0,2.03)
    expression:str='smile'
    gaze:tuple=(0,0)
    mouth:str=''
    bend:dict=field(default_factory=lambda:{'L':1,'R':-1})
    foreground_hand:str=''
    blink:float=0
    knee_bend:dict=field(default_factory=lambda:{'L':0,'R':0})
    shirt:tuple=ORANGE
    # Absolute drawing-space contacts, before the root's world/camera transform.
    # Empty defaults preserve the authored local-coordinate poses.
    hand_pins:dict=field(default_factory=dict)
    foot_pins:dict=field(default_factory=dict)
    face_view:str='front'
    facing:int=1
    rear_hand:str=''
    head_offset:tuple=(0,0)
    face_color:tuple=WHITE

EXPRESSIONS={
 'neutral':{'eyes':(1,1),'mouth':'small'},
 'smile':{'eyes':(1,1),'mouth':'smile'},
 'grin':{'eyes':(1,1),'mouth':'grin'},
 'shock':{'eyes':(1.22,1.22),'mouth':'o','brows':'raised'},
 'worry':{'eyes':(.92,.92),'mouth':'frown','brows':'worry'},
 'angry':{'eyes':(.9,.9),'mouth':'teeth','brows':'angry'},
 'skeptical':{'eyes':(.45,1),'mouth':'side','brows':'skeptical'},
 'bliss':{'eyes':(0,0),'mouth':'smile','brows':'none'},
 'tired':{'eyes':(.25,.25),'mouth':'flat','brows':'tired'},
 'panic':{'eyes':(1.33,1.33),'mouth':'open','brows':'raised'},
 'determined':{'eyes':(.75,.75),'mouth':'flat','brows':'angry'},
 'embarrassed':{'eyes':(.8,.8),'mouth':'side','brows':'worry'},
}


def _circle(cx,cy,rx,ry,n=48):return [(cx+rx*math.cos(i*math.tau/n),cy+ry*math.sin(i*math.tau/n)) for i in range(n)]

def _qcurve(a,b,c,n=12):
    return [((1-t)**2*a[0]+2*(1-t)*t*b[0]+t*t*c[0],(1-t)**2*a[1]+2*(1-t)*t*b[1]+t*t*c[1]) for t in [i/n for i in range(n+1)]]

def _mouth(mode):
    if mode=='smile':return _qcurve((-.35,.28),(0,.46),(.36,.27))+_qcurve((.36,.27),(.34,.72),(-.35,.28))[1:]
    if mode=='grin':return _qcurve((-.41,.23),(0,.40),(.40,.22))+_qcurve((.40,.22),(.28,.85),(-.41,.23))[1:]
    if mode=='frown':return _qcurve((-.31,.49),(0,.22),(.32,.49))+_qcurve((.32,.49),(0,.36),(-.31,.49))[1:]
    if mode=='teeth':return [(-.35,.32),(.32,.35),(.33,.55),(-.34,.52)]
    if mode in ('open','o'):return _circle(.02,.42,.25 if mode=='open' else .12,.29 if mode=='open' else .14)
    if mode=='side':return _circle(.22,.41,.17,.075)
    if mode=='flat':return [(-.27,.43),(.27,.43),(.27,.48),(-.27,.48)]
    if mode=='ee':return [(-.31,.30),(.31,.30),(.32,.54),(-.30,.54)]
    if mode=='closed':return [(-.23,.42),(.23,.42),(.23,.47),(-.23,.47)]
    return _circle(.02,.42,.09,.065)


def solve_joint(a,b,l1,l2,bend=1):
    a,b=Vector(a),Vector(b);delta=b-a;distance=max(delta.length,1e-6)
    # Stretch is intentional for the reference-inspired rubber-hose acting.
    reach=l1+l2
    if distance>reach:l1*=distance/reach;l2*=distance/reach
    unit=delta/distance;along=(l1*l1-l2*l2+distance*distance)/(2*distance)
    height=math.sqrt(max(0,l1*l1-along*along));normal=Vector((-unit.y,unit.x))
    return tuple(a+unit*along+normal*height*bend)


class HeroRig:
    def __init__(self,name='OriginalHero'):
        self.name=name;self.objects={};self.hand_pixels={};self.foot_pixels={};self.hand_depths={};self.pose_state=None
        self.root=bpy.data.objects.new(name+'_ROOT',None);bpy.context.scene.collection.objects.link(self.root)
        self.root['rig_kind']='AUTHORED_NATIVE_VECTOR_PUPPET';self.root['reads_reference_frames']=False
        self.root['controls']='head angle/lag/view, body lean, squash, hand/foot IK and pixel pins, expression, gaze, mouth, front/rear hand'

    def _object(self,key,data,color):
        obj=bpy.data.objects.new(self.name+'_'+key,data);bpy.context.scene.collection.objects.link(obj);obj.parent=self.root
        data.materials.append(N.material(color));self.objects[key]=obj;return obj

    def _fill(self,key,points,color,z,faces=None):
        points=list(points)
        if len(points)>1 and points[-1]==points[0]:points=points[:-1]
        verts=[Vector(N.point(x,y,z)) for x,y in points]
        if faces is None:
            tris=tessellate_polygon([verts]);lookup={tuple(v):i for i,v in enumerate(verts)}
            faces=[tuple(p if isinstance(p,int) else lookup[tuple(p)] for p in tri) for tri in tris]
        obj=self.objects.get(key)
        if obj is None:obj=self._object(key,bpy.data.meshes.new(self.name+'_'+key),color)
        obj.data.clear_geometry();obj.data.from_pydata(verts,[],faces);obj.data.update();obj.data.materials[0]=N.material(color)
        obj.hide_render=False;return obj

    def _stroke(self,key,points,width,z,closed=False,color=BLACK):
        points=list(points)
        if len(points)>1 and points[-1]==points[0]:points=points[:-1]
        obj=self.objects.get(key)
        if obj is None:
            data=bpy.data.curves.new(self.name+'_'+key,'CURVE');data.dimensions='3D';data.resolution_u=16;data.bevel_resolution=3;data.use_fill_caps=True
            spline=data.splines.new('BEZIER');spline.bezier_points.add(len(points)-1)
            obj=self._object(key,data,color);obj.scale.z=.0001
        spline=obj.data.splines[0]
        if len(spline.bezier_points)!=len(points):
            obj.data.splines.remove(spline);spline=obj.data.splines.new('BEZIER');spline.bezier_points.add(len(points)-1)
        for point,xy in zip(spline.bezier_points,points):
            point.co=N.point(*xy,0);point.handle_left_type=point.handle_right_type='AUTO'
        spline.use_cyclic_u=closed;obj.data.bevel_depth=width/200;obj.location.z=z;obj.hide_render=False
        if not closed:
            for suffix,xy in [('start',points[0]),('end',points[-1])]:self._fill(key+'_'+suffix,_circle(*xy,width/2,width/2,24),color,z+.0001)
        return obj

    def _local(self,xy,head=False):
        p=self.pose_state;r=p.radius;cx,cy=p.center;x,y=xy
        angle=p.head_angle if head else 0;c,s=math.cos(angle),math.sin(angle)
        x,y=x*c-y*s,x*s+y*c
        if head:x+=p.head_offset[0];y+=p.head_offset[1]
        return cx+x*r*p.squash[0],cy+y*r*p.squash[1]

    def _contact_pixel(self,pins,side,fallback):
        if side not in pins:return self._local(fallback)
        pixel=tuple(pins[side])
        if len(pixel)!=2 or not all(math.isfinite(value) for value in pixel):
            raise ValueError(f'{side} contact pin requires two finite drawing-pixel coordinates')
        return pixel

    def _face_local(self,xy):
        """A separate drawing for each view, rather than rotating the face plane."""
        x,y=xy;p=self.pose_state
        if p.face_view=='three_quarter':x=p.facing*(.78*x+.25)
        elif p.face_view=='profile':x=p.facing*(.50*x+.48)
        return self._local((x,y),True)

    def update(self,pose):
        if pose.face_view not in ('front','three_quarter','profile','back'):
            raise ValueError('Unknown authored face view: '+pose.face_view)
        if pose.facing not in (-1,1):raise ValueError('Facing must be -1 or 1')
        self.pose_state=pose
        for obj in self.objects.values():obj.hide_render=True
        r=pose.radius;stroke=.205*r
        lean=pose.body_lean;hc=pose.hip[0]+lean;hy=pose.hip[1]
        shoulders={'L':(-.43+lean*.15,1.02),'R':(.43+lean*.15,1.07)}
        hips={'L':(hc-.41,hy),'R':(hc+.42,hy+.07)}
        for side in ('L','R'):
            hip=self._local(hips[side]);foot=self._contact_pixel(pose.foot_pins,side,pose.feet[side]);delta=Vector(foot)-Vector(hip);normal=Vector((-delta.y,delta.x)).normalized()
            knee=tuple((Vector(hip)+Vector(foot))*.5+normal*pose.knee_bend.get(side,0)*r)
            self._stroke('leg_'+side,[hip,knee,foot],stroke,.07)
            shoulder=self._local(shoulders[side]);hand=self._contact_pixel(pose.hand_pins,side,pose.hands[side]);elbow=solve_joint(shoulder,hand,.75*r,.75*r,pose.bend.get(side,1))
            z=.54 if pose.foreground_hand==side else .08 if pose.rear_hand==side else .17
            self._stroke('arm_'+side,[shoulder,elbow,hand],stroke,z)
            self.hand_pixels[side]=hand;self.foot_pixels[side]=foot;self.hand_depths[side]=z
        torso=[shoulders['L'],shoulders['R'],hips['R'],hips['L']]
        pts=[self._local(p) for p in torso];self._fill('shirt',pts,pose.shirt,.12);self._stroke('shirt_outline',pts,stroke,.13,True)
        # Head silhouette: stable slight irregularity, no noise/flicker per frame.
        outline=[]
        for i in range(64):
            a=i*math.tau/64;wobble=1+.008*math.sin(3*a+.3)+.005*math.sin(5*a)
            x,y=math.cos(a)*wobble,math.sin(a)*wobble
            if pose.face_view=='profile':x=.88*x+.055*pose.facing*(1+y)
            elif pose.face_view=='three_quarter':x=.98*x+.018*pose.facing*(1+y)
            outline.append(self._local((x,y),head=True))
        self._fill('head',outline,pose.face_color,.30);self._stroke('head_outline',outline,.20*r,.31,True)
        self.root['face_view']=pose.face_view;self.root['facing']=pose.facing
        if pose.face_view=='back':
            self.root['expression']=pose.expression;self.root['mouth']='hidden_by_rear_view'
            return self
        exp=EXPRESSIONS.get(pose.expression,EXPRESSIONS['smile']);gx,gy=pose.gaze
        eyes=[(-.29+gx*.12,-.10+gy*.10),(.27+gx*.12,.025+gy*.10)]
        for i,(center,opening) in enumerate(zip(eyes,exp['eyes'])):
            if pose.face_view=='profile' and i==0:continue
            opening*=1-max(0,min(1,pose.blink))
            if opening<.04:
                pts=[(center[0]-.16,center[1]+.04),(center[0],center[1]-.09),(center[0]+.16,center[1]+.04)]
                self._stroke(f'closed_eye{i}',[self._face_local(p) for p in pts],.075*r,.43)
            else:
                pts=[self._face_local(p) for p in _circle(*center,.16,.16*opening,40)]
                self._fill(f'eye{i}',pts,BLACK,.42)
        brows=exp.get('brows')
        if brows and brows!='none':
            definitions={
             'raised':[((-.48,-.43),(-.29,-.53),(-.10,-.44)),((.09,-.35),(.28,-.46),(.46,-.37))],
             'worry':[((-.48,-.39),(-.29,-.28),(-.10,-.43)),((.09,-.33),(.28,-.20),(.46,-.28))],
             'angry':[((-.48,-.43),(-.29,-.33),(-.10,-.21)),((.09,-.15),(.28,-.25),(.46,-.37))],
             'skeptical':[((-.48,-.29),(-.29,-.25),(-.10,-.25)),((.09,-.40),(.28,-.48),(.46,-.43))],
             'tired':[((-.48,-.25),(-.29,-.24),(-.10,-.22)),((.09,-.13),(.28,-.15),(.46,-.17))]}
            for i,points in enumerate(definitions[brows]):
                if pose.face_view=='profile' and i==0:continue
                self._stroke(f'brow{i}',[self._face_local(p) for p in points],.075*r,.45)
        mode=pose.mouth or exp['mouth'];mouth=[self._face_local(p) for p in _mouth(mode)]
        self._fill('mouth',mouth,BLACK if mode=='open' else WHITE,.46);self._stroke('mouth_outline',mouth,.07*r,.47,True)
        self.root['expression']=pose.expression;self.root['mouth']=mode
        return self

    def hand_world(self,side):
        # Use the same depth as the drawn arm, including a background hand.
        return self.root.matrix_world@Vector(N.point(*self.hand_pixels[side],self.hand_depths[side]))

    def foot_world(self,side):
        return self.root.matrix_world@Vector(N.point(*self.foot_pixels[side],.07))

    def billboard_to_camera(self,camera,depth=8,width=1080,height=1920):
        # Drawing stays a flat layer. Held 3D props must use hand_world(), not parent
        # to this flattened puppet root, so their native volume is preserved.
        scene=bpy.context.scene;scene.view_layers[0].update();frame=camera.data.view_frame(scene=scene)
        hx=max(abs(p.x/p.z) for p in frame)*depth;hy=max(abs(p.y/p.z) for p in frame)*depth
        scale=Matrix.Diagonal((hx/(width/200),hy/(height/200),.001,1))
        self.root.matrix_world=camera.matrix_world@Matrix.Translation((0,0,-depth))@scale
        return self
