"""Trail Guide: native 2D rig + editable voxel props; authored semantic actions."""
import bpy, math, sys, random, os
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.ideas import native as N
from src.ideas.original.rig import HeroRig,Pose
from src.ideas.original.preview_costumes import _jacket,_headwear,_chamfer_box
from src.ideas.original.motion import ease,progress,blink
FPS=30; W,H=1080,1920
if os.environ.get("TRAIL_ASSET_ROOT"):N.TEXTURE_ROOT=Path(os.environ["TRAIL_ASSET_ROOT"])
ASSET_ROOT=N.TEXTURE_ROOT
def official(name,texture,x,y,w,h,z=.25):
    if not (ASSET_ROOT/texture).is_file():raise FileNotFoundError(texture)
    img=bpy.data.images.load(str(ASSET_ROOT/texture),check_existing=True); iw,ih=img.size
    obj=N.textured_pixel_solid(name,texture,N.point(x-w/2,y-h/2,z),(w/100,0,0),(0,-h/100,0),crop=(0,0,iw,ih),depth=(0,0,-.045))
    for mat in obj.data.materials:mat["asset_source"]="Official vanilla Minecraft client supplied by user/workflow";mat["license"]="Asset not redistributed; rendered output only"
    return obj
INK=(20,22,25); TEAL=(40,103,91); SAND=(224,194,118); OLIVE=(88,115,73)

def tlerp(a,b,u):return a+(b-a)*u
def e(t,a,b):return ease(progress(t,a,b))
def trail(rig):
    _jacket(rig,TEAL,(("vest_center",((.47,.05),(.52,.05),(.53,.98),(.48,.98)),SAND,.144),
        ('left_pocket',_chamfer_box(.10,.48,.42,.80,.02),SAND,.143),('left_pocket_inner',_chamfer_box(.14,.52,.38,.76,.018),(47,112,96),.147),
        ('right_pocket',_chamfer_box(.59,.48,.90,.80,.02),SAND,.143),('right_pocket_inner',_chamfer_box(.63,.52,.86,.76,.018),(47,112,96),.147)))
    shell=((-1,-.60),(-.94,-1.03),(-.71,-1.31),(-.35,-1.45),(.16,-1.44),(.65,-1.29),(.89,-1.03),(.93,-.62))
    inner=((-0.90,-.65),(-.85,-1.00),(-.65,-1.23),(-.31,-1.36),(.15,-1.35),(.61,-1.21),(.81,-.99),(.84,-.65))
    _headwear(rig,'cap_outline',shell,INK,.50);_headwear(rig,'cap_olive',inner,OLIVE,.505)
    _headwear(rig,'cap_seam',((-.63,-.78),(-.56,-1.15),(-.42,-1.29),(-.33,-1.31),(-.49,-1.13),(-.56,-.78)),(152,178,116),.508)
    _headwear(rig,'cap_patch',_chamfer_box(.33,-1.17,.57,-.92,.025),SAND,.513)
    _headwear(rig,'brim_outline',((-1.12,-.70),(-.91,-.80),(-.22,-.79),(.62,-.77),(1.15,-.63),(1.24,-.53),(.99,-.48),(-.88,-.52)),INK,.52)
    _headwear(rig,'brim',((-1.02,-.68),(-.83,-.73),(-.21,-.72),(.61,-.70),(1.05,-.61),(1.12,-.56),(.91,-.55),(-.82,-.59)),SAND,.525)

def capture(fn):
    old=set(bpy.data.objects);fn();return [o for o in bpy.data.objects if o not in old]
class Group:
    def __init__(self,name,fn,at):
        self.ob=bpy.data.objects.new(name,None);bpy.context.scene.collection.objects.link(self.ob)
        self.parts=capture(fn);self.base=Vector(N.point(*at,0));self.ob.location=self.base
        bpy.context.view_layer.update()
        for p in self.parts:
            mat=p.matrix_world.copy();p.parent=self.ob;p.matrix_world=mat
        self.rest={p.name:p.location.copy() for p in self.parts}
    def set(self,dx=0,dy=0,angle=0,scale=1,show=True):
        self.ob.location=self.base+Vector((dx/100,-dy/100,0));self.ob.rotation_euler.z=angle;self.ob.scale=(scale,scale,scale)
        for p in self.parts:p.hide_render=not show
    def at(self,x,y,angle=0,scale=1,show=True):
        self.set(x-(self.base.x*100+540), y-(960-self.base.y*100),angle,scale,show)
    def gait(self,t,amount):
        for p in self.parts:
            if 'leg_' not in p.name and 'hoof' not in p.name:continue
            phase=math.pi if ('near1' in p.name or 'far0' in p.name or 'hoof1' in p.name) else 0
            q=math.sin(t*21+phase);p.location=self.rest[p.name]+Vector((q*.10*amount,max(0,q)*.10*amount,0))

def poly(name,coords,c,z=.15):return N.polygon(name,coords,c,z)
def outline(name,pts,fill,z=.15,width=9,line=INK):
    poly(name,pts,fill,z);N.line(name+'_edge',pts,line,width,z+.008,True)

def label(title,sub):
    N.rounded_box('IdeaCard',80,420,920,150,28,(255,255,255),INK,10,-.3)
    N.ellipse('Badge',152,495,33,33,TEAL,z=.1);N.text('BadgeText','+',152,509,40,(255,255,255),'CENTER',.25)
    N.text('Idea',title,208,476,39,INK,z=.1);N.text('Caption',sub,208,523,28,(85,94,91),z=.1)

def impact(name,x,y,w=800,h=190):
    # Independently designed directional punctuation; no sourced artwork.
    pts=[(-1,-.53),(-.33,-.18),(-.83,-.82),(-.16,-.31),(-.22,-1),(.03,-.39),(.26,-.77),(.24,-.26),(.93,-.7),(.42,-.07),(1,.05),(.39,.17),(.84,.72),(.13,.4),(.02,.91),(-.16,.33),(-.63,.69),(-.32,.14),(-1,.37),(-.43,0)]
    poly(name,[(x+a*w/2,y+b*h/2) for a,b in pts],INK,.69)

def textured_cube(name,x,y,w,h,top,side,z=.20):
    N.licensed_block(name,(x,y),(w*.50,w*.25),(-w*.50,w*.25),(0,h),top,side,z=z)

def face_uv(name,a,b,c,d,texture,uv,shade=1,tint=None):
    ob=N.textured_face(name,a,b,c,d,texture,shade,tint);x0,y0,x1,y1=uv
    for loop,co in zip(ob.data.uv_layers.active.data,[(x0/16,1-y0/16),(x1/16,1-y0/16),(x1/16,1-y1/16),(x0/16,1-y1/16)]):loop.uv=co
    return ob

def core():
    O=Vector(N.point(0,-44,.32));U=Vector((.62,-.30,-.025));V=Vector((-.62,-.30,-.025));Hh=Vector((0,-.7,-.04));a,b,c,d=O,O+U,O+U+V,O+V
    tex='block/heavy_core.png';face_uv('Core_top',a,b,c,d,tex,(0,0,8,8));face_uv('Core_left',d,c,c+Hh,d+Hh,tex,(0,8,8,16),.86);face_uv('Core_right',c,b,b+Hh,c+Hh,tex,(0,8,8,16),.70)

def cake(name,x,y,dark=False):
    # True vanilla model proportions: 14/16 cuboid, 8/16 height. Custom flavor uses a distinct tint & toppings.
    top='block/cake_top.png'; side='block/cake_side.png'
    O=Vector(N.point(x,y,.23));U=Vector((.93,-.43,-.025));V=Vector((-.93,-.43,-.025));Hh=Vector((0,-.85,-.04))
    a,b,c,d=O,O+U,O+U+V,O+V
    tint=(128,86,67) if dark else None
    face_uv(name+'top',a,b,c,d,top,(1,1,15,15),1,tint)
    face_uv(name+'left',d,c,c+Hh,d+Hh,side,(1,8,15,16),.88,tint)
    face_uv(name+'right',c,b,b+Hh,c+Hh,side,(1,8,15,16),.68,tint)
    if dark:
        for i,(dx,dy) in enumerate([(-40,38),(11,19),(38,49),(-5,62)]):
            N.rounded_box(name+'berry'+str(i),x+dx-7,y+dy-6,14,12,1,(183,58,50),z=.32)

def glass(x,y):
    # Transparent texture cutout projected on three real faces.
    P=Vector(N.point(x,y,.11));U=Vector((1.23,-.64,-.03));V=Vector((-1.23,-.64,-.035));H=Vector((0,-1.86,-.04))
    for label_,O,A,B in [('top',P,U,V),('left',P+V,U,H),('right',P+U+V,-V,H)]:
        N.textured_pixel_solid('Glass_'+label_,'block/glass.png',O,A,B,depth=(0,0,-.002),shade=.95)

def animal(name,x,y,kind):
    # Independent clean vector companion silhouette: use actual textures only for verified UVs.
    horse=kind=='horse'; c=(148,103,67) if horse else (216,220,224); s=(104,71,48) if horse else (163,170,176); line=(68,46,35) if horse else (63,70,75)
    w=260 if horse else 177;h=118 if horse else 72; leg=115 if horse else 70
    # limbs are separate articulated shapes, named for gait. Feet are stable at neutral.
    for i,dx in enumerate([-w*.33,w*.28]):
        X=x+dx;Y=y+h*.65
        outline(name+'leg_far'+str(i),[(X-17,Y),(X+15,Y),(X+21,Y+leg),(X-13,Y+leg)],s,-.09,7,line)
    outline(name+'tail',[(x+w*.49,y+12),(x+w*.72,y-10),(x+w*.83,y+38),(x+w*.64,y+112),(x+w*.48,y+67)],s,-.08,8,line)
    outline(name+'body',[(x-w*.5,y),(x-w*.38,y-15),(x+w*.42,y-10),(x+w*.5,y+22),(x+w*.43,y+h),(x-w*.41,y+h)],c,.04,10,line)
    for i,dx in enumerate([-w*.35,w*.31]):
        X=x+dx;Y=y+h*.75
        outline(name+'leg_near'+str(i),[(X-20,Y),(X+20,Y),(X+14,Y+leg),(X-22,Y+leg)],c,.10,8,line)
        outline(name+'hoof'+str(i),[(X-22,Y+leg-20),(X+14,Y+leg-20),(X+14,Y+leg),(X-22,Y+leg)],s,.12,6,line)
    hx=x-w*.44;hy=y-(129 if horse else 47)
    if horse:
        outline(name+'neck',[(hx-39,hy+42),(hx+53,hy+16),(hx+83,y+41),(hx+15,y+75)],c,.12,9,line)
        outline(name+'mane',[(hx+35,hy+8),(hx+65,hy+21),(hx+92,y+24),(hx+65,y+36),(hx+25,hy+53)],s,.14,6,line)
    outline(name+'head',[(hx-57,hy-19),(hx+53,hy-23),(hx+64,hy+56),(hx+26,hy+72),(hx-64,hy+54)],c,.18,9,line)
    outline(name+'muzzle',[(hx-79,hy+29),(hx-20,hy+30),(hx-25,hy+73),(hx-83,hy+66)],s,.2,7,line)
    for i,dx in enumerate([-40,28]):
        outline(name+'ear'+str(i),[(hx+dx-15,hy-18),(hx+dx-13,hy-65),(hx+dx+20,hy-55),(hx+dx+21,hy-15)],c,.21,7,line)
    N.ellipse(name+'eye',hx-23,hy+9,8,11,INK,z=.25,n=24)
    N.rounded_box(name+'nose',hx-81,hy+42,13,16,2,INK,z=.26)
    if not horse:N.rounded_box('collar',hx-15,hy+64,74,16,2,(186,66,54),line,3,.24)

def cushion(name,x,y,col,w=240,h=105,z=-.2):
    # Original fabric geometry (not a copy of the reference pillow drawings).
    pts=[(x-w*.49,y+5),(x-w*.38,y-h*.39),(x+w*.35,y-h*.48),(x+w*.5,y+0),(x+w*.43,y+h*.42),(x-w*.36,y+h*.48)]
    dark=tuple(int(c*.65) for c in col);light=tuple(min(255,int(c*1.16)) for c in col)
    outline(name,pts,col,z,8,dark);poly(name+'upper',[(x-w*.4,y+1),(x-w*.31,y-h*.30),(x+w*.30,y-h*.38),(x+w*.41,y-1),(x+w*.29,y+h*.05),(x-w*.27,y+h*.14)],light,z+.018)
    N.line(name+'seam',[(x-w*.36,y+h*.31),(x,y+h*.34),(x+w*.36,y+h*.25)],dark,4,z+.03)
    N.line(name+'dimple',[(x-18,y-5),(x,y+3),(x+18,y-7)],dark,5,z+.04)

def carrot_armor(x,y):
    # Novel root-crop shoulder armor concept, held in hands (not worn).
    pts=[(-168,-94),(-100,-123),(-61,-72),(61,-72),(100,-123),(168,-94),(130,-7),(94,-15),(89,121),(-89,121),(-94,-15),(-130,-7)]
    outline('RootVest',[(x+a,y+b) for a,b in pts],(237,122,35),.30,11,(135,71,34))
    poly('RootVestInner',[(x-68,y-48),(x+68,y-48),(x+58,y+91),(x-58,y+91)],(255,157,48),.316)
    for i in range(3):
        N.line('root_ridge'+str(i),[(x-60,y-15+i*39),(x-31,y-7+i*39)],(190,83,29),8,.34)
        N.line('root_ridgeR'+str(i),[(x+25,y+3+i*31),(x+54,y-4+i*31)],(193,91,31),7,.34)
    for sign in [-1,1]:
        X=x+sign*116
        outline('leaf'+str(sign),[(X,y-92),(X+sign*18,y-155),(X+sign*56,y-140),(X+sign*21,y-103),(X+sign*66,y-111),(X+sign*47,y-72)],(72,159,61),.35,6,(40,107,48))

SHOTS=[
 ('intro',0,71,'',''),('cake',72,224,'Cake flavors','Two kinds of cake'),('glass',225,309,'Egg versus glass','Can an egg break a window?'),('tag',310,383,'Named animals','Find a named companion'),('flail',384,475,'Chain flail','Heavy core + chain'),('milk',476,594,'Milk armor?','An unusual material'),('fort',595,644,'Cushion fort','A soft shelter'),('trim',645,676,'Weapon trims','A little extra color'),('wolf',677,770,'Arrow retrieval','Can a trained companion fetch it?'),('bridge',771,802,'',''),('carrot',803,901,'Carrot armor','An edible equipment experiment'),('burst',902,953,'',''),('outro',954,1005,'','')]

class Production:
    def __init__(self,shot):
        bpy.ops.wm.read_factory_settings(use_empty=True);self.scene=bpy.context.scene
        s=self.scene;s.render.engine='BLENDER_EEVEE' if bpy.app.version >= (5,0) else 'BLENDER_EEVEE_NEXT';s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100;s.render.fps=FPS
        if hasattr(s,'eevee') and hasattr(s.eevee,'taa_render_samples'):s.eevee.taa_render_samples=4
        s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=65;s.view_settings.view_transform='Standard';s.render.film_transparent=False
        world=bpy.data.worlds.new('White');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1);s.world=world
        cam=bpy.data.objects.new('Orthographic',bpy.data.cameras.new('Orthographic'));s.collection.objects.link(cam);cam.location=(0,0,20);cam.data.type='ORTHO';cam.data.ortho_scale=19.2;s.camera=cam;self.cam=cam
        self.shot=shot;self.hero=HeroRig('TrailGuide');self.g={};self.first=next(a for n,a,b,c,d in SHOTS if n==shot)
        def grp(key,fn,at):self.g[key]=Group(key,fn,at)
        if shot not in ('intro','bridge','burst','outro','milk'):grp('card',lambda:label(*next((c,d) for n,a,b,c,d in SHOTS if n==shot)),(540,430))
        if shot in ('intro','cake'):
            for i in [1,2]:grp('cake'+str(i),lambda i=i:cake('cake'+str(i),0,0,i==1),(0,85))
            if shot=='cake':grp('impact',lambda:impact('CakeImpact',870,1030,720,245),(870,1030))
            else:
                # A continuous pastel gradient and independently designed snowfield.
                for i in range(96):
                    yy=i*20;u=i/95;col=tuple(int(a+(b-a)*u) for a,b in zip((180,172,226),(194,238,238)));poly('sky'+str(i),[(0,yy),(1080,yy),(1080,yy+22),(0,yy+22)],col,-4)
                for i,(y,col) in enumerate([(940,(188,214,222)),(1180,(215,232,238)),(1460,(237,246,247))]):
                    poly('snow'+str(i),[(0,y+65),(190,y-35),(400,y+60),(630,y-40),(820,y+45),(1080,y-18),(1080,1920),(0,1920)],col,-3+i*.2)
                for j,(x,y,size) in enumerate([(220,1160,1.1),(866,1000,.65)]):
                    for i,(r,cy) in enumerate([(44,y),(32,y-65*size),(25,y-109*size)]):N.ellipse('snowball',x,cy,r*size,r*size,(251,254,255),(151,185,194),4,-2)
                    N.ellipse('snoweye',x-8*size,y-113*size,3*size,3*size,INK,z=-1.85);N.ellipse('snoweye',x+8*size,y-113*size,3*size,3*size,INK,z=-1.85)
                    poly('nose',[(x,y-107*size),(x+27*size,y-103*size),(x,y-98*size)],(232,133,66),-1.8)
                    N.line('twig',[(x-26*size,y-64*size),(x-75*size,y-98*size)],(115,89,61),5,-1.81);N.line('twig',[(x+26*size,y-64*size),(x+66*size,y-95*size)],(115,89,61),5,-1.81)
                grp('title',lambda:(N.text('Title','BLOCK IDEAS',540,320,99,INK,'CENTER',.5),N.text('Subtitle','TRAIL GUIDE EXPERIMENTS',540,409,36,TEAL,'CENTER',.5)),(540,350))
        elif shot=='glass':
            grp('stand',lambda:textured_cube('WoodStand',278,1140,240,150,'block/oak_planks.png','block/oak_planks.png',-.2),(278,1140))
            grp('window',lambda:glass(278,957),(278,1090));grp('egg',lambda:official('Egg','item/egg.png',0,0,90,90,.63),(0,0))
            for i in range(12):
                x=278+(i%4-1.5)*55;y=1030+(i//4)*55
                grp('shard'+str(i),lambda x=x,y=y: outline('shard',[(x-18,y-23),(x+28,y-7),(x+5,y+31)],(196,228,228),.16,4,(105,164,168)),(x,y))
        elif shot=='tag':
            grp('horse',lambda:animal('Pony',0,0,'horse'),(0,0));grp('tag',lambda:(N.rounded_box('NameTag',-80,-25,160,50,8,(245,248,245),INK,4,.26),N.text('Named','Scout',0,12,31,INK,'CENTER',.30)),(0,0))
            def locator():
                official('Hotbar','gui/sprites/hud/hotbar.png',540,735,650,80,.11)
                for i in range(10):
                    official('Heart','gui/sprites/hud/heart/full.png',250+i*26,670,29,29,.15);official('Food','gui/sprites/hud/food_full.png',600+i*26,670,29,29,.15)
                if (ASSET_ROOT/'gui/sprites/hud/locator_bar_background.png').exists():official('Locator','gui/sprites/hud/locator_bar_background.png',540,793,640,18,.15)
            grp('locator',locator,(540,735));grp('dot',lambda:N.ellipse('locator_dot',0,0,13,13,TEAL,INK,3,.32),(0,0))
        elif shot=='flail':
            grp('table',lambda:N.crafting_table((304,1025),.85,z=-.3),(304,1135))
            grp('head',core,(0,0))
            grp('handle',lambda:N.rounded_box('Grip',-65,-13,130,26,8,(145,100,60),(70,47,30),7,.27),(0,0))
            for i in range(9):grp('chain'+str(i),lambda i=i:N.ellipse('Link'+str(i),0,0,16,8,(234,238,239),(69,82,88),6,.22),(0,0))
            for i in range(7):N.ellipse('loose_chain',210+i*23,1370+12*math.sin(i),14,7,(235,236,237),(74,81,91),4,-.01)
        elif shot=='milk':
            for i,(title,sub) in enumerate([('Milk armor?','A strange material'),('Chocolate milk armor?','One more idea'),('Chocolate milk armor?','Really?')]):
                grp('card'+str(i),lambda title=title,sub=sub:label(title,sub),(540,430))
            grp('impact',lambda:impact('MilkImpact',540,1090,1040,280),(540,1090))
        elif shot=='fort':
            coords=[(250,1230),(460,1230),(700,1230),(880,1230),(230,1100),(430,1100),(650,1100),(850,1100),(350,980),(565,965),(760,980),(470,870),(645,870)]
            colors=[(181,67,61),(77,137,176),(81,156,100),(210,169,66),(144,91,178),(76,158,150)]
            for i,(x,y) in enumerate(coords):
                grp('p'+str(i),lambda i=i,x=x,y=y:cushion('Cushion'+str(i),x,y,colors[i%6],235,124,-.4+(i//4)*.03),(x,y))
            grp('front',lambda:cushion('foreground',760,1360,(186,75,60),260,120,.58),(760,1360))
        elif shot=='trim':
            def trimmed():
                official('TrimSword','item/netherite_sword.png',0,0,460,460,.27)
                for i in range(5):
                    x=35+i*28;y=-35-i*28;poly('jade_trim'+str(i),[(x-7,y-7),(x+7,y-7),(x+7,y+7),(x-7,y+7)],(76,179,128),.30)
            grp('trim',trimmed,(0,0))
        elif shot=='wolf':
            grp('wolf',lambda:animal('Companion',0,0,'wolf'),(0,0))
            grp('arrow',lambda:official('Arrow','item/arrow.png',0,0,155,155,.32),(0,0))
            for i,tex in enumerate(['bow.png','bow_pulling_0.png','bow_pulling_1.png','bow_pulling_2.png']):grp('bow'+str(i),lambda tex=tex:official('Bow','item/'+tex,0,0,230,230,.32),(0,0))
        elif shot=='carrot':grp('armor',lambda:carrot_armor(0,0),(0,0))
        elif shot=='burst':grp('impact',lambda:impact('Burst',540,1050,990,300),(540,1050))
        elif shot=='outro':
            # radial vignette: concentric smoothly stepped circles with no lit plastic shading.
            poly('gray',[(0,0),(1080,0),(1080,1920),(0,1920)],(155,162,165),-4)
            for i in range(60):
                r=1200-i*17; shade=155+int(i*1.4); N.ellipse('vignette',540,890,r,r,(shade,shade,shade),z=-3+i*.01,n=64)
    def update(self,frame):
        t=(frame-self.first)/30;shot=self.shot;p=Pose(center=(684,870),radius=117,shirt=TEAL,expression='smile',head_angle=.025*math.sin(t*5),blink=blink(t),hands={'L':(-.78,1.9),'R':(.78,1.9)})
        p.feet={'L':(-.50,3.98),'R':(.58,4.02)};hide=False
        def hand(side,x,y):p.hand_pins[side]=(x,y)
        def localhand(side,x,y):hand(side,p.center[0]+x*p.radius,p.center[1]+y*p.radius)
        if shot in ('intro','cake'):
            if shot=='intro':
                u=e(t,0,1.65);p.center=(tlerp(900,620,u),tlerp(1330,900,u));p.radius=tlerp(73,121,u);p.head_angle=-.28*(1-u);p.expression='grin';p.body_lean=-.18*(1-u)
                self.g['title'].set(dy=-90*(1-e(t,.3,.85)),scale=.82+.18*e(t,.3,.85),show=t>.26)
            else:
                u=e(t,1.27,1.77);p.center=(tlerp(540,282,u),tlerp(865,990,u));p.radius=tlerp(121,79,u);p.expression='shock' if t<.7 else 'neutral' if t<1.6 else 'skeptical' if t<3.2 else 'panic';p.mouth='ee' if .7<=t<1.6 else ''
                p.head_angle=-.10*math.sin(t*2);p.gaze=(.35+.40*u,0);p.feet={'L':(-.52,3.94),'R':(.75+u*.3,3.99)}
                self.g['card'].set(dx=-380*u,dy=35*u,scale=1-.27*u)
                self.g['impact'].at(930,1070,scale=.65+.35*e(t,1.27,1.68),show=t>1.27)
            cx,cy=p.center;r=p.radius/121;sw=math.sin(t*3)*11*r
            for i,side,sgn in [(1,'L',-1),(2,'R',1)]:
                px=cx+sgn*196*r;py=cy+145*r+sgn*sw
                self.g['cake'+str(i)].at(px,py,angle=sgn*.09*math.sin(t*2),scale=r,show=shot=='cake' or i==1 or t>1.4)
                hand(side,px-sgn*35*r,py+83*r)
        elif shot=='glass':
            enter=e(t,0,.4);p.center=(tlerp(1100,714,enter),880);p.expression='shock' if t<.45 else 'grin' if t<1.60 else 'shock' if t<2.38 else 'grin';p.foreground_hand='R';p.gaze=(-.85,-.13)
            raise_=e(t,.65,1.65); release=e(t,2.06,2.38);hx=tlerp(p.center[0]+125,p.center[0]+55,raise_);hy=tlerp(1120,834,raise_)
            follow=e(t,2.06,2.38);hand('R',tlerp(hx,600,follow),tlerp(hy,1050,follow))
            ax=tlerp(hx,278,release);ay=tlerp(hy,1090,release)-85*math.sin(math.pi*release)
            self.g['egg'].at(ax,ay-30,angle=-release,show=t<2.38);self.g['window'].set(show=t<2.38)
            q=e(t,2.38,2.79)
            for i in range(12):
                self.g['shard'+str(i)].set(dx=(i%4-1.5)*120*q,dy=-90*math.sin(q*math.pi)+235*q*q,angle=(i-5.5)*.24*q,show=2.38<=t<2.84)
            self.g['card'].set(show=t>.5)
        elif shot=='tag':
            u=e(t,0,1.15);v=e(t,1.38,2.42);x=tlerp(800,280,u)+515*v;y=1128
            self.g['horse'].at(x,y,scale=.92);self.g['horse'].gait(t,1.0 if u<.98 or v>.01 else 0)
            self.g['tag'].at(x-90,y-225);self.g['locator'].set(show=t>1.12);self.g['dot'].at(260+560*max(0,min(1,(x-170)/750)),793,show=t>1.12)
            p.center=(570,932);p.radius=95;p.expression='grin' if t<1.5 else 'shock';p.gaze=(-.7 if x<570 else .7,0);localhand('L',-.83,1.8)
        elif shot=='flail':
            p.center=(730,866);p.gaze=(-.65,.18);p.expression='shock' if t<.8 else 'grin' if t<1.9 else 'smile'
            q=e(t,.3,.95);r=e(t,1.05,1.8);s=e(t,1.85,2.75)
            theta=-2.9+.55*q-.6*r+.25*s;grip=(tlerp(582,634,q)-45*s,1088-170*q+175*r-35*s)
            hand('L',*grip);self.g['handle'].at(*grip,angle=-theta*.55)
            end=(grip[0]+180*math.cos(theta),grip[1]+180*math.sin(theta));self.g['head'].at(*end,angle=-theta)
            for i in range(9):
                a=(i+1)/10;self.g['chain'+str(i)].at(tlerp(grip[0],end[0],a),tlerp(grip[1],end[1],a)+20*math.sin(math.pi*a),angle=-theta+(math.pi/2 if i%2 else 0))
        elif shot=='milk':
            p.center=(540,900);p.radius=124;p.expression='skeptical' if t<.75 else 'shock';p.gaze=(0,-1);p.head_angle=-.09
            hide=t>1.38
            for i in range(3):
                start=i*.63;duration=.7 if i<2 else 1.65;q=e(t,start+.38,start+duration)
                self.g['card'+str(i)].set(dx=(i-1)*65+q*(400 if i%2 else -360),dy=300*q if hide else 0,angle=(.6 if i%2 else -.55)*q,scale=1-.25*q,show=start<=t<start+duration)
            self.g['impact'].set(scale=.88+.12*math.sin(t*10),show=hide)
        elif shot=='fort':
            p.center=(540,1110);p.radius=100;p.expression='bliss' if t<.95 else 'shock';p.hip=(0,1.9);p.feet={'L':(-1.25,2.9),'R':(1.13,2.9)};p.knee_bend={'L':-.65,'R':.65};p.hands={'L':(-.9,2.1),'R':(.9,2.13)};p.head_angle=.045*math.sin(t*4)
            for i in range(13):
                q=e(t,0,.24+i*.008);self.g['p'+str(i)].set(dy=-40*(1-q),angle=(i%3-1)*.08)
        elif shot=='trim':
            p.center=(585,900);p.radius=202;p.expression='shock' if t<.39 else 'grin';p.gaze=(-.65,0);p.head_angle=-.06
            x,y=420,1035;ang=1.18+.035*math.sin(t*4);self.g['trim'].at(x,y,angle=ang,scale=1.08)
            def grip(dx,dy):return (x+1.08*(dx*math.cos(ang)+dy*math.sin(ang)),y+1.08*(-dx*math.sin(ang)+dy*math.cos(ang)))
            hand('L',*grip(-158,158));hand('R',*grip(-130,130));p.foreground_hand='L'
        elif shot=='wolf':
            p.center=(710,918);p.radius=99;p.gaze=(-1,0);p.expression='worry' if t<.7 else 'shock' if t<1.7 else 'grin'
            state=0 if t>.7 else min(3,int(t/.18)+1)
            bx,by=(584,1060) if t<.75 else (692,1085)
            for i in range(4):self.g['bow'+str(i)].at(bx,by,angle=-.15 if t<.75 else -.95,show=i==state)
            hand('L',bx+45,by+42);hand('R',tlerp(680,bx+46,e(t,.75,1.11)),by+38)
            fly=e(t,.65,1.04);run=e(t,1.03,1.82);ret=e(t,2.02,2.95);dogx=365-320*run+365*ret;dogy=1192
            # Turn at pickup, bring arrow back in front of muzzle, then drop on ground.
            self.g['wolf'].at(dogx,dogy,scale=1.02);self.g['wolf'].ob.scale.x=-1.02 if t>=1.82 else 1.02;self.g['wolf'].gait(t,1 if 1.03<t<1.82 or 2.02<t<2.95 else 0)
            if t<1.82:ax,ay=tlerp(bx,72,fly),tlerp(by,1315,fly)-100*math.sin(math.pi*fly)
            elif t<2.95:ax,ay=dogx+156,dogy+14
            else:ax,ay=dogx+150,1320
            self.g['arrow'].at(ax,ay,angle=-.78,scale=.9,show=t>.60)
        elif shot=='bridge':
            p.center=(540,885);p.radius=166;p.expression='grin' if t<.45 else 'skeptical';p.gaze=(.6,-.4);p.head_angle=.09*math.sin(t*5)
        elif shot=='carrot':
            p.center=(600,850);p.radius=140;u=e(t,0,.7);v=e(t,1.2,2.9);X=420+12*u;Y=1125-45*u+30*v;ang=.05*math.sin(t*4)
            self.g['armor'].at(X,Y,angle=ang,scale=1.05);hand('L',X+105,Y+20);hand('R',X+128,Y+30);p.foreground_hand='R';p.gaze=(-.9,0);p.expression='grin' if t<1.1 else 'skeptical' if t<2.1 else 'worry';p.head_angle=.10*math.sin(t*2.7)
        elif shot=='burst':
            hide=True;self.g['impact'].set(scale=.94+.06*math.sin(t*13),angle=.013*math.sin(t*9))
            shade=255-int(48*e(t,.58,1.7));self.scene.world.node_tree.nodes['Background'].inputs[0].default_value=tuple([N.linear(shade)]*3+[1])
        elif shot=='outro':
            p.center=(540,1010);p.radius=450+55*e(t,0,.6);p.expression='worry';p.gaze=(0,0);p.blink=0;p.hands={'L':(-.8,2.4),'R':(.8,2.4)}
        self.hero.update(p)
        for k in self.hero.objects['shirt_outline'].data.splines[0].bezier_points:k.handle_left_type=k.handle_right_type='VECTOR'
        trail(self.hero)
        if shot=='outro':
            # Reference emotion, original eye and mouth shapes; hide generic brows.
            for key,ob in self.hero.objects.items():
                if key.startswith(('brow','eye','mouth')):ob.hide_render=True
            for i,(cx,cy) in enumerate([(-.32,-.02),(.31,.045)]):
                pts=[self.hero._face_local((cx+.125*math.cos(k*math.tau/40),cy+.145*math.sin(k*math.tau/40))) for k in range(40)]
                self.hero._stroke('distress_ring'+str(i),pts,.07*p.radius,.48,True)
            pts=[(-.39,.45),(-.24,.36),(-.08,.44),(.10,.36),(.26,.44),(.39,.50)]
            self.hero._stroke('distress_mouth',[self.hero._face_local((x,y+.035*math.sin(t*9+i))) for i,(x,y) in enumerate(pts)],.055*p.radius,.49)
        if hide:
            for ob in self.hero.objects.values():ob.hide_render=True
        for mat in bpy.data.materials:
            if mat.name.startswith('licensed_'):
                mat['asset_source']='Pinned official client, extracted on runner';mat['license']='Rendered media only; raw asset not distributed';mat['asset_author']='Mojang/Microsoft'
        self.scene.frame_set(frame+1)

if __name__=='__main__':
    shot,out,start,end=sys.argv[sys.argv.index('--')+1:]; start,end=int(start),int(end);prod=Production(shot);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    for frame in range(start,end+1):
        prod.update(frame)
        if os.environ.get('BUILD_ONLY')=='1':continue
        prod.scene.render.filepath=str(out/f'frame_{frame:06d}.png');bpy.ops.render.render(write_still=True)
