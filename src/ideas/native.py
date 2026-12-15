"""Native Blender drawing and block primitives for Ideas shots.

Only geometry, authored procedural colors, and caller-provided licensed textures
are used. Pixel artwork is not a raster backplate. These constructions are
production candidates; shot fidelity is independently gated by the manifest.
"""
import math, random
from pathlib import Path
import bpy
from mathutils import Vector

WIDTH,HEIGHT=1080,1920

def point(x,y,z=0): return ((x-WIDTH/2)/100,(HEIGHT/2-y)/100,z)

def linear(v):
    s=v/255
    return s/12.92 if s<=.04045 else ((s+.055)/1.055)**2.4

def material(color, name=None):
    if isinstance(color,str):
        color=tuple(int(color.lstrip('#')[i:i+2],16) for i in (0,2,4))
    name=name or 'ideas_'+''.join(f'{v:02x}' for v in color[:3])
    mat=bpy.data.materials.get(name)
    if mat: return mat
    mat=bpy.data.materials.new(name); mat.use_nodes=True
    nodes=mat.node_tree.nodes;nodes.clear()
    em=nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(*(linear(v) for v in color[:3]),1)
    out=nodes.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(em.outputs[0],out.inputs[0])
    mat.diffuse_color=(*(linear(v) for v in color[:3]),1)
    return mat

def mesh(name, verts, faces, colors=None, mats=None, indices=None):
    data=bpy.data.meshes.new(name);data.from_pydata(verts,[],faces);data.update()
    obj=bpy.data.objects.new(name,data);bpy.context.scene.collection.objects.link(obj)
    if mats is None: mats=[material(c) for c in colors or [(255,255,255)]]
    for m in mats:data.materials.append(m)
    if indices:
        for polygon,index in zip(data.polygons,indices):polygon.material_index=index
    return obj

def polygon(name,points,color,z=0):
    curve=bpy.data.curves.new(name,'CURVE');curve.dimensions='2D';curve.fill_mode='BOTH';curve.resolution_u=1
    spl=curve.splines.new('POLY');spl.points.add(len(points)-1)
    for p,xy in zip(spl.points,points):p.co=(*point(*xy)[:2],0,1)
    spl.use_cyclic_u=True
    obj=bpy.data.objects.new(name,curve);bpy.context.scene.collection.objects.link(obj);obj.location.z=z;curve.materials.append(material(color))
    return obj

def line(name, points, color=(0,0,0), width=20, z=.2, cyclic=False):
    curve=bpy.data.curves.new(name,'CURVE');curve.dimensions='3D';curve.resolution_u=12;curve.bevel_depth=width/200;curve.resolution_u=12;curve.bevel_resolution=3;curve.use_fill_caps=True
    sp=curve.splines.new('POLY');sp.points.add(len(points)-1)
    for p,xy in zip(sp.points,points):p.co=(*point(*xy),1)
    sp.use_cyclic_u=cyclic
    ob=bpy.data.objects.new(name,curve);bpy.context.scene.collection.objects.link(ob);ob.location.z=z;curve.materials.append(material(color))
    if not cyclic:
        for x,y in (points[0],points[-1]):ellipse(name+'_cap',x,y,width/2,width/2,color,z=z)
    return ob

def bezier(name, knots, color=(0,0,0), width=20, z=.2, cyclic=False):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.resolution_u=20;c.bevel_depth=width/200;c.bevel_resolution=4;c.use_fill_caps=True
    s=c.splines.new('BEZIER');s.bezier_points.add(len(knots)-1)
    for p,(x,y) in zip(s.bezier_points,knots):p.co=point(x,y);p.handle_left_type='AUTO';p.handle_right_type='AUTO'
    s.use_cyclic_u=cyclic
    ob=bpy.data.objects.new(name,c);bpy.context.scene.collection.objects.link(ob);ob.location.z=z;c.materials.append(material(color))
    if not cyclic:
        for x,y in (knots[0],knots[-1]):ellipse(name+'_cap',x,y,width/2,width/2,color,z=z)
    return ob

def ellipse(name,cx,cy,rx,ry,color=(255,255,255),stroke=None,width=20,z=.3,n=64):
    pts=[(cx+rx*math.cos(i*2*math.pi/n),cy+ry*math.sin(i*2*math.pi/n)) for i in range(n)]
    ob=polygon(name,pts,color,z)
    if stroke:line(name+'_outline',pts,stroke,width,z+.001,True)
    return ob

def rounded_box(name,x,y,w,h,r,color,stroke=None,width=10,z=.2):
    points=[]
    for cx,cy,start in ((x+w-r,y+r,-math.pi/2),(x+w-r,y+h-r,0),(x+r,y+h-r,math.pi/2),(x+r,y+r,math.pi)):
        points.extend((cx+r*math.cos(start+k*math.pi/12),cy+r*math.sin(start+k*math.pi/12)) for k in range(7))
    polygon(name,points,color,z)
    if stroke:line(name+'_outline',points,stroke,width,z+.001,True)

def text(name,body,x,y,size,color=(0,0,0),align='LEFT',z=.6):
    c=bpy.data.curves.new(name,'FONT');c.body=body;c.size=size/100;c.align_x=align
    ob=bpy.data.objects.new(name,c);bpy.context.scene.collection.objects.link(ob);ob.location=point(x,y,z);c.materials.append(material(color));return ob

def _tile(kind,size=16,seed=1):
    """Original deterministic pixels; never substituted silently for matched art."""
    rng=random.Random(seed)
    base={'wood':(132,94,52),'wood_top':(170,127,76),'sand':(218,209,156),'stone':(116,117,117),'red_wool':(174,43,34),'green_wool':(113,172,25),'blue_wool':(34,64,133),'white_wool':(209,216,215),'metal':(92,98,99),'grass':(98,135,64),'cyan_grass':(83,182,165),'red_rock':(131,54,43)}.get(kind,(128,128,128))
    pixels=[]
    for y in range(size):
        row=[]
        for x in range(size):
            d=rng.choice([-17,-10,-5,0,5,10,16])
            if kind.startswith('wood'):
                d+=-23 if y in (3,7,11,15) else 0
                if (y//4)%2==0 and x in (0,9):d-=25
            row.append(tuple(max(0,min(255,v+d)) for v in base))
        pixels.append(row)
    return pixels

TILES={}
def tiled_face(name, a,b,c,d,kind='wood',shade=1,z=0,seed=1):
    """Subdivided real quad with pixel material indices, no image sampling."""
    key=(kind,seed)
    if key not in TILES:TILES[key]=_tile(kind,seed=seed)
    tile=TILES[key];verts=[];faces=[];palette=[];inds=[];lookup={}
    A,B,C,D=(Vector(p) for p in (a,b,c,d))
    for iy,row in enumerate(tile):
        for ix,col in enumerate(row):
            us=(ix/16,(ix+1)/16);vs=(iy/16,(iy+1)/16)
            corners=[]
            for u,v in ((us[0],vs[0]),(us[1],vs[0]),(us[1],vs[1]),(us[0],vs[1])):
                corners.append(tuple(A*(1-u)*(1-v)+B*u*(1-v)+C*u*v+D*(1-u)*v))
            offset=len(verts);verts.extend(corners);faces.append((offset,offset+1,offset+2,offset+3))
            color=tuple(round(v*shade) for v in col)
            if color not in lookup:lookup[color]=len(palette);palette.append(color)
            inds.append(lookup[color])
    return mesh(name,verts,faces,colors=palette,indices=inds)

BLOCK_KINDS={
    'wood':('block/oak_planks.png',None),'wood_top':('block/oak_planks.png',None),
    'sand':('block/sand.png',None),'stone':('block/stone.png',None),
    'red_wool':('block/wool.png',(176,42,33)),'green_wool':('block/wool.png',(115,177,26)),
    'blue_wool':('block/wool.png',(35,68,151)),'white_wool':('block/wool.png',(235,239,237)),
    'metal':('block/anvil.png',None),'grass':('block/grass_block_top.png',(110,150,65))}

def cuboid(name, origin, u, v, h, top='wood_top', side='wood', z=0, seed=1):
    """Real noncoplanar block faces with the shared licensed texture candidate."""
    o=Vector(point(origin[0],origin[1],z));U=Vector((u[0]/100,-u[1]/100,-.12));V=Vector((v[0]/100,-v[1]/100,-.13));H=Vector((h[0]/100,-h[1]/100,-.35))
    a,b,c,d=o,o+U,o+U+V,o+V
    tf,tc=BLOCK_KINDS[top];sf,sc=BLOCK_KINDS[side]
    objs=[textured_face(name+'_top',a,b,c,d,tf,1,tc),textured_face(name+'_right',c,b,b+H,c+H,sf,.70,sc),textured_face(name+'_left',d,c,c+H,d+H,sf,.83,sc)]
    for obj in objs:obj['geometry_type']='native cuboid';obj['texture_provenance']='Textureless CC0 candidate, style tint explicitly authored; not fidelity approved'
    return objs

def glass_block(origin=(294,933),scale=1,z=0):
    ox,oy=origin;u=(178*scale,85*scale);v=(-155*scale,90*scale);h=(0,208*scale)
    a=(ox,oy);b=(ox+u[0],oy+u[1]);d=(ox+v[0],oy+v[1]);c=(b[0]+v[0],b[1]+v[1]);corn=[a,b,c,d]
    # Transparent cube is represented by open edge geometry, not opaque fills.
    for i,p in enumerate(corn):line('GlassEdgeTop',[p,corn[(i+1)%4]],(197,229,234),7*scale,z+.05)
    for p in (b,c,d):line('GlassEdgeVertical',[p,(p[0],p[1]+h[1])],(192,220,224),7*scale,z+.07)
    for p,q in ((b,c),(c,d)):line('GlassEdgeBottom',[(p[0],p[1]+h[1]),(q[0],q[1]+h[1])],(192,220,224),7*scale,z+.07)
    for p in ((210,1040),(370,1080)):line('GlassSpecular',[(p[0]*scale,p[1]*scale),(p[0]*scale+27*scale,p[1]*scale-15*scale)],(213,241,244),11*scale,z+.08)

def bed(origin=(522,1077),scale=1,z=0):
    ox,oy=origin;u=(188*scale,95*scale);v=(-381*scale,194*scale)
    def p(a,b,down=0):return (ox+u[0]*a+v[0]*b,oy+u[1]*a+v[1]*b+down)
    for a,b in ((0,0),(.87,0),(0,.9),(.87,.9)):
        cuboid('BedLeg',p(a,b,30*scale),(u[0]*.13,u[1]*.13),(v[0]*.10,v[1]*.10),(0,77*scale),top='wood',side='wood',z=z-.1)
    cuboid('BedFrame',p(0,0,45*scale),u,v,(0,19*scale),z=z)
    bands=[(0,.22,'white_wool'),(.22,.27,'blue_wool'),(.49,.26,'green_wool'),(.75,.25,'red_wool')]
    for start,length,kind in bands:
        cuboid('Bed_'+kind,p(0,start),u,(v[0]*length,v[1]*length),(0,52*scale),top=kind,side=kind,z=z+.1+start*.01,seed=31)


def cushion(origin=(500,950),u=(160,35),v=(-35,65),thick=38,z=.1):
    return cuboid('RedCushion',origin,u,v,(0,thick),top='red_wool',side='red_wool',z=z,seed=71)


def anvil(origin=(337,1030),scale=1,z=.05):
    ox,oy=origin
    def block(name,x,y,w,d,h):
        return cuboid(name,(ox+x*scale,oy+y*scale),(w*scale,w*.35*scale),(-d*scale,d*.48*scale),(0,h*scale),top='metal',side='metal',z=z)
    block('AnvilFoot',-12,125,150,90,30);block('AnvilStem',45,75,45,45,76);block('AnvilHead',-20,0,200,70,62)

# Shared licensed resource pack, supplied by root's ASSET_REGISTRY.
TEXTURE_ROOT=Path(__file__).resolve().parents[2]/'assets'/'textureless'/'assets'/'minecraft'/'textures'

def licensed_texture_material(filename,shade=1,tint=None):
    path=TEXTURE_ROOT/filename
    if not path.is_file():raise FileNotFoundError(f'Licensed candidate asset unavailable: {path}')
    name='licensed_'+str(filename).replace('/','_')+f'_{shade}_{tint}'
    cached=bpy.data.materials.get(name)
    if cached:return cached
    mat=bpy.data.materials.new(name);mat.use_nodes=True;nodes=mat.node_tree.nodes;nodes.clear()
    tex=nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(path),check_existing=True);tex.interpolation='Closest';tex.extension='REPEAT'
    em=nodes.new('ShaderNodeEmission');em.inputs[1].default_value=shade
    out=nodes.new('ShaderNodeOutputMaterial')
    if tint is not None:
        mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=tuple(c/255 for c in tint)+(1,)
        mat.node_tree.links.new(tex.outputs['Color'],mix.inputs[1]);mat.node_tree.links.new(mix.outputs[0],em.inputs[0])
    else:mat.node_tree.links.new(tex.outputs['Color'],em.inputs[0])
    mat.node_tree.links.new(em.outputs[0],out.inputs[0])
    mat['asset_author']='Null-MC';mat['asset_source']='https://github.com/Null-MC/Textureless';mat['license']='CC0 per root registry; visual candidate pending QA'
    return mat

def textured_face(name,a,b,c,d,filename,shade=1,tint=None):
    ob=mesh(name,[a,b,c,d],[(0,1,2,3)],mats=[licensed_texture_material(filename,shade,tint)])
    uv=ob.data.uv_layers.new(name='UVMap')
    for loop,coord in zip(uv.data,((0,1),(1,1),(1,0),(0,0))):loop.uv=coord
    ob['geometry_type']='native textured block face';return ob

# Replace the procedural table with the available rights-verified candidate.
def crafting_table(origin=(334,1050),scale=1,z=0):
    o=Vector(point(*origin,z));U=Vector((166*scale/100,-80*scale/100,-.12));V=Vector((-166*scale/100,-81*scale/100,-.13));H=Vector((0,-210*scale/100,-.35))
    a,b,c,d=o,o+U,o+U+V,o+V
    parts=[textured_face('CraftingTableTop',a,b,c,d,'block/crafting_table_top.png',1),textured_face('CraftingTableRight',c,b,b+H,c+H,'block/crafting_table_side.png',.70),textured_face('CraftingTableLeft',d,c,c+H,d+H,'block/crafting_table_front.png',.86)]
    for pts in ([a,b,c,d,a],[b,b+H,c+H,d+H,d],[c,c+H]):
        pixel=[(p[0]*100+WIDTH/2,HEIGHT/2-p[1]*100) for p in pts]
        line('TableHardEdge',pixel,(42,33,14),7*scale,z+.1)
    return parts


def textured_pixel_solid(name,filename,origin,u,v,*,crop=(0,0,16,16),depth=(0,0,-.025),shade=1,tint=None):
    """Native extruded Minecraft texels; licensed image is a per-face material.

    A pixel contributes front/back and exposed side quads. This is geometry,
    never a full-frame raster plane. Crop selects one part of a Minecraft atlas.
    """
    image=bpy.data.images.load(str(TEXTURE_ROOT/filename),check_existing=True)
    width,height=image.size;pixels=list(image.pixels)
    x0,y0,x1,y1=crop
    opaque=set()
    for y in range(y0,y1):
        for x in range(x0,x1):
            if pixels[((height-1-y)*width+x)*4+3]>.5:opaque.add((x,y))
    O,U,V,D=Vector(origin),Vector(u)/(x1-x0),Vector(v)/(y1-y0),Vector(depth)
    verts=[];faces=[];uvs=[]
    def quad(points,coords):
        offset=len(verts);verts.extend(tuple(p) for p in points);faces.append(tuple(range(offset,offset+4)));uvs.extend(coords)
    for x,y in sorted(opaque):
        a=O+U*(x-x0)+V*(y-y0);b=a+U;c=b+V;d=a+V
        uv=[(x/width,1-y/height),((x+1)/width,1-y/height),((x+1)/width,1-(y+1)/height),(x/width,1-(y+1)/height)]
        quad((a,b,c,d),uv);quad((d+D,c+D,b+D,a+D),list(reversed(uv)))
        center=((x+.5)/width,1-(y+.5)/height)
        for neighbor,edge in (((x,y-1),(a,b)),((x+1,y),(b,c)),((x,y+1),(c,d)),((x-1,y),(d,a))):
            if neighbor not in opaque:
                e,f=edge;quad((e,f,f+D,e+D),[center]*4)
    obj=mesh(name,verts,faces,mats=[licensed_texture_material(filename,shade,tint)])
    layer=obj.data.uv_layers.new(name='MinecraftPixelUV')
    for loop,coord in zip(layer.data,uvs):loop.uv=coord
    obj['geometry_type']='native extruded pixel solid';obj['asset_file']=filename
    obj['asset_provenance']='Textureless CC0 candidate; no source image plane'
    return obj


def chain_strip(name,start,end,z=1.7):
    """Real crossed chain strips using the licensed Minecraft atlas cutout.

    Two perpendicular thin pixel solids preserve the block chain's open holes
    and angular silhouette. Projection is matched to the three observed strips.
    """
    dx,dy=end[0]-start[0],end[1]-start[1];length=math.hypot(dx,dy)
    nx,ny=-dy/length,dx/length
    V=Vector((dx/100,-dy/100,-.035))
    O=Vector(point(*start,z))
    parts=[]
    for index,(width,depth_axis,columns) in enumerate(((28,.28,(0,0,3,16)),(19,-.19,(3,0,6,16)))):
        U=Vector((nx*width/100,-ny*width/100,depth_axis))
        parts.append(textured_pixel_solid(name+str(index),'block/chain_inventory.png',O-U/2,U,V,crop=columns,depth=(0,0,-.012),shade=.91,tint=(142,148,181)))
    return parts


def licensed_block(name,origin,u,v,h,top_texture,side_texture,front_texture=None,z=0):
    """Geometry with only caller-selected licensed files; no fallback on absence."""
    o=Vector(point(*origin,z));U=Vector((u[0]/100,-u[1]/100,-.12));V=Vector((v[0]/100,-v[1]/100,-.13));H=Vector((h[0]/100,-h[1]/100,-.35))
    a,b,c,d=o,o+U,o+U+V,o+V
    return [textured_face(name+'Top',a,b,c,d,top_texture,1),textured_face(name+'Right',c,b,b+H,c+H,side_texture,.70),textured_face(name+'Left',d,c,c+H,d+H,front_texture or side_texture,.86)]


def sifter(origin=(267,1044),scale=1,z=.2):
    """Source-specific prototype: dark cubic sifter, grate lid and idk label."""
    u=(190*scale,62*scale);v=(-130*scale,80*scale);h=(0,198*scale)
    blocks=licensed_block('Sifter',origin,u,v,h,'block/iron_block.png','block/concrete.png',z=z)
    blocks[0].data.materials[0]=licensed_texture_material('block/iron_block.png',1,(110,117,120))
    blocks[1].data.materials[0]=licensed_texture_material('block/concrete.png',.70,(73,77,80))
    blocks[2].data.materials[0]=licensed_texture_material('block/concrete.png',.86,(73,77,80))
    ox,oy=origin
    def p(a,b,drop=0):return(ox+u[0]*a+v[0]*b,oy+u[1]*a+v[1]*b+drop)
    # Recessed lid frame and visible orthogonal wire lattice.
    for q in (.14,.28,.42,.56,.70,.84):
        line('SifterGridU',[p(q,.1),p(q,.9)],(43,48,50),7*scale,z+.12)
        line('SifterGridV',[p(.1,q),p(.9,q)],(54,59,61),7*scale,z+.12)
    polygon('SifterPlate',[p(.13,1,55*scale),p(.85,1,55*scale),p(.85,1,148*scale),p(.13,1,148*scale)],(64,65,66),z+.15)
    text('SifterText','idk',p(.47,1)[0],p(.47,1)[1]+120*scale,50*scale,(230,230,230),align='CENTER',z=z+.2)
    return blocks
