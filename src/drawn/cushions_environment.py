"""VIDEO01 native Minecraft environment with an independent native drawing layer.

The reconstructed environment is genuine textured 3D geometry.  It reads only
CC0 candidate block textures and native vector control data, never video frames.
No scene is declared likeness-approved merely because this builder succeeds.
"""
from pathlib import Path
import math
import random

import bpy
from mathutils import Vector

from src.standalone.production import reset,cube,block,texture,camera,area,solid,ink,draw_contours,MISSING,linear

ROOT=Path(__file__).resolve().parents[2]
TEX=ROOT/'assets'/'textureless'/'assets'/'minecraft'/'textures'/'block'


def tint_texture(name,color=(1,1,1)):
    m=texture(name)
    multiply=next(n for n in m.node_tree.nodes if n.type=='MIX_RGB')
    multiply.inputs[2].default_value=(*color,1)
    return m


def setup_sky():
    s=bpy.context.scene;s.world.use_nodes=True
    ns=s.world.node_tree.nodes;ns.clear();links=s.world.node_tree.links
    coord=ns.new('ShaderNodeTexCoord');sep=ns.new('ShaderNodeSeparateXYZ');links.new(coord.outputs['Normal'],sep.inputs[0])
    base=ns.new('ShaderNodeValToRGB')
    base.color_ramp.elements[0].position=0
    base.color_ramp.elements[0].color=(.55,.67,.81,1)
    base.color_ramp.elements[1].position=1
    base.color_ramp.elements[1].color=(.12,.29,.53,1)
    links.new(sep.outputs['Z'],base.inputs[0])
    stretch=ns.new('ShaderNodeVectorMath');stretch.operation='MULTIPLY';stretch.inputs[1].default_value=(3,3,6)
    links.new(coord.outputs['Normal'],stretch.inputs[0])
    noise=ns.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=3.2;noise.inputs['Detail'].default_value=4;noise.inputs['Roughness'].default_value=.65
    links.new(stretch.outputs[0],noise.inputs['Vector'])
    cloud=ns.new('ShaderNodeValToRGB');cloud.color_ramp.elements[0].position=.48;cloud.color_ramp.elements[0].color=(0,0,0,1)
    cloud.color_ramp.elements[1].position=.62;cloud.color_ramp.elements[1].color=(.94,.94,.94,1)
    links.new(noise.outputs['Fac'],cloud.inputs[0])
    mix=ns.new('ShaderNodeMixRGB');links.new(cloud.outputs[0],mix.inputs[0]);links.new(base.outputs[0],mix.inputs[1]);mix.inputs[2].default_value=(.95,.92,.88,1)
    bg=ns.new('ShaderNodeBackground');bg.inputs['Strength'].default_value=.65;links.new(mix.outputs[0],bg.inputs['Color'])
    out=ns.new('ShaderNodeOutputWorld');links.new(bg.outputs[0],out.inputs[0])
    sun=bpy.data.lights.new('Warm_reference_sun','SUN');sun.energy=2.8;sun.angle=math.radians(3.8);sun.color=(1,.93,.79)
    o=bpy.data.objects.new(sun.name,sun);s.collection.objects.link(o);o.rotation_euler=(math.radians(34),math.radians(-22),math.radians(-40))
    area('Sky_fill',(-4,-3,12),500,15,(.72,.84,1),(0,5,0))


def red_cushion_material():
    m=bpy.data.materials.new('Authored_red_cushion_pixel_variation');m.use_nodes=True
    ns=m.node_tree.nodes;p=ns.get('Principled BSDF');p.inputs['Roughness'].default_value=.9;p.inputs['Specular IOR Level'].default_value=.08
    uv=ns.new('ShaderNodeTexCoord');scale=ns.new('ShaderNodeVectorMath');scale.operation='SCALE';scale.inputs[3].default_value=16
    m.node_tree.links.new(uv.outputs['UV'],scale.inputs[0])
    floor=ns.new('ShaderNodeVectorMath');floor.operation='FLOOR';m.node_tree.links.new(scale.outputs[0],floor.inputs[0])
    rand=ns.new('ShaderNodeTexWhiteNoise');rand.noise_dimensions='3D';m.node_tree.links.new(floor.outputs[0],rand.inputs[0])
    ramp=ns.new('ShaderNodeValToRGB');ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
    colors=[(209,36,24),(224,43,27),(234,48,29),(215,39,26)]
    for i,col in enumerate(colors):
        e=ramp.color_ramp.elements[0] if i==0 else ramp.color_ramp.elements.new(i/4)
        e.color=tuple(linear(v) for v in col)+(1,)
    ramp.color_ramp.interpolation='CONSTANT';m.node_tree.links.new(rand.outputs['Value'],ramp.inputs[0]);m.node_tree.links.new(ramp.outputs[0],p.inputs['Base Color'])
    m.node_tree.links.new(ramp.outputs[0],p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=.04
    m['provenance']='Authored simple native shader; no licensed red_wool texture available; pattern not likeness-approved'
    return m


def surface_mesh(name,faces,materials):
    """Batched visible block faces; repeated UVs retain block-size pixel pattern."""
    vertices=[];polys=[];mi=[]
    for points,index in faces:
        start=len(vertices);vertices.extend(points);polys.append(tuple(range(start,start+len(points))));mi.append(index)
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],polys);mesh.update()
    for m in materials:mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',mi)
    uv=mesh.uv_layers.new(name='BlockPixelUV')
    for p in mesh.polygons:
        for li,co in zip(p.loop_indices,[(0,0),(1,0),(1,1),(0,1)]):uv.data[li].uv=co
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj);return obj


def terrain(xrange,yrange,height_fn,name='Terrain'):
    top=tint_texture('grass_block_top',(1.05,1.40,.32));side=texture('grass_block_side');dirt=texture('dirt')
    faces=[];heights={}
    for x in xrange:
        for y in yrange:heights[x,y]=height_fn(x,y)
    for (x,y),z in heights.items():
        faces.append(([(x,y,z),(x+1,y,z),(x+1,y+1,z),(x,y+1,z)],0))
        for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
            lower=heights.get((x+dx,y+dy),z-1)
            for k in range(int(math.floor(lower)),int(math.floor(z))):
                zz=max(lower,k);upper=min(z,k+1)
                if upper<=zz:continue
                if dx==1:p=[(x+1,y,zz),(x+1,y+1,zz),(x+1,y+1,upper),(x+1,y,upper)]
                elif dx==-1:p=[(x,y+1,zz),(x,y,zz),(x,y,upper),(x,y+1,upper)]
                elif dy==1:p=[(x+1,y+1,zz),(x,y+1,zz),(x,y+1,upper),(x+1,y+1,upper)]
                else:p=[(x,y,zz),(x+1,y,zz),(x+1,y,upper),(x,y,upper)]
                faces.append((p,1 if upper==z else 2))
    surface_mesh(name,faces,[top,side,dirt]);return heights


def alpha_material(name,tint=(1,1,1)):
    key='Alpha_'+name
    if key in bpy.data.materials:return bpy.data.materials[key]
    path=TEX/(name+'.png')
    if not path.exists():raise FileNotFoundError(path)
    m=bpy.data.materials.new(key);m.use_nodes=True;ns=m.node_tree.nodes;p=ns.get('Principled BSDF')
    tex=ns.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(path),check_existing=True);tex.interpolation='Closest'
    mul=ns.new('ShaderNodeMixRGB');mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1;mul.inputs[2].default_value=(*tint,1)
    m.node_tree.links.new(tex.outputs['Color'],mul.inputs[1]);m.node_tree.links.new(mul.outputs[0],p.inputs['Base Color']);m.node_tree.links.new(tex.outputs['Alpha'],p.inputs['Alpha'])
    p.inputs['Roughness'].default_value=1;p.inputs['Specular IOR Level'].default_value=0
    m.node_tree.links.new(mul.outputs[0],p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=.12
    m.surface_render_method='DITHERED';return m


def grasses(heights,exclude=lambda x,y:False,count=900,seed=16):
    rng=random.Random(seed);locations=list(heights);faces=[]
    mat=alpha_material('grass',(1.15,1.55,.43))
    for i in range(count):
        x,y=rng.choice(locations)
        if exclude(x,y):continue
        z=heights[x,y];x+=rng.random();y+=rng.random();h=rng.uniform(.58,1.15);w=h*.80
        for a in [math.pi/4,-math.pi/4]:
            dx=math.cos(a)*w/2;dy=math.sin(a)*w/2
            faces.append(([(x-dx,y-dy,z),(x+dx,y+dy,z),(x+dx,y+dy,z+h),(x-dx,y-dy,z+h)],0))
    surface_mesh('Native_grass_cards',faces,[mat])


def tree(x,y,z=0,kind='oak',height=4):
    for k in range(height):block(kind+'_log',(x,y,z+k+.5))
    leaf=tint_texture(kind+'_leaves',(1.02,1.5,.53))
    rng=random.Random(int(x*71+y*103))
    for dx in range(-2,3):
        for dy in range(-2,3):
            for dz in [height-1,height,height+1]:
                if abs(dx)+abs(dy)<4 and not (dz==height+1 and abs(dx)+abs(dy)>2) and rng.random()>.13:
                    cube('Leaves',(x+dx,y+dy,z+dz+.5),(1,1,1),leaf)


def meadow(f,red,frontal=False):
    def h(x,y):
        if y<27:return 0
        return max(0,int(3.8*math.exp(-((x+2)/17)**2-((y-40)/11)**2)+1.7*math.exp(-((x-20)/9)**2-((y-34)/15)**2)))
    heights=terrain(range(-28,31),range(-15,55),h,'Meadow_visible_block_faces')
    grasses(heights,lambda x,y:abs(x)<3.2 and y<30,1300)
    for i in range(15):cube('Red_cushion_'+str(i),(0,i*3.3,.15),(1.8,1.4,.30),red)
    for x,y in [(-16,48),(20,45),(-22,42)]:tree(x,y,h(x,y),height=3)
    if frontal:
        q=(f-214)/28
        cy=-5.6+q*2.4
        camera((0,cy,1.6),(0,32,1.15),lens=35,shift_y=0)
    else:
        q=min(1,f/66)
        x=-3.5-2.5*q;y=-4.8-1.2*q;z=2.2-.50*q
        yaw=.1+.35*q;target=(x+yaw*30,y+30,z-2.8)
        camera((x,y,z),target,lens=28-8*q,shift_y=0)


def bridge(f,red):
    shot=0 if f<94 else 1 if f<120 else 2
    shift=(f-[67,94,120][shot])*.055
    def h(x,y):
        if y<0:return -5+int(1.4*math.sin(x*.13+1)**2)
        return -4+int(4.2*math.exp(-((x+10-shot*5)/16)**2-((y-12)/12)**2)+1.7*math.exp(-((x-12)/9)**2-((y-18)/12)**2))
    heights=terrain(range(-31,33),range(-5,38),h,'Valley_terraces')
    grasses(heights,lambda x,y:abs(y)<2,1400,seed=52+shot)
    cobble=texture('cobblestone')
    for x in range(-30,31):cube('Bridge_block',(x,0,-.5),(1,1,1),cobble)
    cube('Rider_red_cushion',(shift,0,.11),(.87,1,.22),red)
    for x,y in [(-20,24),(20,30),(-26,28)]:tree(x,y,h(x,y),height=3)
    # Calibrated control anchors at source frame94: cushion x~389..690,
    # front edge y~1310; character itself stays an exact camera-space drawing.
    camera((shift,-3.5,.99),(shift,0,.67),lens=35,shift_y=.100)


def water_material():
    m=bpy.data.materials.new('Native_reflective_water');m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.09,.22,.30,1)
    p.inputs['Roughness'].default_value=.07;p.inputs['Metallic'].default_value=.45;p.inputs['IOR'].default_value=1.333
    n=m.node_tree.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=2;n.inputs['Detail'].default_value=3
    b=m.node_tree.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.19;b.inputs['Distance'].default_value=.075
    m.node_tree.links.new(n.outputs['Fac'],b.inputs['Height']);m.node_tree.links.new(b.outputs['Normal'],p.inputs['Normal'])
    return m


def coast(f,red):
    sand=texture('sand');water=water_material();cobble=texture('cobblestone')
    cube('Water',(0,16,-2.1),(160,180,.1),water)
    for x in range(-10,11):
        for y in range(-9,-2):cube('Sand_shore',(x,y,-2.4),(1,1,1),sand)
    for x in range(-23,25):
        cube('Bridge_block',(x,0,.0),(1,1,1),cobble)
        if x%3==0:cube('Red_bridge_pad',(x,0,.60),(1,1,.20),red)
    heights=terrain(range(-35,-15),range(12,32),lambda x,y:-1+int(1.8*math.exp(-((x+25)/8)**2-((y-22)/12)**2)),'Coast_wooded_island')
    for x,y in [(-22,17),(-25,20),(-30,23),(-18,25)]:tree(x,y,heights.get((x,y),0),'birch',4)
    for x in range(10,27):
        for y in range(15,29):
            z=-1+int(3*math.exp(-((x-18)/6)**2-((y-21)/6)**2));cube('Sand_dune',(x,y,z-.5),(1,1,1),sand)
    if f<161:
        camera((5,-5.5,2.2),(-8,10,.0),lens=22,shift_y=0)
    else:
        camera((0,-12,-.65),(0,12,2.4),lens=28,shift_y=0)
        # Visible sun is native emissive geometry, aligned with this source shot.
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=2.4,location=(0,72,40))
        ob=bpy.context.object;ob.name='Visible_sun_disk';ob.data.materials.append(ink((255,250,238),'Sun_disk_emission'))


def house(f,red):
    heights=terrain(range(-15,15),range(-15,15),lambda x,y:0,'House_meadow')
    grasses(heights,lambda x,y:abs(x)<6 and y<3,370,seed=9)
    planks=texture('oak_planks');logs=texture('oak_log');cobble=texture('cobblestone')
    for x in range(-3,4):
        for z in range(3):
            if x==0 and z<2:continue
            if x in (-2,2) and z==1:continue
            cube('Facade_oak',(x,0,z+.5),(1,.45,1),logs if x in (-3,-1,1,3) else planks)
    for x in range(-4,5):
        top=3.15+(4-abs(x))*.46
        cube('Cobble_gable_step',(x,-.03,top),(1,.95,.9),cobble)
        if abs(x)<4:cube('Gable_fill',(x,.17,(top+2.5)/2),(1,.35,max(.25,top-2.5)),planks)
    # Only the visible side wall and doorway interior are modelled.
    for y in range(1,4):
        for z in range(3):cube('Visible_side_oak',(-3,y,z+.5),(.9,1,1),logs if y==3 else planks)
    glass=solid((100,118,119),'Window_glass_candidate')
    for x in [-2,2]:
        cube('Window_glass',(x,-.02,1.52),(.85,.08,.88),glass)
        for dx in [-.47,.47]:cube('Window_frame',(x+dx,-.08,1.52),(.08,.09,1.0),planks)
        cube('Window_sill',(x,-.16,1.03),(1.1,.3,.12),planks)
        cube('Window_glint',(x+.23,-.08,1.26),(.12,.02,.09),ink((217,228,223)))
    cube('Doorway_dark',(0,.50,1),(.98,.06,2),solid((40,31,20)))
    for x in [-.5,.5]:cube('Door_post',(x,-.13,1.15),(.12,.20,2.3),logs)
    hinge=bpy.data.objects.new('Oak_door_hinge',None);bpy.context.collection.objects.link(hinge);hinge.location=(-.5,-.25,0)
    parts=[]
    parts.append(cube('Door_lower',(.50,0,.51),(1,.11,1.02),planks))
    for x,z,sx,sz in [(.05,1.5,.10,1),(.95,1.5,.10,1),(.50,1.96,.9,.09),(.50,1.01,.9,.10),(.50,1.5,.08,.85),(.50,1.5,.9,.08)]:parts.append(cube('Door_window_lattice',(x,0,z),(sx,.11,sz),planks))
    parts.append(cube('Door_handle',(.84,-.08,.88),(.12,.08,.12),solid((134,129,108))))
    for p in parts:p.parent=hinge
    opened=0 if f<197 else min(1,(f-197)/6)
    if f>=242:opened=1
    hinge.rotation_euler.z=math.radians(82)*opened
    # Paired wall torches are true mesh props with emissive yellow heads.
    for x in [-.91,.91]:
        o=cube('Torch_stick',(x,-.35,1.55),(.10,.10,.51),texture('oak_log'));o.rotation_euler.x=math.radians(-22)
        cube('Torch_flame',(x,-.45,1.81),(.14,.14,.22),ink((255,245,154)))
    cube('Entrance_red_cushion',(-.4,-2.15,.14),(1.2,1.1,.28),red)
    cube('Visible_doorstep',(0,.20,-.07),(1,1,.14),cobble)
    camera((-3.45,-5.1,2.75),(.2,.0,1.65),lens=27.5,shift_y=0)


def build(video_id=1,t=0,ctx=None):
    if video_id!=1:raise ValueError('Cushions builder is VIDEO01 only')
    ctx=ctx or {};f=int(ctx.get('frame',round(t*30)));s=reset(ctx);setup_sky();red=red_cushion_material()
    if f<67:meadow(f,red)
    elif f<134:bridge(f,red)
    elif f<187:coast(f,red)
    elif f<214 or f>=242:house(f,red)
    else:meadow(f,red,True)
    source=ROOT/'src'/'drawn'/'data'/'video01'/f'{f:06d}.json.gz'
    if source.exists():draw_contours(source,.4)
    elif f!=0:s['unresolved_drawing_frame']=f
    s.frame_set(f+1);s['video_id']=1;s['source_frame']=f
    s['status']='NATIVE_3D_CANDIDATE_NOT_FIDELITY_APPROVED';s['missing_asset_names']=','.join(sorted(MISSING))
    s['asset_license']='Textureless CC0 candidate; original red procedural shader; see ASSET_REGISTRY'
    s['reference_environment_kind']='Minecraft 3D with native drawn character overlay'
    return s
