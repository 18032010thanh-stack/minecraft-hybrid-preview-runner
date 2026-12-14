"""Native Kay motion capability probe, NOT an episode or a recovered EP01 rig.
Only EP01 6df3c353 and Kay V5 6d008807 were consulted.
Measured/approximate EP01 proportions seed a new planar controller.
All pixels in this probe are rendered by Blender; no source frame or image textures.
The gait profiles below are hypotheses, not fitted/approved motion data.
"""
import bpy, math, json, argparse, sys, hashlib
from pathlib import Path
from mathutils import Vector

W,H,FPS=1080,1920,60
HEIGHTS=(379,377,375,378)
COLORS=('#FFFFFF','#DA1452','#3F7FE9','#F6C93A')
NAMES=('MADNESS','OBSESSION','DISCIPLINE','MOTIVATION')
# Hypotheses for first run; fit to recovered continuous frame sequences before production.
PROFILES=((.64,100,18,17),(.56,100,23,25),(.82,90,15,12),(.93,82,12,7))
S=.90
L=(79.,48.,48.,44.,43.)
def rgb(s):
    return tuple(int(s.lstrip('#')[i:i+2],16)/255 for i in (0,2,4))+(1,)
def shade(s,f):
    c=rgb(s);return tuple(x*f for x in c[:3])+(1,)
BLACK=rgb('#08090C')
def poly(name,verts,faces,color,z):
    me=bpy.data.meshes.new(name);me.from_pydata([(x,y,0) for x,y in verts],[],faces);me.update()
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);ob.color=color;ob.location.z=z
    return ob
def rect(name,x,y,w,h,color,z):
    return poly(name,[(x,y),(x+w,y),(x+w,y+h),(x,y+h)],[(0,1,2,3)],rgb(color),z)
def disk(name,r,color,z):
    v=[(r*math.cos(i*math.tau/64),r*math.sin(i*math.tau/64)) for i in range(64)]
    return poly(name,v,[tuple(range(64))],color,z)
def capsule(name,length,width,color,z):
    r=width/2;v=[]
    for k in range(25):
        a=-math.pi/2+math.pi*k/24;v.append((length+r*math.cos(a),r*math.sin(a)))
    for k in range(25):
        a=math.pi/2+math.pi*k/24;v.append((r*math.cos(a),r*math.sin(a)))
    return poly(name,v,[tuple(range(len(v)))],color,z)
def text(name,s,x,y,height,color,z):
    cu=bpy.data.curves.new(name,'FONT');cu.body=s
    font=Path('/usr/share/fonts/truetype/lato/Lato-Black.ttf')
    if font.exists():cu.font=bpy.data.fonts.load(str(font),check_existing=True)
    ob=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(ob);ob.color=rgb(color);ob.location=(x,y,z)
    bpy.context.view_layer.update();k=height/max(ob.dimensions.y,.01);ob.scale=(k,k,k)
    return ob
def v(x,y):return Vector((float(x),float(y)))
def polar(angle,length):return v(math.sin(angle)*length,math.cos(angle)*length)
def ik(root,target,a,b,bend):
    delta=target-root;d=delta.length
    if not (abs(a-b)+.001<d<a+b-.001):
        raise ValueError('Unreachable planted target '+str((d,a,b)))
    u=delta/d;x=(a*a-b*b+d*d)/(2*d);h=math.sqrt(max(0,a*a-x*x))
    return root+u*x+v(-u.y,u.x)*h*bend
class Segment:
    def __init__(self,name,length,color,z):
        self.length=length
        self.objs=[capsule(name+'_outline',length*S,13.1*S,BLACK,z),capsule(name+'_fill',length*S,8.5*S,color,z+.08)]
    def set(self,a,b,origin):
        d=b-a
        assert abs(d.length-self.length)<.001,(self.length,d.length)
        for ob in self.objs:
            ob.location.x=origin.x+a.x*S;ob.location.y=origin.y+a.y*S
            ob.rotation_euler.z=math.atan2(d.y,d.x)
class Figure:
    def __init__(self,name,color):
        near=rgb(color);far=shade(color,.66)
        self.segs={}
        for key,length,c,z in [('far_thigh',48,far,4),('far_shin',48,far,4),('far_foot',8,far,4),('far_upper',44,far,5),('far_fore',43,far,5),('torso',79,near,6),('near_thigh',48,near,7),('near_shin',48,near,7),('near_foot',8,near,7),('near_upper',44,near,8),('near_fore',43,near,8)]:
            self.segs[key]=Segment(name+'_'+key,length,c,z)
        self.head=[disk(name+'_head_outline',22.3*S,BLACK,9),disk(name+'_head_fill',20*S,near,9.08)]
    def pose(self,p,origin):
        self.segs['torso'].set(p['hip'],p['shoulder'],origin)
        for side in ('near','far'):
            h,k,a,toe=p[side+'_leg'];s,e,w=p[side+'_arm']
            for key,j,q in [('thigh',h,k),('shin',k,a),('foot',a,toe),('upper',s,e),('fore',e,w)]:
                self.segs[side+'_'+key].set(j,q,origin)
        for o in self.head:o.location.x=origin.x+p['head'].x*S;o.location.y=origin.y+p['head'].y*S

def gait(t,profile,phaseoffset=0.):
    period,stride,lift,lean=profile
    cycle=t/period+phaseoffset
    # Pelvis root in WORLD units; camera never creates apparent foot motion.
    x=cycle*stride
    hip=v(x,82+1.0*math.cos(math.tau*2*cycle))
    shoulder=hip+polar(math.radians(lean),L[0])
    head=shoulder+polar(math.radians(lean*.15),26)
    p={'hip':hip,'shoulder':shoulder,'head':head};contacts={}
    stance=.62
    for side,offset,bend in [('near',0.,1),('far',.5,1)]:
        a=cycle+offset;k=math.floor(a);f=a-k
        anchor=(k-offset+stance/2)*stride
        if f<stance: ankle=v(anchor,6.0);planted=True
        else:
            u=(f-stance)/(1-stance)
            step=u*u*(3-2*u)
            ankle=v(anchor+stride*step,6+lift*math.sin(math.pi*u)**2);planted=False
        knee=ik(hip,ankle,48,48,bend)
        toe=ankle+v(8,0)
        p[side+'_leg']=(hip,knee,ankle,toe)
        # Counter-swing shoulder, fixed segment lengths, distinct profile.
        theta=math.pi+math.radians(32+lean*.4)*math.cos(math.tau*a)
        elbow=shoulder+polar(theta,44)
        wrist=elbow+polar(theta-math.radians(56+10*math.cos(math.tau*a)),43)
        p[side+'_arm']=(shoulder,elbow,wrist)
        contacts[side]={'planted':planted,'anchor':int(k),'ankle':[float(ankle.x),float(ankle.y)]}
    return p,contacts

def configure():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH'
    s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100
    s.render.fps=FPS;s.render.fps_base=1
    sh=s.display.shading;sh.light='FLAT';sh.color_type='OBJECT';sh.show_shadows=False
    sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=False;sh.background_type='WORLD'
    s.display.render_aa='8';s.world.color=(0,0,0)
    s.view_settings.view_transform='Raw';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=15
    cam=bpy.data.cameras.new('Kay_Probe_Ortho');o=bpy.data.objects.new(cam.name,cam);s.collection.objects.link(o)
    cam.type='ORTHO';cam.ortho_scale=H;cam.clip_end=1000;o.location=(W/2,H/2,500);s.camera=o
    rect('Canvas',0,0,W,H,'#090A0D',0)
    # Neutral calibration fixture, deliberately not a production background or episode.
    text('Probe','KAY / EP01 MOTION FOUNDATION PROBE',28,1830,33,'#FF9147',2)
    text('Probe_sub','NATIVE 2.5D / UNAPPROVED GAIT CANDIDATES',30,1780,20,'#D4D4D4',2)
    figures=[];top=H-205
    for i,(name,color,h) in enumerate(zip(NAMES,COLORS,HEIGHTS)):
        bottom=top-h
        old=(421,419,416,420)[i];width=round(W*h/old);x=(W-width)//2
        rect('lane_'+name,x,bottom,width,h,'#1B1F2A',.1)
        for j in range(3):
            xx=x+30+j*(width-60)/3
            rect('panel',xx,bottom+32,(width-60)/3-9,h-88,'#202530',.2)
            rect('beam',xx-4,bottom+30,7,h-72,'#0D1015',.3)
        rect('floor_'+name,x,bottom+20,width,12,'#151A23',.4)
        rect('floor_edge_'+name,x,bottom+31,width,2,'#414B57',.5)
        rect('label_bg',x,top-44,360,44,'#090A0D',1)
        text('label_'+name,name,x+24,top-32,27,color,2)
        figures.append((Figure(name,color),v(x+210,bottom+33)))
        top=bottom-2
    text('Probe_footer','FIXED LIMB LENGTHS / WORLD-SPACE FOOT LOCK',28,95,20,'#AAB0BC',2)
    return s,figures

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);ap.add_argument('--mode',choices=['stills','clip'],required=True)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);root=Path(a.out).resolve();root.mkdir(parents=True,exist_ok=True)
    s,figures=configure();frames=[0,12,24,36,48,59,89,119] if a.mode=='stills' else list(range(120))
    previous={};max_slip=0.;records=[]
    for n in frames:
        row=[]
        for i,(f,origin) in enumerate(figures):
            p,c=gait(n/FPS,PROFILES[i],i*.13)
            f.pose(p,origin)
            for side,contact in c.items():
                key=(i,side);old=previous.get(key)
                if old and old['planted'] and contact['planted'] and old['anchor']==contact['anchor']:
                    max_slip=max(max_slip,(Vector(old['ankle'])-Vector(contact['ankle'])).length)
                previous[key]=contact
            row.append(c)
        s.frame_set(n+1);s.render.filepath=str(root/f'{n:06d}.png')
        # Only reuse risk frames verified in the same fresh workflow job.
        if a.mode!='clip' or not (root/'gate_receipt.json').exists() or not Path(s.render.filepath).exists():
            bpy.ops.render.render(write_still=True)
        else:
            gate=json.loads((root/'gate_receipt.json').read_text())
            expected={r['frame']:r['sha256'] for r in gate['records']}
            assert n in expected and hashlib.sha256(Path(s.render.filepath).read_bytes()).hexdigest()==expected[n]
        records.append({'frame':n,'contacts':row,'sha256':hashlib.sha256(Path(s.render.filepath).read_bytes()).hexdigest()})
        print('PROBE_FRAME',n,flush=True)
    assert max_slip<1e-5
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'native_probe.blend'),compress=True)
    (root/'receipt.json').write_text(json.dumps({'scope':'native motion proof; NOT artwork or EP01 motion approval','blender':bpy.app.version_string,'fps':FPS,'frames':frames,'max_same_stance_slip':max_slip,'profiles':PROFILES,'all_segment_lengths_asserted':True,'no_source_textures':not any(im.source in ('FILE','MOVIE','SEQUENCE') for im in bpy.data.images),'records':records},indent=2))
if __name__=='__main__':main()
