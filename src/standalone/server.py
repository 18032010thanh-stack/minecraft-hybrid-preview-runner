"""Visible SaltyMC tower reconstruction from reference frames 0–169.

This is the observed timber/stone façade, visible stepped X braces, gravel
foundation and cropped foreground wood panels. It is not a substitute castle
or a claim to reproduce the unavailable server world. Later unique builds are
separately blocked until their visible geometry is authored.
"""
import math
import random

import bpy
from mathutils import Vector

from .production import ROOT,MISSING,area,camera,cube,ink,solid,texture
from .trees import Voxels,oak,grass_tuft,flower


def environment_sky():
    scene=bpy.context.scene;world=scene.world
    for size in ('2k','1k'):
        path=ROOT/'assets'/'sky'/f'kloofendal_48d_partly_cloudy_puresky_{size}.hdr'
        if path.exists():
            tex=world.node_tree.nodes.new('ShaderNodeTexEnvironment');tex.image=bpy.data.images.load(str(path),check_existing=True)
            world.node_tree.links.new(tex.outputs['Color'],world.node_tree.nodes['Background'].inputs['Color'])
            world.node_tree.nodes['Background'].inputs['Strength'].default_value=.6
            scene['sky_asset']='Poly Haven Kloofendal48d partly cloudy pure sky CC0 candidate'
            break
    else:
        MISSING.add('CLOUD_SKY_HDRI_CANDIDATE')
        # A plain source-toned sky is an explicit incomplete environment stage.
        world.node_tree.nodes['Background'].inputs[0].default_value=(.21,.36,.56,1)
        world.node_tree.nodes['Background'].inputs[1].default_value=.8
    light=bpy.data.lights.new('ReferenceSoftSun','SUN');light.energy=1.35;light.angle=.09
    obj=bpy.data.objects.new('ReferenceSoftSun',light);scene.collection.objects.link(obj)
    obj.rotation_euler=(math.radians(34),math.radians(-38),math.radians(-40))
    area('AmbientOutdoorFill',(-4,-8,16),1000,22,(.78,.86,1),(0,0,2))


def pillar(x,y,z0,z1,material='oak_log',width=.8):
    # Segmenting at block boundaries keeps pixel density consistent.
    n=math.ceil(z1-z0)
    for iz in range(n):
        h=min(1,z1-z0-iz)
        cube('TowerLogColumn',(x,y,z0+iz+h/2),(width,width,h),texture(material,.42))


def horizontal_log(z,x0=-3.4,x1=3.4,y=-.18,depth=.85,height=.75):
    n=math.ceil(x1-x0)
    for i in range(n):
        ww=min(1,x1-x0-i)
        ob=cube('TowerHorizontalLog',(x0+i+ww/2,y,z),(ww,depth,height),texture('oak_log',.42))
        for uv in ob.data.uv_layers.active.data:uv.uv=(uv.uv.y,1-uv.uv.x)


def x_brace():
    wood=texture('spruce_planks',.48)
    # The source diagonal is assembled from stair-like block steps. Separate
    # rectangular pieces retain the silhouette's stair cadence.
    for direction in (-1,1):
        for i in range(11):
            xx=-2.35+i*.45;zz=4.75+i*.32
            if direction<0:xx=-xx
            cube('TimberXBrace',(xx,-.47,zz),(.76,.44,.48),wood)
            cube('TimberXStep',(xx-.18*direction,-.51,zz+.25),(.40,.47,.21),wood)
    # Upper end brackets extend below the upper horizontal beam in the source.
    for x in (-1.65,1.65):
        cube('TimberUpperBracket',(x,-.53,8.17),(.64,.52,.70),wood)
        cube('TimberUpperBracketStep',(x-.19,-.54,7.87),(.38,.54,.25),wood)


def tower_visible_geometry():
    # Measured façade width six block units, with a four-block visible west side.
    masonry=Voxels('TowerStonePanels')
    for x in range(-3,3):
        for z in range(2,9):
            masonry.add((x+.5,.26,z+.5),faces='stone_bricks')
    for y in range(4):
        for z in range(2,12):masonry.add((-3.06,y+.5,z+.5),faces='stone_bricks')
    masonry.finish()
    for x in (-3.15,3.15):pillar(x,-.03,1.5,15.5,width=.82)
    pillar(-3.15,4,1.5,15.5,width=.82)
    for z in (1.85,4.45,8.83,10.35,11.90,13.45):horizontal_log(z)
    x_brace()
    # Open horizontal upper bays and narrow log cross pieces, roof remains
    # outside the reference view so no unseen cap or invented roof is built.
    for z in (9.60,11.12,12.67,14.22):
        for x in (-2.3,0,2.3):
            cube('LouverUpright',(x,-.14,z),(.38,.55,.72),texture('oak_planks',.42))
        cube('UpperBayShadow',(0,.35,z),(5.7,.08,.85),solid((21,18,14)))
        for y in (1.2,2.6,3.7):
            cube('WestLouver',(-3.2,y,z),(.50,1.1,.26),texture('spruce_planks',.42))
    gravel=texture('gravel',.75)
    # Three source-visible irregular terraces. Their front faces sit at heights
    # 0.5/1.0/1.5 and preserve the block-stepped edge around the tower's feet.
    for i,(wide,depth,yy,zz) in enumerate([(8.5,2.0,-1.5,.25),(7.4,1.4,-.75,.75),(6.7,1.0,-.15,1.25)]):
        for ix in range(math.ceil(wide)):
            ww=min(1,wide-ix)
            cube('GravelFoundationStep',(-wide/2+ix+ww/2,yy,zz),(ww,depth,.5),gravel)
    for x,y,z in [(-4.2,-1.4,.5),(-4.1,-.2,1.0),(-3.6,-2.1,.5),(4.1,-1.5,.4)]:
        cube('FoundationIrregularBlock',(x,y,z),(.95,.95,.85),gravel)


def wood_foreground_panels():
    # Two large cropped wooden paddles observed at the extreme left of f72.
    for loc,size in [((-5.1,-2.0,6.1),(2.4,.36,2.7)),((-5.4,-2.0,3.4),(2.1,.36,2.0))]:
        ob=cube('ObservedForegroundWoodPanel',loc,size,texture('oak_planks',.44))
        for uv in ob.data.uv_layers.active.data:uv.uv=(uv.uv.y,1-uv.uv.x)
    metal=solid((40,44,50))
    cube('PanelDarkHinge',(-5.28,-2.215,4.93),(.12,.05,2.12),metal)
    for z in (4.66,5.04,5.42):cube('PanelHingeCrossbar',(-5.28,-2.22,z),(.70,.06,.10),metal)


def path_and_bank():
    world=Voxels('TowerPathAndGrass')
    for x in range(-15,17):
        for y in range(-16,22):
            height=max(0,int((y-2)*.30+(x-5)*.15)) if x>4 and y>0 else 0
            # Broad mud-brick approach and source-observed coarse-dirt patches.
            path_centre=-3+.47*(y+9)
            path_here=y<1 and abs(x-path_centre)<2.6
            if path_here:
                top='coarse_dirt' if (x,y) in [(-6,-10),(-6,-9),(-5,-9),(-3,-4),(-2,-3),(-1,-3),(1,-2),(2,-1)] else 'mud_bricks'
            else:top='moss_block' if (x+y)%7==0 else 'grass_block_top'
            for z in range(max(-1,height-2),height+1):
                world.add((x+.5,y+.5,z-.5),faces=['dirt',top]+['grass_block_side']*4 if z==height else 'dirt')
    world.finish()
    # The visible flower-and-gravel bank to the right of the source tower.
    rng=random.Random(72007)
    for i in range(38):
        x=rng.uniform(4,10);y=rng.uniform(-1,9);z=max(0,int((y-2)*.30+(x-5)*.15)) if y>0 else 0
        grass_tuft(x,y,z,(106,136,91),.55)
        if i%3==0:flower(x+.18,y+.1,z,(237,226,93) if i%2 else (226,111,169))
    for x,y in [(-6,-4),(-4,-3),(-1,-3),(3,-1),(4,-2)]:grass_tuft(x,y,0,(106,136,91),.5)
    cube('SourceHayBale',(4.4,.35,.5),(1,1,1),[texture('hay_block_top'),texture('hay_block_top')]+[texture('hay_block_side')]*4)


def observed_background():
    # Only silhouettes seen behind the main façade are authored at this stage.
    cube('LeftCobblestoneStructure',(-5.4,4,4),(2.7,3.4,6),texture('cobblestone',.58))
    trees=Voxels('TowerBackgroundTrees')
    oak(trees,9,9,2,5,'oak',2)
    oak(trees,12,13,3,9,'oak',3)
    trees.finish()
    purple=texture('chorus_plant',.58)
    for x,y,zbase,h in [(8,12,2,7),(12,11,3,6)]:
        for iz in range(h):cube('ObservedChorusStem',(x+(0 if iz<3 else .5),y,zbase+iz+.5),(.42,.42,1),purple)
        for dx,dz in [(0,3),(.5,3),(.5,5),(-.5,5)]:cube('ObservedChorusBranch',(x+dx,y,zbase+dz),(.7,.42,.42),purple)
        cube('ObservedChorusFlower',(x+.5,y,zbase+h),(.65,.65,.65),texture('chorus_flower'))
    cube('DistantLimeVerticalAccent',(10,21,10),(.12,.12,16),solid((131,165,121)))
    # Wooden small sign/support at the far left edge, seen above the grass line.
    cube('LeftSmallSignPost',(-8,1,1.4),(.20,.20,2.8),texture('oak_log',.4))
    cube('LeftSmallSignBoard',(-8,1,2.7),(1.4,.22,.48),texture('oak_planks',.4))


def environment07(t,ctx):
    if t>=2.833333:
        raise RuntimeError('VIDEO07_LATER_SHOT_NOT_AUTHORED: unique SaltyMC builds require source-matched native reconstruction; no generic scene substituted.')
    environment_sky();path_and_bank();tower_visible_geometry();wood_foreground_panels();observed_background()
    if t<1.6:
        camera((-5,-8.5,2.6),(0,1,2.6),lens=27,shift_y=-.241)
    else:
        camera((-4.2,-6.7,5.2),(-2.2,-3.4,0),lens=27,shift_y=0)
    scene=bpy.context.scene
    scene['source_anchor_frame']=72 if t<1.6 else 126
    scene['tower_geometry_method']='Measured visible façade, X-brace stair segments, louver bays, gravel terraces and cropped foreground panels'
    scene['video07_scope']='Only shots07.01 and07.02 native geometry exists; no final approval'
