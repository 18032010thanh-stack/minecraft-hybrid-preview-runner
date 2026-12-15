"""Shot-specific native environments for Minecraft trees be like.

Every layout follows an inspected reference shot. These are production blocking
meshes awaiting measured similarity checks, not accepted final worlds.
"""
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector,Quaternion

from .production import (ROOT, MISSING, area, block, camera, cube, ink, solid, texture)
from .voxel_culling import internal_opaque_faces


class Voxels:
    def __init__(self,name,cull_solids=True):
        self.name=name;self.v=[];self.f=[];self.fm=[];self.material_names=[];self.leaves=[]
        self.cull_solids=cull_solids
        self.solid_owners=[];self.solid_blocks=0;self.solid_faces_culled=0

    def add(self,loc,size=1,faces='grass_block_top'):
        if isinstance(size,(float,int)):size=(size,)*3
        if isinstance(faces,str) and 'leaves' in faces:
            self.leaves.append((tuple(loc),tuple(size),faces));return
        sx,sy,sz=[v/2 for v in size];x,y,z=loc
        vertices=[(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),(-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)]
        off=len(self.v);self.v.extend((a+x,b+y,c+z) for a,b,c in vertices)
        order=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        faces=[faces]*6 if isinstance(faces,str) else faces
        for ids,mat in zip(order,faces):
            if mat not in self.material_names:self.material_names.append(mat)
            self.f.append(tuple(off+q for q in ids));self.fm.append(self.material_names.index(mat))
            self.solid_owners.append(self.solid_blocks)
        self.solid_blocks+=1

    def _cull_solid_interiors(self):
        self.solid_faces_before=len(self.f)
        if not self.cull_solids or not self.f:return
        opaque=set()
        for index,name in enumerate(self.material_names):
            material=texture(name)
            if not material.use_nodes:continue
            shader=material.node_tree.nodes.get('Principled BSDF')
            output=next((node for node in material.node_tree.nodes
                         if node.type=='OUTPUT_MATERIAL' and node.is_active_output),None)
            if not shader or not output:continue
            surface=output.inputs['Surface']
            alpha=shader.inputs['Alpha'];transmission=shader.inputs.get('Transmission Weight')
            if (surface.is_linked and surface.links[0].from_node==shader
                    and not alpha.is_linked and alpha.default_value==1
                    and transmission is not None and not transmission.is_linked
                    and transmission.default_value==0):
                opaque.add(index)
        hidden=internal_opaque_faces(self.v,self.f,self.fm,opaque,self.solid_owners)
        if not hidden:return
        self.f=[face for index,face in enumerate(self.f) if index not in hidden]
        self.fm=[material for index,material in enumerate(self.fm) if index not in hidden]
        self.solid_owners=[owner for index,owner in enumerate(self.solid_owners) if index not in hidden]
        used=sorted({vertex for face in self.f for vertex in face})
        remap={old:new for new,old in enumerate(used)}
        self.v=[self.v[index] for index in used]
        self.f=[tuple(remap[vertex] for vertex in face) for face in self.f]
        self.solid_faces_culled=len(hidden)

    def _leaf_geometry(self):
        # Convert leaf alpha into real opaque pixel quads. This preserves the
        # same UV colors while eliminating deep alpha-overdraw in software GL.
        occupancy={(tuple(round(v,4) for v in loc),size,name) for loc,size,name in self.leaves}
        mask_cache={};opaque_materials={};culled=0;kept=0
        directions=[(0,0,-1),(0,0,1),(0,-1,0),(1,0,0),(0,1,0),(-1,0,0)]
        order=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        for loc,size,name in sorted(occupancy):
            if name not in mask_cache:
                mat=texture(name);texnode=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
                im=texnode.image;ww,hh=im.size;px=list(im.pixels)
                runs=[]
                for y in range(hh):
                    x=0
                    while x<ww:
                        while x<ww and px[(y*ww+x)*4+3]<.5:x+=1
                        begin=x
                        while x<ww and px[(y*ww+x)*4+3]>=.5:x+=1
                        if x>begin:runs.append((begin/ww,y/hh,x/ww,(y+1)/hh))
                mask_cache[name]=runs
                opaque=mat.copy();opaque.name='opaque_geometry_'+name
                principled=opaque.node_tree.nodes.get('Principled BSDF')
                for link in list(principled.inputs['Alpha'].links):opaque.node_tree.links.remove(link)
                principled.inputs['Alpha'].default_value=1
                opaque_materials[name]=opaque
            key='opaque_geometry_'+name
            if key not in self.material_names:self.material_names.append(key)
            mat_index=self.material_names.index(key)
            sx,sy,sz=[v/2 for v in size];x,y,z=loc
            vertices=[(-sx+x,-sy+y,-sz+z),(sx+x,-sy+y,-sz+z),(sx+x,sy+y,-sz+z),(-sx+x,sy+y,-sz+z),
                      (-sx+x,-sy+y,sz+z),(sx+x,-sy+y,sz+z),(sx+x,sy+y,sz+z),(-sx+x,sy+y,sz+z)]
            for direction,face in zip(directions,order):
                neighbor=tuple(round(loc[i]+direction[i]*size[i],4) for i in range(3))
                if (neighbor,size,name) in occupancy:culled+=1;continue
                kept+=1;a,b,c,d=[Vector(vertices[i]) for i in face]
                for u0,v0,u1,v1 in mask_cache[name]:
                    coords=[]
                    for uu,vv in [(u0,v0),(u1,v0),(u1,v1),(u0,v1)]:coords.append(a*(1-uu)*(1-vv)+b*uu*(1-vv)+c*uu*vv+d*(1-uu)*vv)
                    off=len(self.v);self.v.extend(tuple(p)for p in coords);self.f.append((off,off+1,off+2,off+3));self.fm.append(mat_index)
                    self.leaf_uv.append([(u0,v0),(u1,v0),(u1,v1),(u0,v1)])
        bpy.context.scene['leaf_optimization']='Native opaque alpha-pixel geometry with same-kind internal face culling'
        bpy.context.scene['leaf_faces_culled']=culled;bpy.context.scene['leaf_faces_kept']=kept
        return opaque_materials

    def finish(self):
        self._cull_solid_interiors()
        self.leaf_uv=[None]*len(self.f)
        opaque_materials=self._leaf_geometry()
        mesh=bpy.data.meshes.new(self.name);mesh.from_pydata(self.v,[],self.f);mesh.update()
        for mat in self.material_names:
            mesh.materials.append(opaque_materials[mat[len('opaque_geometry_'):]] if mat.startswith('opaque_geometry_') else texture(mat))
        mesh.polygons.foreach_set('material_index',self.fm)
        uv=mesh.uv_layers.new(name='BlockUV')
        for poly,coordinates in zip(mesh.polygons,self.leaf_uv):
            for li,co in zip(poly.loop_indices,coordinates or [(0,0),(1,0),(1,1),(0,1)]):uv.data[li].uv=co
        ob=bpy.data.objects.new(self.name,mesh);bpy.context.collection.objects.link(ob)
        ob['solid_faces_before']=self.solid_faces_before
        ob['solid_faces_culled']=self.solid_faces_culled
        ob['solid_faces_kept']=self.solid_faces_before-self.solid_faces_culled
        ob['solid_optimization']='EXACT_OPPOSING_OPAQUE_INTERIORS' if self.cull_solids else 'DISABLED_FOR_COMPARISON'
        scene=bpy.context.scene
        for field in ('solid_faces_before','solid_faces_culled','solid_faces_kept'):
            scene[field]=sum(int(obj.get(field,0)) for obj in scene.objects)
        return ob


def terrain(batch,xrange,yrange,height_fn,top='grass_block_top'):
    for x in xrange:
        for y in yrange:
            z=height_fn(x,y)
            if z is None:continue
            for k in range(max(-1,z-3),z+1):
                faces=['dirt',top,'grass_block_side','grass_block_side','grass_block_side','grass_block_side'] if k==z else 'dirt'
                batch.add((x+.5,y+.5,k-.5),faces=faces)


def oak(batch,x,y,z=0,h=4,kind='oak',radius=2):
    for k in range(h):batch.add((x,y,z+k+.5),faces=[kind+'_log_top',kind+'_log_top']+[kind+'_log']*4)
    for dz,r in [(-1,radius),(0,radius),(1,max(1,radius-1))]:
        for ix in range(-r,r+1):
            for iy in range(-r,r+1):
                if abs(ix)==r and abs(iy)==r and dz!=0:continue
                batch.add((x+ix,y+iy,z+h+dz+.5),faces=kind+'_leaves')


def spruce(batch,x,y,z=0,h=14):
    for k in range(h):batch.add((x,y,z+k+.5),faces=['spruce_log_top']*2+['spruce_log']*4)
    for k in range(4,h+1):
        r=max(0,int((h-k)/3)) if k%3 else max(0,int((h-k)/3)-1)
        for ix in range(-r,r+1):
            for iy in range(-r,r+1):
                if abs(ix)+abs(iy)<=r+max(1,r-1):batch.add((x+ix,y+iy,z+k+.5),faces='spruce_leaves')


def sky(clouds=True):
    s=bpy.context.scene;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.20,.42,.88,1)
    s.world.node_tree.nodes['Background'].inputs[1].default_value=.75
    ld=bpy.data.lights.new('BlockSun','SUN');ld.energy=2.1;ld.angle=.02
    ob=bpy.data.objects.new('BlockSun',ld);s.collection.objects.link(ob);ob.rotation_euler=(math.radians(28),math.radians(-19),math.radians(-30))
    area('SkyFill',(0,-6,12),1000,20,(.75,.85,1),(0,0,0))
    if clouds:
        for i,(x,y,z,ww,dd) in enumerate([(-15,9,22,12,4),(3,18,25,14,5),(17,16,24,8,4),(-6,38,28,15,6),(26,42,31,18,8),(-28,36,28,13,4)]):
            cube('PixelCloud', (x,y,z), (ww,dd,.55), ink((221,227,236)))
            cube('PixelCloudOffset',(x+ww*.25,y+dd*.6,z),(ww*.6,dd,.55),ink((221,227,236)))


def water(loc,size):
    cube('Water',loc,size,solid((48,100,174)))


def grass_tuft(x,y,z,color=(93,128,47),height=.6):
    # Crossed silhouette planes built from block-sized blades, no texture plate.
    for a in (0,math.pi/2):
        for d,h in [(-.20,.50),(-.09,.75),(0,1),(.10,.7),(.22,.43)]:
            xx=x+math.cos(a)*d;yy=y+math.sin(a)*d
            o=cube('GrassBlade',(xx,yy,z+h*height/2),(.06,.012,h*height),solid(color));o.rotation_euler.z=a


def flower(x,y,z,color):
    cube('FlowerStem',(x,y,z+.12),(.035,.035,.24),solid((64,106,27)))
    for dx,dy in [(-.09,0),(.09,0),(0,-.09),(0,.09)]:cube('FlowerPetal',(x+dx,y+dy,z+.255),(.11,.11,.025),ink(color))
    cube('FlowerCentre',(x,y,z+.27),(.07,.07,.03),ink((241,180,24)))


def leaf_tunnel(kind='oak',depth=3,open_floor=True,wide=False):
    v=Voxels('LeafTunnel')
    if open_floor:
        for x in range(-7,7):
            for y in range(-9,9):v.add((x+.5,y+.5,-.5),faces=['dirt','grass_block_top']+['grass_block_side']*4)
    for z in range(depth):
        for y in range(-3,3):
            for x in ((-3,3) if wide else (-2,2)):v.add((x,y,z+.5),faces=kind+'_leaves')
        for x in (range(-2,3) if wide else range(-1,2)):
            for y in ((-2.5,3) if wide else (-3,3)):v.add((x,y,z+.5),faces=kind+'_leaves')
    for x in range(-3,4):
        for y in (-4,4):v.add((x,y,depth-.5),faces=kind+'_leaves')
    return v


def shadow(loc,radius=.55):
    bpy.ops.mesh.primitive_circle_add(vertices=48,radius=radius,fill_type='NGON',location=loc)
    ob=bpy.context.object;ob.name='DrawnActorContactShadow'
    m=solid((17,30,8),'SoftDrawnActorShadow')
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Alpha'].default_value=.18
    if hasattr(m,'surface_render_method'):m.surface_render_method='DITHERED'
    ob.data.materials.append(m);ob.scale.y=.8


def sprite_item(name,loc,scale=.7,rotation=(0,0,0)):
    path=ROOT/'assets'/'textureless'/'assets'/'minecraft'/'textures'/'item'/(name+'.png')
    parent=bpy.data.objects.new('NativeVoxel_'+name,None);bpy.context.collection.objects.link(parent);parent.location=loc;parent.rotation_euler=rotation
    if path.exists():
        image=bpy.data.images.load(str(path),check_existing=True);ww,hh=image.size
        pix=list(image.pixels)
        for y in range(hh):
            for x in range(ww):
                idx=(y*ww+x)*4
                if pix[idx+3]<.5:continue
                rgb=tuple(int(max(0,min(1,c))*255) for c in pix[idx:idx+3])
                c=cube(name+'Pixel',((x-(ww-1)/2)*scale/ww,0,(y-(hh-1)/2)*scale/hh),(scale/ww,.035,scale/hh),solid(rgb))
                c.parent=parent
    else:
        MISSING.add('item/'+name)
        for i in range(10):
            c=cube('IronAxeHandle',(-.25+i*.045,0,-.30+i*.045),(.06,.04,.06),solid((113,83,31)));c.parent=parent
        for x,z in [(0,.23),(.07,.23),(.14,.23),(-.07,.16),(0,.16),(.07,.16),(-.14,.09),(-.07,.09),(0,.09)]:
            c=cube('IronAxeHead',(x,0,z),(.072,.05,.072),solid((220,222,217)));c.parent=parent
    return parent


def axe_overlay(x,y,width,roll=0,depth=.5):
    s=bpy.context.scene;cam=s.camera;c=cam.data.view_frame(scene=s)
    left,right=min(p.x for p in c),max(p.x for p in c)
    bottom,top=min(p.y for p in c),max(p.y for p in c)
    k=depth/-c[0].z
    local=Vector(((left+x/1080*(right-left))*k,(top-y/1920*(top-bottom))*k,-depth))
    pos=cam.location+cam.rotation_euler.to_quaternion()@local
    item=sprite_item('iron_axe',pos,width/1080*(right-left)*k)
    # Item's original plane is XZ; rotate its Z-up into camera local Y-up.
    item.rotation_mode='QUATERNION'
    item.rotation_quaternion=(cam.rotation_euler.to_quaternion() @ Quaternion((0,0,1),roll) @ Quaternion((1,0,0),-math.pi/2))
    return item


def birch_meadow():
    v=Voxels('BirchMeadow')
    terrain(v,range(-12,13),range(-10,19),lambda x,y:0 if y<2 else (1 if y<7 else 2))
    oak(v,-2,2,0,11,'birch',2)
    for x,y,h in [(-8,9,7),(-4,13,5),(3,10,7),(7,5,6),(10,11,8),(-10,3,6)]:oak(v,x,y,1,h,'birch',2)
    for x,y in [(-10,12),(8,15),(2,17),(-6,17)]:oak(v,x,y,2,5,'oak',2)
    v.finish()
    rng=random.Random(207)
    for i in range(85):
        x=rng.uniform(-8,8);y=rng.uniform(-7,8);z=0 if y<2 else 1 if y<7 else 2
        flower(x,y,z,(255,219,56) if i%2 else (247,249,229))
    camera((0,-7.2,2.6),(.3,2,4.7),lens=30,shift_y=0)


def spruce_landscape():
    v=Voxels('TallSpruceLandscape')
    terrain(v,range(-20,21),range(-8,22),lambda x,y: max(0,int((y+3)*.5+abs(x)*.12)),top='podzol_top')
    # The referenced trunk is partly chopped into alternating staggered steps.
    for k in range(23):v.add((0 if k%4<2 else -.8,2,k+.5),faces=['spruce_log_top']*2+['spruce_log']*4)
    for h,r in [(21,3),(22,3),(23,2),(24,1)]:
        for x in range(-r,r+1):
            for y in range(-r,r+1):v.add((x,2+y,h),faces='spruce_leaves')
    for x,y,h in [(-7,0,22),(7,2,29),(-11,9,21),(11,10,25),(-6,17,21),(5,18,29),(-14,-4,18),(13,-3,24)]:spruce(v,x,y,max(0,int((y+3)*.5+abs(x)*.12)),h)
    for x,y in [(-2,-1),(3,-3),(4,1),(-3,6)]:
        for dx,dy,dz in [(0,0,0),(1,0,0),(0,1,0),(0,0,1)]:v.add((x+dx,y+dy,dz+.5),faces='mossy_cobblestone')
    v.finish();water((-5,-5,-.18),(6,12,.15))
    # Inverse projection from source trunk top~500px/base~1630px, height23.
    # The former elevated/far camera made the trunk far too short in frame.
    camera((-.6,-20.75,12),(-.6,2,13.3),lens=37,shift_y=0)


def acacia_scene():
    v=Voxels('AcaciaSavanna')
    terrain(v,range(-12,13),range(-6,12),lambda x,y:0 if x<2 else -1)
    for k in range(2):v.add((-1,1,k+.5),faces=['acacia_log_top']*2+['acacia_log']*4)
    for x in range(-3,2):
        for y in range(-1,3):v.add((x,y,5.5),faces='acacia_leaves')
    for x in (-1,0):v.add((x,1,5),faces=['acacia_log_top']*2+['acacia_log']*4)
    for k in range(4):v.add((3,3,k+.5),faces=['acacia_log_top']*2+['acacia_log']*4)
    for x,z in [(4,3),(4,4),(5,4)]:v.add((x,3,z+.5),faces='acacia_log')
    for x in range(1,7):
        for y in range(2,5):v.add((x,y,4.8),faces='acacia_leaves')
    v.finish();water((5,20,-2),(80,35,.1))
    for i in range(40):
        rng=random.Random(i);grass_tuft(rng.uniform(-5,7),rng.uniform(-2,9),0,(134,140,53),.7)
    camera((0,-6.7,2.3),(0,2,2.7),lens=28,shift_y=0)


def recolor_leaf_material(name,rgb):
    base=bpy.data.materials.get('opaque_geometry_oak_leaves') or texture('oak_leaves');m=base.copy();m.name=name
    for node in m.node_tree.nodes:
        if node.type=='MIX_RGB':node.inputs[2].default_value=tuple(c/255 for c in rgb)+(1,)
    return m


def autumn_scene(t):
    MISSING.add('EXACT_AUTUMN_MOD_BIOME')
    ground=texture('dirt');v=Voxels('AutumnForestNative')
    terrain(v,range(-12,13),range(-8,20),lambda x,y:max(0,int((y-6)*.3)),top='dirt')
    for x,y,h in [(-5,0,6),(5,0,7),(-4,6,6),(4,7,7),(-2,12,8),(1,16,6),(-8,10,9),(8,12,8)]:oak(v,x,y,max(0,int((y-6)*.3)),h,'oak',3)
    ob=v.finish()
    autumn=recolor_leaf_material('AutumnOrangeCandidate',(225,109,25))
    burgundy=recolor_leaf_material('AutumnBurgundyCandidate',(137,43,50))
    leaf_slots=[]
    for i,m in enumerate(ob.data.materials):
        if 'oak_leaves' in m.name:ob.data.materials[i]=autumn;leaf_slots.append(i)
    ob.data.materials.append(burgundy);burgundy_index=len(ob.data.materials)-1
    for polygon in ob.data.polygons:
        if polygon.material_index in leaf_slots and polygon.center.x>2:polygon.material_index=burgundy_index
    for i in range(22):
        rng=random.Random(i+555);x=rng.uniform(-8,8);y=rng.uniform(-2,10);z=1+(i*.41-t*.62)%7
        cube('FallingAutumnLeaf',(x,y,z),(.11,.035,.11),solid((230,135,35)))
    for x,y in [(-2,-1),(3,1),(4,3)]:grass_tuft(x,y,0,(164,74,29),.8)
    cube('AutumnFallenLog',(-3,.5,.35),(1.3,.6,.7),texture('oak_log'))
    camera((0,-8.7,2.5),(0,2,2.5),lens=32,shift_y=0)


def warped_scene():
    s=bpy.context.scene;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.055,.008,.012,1)
    s.world.node_tree.nodes['Background'].inputs[1].default_value=.3
    for light in bpy.data.lights:
        if light.type=='SUN':light.energy=.50;light.color=(1,.62,.52)
    v=Voxels('WarpedForest')
    for x in range(-12,13):
        for y in range(-6,18):
            zz=0 if y<7 else int((y-6)*.6)
            if x>6 and y<8:continue
            v.add((x+.5,y+.5,zz-.5),faces=['netherrack','warped_nylium']+['warped_nylium_side']*4)
    for x,y,h in [(-3,1,5),(4,7,8),(-6,10,9),(1,14,9),(-9,1,8),(8,12,10)]:
        for z in range(h):v.add((x,y,z+.5),faces=['warped_stem_top']*2+['warped_stem']*4)
        for dx in range(-2,3):
            for dy in range(-2,3):
                for dz in (0,1):v.add((x+dx,y+dy,h+dz),faces='warped_wart_block')
        for dx,dy in [(-1,0),(1,1)]:v.add((x+dx,y+dy,h-.5),faces='shroomlight')
    for x in range(-12,13):
        for z in range(2,18):v.add((x,18+int(math.sin(x*.4)*2),z),faces='netherrack')
    v.finish();cube('LavaLake',(10,1,-.35),(10,18,.2),ink((255,111,19)))
    cube('LavaFall',(7,13,5),(.75,.8,10),ink((255,123,23)))
    for i in range(45):
        rng=random.Random(i+233);grass_tuft(rng.uniform(-7,5),rng.uniform(-4,10),0,(26,177,149),.6)
    camera((0,-8,2.7),(0,4,3.5),lens=29,shift_y=0)


def zombie(loc,scale=1,angle=0,baby=False):
    # Correct Minecraft body proportions, native block limbs. Skin artwork is a
    # reconstruction draft; it is deliberately tracked as unresolved.
    MISSING.add('ZOMBIE_SKIN_MATCH')
    parent=bpy.data.objects.new('BabyZombie' if baby else 'AdultZombie',None);bpy.context.collection.objects.link(parent)
    parent.location=loc;parent.rotation_euler.z=angle;parent.scale=(scale,)*3
    green=solid((76,139,61));shirt=solid((20,168,171));trousers=solid((63,55,144));shoe=solid((78,82,70))
    for x in (-.14,.14):
        leg=cube('ZombieLeg',(x,0,.38),(.24,.25,.68),trousers);leg.parent=parent
        foot=cube('ZombieFoot',(x,-.01,.07),(.24,.28,.14),shoe);foot.parent=parent
    torso=cube('ZombieTorso',(0,0,1.04),(.54,.27,.66),shirt);torso.parent=parent
    head=cube('ZombieHead',(0,0,1.61),(.50,.50,.50),green);head.parent=parent
    for x in (-.39,.39):
        arm=cube('ZombieRaisedArm',(x,-.29,1.25),(.25,.70,.25),shirt);arm.rotation_euler.x=math.radians(-20);arm.parent=parent
        hand=cube('ZombieHand',(x,-.65,1.38),(.25,.24,.25),green);hand.parent=parent
    for x in (-.12,.12):
        eye=cube('ZombieEye',(x,-.253,1.66),(.11,.008,.05),solid((32,45,28)));eye.parent=parent
    mouth=cube('ZombieMouth',(0,-.254,1.48),(.16,.008,.07),solid((48,67,38)));mouth.parent=parent
    return parent


def zombie_branch(t=13.3):
    v=Voxels('DarkOakZombieScene')
    terrain(v,range(-9,10),range(-7,13),lambda x,y:0)
    for x in (1,2):
        for y in (3,4):
            for z in range(7):v.add((x,y,z+.5),faces=['dark_oak_log_top']*2+['dark_oak_log']*4)
    # Suspended left limb and cap form the observed rectangular arch around
    # the hanging actor. A low bar across the hips was a material contact error.
    for z in (3.9,4.9,5.9):v.add((-1,3,z),faces=['dark_oak_log_top']*2+['dark_oak_log']*4)
    for x in (-1,0,1):
        for y in (3,4):v.add((x,y,6.7),faces='dark_oak_log')
    for x in range(-6,7):
        for y in range(0,9):v.add((x,y,7.5),faces='dark_oak_leaves')
    oak(v,-3.1,6,0,4,'birch',2);v.finish()
    for i,(x,y) in enumerate([(-1.3,0),(-.6,-.6),(.2,-.5),(.9,0),(1.2,.7),(-.5,.7)]):
        z=zombie((x,y+1,0),1,(-.6+i*.3));z.location.y+=.04*math.sin(t*7+i)
        for child in z.children:
            if child.name.startswith('ZombieRaisedArm'):child.rotation_euler.x+=.05*math.sin(t*8+i)
        if i==5 and (abs(t-13.0)<.09 or abs(t-13.5)<.09):
            z.location.z=.35
            for child in z.children:
                for slot in child.material_slots:
                    m=slot.material.copy();slot.material=m;p=m.node_tree.nodes.get('Principled BSDF')
                    old=p.inputs['Base Color'].default_value;p.inputs['Base Color'].default_value=(max(old[0],.42),old[1]*.30,old[2]*.30,1)
    zombie((.2,.8,0),.55,.2,True)
    camera((0,-3.5,2.3),(0,1.8,2.2),lens=35,shift_y=0)


def river_oak(t):
    v=Voxels('RiverOak')
    terrain(v,range(-16,17),range(-7,7),lambda x,y:0)
    # Floating canopy and residual logs, correct gag's removed trunk.
    for x in range(-3,4):
        for y in range(-1,5):v.add((x,y,5.7),faces='oak_leaves')
    for z in (4.3,5.3):v.add((0,1,z),faces=['oak_log_top']*2+['oak_log']*4)
    for x in range(-22,23):
        for y in range(14,25):
            h=max(0,int(11-abs(x+10)*.5-(y-14)*.2))
            for z in range(h):v.add((x,y,z+.5),faces='stone' if x<-6 else 'dirt')
    v.finish();water((0,10,-.22),(70,8,.18))
    cube('ChoppedTrunkDirtPatch',(0,1,.01),(1,1,.025),texture('dirt'))
    for i in range(15):
        rng=random.Random(i+901);phase=(t*1.8+i*.19)%1
        cube('FallingWoodParticle',(rng.uniform(-1.2,1.2),1+rng.uniform(-.5,.5),5.1-phase*4),(.13,.13,.13),texture('oak_log'))
    camera((0,-7.4,2.05),(0,2,2.85),lens=30,shift_y=0)


def environment06(t,ctx):
    sky(clouds=not (10.133<=t<11.466))
    if t<.666667 or t>=15.2:
        v=leaf_tunnel('oak',5,False)
        # Floorless canopy tube seen vertically upward.
        for x,y in [(0,0),(0,1),(1,0)]:v.add((x,y,5.5),faces=['oak_log_top']*2+['oak_log']*4)
        v.finish();camera((0,0,.5),(0,0,6),lens=25,shift_y=0)
        phase=(t if t<1 else t-15.2)*7
        axe_overlay(875-80*math.sin(phase),1290-170*math.sin(phase),800,roll=-.25+.5*math.sin(phase))
        for i in range(20):
            r=random.Random(i);z=4.8-((t*2+i*.17)%1)*3
            cube('FlyingWoodChip',(r.uniform(-.8,.8),r.uniform(-.8,.8),z),(.11,.11,.11),texture('oak_log'))
    elif t<2.3:
        # Source camera sits inside the crown. Taller inner faces preserve the
        # measured floor aperture while foreground leaf pixels enlarge at edges.
        v=leaf_tunnel('oak',6,wide=True);v.finish()
        camera((0,-.75,5.9),(0,.1,0),lens=36,shift_y=0)
        shadow((0,-.65,.015),.60)
        axe=axe_overlay(405,1044,185,roll=math.radians(180))
        axe.scale.x=.52
    elif t<3.633333:birch_meadow()
    elif t<4.066667:
        v=leaf_tunnel('oak',4)
        for k in range(4):v.add((0,0,k+.5),faces='dirt')
        v.finish();camera((3.9,-4.7,5.2),(0,0,4.4),lens=31,shift_y=0)
        axe_overlay(408,1020,225,roll=.25)
    elif t<5.6:
        v=leaf_tunnel('oak',3)
        for y in range(-3,4):
            for x in range(-1,2):v.add((x,y,3.5),faces='oak_leaves')
        v.add((-1,2,1.6),faces=['oak_log_top']*2+['oak_log']*4)
        v.finish();camera((.1,-2.1,1.55),(0,2,1.6),lens=25,shift_y=0)
    elif t<6.966667:spruce_landscape()
    elif t<8.3:
        acacia_scene()
        if t<7.8:x,y,roll=566+12*math.sin(t*30),585+8*math.cos(t*30),0
        elif t<8.033333:
            a=(t-7.8)/.233333;x=590+85*a;y=585+480*a;roll=math.pi*.5*a
        elif t<8.133333:x,y,roll=868,1300,math.radians(-65)
        else:x,y,roll=817,1238,math.radians(0)
        item=axe_overlay(x,y,150,roll=roll)
        if 8.033333<=t<8.133333:
            for child in item.children:
                for slot in child.material_slots:
                    m=slot.material.copy();slot.material=m;p=m.node_tree.nodes.get('Principled BSDF')
                    old=p.inputs['Base Color'].default_value;p.inputs['Base Color'].default_value=(max(old[0],.5),old[1]*.23,old[2]*.23,1)
    elif t<10.133333:autumn_scene(t)
    elif t<11.466667:warped_scene()
    elif t<12.933333:
        v=leaf_tunnel('spruce',7);v.add((1.3,1,6.5),faces=['spruce_log_top']*2+['spruce_log']*4);v.finish()
        cam=camera((0,-.7,10),(0,.2,0),lens=35,shift_y=0);cam.rotation_euler.rotate_axis('Z',math.radians(23))
    elif t<13.9:
        zombie_branch(t)
        if t<13.1:x,y,roll=610,506,math.radians(45)
        elif t<13.43:x,y,roll=575,845,math.radians(225)
        else:x,y,roll=695,492,math.radians(45)
        axe_overlay(x,y,160,roll=roll)
    else:
        river_oak(t);axe_overlay(524,841,205,roll=.3*math.sin((t-13.9)*8))
    bpy.context.scene['environment_stage']='REFERENCE_SPECIFIC_NATIVE_BLOCKING; exact terrain, light and assets require visual canary approval'
