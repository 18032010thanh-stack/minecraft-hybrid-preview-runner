"""Native editable Blender scene utilities, also embedded in each .blend file.

The generated geometry is procedural planar mesh (not a raster image and not
a conventional 3D armature). The complete rig and episode source is embedded.
With trusted scripts enabled, changing the timeline regenerates native geometry.
"""
import bpy, math, sys, types
from array import array

def linear(v):
    v=v/255.0
    return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4

def material():
    mat=bpy.data.materials.get('Native vertex emission')
    if mat:return mat
    mat=bpy.data.materials.new('Native vertex emission');mat.use_nodes=True
    nodes=mat.node_tree.nodes;nodes.clear()
    color=nodes.new('ShaderNodeVertexColor');color.layer_name='PlateColor'
    emission=nodes.new('ShaderNodeEmission');out=nodes.new('ShaderNodeOutputMaterial')
    clear=nodes.new('ShaderNodeBsdfTransparent');mix=nodes.new('ShaderNodeMixShader')
    mat.node_tree.links.new(color.outputs['Color'],emission.inputs['Color'])
    mat.node_tree.links.new(color.outputs['Alpha'],mix.inputs[0])
    mat.node_tree.links.new(clear.outputs[0],mix.inputs[1])
    mat.node_tree.links.new(emission.outputs[0],mix.inputs[2])
    mat.node_tree.links.new(mix.outputs[0],out.inputs['Surface'])
    return mat

def setup(samples=4):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=samples
    s.cycles.use_denoising=False;s.cycles.use_adaptive_sampling=False
    s.cycles.max_bounces=0;s.cycles.diffuse_bounces=0;s.cycles.glossy_bounces=0
    s.cycles.transparent_max_bounces=8;s.cycles.seed=0
    s.render.use_persistent_data=True
    s.render.film_transparent=False
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.render.image_settings.color_depth='8';s.render.image_settings.compression=12
    s.render.resolution_percentage=100;s.render.fps=30
    s.render.threads_mode='AUTO';s.render.use_file_extension=True
    s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.world=bpy.data.worlds.new('Night outside native geometry');s.world.color=(0,0,0)
    camera=bpy.data.cameras.new('Native orthographic camera');obj=bpy.data.objects.new('Native orthographic camera',camera)
    s.collection.objects.link(obj);obj.location=(0,0,30);camera.type='ORTHO';camera.clip_end=100;s.camera=obj
    return s

def fill_scene(canvases,width=1080,height=1920):
    s=bpy.context.scene;cols=min(2,len(canvases));rows=math.ceil(len(canvases)/cols)
    tw,th=cols*width,rows*height
    s.render.resolution_x=tw;s.render.resolution_y=th;s.camera.data.ortho_scale=max(tw,th)*.01
    for obj in list(s.objects):
        if obj.get('native_generated'):
            data=obj.data;bpy.data.objects.remove(obj,do_unlink=True)
            if data.users==0:
                if isinstance(data,bpy.types.Mesh):bpy.data.meshes.remove(data)
                elif isinstance(data,bpy.types.Curve):bpy.data.curves.remove(data)
    vertices=[];faces=[];colors=[]
    text_objects=[]
    for i,c in enumerate(canvases):
        col,row=i%cols,i//cols
        for points,color,z in c.shapes:
            offset=len(vertices)
            vertices.extend(((col*width+x-tw/2)*.01,(th/2-(row*height+y))*.01,z) for x,y in points)
            faces.append(tuple(range(offset,len(vertices))));colors.append(color)
    mesh=bpy.data.meshes.new('Native vector surface');mesh.from_pydata(vertices,[],faces);mesh.update()
    obj=bpy.data.objects.new('Procedural scene geometry',mesh);s.collection.objects.link(obj);obj['native_generated']=True
    mesh.materials.append(material());attribute=mesh.color_attributes.new(name='PlateColor',type='FLOAT_COLOR',domain='CORNER')
    buffer=array('f')
    for poly,c in zip(mesh.polygons,colors):
        if isinstance(c[0],(list,tuple)):
            for cc in c:buffer.extend((linear(cc[0]),linear(cc[1]),linear(cc[2]),cc[3] if len(cc)>3 else 1))
        else:buffer.extend((linear(c[0]),linear(c[1]),linear(c[2]),c[3] if len(c)>3 else 1)*poly.loop_total)
    attribute.data.foreach_set('color',buffer);mesh.update()
    for i,c in enumerate(canvases):
        for lab in c.labels:
            color=lab['color'];mname='Type '+''.join('%02x'%int(x) for x in color)
            mat=bpy.data.materials.get(mname)
            if mat is None:
                mat=bpy.data.materials.new(mname);mat.diffuse_color=(*map(linear,color),1);mat.use_nodes=True
                nd=mat.node_tree.nodes;nd.clear();em=nd.new('ShaderNodeEmission');em.inputs[0].default_value=(*map(linear,color),1);out=nd.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(em.outputs[0],out.inputs['Surface'])
            curve=bpy.data.curves.new('Native title '+lab['text'][:20],'FONT');curve.body=lab['text'];curve.size=lab['size']*.01
            curve.align_x=lab['align'];curve.align_y='CENTER';curve.space_character=1.1
            curve.resolution_u=6;curve.materials.append(mat)
            fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
            try:
                # Reuse the packed font when a saved scene is opened on another OS.
                font=next((f for f in bpy.data.fonts if f.name in ('DejaVu Sans Book','DejaVuSans.ttf') or f.filepath.replace('\\','/').endswith('/DejaVuSans.ttf')),None)
                curve.font=font or bpy.data.fonts.load(fontpath,check_existing=True)
            except RuntimeError:pass
            ob=bpy.data.objects.new('Title '+lab['text'][:20],curve);s.collection.objects.link(ob);ob['native_generated']=True
            ob.location=((i%cols*width+lab['x']-tw/2)*.01,(th/2-(i//cols*height+lab['y']))*.01,lab['z'])
            text_objects.append((i,ob))
    # Font curves are native objects, outside the Canvas polygon crop. Keep a
    # label only when its actual evaluated bounds fit its own image tile. This
    # prevents off-camera signs appearing inside a neighbouring atlas frame.
    bpy.context.view_layer.update()
    culled_labels=0
    for i,ob in text_objects:
        xmin=(i%cols*width-tw/2)*.01;xmax=xmin+width*.01
        ymax=(th/2-i//cols*height)*.01;ymin=ymax-height*.01
        xs=[ob.location.x+p[0] for p in ob.bound_box];ys=[ob.location.y+p[1] for p in ob.bound_box]
        ob.hide_render=min(xs)<xmin-1e-5 or max(xs)>xmax+1e-5 or min(ys)<ymin-1e-5 or max(ys)>ymax+1e-5
        culled_labels+=int(ob.hide_render)
    return {'polygons':len(faces),'vertices':len(vertices),'width':tw,'height':th,'cols':cols,'rows':rows,'culled_offscreen_labels':culled_labels}

def install_embedded(episode):
    """Called by trusted embedded text; imports source held inside this .blend."""
    package=types.ModuleType('stickman');package.__path__=[];sys.modules['stickman']=package
    for name in ['art','rig','world',f'ep{episode}']:
        key='stickman.'+name;m=types.ModuleType(key);m.__package__='stickman';sys.modules[key]=m
        exec(bpy.data.texts[f'source/stickman/{name}.py'].as_string(),m.__dict__)
    ep=sys.modules['stickman.ep'+episode]
    def update(scene):
        if getattr(update,'busy',False):return
        update.busy=True
        try:fill_scene([ep.frame(max(0,min(ep.DURATION-1/30,(scene.frame_current-1)/30)))])
        finally:update.busy=False
    update.native_stickman_handler=True
    for old in list(bpy.app.handlers.frame_change_post):
        if getattr(old,'native_stickman_handler',False):bpy.app.handlers.frame_change_post.remove(old)
    bpy.app.handlers.frame_change_post.append(update);update(bpy.context.scene)

