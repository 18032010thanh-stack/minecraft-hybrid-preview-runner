"""Actual Blender Cycles flat-vector atlas renderer. One process renders a shard.
Each atlas contains independent exact-time camera crops, no AI-generated imagery.
"""
import bpy,sys,os,json,math,time
from array import array
from pathlib import Path
from argparse import ArgumentParser
ROOT=Path.cwd();sys.path.insert(0,str(ROOT))
from src import ep16 as ep04
from src.ep16_geometry import shapes,TOP,H,W
p=ArgumentParser();p.add_argument("--frames",required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--atlas",type=int,default=4);p.add_argument("--samples",type=int,default=4);p.add_argument("--save-scene",action="store_true")
a=p.parse_args(sys.argv[sys.argv.index("--")+1:]);frames=[int(n) for n in a.frames.split(",")];a.out.mkdir(parents=True,exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.engine="CYCLES";s.cycles.samples=a.samples;s.cycles.use_denoising=False;s.cycles.use_preview_denoising=False
s.cycles.use_adaptive_sampling=False;s.cycles.max_bounces=0;s.cycles.diffuse_bounces=0;s.cycles.glossy_bounces=0
s.render.film_transparent=False;s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGBA";s.render.image_settings.color_depth="8";s.render.image_settings.compression=10
s.render.resolution_percentage=100;s.render.threads_mode="FIXED";s.render.threads=min(4,os.cpu_count() or 2)
s.view_settings.view_transform="Standard";s.view_settings.look="None";s.view_settings.exposure=0;s.view_settings.gamma=1
s.world=bpy.data.worlds.new("Transparent background")
bpy.ops.object.camera_add(location=(0,0,30));cam=bpy.context.object;cam.name="Native 2D orthographic";cam.data.type="ORTHO";s.camera=cam
def linear(v):
    v=v/255;return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
# A single material and per-corner linear colors avoid thousands of animated
# emission materials as the palette changes across the film.
material=bpy.data.materials.new("EP16 flat surface color")
material.use_nodes=True
nodes=material.node_tree.nodes;nodes.clear()
color=nodes.new("ShaderNodeVertexColor");color.layer_name="PlateColor"
em=nodes.new("ShaderNodeEmission");out=nodes.new("ShaderNodeOutputMaterial")
material.node_tree.links.new(color.outputs["Color"],em.inputs["Color"])
material.node_tree.links.new(em.outputs[0],out.inputs["Surface"])
records=[];start=time.monotonic();obj=None
for k in range(0,len(frames),a.atlas):
    batch=frames[k:k+a.atlas];cols=min(2,len(batch));rows=math.ceil(len(batch)/cols);tw,th=cols*W,rows*H
    s.render.resolution_x=round(tw*.375);s.render.resolution_y=round(th*.375);cam.data.ortho_scale=max(tw,th)*.01
    verts=[];faces=[];colors=[]
    for i,n in enumerate(batch):
        col=i%cols;row=i//cols
        for pts,c,z in shapes(ep04.evaluate_frame(n)):
            off=len(verts)
            # Use one atlas mesh; 2D meshes remain independent in pixel space.
            for x,y in pts:verts.append(((col*W+x-tw/2)*.01,(th/2-(row*H+y-TOP))*.01,z))
            faces.append(tuple(range(off,len(verts))));colors.append(c)
    if obj is not None:
        data=obj.data;bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(data)
    mesh=bpy.data.meshes.new("Frame atlas "+str(k));mesh.from_pydata(verts,[],faces);mesh.update()
    obj=bpy.data.objects.new("EP16 planar animated actors and contact geometry",mesh);s.collection.objects.link(obj)
    mesh.materials.append(material)
    attr=mesh.color_attributes.new(name="PlateColor",type="FLOAT_COLOR",domain="CORNER")
    buf=array('f')
    for f,c in zip(mesh.polygons,colors):
        if isinstance(c[0],(list,tuple)):
            assert len(c)==f.loop_total
            for cc in c:buf.extend((*map(linear,cc),1.))
        else:buf.extend((*map(linear,c),1.)*f.loop_total)
    attr.data.foreach_set("color",buf)
    mesh.update()
    fname=f"atlas_{k:04d}.png";s.render.filepath=str((a.out/fname).resolve())
    s["source"]="EP16 analytic motion / EP01 joint/stroke identity, fixed projected side view"
    s["atlas_frames"]=batch
    if k==0 and a.save_scene:
        bpy.ops.wm.save_as_mainfile(filepath=str((a.out/"EP16_BLENDER_ATLAS.blend").resolve()),compress=True)
    bpy.ops.render.render(write_still=True)
    for i,n in enumerate(batch):records.append({"frame":n,"atlas":fname,"box":[i%cols*405,i//cols*720,(i%cols+1)*405,(i//cols+1)*720]})
    print("EP16_ATLAS_DONE",k+len(batch),len(frames),round(time.monotonic()-start,2),flush=True)
(a.out/"atlas.json").write_text(json.dumps({"engine":s.render.engine,"blender":bpy.app.version_string,"samples":a.samples,"crop_top":TOP,"width":405,"height":720,"frames":records,"elapsed_s":time.monotonic()-start},indent=2))
