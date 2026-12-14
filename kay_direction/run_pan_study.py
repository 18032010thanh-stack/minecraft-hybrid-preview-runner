"""T02b: EP01-only native 2D start/run, independent camera pan and machine context.
Reuses verified T02 rig and T05a rotor artwork. No images/textures, no per-frame meshes.
Coarse timing and pan knots are authored from EP01 visual observations, not pixel geometry.
"""
import bpy, math, sys, json, argparse, hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
for folder in ('kay_structured','kay_foundation','kay_machine'):sys.path.insert(0,str(ROOT/folder))
from structured_rig import Rig2D,V,ray,rad,interp,ik,empty,xy,smooth,blend
from native_motion_probe import rect,text,rgb,poly
from machine_study import rotor,box as mbox,outlined,bolt
W,H,FPS,N=1080,1920,60,120
# phase, lean, pelvis height, running effort (coarse independently authored knots).
# Pan is measured approximately from wall landmarks; keep root movement in world space.
P=(
dict(name='MADNESS',color='#FFFFFF',scale=.8875,stride=175,stance=.42,lift=47,start=0,x=474,field_top=258,floor=565,
 keys=[(0,0,-5,92,0),(16,0,-5,92,0),(24,.04,5,88,.2),(36,.37,26,78,.85),(48,.70,24,84,1),(60,1.23,28,81,1),(72,1.73,32,80,1),(84,2.17,53,61,1),(96,2.55,54,56,.85),(108,2.80,41,70,.9),(119,2.93,31,78,1)],
 pan=[(0,0),(12,0),(24,-49),(36,-130),(48,-219),(60,-301),(72,-377),(84,-441),(96,-523),(108,-595),(119,-658)]),
dict(name='OBSESSION',color='#DA1452',scale=.6875,stride=285,stance=.33,lift=60,start=.18,x=415,field_top=700,floor=947,
 keys=[(0,.18,47,75,1),(24,1.07,42,78,1),(48,1.97,40,79,1),(72,2.86,43,83,1),(84,3.31,38,86,1),(96,3.76,45,80,1),(119,4.61,43,77,1)],
 pan=[(0,0),(12,-7),(24,-37),(36,-87),(48,-151),(60,-223),(72,-301),(84,-383),(96,-466),(108,-552),(119,-631)]),
dict(name='DISCIPLINE',color='#3F7FE9',scale=.8625,stride=235,stance=.40,lift=52,start=0,x=453,field_top=1017,floor=1323,
 keys=[(0,0,-5,93,0),(16,0,-5,93,0),(36,.18,4,86,.25),(48,.42,15,81,.64),(60,.77,19,77,1),(72,1.20,17,81,1),(84,1.69,15,82,1),(96,2.19,17,82,1),(108,2.70,18,83,1),(119,3.16,19,81,1)],
 pan=[(0,0),(24,0),(48,-3),(60,-10),(72,-26),(84,-54),(96,-84),(108,-122),(119,-186)]),
dict(name='MOTIVATION',color='#F6C93A',scale=.8375,stride=220,stance=.40,lift=48,start=0,x=538,field_top=1394,floor=1702,
 keys=[(0,0,-3,92,0),(20,0,0,91,0),(36,.08,4,87,.18),(48,.16,7,83,.4),(60,.39,13,78,.75),(72,.82,17,76,1),(84,1.2,16,82,1),(96,1.65,16,85,1),(108,2.05,15,79,1),(119,2.5,16,82,1)],
 pan=[(0,0),(12,-2),(24,-7),(36,-30),(48,-76),(60,-137),(72,-210),(84,-270),(96,-319),(108,-377),(119,-451)])
)
def foot(p,phase,off):
    st=p['stance'];stride=p['stride'];a=phase+off;k=math.floor(a);f=a-k
    anchor=(k-off+st/2-p['start'])*stride
    if p['start']==0 and ((off==0 and phase<1) or (off==.5 and phase<.5)):
        init=(.09 if off==0 else -.06)*stride;release=.29 if off==0 else .04;land=1 if off==0 else .5
        if phase<=release:return V(init,6),True,-1,0.
        u=(phase-release)/(land-release);target=(land+st/2)*stride
        return V(blend(init,target,smooth(u)),6+p['lift']*math.sin(math.pi*u)**2),False,-1,rad(-27*math.sin(math.tau*u))
    if f<st:return V(anchor,6),True,k,0.
    u=(f-st)/(1-st)
    return V(anchor+stride*smooth(u),6+p['lift']*math.sin(math.pi*u)**2),False,k,rad(-27*math.sin(math.tau*u))
def pose(p,n):
    phase,lean,height,effort=[interp(p['keys'],n,c) for c in range(1,5)]
    rootx=(phase-p['start'])*p['stride'];feet={side:foot(p,phase,off) for side,off in [('near',0.),('far',.5)]}
    airborne=not any(v[1] for v in feet.values())
    h=height+effort*(2.5*math.sin(4*math.pi*phase)+(5.0 if airborne else 0.))
    # No ankle teleport or stretch: bound pelvis by true reachable circle of each limb.
    maxh=min(v[0].y+math.sqrt(95.5**2-(v[0].x-rootx)**2) for v in feet.values())
    actual=min(h,maxh);hip=V(rootx,actual);sh=hip+ray(rad(90-lean),79);head=sh+ray(rad(90-lean*.24),26)
    out={'hip':hip,'shoulder':sh,'head':head};ct={}
    for side,(ank,planted,k,ang) in feet.items():
        knee=ik(hip,ank,48,48);out[side+'_leg']=(hip,knee,ank,ank+ray(ang,8))
        offset=max(-1.,min(1.,(ank.x-rootx)/(p['stride']*.20)))
        upper=blend(-103 if side=='near' else -83,-90-66*offset,effort)
        fore=blend(-51 if side=='near' else -113,22-40*offset,effort)
        # Limit elbow flexion while preserving counter-swing.
        fore=upper+max(-145,min(145,(fore-upper+180)%360-180))
        if p['name']=='MOTIVATION':
            g=smooth((n-5)/7)*smooth((28-n)/8)
            if side=='near':upper=blend(upper,12,g);fore=blend(fore,-80,g)
            else:upper=blend(upper,-165,g);fore=blend(fore,-30,g)
        e=sh+ray(rad(upper),44);w=e+ray(rad(fore),43);out[side+'_arm']=(sh,e,w)
        ct[side]={'planted':planted,'anchor':k,'ankle_local':[ank.x,ank.y]}
    return out,ct,{'phase':phase,'root_x':rootx,'airborne':airborne,'hip_clamp':h-actual,'lean':lean,'pan':interp(p['pan'],n,1)}
def parented(ob,parent):ob.parent=parent;return ob
def frame_art(p,i,gy):
    # Reuse T05a independent rotor components; adapt only overall planar scale and mounting.
    mscale=.69 if i!=1 else .54
    fr=empty('CTL_LANE_MACHINE_'+str(i),loc=(102-169*mscale,gy-4,0));fr.scale=(mscale,mscale,1)
    outlined('frame_'+str(i),[(0,0),(210,0),(210,444),(0,444)],'#353C48',fr,2.,s=.965)
    mbox('frame_recess_'+str(i),12,12,186,420,'#222833',fr,2.1)
    for y in (14,218):
        for xx in (12,198):
            bolt('frame_fastener_'+str(i),xx,y,fr,2.4)
    mbox('frame_rail_'+str(i),6,8,12,428,'#222A35',fr,2.6)
    mbox('frame_rail2_'+str(i),193,8,11,428,'#242A36',fr,2.6)
    up=rotor('lane'+str(i)+'_upper',fr,322,.25);dn=rotor('lane'+str(i)+'_lower',fr,120,.65)
    return (up,dn)
def stage():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100
    s.render.fps=FPS;s.render.fps_base=1;s.frame_start=1;s.frame_end=N
    sh=s.display.shading;sh.light='FLAT';sh.color_type='VERTEX';sh.show_shadows=False;sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=False;sh.background_type='WORLD'
    s.display.render_aa='8';s.world.color=(0,0,0);s.view_settings.view_transform='Raw';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=15
    c=bpy.data.cameras.new('EP01_ortho');cam=bpy.data.objects.new(c.name,c);s.collection.objects.link(cam);c.type='ORTHO';c.ortho_scale=H;c.clip_end=1000;cam.location=(W/2,H/2,500);s.camera=cam
    rect('canvas',0,0,W,H,'#0B0C10',-1)
    rect('header',0,H-205,W,205,'#101116',20)
    rect('header_accent',29,H-174,5,151,'#FF9147',21)
    text('title','THE SHREDDER',54,H-114,61,'#FF9147',22)
    text('subtitle','4 MINDSETS. 1 THREAT.',54,H-163,29,'#E3E4E7',22)
    text('brand','Kay',916,H-40,31,'#FFFFFF',22)
    text('native_test','T02b / NATIVE STUDY',54,100,23,'#929AA7',22)
    rigs=[];pans=[];machines=[]
    for i,p in enumerate(P):
        gy=H-p['floor'];top=H-p['field_top'];height=top-gy;pan=empty('CTL_CAMERA_PAN_'+p['name']);pans.append(pan)
        parented(rect('wall_base_'+p['name'],-40,gy,2300,height,'#13171F',.1),pan)
        # Continuous authored world panels, not one reused screen-sized background.
        for j in range(-1,9):
            x=54+j*326
            parented(rect('panel_'+p['name'],x+10,gy+40,294,height-52,'#1B202A',.2),pan)
            parented(rect('panel_lower_'+p['name'],x+10,gy+8,294,31,'#141A21',.25),pan)
            parented(rect('column_'+p['name'],x+308,gy,15,height,'#0E131A',.3),pan)
            parented(rect('column_rim_'+p['name'],x+304,gy,4,height,'#272D38',.35),pan)
            parented(rect('panel_edge_'+p['name'],x+10,gy+40,294,2,'#272E39',.35),pan)
        rect('floor_'+p['name'],54,gy-10,972,10,'#0E131B',.6)
        rect('floor_rim_'+p['name'],54,gy,972,2,'#3B444F',.7)
        # Red light as native authored vertex-color radial geometry, stationary relative to threat.
        n=80;verts=[];cols=[];faces=[]
        intensity=.9 if i==1 else .53
        for j,(r,col) in enumerate([(0.001,'#842F28'),(.26,'#5F2A27'),(.56,'#35252B'),(1.,'#1B202A')]):
            for a in range(n):
                t=math.tau*a/n;verts.append((119+max(r,.001)*205*math.cos(t),gy+height/2+r*(height*.49)*math.sin(t)))
                c0=rgb(col);base=rgb('#1B202A');cols.append(tuple(blend(base[k],c0[k],intensity) for k in range(4)))
        for j in range(3):
            for a in range(n):faces.append((j*n+a,j*n+(a+1)%n,(j+1)*n+(a+1)%n,(j+1)*n+a))
        faces.append(tuple(range(n)));ob=poly('threat_glow_'+p['name'],verts,faces,rgb('#1B202A'),.8)
        attr=ob.data.color_attributes.new(name='Display_RGB',type='FLOAT_COLOR',domain='POINT');attr.data.foreach_set('color',[v for c in cols for v in c]);ob.data.color_attributes.active_color=attr
        machine=frame_art(p,i,gy);machines.append(machine)
        r=Rig2D(p['name'],p['color'],p,V(p['x'],gy));r.root.parent=pan;rigs.append(r)
        label_y=H-(205,584,961,1338)[i]
        rect('lane_label_strip_'+p['name'],0,label_y-49,W,49,'#0C0E13',25)
        text('label_'+p['name'],'• '+p['name'],68,label_y-35,38,p['color'],26)
        # Hide overscan at lane edges; near/far layer Z is only paint order.
        rect('clip_left_'+p['name'],0,gy-15,54,top-gy+19,'#0B0C10',24)
        rect('clip_right_'+p['name'],1026,gy-15,54,top-gy+19,'#0B0C10',24)
    # Workbench VERTEX allows inherited rotor gradients and authored palette together.
    for ob in list(bpy.data.objects):
        if ob.type=='FONT':
            bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.ops.object.convert(target='MESH')
        if ob.type=='MESH' and not ob.data.color_attributes.active_color:
            a=ob.data.color_attributes.new(name='Display_RGB',type='FLOAT_COLOR',domain='POINT')
            a.data.foreach_set('color',list(ob.color)*len(ob.data.vertices));ob.data.color_attributes.active_color=a
    return s,rigs,pans,machines
def audit(s,records):
    prev={};max_slip=0.;max_length=0.;max_pan_error=0.;heads={p['name']:[] for p in P}
    for n,row in enumerate(records):
        s.frame_set(n+1);bpy.context.view_layer.update()
        for i,p in enumerate(P):
            pref='CTL_'+p['name']+'_';pan=xy('CTL_CAMERA_PAN_'+p['name']);scale=p['scale'];r=row[i]
            max_pan_error=max(max_pan_error,abs(pan.x-r['state']['pan']))
            for side in ('near','far'):
                a=xy(pref+side+'_ankle')-pan;k=(i,side);ct=r['contact'][side]
                if k in prev:
                    old,o=prev[k]
                    if old['planted'] and ct['planted'] and old['anchor']==ct['anchor']:max_slip=max(max_slip,(a-o).length)
                prev[k]=(ct,a)
                for j,l,b in [('thigh','knee',48),('knee','ankle',48),('upper','elbow',44),('elbow','wrist',43)]:
                    max_length=max(max_length,abs((xy(pref+side+'_'+j)-xy(pref+side+'_'+l)).length-b*scale))
            h=xy(pref+'head');heads[p['name']].append([h.x,H-h.y])
    assert max(max_slip,max_length,max_pan_error)<.005,(max_slip,max_length,max_pan_error)
    return {'world_foot_lock_error_px':max_slip,'max_limb_length_error_px':max_length,'pan_error_px':max_pan_error,'screen_heads':heads}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    s,rigs,pans,machines=stage();records=[]
    for n in range(N):
        row=[]
        for i,p in enumerate(P):
            pose0,ct,state=pose(p,n);rigs[i].bake_pose(pose0,n+1)
            pans[i].location.x=state['pan'];pans[i].keyframe_insert('location',index=0,frame=n+1)
            t=n/FPS
            for group,angle in zip(machines[i],(.25+math.tau*(.75*t+.22*t*t),.65-math.tau*(1.02*t+.08*math.sin(t*2.5)))):
                for ob in (group[1],group[2]):ob.rotation_euler.z=angle;ob.keyframe_insert('rotation_euler',index=2,frame=n+1)
            row.append({'state':state,'contact':ct})
        records.append(row)
    for r in rigs:r.name_actions()
    s.frame_set(1);bpy.context.view_layer.update();file=out/'KAY_T02B_NATIVE.blend';bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(file));s=bpy.context.scene
    metrics=audit(s,records)
    assert not any(im.source in ('FILE','MOVIE','SEQUENCE') for im in bpy.data.images)
    assert all(all(abs(v.co.z)<1e-6 for v in o.data.vertices) for o in bpy.data.objects if o.type=='MESH')
    risk=[0,12,24,36,48,60,72,84,96,108,119]
    for n in risk+[j for j in range(N) if j not in risk]:
        s.frame_set(n+1);s.render.filepath=str(out/f'{n:06d}.png');bpy.ops.render.render(write_still=True);print('T02B_FRAME',n,flush=True)
    receipt={'scope':'T02b independent native motion and camera candidate; not approved','frames':N,'fps':FPS,'resolution':[W,H],
      'metrics':metrics,'profiles':P,'records':records,'mesh_objects':sum(o.type=='MESH' for o in bpy.data.objects),
      'all_planar':True,'no_reference_images':True,'blend_sha256':hashlib.sha256(file.read_bytes()).hexdigest()}
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
