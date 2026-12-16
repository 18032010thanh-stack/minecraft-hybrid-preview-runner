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
    obj=N.textured_pixel_solid(name,texture,N.point(x-w/2,y-h/2,z),(w/100,0,0),(0,-h/100,0),depth=(0,0,-.045))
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

def box(name,x,y,w,h,d,palette,z=-.2,seed=1):
    """Editable isometric three-dimensional pixel cells, deterministic palette."""
    rng=random.Random(seed); a=(x,y); b=(x+w*.52,y+d*.46); c=(x,y+d*.92); q=(x-w*.52,y+d*.46)
    dy=h; faces=[(a,b,c,q,1.10),(q,c,(c[0],c[1]+dy),(q[0],q[1]+dy),.86),(c,b,(b[0],b[1]+dy),(c[0],c[1]+dy),.69)]
    out=[]
    for i,(A,B,C,D,sh) in enumerate(faces):
        verts=[]; polys=[]; colors=[]; ids=[]; lookup={}; n=12
        for row in range(n):
            for col in range(n):
                cc=palette[(row//3+col//5+rng.randrange(3))%len(palette)]; jitter=rng.choice((-8,-4,0,4,8)); color=tuple(min(255,max(0,int(v*sh+jitter))) for v in cc)
                if color not in lookup:lookup[color]=len(colors);colors.append(color)
                k=len(verts)
                for u,v in ((col/n,row/n),((col+1)/n,row/n),((col+1)/n,(row+1)/n),(col/n,(row+1)/n)):
                    p=tuple(A[j]*(1-u)*(1-v)+B[j]*u*(1-v)+C[j]*u*v+D[j]*(1-u)*v for j in (0,1));verts.append(N.point(*p,z+i*.008))
                polys.append(tuple(range(k,k+4))); ids.append(lookup[color])
        out.append(N.mesh(name+str(i),verts,polys,colors=colors,indices=ids))
    return out

def poly(name,coords,c,z=.15):return N.polygon(name,coords,c,z)
def label(title,sub):
    N.rounded_box('IdeaCard',100,420,880,154,26,(248,249,245),INK,8,-.4)
    N.ellipse('Badge',164,497,32,32,TEAL,z=.1);N.text('BadgeText','+',164,510,37,(255,255,255),'CENTER',.25)
    N.text('Idea',title,217,485,36,INK,z=.1);N.text('Caption',sub,217,534,25,(96,101,96),z=.1)

def impact(name,x,y,w=460,h=180):
    # Authored irregular impact silhouette; asymmetric angular rays.
    pts=[]
    for i in range(24):
        a=math.tau*i/24; r=1 if i%2==0 else .30; pts.append((x+math.cos(a)*w*.5*r,y+math.sin(a)*h*.5*r))
    poly(name+'Silhouette',pts,INK,.68)
    for i in range(5):
        yy=y+(i-2)*18; poly(name+'Speed'+str(i),[(x-w*.72,yy-2),(x-w*.23,yy-11),(x-w*.16,yy+7)],INK,.67)

def cake(name,x,y,col,icing):
    box(name+'base',x,y+40,185,69,105,[col,tuple(max(0,v-23) for v in col)],z=.22,seed=3)
    box(name+'frost',x,y,185,34,105,[icing,tuple(max(0,v-16) for v in icing)],z=.24,seed=8)
    for i,(dx,dy) in enumerate(((-44,34),(5,26),(40,49),(-10,65))):
        N.rounded_box(name+'topping'+str(i),x+dx-9,y+dy-8,20,16,2,(184,68,46) if icing[0]>180 else (221,114,55),z=.32)

def glass(x,y):
    pts=[(x,y),(x+123,y+72),(x,y+144),(x-123,y+72)]; lower=[(a,b+205) for a,b in pts]
    for i in range(4):
        N.line('glass_top',[pts[i],pts[(i+1)%4]],(129,191,197),10,.03)
        N.line('glass_floor',[lower[i],lower[(i+1)%4]],(165,211,217),7,.03)
        N.line('glass_side',[pts[i],lower[i]],(137,197,203),10,.04)
    for a,b in (((x-98,y+95),(x-65,y+105)),((x-98,y+119),(x-80,y+124))):N.line('shine',[a,b],(186,226,228),8,.06)

def animal(name,x,y,kind):
    horse=kind=='horse'; p=[(138,97,66),(165,118,78),(113,78,55)] if horse else [(206,210,210),(167,179,181),(227,230,226)]; w=220 if horse else 145;h=105 if horse else 68
    dark=[tuple(max(0,c-22) for c in col) for col in p]
    # Rear-side limbs and tail sit behind the trunk; front-side limbs overlap it.
    for i,dx in enumerate((-w*.24,w*.32)):
        box(name+'leg_far'+str(i),x+dx+13,y+61,40,98 if horse else 56,25,dark,z=-.17,seed=i+10)
    box(name+'tail',x+w*.49,y+12,32,104 if horse else 36,27,dark,z=-.11)
    box(name+'body',x,y,w,h,70,p,z=-.03)
    for i,dx in enumerate((-w*.34,w*.32)):
        box(name+'leg_near'+str(i),x+dx,y+75,48,105 if horse else 62,28,p,z=.12,seed=i+15)
        if horse:box(name+'hoof'+str(i),x+dx,y+164,48,15,27,[(75,57,46),(90,68,51)],z=.13)
    if horse:box(name+'neck',x-w*.37,y-70,72,132,60,p,z=.09)
    headx=x-w*.43;heady=y-(103 if horse else 36)
    box(name+'head',headx,heady,95,104 if horse else 65,62,p,z=.15)
    if horse:box(name+'mane',headx+28,heady-10,32,110,24,[(77,51,39),(102,71,48)],z=.16)
    box(name+'muzzle',headx-43,heady+45,58,43 if horse else 35,42,dark,z=.18)
    for i,dx in enumerate((-56,-15)):box(name+'ear'+str(i),headx+dx+35,y-(135 if horse else 64),24,37,18,p,z=.17)
    N.rounded_box(name+'eye',headx-24,y-(48 if horse else 4),12,12,2,INK,z=.24)
    if not horse:
        N.rounded_box(name+'nose',headx-75,heady+67,20,15,2,(38,40,42),z=.26)
        N.rounded_box('collar',headx-40,y+41,90,17,2,(177,65,57),z=.25)

def arrow(x,y):
    N.line('arrow_shaft',[(x-65,y),(x+65,y)],(126,91,57),10,.1);poly('arrow_tip',[(x+65,y-15),(x+91,y),(x+65,y+15)],(91,101,106),.19);poly('feather',[(x-67,y-18),(x-27,y),(x-67,y+18)],(169,175,177),.2)

def blade(x,y,trim=False):
    for i in range(8):
        poly('blade_seg',[(x+i*16-15,y-i*22),(x+i*16+12,y-i*22-16),(x+i*16+25,y-i*22+7),(x+i*16-2,y-i*22+24)],(66,184,134) if trim and i%2 else (87,116,132),.3)
    N.line('guard',[(x-30,y-25),(x+32,y+22)],(65,49,39),19,.33);N.line('grip',[(x,y),(x-33,y+47)],(102,68,45),18,.32)

def trimmed_sword():
    official('TrimSword','item/iron_sword.png',400,1010,305,305)
    for i in range(5):
        x=400+19*i;y=1010-19*i;poly('JadeTrim'+str(i),[(x-7,y-7),(x+7,y-7),(x+7,y+7),(x-7,y+7)],(76,179,128),.31)

def carrot(x,y):
    poly('carrot',[(x-100,y-15),(x-20,y-66),(x+75,y-8),(x+100,y+13),(x+62,y+35),(x-90,y+30)],(241,127,33),.25)
    for i in range(5):N.line('carrot_ridge',[(x-62+i*30,y-9),(x-52+i*30,y+10)],(199,85,32),7,.27)
    for i in range(3):poly('leaves',[(x-110,y),(x-160-i*10,y-35+i*31),(x-144,y+12+i*9)],(59,168,62),.29)

SHOTS=[('intro',0,59,'Idea experiments','A new trail of block ideas'),('cake',60,239,'Cake flavors','Different cakes for different tastes'),('glass',240,309,'Egg versus glass','Can one egg crack a window?'),('tag',310,383,'Tracking tagged animals','A locator for a named companion'),('flail',384,494,'Chain flail','A heavy core on a chain'),('milk',495,593,'Chocolate milk armor','A rather unusual material'),('fort',594,644,'Cushion fort','Stack soft blocks into a shelter'),('trim',645,677,'Weapon trims','A little extra color'),('wolf',678,824,'Arrow retrieval','A trained companion brings it back'),('carrot',825,953,'Carrot armor','An edible equipment experiment'),('outro',954,1005,'Experiment finished','')]

class Production:
    def __init__(self,shot):
        bpy.ops.wm.read_factory_settings(use_empty=True);self.scene=bpy.context.scene
        s=self.scene;s.render.engine='BLENDER_EEVEE' if bpy.app.version >= (5,0) else 'BLENDER_EEVEE_NEXT';s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100;s.render.fps=FPS
        if hasattr(s,'eevee') and hasattr(s.eevee,'taa_render_samples'):s.eevee.taa_render_samples=4
        s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=65;s.view_settings.view_transform='Standard';s.render.film_transparent=False
        world=bpy.data.worlds.new('White');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1);s.world=world
        cam=bpy.data.objects.new('Orthographic',bpy.data.cameras.new('Orthographic'));s.collection.objects.link(cam);cam.location=(0,0,20);cam.data.type='ORTHO';cam.data.ortho_scale=19.2;s.camera=cam;self.cam=cam
        self.shot=shot;self.hero=HeroRig('TrailGuide');self.g={};self.first=next(a for n,a,b,c,d in SHOTS if n==shot)
        if shot not in ('intro','outro'):label(*next((c,d) for n,a,b,c,d in SHOTS if n==shot))
        def grp(key,fn,at):self.g[key]=Group(key,fn,at)
        if shot in ('intro','cake'):
            grp('cake1',lambda:cake('dark',350,875,(105,66,45),(83,49,39)),(350,925));grp('cake2',lambda:cake('light',790,875,(187,125,69),(251,244,218)),(790,925))
            if shot=='cake':grp('impact',lambda:impact('CakeImpact',880,1080,415,230),(880,1080))
            if shot=='intro':
                poly('intro_sky',[(0,0),(1080,0),(1080,1920),(0,1920)],(204,235,237),-4)
                for i in range(12):
                    yy=165+i*64;poly('sky_band'+str(i),[(0,yy),(1080,yy),(1080,yy+65),(0,yy+65)],(int(163+i*4),int(166+i*6),int(229+i*1.6)),-3.9)
                for i,(xx,yy) in enumerate(((110,1350),(315,1440),(535,1380),(755,1510),(980,1425))):box('SnowTerrain'+str(i),xx,yy,300,340,180,[(230,240,244),(245,249,250),(193,218,229)],-2.0,seed=i+8)
                N.text('Title','BLOCK IDEAS',540,390,100,TEAL,'CENTER',.4);N.text('Subtitle','TRAIL GUIDE EXPERIMENTS',540,470,34,INK,'CENTER',.4)
        elif shot=='glass':
            grp('stand',lambda:box('woodstand',290,1075,246,155,148,[(132,96,55),(168,131,75),(104,78,48)],z=-.4),(290,1175));grp('window',lambda:glass(290,830),(290,1000));grp('egg',lambda:official('Egg','item/egg.png',738,900,94,94),(738,900))
            grp('crack',lambda:[N.line('crack',[(290,1002),end],(65,118,129),7,.15) for end in [(215,945),(393,935),(376,1097),(228,1115),(271,909)]],(290,1000))
            for i in range(8):
                x=290+(i%4-1.5)*39;y=950+(i//4)*76;grp('shard'+str(i),lambda i=i,x=x,y=y:poly('Shard'+str(i),[(x-24,y-25),(x+31,y-13),(x+9,y+33)],(149,209,215),.14),(x,y))
        elif shot=='tag':
            grp('horse',lambda:animal('Pony',360,1060,'horse'),(360,1060));grp('tag',lambda:(N.rounded_box('NameTag',271,870,175,52,10,(220,231,228),INK,4,.2),N.text('Named','Scout',358,905,28,INK,'CENTER',.3)),(360,900))
            grp('locator',lambda:[N.rounded_box('Slot'+str(i),292+i*66,650,58,43,5,(206,212,210),INK,4,.15) for i in range(7)],(520,675));grp('dot',lambda:N.ellipse('locator_dot',520,670,15,15,TEAL,z=.32),(520,670))
        elif shot=='flail':
            grp('table',lambda:N.crafting_table((290,1010),.78,z=-.3),(290,1110));grp('head',lambda:box('core',780,925,125,90,80,[(77,91,111),(106,127,144),(54,66,83)],z=.3),(780,1005));
            for i in range(9):grp('chain'+str(i),lambda i=i:N.ellipse('Link'+str(i),0,0,15,8,(238,240,240),(69,82,88),6,.22),(0,0))
        elif shot=='milk':
            grp('milk',lambda:box('MilkCup',330,920,132,142,88,[(142,94,65),(175,125,86),(104,70,50)],z=.2),(330,1000));grp('armor',lambda:poly('armor',[(465,990),(615,990),(625,1120),(455,1120)],(111,72,48),.25),(540,1050));grp('impact',lambda:impact('MilkImpact',540,1050,760,210),(540,1050))
        elif shot=='fort':
            for i,(x,y) in enumerate([(250,1120),(460,1110),(680,1120),(350,940),(570,930),(460,760)]):
                palette=[[(176,66,59),(212,92,81)],[(59,128,168),(85,156,189)],[(69,155,86),(118,186,95)],[(202,161,57),(225,182,71)],[(139,88,169),(171,119,189)],[(67,148,140),(102,183,165)]][i];grp('p'+str(i),lambda i=i,x=x,y=y,palette=palette:box('Cushion'+str(i),x,y,235,88,130,palette,z=-.2+i*.08),(x,y))
        elif shot=='trim':
            grp('plain',lambda:official('IronSword','item/iron_sword.png',400,1010,305,305),(310,1110));grp('trim',trimmed_sword,(310,1110))
        elif shot=='wolf':
            grp('wolf',lambda:animal('Companion',300,1120,'wolf'),(300,1120));grp('arrow',lambda:official('Arrow','item/arrow.png',300,1140,155,155),(300,1140));grp('bow',lambda:official('Bow','item/bow.png',720,980,240,240),(720,980))
        elif shot=='carrot':
            grp('carrot',lambda:official('Carrot','item/carrot.png',310,1020,255,255),(310,1020));grp('armor',lambda:poly('orange_armor',[(468,990),(612,990),(625,1135),(455,1135)],(244,128,38),.25),(540,1060));grp('impact',lambda:impact('CarrotImpact',540,1050,630,175),(540,1050))
        elif shot=='outro':
            for i in range(32):
                yy=i*60; shade=int(181+65*i/31);poly('OutroTone'+str(i),[(0,yy),(1080,yy),(1080,yy+61),(0,yy+61)],(shade,shade,shade),-3)
    def update(self,frame):
        t=(frame-self.first)/30; shot=self.shot; p=Pose(center=(670,865),radius=117,shirt=TEAL,expression='smile',head_angle=.025*math.sin(t*5),blink=blink(t),hands={'L':(-.78,1.9),'R':(.78,1.9)})
        p.feet={'L':(-.50,3.98),'R':(.58,4.02)}; p.gaze=(0,0)
        hide_hero=False
        def hand(side,x,y):p.hand_pins[side]=(x,y)
        if shot in ('intro','cake'):
            u=e(t,1.35,2.4) if shot=='cake' else 0; cx=tlerp(540,260,u); cy=tlerp(862,993,u); p.center=(cx,cy); p.radius=tlerp(120,72,u);p.expression='grin' if t<1.6 else 'worry' if t<3.0 else 'skeptical'; scale=p.radius/120;sway=math.sin(t*3)*25*scale
            hand('L',cx-175*scale,cy+158*scale+sway);hand('R',cx+175*scale,cy+158*scale-sway);self.g['cake1'].at(cx-190*scale,cy+98*scale+sway,.14*math.sin(t*3),scale=scale);self.g['cake2'].at(cx+190*scale,cy+98*scale-sway,-.14*math.sin(t*3),scale=scale,show=shot=='cake' or t>1)
            if shot=='cake':self.g['impact'].set(scale=.88+.13*math.sin(t*9),show=t>1.95)
        elif shot=='glass':
            u=e(t,.65,1.15);v=e(t,1.15,1.6);p.expression='determined' if t<1.2 else 'shock';x=tlerp(760,290,v);y=910-95*u+100*v;hand('R',760,910-95*u);self.g['egg'].at(x,y,angle=-v*.8,show=v<.98);self.g['crack'].set(show=v>.82 and t<1.78);self.g['window'].set(show=t<1.78);p.head_angle=-.14*v
            q=e(t,1.78,2.25)
            for i in range(8):self.g['shard'+str(i)].set(dx=(i%4-1.5)*85*q,dy=110*q+90*q*q,angle=(i-3.5)*.8*q,show=t>=1.78 and q<.99)
        elif shot=='tag':
            u=e(t,.2,2.1);self.g['horse'].at(340+200*u,1060);self.g['horse'].gait(t,1 if .2<t<2.1 else 0);self.g['tag'].at(340+200*u,900);self.g['locator'].set(show=t>.45);self.g['dot'].at(350+350*u,670,show=t>.45);p.gaze=(-.7,0);hand('L',590,990);p.expression='smile'
        elif shot=='flail':
            ang=1.5*math.sin(max(0,t-.65)*4.5)*(1-e(t,2.65,3.7));grip=(550,1000);x=grip[0]+math.cos(ang)*200;y=grip[1]+math.sin(ang)*180;hand('L',*grip);self.g['head'].at(x,y,ang);p.expression='determined' if t<2.8 else 'grin';p.head_angle=.09*math.sin(t*5)
            for i in range(9):
                u=i/9;self.g['chain'+str(i)].at(tlerp(grip[0],x,u),tlerp(grip[1],y,u)+12*math.sin(math.pi*u),-ang+(math.pi/2 if i%2 else 0))
        elif shot=='milk':
            u=e(t,.4,1.4);p.center=(540,865);hand('L',tlerp(330,490,u),tlerp(1040,940,u));self.g['milk'].at(tlerp(330,490,u),tlerp(1000,910,u),-.5*u,show=t<1.5);hide_hero=.95<t<2.64;self.g['milk'].set(show=t<.95);self.g['armor'].set(show=t>=2.64);self.g['impact'].set(scale=.95+.08*math.sin(t*8),show=hide_hero);p.expression='shock' if t>1.5 else 'smile'
        elif shot=='fort':
            p.center=(520,1010);p.radius=84;p.expression='grin';p.hands={'L':(-1.1,1.4),'R':(1.05,1.4)}
            for i in range(6):
                u=e(t,i*.14,i*.14+.48);self.g['p'+str(i)].set(dy=-270*(1-u),show=t>i*.14)
        elif shot=='trim':
            p.center=(650,930);p.radius=145;hand('L',321,1120);self.g['plain'].set(show=t<.45);self.g['trim'].set(show=t>=.45);p.expression='grin'
        elif shot=='wolf':
            u=e(t,.75,1.15);v=e(t,1.15,2.25);r=e(t,2.5,4.1);hand('R',720,1000);hand('L',630,990);p.gaze=(-.8,0);self.g['bow'].set(angle=.1*math.sin(t*4));dogx=300-140*v+390*r;self.g['wolf'].at(dogx,1120);self.g['wolf'].gait(t,1 if 1.15<t<2.25 or 2.5<t<4.1 else 0);ax=720-560*u if t<2.25 else tlerp(160,dogx-85,e(t,2.25,2.5));ay=1040+100*u if t<2.25 else tlerp(1140,1090,e(t,2.25,2.5));self.g['arrow'].at(ax,ay,show=t>.62);p.expression='grin' if r>.5 else 'smile'
        elif shot=='carrot':
            p.center=(540,865);u=e(t,.2,1.0);hand('L',tlerp(310,465,u),1040);hand('R',660,1040);self.g['carrot'].at(tlerp(310,475,u),1020,angle=-.2*u,show=t<2.4);self.g['armor'].set(show=t>=2.4);p.expression='grin' if t<2.4 else 'worry';p.head_angle=.10*math.sin(t*5);hide_hero=t>3.1;self.g['armor'].set(show=2.4<=t<=3.1);self.g['impact'].set(scale=1+.09*math.sin(t*7),show=hide_hero)
        elif shot=='outro':
            p.center=(540,880);p.radius=125+290*e(t,0,.7);p.expression='worry' if t>.35 else 'shock';p.hands={'L':(-.8,2.4),'R':(.8,2.4)}
        self.hero.update(p)
        # Preserve the quadrilateral shirt silhouette: automatic Bezier handles round it into an oval.
        for k in self.hero.objects['shirt_outline'].data.splines[0].bezier_points:
            k.handle_left_type=k.handle_right_type='VECTOR'
        trail(self.hero)
        if hide_hero:
            for ob in self.hero.objects.values():ob.hide_render=True
        # Cap and vest use head-local and torso-interpolated coordinates, respectively.
        self.scene.frame_set(frame+1)

if __name__=='__main__':
    shot,out,start,end=sys.argv[sys.argv.index('--')+1:]; start,end=int(start),int(end);prod=Production(shot);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    for frame in range(start,end+1):
        prod.update(frame)
        if os.environ.get('BUILD_ONLY')=='1':continue
        prod.scene.render.filepath=str(out/f'frame_{frame:06d}.png');bpy.ops.render.render(write_still=True)
