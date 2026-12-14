"""WHO ESCAPES PRISON? — native Blender 2D production.
The reference is used only for sampled semantic joint, camera and water-level observations.
Persistent planar character pivots, authored brick geometry, articulated props and effects.
No reference images, QMS, pixel meshes, volumetric characters or image generation.
Run on GitHub. Each lane is an independently editable .blend.
"""
import bpy, math, json, sys, argparse, hashlib, random
from pathlib import Path
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
for d in ('kay_structured','kay_foundation'):sys.path.insert(0,str(ROOT/d))
from structured_rig import Rig2D, V, ray, rad, empty, attach
from native_motion_probe import capsule, disk, rgb, shade
W,H,FPS,N=1080,378,60,2100
COLORS=('#9AF02C','#FF353D','#397FF5','#FFC524')
NAMES=('MADNESS','OBSESSION','DISCIPLINE','MOTIVATION')
RANKS=('2ND','3RD','1ST','')
OPEN=(30.35,32.75,28.48,100.)
DOOR_START=(23.8,17.35,24.9,100.)
STAIR_START=(22.45,15.85,23.25,100.)
FREE=(18.45,12.72,22.18,100.)
TITLE=(18.95,26.75,100.,100.)
CUTS=(20.05,27.58,100.,100.)
DX=1340.;FLOOR=230.
DISC_X,DISC_W,DISC_RISE,DISC_STEPS=960.,30.,44.,8
DISC_T,DISC_TH,DISC_SH,DISC_GAP=86.,58.,56.,28.
FONT=Path('/usr/share/fonts/truetype/lato/Lato-Black.ttf')
FONTFALL=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
DATA=json.loads((ROOT/'kay_prison/motion.json').read_text())
assert DATA['frames']==N and DATA['sample_step']==6 and all(len(r)==350 for r in DATA['rows'])
def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def sm(x):x=clamp(x);return x*x*(3-2*x)
def lerp(a,b,t):return a+(b-a)*t
def keyvals(keys,t):
    if t<=keys[0][0]:return keys[0][1]
    if t>=keys[-1][0]:return keys[-1][1]
    j=next(i for i in range(len(keys)-1) if t<=keys[i+1][0])
    a,b=keys[j:j+2];u=(t-a[0])/(b[0]-a[0])
    return lerp(a[1],b[1],sm(u))
def setkey(o,path,frame,index=-1):o.keyframe_insert(data_path=path,index=index,frame=frame)
def show(o,yes,f):o.hide_render=not yes;setkey(o,'hide_render',f)
def col(h):return np.asarray(rgb(h),np.float32)
def tint(c,f):return tuple(float(x) for x in np.r_[np.asarray(c)[:3]*f,1.])
def mesh(name,verts,faces,colors,z=0,parent=None):
    m=bpy.data.meshes.new(name);m.from_pydata([(float(x),float(y),0.) for x,y in verts],[],faces);m.update()
    o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);o.parent=parent;o.location.z=z
    a=m.color_attributes.new(name='Display_RGB',type='FLOAT_COLOR',domain='POINT')
    if isinstance(colors,str):colors=[rgb(colors)]*len(verts)
    elif len(colors)==4 and isinstance(colors[0],(float,int,np.floating)):colors=[colors]*len(verts)
    arr=np.asarray(colors,np.float32).reshape(-1)
    a.data.foreach_set('color',arr);m.color_attributes.active_color=a;o['native_planar']=True
    return o
def polygon(name,pts,c,z=0,parent=None):return mesh(name,pts,[tuple(range(len(pts)))],c,z,parent)
def box(name,x,y,w,h,c,z=0,parent=None):return polygon(name,[(x,y),(x+w,y),(x+w,y+h),(x,y+h)],c,z,parent)
def ellipse(name,x,y,rx,ry,c,z=0,parent=None,n=48):
    pts=[(x+rx*math.cos(j*math.tau/n),y+ry*math.sin(j*math.tau/n)) for j in range(n)]
    return polygon(name,pts,c,z,parent)
def ring(name,rx,ry,width,c,z=0,parent=None,n=24):
    pts=[(a*math.cos(j*math.tau/n),b*math.sin(j*math.tau/n)) for a,b in ((rx-width,ry-width),(rx,ry)) for j in range(n)]
    faces=[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)]
    return mesh(name,pts,faces,c,z,parent)
def line(name,a,b,w,c,z=0,parent=None):
    a,b=V(*a),V(*b);d=b-a
    if d.length<1e-6:d=V(1e-6,0)
    q=V(-d.y,d.x).normalized()*w/2
    return polygon(name,[a+q,b+q,b-q,a-q],c,z,parent)
def stroke(name,points,w,c,z=0,parent=None):
    return [line(name+'_'+str(j),points[j],points[j+1],w,c,z,parent) for j in range(len(points)-1)]
def gradient_rect(name,x,y,w,h,c0,c1,z=0,parent=None):
    return mesh(name,[(x,y),(x+w,y),(x+w,y+h),(x,y+h)],[(0,1,2,3)],[rgb(c0),rgb(c0),rgb(c1),rgb(c1)],z,parent)
def radial(name,x,y,rx,ry,colors,z=0,parent=None):
    n=72;pts=[];cs=[];fs=[]
    for r,c in colors:
        for i in range(n):
            a=i*math.tau/n;pts.append((x+max(.0001,r)*rx*math.cos(a),y+max(.0001,r)*ry*math.sin(a)));cs.append(rgb(c))
    for j in range(len(colors)-1):
        for i in range(n):fs.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    fs.append(tuple(range(n)));return mesh(name,pts,fs,cs,z,parent)
def text_obj(name,body,x,y,height,color,z=23,center=False,maxw=None):
    c=bpy.data.curves.new(name,'FONT');c.body=body;c.align_x='CENTER' if center else 'LEFT'
    if FONT.exists() or FONTFALL.exists():c.font=bpy.data.fonts.load(str(FONT if FONT.exists() else FONTFALL),check_existing=True)
    o=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(o);o.location=(x,y,z);o.color=rgb(color)
    bpy.context.view_layer.update();k=height/max(o.dimensions.y,.01);kx=min(k,maxw/max(o.dimensions.x,.01)) if maxw else k
    o.scale=(kx,k,k);bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.object.convert(target='MESH');o['text_content']=body
    a=o.data.color_attributes.new(name='Display_RGB',type='FLOAT_COLOR',domain='POINT')
    a.data.foreach_set('color',list(rgb(color))*len(o.data.vertices));o.data.color_attributes.active_color=a
    return o
def outline_text(name,body,x,y,h,color,z=23,center=False,maxw=None):
    # Black outline/shadow preserves subtitle legibility against the bright water and door.
    back=text_obj(name+'_shadow',body,x+1.6,y-1.7,h+1.5,'#020305',z,center,maxw)
    front=text_obj(name,body,x,y,h,color,z+.05,center,maxw);return [back,front]
def configure(w,h):
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=w;s.render.resolution_y=h;s.render.resolution_percentage=100
    s.render.fps=FPS;s.render.fps_base=1;s.frame_start=1;s.frame_end=N;s.render.use_lock_interface=True
    sh=s.display.shading;sh.light='FLAT';sh.color_type='VERTEX';sh.show_shadows=False;sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=False;sh.background_type='WORLD'
    s.display.render_aa='8';s.world.color=(0,0,0);s.view_settings.view_transform='Raw';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=10
    cam=bpy.data.cameras.new('Orthographic_2D');o=bpy.data.objects.new(cam.name,cam);s.collection.objects.link(o)
    cam.type='ORTHO';cam.ortho_scale=w;cam.clip_end=1000;o.location=(w/2,h/2,500);s.camera=o
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    return s
class Batch:
    def __init__(self):self.v=[];self.f=[];self.c=[]
    def q(self,x,y,w,h,colors):
        j=len(self.v);self.v += [(x,y),(x+w,y),(x+w,y+h),(x,y+h)];self.f.append((j,j+1,j+2,j+3))
        self.c += [colors]*4 if len(colors)==4 and isinstance(colors[0],(int,float,np.floating)) else list(colors)
    def poly(self,pts,c):
        j=len(self.v);self.v+=list(pts);self.f.append(tuple(range(j,j+len(pts))));self.c += [c]*len(pts)
    def finish(self,name,z,p):return mesh(name,self.v,self.f,self.c,z,p)
def brickwall(parent):
    rng=random.Random(53);b=Batch();cracks=Batch()
    # Individual masonry faces and bevel strips, generated from a repeatable brick layout.
    # Not a raster mosaic or source contour.
    for row,y in enumerate(range(-40,850,35)):
        for x0 in range(-460,2520,75):
            x=x0+(37 if row%2 else 0)
            dark=.55 if x<0 else (.79 if x>900 and y>225 else 1.)
            q=rng.uniform(.85,1.12)*dark
            base=np.array([.150,.158,.192])*q
            for k in range(4):
                yy=y+3+k*7.1;g=1-.04*k
                c=tuple(np.r_[np.clip(base*g,0,1),1.])
                if x>=890:
                    for sub in range(5):b.q(x+2+sub*71/5,yy,71/5,7.2,c)
                else:b.q(x+2,yy,71,7.2,c)
            b.q(x+2,y+31,71,1.8,tuple(np.r_[np.clip(base*1.25,0,1),1.]))
            b.q(x+2,y+1.2,71,2,tuple(np.r_[base*.50,1.]))
            b.q(x+1,y+2,1.7,31,tuple(np.r_[base*.62,1.]))
            if rng.random()<.14:
                xx=x+rng.uniform(16,60);yy=y+2
                pts=[(xx,yy),(xx-3,yy+8),(xx+2,yy+16),(xx-4,yy+24),(xx-2,yy+32)]
                for a,c0 in zip(pts[:-1],pts[1:]):
                    d=V(*c0)-V(*a);n=V(-d.y,d.x).normalized()*.75
                    cracks.poly([V(*a)+n,V(*c0)+n,V(*c0)-n,V(*a)-n],(.04,.046,.065,1.))
    wall=b.finish('MASONRY_wall_with_authored_bevels',.2,parent);cr=cracks.finish('MASONRY_authored_cracks',.25,parent)
    wall['wettable']=True;cr['wettable']=True
    return wall,cr
def mark_wet(o):o['wettable']=True;return o
def wet_group(objs):
    for o in objs:o['wettable']=True
def stage(lane):
    s=configure(W,H)
    box('base',-400,-200,1900,1000,'#11131B',-1)
    world=empty('CTL_STAGE_CAMERA_PAN_ZOOM');world['semantic']='independent 2D camera-space world transform'
    wall,cr=brickwall(world)
    # Dark left partition, steel cell edge, actual floor ledges.
    mark_wet(box('cell_floor',0,-13,1120,15,'#10131B',.7,world))
    mark_wet(box('cell_floor_edge',0,1,1120,3,'#4B4F58',.8,world))
    box('left_wall_edge',-2,0,5,600,'#5B5D66',.65,world)
    box('left_wall_shadow',-8,0,5,600,'#080A0F',.66,world)
    # Window vent, pale beams are baked as smooth native vertex tint (see water/light handler).
    box('vent_recess',427,339,77,33,'#10131C',.9,world)
    for j in range(6):
        gradient_rect('vent_bar_'+str(j),431+12*j,341,5,30,'#33435F','#6687B5',1.0,world)
    # Metal wall shackle plate and fixed bolts.
    mark_wet(box('anchor_plate_shadow',12,44,28,43,'#10131A',2,world))
    mark_wet(gradient_rect('anchor_plate',15,47,22,37,'#313642','#555963',2.1,world))
    for x in (18,34):
        for y in (51,80):mark_wet(ellipse('anchor_bolt',x,y,2.3,2.3,'#A0A5AD',2.2,world,20))
    anchor=ring('anchor_eye',7,9,2,'#9EA5AF',2.35,world);anchor.location.x=25;anchor.location.y=67;mark_wet(anchor)
    # Hanging light, downpipe, wooden stool.
    box('lamp_mount',543,330,7,14,'#453B34',1.3,world);box('lamp_cord',546,313,2,18,'#18171D',1.3,world)
    radial('lamp_bloom',547,309,18,18,[(0.,'#FFF2DA'),(.16,'#FAD2A5'),(.45,'#7E6353'),(1.,'#3C3432')],1.55,world)
    ellipse('lamp_bulb',547,309,3.2,3.5,'#FFF2D4',1.7,world,24)
    box('pipe_top',665,335,22,55,'#48382C',1.4,world);box('pipe_top_rim',662,334,27,7,'#7C6854',1.45,world)
    box('pipe_shadow',681,339,5,43,'#241D1B',1.5,world)
    stool=empty('CTL_STOOL_FLOAT',world,(520,0,0))
    for a,b in [((-22,0),(-17,34)),((20,0),(15,34))]:
        mark_wet(line('stool_leg_shadow',a,b,7,'#3A281C',1.75,stool));mark_wet(line('stool_leg',a,b,4,'#875B32',1.8,stool))
    mark_wet(box('stool_brace',-18,10,36,4,'#5B4027',1.8,stool))
    mark_wet(box('stool_seat',-28,33,56,7,'#6F472B',1.85,stool))
    mark_wet(box('stool_highlight',-27,38,54,2,'#BD844A',1.9,stool))
    # Native staircase silhouette and separate treads; corridor above water.
    stair_x,sw,rise,steps=(DISC_X,DISC_W,DISC_RISE,DISC_STEPS) if lane==2 else (780.,34.,23.,10)
    for j in range(steps):
        x=stair_x+j*sw;y=(j+1)*rise
        box('step_riser_'+str(j),x,0,sw,y,'#232631',2.7,world)
        box('step_tread_'+str(j),x,y-2,sw,2.5,'#494A55',2.8,world)
    landing=stair_x+sw*steps
    box('upper_corridor_floor',landing,0,1400,FLOOR,'#171921',2.7,world)
    box('upper_floor_edge',landing,FLOOR-2,1400,4,'#45444A',2.8,world)
    box('upper_floor_shadow',landing,FLOOR-11,1400,7,'#11131A',2.75,world)
    # Door frame and opening are independently editable planar objects.
    portal=empty('CTL_EXIT_PORTAL',world,(DX,FLOOR,0))
    box('door_recess',-6,0,141,326,'#080A10',3,portal)
    for x in (-10,126):
        gradient_rect('door_jamb',x,0,11,331,'#34363D','#767882',3.3,portal)
        box('door_jamb_dark',x+8,0,2,331,'#191B23',3.35,portal)
    box('door_lintel',-10,325,147,8,'#45464D',3.3,portal)
    portal_light=gradient_rect('EXIT_GOLDEN_OPENING',1,0,124,325,'#F4C64E','#FFF8B1',3.12,portal)
    wedge=mesh('EXIT_LIGHT_ON_FLOOR',[(0,0),(-330,0),(-110,-19),(125,-5)],[(0,1,2,3)],[rgb('#F1C55C'),rgb('#29251F'),rgb('#54452C'),rgb('#F4CE69')],3.1,portal)
    gate=empty('CTL_GATE',portal,(0,0,0))
    for j in range(9):
        x=8+j*13.6
        box('gate_bar_shadow_'+str(j),x-2,0,6,326,'#14171F',3.4,gate)
        gradient_rect('gate_bar_metal_'+str(j),x,0,3.2,326,'#73747B','#ABABB0',3.45,gate)
        box('gate_bar_edge_'+str(j),x+2,0,1,326,'#40434C',3.46,gate)
    for y in (8,107,214,319):
        gradient_rect('gate_crossbar',3,y,119,6,'#292C35','#666871',3.5,gate)
    ly=128. if lane==2 else 121.
    box('lock_housing',-7,ly-17,24,34,'#2B2D32',3.65,gate)
    lock=ring('lock_gold_ring',9,9,2.8,'#D7A53B',3.7,gate);lock.location.x=4;lock.location.y=ly
    ellipse('lock_inner',4,ly,3,4,'#090B10',3.71,gate,20)
    # The hanger is a real wire prop with a separate transform, not a background decal.
    hanger=empty('CTL_HANGER')
    for i,(a,b) in enumerate([((-29,-21),(0,9)),((0,9),(29,-21)),((29,-21),(-29,-21)),((0,9),(0,17)),((0,17),(-5,21)),((-5,21),(-3,26)),((-3,26),(3,25)),((3,25),(6,20))]):
        mark_wet(line('hanger_wire_shadow_'+str(i),a,b,4,'#171B22',6,hanger))
        mark_wet(line('hanger_wire_'+str(i),a,b,2.2,'#D4D7DF',6.05,hanger))
    if lane==2:
        for j,(a,b) in enumerate([((-38,0),(38,0)),((38,0),(42,5))]):
            mark_wet(line('pick_wire_shadow_'+str(j),a,b,3.6,'#16191F',6,hanger))
            mark_wet(line('pick_wire_'+str(j),a,b,1.8,'#E4E8EE',6.07,hanger))
    chain=[]
    for j in range(32):
        o=ring('CHAIN_link_%02d'%j,7.2,3.6,1.05,'#858A94',5.2 if j%2==0 else 5.23,n=20)
        mark_wet(o);chain.append(o)
    return s,world,stool,portal,portal_light,wedge,gate,hanger,chain
class PrisonRig(Rig2D):
    def __init__(self,name,color,p,origin):
        self.discipline=name=='DISCIPLINE'
        super().__init__(name,color,p,origin)
        if self.discipline:
            self.ctl['shoulder'].location.x=DISC_T
            for side in ('near','far'):
                self.ctl[side+'_knee'].location.x=DISC_TH
                self.ctl[side+'_ankle'].location.x=DISC_SH
    def stroke(self,name,ctl,length,color,z):
        if name.endswith('_foot'):return
        if self.discipline:
            if name=='torso':length=DISC_T
            elif name.endswith('_thigh'):length=DISC_TH
            elif name.endswith('_shin'):length=DISC_SH
        self.art.extend([attach(capsule(self.name+'_'+name+'_outline',length,12.4,rgb('#11141A'),0),ctl,z),
                         attach(capsule(self.name+'_'+name+'_fill',length,10.0,color,0),ctl,z+.08)])
def rgba_to_vertices(o):
    if o.type!='MESH':return
    if not o.data.color_attributes.active_color:
        a=o.data.color_attributes.new(name='Display_RGB',type='FLOAT_COLOR',domain='POINT')
        a.data.foreach_set('color',list(o.color)*len(o.data.vertices));o.data.color_attributes.active_color=a
def make_rig(lane):
    r=PrisonRig(NAMES[lane],COLORS[lane],{'scale':1.0},V(0,0))
    for o in r.art:
        rgba_to_vertices(o);o['wettable']=True;o['character_art']=True
        o['far_limb']=('_far_' in o.name);o['outline']=('_outline' in o.name)
    # Independent detachable arm-shaped tool, stylized non-graphic accent only.
    tool=empty('CTL_DETACHED_TOOL');parts=[]
    for j,(a,b) in enumerate([((0,0),(40,0)),((40,0),(70,19))]):
        parts += [line('tool_outline_'+str(j),a,b,12,'#9AF02C',8.8,tool),line('tool_fill_'+str(j),a,b,8,'#101417',8.85,tool)]
    parts.append(ellipse('tool_accent',1,0,4,4,'#BC2940',8.9,tool,20));wet_group(parts)
    # A small flat color accent for transformation, not a 3D wound model.
    accents=[]
    for suffix,ctl,px,py in [('shoulder',r.ctl['shoulder'],0.,0.),('head',r.ctl['head'],11.,11.)]:
        o=ellipse('transformation_accent_'+suffix,px,py,3.8,5.2,'#D33448',9.35,ctl,20);o['wettable']=True;accents.append(o)
    return r,tool,parts,accents
# Camera landmark knots from the actual new reference. Values are screen cell-edge X
# and door opening X; the authored stage remains spatially continuous.
LEFT=[
[(0,178),(3,178),(6,175),(8,171),(9,180),(10,36),(11,231),(12,221),(13,190),(14,149),(15,177),(16,135),(17,102),(18,-15),(20,-12),(21,-145),(22,-460)],
[(0,181),(6,177),(7,351),(8,295),(9,265),(10,342),(11,347),(12,343),(13,18),(14,43),(15,-190),(16,-490)],
[(0,184),(3,180),(4,123),(5,55),(6,52),(7,54),(8,106),(9,68),(10,90),(11,160),(12,182),(13,99),(14,21),(15,121),(16,24),(17,127),(18,5),(19,-5),(20,-15),(21,139),(22,80),(23,40),(24,-315)],
[(0,169),(6,171),(7,202),(8,202),(9,405),(10,408),(11,392),(12,401),(13,312),(35,312)]]
DOOR=[
[(23.8,930),(24,570),(25,540),(26,540),(27,630),(28,569),(29,560),(30,600),(30.7,570),(35,570)],
[(17.35,929),(18,480),(19,480),(20,500),(21,460),(22,600),(23,520),(24,500),(25,520),(26,500),(28,500),(29,500),(30,500),(31,580),(32,530),(33,520),(35,520)],
[(24.9,750),(25,710),(25.25,680),(25.5,650),(25.75,590),(26,584),(26.25,592),(26.5,588),(27,584),(27.5,590),(28,588),(28.25,597),(28.5,630),(28.75,590),(29,570),(35,570)],
[(0,180),(35,180)]]
DIALOGS=[
[(1.72,2.52,'Stupid chain.'),(10.65,11.45,'HAHAHA!'),(11.72,13.65,"I don't need this arm anyway."),(14.7,15.55,'HAHAHAHAH'),(20.55,21.7,"That's better."),(28.55,29.65,'Perfect fit.')],
[(8.85,9.62,'Not yet.'),(22.65,23.55,'YOU WILL OPEN.'),(24.65,25.95,"I'LL NEVER GIVE UP."),(27.8,29.05,'Now nothing can stop me.')],
[(3.65,4.65,'Too high.'),(13.65,15.05,'Almost there.'),(15.6,16.5,'Then adapt.')],
[(2.55,3.6,"Easy! I've got this!"),(4.65,5.55,"Why won't it work?!"),(6.7,8.75,"I'll try again later...")]]
def sample(row,lane):
    x,y,percent,water,*aa=row;sc=percent/100
    T,TH,SH,GAP=(DISC_T,DISC_TH,DISC_SH,DISC_GAP) if lane==2 else (79.,48.,48.,27.)
    ang=[math.radians(v*2) for v in aa]
    def v(a,l):return V(math.cos(a)*l,-math.sin(a)*l)
    head=V(x,H-y);sh=head+v(ang[0],GAP*sc);hip=sh+v(ang[1],T*sc)
    p={'hip':hip,'shoulder':sh,'head':head}
    for side,off in [('near',2),('far',4)]:
        k=hip+v(ang[off],TH*sc);a=k+v(ang[off+1],SH*sc);p[side+'_leg']=(hip,k,a,a+V(8*sc,0))
    for side,off in [('near',6),('far',8)]:
        e=sh+v(ang[off],44*sc);w=e+v(ang[off+1],43*sc);p[side+'_arm']=(sh,e,w)
    local={k:tuple((j-hip)/sc for j in val) if isinstance(val,tuple) else (val-hip)/sc for k,val in p.items()}
    return p,local,hip,sc,H-water
def camera_params(i,t,sc):
    left=keyvals(LEFT[i],t);y=12.
    if i==2 and t>=23.0:
        if t<25.0:
            xs=[(23.,40),(23.3,-24),(23.5,-148),(24.,-226),(24.3,-362),(24.5,-440),(24.8,-590),(25.,685-DX)]
            # Match the steep stair silhouette, then enter the close-up of the doorway.
            ys=[(23.,12),(23.5,12),(24.,-30),(24.3,-120),(24.5,-188),(24.8,-300),(25.,12-FLOOR)]
            return keyvals(xs,t),keyvals(ys,t)
        door=keyvals(DOOR[i],t)
        return door-DX*sc,12-FLOOR*sc-96*sm((sc-1.)/.45)+8*sm((t-28.55)/.45)
    if t>=STAIR_START[i]:
        u=sm((t-STAIR_START[i])/max(.25,DOOR_START[i]-STAIR_START[i]))
        door=keyvals(DOOR[i],t);target_x=door-DX*sc;target_y=12-FLOOR*sc
        left=lerp(left,target_x,u);y=lerp(y,target_y,u)
    return left,y
def solve_contact(a,b,l1,l2,hint):
    d=b-a
    if d.length<1e-5:d=V(1,0)
    u=d.normalized();r=clamp(d.length,abs(l1-l2)+.05,l1+l2-.05)
    end=a+u*r;x=(l1*l1-l2*l2+r*r)/(2*r)
    perp=V(-u.y,u.x);off=math.sqrt(max(0.,l1*l1-x*x))
    k0=a+u*x+perp*off;k1=a+u*x-perp*off
    return (k0 if (k0-hint).length<(k1-hint).length else k1),end
def aim_contact(p,side,target,sc,amount=1.):
    sh,e,w=p[side+'_arm'];target=w.lerp(target,clamp(amount))
    e,w=solve_contact(sh,target,44.*sc,43.*sc,e);p[side+'_arm']=(sh,e,w)
def disc_surface(x,left,y,sc):
    wx=(x-left)/sc
    if wx<DISC_X:return y
    if wx>=DISC_X+DISC_W*DISC_STEPS:return y+FLOOR*sc
    return y+max(1,min(DISC_STEPS,int((wx-DISC_X)/DISC_W)+1))*DISC_RISE*sc
# Reference-specific arm and tool angles from the 4 Hz sequence at 25–28.5 s.
# Degrees in native y-up coordinates. No frame textures or reference meshes.
LOCK_ACT=[
 (25.00,-108,-48,62),(25.25,-122,-31,23),
 (25.50,-119,-63,0),(25.75,-122,-55,0),(26.00,-102,-77,9),
 (26.25,-145,-20,46),(26.50,-145,-20,69),(26.75,-145,-20,70),
 (27.00,-143,-21,70),(27.25,-141,-19,47),(27.50,-127,-50,0),
 (27.75,-126,-54,-7),(28.00,-120,-64,-4),(28.22,-120,-63,-4),
 (28.48,-98,-65,-41),(28.75,-94,-65,-70)]
def lock_motion(t,idx):
    return keyvals([(r[0],r[idx]) for r in LOCK_ACT],t)
def arm_by_angles(p,side,a,b,sc,amount):
    sh,e,w=p[side+'_arm']
    a,b=math.radians(a),math.radians(b)
    target_e=sh+V(math.cos(a),math.sin(a))*44.*sc
    target_w=target_e+V(math.cos(b),math.sin(b))*43.*sc
    ee=e.lerp(target_e,amount);ww=w.lerp(target_w,amount)
    en,wn=solve_contact(sh,ww,44.*sc,43.*sc,ee)
    p[side+'_arm']=(sh,en,wn)
def disc_pose_contacts(p,t,left,y,sc,level):
    # Only correct visible support and prop contacts; preserve the measured head.
    if 23.35<=t<25.0:
        feet=[(side,p[side+'_leg'][2]) for side in ('near','far')]
        support=min(feet,key=lambda q:abs(q[1].y-disc_surface(q[1].x,left,y,sc)))[0]
        for side,a in feet:
            floor=disc_surface(a.x,left,y,sc)+5.*sc
            if side==support or a.y<floor:
                h,k,_a,toe=p[side+'_leg'];target=V(a.x,floor)
                dy=abs(target.y-h.y)
                if dy<113.9*sc:
                    reach=math.sqrt(max(0.,(113.9*sc)**2-dy*dy))
                    target.x=clamp(target.x,h.x-reach,h.x+reach)
                kn,an=solve_contact(h,target,DISC_TH*sc,DISC_SH*sc,k)
                p[side+'_leg']=(h,kn,an,an+V(8*sc,0))
    if t>=25.0:
        floor=y+FLOOR*sc+5.*sc
        for side in ('near','far'):
            h,k,a,toe=p[side+'_leg'];target=V(a.x,floor)
            if t>=25.6:target.x=h.x+(8. if side=='near' else -20.)*sc
            dy=abs(floor-h.y)
            if dy<113.9*sc:
                dx=math.sqrt(max(0.,(113.9*sc)**2-dy*dy))
                target.x=clamp(target.x,h.x-dx,h.x+dx)
            kn,an=solve_contact(h,target,DISC_TH*sc,DISC_SH*sc,h+V(35*sc,-52*sc))
            p[side+'_leg']=(h,kn,an,an+V(8*sc,0))
    if 15.0<=t<22.18:
        offx=keyvals([(15.,-48),(16.2,-105),(17.,-90),(17.8,-53),(19.,-62),(20.,-77),(20.5,-74),(22.18,-68)],t)
        offy=keyvals([(15.,-85),(16.2,-78),(17.,-95),(17.8,-17),(19.,-18),(20.,-104),(20.5,-94),(22.18,-92)],t)
        side=min(('near','far'),key=lambda z:p[z+'_arm'][2].x)
        aim_contact(p,side,p['head']+V(offx,offy),sc,sm((t-15.)/.18))
    if 25.0<=t<28.75:
        # Retain a stable hand identity and match authored elbow silhouettes.
        a,b,tool_angle=[lock_motion(t,j) for j in (1,2,3)]
        blend=sm((t-25.)/.2)*sm((28.75-t)/.20)
        arm_by_angles(p,'near',a,b,sc,blend)
        arm_by_angles(p,'far',a-7,b-9,sc,blend*.9)
        # Only horizontal insertion phases pin the curved tip to the lock.
        contact=sm((22.-abs(tool_angle))/12.)*sm((t-25.35)/.15)*sm((28.48-t)/.16)
        if contact>0.:
            lock=V(left+(DX+4.)*sc,y+(FLOOR+128.)*sc)
            ar=math.radians(tool_angle)
            target=lock-V(math.cos(ar),math.sin(ar))*39.*sc
            aim_contact(p,'near',target,sc,contact)
    return p
def set_xy(o,p,frame):
    o.location.x=p.x;o.location.y=p.y
    for j in (0,1):setkey(o,'location',frame,j)
def set_scale(o,sc,frame):
    o.scale=(sc,sc,1)
    for j in (0,1):setkey(o,'scale',frame,j)
def anglekey(o,a,f):o.rotation_euler.z=a;setkey(o,'rotation_euler',f,2)
def animation(lane,s,world,stool,portal,portal_light,wedge,gate,hanger,chain,rig,tool,tool_parts,accents):
    water=empty('CTL_WATER_LEVEL');water['level']=12.;water['active']=1.;water['door_open']=0.;water['black_title']=0.
    # Persistent text and intertitles. Only visibility and object transforms animate.
    label_color=COLORS[lane];labels=[]
    name0=outline_text('label_original','• '+NAMES[lane],15,H-35,27,label_color,maxw=390)
    newname='INSANITY' if lane==0 else 'MANIA' if lane==1 else NAMES[lane]
    name1=outline_text('label_transformed','• '+newname,15,H-35,27,label_color,maxw=390) if lane<2 else []
    name2=outline_text('label_rank','• '+newname+'  ·  '+RANKS[lane],15,H-35,27,label_color,maxw=430) if lane<3 else []
    labels=[name0,name1,name2]
    dialog=[]
    for j,(a,b,txt) in enumerate(DIALOGS[lane]):
        ob=outline_text('dialog_'+str(j),txt,540,H-82,30,'#F0EADB',26,True,910)
        dialog.append((a,b,ob))
    blackout=box('TRANSFORMATION_BLACK',-20,-10,1120,H+20,'#000000',3.95)
    transition=outline_text('TRANSFORMATION_TITLE',newname,540,H-83,64,label_color,26,True,650) if lane<2 else []
    # sample keyframes every 6 source frames, interpolate native actions between.
    rows=DATA['rows'][lane];prev_angle=[None]*len(chain);prior_wrist=None
    for j,row in enumerate(rows+[rows[-1]]):
        n=min(j*6,N-1);f=n+1;t=n/FPS
        p,local,hip,sc,level=sample(row,lane)
        left,y=camera_params(lane,t,sc)
        if lane==2:
            p=disc_pose_contacts(p,t,left,y,sc,level)
            local={k:tuple((j-hip)/sc for j in val) if isinstance(val,tuple) else (val-hip)/sc for k,val in p.items()}
        rig.bake_pose(local,f)
        set_xy(rig.root,hip,f);set_scale(rig.root,sc,f)
        set_xy(world,V(left,y),f);set_scale(world,sc,f)
        # Animated water level is a scalar controller. Source images are never render inputs.
        isblack=lane<2 and TITLE[lane]<=t<CUTS[lane]-.34
        wet=t<DOOR_START[lane]-.15 and not isblack
        op=sm((t-OPEN[lane])/.48)
        water['level']=float(level);water['active']=float(wet);water['door_open']=op;water['black_title']=float(isblack)
        for k in ('level','active','door_open','black_title'):setkey(water,'["'+k+'"]',f)
        gate.scale.x=max(.035,1-op);setkey(gate,'scale',f,0);show(portal_light,op>.001,f);show(wedge,op>.03,f)
        if lane==2:
            gate.location.x=124.*(1-gate.scale.x);setkey(gate,'location',f,0)
        # Stool rises and rocks with the surface in world coordinates, not a moving raster.
        stool.location.y=max(0,(level-y)/sc-33)*(.93 if wet else 0)
        stool.rotation_euler.z=.11*math.sin(t*2.4)*sm((t-5)/5)
        setkey(stool,'location',f,1);setkey(stool,'rotation_euler',f,2)
        # Choose shackled wrist by the spatially near hand and maintain continuity.
        wrists=[p['near_arm'][2],p['far_arm'][2]]
        if lane==2 and t<FREE[lane]:w=min(wrists,key=lambda q:q.x)
        elif prior_wrist is None:w=min(wrists,key=lambda q:q.x)
        else:w=min(wrists,key=lambda q:(q-prior_wrist).length+.38*max(0,q.x-min(a.x for a in wrists)))
        prior_wrist=w.copy()
        anchor=V(left+25*sc,y+67*sc)
        chain_on=wet and not isblack
        if t>=FREE[lane]:
            if lane==1 and t<DOOR_START[lane]:
                anchor=w+V(-100*sc,-65*sc)
            else:
                w=anchor+V(65*sc,-47*sc)
        sag=max(2*sc,min(94*sc,.38*(235*sc-(w-anchor).length)))
        if lane==2:
            slack=keyvals([(0,4),(3,22),(9,37),(15,22),(16,14),(17,28),(18,45),(20,48),(21,40),(22.18,12),(22.5,42),(35,42)],t)
            sag=max(sag,slack*sc)
            if t>=FREE[lane]:w=anchor+V(140*sc,-46*sc)
        for k,o in enumerate(chain):
            u=k/(len(chain)-1);q=anchor*(1-u)+w*u+V(0,-sag*math.sin(math.pi*u))
            d=w-anchor+V(0,-sag*math.pi*math.cos(math.pi*u));aa=math.atan2(d.y,d.x)
            if prev_angle[k] is not None:aa=prev_angle[k]+math.atan2(math.sin(aa-prev_angle[k]),math.cos(aa-prev_angle[k]))
            prev_angle[k]=aa
            step=max(.55,min(1.3,(d.length/(len(chain)-1))/8))
            set_xy(o,q,f);set_scale(o,sc*step,f);anglekey(o,aa,f);show(o,chain_on,f)
        # Hanger: remains suspended; Discipline detaches, carries and uses it at the gate.
        hp=V(left+306*sc,y+320*sc);ha=0.;visible=wet;straight=False
        if lane==2:
            if 15.8<=t<17.5:
                hx=keyvals([(15.8,540),(16.,552),(16.2,620),(16.35,639),(16.5,680),(16.7,703),(17.,745),(17.2,750),(17.5,692)],t)
                hy=keyvals([(15.8,355),(16.,385),(16.2,300),(16.35,178),(16.5,132),(16.7,103),(17.,42),(17.2,8),(17.5,6)],t)
                hp=V(hx,hy);ha=keyvals([(15.8,0),(16.,-.6),(16.35,.8),(16.7,-.6),(17.,-1.6),(17.5,0.)],t)
            elif 17.5<=t<19.8:
                hp=V(left+475*sc,y+10.*sc)
            elif t>=19.8:
                hand=max(('near','far'),key=lambda z:p[z+'_arm'][2].x)
                hp=p[hand+'_arm'][2];visible=t<OPEN[lane]+.2
                if t<20.25:hp=V(left+475*sc,y+10*sc).lerp(hp,sm((t-19.8)/.45))
                straight=t>=21.65
                if 25.0<=t<28.75:
                    hp=p['near_arm'][2]
                    ha=math.radians(lock_motion(t,3))
                    visible=True
                elif straight:ha=rad(66.) if t<24.9 else rad(-63.)
                else:ha=-.6
        set_xy(hanger,hp,f);set_scale(hanger,sc,f);anglekey(hanger,ha,f)
        for o in hanger.children:show(o,visible and not isblack and (o.name.startswith('pick_wire')==straight),f)
        trans=(lane==0 and t>=18.4) or (lane==1 and t>=24.7)
        for o in rig.art:
            # Madness loses one arm in the source; retained arm and detached prop remain separate.
            gone=lane==0 and t>=18.45 and '_far_' in o.name and ('upper' in o.name or 'fore' in o.name)
            show(o,not gone,f)
        for o in accents:show(o,trans,f)
        tool_visible=lane==0 and t>=18.45 and t<OPEN[lane]+.25
        tw=p['near_arm'][2];set_xy(tool,tw,f);set_scale(tool,sc,f);anglekey(tool,-.75 if t>=DOOR_START[lane] else .55,f)
        for o in tool_parts:show(o,tool_visible,f)
        for k,group in enumerate(labels):
            vis=(k==0 and not trans and t<OPEN[lane]) or (k==1 and trans and t<OPEN[lane]) or (k==2 and t>=OPEN[lane])
            for o in group:show(o,vis,f)
        for a,b,objs in dialog:
            for o in objs:show(o,a<=t<b and not isblack,f)
        show(blackout,isblack,f)
        for o in transition:show(o,isblack or (lane<2 and CUTS[lane]-.34<=t<CUTS[lane]+.15),f)
    for k,o in rig.ctl.items():
        if o.animation_data and o.animation_data.action:o.animation_data.action.name='ACT_'+NAMES[lane]+'_'+k+'_PRISON'
    return water
def ribbon(name,count,width,color,z):
    v=[(0,0)]*(count*2);faces=[(2*j,2*j+1,2*j+3,2*j+2) for j in range(count-1)]
    o=mesh(name,v,faces,color,z);o['native_effect']='continuous authored ribbon';return o
def update_ribbon(o,points,width):
    p=np.asarray(points,np.float32);d=np.gradient(p,axis=0)
    norm=np.maximum(np.linalg.norm(d,axis=1),1e-4)
    q=np.stack([-d[:,1],d[:,0]],1)/norm[:,None]*(width/2)
    v=np.zeros((len(p)*2,3),np.float32);v[::2,:2]=p+q;v[1::2,:2]=p-q
    o.data.vertices.foreach_set('co',v.reshape(-1));o.data.update()
def install_effects(lane,s,world,water,rig):
    # Vertex colors are analytic shading, not sampled reference pixels.
    # Same persistent meshes and topology in all frames.
    surf=ribbon('WATER_surface_highlight',101,1.7,'#BCD4DF',15)
    under=ribbon('WATER_surface_shadow',101,4.5,'#527D9C',14.9)
    streams=[(ribbon('PIPE_water_outer',41,11,'#24394D',2.4),11),(ribbon('PIPE_water_body',41,6.2,'#72AFD6',2.45),6.2),(ribbon('PIPE_water_highlight',41,2.5,'#DCEAF4',2.5),2.5)]
    waves=[ribbon('WATER_internal_wave_'+str(j),71,1,'#436C88' if j%2 else '#36566F',13.9) for j in range(6)]
    bubbles=[]
    for j in range(34):
        o=ring('water_bubble_'+str(j),2.5+(j%3)*.6,2.5+(j%3)*.6,.75,'#A5C1CF',14.3,n=16);bubbles.append(o)
    dust=[];sparks=[]
    if lane==2:
        for j in range(18):
            dust.append(ellipse('EXIT_light_dust_%02d'%j,0,0,1.1+(j%3)*.23,1.1+(j%3)*.23,'#F7DF98',4.6,n=16))
        for j in range(7):
            sparks.append(line('EXIT_lock_spark_%02d'%j,(0,4),(0,20+3*(j%3)),1.3,'#F9DE9B',8.5))
    cache=[]
    for o in bpy.data.objects:
        if o.type!='MESH' or not o.get('wettable'):continue
        attr=o.data.color_attributes.active_color
        if not attr:continue
        v=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',v);v=v.reshape(-1,3)
        c=np.empty(len(attr.data)*4,np.float32);attr.data.foreach_get('color',c);c=c.reshape(-1,4)
        cache.append((o,v,c))
    def update(scene,*args):
        n=scene.frame_current-1;t=n/FPS;level=float(water['level']);wet=water['active']>.5;black=water['black_title']>.5;op=float(water['door_open'])
        wx=world.location.x;wy=world.location.y;sc=world.scale.x
        cx=wx+DX*sc;cy=wy+(FLOOR+155)*sc
        gray=sm((t-10.65)/1.5) if lane==3 else 0.
        trans=lane==0 and t>=18.4 or lane==1 and t>=24.7
        for o,local,base in cache:
            m=np.asarray(o.matrix_world,np.float32);p=local@m[:3,:3].T+m[:3,3]
            colors=base.copy()
            if o.get('character_art'):
                c=col(COLORS[lane]);far=o.get('far_limb')
                if trans:
                    v=c*(.82 if far else 1.) if o.get('outline') else np.array([.015,.019,.025,1.],np.float32)
                else:
                    v=np.array([.035,.045,.064,1.],np.float32) if o.get('outline') else np.array([*(c[:3]*(.62 if far else 1.)),1.],np.float32)
                if lane==3:v[:3]=v[:3]*(1-gray)+np.array([.57,.55,.47],np.float32)*(gray*(.66 if far else 1))
                colors[:,:]=v
            elif o.name.startswith('MASONRY'):
                # Native analytic lamp and narrow ceiling light on brick geometry.
                lampx=wx+547*sc;lampy=wy+309*sc
                rr=((p[:,0]-lampx)/(105*sc))**2+((p[:,1]-lampy)/(130*sc))**2
                glow=np.exp(-rr)*.16
                colors[:,:3]+=glow[:,None]*np.array([1.,.70,.42])
                ly=np.clip((wy+354*sc-p[:,1])/(330*sc),0,1)
                beamx=wx+sc*(460+105*ly)
                beam=np.maximum(0.,1-np.abs(p[:,0]-beamx)/(sc*(25+62*ly)))*(.055*(1-.6*ly))
                colors[:,:3]+=beam[:,None]*np.array([.78,.85,1.])
                if lane==2 and t>=25.:colors[:,:3]*=.70
                if op>.001:
                    warm=np.exp(-(((p[:,0]-cx)/(280*sc))**2+((p[:,1]-cy)/(235*sc))**2))*op*.43
                    if lane==2:
                        # Hard-edged widening left light cone; right of the opening has only soft bounce.
                        dx=np.maximum(0.,cx-p[:,0]);mid=wy+(FLOOR+162.5)*sc
                        half=162.5*sc+dx*.17
                        edge=np.clip((half-np.abs(p[:,1]-mid))/(4.*sc),0,1)
                        cone=np.exp(-dx/(205.*sc))*edge*(p[:,0]<=cx)*op*.60
                        bounce=np.exp(-(((p[:,0]-cx)/(155*sc))**2+((p[:,1]-mid)/(165*sc))**2))*op*.12
                        warm=cone+bounce
                    colors[:,:3]+=warm[:,None]*np.array([1.,.77,.32])
                if gray:
                    v=colors[:,:3].mean(1);colors[:,:3]=colors[:,:3]*(1-gray*.8)+v[:,None]*(gray*.8);colors[:,:3]*=1-gray*.37
            if wet:
                # Smooth native vertex tint reproduces the look of transparent flooded masonry.
                sub=np.clip((level-p[:,1]+2.)/4.,0,1)
                sub*=((p[:,0]>=wx)&(p[:,0]<=wx+1135*sc)).astype(np.float32)
                depth=np.clip((level-p[:,1])/240,0,1)
                amount=sub*(.45+.16*depth)
                target=np.stack([.075+.015*(1-depth),.18+.08*(1-depth),.25+.10*(1-depth)],1)
                if gray:target=target*(1-gray*.85)+target.mean(1)[:,None]*(gray*.85)
                colors[:,:3]=colors[:,:3]*(1-amount[:,None])+target*amount[:,None]
            colors=np.clip(colors,0,1)
            o.data.color_attributes.active_color.data.foreach_set('color',colors.astype(np.float32).reshape(-1));o.data.update()
        # Fluid surface, falling stream and soft waves are geometric ribbons.
        left=max(-30,wx);right=min(W+25,wx+1119*sc)
        enabled=wet and right>left+20 and not black
        surf.hide_render=under.hide_render=not enabled
        xx=np.linspace(left,right,101);wave=2.1*np.sin(xx*.055+t*3.2)+1.1*np.sin(xx*.128-t*4.5)+.45*np.sin(xx*.27+t*6)
        pp=np.stack([xx,level+wave],1)
        update_ribbon(surf,pp,1.7);update_ribbon(under,pp-np.array([0,1.5]),3.4)
        for j,o in enumerate(waves):
            y=level-25-j*36;xx2=np.linspace(left,right,71)
            o.hide_render=not enabled or y<0
            update_ribbon(o,np.stack([xx2,y+1.5*np.sin(xx2*.035+j+t*2.3)+.7*np.sin(xx2*.099-t*2)],1),.85)
        pipex=wx+678*sc;pipey=wy+334*sc
        stream_on=enabled and pipey>level+3 and -100<pipex<W+100
        yy=np.linspace(pipey,level+1,41);u=np.linspace(0,1,41);xs=pipex+sc*(5*np.sin(u*1.6)+9*u+1.1*np.sin(u*17+t*11)*u)
        for o,width in streams:
            o.hide_render=not stream_on
            update_ribbon(o,np.stack([xs+(1.4 if width<3 else 0),yy],1),width*sc)
        for j,o in enumerate(bubbles):
            age=(t*(.28+.017*(j%5))+j*.173)%1
            by=level-(1-age)*(45+(j*29)%180)
            bx=left+((j*149.7+t*(2+j%4))%max(20,right-left))
            o.location.x=bx+2.5*math.sin(t*2+j);o.location.y=by
            o.scale=(.5+.5*age,.5+.5*age,1);o.hide_render=not enabled or by<2 or j%4==0 and gray>.6
        for j,o in enumerate(dust):
            u=(j*.381966+t*.018)%1.;v=(j*.618034+t*.025)%1.
            dx=(35+385*u)*sc;half=(155+dx*.13/sc)*sc
            o.location.x=cx-dx+3*math.sin(t*.7+j);o.location.y=cy+(2*v-1)*half
            pulse=.65+.35*math.sin(j+t*2.1);o.scale=(pulse,pulse,1)
            o.hide_render=op<.55 or not 10<o.location.y<H-10
        for j,o in enumerate(sparks):
            age=t-28.15;u=clamp(age/.13)
            o.location.x=cx+4*sc;o.location.y=wy+(FLOOR+128)*sc
            o.rotation_euler.z=j*math.tau/7+.15;size=(.5+u*.8)*sc;o.scale=(size,size,1)
            o.hide_render=not 0<=age<.13
        # Workbench only renders geometry, no video or image source is present.
    bpy.app.handlers.frame_change_post.append(update)
    return update
def header(out):
    s=configure(W,248)
    gradient_rect('header_bg',0,0,W,248,'#090B16','#05060E')
    outline_text('header_1','WHO ESCAPES',540,127,62,'#F4F4F6',24,True,940)
    outline_text('header_2','PRISON?',540,40,77,'#FFA619',24,True,810)
    s.render.filepath=str(out/'header.png');bpy.ops.render.render(write_still=True)
    s=configure(W,248);gradient_rect('header_bg',0,0,W,248,'#090B16','#05060E')
    outline_text('header_cta','WHICH ONE ARE YOU?',540,88,56,'#F5F5F6',24,True,980)
    s.render.filepath=str(out/'header_end.png');bpy.ops.render.render(write_still=True)
    s=configure(W,160);box('footer_bg',0,0,W,160,'#030407')
    s.render.filepath=str(out/'footer.png');bpy.ops.render.render(write_still=True)
def main():
    global FLOOR
    a=argparse.ArgumentParser();a.add_argument('--lane',type=int,default=0);a.add_argument('--first',type=int,default=0);a.add_argument('--last',type=int,default=2099);a.add_argument('--out',required=True);a.add_argument('--header',action='store_true');a.add_argument('--preview-only',action='store_true');a.add_argument('--render-saved',action='store_true')
    args=a.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(args.out).resolve();out.mkdir(parents=True,exist_ok=True)
    if args.header:header(out);return
    lane=args.lane
    if lane==2:FLOOR=DISC_RISE*DISC_STEPS
    if args.render_saved:
        path=out/('lane_%d.blend'%lane);bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
        world=bpy.data.objects['CTL_STAGE_CAMERA_PAN_ZOOM'];water=bpy.data.objects['CTL_WATER_LEVEL']
        update=install_effects(lane,s,world,water,None)
        # Identical evaluation path to the verified still-frame previews.
        # render(animation=True) in this Workbench runtime retained stale procedural
        # mesh/visibility state even though independent risk renders were correct.
        bpy.app.handlers.frame_change_post.remove(update)
        frames=out/'frames';frames.mkdir(exist_ok=True)
        s.frame_start=args.first+1;s.frame_end=args.last+1
        for n in range(args.first,args.last+1):
            s.frame_set(n+1)
            bpy.context.view_layer.update()
            update(s)
            bpy.context.view_layer.update()
            s.render.filepath=str(frames/('frame_%04d.png'%(n+1)))
            bpy.ops.render.render(write_still=True)
            if n%60==0 or n==args.last:print('EXPLICIT_EFFECTS_FRAME',n,flush=True)
        return
    s,world,stool,portal,light,wedge,gate,hanger,chain=stage(lane)
    rig,tool,parts,accents=make_rig(lane)
    water=animation(lane,s,world,stool,portal,light,wedge,gate,hanger,chain,rig,tool,parts,accents)
    box('LANE_SEPARATOR',0,0,W,2,'#3D414B',25)
    assert not any(i.source in ('FILE','MOVIE','SEQUENCE') for i in bpy.data.images)
    assert all(all(abs(v.co.z)<1e-6 for v in o.data.vertices) for o in bpy.data.objects if o.type=='MESH')
    s['scope']='WHO ESCAPES PRISON / native independent planar lane';s['reference_method']='semantic joint/camera/water observations at 10 Hz; original raster never rendered or imported'
    s['effects_source']='kay_prison/production.py install_effects (procedural native tint/ribbons)'
    s.frame_set(args.first+1);bpy.context.view_layer.update()
    blend=out/('lane_%d.blend'%lane);bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
    update=install_effects(lane,s,world,water,rig);update(s)
    risks=sorted({args.first,args.last,*[n for n in (0,120,240,420,600,840,1080,1320,1500,1740,1860,1980,2099) if args.first<=n<=args.last]})
    review=out/'review';review.mkdir(exist_ok=True)
    for n in risks:
        s.frame_set(n+1);bpy.context.view_layer.update();update(s)
        s.render.filepath=str(review/('%04d.png'%n));bpy.ops.render.render(write_still=True)
    rec={'lane':lane,'first':args.first,'last':args.last,'fps':FPS,'resolution':[W,H],'frames':args.last-args.first+1,
      'blend_sha256':hashlib.sha256(blend.read_bytes()).hexdigest(),'no_reference_images':True,'native_planar':True,
      'native_meshes':sum(o.type=='MESH' for o in bpy.data.objects),'actions':sum(bool(o.animation_data and o.animation_data.action) for o in bpy.data.objects)}
    (out/'receipt.json').write_text(json.dumps(rec,indent=2))
    if args.preview_only:return
    frames=out/'frames';frames.mkdir(exist_ok=True)
    s.frame_start=args.first+1;s.frame_end=args.last+1;s.render.filepath=str(frames/'frame_')
    bpy.ops.render.render(animation=True)
if __name__=='__main__':main()
