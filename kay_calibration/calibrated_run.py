"""T02c: calibrated native 2D visual proportions and direction.
Sparse semantic measurements from EP01 V5 only, not a source pixel renderer.
Keep T02 joint hierarchy, T02b foot paths and T05a machinery.
Use the approved authored Kay mascot pose 05 in the header.
"""
import bpy,math,sys,json,argparse,hashlib,importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for d in ('kay_direction','kay_structured','kay_foundation','kay_machine'):sys.path.insert(0,str(ROOT/d))
import run_pan_study as base
from structured_rig import Rig2D,V,ray,rad,interp,ik,attach,xy,blend,smooth
from native_motion_probe import rgb,shade,disk,capsule
W,H,FPS,N=1080,1920,60,120
# Manually inspected standing joints + sparse head centroid samples at 12-frame knots.
# The samples constrain camera and approximate pelvis height, not art geometry.
# frame, head X, head Y
HEADS=(
[(0,470.2,383.8),(12,473.6,383.2),(24,420.5,390.5),(36,430.5,413.5),(48,351.3,396),(60,348.5,407.5),(72,368.6,397.2),(84,386.4,437.8),(96,346,455.5),(108,313,442.7),(119,287.7,411)],
[(0,462.4,841.8),(12,543,844.5),(24,600.6,836.6),(36,637.8,831.2),(48,661.7,832),(60,676.6,840.2),(72,680.8,824.6),(84,683,807.5),(96,682,819.5),(108,676.7,826.6),(119,700,833.5)],
[(0,450.8,1140),(12,450.6,1141.3),(24,477,1144.5),(36,484.1,1140.7),(48,527,1152),(60,592.7,1161),(72,662.6,1155.2),(84,734.1,1153.1),(96,806.5,1150),(108,866.5,1146.5),(119,907.3,1142.4)],
[(0,538,1516.7),(12,505.5,1519),(24,514.2,1522.2),(36,527.5,1524.5),(48,479.5,1520),(60,467.6,1532.2),(72,471.9,1539.9),(84,485,1526.7),(96,504.3,1513),(108,527.2,1534.4),(119,547.6,1513.8)])
# torso, upper leg, lower leg, head center offset, upper arm, lower arm,
# line width and far limb brightness in model units / color ratio.
PROPORTIONS=((82.4,53,48,28.3,44,43,9.8,.57),(82,54,49,29,44,43,10,.61),
 (82.7,56.8,49.9,28.4,44,43,9.8,.57),(84.2,55.7,51,29.2,44,43,10,.60))
P=[]
for i,p in enumerate(base.P):
    q=dict(p);q['dimensions']=PROPORTIONS[i];q['head_knots']=HEADS[i];P.append(q)
class CalibratedRig(Rig2D):
    """Same semantic pivot hierarchy and inherited editable FK action baking as T02."""
    def __init__(self,name,color,p,origin):
        self.name=name;self.scale=p['scale'];self.origin=origin;self.ctl={};self.last={};self.art=[]
        torso,thigh,shin,gap,upper,fore,width,far_factor=p['dimensions'];s=self.scale
        self.width=width;near=rgb(color);far=shade(color,far_factor)
        self.root=self.new('root',None);self.torso=self.new('torso',self.root);self.stroke('torso',self.torso,torso,near,6)
        self.shoulder=self.new('shoulder',self.torso,(torso*s,0,0));self.head=self.new('head',self.shoulder)
        # V5 lane characters have flat solid-color discs/round strokes; no thick black border or drawn toes.
        self.art.append(attach(disk(name+'_head_fill',20*s,near,0),self.head,9))
        for side,c,z in [('far',far,4.),('near',near,7.)]:
            th=self.new(side+'_thigh',self.root);kn=self.new(side+'_knee',th,(thigh*s,0,0))
            an=self.new(side+'_ankle',kn,(shin*s,0,0));self.new(side+'_toe',an,(8*s,0,0))
            up=self.new(side+'_upper',self.shoulder);el=self.new(side+'_elbow',up,(upper*s,0,0))
            self.new(side+'_wrist',el,(fore*s,0,0))
            self.stroke(side+'_thigh',th,thigh,c,z);self.stroke(side+'_shin',kn,shin,c,z)
            self.stroke(side+'_upper',up,upper,c,z+1);self.stroke(side+'_fore',el,fore,c,z+1)
        self.root['character']=name;self.root['scale_px_per_unit']=s;self.root['proportions']='EP01 sparse joint measurement candidate'
    def stroke(self,name,ctl,length,color,z):
        self.art.append(attach(capsule(self.name+'_'+name+'_fill',length*self.scale,self.width*self.scale,color,0),ctl,z))
def calibrated_pose(p,n):
    phase,lean,oldh,effort=[interp(p['keys'],n,c) for c in range(1,5)]
    torso,thigh,shin,gap,upper,fore,width,far=p['dimensions']
    rootx=(phase-p['start'])*p['stride'];feet={k:base.foot(p,phase,off) for k,off in [('near',0.),('far',.5)]}
    # Center measurements are sparse, smoothed and constrained by limb reach and floor contact.
    a=rad(90-lean);b=rad(90-lean*.24)
    shoff=ray(a,torso);headoff=shoff+ray(b,gap)
    desired_y=interp(p['head_knots'],n,2);requested=(p['floor']-desired_y)/p['scale']-headoff.y
    airborne=not any(v[1] for v in feet.values())
    requested+=1.2*effort*math.sin(4*math.pi*phase)
    reach=thigh+shin-.35
    ymax=min(v[0].y+math.sqrt(reach**2-(v[0].x-rootx)**2) for v in feet.values())
    # Keep pelvis above ankles; the reference head fit may be unattainable without changing proportions.
    actual=min(requested,ymax);actual=max(actual,max(v[0].y+10 for v in feet.values()))
    assert actual<=ymax+.001,(p['name'],n,actual,ymax)
    hip=V(rootx,actual);shoulder=hip+shoff;head=hip+headoff;out={'hip':hip,'shoulder':shoulder,'head':head};ct={}
    for side,(ank,planted,k,ang) in feet.items():
        knee=ik(hip,ank,thigh,shin)
        out[side+'_leg']=(hip,knee,ank,ank+ray(ang,8))
        step=max(-1.,min(1.,(ank.x-rootx)/(p['stride']*.20)))
        standing=(-80,-145) if side=='near' else (-68,-122)
        if p['name']=='MOTIVATION':standing=(-90,-60) if side=='near' else (-110,-70)
        ua=blend(standing[0],-90-66*step,effort);fa=blend(standing[1],22-40*step,effort)
        fa=ua+max(-145,min(145,(fa-ua+180)%360-180))
        if p['name']=='MOTIVATION':
            g=smooth((n-5)/7)*smooth((28-n)/8)
            if side=='near':ua=blend(ua,12,g);fa=blend(fa,-80,g)
            else:ua=blend(ua,-165,g);fa=blend(fa,-30,g)
        el=shoulder+ray(rad(ua),upper);w=el+ray(rad(fa),fore);out[side+'_arm']=(shoulder,el,w)
        ct[side]={'planted':planted,'anchor':k,'ankle_local':[ank.x,ank.y]}
    # Independent lane pan, based on sparse semantic head targets. Keep world contacts unchanged.
    xgoal=interp(p['head_knots'],n,1);oldpan=interp(p['pan'],n,1)
    wanted=xgoal-(p['x']+head.x*p['scale']);pan=oldpan+max(-90.,min(90.,wanted-oldpan))
    return out,ct,{'phase':phase,'root_x':rootx,'airborne':airborne,'hip_clamp':requested-actual,'pan':pan,'lean':lean}
def add_mascot():
    spec=importlib.util.spec_from_file_location('approved_kay_mascot',ROOT/'kay_mascot/render.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    before=set(bpy.data.objects);kx=926;ky=10;kh=67;stem=15
    m.rect('K_stem',kx,ky,stem,kh,m.KGRAY,1)
    m.mesh('K_upper',[(kx+stem,ky+kh*.48),(kx+42,ky+kh),(kx+62,ky+kh),(kx+stem+12,ky+kh*.53),(kx+stem,ky+kh*.33)],[(0,1,2,3,4)],m.KGRAY,1)
    m.mesh('K_lower',[(kx+stem,ky+kh*.5),(kx+stem+13,ky+kh*.53),(kx+64,ky),(kx+44,ky),(kx+stem,ky+kh*.31)],[(0,1,2,3,4)],m.KGRAY,1)
    m.build_pose(m.POSES[4],kx+stem/2,ky+kh+3.7)
    for ob in set(bpy.data.objects)-before:
        if ob.type!='MESH':continue
        z=ob.data.vertices[0].co.z;assert all(abs(v.co.z-z)<1e-7 for v in ob.data.vertices)
        for v in ob.data.vertices:v.co.z-=z
        ob.location.y+=H-205;ob.location.z+=30+z
        attr=ob.data.color_attributes.new(name='Display_RGB',type='FLOAT_COLOR',domain='POINT')
        attr.data.foreach_set('color',list(ob.color)*len(ob.data.vertices));ob.data.color_attributes.active_color=attr
        ob['approved_pose']='EP01 Kay mascot pose 05'
    # Enrich the existing authored gradient without importing a reference image.
    for p in P:
        ob=bpy.data.objects['threat_glow_'+p['name']]
        attr=ob.data.color_attributes.active_color
        for d in attr.data:
            c=list(d.color);c[0]=min(1.,c[0]+max(0.,c[0]-.105)*.64);d.color=c
def audit(s,rows):
    prev={};max_slip=0.;max_length=0.;max_pan=0.;heads={p['name']:[] for p in P}
    for n,row in enumerate(rows):
        s.frame_set(n+1);bpy.context.view_layer.update()
        for i,p in enumerate(P):
            pref='CTL_'+p['name']+'_';pan=xy('CTL_CAMERA_PAN_'+p['name']);scale=p['scale']
            torso,thigh,shin,gap,upper,fore,width,far=p['dimensions']
            max_pan=max(max_pan,abs(pan.x-row[i]['state']['pan']))
            for side in ('near','far'):
                a=xy(pref+side+'_ankle')-pan;k=(i,side);ct=row[i]['contact'][side]
                if k in prev:
                    old,o=prev[k]
                    if old['planted'] and ct['planted'] and old['anchor']==ct['anchor']:max_slip=max(max_slip,(a-o).length)
                prev[k]=(ct,a)
                for j,l,d in [('thigh','knee',thigh),('knee','ankle',shin),('upper','elbow',upper),('elbow','wrist',fore)]:
                    max_length=max(max_length,abs((xy(pref+side+'_'+j)-xy(pref+side+'_'+l)).length-d*scale))
            max_length=max(max_length,abs((xy(pref+'torso')-xy(pref+'shoulder')).length-torso*scale))
            h=xy(pref+'head');heads[p['name']].append([h.x,H-h.y])
    assert max(max_slip,max_length,max_pan)<.005,(max_slip,max_length,max_pan)
    return {'world_foot_lock_error_px':max_slip,'max_limb_length_error_px':max_length,'pan_error_px':max_pan,'screen_heads':heads}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    base.P=P;base.Rig2D=CalibratedRig;s,rigs,pans,machines=base.stage();add_mascot()
    rows=[]
    for n in range(N):
        row=[]
        for i,p in enumerate(P):
            po,ct,st=calibrated_pose(p,n);rigs[i].bake_pose(po,n+1)
            pans[i].location.x=st['pan'];pans[i].keyframe_insert('location',index=0,frame=n+1)
            t=n/FPS
            for group,angle in zip(machines[i],(.25+math.tau*(.75*t+.22*t*t),.65-math.tau*(1.02*t+.08*math.sin(t*2.5)))):
                for ob in (group[1],group[2]):ob.rotation_euler.z=angle;ob.keyframe_insert('rotation_euler',index=2,frame=n+1)
            row.append({'state':st,'contact':ct})
        rows.append(row)
    for r in rigs:r.name_actions()
    s.frame_set(1);bpy.context.view_layer.update();path=out/'KAY_T02C_CALIBRATED.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
    metrics=audit(s,rows)
    assert not any(im.source in ('FILE','MOVIE','SEQUENCE') for im in bpy.data.images)
    assert all(all(abs(v.co.z)<1e-6 for v in o.data.vertices) for o in bpy.data.objects if o.type=='MESH')
    risk=[0,12,24,36,48,60,72,84,96,108,119]
    for n in risk+[i for i in range(N) if i not in risk]:
        s.frame_set(n+1);s.render.filepath=str(out/f'{n:06d}.png');bpy.ops.render.render(write_still=True);print('T02C_FRAME',n,flush=True)
    rec={'scope':'T02c native planar art and timing calibration; sparse EP01 landmarks only; not final artistic approval',
         'frames':N,'fps':FPS,'resolution':[W,H],'metrics':metrics,'profiles':P,'records':rows,'no_reference_images':True,'all_planar':True,
         'mascot':'EP01 approved pose05 authored geometry','blend_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    (out/'receipt.json').write_text(json.dumps(rec,indent=2))
if __name__=='__main__':main()
