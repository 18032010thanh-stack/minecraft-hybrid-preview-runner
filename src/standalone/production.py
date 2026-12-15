"""Native Blender construction for three inspected Minecraft shorts.

The 3D scene and editable foreground curves are separate. No reference image is
ever loaded by this renderer. Status metadata deliberately prevents a successful
technical render being mistaken for an approved replica.
"""
from __future__ import annotations

import gzip
import json
import math
import os
from pathlib import Path
import random

import bpy
from mathutils import Vector


HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
TEXTURE_ROOTS=[Path(os.environ.get('MINECRAFT_TEXTURE_ROOT','/nonexistent')),
              ROOT/'assets'/'minecraft_textures', ROOT/'assets'/'minecraft',
              ROOT/'assets'/'textureless'/'assets'/'minecraft'/'textures'/'block',
              ROOT/'assets'/'runtime'/'minecraft'/'assets'/'minecraft'/'textures'/'block']
MISSING=set()


def linear(x):
    x=x/255
    return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4


def ink(rgb,name=None):
    name=name or 'draw_'+str(tuple(rgb))
    m=bpy.data.materials.get(name)
    if m:return m
    m=bpy.data.materials.new(name);m.use_nodes=True
    ns=m.node_tree.nodes;ns.clear()
    e=ns.new('ShaderNodeEmission');e.inputs[0].default_value=tuple(linear(c) for c in rgb)+(1,)
    o=ns.new('ShaderNodeOutputMaterial');m.node_tree.links.new(e.outputs[0],o.inputs['Surface'])
    return m


def solid(rgb,name=None):
    name=name or 'solid_'+str(tuple(rgb))
    m=bpy.data.materials.get(name)
    if m:return m
    m=bpy.data.materials.new(name);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=tuple(linear(c) for c in rgb)+(1,)
    p.inputs['Roughness'].default_value=1
    p.inputs['Specular IOR Level'].default_value=0
    return m


def fallback_pixels(name):
    """Original pixel draft material; explicit unresolved-asset marker retained."""
    MISSING.add(name)
    palettes={
        'oak_planks':[(139,111,65),(155,127,80),(125,99,56),(160,132,85)],
        'oak_log':[(76,61,31),(101,82,46),(90,72,39),(111,91,52)],
        'oak_log_top':[(126,103,61),(102,83,47),(150,123,73),(113,94,54)],
        'stone_bricks':[(112,124,115),(95,110,103),(129,135,119),(105,123,117)],
        'stone':[(116,121,119),(103,109,109),(131,133,127)],
        'grass_block_top':[(93,135,49),(105,147,61),(79,121,40)],
        'grass_block_side':[(113,91,57),(104,79,49),(127,99,61)],
        'dirt':[(121,88,55),(99,73,47),(138,103,65)],
        'oak_leaves':[(45,89,25),(60,107,35),(33,76,21),(73,120,38)],
        'spruce_leaves':[(36,66,48),(43,77,50),(28,58,43)],
        'acacia_leaves':[(103,113,38),(116,125,47),(86,100,32)],
        'spruce_log':[(69,53,33),(81,64,43),(58,47,31)],
        'acacia_log':[(96,87,74),(78,74,65),(114,100,78)],
        'crafting_table_front':[(119,85,45),(135,100,55),(81,55,27),(159,123,74)],
        'crafting_table_top':[(121,78,41),(157,112,64),(76,47,26),(174,131,78)],
        'crafting_table_side':[(117,83,42),(145,109,60),(70,46,24)],
        'note_block':[(104,68,42),(69,44,27),(131,91,54)],
        'furnace_front_off':[(110,111,103),(74,78,72),(133,135,126),(39,42,36)],
        'furnace_side':[(112,115,108),(93,97,90),(130,133,123)],
        'mud_bricks':[(133,107,94),(143,115,100),(122,96,85),(150,122,107)],
        'chorus_plant':[(100,73,110),(120,86,123),(89,66,97),(140,108,147)],
        'chorus_flower':[(153,118,163),(121,88,131),(180,140,186),(97,75,105)],
    }
    pal=palettes.get(name,palettes['stone'])
    rng=random.Random(name)
    rgb=[[list(rng.choice(pal)) for x in range(16)] for y in range(16)]
    if name=='oak_planks':
        for y in range(16):
            for x in range(16):
                if y%4==0:rgb[y][x]=[99,77,42]
                elif (x+(8 if (y//4)%2 else 0))%16==0:rgb[y][x]=[101,79,43]
    elif name in ('oak_log','spruce_log','acacia_log'):
        for x in range(16):
            col=rng.choice(pal)
            for y in range(16):rgb[y][x]=[max(0,c+rng.randint(-8,8)) for c in col]
    elif name=='oak_log_top':
        for y in range(16):
            for x in range(16):rgb[y][x]=pal[(min(x,y,15-x,15-y)//2)%len(pal)]
    elif name in ('stone_bricks','mud_bricks'):
        for y in range(16):
            for x in range(16):
                if y%8==0 or (x+(8 if y//8 else 0))%16==0:rgb[y][x]=[149,151,131] if name=='stone_bricks' else [96,73,65]
    elif name=='grass_block_side':
        for y in range(13,16):
            for x in range(16):rgb[y][x]=[91,132,47]
    elif name=='crafting_table_front':
        for y in range(16):
            for x in range(16):
                if x in (0,15,7,8):rgb[y][x]=[64,43,22]
                if 3<=x<=4 and 4<=y<=11:rgb[y][x]=[167,166,139] if y<7 else [82,54,27]
                if 11<=x<=12 and 6<=y<=12:rgb[y][x]=[100,68,34]
    elif name=='crafting_table_top':
        for y in range(16):
            for x in range(16):
                if x in (0,5,10,15) or y in (0,5,10,15):rgb[y][x]=[67,43,24]
    elif name=='note_block':
        for y in range(16):
            for x in range(16):
                if x in (0,1,14,15) or y in (0,1,14,15):rgb[y][x]=[52,34,22]
                elif (x+y)%2==0:rgb[y][x]=[49,32,21]
    elif name=='furnace_front_off':
        for y in range(16):
            for x in range(16):
                if 3<=x<=12 and (3<=y<=6 or 10<=y<=12):rgb[y][x]=[32,35,29]
    image=bpy.data.images.new('draft_'+name,16,16)
    image.pixels=[v for row in rgb for p in row for v in [p[0]/255,p[1]/255,p[2]/255,1]]
    image.pack()
    return image


def texture(name,dim=1):
    key='block_'+name+'_'+str(dim)
    m=bpy.data.materials.get(key)
    if m:return m
    image=None
    asset_name={'furnace_front_off':'furnace_front','warped_nylium_side':'warped_nylium_side_overlay'}.get(name,name)
    for directory in TEXTURE_ROOTS:
        for path in (directory/(asset_name+'.png'),directory/'block'/(asset_name+'.png')):
            if path.exists():
                image=bpy.data.images.load(str(path),check_existing=True);break
        if image:break
    if image is None:image=fallback_pixels(name)
    m=bpy.data.materials.new(key);m.use_nodes=True
    ns=m.node_tree.nodes
    p=ns.get('Principled BSDF');p.inputs['Roughness'].default_value=1
    p.inputs['Specular IOR Level'].default_value=0
    tex=ns.new('ShaderNodeTexImage');tex.image=image;tex.interpolation='Closest'
    multiply=ns.new('ShaderNodeMixRGB');multiply.blend_type='MULTIPLY';multiply.inputs[0].default_value=1
    tint={'oak_leaves':(.22,.36,.015),'spruce_leaves':(.33,.56,.40),'acacia_leaves':(.65,.67,.23),
          'oak_planks':(.85,1.15,1.34),'polished_andesite':(.79,1.03,1.10),
          'birch_leaves':(.46,.64,.32),'grass_block_top':(1.02,1.41,.17)}.get(name,(1,1,1))
    multiply.inputs[2].default_value=tuple(dim*v for v in tint)+(1,)
    m.node_tree.links.new(tex.outputs['Color'],multiply.inputs[1])
    if name=='warped_nylium_side':
        # The pack stores this as an overlay, not a full block side. Blend it
        # over its native netherrack base with alpha; keep the block opaque.
        base_image=None
        for directory in TEXTURE_ROOTS:
            path=directory/'netherrack.png'
            if path.exists():base_image=bpy.data.images.load(str(path),check_existing=True);break
        if base_image:
            base_tex=ns.new('ShaderNodeTexImage');base_tex.image=base_image;base_tex.interpolation='Closest'
            over=ns.new('ShaderNodeMixRGB');over.blend_type='MIX'
            m.node_tree.links.new(tex.outputs['Alpha'],over.inputs[0]);m.node_tree.links.new(base_tex.outputs['Color'],over.inputs[1]);m.node_tree.links.new(tex.outputs['Color'],over.inputs[2]);m.node_tree.links.new(over.outputs[0],multiply.inputs[1])
    m.node_tree.links.new(multiply.outputs[0],p.inputs['Base Color'])
    # Very low fill prevents unlit pixels being crushed in software EEVEE.
    m.node_tree.links.new(multiply.outputs[0],p.inputs['Emission Color'])
    p.inputs['Emission Strength'].default_value=.09
    if 'leaves' in name:
        m.node_tree.links.new(tex.outputs['Alpha'],p.inputs['Alpha'])
        if hasattr(m,'surface_render_method'):m.surface_render_method='DITHERED'
    return m


def cube(name,loc,scale,materials):
    # Face ordering bottom, top, front(-Y), right(+X), back(+Y), left(-X).
    sx,sy,sz=[v/2 for v in scale]
    v=[(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),
       (-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)]
    fs=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,[],fs);mesh.update()
    ob=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(ob);ob.location=loc
    mats=materials if isinstance(materials,(list,tuple)) else [materials]*6
    for mat in set(mats):mesh.materials.append(mat)
    for poly,mat in zip(mesh.polygons,mats):poly.material_index=list(mesh.materials).index(mat)
    uv=mesh.uv_layers.new(name='BlockUV')
    for poly in mesh.polygons:
        for li,co in zip(poly.loop_indices,[(0,0),(1,0),(1,1),(0,1)]):uv.data[li].uv=co
    return ob


def block(name,loc,size=1,faces=None,dim=1):
    if faces is None:faces=[name]*6
    return cube(name,loc,(size,size,size),[texture(f,dim) for f in faces])


def camera(loc,target,lens=36,shift_y=-.178):
    d=bpy.data.cameras.new('ReferenceCamera');ob=bpy.data.objects.new('ReferenceCamera',d)
    bpy.context.collection.objects.link(ob)
    d.lens=lens;d.sensor_width=36;d.sensor_fit='HORIZONTAL';d.shift_y=shift_y
    d.clip_start=.01;d.clip_end=1000
    ob.location=loc;ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.camera=ob
    return ob


def area(name,loc,energy,size,color,target):
    d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.shape='DISK';d.size=size;d.color=color
    ob=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(ob);ob.location=loc
    ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()


def reset(ctx):
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    for collection in (bpy.data.meshes,bpy.data.curves,bpy.data.materials,bpy.data.images):
        for data in list(collection):
            if data.users==0:collection.remove(data)
    MISSING.clear()
    s=bpy.context.scene;s.render.engine='BLENDER_EEVEE_NEXT'
    s.render.resolution_x=ctx.get('width',1080);s.render.resolution_y=ctx.get('height',1920)
    s.render.resolution_percentage=100;s.render.fps=ctx.get('fps',30)
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.18,.24,.3,1)
    s.world.node_tree.nodes['Background'].inputs[1].default_value=.35
    s.render.film_transparent=False
    return s


def draw_contours(path,depth=.35):
    data=json.loads(gzip.decompress(path.read_bytes()))
    s=bpy.context.scene;cam=s.camera;w,h=data['size']
    corners=cam.data.view_frame(scene=s)
    base_z=-corners[0].z
    left=min(v.x for v in corners);right=max(v.x for v in corners)
    bottom=min(v.y for v in corners);top=max(v.y for v in corners)
    for no,shape in enumerate(data['shapes']):
        dep=depth-no*.000015
        f=dep/base_z
        if 'triangles' in shape:
            mesh=bpy.data.meshes.new(f'NativeDrawing_{no:03d}')
            vv=[((left+(x+.5)/w*(right-left))*f,(top-(y+.5)/h*(top-bottom))*f,0) for x,y in shape['vertices']]
            mesh.from_pydata(vv,[],shape['triangles']);mesh.update()
            ob=bpy.data.objects.new(mesh.name,mesh);s.collection.objects.link(ob)
            ob.rotation_euler=cam.rotation_euler;ob.location=cam.location+cam.rotation_euler.to_quaternion()@Vector((0,0,-dep))
            mesh.materials.append(ink(shape['rgb']))
            continue
        cu=bpy.data.curves.new(f'NativeDrawing_{no:03d}','CURVE');cu.dimensions='2D';cu.fill_mode='BOTH';cu.resolution_u=1
        for loop in shape['loops']:
            sp=cu.splines.new('POLY');sp.points.add(len(loop)-1)
            coords=[]
            for x,y in loop:coords.extend(((left+(x+.5)/w*(right-left))*f,(top-(y+.5)/h*(top-bottom))*f,0,1))
            sp.points.foreach_set('co',coords);sp.use_cyclic_u=True
        ob=bpy.data.objects.new(cu.name,cu);s.collection.objects.link(ob)
        ob.rotation_euler=cam.rotation_euler;ob.location=cam.location+cam.rotation_euler.to_quaternion()@Vector((0,0,-dep))
        cu.materials.append(ink(shape['rgb']))
    s['drawing_sha256']=data.get('source_decoded_sha256','')
    s['drawing_frame']=data['source_frame']
    s['drawing_method']='Editable native closed curves, foreground only'


def laptop(loc=(0,-.05,1.035),angle=math.pi):
    empty=bpy.data.objects.new('Laptop',None);bpy.context.collection.objects.link(empty);empty.location=loc;empty.rotation_euler.z=angle
    silver=solid((190,194,186));rim=solid((218,222,215));screen=solid((89,95,88));key=solid((99,103,97))
    base=cube('LaptopBase',(0,0,0),(.49,.30,.018),silver);base.parent=empty
    panel=cube('LaptopScreenShell',(0,.119,.095),(.55,.022,.19),rim);panel.rotation_euler.x=math.radians(-23);panel.parent=empty
    back=cube('LaptopBack',(0,.135,.095),(.51,.009,.16),silver);back.rotation_euler.x=math.radians(-23);back.parent=empty
    display=cube('LaptopDisplay',(0,.101,.095),(.50,.007,.15),screen);display.rotation_euler.x=math.radians(-23);display.parent=empty
    for piece in (panel,back,display):
        for vertex in piece.data.vertices:vertex.co.x*=1.13 if vertex.co.z>0 else .90
    for row in range(4):
        for col in range(10):
            k=cube('LaptopKey',(-.195+col*.043,-.045+row*.026,.012),(.033,.018,.005),key);k.parent=empty
    return empty


def painting(loc=(-2.06,1.105,1.63),size=(.75,.055,1.45)):
    # Visible painting composition is manually reconstructed native pixel art.
    # It is a draft pending exact licensed Minecraft painting art verification.
    MISSING.add('painting_match_video05')
    frame=solid((61,43,23));cube('PaintingWoodFrame',loc,size,frame)
    cols,rows=8,16;dx=size[0]*.88/cols;dz=size[2]*.91/rows
    pal=[(34,26,26),(46,31,30),(98,54,40),(130,80,47),(163,102,52),(176,130,50),(86,83,44)]
    for iy in range(rows):
        for ix in range(cols):
            rr=random.Random(iy*cols+ix)
            idx=max(0,min(len(pal)-1,int((rows-iy)/rows*5+rr.random()*2)))
            if iy>8 and 2<=ix<=5:idx=0
            cube('PaintingPixel',(loc[0]+(ix-(cols-1)/2)*dx,loc[1]-.035,loc[2]+(iy-(rows-1)/2)*dz),(dx,.006,dz),solid(pal[idx]))


def room05(t):
    if t>=20.1:
        from .chest_room import final_room
        final_room(t)
        return
    # Canary at 5 s: front face width ~313 px, table bottom ~1305 px,
    # source horizon ~767 px. The camera uses those measured constraints.
    planks=texture('oak_planks',.25);logs=texture('oak_log',.07);floor=texture('polished_andesite',.62)
    base_stone=texture('stone_bricks',.83)
    rear=1.13;roof=3
    for x in range(-5,5):
        for y in range(-8,3):
            cube('FloorTile',(x,y,-.05),(1,1,.1),floor)
            seam=solid((98,107,93),'StoneTilePaleBorder')
            cube('StoneTileJointX',(x,y-.5,.002),(1,.035,.004),seam)
            cube('StoneTileJointY',(x-.5,y,.002),(.035,1,.004),seam)
    # A 1.32 m by .80 m two-pane window in the back wall.
    for x0,x1,z0,z1 in [(-3,-1.08,.55,roof),(.32,3,.55,roof),(-1.08,.32,.55,.82),(-1.08,.32,1.58,roof)]:
        # Split large wall pieces into texture-sized planks without stretch.
        n=max(1,math.ceil((x1-x0)/.67));m=max(1,math.ceil((z1-z0)/.67))
        for i in range(n):
            for j in range(m):cube('OakRearWall',(x0+(i+.5)*(x1-x0)/n,rear,(z0+(j+.5)*(z1-z0)/m)),((x1-x0)/n,.12,(z1-z0)/m),planks)
    for x in range(-3,3):cube('RearStoneBase',(x+.5,rear,.275),(1,.15,.55),base_stone)
    for side in (-1,1):
        for y in range(-8,2):
            for iz in range(3):cube('SideWall',(side*3,y+.5,1.1+iz*.67),(.14,1,.67),planks)
            cube('SideStoneBase',(side*3,y+.5,.275),(.17,1,.55),base_stone)
    for x in range(-5,5):
        for y in range(-8,3):cube('LogCeiling',(x+.5,y+.5,roof+.1),(1,1,.2),logs)
    # Hanging crossbeam creates the frontal bark band in the upper third.
    for x in range(-5,5):
        beam_ob=cube('OverheadOakCrossbeam',(x+.5,-1.65,3.2),(1,.5,1.2),logs)
        for uv in beam_ob.data.uv_layers.active.data:
            uv.uv=(uv.uv.y,1-uv.uv.x)
    # Glass intentionally uses light blue tint and narrow blue-gray mullions.
    border=solid((109,123,111));glass=solid((126,173,224));beam=solid((139,158,148))
    cube('WindowSky',(-.38,rear+.075,1.20),(1.40,.025,.76),ink((113,166,238)))
    for x in (-1.10,-.38,.34):cube('WindowVertical',(x,rear-.087,1.20),(.032,.03,.80),border)
    for z in (.80,1.60):cube('WindowHorizontal',(-.38,rear-.087,z),(1.48,.03,.035),border)
    cube('DistantHorizon',(-.38,rear+.055,.87),(1.4,.015,.23),ink((171,204,216)))
    for x,z,ww,hh in [(-.48,.85,.18,.21),(-.27,.89,.20,.30),(.32,.88,.18,.18),(.54,.91,.22,.30)]:
        cube('WindowDistantLeaves',(x-.38,rear+.04,z+.08),(ww,.015,hh),texture('oak_leaves'))
    # Window reflection pixels seen at the upper-left of the right pane.
    for n in range(3):cube('WindowReflection',(-.24+n*.025,rear-.105,1.44+n*.029),(.025,.006,.03),beam)
    craft=[texture('oak_planks',.15),texture('crafting_table_top',.24),texture('crafting_table_side',.085),texture('crafting_table_front',.085),texture('crafting_table_side',.085),texture('crafting_table_front',.085)]
    cube('CraftingTable',(0,0,.5),(1,1,1),craft)
    laptop()
    # Furnace left / note block right are visible at frame 150 margins.
    block('Furnace',(-1.95,1.25,.40),.8,['furnace_side','furnace_side','furnace_front_off','furnace_side','furnace_side','furnace_side'],dim=.40)
    block('NoteBlock',(2.02,1.25,.4),.8,['note_block']*6,dim=.40)
    painting()
    # Cactus on a short oak shelf on the right wall (visible in reverse angle).
    cube('OakShelf',(2.47,.68,1.63),(.60,.58,.13),planks)
    cube('FlowerPot',(2.49,.63,1.78),(.19,.19,.21),solid((116,58,35)))
    cube('Cactus',(2.49,.63,2.00),(.13,.13,.28),solid((56,101,31)))
    for z in (1.9,1.99,2.08):cube('CactusRidge',(2.49,.55,z),(.16,.02,.016),solid((97,135,52)))
    # Right-wall chest, opened only in the final shot.
    chest=texture('oak_planks',.8)
    cube('ChestBase',(2.34,-.12,.40),(.94,.84,.8),chest)
    dark=solid((45,32,16));latch=solid((166,168,158))
    for x in (1.89,2.79):cube('ChestBand',(x,-.551,.4),(.065,.025,.8),dark)
    for z in (.06,.76):cube('ChestBand',(2.34,-.552,z),(.92,.025,.06),dark)
    cube('ChestLatch',(2.34,-.573,.53),(.09,.045,.18),latch)
    lid=cube('ChestLid',(2.34,-.12,.85),(.96,.86,.10),chest)
    if t>=21:
        lid.location=(2.34,.25,1.12);lid.rotation_euler.x=math.radians(-75)
    if t<20.1:
        for obj in bpy.context.scene.objects:
            if obj.name.startswith('Chest'):obj.hide_render=True
    # Shot-specific camera; calibrated frontal canary is the primary test.
    if t<1.8:camera((2.48,-3.55,1.82),(-.10,.20,1.65),lens=36,shift_y=-.105)
    elif t<2.333 or 10.166667<=t<11.5:camera((0,-1.44,.63),(0,1.1,1.88),lens=27,shift_y=.03)
    elif t<7.233 or 16.5<=t<17.766:camera((0,-3.95,1.7),(0,1,1.7),lens=36)
    elif 7.233<=t<13.6 or 15.266667<=t<16.5 or 17.766667<=t<18.566667:camera((1.86,-2.70,1.8),(-.43,.16,1.58),lens=34,shift_y=-.07)
    elif t<20.1:camera((-2.01,-2.67,1.8),(.46,.18,1.61),lens=34,shift_y=-.09)
    else:camera((-.25,-3.45,1.8),(1.47,-.03,1.55),lens=34,shift_y=-.09)
    area('WarmRoomFill',(0,-2.3,2.60),340,4,(1,.88,.69),(0,.6,.8))
    area('WindowFill',(0,1.02,1.23),50,1,(.74,.86,1),(0,-1,.65))
    area('CeilingBounce',(0,-1,.2),65,4,(1,.88,.7),(0,-.5,2.7))


def build(video_id:int,t:float,ctx:dict):
    s=reset(ctx)
    video_id=int(video_id);frame=int(ctx.get('frame',round(t*ctx.get('fps',30))))
    if video_id==5:
        room05(t)
        from .signature import signature
        signature(t)
        if 2.333333<=t<3.9 or 9.166667<=t<10.166667:
            from .crafting_ui import crafting_ui
            crafting_ui(t)
    elif video_id==6:
        from .trees import environment06
        environment06(t,ctx)
    elif video_id==7:
        from .server import environment07
        environment07(t,ctx)
    else:raise ValueError(video_id)
    contour=HERE/'data'/f'video{video_id:02d}'/f'{frame:06d}.json.gz'
    if contour.exists():draw_contours(contour)
    else:s['foreground_status']='MISSING_EXACT_FRAME_DRAWING'
    s['replica_status']='TECHNICAL_PREVIEW_NOT_FINAL'
    s['reference_video']=video_id;s['reference_timestamp']=t
    s['missing_texture_assets']=json.dumps(sorted(MISSING))
    s['environment_method']='Native textured Blender meshes, no source raster frame planes'
    s['qa_requirement']='Compare reference composition, asset appearance, foreground matte and camera before accepting'
    return s
