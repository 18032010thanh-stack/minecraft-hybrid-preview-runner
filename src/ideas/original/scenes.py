"""Authored original-video motion proofs, rendered only by the project dispatcher.

VIDEO 07 currently implements a 90-frame diagnostic, not its 22-second story.
It uses semantic hero controls and licensed prop textures. No source recording,
frame trace, or original rendered image is read by this module.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

from ...common.native_contours import reset_scene
from .. import native as N
from .rig import HeroRig, Pose
from .motion import ease, smooth, progress, blend

PROOF_FRAMES = 90
PROOF_FPS = 30
PROOF_STATUS = 'ORIGINAL07_AUTHORED_CONTACT_PROOF_NOT_FINAL_NOT_VISUALLY_APPROVED'
TEXTURE_FILES = (
    'block/piston_side.png', 'block/piston_top.png',
    'block/piston_inner.png', 'block/piston_bottom.png',
    'block/lever.png', 'block/cobblestone.png', 'block/oak_planks.png',
)


def _lit_material(texture):
    """No synthetic substitute if a selected CC0 file is absent."""
    path = N.TEXTURE_ROOT / texture
    if not path.is_file():
        raise FileNotFoundError(f'Original proof requires its checked Textureless asset: {path}')
    name = 'original07_cc0_' + texture.replace('/', '_')
    material = bpy.data.materials.get(name)
    if material:
        return material
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 1
    bsdf.inputs['Specular IOR Level'].default_value = .12
    tex = material.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(path), check_existing=True)
    tex.interpolation = 'Closest'
    material.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    material['asset_source'] = 'https://github.com/Null-MC/Textureless'
    material['asset_licence'] = 'CC0-1.0'
    material['asset_path'] = texture
    return material


def _cuboid(name, center, size, textures, axes=None):
    """Six actual cuboid faces; authored prop layout, not an imported game model."""
    axes = axes or (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
    center = Vector(center)
    coordinates = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                   (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
    vertices = [tuple(center + sum((axis * (sign * length / 2)
                 for axis, sign, length in zip(axes, signs, size)), Vector()))
                for signs in coordinates]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(3,7,6,2),(0,4,7,3),(1,2,6,5)]
    # Material ordering is -Z,+Z,-Y,+Y,-X,+X.
    materials = [_lit_material(texture) for texture in textures]
    obj = N.mesh(name, vertices, faces, mats=materials, indices=list(range(6)))
    uv = obj.data.uv_layers.new(name='UVMap')
    for polygon in obj.data.polygons:
        for index, coordinate in zip(polygon.loop_indices, ((0,0),(1,0),(1,1),(0,1))):
            uv.data[index].uv = coordinate
    obj['geometry_provenance'] = 'AUTHORED_CUBOID_PROP_WITH_CC0_MATERIALS'
    return obj


def _bar(name, a, b, radius=.055, color=(94,99,103)):
    a, b = Vector(a), Vector(b)
    delta = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=delta.length,
                                       end_fill_type='NGON', location=(a+b)/2)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = delta.to_track_quat('Z', 'Y').to_euler()
    obj.data.materials.append(N.material(color))
    return obj


def _normalise_anchor(pose, pixel):
    return ((pixel[0]-pose.center[0])/(pose.radius*pose.squash[0]),
            (pixel[1]-pose.center[1])/(pose.radius*pose.squash[1]))


def _lever_tip(t):
    return blend((867,1099), (918,1130), smooth(progress(t,.9,1.15)))


def _pose(t):
    contact = smooth(progress(t,1.50,1.67)) * (1-smooth(progress(t,2.02,2.35)))
    settle = math.exp(-8*max(0,t-2.02)) * math.sin(23*max(0,t-2.02)) if t>=2.02 else 0
    pose = Pose(center=(715+19*contact+4*settle, 750+3*contact), radius=142)
    pose.body_lean = .075*contact
    pose.squash = (1+.035*contact, 1-.018*contact)
    pose.head_angle = -.045*ease(progress(t,0,.35)) + .09*contact - .025*settle
    pose.gaze = (.65,-.15) if t<1.25 else (-.55,.15) if t<1.70 else (.1,.05)
    pose.expression = ('worry' if t<.35 else 'determined' if t<1.20
                       else 'skeptical' if t<1.50 else 'shock' if t<1.85
                       else 'bliss' if t<2.45 else 'smile')
    # Held drawings and deliberately sharp emotional changes coexist with a
    # continuous hand path. Feet remain at explicit stage contacts.
    pose.hands['L'] = blend((-.44,.90),(-.72,1.85),smooth(progress(t,1.25,2.35)))
    pose.hands['R'] = (.73,2.22)
    start = (pose.center[0]+.73*pose.radius,pose.center[1]+2.22*pose.radius)
    tip = _lever_tip(t)
    if .35 <= t < .90:
        u=progress(t,.35,.90)
        anticipation=(start[0]-13,start[1]-19)
        target=blend(start,anticipation,ease(u/.18)) if u<.18 else blend(anticipation,tip,smooth((u-.18)/.82))
        pose.hands['R']=_normalise_anchor(pose,target)
    elif .90 <= t < 2.35:
        pose.hands['R']=_normalise_anchor(pose,tip)
    elif t>=2.35:
        target=blend(tip,(pose.center[0]+.73*pose.radius,pose.center[1]+2.22*pose.radius),smooth(progress(t,2.35,2.78)))
        pose.hands['R']=_normalise_anchor(pose,target)
    pose.foreground_hand='R'
    pose.bend={'L':1,'R':-1}
    for side,pixel in (('L',(660,1325)),('R',(798,1325))):
        pose.feet[side]=_normalise_anchor(pose,pixel)
    pose.knee_bend={'L':.035*contact,'R':-.025*contact}
    return pose


def _piston(pose,t):
    a,b=math.radians(20),math.radians(15)
    u=Vector((math.cos(a),0,math.sin(a)))
    v=Vector((-math.sin(a)*math.sin(b),math.cos(b),math.cos(a)*math.sin(b)))
    w=u.cross(v)
    axes=(u,v,w)
    root=Vector(N.point(270,950,-.5))
    body=(2.10,2.10,1.40)
    _cuboid('PistonBody',root,body,
            ('block/piston_side.png',)*4+('block/piston_bottom.png','block/piston_inner.png'),axes)

    head_h,head_d=1.92,1.34
    corner=-v*(head_h/2)-w*(head_d/2)
    # Use the actual projected leading plate corner as the contact landmark.
    # The character is a flat drawing, so the acceptance metric is silhouette
    # contact, not a fabricated volumetric body collision.
    corner_y=950-corner.y*100
    local_y=(corner_y-pose.center[1])/(pose.radius*pose.squash[1])
    fraction=max(0,min(1,(local_y-1.02)/(pose.hip[1]-1.02)))
    back_local=(-.43+pose.body_lean*.15)*(1-fraction)+(pose.hip[0]-.41+pose.body_lean)*fraction
    back_x=pose.center[0]+back_local*pose.radius*pose.squash[0]
    desired=(back_x-540)/100
    contact_front=(desired-root.x-corner.x)/u.x
    extension=smooth(progress(t,1.40,1.65))*(1-smooth(progress(t,2.02,2.35)))
    front=1.43+(contact_front-1.43)*extension
    thickness=.22
    _cuboid('PistonMovingHead',root+u*(front-thickness/2),(thickness,head_h,head_d),
            ('block/piston_side.png',)*4+('block/piston_top.png','block/piston_top.png'),axes)
    rod_start=root+u*.90
    rod_end=root+u*(front-thickness)
    _bar('PistonRod',rod_start,rod_end,.13,(151,154,158))
    point=root+u*front+corner
    contact_pixel=(point.x*100+540,950-corner.y*100)
    return {'extension_fraction':extension,'plate_corner_pixels':list(contact_pixel),
            'back_target_pixels':[back_x,corner_y],
            'silhouette_gap_pixels':back_x-contact_pixel[0],
            'expected_contact':1.65<=t<=2.02,
            'contact_is_projected_2_5d':True}


def _stage(scene,t):
    scene.render.engine='BLENDER_EEVEE_NEXT'
    scene.eevee.taa_render_samples=32
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.8,.82,.86,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.65
    N.polygon('WorkshopBackdrop',[(0,0),(1080,0),(1080,1920),(0,1920)],(249,248,244),z=-4)
    N.polygon('StageGround',[(0,1325),(1080,1325),(1080,1920),(0,1920)],(237,236,231),z=-3)
    N.ellipse('HeroGroundContact',729,1328,108,15,(208,207,202),z=-.45)
    N.ellipse('MachineGroundContact',282,1327,157,17,(211,210,204),z=-.55)
    N.ellipse('LeverGroundContact',908,1325,87,11,(211,210,204),z=-.55)
    _cuboid('PistonPedestal',N.point(270,1184,-.72),(1.58,2.5,.94),('block/oak_planks.png',)*6)
    _cuboid('PistonStandFoot',N.point(270,1306,-.54),(3.05,.38,1.5),('block/oak_planks.png',)*6)
    _cuboid('LeverPedestal',N.point(905,1276,.12),(.80,.85,.58),('block/cobblestone.png',)*6)
    _bar('RedstoneCable',N.point(396,1293,.22),N.point(865,1293,.22),.035,(135,28,25))
    for name,loc,energy,size in [('Key',(-4,6,9),650,6),('Fill',(6,1,7),250,5)]:
        light=bpy.data.lights.new('Original07'+name,'AREA');light.energy=energy;light.shape='DISK';light.size=size
        ob=bpy.data.objects.new(light.name,light);scene.collection.objects.link(ob);ob.location=loc
        ob.rotation_euler=(Vector((-.3,-1.7,0))-ob.location).to_track_quat('-Z','Y').to_euler()
    zoom=smooth(progress(t,1.72,2.75))
    scene.camera.data.ortho_scale=19.2-.85*zoom
    scene.camera.location.x=.16*zoom
    scene.camera.location.y=.18*zoom


def build(video_id:int,t:float,ctx:dict):
    frame=int(ctx.get('frame',round(t*PROOF_FPS)))
    if video_id!=7:
        raise NotImplementedError(f'Original video{video_id:02d} has a preserved script but no accepted scene build yet')
    if not 0<=frame<PROOF_FRAMES:
        raise ValueError('VIDEO07 is currently a 0–89 contact proof; the 22-second story is not implemented')
    t=frame/PROOF_FPS
    missing=[name for name in TEXTURE_FILES if not (N.TEXTURE_ROOT/name).is_file()]
    if missing:
        raise FileNotFoundError('Missing checked CC0 proof textures: '+', '.join(missing))
    scene=reset_scene(ctx.get('width',1080),ctx.get('height',1920),PROOF_FPS)
    _stage(scene,t)
    pose=_pose(t)
    piston_metrics=_piston(pose,t)
    base=Vector(N.point(905,1233,.54));tip=Vector(N.point(*_lever_tip(t),.54))
    _bar('LeverHinge',base+Vector((-.20,0,0)),base+Vector((.20,0,0)),.12,(80,80,78))
    axis=(tip-base).normalized();side=Vector((axis.y,-axis.x,0));depth=Vector((0,0,1))
    _cuboid('LeverHandle',(base+tip)/2,(.16,(tip-base).length,.16),('block/lever.png',)*6,(side,axis,depth))
    _cuboid('LeverGrip',tip,(.27,.27,.27),('block/lever.png',)*6)
    rig=HeroRig('Original07Hero').update(pose)
    scene.view_layers[0].update()
    grip_error=(rig.hand_world('R')-tip).length
    hand_expected=.9<=t<2.35
    foot_pixels={side:list(value) for side,value in rig.foot_pixels.items()}
    scene['production_status']=PROOF_STATUS
    scene['original_video_id']=7
    scene['proof_frame_count']=PROOF_FRAMES
    scene['proof_technique']='AUTHORED_HERO_CONTROLS_AND_NATIVE_3D_PROPS'
    scene['reads_reference_frames']=False
    scene['story_complete']=False
    scene['proof_metrics']=json.dumps({'frame':frame,'time_seconds':t,
        'right_hand_to_lever_world_distance':grip_error,'hand_contact_expected':hand_expected,
        'feet_pixels':foot_pixels,'expression':pose.expression,'piston':piston_metrics},sort_keys=True)
    return scene
