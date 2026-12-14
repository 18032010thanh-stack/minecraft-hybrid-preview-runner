"""T05a: hand-authored structured 2D Shredder mechanical component study.
Source: EP01 Kay V5 visual observations only; no image/video inputs, no pixel geometry.
Independent rotating wheels, blades, bearing caps, supports, bracing and frame.
This is a calibration stage, not a new episode or a destruction simulation.
"""
import bpy, math, json, sys, argparse, hashlib
from pathlib import Path
from mathutils import Vector
W,H,FPS,N=1080,540,60,120
TAU=math.tau
def rgb(h):
    h=h.lstrip('#');return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))+(1,)
def empty(name,parent=None,xy=(0,0)):
    o=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(o);o.parent=parent
    o.location=(*xy,0);o.empty_display_size=12;o.empty_display_type='PLAIN_AXES';o['semantic_controller']=True
    return o
def mesh(name,pts,faces,colors,parent=None,z=0):
    m=bpy.data.meshes.new(name);m.from_pydata([(float(x),float(y),0.) for x,y in pts],[],faces);m.update()
    o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);o.parent=parent;o.location.z=z
    a=m.color_attributes.new(name='Display_RGB',type='FLOAT_COLOR',domain='POINT')
    cs=[rgb(colors)]*len(pts) if isinstance(colors,str) else [rgb(c) if isinstance(c,str) else c for c in colors]
    assert len(cs)==len(pts);a.data.foreach_set('color',[v for c in cs for v in c]);m.color_attributes.active_color=a
    o['structured_2d_art']=True
    return o
def polygon(name,pts,c,p=None,z=0):
    return mesh(name,pts,[tuple(range(len(pts)))],c,p,z)
def box(name,x,y,w,h,c,p=None,z=0):
    return polygon(name,[(x,y),(x+w,y),(x+w,y+h),(x,y+h)],c,p,z)
def circ(name,x,y,r,c,p=None,z=0,n=80):
    return polygon(name,[(x+r*math.cos(i*TAU/n),y+r*math.sin(i*TAU/n)) for i in range(n)],c,p,z)
def ring(name,x,y,ri,ro,ci,co,p=None,z=0,n=96):
    pts=[(x+r*math.cos(i*TAU/n),y+r*math.sin(i*TAU/n)) for r in (ri,ro) for i in range(n)]
    fs=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    return mesh(name,pts,fs,[ci]*n+[co]*n,p,z)
def strip(name,a,b,width,c,p=None,z=0):
    a,b=Vector(a),Vector(b);d=b-a
    if d.length<.0001:raise ValueError(name)
    q=Vector((-d.y,d.x)).normalized()*width/2
    return polygon(name,[a+q,b+q,b-q,a-q],c,p,z)
def inset(pts,s):
    x=sum(v[0] for v in pts)/len(pts);y=sum(v[1] for v in pts)/len(pts)
    return [(x+(a-x)*s,y+(b-y)*s) for a,b in pts]
def outlined(name,pts,fill,p,z,edge='#090B10',s=.94):
    polygon(name+'_outline',pts,edge,p,z);polygon(name+'_face',inset(pts,s),fill,p,z+.025)
def bolt(name,x,y,p,z):
    circ(name+'_outline',x,y,5.5,'#101319',p,z,32)
    circ(name+'_bevel',x,y,4.2,'#606978',p,z+.02,32)
    circ(name+'_head',x,y,3.1,'#3B424D',p,z+.04,32)
    strip(name+'_slot',(x-1.5,y+.7),(x+1.5,y-.7),.8,'#A1A9B1',p,z+.06)
def cubic(a,b,c,d,n=20):
    return [tuple((1-t)**3*a[j]+3*(1-t)**2*t*b[j]+3*(1-t)*t*t*c[j]+t**3*d[j] for j in (0,1)) for t in [i/n for i in range(n)]]
def blade_shape():
    # Original manually authored sickle outline; convex outer edge and concave cutting edge.
    a=(49,-21);b=(87,10);c=(57,18)
    pts=cubic(a,(69,-29),(88,-8),b)+cubic(b,(73,1),(64,2),c)+cubic(c,(52,13),(45,1),a)
    return [(x*1.18,y*1.18) for x,y in pts]
def blade(name,p,z):
    pts=blade_shape()
    outlined(name,pts,'#9CA4B2',p,z,'#151923',.963)
    # Shaped light bevel, following the authored outer edge, not a raster trace.
    edge=pts[:21];cx,cy=63*1.18,0
    inner=[(cx+(x-cx)*.91,cy+(y-cy)*.91) for x,y in edge]
    polygon(name+'_silver_edge',edge+inner[::-1],'#D5DCE6',p,z+.05)
    tip=pts[20];strip(name+'_edge_glint',edge[-5],tip,1.0,'#E5E8EE',p,z+.06)
def arc_sector(name,r1,r2,a,b,c,p,z):
    ts=[a+(b-a)*i/22 for i in range(23)]
    pts=[(r2*math.cos(t),r2*math.sin(t)) for t in ts]+[(r1*math.cos(t),r1*math.sin(t)) for t in ts[::-1]]
    polygon(name,pts,c,p,z)
def rotor(name,frame,y,offset):
    carrier=empty('CTL_'+name+'_carrier',frame,(169,y))
    spin=empty('CTL_'+name+'_spin',carrier)
    spin.rotation_euler.z=offset
    for i in range(7):
        p=empty(name+'_blade_pivot_'+str(i+1),spin);p.rotation_euler.z=i*TAU/7
        blade(name+'_blade_'+str(i+1),p,7.)
    circ(name+'_disk_outline',0,0,66,'#090D13',spin,8.)
    circ(name+'_rim_outer',0,0,62.8,'#3C4553',spin,8.03)
    ring(name+'_rim_gradient',0,0,51.5,62.0,'#11151E','#303946',spin,8.06)
    circ(name+'_disk_face',0,0,51.5,'#161C25',spin,8.1)
    ring(name+'_ring_detail',0,0,45,46.6,'#303744','#222831',spin,8.14)
    arc_sector(name+'_moving_disk_highlight',31,50,1.34,1.57,'#303947',spin,8.2)
    circ(name+'_shaft_shadow',0,0,25,'#0C1016',spin,8.25)
    # Fixed planar bearing plate and the two front braces sit in front of rotating blade wheel.
    plate=empty('CTL_'+name+'_bearing',carrier)
    arm1=[(-131,43),(-128,67),(-34,30),(-27,7)]
    arm2=[(-131,-64),(-129,-40),(-29,-7),(-32,-30)]
    for j,pts in enumerate((arm1,arm2)):
        outlined(name+'_arm_'+str(j),pts,'#323B47',plate,10.,s=.92)
        strip(name+'_arm_highlight_'+str(j),pts[0],pts[3],1.6,'#46515F',plate,10.06)
    outlined(name+'_bearing_square',[(-29,-28),(28,-28),(28,29),(-29,29)],'#3F4654',plate,11.,s=.91)
    circ(name+'_hub_outer',0,0,23.7,'#181E29',plate,11.10)
    ring(name+'_hub_bevel',0,0,17.9,22.0,'#A6AFBA','#555F6E',plate,11.14)
    circ(name+'_hub_face',0,0,17.8,'#454E5C',plate,11.17)
    ring(name+'_hub_inner_edge',0,0,16.8,18.2,'#454E5C','#939EAE',plate,11.19)
    # Small moving shaft highlight independently animated with the cutter phase.
    marker=empty('CTL_'+name+'_shaft_marker',carrier)
    box(name+'_shaft_glint',5,-10,7,7,'#DDE4EB',marker,11.3)
    for j,(x,yy) in enumerate([(-24,-23),(23,-23),(23,24),(-24,24)]):
        bolt(name+'_bearing_bolt_'+str(j),x,yy,plate,11.23)
    return carrier,spin,marker
def glow():
    n=128;layers=[(0.0,'#7E3029'),(.23,'#682923'),(.48,'#48232A'),(.73,'#2B222B'),(1.0,'#1B1F2A')]
    pts=[];colors=[]
    for r,c in layers:
        for i in range(n):
            t=i*TAU/n;pts.append((493+max(.001,r)*330*math.cos(t),273+max(.001,r)*270*math.sin(t)));colors.append(c)
    fs=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(layers)-1) for i in range(n)]
    fs.append(tuple(range(n)))
    mesh('AUTHORED_RADIAL_RED_GLOW',pts,fs,colors,z=.2)
def stage():
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH'
    s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=100;s.render.fps=FPS;s.render.fps_base=1;s.frame_start=1;s.frame_end=N
    sh=s.display.shading;sh.light='FLAT';sh.color_type='VERTEX';sh.show_shadows=False;sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=False;sh.background_type='WORLD'
    s.display.render_aa='8';s.world.color=(0,0,0)
    s.view_settings.view_transform='Raw';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=15
    cam=bpy.data.cameras.new('Machine_ortho');o=bpy.data.objects.new(cam.name,cam);s.collection.objects.link(o);cam.type='ORTHO';cam.ortho_scale=W;cam.clip_end=1000;o.location=(W/2,H/2,500);s.camera=o
    box('wall',0,0,W,H,'#1B1F2A')
    glow()
    for i,x in enumerate((70,170,780,1020)):
        box('wall_column_'+str(i),x,40,12,454,'#10141B',z=.3)
        box('wall_column_edge_'+str(i),x+12,40,2,454,'#2B3039',z=.32)
    box('floor_dark',0,0,W,43,'#11151C',z=.4);box('floor_highlight',0,41,W,3,'#343C48',z=.5)
    frame=empty('CTL_machine_frame',xy=(328,48))
    outlined('frame_main_plate',[(0,0),(210,0),(210,444),(0,444)],'#353C48',frame,2.,s=.965)
    for y in (18,224):
        outlined('frame_recess_'+str(y),[(15,y),(196,y),(196,y+196),(15,y+196)],'#252B35',frame,2.1,s=.96)
        for a,b in [((20,y+4),(185,y+190)),((185,y+4),(20,y+190))]:
            strip('frame_diagonal_shadow',a,b,14,'#11161D',frame,2.14)
            strip('frame_diagonal_face',a,b,8,'#41454E',frame,2.16)
        for x in (10,200):
            for yy in (y+3,y+184):
                bolt('frame_bolt',x,yy,frame,2.3)
    box('frame_left_rail',6,8,12,428,'#202733',frame,3.0)
    box('frame_right_rail',193,8,11,428,'#202733',frame,3.0)
    for y in (8,218,436):
        strip('frame_horizontal',(10,y),(201,y),10,'#11151C',frame,3.1)
        strip('frame_horizontal_bevel',(10,y+2),(201,y+2),2,'#555D68',frame,3.2)
    for x in (11,199):
        for y in (12,215,431):
            bolt('outer_frame_fastener',x,y,frame,3.4)
    box('warning_lamp',18,413,47,14,'#11131A',frame,4)
    polygon('warning_lamp_face',[(21,416),(62,416),(62,424),(21,422)],'#F49A30',frame,4.1)
    box('machine_base',-43,-9,262,16,'#141921',frame,4)
    box('hazard_base',-43,-8,122,13,'#735B1D',frame,4.1)
    for j in range(5):
        x=-43+j*24
        polygon('hazard_stripe',[(x,-8),(x+11,-8),(x+18,5),(x+7,5)],'#15191E',frame,4.2)
    return s,frame,rotor('upper',frame,322,.25),rotor('lower',frame,120,.65)
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);root=Path(args.out).resolve();root.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    s,frame,up,dn=stage()
    angles=[]
    for n in range(N):
        t=n/FPS
        # Separate wheel controls with different ramp/rotation directions.
        au=.25+TAU*(.75*t+.28*t*t)
        ad=.65-TAU*(1.02*t+.08*math.sin(t*2.5))
        for group,a in ((up,au),(dn,ad)):
            for ob in (group[1],group[2]):
                ob.rotation_euler.z=a;ob.keyframe_insert('rotation_euler',index=2,frame=n+1)
        angles.append([au,ad])
    s.frame_set(1);bpy.context.view_layer.update()
    path=root/'SHREDDER_2D_COMPONENTS.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
    # Verify actual independent part transforms and editable persisted spin actions.
    names=['CTL_upper_spin','CTL_lower_spin','CTL_upper_shaft_marker','CTL_lower_shaft_marker']
    assert all(bpy.data.objects[n].animation_data.action for n in names)
    for n in (0,30,59,90,119):
        s.frame_set(n+1);bpy.context.view_layer.update()
        for i,k in enumerate(names[:2]):
            assert abs(bpy.data.objects[k].rotation_euler.z-angles[n][i])<.001
    s.frame_set(1);bpy.context.view_layer.update()
    carrier=bpy.data.objects['CTL_upper_carrier'];spin=bpy.data.objects['CTL_upper_spin']
    base=bpy.data.objects['CTL_machine_frame'];before=spin.matrix_world.translation.copy();fixed=base.matrix_world.translation.copy()
    carrier.location.x+=30;bpy.context.view_layer.update()
    displacement=(spin.matrix_world.translation-before).length
    assert abs(displacement-30)<.001 and (base.matrix_world.translation-fixed).length<.001
    carrier.location.x-=30;bpy.context.view_layer.update()
    art=[o for o in bpy.data.objects if o.get('structured_2d_art')]
    assert all(all(abs(v.co.z)<1e-7 for v in o.data.vertices) for o in art)
    assert not any(im.source in ('FILE','MOVIE','SEQUENCE') for im in bpy.data.images)
    # Render continuous component test. No reference image or per-frame mesh rebuild.
    for n in [0,24,59,119]+[n for n in range(N) if n not in (0,24,59,119)]:
        s.frame_set(n+1);s.render.filepath=str(root/f'{n:06d}.png');bpy.ops.render.render(write_still=True);print('T05a_FRAME',n,flush=True)
    r={'scope':'unapproved planar machine component art and rotation study; no destruction simulation',
       'frame_count':N,'fps':FPS,'width':W,'height':H,'art_objects':len(art),
       'blade_components':14,'editable_spin_actions':4,'upper_carrier_edit_displacement':displacement,
       'all_mesh_vertices_planar':True,'no_reference_images':True,'blender':bpy.app.version_string,
       'blend_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'angles':angles}
    (root/'receipt.json').write_text(json.dumps(r,indent=2))
if __name__=='__main__':main()
