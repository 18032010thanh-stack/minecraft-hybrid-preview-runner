"""Reference-specific final room view, VIDEO05 frames603–733.

The chest remains shut. Its left section breaks at the start of the cobblestone
gag; no opening-lid action is inserted. Camera/layout are awaiting GitHub QA.
"""
import math
import bpy
from mathutils import Vector
from .production import ROOT,MISSING,cube,texture,solid,ink,area,camera

def chest_material():
    key='CC0ChestAtlasCandidate'
    if bpy.data.materials.get(key):return bpy.data.materials[key]
    path=ROOT/'assets/textureless/assets/minecraft/textures/entity/chest/normal.png'
    if not path.exists():MISSING.add('entity/chest/normal');return texture('oak_planks',.42)
    m=bpy.data.materials.new(key);m.use_nodes=True
    ns=m.node_tree.nodes;p=ns.get('Principled BSDF');p.inputs['Roughness'].default_value=1
    p.inputs['Specular IOR Level'].default_value=0
    tx=ns.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(path),check_existing=True);tx.interpolation='Closest'
    m.node_tree.links.new(tx.outputs['Color'],p.inputs['Base Color'])
    m.node_tree.links.new(tx.outputs['Color'],p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=.06
    return m

def atlas_cube(name,loc,size,rects):
    ob=cube(name,loc,size,chest_material())
    for poly,rect in zip(ob.data.polygons,rects):
        x,y,w,h=rect
        points=[(x/64,1-(y+h)/64),((x+w)/64,1-(y+h)/64),((x+w)/64,1-y/64),(x/64,1-y/64)]
        for li,co in zip(poly.loop_indices,points):ob.data.uv_layers.active.data[li].uv=co
    return ob

def shut_chest(name,center,length):
    x,y=center;depth=.47;height=.83
    base=atlas_cube(name+'Base',(x,y,.31),(depth,length,.62),[(28,19,14,14),(14,19,14,14),(14,33,14,10),(28,33,14,10),(42,33,14,10),(0,33,14,10)])
    lid=atlas_cube(name+'Lid',(x,y,.725),(depth,length,.21),[(28,0,14,14),(14,0,14,14),(14,14,14,5),(28,14,14,5),(42,14,14,5),(0,14,14,5)])
    # Camera sees the inward (-X) side. The source silver catch is vertical.
    cube(name+'Catch',(x-depth/2-.022,y,.53),(.045,.085,.24),solid((176,177,165)))
    return base,lid

def break_chips(t):
    if not 22.7<=t<23.4:return
    # Observed source orange square chips during destruction, represented as
    # independent native mesh quads. Coordinates interpolate observed frames.
    dt=t-22.8
    seeds=[(755,1134,-135,90,33,(169,112,39)),(772,1184,-185,180,31,(149,91,27)),(748,1242,-105,235,30,(121,77,22)),(854,1113,-80,80,26,(158,115,36))]
    s=bpy.context.scene;cam=s.camera;c=cam.data.view_frame(scene=s);depth=.32
    left,right=min(p.x for p in c),max(p.x for p in c);bottom,top=min(p.y for p in c),max(p.y for p in c)
    factor=depth/-c[0].z;rot=cam.rotation_euler.to_quaternion()
    for i,(x,y,vx,vy,ww,rgb)in enumerate(seeds):
        x+=vx*dt;y+=vy*dt+170*dt*dt
        verts=[]
        for xx,yy in [(x,y),(x+ww,y),(x+ww,y+ww),(x,y+ww)]:
            local=Vector(((left+xx/1080*(right-left))*factor,(top-yy/1920*(top-bottom))*factor,-depth))
            verts.append(tuple(cam.location+rot@local))
        mesh=bpy.data.meshes.new('WoodChip');mesh.from_pydata(verts,[],[(0,1,2,3)]);mesh.materials.append(ink(rgb))
        obj=bpy.data.objects.new('ObservedMiningChip'+str(i),mesh);bpy.context.collection.objects.link(obj)

def final_room(t):
    wood=texture('oak_planks',.25);bark=texture('oak_log',.07)
    stone=texture('stone_bricks',.72);floor=texture('polished_andesite',.62)
    seam=solid((98,107,93),'FinalTileBorder')
    for x in range(-6,4):
        for y in range(-9,1):
            cube('FinalFloor',(x+.5,y+.5,-.05),(1,1,.1),floor)
            cube('FinalTileJointX',(x+.5,y,.002),(1,.035,.004),seam)
            cube('FinalTileJointY',(x,y+.5,.002),(.035,1,.004),seam)
    for x in range(-6,2):
        cube('FinalRearStone',(x+.5,.04,.35),(1,.12,.7),stone)
        for iz in range(4):cube('FinalRearPlanks',(x+.5,.04,.7+(iz+.5)*.575),(1,.12,.575),wood)
    for y in range(-9,1):
        cube('FinalRightStone',(1.47,y+.5,.35),(.12,1,.7),stone)
        # Right window opening y=-4.8 to-2.9, z=1.08 to1.68.
        for iz in range(4):
            z0=.7+iz*.575;z1=z0+.575
            if y+1>-4.8 and y<-2.9 and z0<1.68 and z1>1.08:continue
            cube('FinalRightPlanks',(1.47,y+.5,(z0+z1)/2),(.12,1,z1-z0),wood)
    # Preserve the rectangular opening exactly instead of leaving skipped-grid gaps.
    for yy,dy in [(-5.1,.6),(-2.45,.9)]:
        cube('WindowSideOak',(1.47,yy,1.38),(.12,dy,.60),texture('oak_log',.25))
    cube('WindowLowerOak',(1.47,-3.85,.89),(.12,1.9,.38),bark)
    cube('WindowUpperOak',(1.47,-3.85,1.995),(.12,1.9,.63),wood)
    cube('FinalWindowSky',(1.55,-3.85,1.38),(.025,1.9,.60),ink((113,166,238)))
    cube('FinalWindowGrass',(1.535,-3.85,1.14),(.02,1.9,.12),ink((103,141,63)))
    for yy in (-4.8,-3.85,-2.9):cube('FinalWindowMullion',(1.395,yy,1.38),(.025,.035,.63),solid((127,160,158)))
    for zz in (1.08,1.68):cube('FinalWindowRail',(1.395,-3.85,zz),(.025,1.94,.035),solid((127,160,158)))
    for x in range(-6,3):
        for y in range(-9,1):cube('FinalCeiling',(x+.5,y+.5,3.04),(1,1,.08),bark)
    for y in range(-9,1):cube('FinalLongCeilingBeam',(-.39,y+.5,2.63),(.74,1,.74),bark)
    cube('FinalBackLeftLog',(-2.10,-.05,1.1),(.56,.2,2.2),texture('oak_log',.22))
    # Reference first shows a double chest; the far section is destroyed rather
    # than opened. The surviving section and furnace remain in the same places.
    if t<22.7:shut_chest('FinalDoubleChest',(1.14,-3.32),1.8)
    else:shut_chest('FinalRemainingChest',(1.14,-3.80),.84)
    cube('FinalFurnace',(1.10,-4.70,.48),(.94,.94,.96),[texture('furnace_side',.4),texture('furnace_top',.4),texture('furnace_side',.4),texture('furnace_side',.4),texture('furnace_side',.4),texture('furnace_front',.4)])
    cam=camera((.093,-5.92,1.7),(.093,0,1.7),lens=34,shift_y=-.173)
    cam.data.shift_x=.074
    if t<21.25:
        from .trees import axe_overlay
        axe_overlay(880,794,285,roll=math.radians(-22),depth=.34)
    break_chips(t)
    area('FinalWarmFill',(-1,-3,2.65),340,4,(1,.88,.69),(0,-2,.8))
    area('FinalWindowFill',(1.35,-3.8,1.42),50,1,(.74,.86,1),(0,-3,.7))
    area('FinalBounce',(-.4,-3,.2),65,4,(1,.88,.7),(0,-3,2.7))
    bpy.context.scene['final_chest_action']='Closed double chest; far segment mined at22.7s. Camera/layout awaiting comparison.'
