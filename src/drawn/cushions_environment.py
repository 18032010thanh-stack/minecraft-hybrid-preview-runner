"""VIDEO01 native Minecraft environment with an independent native drawing layer.

The reconstructed environment is genuine textured 3D geometry.  It reads only
CC0 candidate block textures and native vector control data, never video frames.
No scene is declared likeness-approved merely because this builder succeeds.
"""
from pathlib import Path
import math
import random
import json

import bpy
from mathutils import Vector,Matrix

from src.standalone.production import reset,cube,block,texture,camera,area,solid,ink,draw_contours,MISSING,linear

ROOT=Path(__file__).resolve().parents[2]
TEX=ROOT/'assets'/'textureless'/'assets'/'minecraft'/'textures'/'block'


def tint_texture(name,color=(1,1,1)):
    m=texture(name)
    multiply=next(n for n in m.node_tree.nodes if n.type=='MIX_RGB')
    multiply.inputs[2].default_value=(*color,1)
    return m


def setup_sky(frame=94):
    s=bpy.context.scene;s.world.use_nodes=True
    ns=s.world.node_tree.nodes;ns.clear();links=s.world.node_tree.links
    coord=ns.new('ShaderNodeTexCoord');sep=ns.new('ShaderNodeSeparateXYZ');links.new(coord.outputs['Normal'],sep.inputs[0])
    altitude=ns.new('ShaderNodeMath');altitude.operation='ABSOLUTE';links.new(sep.outputs['Z'],altitude.inputs[0])
    overcast=max(0,min(1,(34-frame)/15)) if frame<67 else 0
    base=ns.new('ShaderNodeValToRGB')
    base.color_ramp.elements[0].position=0
    base.color_ramp.elements[0].color=tuple(linear(v) for v in (205,222,238))+(1,)
    base.color_ramp.elements[1].position=.65
    blue=tuple((1-overcast)*a+overcast*b for a,b in zip((83,137,194),(149,169,193)))
    base.color_ramp.elements[1].color=tuple(linear(v) for v in blue)+(1,)
    links.new(altitude.outputs[0],base.inputs[0])
    limit=ns.new('ShaderNodeMath');limit.operation='MAXIMUM';limit.inputs[1].default_value=.08;links.new(altitude.outputs[0],limit.inputs[0])
    inverse=ns.new('ShaderNodeMath');inverse.operation='DIVIDE';inverse.inputs[0].default_value=1;links.new(limit.outputs[0],inverse.inputs[1])
    stretch=ns.new('ShaderNodeVectorMath');stretch.operation='SCALE';links.new(coord.outputs['Normal'],stretch.inputs[0]);links.new(inverse.outputs[0],stretch.inputs[3])
    plane=ns.new('ShaderNodeVectorMath');plane.operation='MULTIPLY';plane.inputs[1].default_value=(1,1,0);links.new(stretch.outputs[0],plane.inputs[0])
    noise=ns.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.45;noise.inputs['Detail'].default_value=2.0;noise.inputs['Roughness'].default_value=.52
    links.new(plane.outputs[0],noise.inputs['Vector'])
    cloud=ns.new('ShaderNodeValToRGB');cloud.color_ramp.elements[0].position=.39 if overcast>.5 else .49;cloud.color_ramp.elements[0].color=(0,0,0,1)
    cloud.color_ramp.elements[1].position=.61 if overcast>.5 else .66;cloud.color_ramp.elements[1].color=(1,1,1,1)
    links.new(noise.outputs['Fac'],cloud.inputs[0])
    band=ns.new('ShaderNodeMapRange');band.inputs['From Min'].default_value=0;band.inputs['From Max'].default_value=.9;band.inputs['To Min'].default_value=1;band.inputs['To Max'].default_value=.9 if overcast>.5 else .1;links.new(altitude.outputs[0],band.inputs[0])
    amount=ns.new('ShaderNodeMath');amount.operation='MULTIPLY';links.new(cloud.outputs[0],amount.inputs[0]);links.new(band.outputs[0],amount.inputs[1])
    mix=ns.new('ShaderNodeMixRGB');links.new(amount.outputs[0],mix.inputs[0]);links.new(base.outputs[0],mix.inputs[1])
    c=tuple((1-overcast)*a+overcast*b for a,b in zip((242,242,244),(195,194,203)));mix.inputs[2].default_value=tuple(linear(v) for v in c)+(1,)
    bg=ns.new('ShaderNodeBackground');bg.inputs['Strength'].default_value=1;links.new(mix.outputs[0],bg.inputs['Color'])
    sky_path=ROOT/'assets'/'sky'/'kloofendal_48d_partly_cloudy_puresky_2k.hdr'
    if sky_path.exists():
        env=ns.new('ShaderNodeTexEnvironment');env.image=bpy.data.images.load(str(sky_path),check_existing=True)
        channels=ns.new('ShaderNodeSeparateColor');channels.mode='RGB';links.new(env.outputs['Color'],channels.inputs[0])
        difference=ns.new('ShaderNodeMath');difference.operation='SUBTRACT';links.new(channels.outputs[2],difference.inputs[0]);links.new(channels.outputs[0],difference.inputs[1])
        gain=ns.new('ShaderNodeMath');gain.operation='MULTIPLY';gain.inputs[1].default_value=.25;links.new(difference.outputs[0],gain.inputs[0])
        red=ns.new('ShaderNodeMath');red.operation='SUBTRACT';links.new(channels.outputs[0],red.inputs[0]);links.new(gain.outputs[0],red.inputs[1])
        combine=ns.new('ShaderNodeCombineColor');combine.mode='RGB';links.new(red.outputs[0],combine.inputs[0]);links.new(channels.outputs[1],combine.inputs[1]);links.new(channels.outputs[2],combine.inputs[2])
        links.new(combine.outputs[0],bg.inputs['Color'])
        s['sky_asset']='Poly Haven Kloofendal48d partly cloudy pure sky CC0 candidate; source cloud likeness unapproved'
    out=ns.new('ShaderNodeOutputWorld');links.new(bg.outputs[0],out.inputs[0])
    sun=bpy.data.lights.new('Warm_reference_sun','SUN');sun.energy=5.0;sun.angle=math.radians(1.5);sun.color=(1,.94,.84)
    o=bpy.data.objects.new(sun.name,sun);s.collection.objects.link(o)
    direction=(-.1,-.7,-.9) if 161<=frame<187 else (-.4,.75,-.75)
    o.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler()
    area('Sky_fill',(-4,-3,12),70,20,(.72,.84,1),(0,5,0))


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
        if y<0:return 0 if frontal else -4
        if frontal and 20<=y<65 and abs(x)>=2:return 2 if y>38 else 0
        if y<80:return 0
        return max(0,int(6.0*math.exp(-((x-4)/28)**2-((y-118)/23)**2)+2.0*math.exp(-((x+22)/17)**2-((y-109)/17)**2)))
    heights=terrain(range(-40,41),range(-8,155),h,'Meadow_visible_block_faces')
    grasses(heights,lambda x,y:y<15 or abs(x)<2.1,3200)
    if not frontal:
        bpy.data.objects['Meadow_visible_block_faces'].location.y=-.5
        bpy.data.objects['Native_grass_cards'].location.y=-.5
    step=6.039513 if frontal else 4.188691
    for i in range(16):cube('Red_cushion_'+str(i),(0,i*step,.125),(1,1,.25),red)
    for x,y in [(-23,117),(18,128),(-30,135),(30,114)]:tree(x,y,h(x,y),height=3)
    if frontal:
        data=json.loads((ROOT/'src'/'drawn'/'data'/'video01_camera_keys.json').read_text())['frontal']
        rot=Matrix(data['rotation']);pos=Vector(data['location'])
        cam=camera(pos,pos+rot@Vector((0,0,-30)),lens=data['lens'],shift_y=0);cam.rotation_euler=rot.to_euler()
        # Foreground is a separate near-camera drawing layer; physical DOF on
        # this camera would blur it incorrectly. Distance haze handles depth.
        cam.data.dof.use_dof=False
    else:
        keys=json.loads((ROOT/'src'/'drawn'/'data'/'video01_camera_keys.json').read_text())['keys']
        left,right=keys[0],keys[-1]
        for a,b in zip(keys,keys[1:]):
            if a['frame']<=f<=b['frame']:left,right=a,b;break
        q=max(0,min(1,(f-left['frame'])/max(1,right['frame']-left['frame'])))
        pos=Vector(left['location']).lerp(Vector(right['location']),q)
        rot=Matrix(left['rotation']).to_quaternion().slerp(Matrix(right['rotation']).to_quaternion(),q)
        lens=left['lens']*(1-q)+right['lens']*q
        cam=camera(pos,pos+rot@Vector((0,0,-30)),lens=lens,shift_y=0);cam.rotation_euler=rot.to_euler()
        cam.data.dof.use_dof=False


def reference_cobble_bridge(shift):
    """Closed 3D beam with 16×16 editable face cells, no raster source plate.

    Only one cobble block's face pattern was measured from the user reference.
    The same small pattern repeats on real cube geometry.  Rights provenance is
    REFERENCE_DERIVED_RECONSTRUCTION, explicitly distinct from the CC0 pack.
    """
    data=json.loads((ROOT/'src'/'drawn'/'data'/'cobble_reference_cells.json').read_text())
    front=data['rgb_rows_top_to_bottom'];top=data['rgb_top_rows_front_to_back']
    m=bpy.data.materials.new('Reference_derived_cobble_color_cells');m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=1;p.inputs['Specular IOR Level'].default_value=0
    attr=m.node_tree.nodes.new('ShaderNodeVertexColor');attr.layer_name='BlockCellColor'
    m.node_tree.links.new(attr.outputs['Color'],p.inputs['Base Color']);m.node_tree.links.new(attr.outputs['Color'],p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=.035
    m['provenance']='REFERENCE_DERIVED_RECONSTRUCTION; native 3D block face cells; no game texture download'
    vertices=[];polys=[];colors=[]
    def face(points,rgb):
        n=len(vertices);vertices.extend(points);polys.append(tuple(range(n,n+4)))
        color=tuple(min(1,linear(rgb[k])/(1.18*(1,.94,.84)[k])) for k in range(3))+(1,)
        colors.extend([color]*4)
    for x in range(math.floor(shift)-5,math.floor(shift)+6):
        for j in range(16):
            for i in range(16):
                x0=x-.5+i/16;x1=x0+1/16;z0=-j/16;z1=z0-1/16;y0=-.5+j/16;y1=y0+1/16
                face([(x0,-.5,z1),(x1,-.5,z1),(x1,-.5,z0),(x0,-.5,z0)],front[j][i])
                face([(x0,y0,0),(x1,y0,0),(x1,y1,0),(x0,y1,0)],top[j][i])
        # The rear/bottom/end faces close the volume and cast proper shadows.
        c=(193,178,158)
        face([(x-.5,.5,-1),(x+.5,.5,-1),(x+.5,-.5,-1),(x-.5,-.5,-1)],c)
        face([(x+.5,.5,-1),(x-.5,.5,-1),(x-.5,.5,0),(x+.5,.5,0)],c)
        if x==math.floor(shift)-5:face([(x-.5,.5,-1),(x-.5,-.5,-1),(x-.5,-.5,0),(x-.5,.5,0)],c)
        if x==math.floor(shift)+5:face([(x+.5,-.5,-1),(x+.5,.5,-1),(x+.5,.5,0),(x+.5,-.5,0)],c)
    mesh=bpy.data.meshes.new('Native_cobble_16px_block_geometry');mesh.from_pydata(vertices,[],polys);mesh.update();mesh.materials.append(m)
    attribute=mesh.color_attributes.new(name='BlockCellColor',type='FLOAT_COLOR',domain='CORNER')
    attribute.data.foreach_set('color',[v for c in colors for v in c])
    ob=bpy.data.objects.new(mesh.name,mesh);bpy.context.collection.objects.link(ob)
    return ob


def bridge(f,red):
    shot=0 if f<94 else 1 if f<120 else 2
    # The source holds each environment pose for two frames, then advances by
    # whole block intervals (the repeating bridge texture retains its phase).
    # Three units per hold is a candidate inferred from cliff feature travel.
    shift=3*math.floor((f-94)/2)
    def h(x,y):
        if x>8:
            if y<3:return -1
            return -1+int(2.6*math.exp(-((x-20)/22)**2-((y-10)/12)**2))
        if y<0:return -5+int(1.3*math.sin(x*.9+1)**2)
        if y<2:return -5+int(2.8*math.sin(x*.8+y*.6)**2)
        if y<4:return -4+int(2.8*math.sin(x*.7+y*.45)**2)
        if y<7:
            if 1<=x<4:return 1
            return -2+int(2.8*math.sin(x*.57+y*.24)**2)
        return int(1.5*math.exp(-((x+3)/16)**2-((y-13)/12)**2))
    heights=terrain(range(math.floor(shift)-25,math.floor(shift)+26),range(-5,38),h,'Valley_terraces')
    grasses(heights,lambda x,y:y<0,1700,seed=52+shot)
    reference_cobble_bridge(shift)
    cube('Rider_red_cushion',(shift,0,.125),(1,1,.25),red)
    for x,y in [(-14,27),(20,30)]:tree(x,y,h(x,y),height=3)
    # Calibrated control anchors at source frame94: cushion x~389..690,
    # front edge y~1310; character itself stays an exact camera-space drawing.
    camera((shift,-4,1.15),(shift,0,1.15),lens=35,shift_y=.00463)


def water_material():
    m=bpy.data.materials.new('Native_reflective_water');m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.09,.22,.30,1)
    p.inputs['Roughness'].default_value=.07;p.inputs['Metallic'].default_value=.45;p.inputs['IOR'].default_value=1.333
    n=m.node_tree.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=2;n.inputs['Detail'].default_value=3
    b=m.node_tree.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.19;b.inputs['Distance'].default_value=.075
    m.node_tree.links.new(n.outputs['Fac'],b.inputs['Height']);m.node_tree.links.new(b.outputs['Normal'],p.inputs['Normal'])
    return m


def minecraft_door_panel(texture_name,z0,hinge):
    """Extruded native door from the licensed block texture's alpha silhouette.

    The four windows are actual mesh holes.  UVs use the candidate Minecraft
    texture at native pixel scale; this does not read reference footage.
    """
    material=texture(texture_name)
    image=next(n.image for n in material.node_tree.nodes if n.type=='TEX_IMAGE')
    width,height=image.size[:];pixels=list(image.pixels)
    opaque=[[pixels[(y*width+x)*4+3]>.5 for x in range(width)] for y in range(height)]
    vertices=[];faces=[];uvs=[]
    def add(points,uv):
        i=len(vertices);vertices.extend(points);faces.append(tuple(range(i,i+4)));uvs.append(uv)
    for y in range(height):
        for x in range(width):
            if not opaque[y][x]:continue
            x0,x1=x/width,(x+1)/width;v0,v1=y/height,(y+1)/height;a,b=z0+v0,z0+v1
            texuv=[(x0,v0),(x1,v0),(x1,v1),(x0,v1)]
            add([(x0,-.06,a),(x1,-.06,a),(x1,-.06,b),(x0,-.06,b)],texuv)
            add([(x1,.06,a),(x0,.06,a),(x0,.06,b),(x1,.06,b)],texuv)
            if x==0 or not opaque[y][x-1]:add([(x0,.06,a),(x0,-.06,a),(x0,-.06,b),(x0,.06,b)],texuv)
            if x==width-1 or not opaque[y][x+1]:add([(x1,-.06,a),(x1,.06,a),(x1,.06,b),(x1,-.06,b)],texuv)
            if y==0 or not opaque[y-1][x]:add([(x0,.06,a),(x1,.06,a),(x1,-.06,a),(x0,-.06,a)],texuv)
            if y==height-1 or not opaque[y+1][x]:add([(x0,-.06,b),(x1,-.06,b),(x1,.06,b),(x0,.06,b)],texuv)
    mesh=bpy.data.meshes.new(texture_name+'_native_mesh');mesh.from_pydata(vertices,[],faces);mesh.update();mesh.materials.append(material)
    uv=mesh.uv_layers.new(name='NativeBlockDoorUV')
    for polygon,coords in zip(mesh.polygons,uvs):
        for li,co in zip(polygon.loop_indices,coords):uv.data[li].uv=co
    ob=bpy.data.objects.new(mesh.name,mesh);bpy.context.collection.objects.link(ob);ob.parent=hinge
    return ob


def atmosphere_haze(frame):
    """Distance haze affects native environment materials, never foreground ink."""
    strength=.45 if frame<67 or 214<=frame<242 else .16
    for m in list(bpy.data.materials):
        if not m.use_nodes or m.name.startswith('draw_'):continue
        nodes=m.node_tree.nodes;out=nodes.get('Material Output')
        surface=nodes.get('Principled BSDF')
        if surface is None:continue
        if out is None or not out.inputs['Surface'].links:continue
        source=out.inputs['Surface'].links[0].from_socket
        cam=nodes.new('ShaderNodeCameraData')
        amount=nodes.new('ShaderNodeMapRange');amount.clamp=True
        amount.inputs['From Min'].default_value=24;amount.inputs['From Max'].default_value=140
        amount.inputs['To Min'].default_value=0;amount.inputs['To Max'].default_value=strength
        m.node_tree.links.new(cam.outputs['View Distance'],amount.inputs['Value'])
        fog=nodes.new('ShaderNodeEmission');fog.inputs['Color'].default_value=tuple(linear(v) for v in (192,203,213))+(1,)
        fog_output=fog.outputs[0]
        if surface.inputs['Alpha'].links:
            transparent=nodes.new('ShaderNodeBsdfTransparent');fog_alpha=nodes.new('ShaderNodeMixShader')
            m.node_tree.links.new(surface.inputs['Alpha'].links[0].from_socket,fog_alpha.inputs[0])
            m.node_tree.links.new(transparent.outputs[0],fog_alpha.inputs[1]);m.node_tree.links.new(fog.outputs[0],fog_alpha.inputs[2]);fog_output=fog_alpha.outputs[0]
        mix=nodes.new('ShaderNodeMixShader');m.node_tree.links.new(amount.outputs[0],mix.inputs[0]);m.node_tree.links.new(source,mix.inputs[1]);m.node_tree.links.new(fog_output,mix.inputs[2]);m.node_tree.links.new(mix.outputs[0],out.inputs['Surface'])


def coast(f,red):
    sand=texture('sand');water=water_material();cobble=texture('cobblestone')
    cube('Water',(0,16,-.55),(160,180,.1),water)
    for x in range(-10,11):
        for y in range(-9,-2):cube('Sand_shore',(x,y,-.9),(1,1,1),sand)
    bridge_z=0 if f<161 else 7.13
    for x in range(-23,25):
        cube('Bridge_block',(x,0,bridge_z),(1,1,1),cobble)
        if x%4==0:cube('Red_bridge_pad',(x,0,bridge_z+.625),(1,1,.25),red)
    heights=terrain(range(-35,-15),range(12,32),lambda x,y:-1+int(1.8*math.exp(-((x+25)/8)**2-((y-22)/12)**2)),'Coast_wooded_island')
    for x,y in [(-22,17),(-25,20),(-30,23),(-18,25)]:tree(x,y,heights.get((x,y),0),'birch',4)
    for x in range(10,27):
        for y in range(15,29):
            z=-1+int(3*math.exp(-((x-18)/6)**2-((y-21)/6)**2));cube('Sand_dune',(x,y,z-.5),(1,1,1),sand)
    if f<161:
        camera((-5,-5.5,2.36),(8,0,1.91),lens=22,shift_y=0)
    else:
        pitch=math.atan((1440-960)/1050);yaw=-(f-161)/25*.14
        loc=Vector((0,-13.3,1.0))
        aim=loc+Vector((math.sin(yaw)*math.cos(pitch),math.cos(yaw)*math.cos(pitch),math.sin(pitch)))*30
        camera(loc,aim,lens=35,shift_y=0)
        # Visible sun is native emissive geometry, aligned with this source shot.
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=9.8,location=(-7.5,72,132))
        ob=bpy.context.object;ob.name='Visible_sun_disk';ob.data.materials.append(ink((255,250,238),'Sun_disk_emission'))
    eevee=bpy.context.scene.eevee
    if hasattr(eevee,'use_raytracing'):eevee.use_raytracing=True
    if hasattr(eevee,'ray_tracing_method'):eevee.ray_tracing_method='SCREEN'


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
    minecraft_door_panel('oak_door_bottom',0,hinge)
    minecraft_door_panel('oak_door_top',1,hinge)
    # The source door switches to open at frame194, not a smooth197-203 sweep.
    opened=0 if f<194 else 1
    if f>=242:opened=1
    hinge.rotation_euler.z=math.radians(82)*opened
    for x in [-.91,.91]:
        o=cube('Torch_stick',(x,-.35,1.55),(.10,.10,.51),texture('oak_log'));o.rotation_euler.x=math.radians(-22)
        cube('Torch_flame',(x,-.45,1.81),(.14,.14,.22),ink((255,245,154)))
    pad=cube('Entrance_red_cushion',(.185855,-1.792519,.121500),(.992199,.992199,.243000),red)
    pad.rotation_euler.z=.077308
    cube('Visible_doorstep',(0,.20,-.07),(1,1,.14),cobble)
    # Joint camera/pad fit:11 source anchors,2.02px RMSE. Source view is right.
    cam=camera((2.737685,-3.682694,1.561424),(-.497049,.096063,1.053989),lens=31.591559,shift_y=0)
    cam.rotation_euler=Matrix(((.759790623,-.064637059,.646946876),(.650165391,.078261330,-.755751367),(-.001781377,.994835270,.101487003))).to_euler()


def build(video_id=1,t=0,ctx=None):
    if video_id!=1:raise ValueError('Cushions builder is VIDEO01 only')
    ctx=ctx or {};f=int(ctx.get('frame',round(t*30)));s=reset(ctx)
    if hasattr(s.eevee,'use_raytracing'):s.eevee.use_raytracing=134<=f<187
    setup_sky(f);red=red_cushion_material()
    if f<67:meadow(f,red)
    elif f<134:bridge(f,red)
    elif f<187:coast(f,red)
    elif f<214 or f>=242:house(f,red)
    else:meadow(f,red,True)
    atmosphere_haze(f)
    source=ROOT/'src'/'drawn'/'data'/'video01'/f'{f:06d}.json.gz'
    if source.exists():draw_contours(source,.4)
    elif f!=0:s['unresolved_drawing_frame']=f
    s.frame_set(f+1);s['video_id']=1;s['source_frame']=f
    s['status']='NATIVE_3D_CANDIDATE_NOT_FIDELITY_APPROVED';s['missing_asset_names']=','.join(sorted(MISSING))
    s['asset_license']='Textureless CC0 candidate; original red procedural shader; source-derived cobble native cells; see ASSET_REGISTRY'
    s['reference_environment_kind']='Minecraft3D with native drawn character overlay'
    return s
