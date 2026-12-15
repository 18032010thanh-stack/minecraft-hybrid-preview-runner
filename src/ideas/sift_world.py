"""Native Blender Sift terrain reconstruction from observed reference landmarks.

Materials are targeted MIT assets from Mielon's The Sift 1.1.2. The geometry is
manually authored from the supplied view; the original save/seed is unavailable.
This file therefore emits a CANDIDATE scene, never an automatic fidelity pass.
"""
import math,random,json
from pathlib import Path
import bpy
from mathutils import Vector
from . import native as N
ASSETS=Path(__file__).resolve().parent/'assets'/'sift_1_1_2'


def tex_material(name,shade=1,transparent=False,frame=0,animated=False):
    key=f'Sift_{name}_{shade}_{frame if animated else 0}_{transparent}'
    if key in bpy.data.materials:return bpy.data.materials[key]
    mat=bpy.data.materials.new(key);mat.use_nodes=True;nodes=mat.node_tree.nodes;nodes.clear()
    tex=nodes.new('ShaderNodeTexImage');path=ASSETS/(name+'.png');tex.image=bpy.data.images.load(str(path),check_existing=True);tex.interpolation='Closest'
    coord=nodes.new('ShaderNodeTexCoord');mat.node_tree.links.new(coord.outputs['UV'],tex.inputs['Vector'])
    if animated:
        w,h=tex.image.size;count=h//w
        # Match resource-pack strip semantics without resampling/cropping files.
        transform=nodes.new('ShaderNodeVectorMath');transform.operation='MULTIPLY_ADD'
        transform.inputs[1].default_value=(1,1/count,1)
        transform.inputs[2].default_value=(0,(count-1-(frame%count))/count,0)
        mat.node_tree.links.new(coord.outputs['UV'],transform.inputs[0]);mat.node_tree.links.new(transform.outputs[0],tex.inputs['Vector'])
    emission=nodes.new('ShaderNodeEmission');emission.inputs[1].default_value=shade;mat.node_tree.links.new(tex.outputs['Color'],emission.inputs[0])
    output=nodes.new('ShaderNodeOutputMaterial')
    if transparent:
        trans=nodes.new('ShaderNodeBsdfTransparent');mix=nodes.new('ShaderNodeMixShader')
        mat.node_tree.links.new(tex.outputs['Alpha'],mix.inputs[0]);mat.node_tree.links.new(trans.outputs[0],mix.inputs[1]);mat.node_tree.links.new(emission.outputs[0],mix.inputs[2]);mat.node_tree.links.new(mix.outputs[0],output.inputs[0])
        mat.surface_render_method='DITHERED'
    else:mat.node_tree.links.new(emission.outputs[0],output.inputs[0])
    mat['source']='https://modrinth.com/mod/mielons-the-sift/version/XH0t8Qsq';mat['license']='MIT; Copyright (c) 2026 Mielon';return mat


class BlockMesh:
    def __init__(self):
        self.vertices=[];self.faces=[];self.mats=[];self.indices=[];self.uv=[];self.lookup={}
    def face(self,corners,mat,uv=None):
        key=mat.name
        if key not in self.lookup:self.lookup[key]=len(self.mats);self.mats.append(mat)
        off=len(self.vertices);self.vertices.extend(corners);self.faces.append(tuple(range(off,off+4)));self.indices.append(self.lookup[key]);self.uv.extend(uv or ((0,1),(1,1),(1,0),(0,0)))
    def cube(self,x,y,z,grass=True,visible=(True,True,True,True,True)):
        top=tex_material('siftslate_growth_top' if grass else 'siftslate',1)
        side=tex_material('siftslate_growth_side' if grass else 'siftslate',.79)
        side2=tex_material('siftslate_growth_side' if grass else 'siftslate',.67)
        # Unit block anchored at integer bottom. Bottom face is never visible.
        if visible[0]:self.face([(x,y,z+1),(x+1,y,z+1),(x+1,y+1,z+1),(x,y+1,z+1)],top)
        if visible[1]:self.face([(x,y,z+1),(x+1,y,z+1),(x+1,y,z),(x,y,z)],side)
        if visible[2]:self.face([(x+1,y,z+1),(x+1,y+1,z+1),(x+1,y+1,z),(x+1,y,z)],side2)
        if visible[3]:self.face([(x+1,y+1,z+1),(x,y+1,z+1),(x,y+1,z),(x+1,y+1,z)],side)
        if visible[4]:self.face([(x,y+1,z+1),(x,y,z+1),(x,y,z),(x,y+1,z)],side2)
    def finish(self,name):
        ob=N.mesh(name,self.vertices,self.faces,mats=self.mats,indices=self.indices)
        uv=ob.data.uv_layers.new(name='UVMap')
        for loop,coord in zip(uv.data,self.uv):loop.uv=coord
        return ob


def plant(mesh,x,y,z,kind='healthy_sculk_sprouts',scale=1,rotation=0):
    mat=tex_material(kind,1,True)
    for theta in (rotation,rotation+math.pi/2):
        a=Vector((math.cos(theta)*.5*scale,math.sin(theta)*.5*scale,0));p=Vector((x,y,z));up=Vector((0,0,scale))
        mesh.face([p-a+up,p+a+up,p+a,p-a],mat)


def terrain_height(x,y):
    """Visible terrace groups, not a random unrelated generated landscape."""
    pond=(-10<=x<=1 and -4<=y<=5)
    if pond:return 0
    value=1+max(0,math.floor((y-8)/7))
    # Left sloping escarpment reads across the upper left of the source frame.
    value+=max(0,int(11*(1-abs(x+16)/12)-max(0,20-y)*.34)) if x<-5 else 0
    if y>19:value+=max(0,int(3*math.sin(x*.18+1)))
    return max(1,value)


def build_pond_world(t=30.5,camera='pond'):
    scene=bpy.context.scene
    terrain=BlockMesh();rng=random.Random(1909);heights={}
    # No off-camera caves or hidden structures are built.
    for x in range(-27,24):
        for y in range(-11,43):heights[x,y]=terrain_height(x,y)
    for (x,y),h in heights.items():
        is_water=(-10<=x<=1 and -4<=y<=5)
        rim=(-11<=x<=2 and -5<=y<=6) and not is_water
        # Only the visible skin and exposed terrace sides are emitted.
        if not is_water:
            terrain.cube(x,y,h-1,not rim,(True,False,False,False,False))
            for dx,dy,side in ((0,-1,1),(1,0,2),(0,1,3),(-1,0,4)):
                neighbour=heights.get((x+dx,y+dy),0)
                for z in range(neighbour,h):
                    visible=[False]*5;visible[side]=True;terrain.cube(x,y,z,grass=(z==h-1 and not rim),visible=visible)
    # Three tall red rock landmarks, including squared cap silhouettes.
    for sx,sy,base,height,radius in ((-12,22,7,13,1),(-4,31,4,17,1),(8,29,4,12,1)):
        for z in range(base,base+height):
            extra=1 if z>=base+height-2 else 0
            for dx in range(-radius-extra,radius+extra+1):
                for dy in range(-radius-extra,radius+extra+1):
                    if abs(dx)+abs(dy)>radius+extra+1:continue
                    terrain.cube(sx+dx,sy+dy,z,grass=(z==base+height-1 and extra==1))
    terrain_ob=terrain.finish('SiftTerracesAndRedSpires')
    cyan_willow((-2,15,terrain_height(-2,15)),5)
    cyan_willow((-12,12,terrain_height(-12,12)),3)
    for position in ((-8,3,.9),(-1,9,terrain_height(-1,9)),(-4,14,terrain_height(-4,14))):import_blub(position,rotation=.5,scale=.75)
    # Rainbow surface is the author's animated Ichor tile, not a stock water shader.
    water=BlockMesh();m=tex_material('ichor_still',1,False,int(t*20),True)
    for x in range(-10,2):
        for y in range(-4,6):water.face([(x,y,.92),(x+1,y,.92),(x+1,y+1,.92),(x,y+1,.92)],m)
    water.finish('SiftRainbowPond')
    vegetation=BlockMesh()
    for (x,y),h in heights.items():
        if -12<=x<=3 and -6<=y<=7:continue
        if rng.random()<.43:plant(vegetation,x+.5,y+.5,h,'healthy_sculk_sprouts',rng.uniform(.65,1.15),rng.random()*math.pi)
    for x,y,kind in ((-7,-7,'sunburst_plant_1'),(-6,-6,'sunburst_plant_2'),(-4,-8,'sunburst_plant_3'),(0,9,'whisperbloom'),(1,9,'whisperbloom'),(5,3,'overgrown_chard'),(6,4,'overgrown_fronds')):
        plant(vegetation,x+.5,y+.5,heights.get((x,y),1),kind,1.4)
    vegetation.finish('SiftObservedVegetation')
    # Camera is actual Blender perspective; drawing overlays use camera projection.
    cam=scene.camera;cam.data.type='PERSP';cam.data.lens=25.5;cam.data.sensor_height=36;cam.data.sensor_fit='VERTICAL'
    cam.location=(11,-16,10.3);target=Vector((-3,6,5.4))
    if camera=='pond_close':cam.location=(9,-10,6.4);target=Vector((-2,5,4))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.clip_start=.05;cam.data.clip_end=500
    world=scene.world;world.use_nodes=True;nodes=world.node_tree.nodes;nodes.clear()
    coord=nodes.new('ShaderNodeTexCoord');sep=nodes.new('ShaderNodeSeparateXYZ');ramp=nodes.new('ShaderNodeValToRGB');bg=nodes.new('ShaderNodeBackground');out=nodes.new('ShaderNodeOutputWorld')
    world.node_tree.links.new(coord.outputs['Normal'],sep.inputs[0]);world.node_tree.links.new(sep.outputs['Z'],ramp.inputs[0])
    ramp.color_ramp.elements[0].position=0;ramp.color_ramp.elements[0].color=(*(N.linear(v) for v in (235,185,220)),1)
    ramp.color_ramp.elements[1].position=.85;ramp.color_ramp.elements[1].color=(*(N.linear(v) for v in (130,223,225)),1)
    world.node_tree.links.new(ramp.outputs[0],bg.inputs[0]);world.node_tree.links.new(bg.outputs[0],out.inputs[0])
    scene['world_provenance']='Manual source-view landmark reconstruction; exact seed/save absent'
    scene['world_fidelity']='CANDIDATE_NOT_APPROVED'
    return scene


def project_drawing_to_camera(obj,width=1080,height=1920,depth=.8):
    """Keep the same native vector pixels over an actual perspective world."""
    scene=bpy.context.scene;scene.view_layers[0].update();camera=scene.camera
    frame=camera.data.view_frame(scene=scene)
    half_width=max(abs(v.x/v.z) for v in frame)*depth;half_height=max(abs(v.y/v.z) for v in frame)*depth
    # Input drawing vertex coordinates use width/100 and height/100 units.
    for vert in obj.data.vertices:
        nx=vert.co.x/(width/200);ny=vert.co.y/(height/200)
        relative_depth=depth-(vert.co.z-2)*.0001
        vert.co=(nx*half_width*(relative_depth/depth),ny*half_height*(relative_depth/depth),-relative_depth)
    obj.matrix_world=camera.matrix_world.copy();obj.data.update()
    return obj


def import_blub(location,rotation=0,scale=1):
    """Import the MIT mod's existing cuboid model and its real UV atlas."""
    from mathutils import Euler
    data=json.loads((ASSETS/'blub.geo.json').read_text())['minecraft:geometry'][0]
    tw=data['description']['texture_width'];th=data['description']['texture_height']
    material=tex_material('blub',1,True)
    root=bpy.data.objects.new('BlubAssetRoot',None);bpy.context.scene.collection.objects.link(root)
    root.location=location;root.rotation_euler[2]=rotation;root.scale=(scale,)*3;nodes={}
    cv=lambda p:Vector((p[0]/16,-p[2]/16,p[1]/16))
    for bone in data['bones']:
        pivot=Vector(bone.get('pivot',(0,0,0)));node=bpy.data.objects.new('Blub_'+bone['name'],None);bpy.context.scene.collection.objects.link(node)
        parent=nodes.get(bone.get('parent'));node.parent=parent or root
        parentpivot=Vector(next((b.get('pivot',(0,0,0)) for b in data['bones'] if b['name']==bone.get('parent')),(0,0,0))) if parent else Vector((0,0,0))
        node.location=cv(pivot-parentpivot);nodes[bone['name']]=node
        for number,cube in enumerate(bone.get('cubes',[])):
            ox,oy,oz=cube['origin'];dx,dy,dz=cube['size'];cp=Vector(cube.get('pivot',pivot));r=cube.get('rotation',(0,0,0));mat=Euler(tuple(math.radians(v) for v in r),'XYZ').to_matrix()
            points=[(ox,oy,oz),(ox+dx,oy,oz),(ox+dx,oy+dy,oz),(ox,oy+dy,oz),(ox,oy,oz+dz),(ox+dx,oy,oz+dz),(ox+dx,oy+dy,oz+dz),(ox,oy+dy,oz+dz)]
            verts=[cv(mat@(Vector(p)-cp)+cp-pivot) for p in points]
            faces=[(0,1,2,3),(5,4,7,6),(4,0,3,7),(1,5,6,2),(3,2,6,7),(4,5,1,0)]
            u,v=cube['uv'];rects=[(u+dz,v+dz,dx,dy),(u+dz+dx+dz,v+dz,dx,dy),(u,v+dz,dz,dy),(u+dz+dx,v+dz,dz,dy),(u+dz,v,dx,dz),(u+dz+dx,v,dx,dz)]
            ob=N.mesh(f'Blub_{bone["name"]}_{number}',verts,faces,mats=[material]);ob.parent=node
            uv=ob.data.uv_layers.new(name='UVMap')
            coords=[]
            for x,y,w,h in rects:coords.extend(((x/tw,1-(y+h)/th),((x+w)/tw,1-(y+h)/th),((x+w)/tw,1-y/th),(x/tw,1-y/th)))
            for loop,coord in zip(uv.data,coords):loop.uv=coord
    root['asset_provenance']='Mielon The Sift1.1.2 original geo JSON; MIT notice included';return root


def cyan_willow(location=(0,13,3),height=6):
    """Native trunk and cyan foliage cluster using actual mod textures."""
    x,y,z=location;parts=BlockMesh()
    leaf=tex_material('overgrown_willow_foliage',1,True);trunk=tex_material('overgrown_willow_log',.8)
    def solid(x,y,z,mat):
        parts.face([(x,y,z+1),(x+1,y,z+1),(x+1,y+1,z+1),(x,y+1,z+1)],mat)
        parts.face([(x,y,z+1),(x+1,y,z+1),(x+1,y,z),(x,y,z)],mat)
        parts.face([(x+1,y,z+1),(x+1,y+1,z+1),(x+1,y+1,z),(x+1,y,z)],mat)
        parts.face([(x+1,y+1,z+1),(x,y+1,z+1),(x,y+1,z),(x+1,y+1,z)],mat)
        parts.face([(x,y+1,z+1),(x,y,z+1),(x,y,z),(x,y+1,z)],mat)
    for k in range(height):solid(x,y,z+k,trunk)
    for k in range(height-2,height+3):
        r=2 if k<height+1 else 1
        for dx in range(-r,r+1):
            for dy in range(-r,r+1):
                if abs(dx)+abs(dy)>r+1:continue
                solid(x+dx,y+dy,z+k,leaf)
    for dx,dy,length in ((-2,0,4),(-1,-2,3),(1,-2,3),(2,0,4),(0,2,3)):
        for k in range(length):plant(parts,x+dx+.5,y+dy+.5,z+height-2-k,'overgrown_willow_vines',1)
    return parts.finish('CyanWillow')
