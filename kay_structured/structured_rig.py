"""T02: persistent, editable planar FK hierarchy driven by authored timing + foot IK.
EP01 V5 visual study only. No source pixels/images imported into Blender.
These are motion candidates, not measured joint tracks or approved production assets.
"""
import bpy, math, sys, json, argparse, hashlib
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'kay_foundation'))
from native_motion_probe import rgb, shade, poly, rect, disk, capsule, text, BLACK

W,H,FPS,N=1080,1920,60,120
NAMES=('MADNESS','OBSESSION','DISCIPLINE','MOTIVATION')
COLORS=('#FFFFFF','#DA1452','#3F7FE9','#F6C93A')
HEIGHTS=(379,377,375,378)
# Independent, hand-authored candidate time curves informed by V5 frames 0-119.
# frame, cycle phase, torso lean degrees, hip height, arm effort (0..1).
PROFILES=(
 dict(scale=.90,stride=112,stance=.60,lift=26,x=460,
      keys=[(0,.06,-4,85,.05),(18,.06,-4,85,.05),(24,.12,5,83,.18),(36,.51,22,80,.8),(60,1.35,28,79,1),(80,2.02,43,68,.85),(97,2.61,49,65,.9),(119,3.36,27,78,1)]),
 dict(scale=.71,stride=122,stance=.47,lift=35,x=430,
      keys=[(0,.20,39,76,1),(24,1.02,35,79,1),(54,2.09,33,81,1),(82,3.09,41,76,1),(119,4.37,37,79,1)]),
 dict(scale=.90,stride=116,stance=.60,lift=28,x=445,
      keys=[(0,.07,-4,86,.05),(14,.07,-3,86,.05),(28,.22,4,84,.2),(45,.48,12,82,.48),(60,.95,18,80,.85),(85,1.87,17,81,1),(119,3.03,19,80,1)]),
 dict(scale=.90,stride=106,stance=.60,lift=24,x=505,
      keys=[(0,.07,-2,86,.05),(20,.07,0,86,.05),(31,.12,3,84,.15),(48,.36,9,82,.43),(66,.78,14,81,.72),(89,1.45,15,80,.9),(119,2.38,15,81,1)]),
)
L={'torso':79.,'thigh':48.,'shin':48.,'foot':8.,'upper':44.,'fore':43.}
def V(x,y):return Vector((float(x),float(y)))
def ray(a,l):return V(math.cos(a)*l,math.sin(a)*l)
def rad(d):return math.radians(d)
def direction(a,b):return math.atan2(b.y-a.y,b.x-a.x)
def smooth(x):x=max(0.,min(1.,x));return x*x*(3-2*x)
def blend(a,b,t):return a+(b-a)*t
def interp(keys,n,col):
    # Shape-preserving cubic: keeps speed continuous and does not overshoot phase/pose knots.
    x=[k[0] for k in keys];y=[k[col] for k in keys]
    ds=[(y[i+1]-y[i])/(x[i+1]-x[i]) for i in range(len(x)-1)]
    m=[ds[0]]+[(2*ds[i-1]*ds[i]/(ds[i-1]+ds[i])) if ds[i-1]*ds[i]>0 else 0. for i in range(1,len(ds))]+[ds[-1]]
    i=next((i for i in range(len(ds)) if n<=x[i+1]),len(ds)-1);h=x[i+1]-x[i];t=max(0.,min(1.,(n-x[i])/h))
    return (2*t**3-3*t*t+1)*y[i]+(t**3-2*t*t+t)*h*m[i]+(-2*t**3+3*t*t)*y[i+1]+(t**3-t*t)*h*m[i+1]
def ik(hip,ankle,a,b):
    delta=ankle-hip;d=delta.length
    if not abs(a-b)+.001<d<a+b-.001:raise ValueError(('unreachable target',d))
    u=delta/d;x=(a*a-b*b+d*d)/(2*d);h=math.sqrt(max(0.,a*a-x*x))
    return hip+u*x+V(-u.y,u.x)*h
def pose(i,n):
    p=PROFILES[i];phase,lean,height,effort=[interp(p['keys'],n,c) for c in range(1,5)]
    # phase is integrated path progression; planted feet use constant world anchors.
    stride=p['stride'];st=p['stance'];rootx=(phase-p['keys'][0][1])*stride
    hip=V(rootx,height+1.8*effort*math.sin(4*math.pi*phase))
    shoulder=hip+ray(rad(90-lean),79.)
    head=shoulder+ray(rad(90-lean*.24),26.)
    out={'hip':hip,'shoulder':shoulder,'head':head};contacts={}
    for side,off in [('near',0.),('far',.5)]:
        a=phase+off;k=math.floor(a);f=a-k;anchor=(k-off+st/2-p['keys'][0][1])*stride
        if f<st:
            ankle=V(anchor,6.);planted=True;footang=0.
        else:
            u=(f-st)/(1-st);ankle=V(anchor+stride*smooth(u),6+p['lift']*math.sin(math.pi*u)**2)
            planted=False;footang=rad(-24*math.sin(2*math.pi*u))
        knee=ik(hip,ankle,48.,48.);toe=ankle+ray(footang,8.)
        out[side+'_leg']=(hip,knee,ankle,toe)
        # Arms counterbalance legs. Separate standing/active pose, distinct effort curves.
        leg=max(-1.,min(1.,(ankle.x-hip.x)/(stride*.34)))
        ua=blend(-100 if side=='near' else -90,-90-58*leg,effort)
        fa=ua+blend(38.,82.+18*leg,effort)
        # Motivation's short anticipatory gesture before starting.
        if i==3 and side=='near':
            g=smooth((n-7)/6)*smooth((29-n)/9)
            ua=blend(ua,-137,g);fa=blend(fa,-260,g)
        elbow=shoulder+ray(rad(ua),44.);wrist=elbow+ray(rad(fa),43.)
        out[side+'_arm']=(shoulder,elbow,wrist)
        contacts[side]={'planted':planted,'anchor':k,'target':[ankle.x,ankle.y]}
    return out,contacts,{'phase':phase,'lean':lean,'effort':effort,'root_x':rootx}

def empty(name,parent=None,loc=(0.,0.,0.)):
    ob=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(ob);ob.empty_display_type='PLAIN_AXES';ob.empty_display_size=8.
    ob.parent=parent;ob.location=loc;ob.rotation_mode='XYZ';ob['semantic_controller']=True;ob['planar_only']=True
    return ob
def attach(ob,par,z):
    ob.parent=par;ob.location=(0.,0.,z);ob['structured_2d_art']=True
    assert all(abs(v.co.z)<1e-7 for v in ob.data.vertices)
    return ob
def unwrap(a,old):
    return a if old is None else old+math.atan2(math.sin(a-old),math.cos(a-old))
class Rig2D:
    def __init__(self,name,color,p,origin):
        self.name=name;self.scale=p['scale'];self.origin=origin;self.ctl={};self.last={};self.art=[]
        s=self.scale;near=rgb(color);far=shade(color,.66)
        self.root=self.new('root',None)
        self.torso=self.new('torso',self.root)
        self.stroke('torso',self.torso,79.,near,6)
        self.shoulder=self.new('shoulder',self.torso,(79*s,0,0))
        self.head=self.new('head',self.shoulder)
        self.art.extend([attach(disk(name+'_head_outline',22.3*s,BLACK,0),self.head,9),attach(disk(name+'_head_fill',20*s,near,0),self.head,9.08)])
        for side,c,z in [('far',far,4.),('near',near,7.)]:
            thigh=self.new(side+'_thigh',self.root)
            knee=self.new(side+'_knee',thigh,(48*s,0,0))
            ankle=self.new(side+'_ankle',knee,(48*s,0,0))
            toe=self.new(side+'_toe',ankle,(8*s,0,0))
            upper=self.new(side+'_upper',self.shoulder)
            elbow=self.new(side+'_elbow',upper,(44*s,0,0))
            wrist=self.new(side+'_wrist',elbow,(43*s,0,0))
            self.stroke(side+'_thigh',thigh,48,c,z)
            self.stroke(side+'_shin',knee,48,c,z)
            self.stroke(side+'_foot',ankle,8,c,z)
            self.stroke(side+'_upper',upper,44,c,z+1)
            self.stroke(side+'_fore',elbow,43,c,z+1)
        self.root['character']=name;self.root['scale_px_per_unit']=s
    def new(self,k,parent,loc=(0.,0.,0.)):
        ob=empty('CTL_'+self.name+'_'+k,parent,loc);self.ctl[k]=ob;return ob
    def stroke(self,name,ctl,length,color,z):
        s=self.scale
        self.art.extend([attach(capsule(self.name+'_'+name+'_outline',length*s,13.1*s,BLACK,0),ctl,z),
                         attach(capsule(self.name+'_'+name+'_fill',length*s,8.5*s,color,0),ctl,z+.08)])
    def angle(self,k,a,frame):
        a=unwrap(a,self.last.get(k));self.last[k]=a
        ob=self.ctl[k];ob.rotation_euler=(0.,0.,a);ob.keyframe_insert('rotation_euler',index=2,frame=frame,group='Planar joint rotation')
    def bake_pose(self,p,frame):
        s=self.scale;h=p['hip'];sh=p['shoulder'];ta=direction(h,sh)
        self.root.location=(self.origin.x+h.x*s,self.origin.y+h.y*s,0)
        self.root.keyframe_insert('location',index=0,frame=frame,group='World root XY')
        self.root.keyframe_insert('location',index=1,frame=frame,group='World root XY')
        self.angle('torso',ta,frame)
        d=(p['head']-sh)*s
        self.head.location=(math.cos(ta)*d.x+math.sin(ta)*d.y,-math.sin(ta)*d.x+math.cos(ta)*d.y,0.)
        self.head.keyframe_insert('location',index=0,frame=frame,group='Head local XY')
        self.head.keyframe_insert('location',index=1,frame=frame,group='Head local XY')
        for side in ('near','far'):
            h,k,a,t=p[side+'_leg'];s0=direction(h,k);s1=direction(k,a);s2=direction(a,t)
            self.angle(side+'_thigh',s0,frame);self.angle(side+'_knee',s1-s0,frame);self.angle(side+'_ankle',s2-s1,frame)
            h,e,w=p[side+'_arm'];s0=direction(h,e);s1=direction(e,w)
            self.angle(side+'_upper',s0-ta,frame);self.angle(side+'_elbow',s1-s0,frame)
    def name_actions(self):
        for k,o in self.ctl.items():
            if o.animation_data and o.animation_data.action:o.animation_data.action.name='ACT_'+self.name+'_'+k+'_EP01_START_RUN_CANDIDATE'

def configure():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100
    s.render.fps=FPS;s.render.fps_base=1;s.frame_start=1;s.frame_end=N
    sh=s.display.shading;sh.light='FLAT';sh.color_type='OBJECT';sh.show_shadows=False;sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=False;sh.background_type='WORLD'
    s.display.render_aa='8';s.world.color=(0,0,0);s.view_settings.view_transform='Raw';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=15
    cam=bpy.data.cameras.new('Kay_Probe_Ortho');o=bpy.data.objects.new(cam.name,cam);s.collection.objects.link(o);cam.type='ORTHO';cam.ortho_scale=H;cam.clip_end=1000;o.location=(W/2,H/2,500);s.camera=o
    rect('Canvas',0,0,W,H,'#090A0D',0)
    text('Probe_title','KAY / STRUCTURED 2D MOTION',28,1830,42,'#FF9147',2)
    text('Probe_sub','EP01 START / RUN STUDY - UNAPPROVED',30,1780,24,'#D4D4D4',2)
    top=H-205;rigs=[]
    for i,(name,color,h,p) in enumerate(zip(NAMES,COLORS,HEIGHTS,PROFILES)):
        bottom=top-h;width=round(W*h/(421,419,416,420)[i]);x=(W-width)//2
        rect('lane_'+name,x,bottom,width,h,'#1B1F2A',.1)
        for j in range(4):
            xx=x+15+j*(width-30)/4
            rect('wall_panel_'+name,xx,bottom+36,(width-30)/4-10,h-98,'#202530',.2)
            rect('wall_beam_'+name,xx-4,bottom+33,7,h-81,'#0D1015',.3)
        rect('floor_'+name,x,bottom+20,width,12,'#151A23',.4)
        rect('floor_edge_'+name,x,bottom+31,width,2,'#414B57',.5)
        rect('label_bg_'+name,x,top-44,360,44,'#090A0D',1)
        text('label_'+name,name,x+24,top-32,29,color,2)
        rigs.append(Rig2D(name,color,p,V(p['x'],bottom+33)))
        top=bottom-2
    text('Probe_footer','EDITABLE 2D PIVOTS / 4 INDEPENDENT ACTIONS',28,95,22,'#AAB0BC',2)
    s['scope']='native planar movement calibration, no production scene';s['source']='EP01 V5 visual timing observations only'
    return s,rigs

def world(name):return bpy.data.objects[name].matrix_world.translation
def xy(name):
    a=world(name);return V(a.x,a.y)
def audit_scene(s,records):
    previous={};max_slip=0.;max_length=0.;max_pose_error=0.;min_foot_y=1e9
    for n,row in enumerate(records):
        s.frame_set(n+1);bpy.context.view_layer.update()
        for i,name in enumerate(NAMES):
            pr=PROFILES[i];scale=pr['scale'];prefix='CTL_'+name+'_';coords=row[i]['points']
            for k,v in coords.items():
                q=xy(prefix+k);max_pose_error=max(max_pose_error,(q-V(*v)).length)
            for a,b,l in [('torso','shoulder',79.),*[(side+'_'+a,side+'_'+b,l) for side in ('near','far') for a,b,l in [('thigh','knee',48.),('knee','ankle',48.),('ankle','toe',8.),('upper','elbow',44.),('elbow','wrist',43.)]]]:
                max_length=max(max_length,abs((xy(prefix+a)-xy(prefix+b)).length-l*scale))
            for side,c in row[i]['contacts'].items():
                q=xy(prefix+side+'_ankle');k=(i,side)
                if k in previous:
                    old,o=previous[k]
                    if old['planted'] and c['planted'] and old['anchor']==c['anchor']:max_slip=max(max_slip,(o-q).length)
                previous[k]=(c,q)
    assert max_slip<.005 and max_length<.005 and max_pose_error<.005,(max_slip,max_length,max_pose_error)
    return dict(max_planted_ankle_drift_px=max_slip,max_segment_length_error_px=max_length,max_fk_pose_error_px=max_pose_error)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);root=Path(a.out).resolve();root.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    s,rigs=configure();records=[]
    for n in range(N):
        row=[]
        for i,r in enumerate(rigs):
            p,c,state=pose(i,n);r.bake_pose(p,n+1);scale=r.scale;origin=r.origin
            pt={'root':p['hip'],'torso':p['hip'],'shoulder':p['shoulder'],'head':p['head']}
            for side in ('near','far'):
                h,k,a,t=p[side+'_leg'];sh,e,w=p[side+'_arm']
                for k0,v in [('thigh',h),('knee',k),('ankle',a),('toe',t),('upper',sh),('elbow',e),('wrist',w)]:pt[side+'_'+k0]=v
            row.append(dict(contacts=c,state=state,points={k:[origin.x+v.x*scale,origin.y+v.y*scale] for k,v in pt.items()}))
        records.append(row)
    for r in rigs:r.name_actions()
    metrics=audit_scene(s,records)
    s.frame_set(1);bpy.context.view_layer.update()
    path=root/'KAY_STRUCTURED_2D_T02.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    # Reopen actual persisted file, without running authoring functions again.
    bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
    reopened=audit_scene(s,records)
    actions=[ob.animation_data.action.name for ob in bpy.data.objects if ob.get('semantic_controller') and ob.animation_data and ob.animation_data.action]
    assert len(actions)>=4*12,len(actions)
    assert not any(im.source in ('FILE','MOVIE','SEQUENCE') for im in bpy.data.images)
    for ob in bpy.data.objects:
        if ob.get('structured_2d_art'):assert all(abs(v.co.z)<1e-7 for v in ob.data.vertices)
    # Edit one shoulder pivot in memory: child wrist must follow, while upper/forearm length remains fixed.
    s.frame_set(42);bpy.context.view_layer.update()
    name='CTL_MADNESS_near_upper';ctl=bpy.data.objects[name];wrist='CTL_MADNESS_near_wrist';before=xy(wrist)
    ctl.rotation_euler.z+=.35;bpy.context.view_layer.update();edit_distance=(xy(wrist)-before).length
    assert edit_distance>5.,edit_distance
    s.frame_set(41);s.frame_set(42);bpy.context.view_layer.update();assert (xy(wrist)-before).length<.01
    # Render the verified saved animation, not freshly-built geometry.
    risk=[0,12,24,36,48,59,80,97,119]
    for n in risk+[i for i in range(N) if i not in risk]:
        s.frame_set(n+1);s.render.filepath=str(root/f'{n:06d}.png');bpy.ops.render.render(write_still=True)
        print('T02_FRAME',n,flush=True)
    receipt=dict(scope='T02 structured editable native 2D timing candidate; not production approval',blender=bpy.app.version_string,
        frames=N,fps=FPS,profiles=PROFILES,metrics=metrics,reopened_metrics=reopened,actions=actions,
        edit_wrist_displacement_px=edit_distance,semantic_art_objects=sum(bool(o.get('structured_2d_art')) for o in bpy.data.objects),
        semantic_controllers=sum(bool(o.get('semantic_controller')) for o in bpy.data.objects),no_reference_images=True,
        blend_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),records=records)
    (root/'receipt.json').write_text(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
