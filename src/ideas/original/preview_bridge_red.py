"""Expanded Bridge Test review cut, using the vanilla set and native B rig."""
import os
from math import cos, pi, radians, sin
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

from .preview_bridge import Bridge, CORNERS, FACES, planted_foot
from .rig import Pose
from .motion import ease, progress

FPS = 12
SHOTS = (0, 5, 10, 15, 21, 27, 32, 39, 44)
HITS = (33.2, 34.3, 35.45, 36.6, 37.65, 38.45)
BREAK = 38.45


def smooth(t, a, b):
    return ease(progress(t,a,b))


def lerp(a,b,u):
    return a+(b-a)*u


def atlas_material(file, transparent=False):
    path=Path(os.environ["VANILLA_BLOCK_ROOT"])/file
    image=bpy.data.images.load(str(path),check_existing=True)
    mat=bpy.data.materials.new(file)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    link=mat.node_tree.links
    tex=nodes.new("ShaderNodeTexImage")
    tex.image,tex.interpolation=image,"Closest"
    bsdf=nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value=.95
    link.new(tex.outputs["Color"],bsdf.inputs["Base Color"])
    if transparent:
        link.new(tex.outputs["Alpha"],bsdf.inputs["Alpha"])
        if bpy.app.version < (4,2):
            mat.blend_method="CLIP"
        else:
            mat.surface_render_method="DITHERED"
    return mat


def skin_part(name, parent, mat, pixel_size, uv_origin, pivot, offset):
    sx, sy, sz=pixel_size
    u,v=uv_origin
    # Minecraft skin unwrap, with the entity looking toward -Y.
    regions=((u+sy+sx,v,sx,sy),(u+sy,v,sx,sy),(u+sy,v+sy,sx,sz),
             (u+sy*2+sx,v+sy,sx,sz),(u,v+sy,sy,sz),(u+sy+sx,v+sy,sy,sz))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(x*sx/32+offset[0],y*sy/32+offset[1],z*sz/32+offset[2])
                    for x,y,z in CORNERS],[],FACES)
    mesh.materials.append(mat)
    uv=mesh.uv_layers.new(name="Vanilla skin UV")
    for face,region in zip(mesh.polygons,regions):
        x,y,w,h=region
        for loop in face.loop_indices:
            vx,vy,vz=CORNERS[mesh.loops[loop].vertex_index]
            s,q=(((vx+1)/2,(vy+1)/2) if face.index in (0,1) else
                 ((1+vx*(1 if face.index==2 else -1))/2,(1-vz)/2) if face.index in (2,3) else
                 ((1+vy*(1 if face.index==5 else -1))/2,(1-vz)/2))
            uv.data[loop].uv=((x+s*w)/64,1-(y+q*h)/64)
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent,obj.location=parent,pivot
    return obj


def zombie(mat, index):
    root=bpy.data.objects.new(f"Vanilla zombie {index+1}",None)
    bpy.context.collection.objects.link(root)
    skin_part("Torso",root,mat,(8,4,12),(16,16),(0,0,1.125),(0,0,0))
    head=skin_part("Head",root,mat,(8,8,8),(0,0),(0,0,1.74),(0,0,0))
    limbs=[]
    for side,arm_uv,leg_uv in ((-1,(40,16),(0,16)),(1,(32,48),(16,48))):
        arm=skin_part("Arm",root,mat,(4,4,12),arm_uv,(side*.375,0,1.43),(0,0,-.32))
        leg=skin_part("Leg",root,mat,(4,4,12),leg_uv,(side*.126,0,.74),(0,0,-.375))
        limbs.append((arm,leg))
    return root,head,limbs


class RedBridge(Bridge):
    def __init__(self,width,height,fps):
        super().__init__(width,height,fps)
        self.scene.render.engine = "BLENDER_EEVEE" if bpy.app.version < (4,2) else "BLENDER_EEVEE_NEXT"
        self.scene.eevee.taa_render_samples=8
        self.scene["preview_title"]="Bridge Test | Red | Full Review"
        self.scene.view_settings.view_transform="Standard"
        self.horde=[zombie(atlas_material("zombie.png"),i) for i in range(6)]
        self.cracks=[]
        for stage in range(10):
            name=f"destroy_stage_{stage}"
            self.materials[name]=atlas_material(name+".png",True)
            self.cracks.append(self.block(name,(0,-.11,-.5),(1.006,1.006,1.006),name))
        self.rubble=[self.block(f"Stone fragment {i}",(0,0,0),(.09,.09,.09),"cobblestone")
                     for i in range(12)]
        mat=atlas_material("stone_pickaxe.png",True)
        mesh=bpy.data.meshes.new("Official stone pickaxe sprite")
        mesh.from_pydata([(-.39,-.37,0),(.39,-.37,0),(.39,.41,0),(-.39,.41,0)],[],[(0,1,2,3)])
        mesh.materials.append(mat)
        uv=mesh.uv_layers.new(name="Item sprite UV")
        for i,point in enumerate(((0,0),(1,0),(1,1),(0,1))):
            uv.data[i].uv=point
        self.pickaxe=bpy.data.objects.new("Stone pickaxe",mesh)
        self.scene.collection.objects.link(self.pickaxe)

    def camera_at(self, shot, t, x):
        u=smooth(t,SHOTS[shot],SHOTS[shot+1])
        poses=(
            ((x+2.25,-4.75,2.3),(x-.6,.3,.98),32),
            ((.9,-4.35,2.7),(-1.22,.3,.85),35),
            ((2.28,-4.5,2.5-.9*u),(-.73,.12,.72-1.12*u),37),
            ((1.65,-4.8,2.25),(-1.02,0,.74),38),
            ((x+1.03,-4.65,1.55),(x-.26,0,.81),34),
            ((3.3,-4.25,2.3),(.65,.03,.91),39),
            ((2.88-.55*u,-4.3+.65*u,2.4),(.24,-.04,.67),37),
            ((2.55+.56*u,-5.6-.7*u,2.6),(-.1,.25,.80),34),
        )
        camera=self.scene.camera
        position,target,lens=poses[shot]
        camera.location=position
        camera.rotation_euler=(Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler()
        camera.data.lens=lens
        self.scene.view_layers[0].update()

    def update(self,t):
        shot=next(i for i,end in enumerate(SHOTS[1:]) if t<end+1e-6)
        t_old=lerp(0,1.95,smooth(t,5,10))
        if t>=10: t_old=lerp(1.95,3.28,smooth(t,10,15))
        if t>=15: t_old=lerp(3.28,5.56,smooth(t,15,21))
        if t>=21: t_old=lerp(5.76,7.8,progress(t,21,27))
        if t>=27: t_old=7.8
        x=(-6.7+4.90*progress(t,0,5)) if t<5 else -1.8+.37*smooth(t_old,.67,1.90)
        if t>=5:
            x+=-.31*smooth(t_old,2.91,3.35)-.55*smooth(t_old,3.48,4.20)+.89*smooth(t_old,4.55,5.45)
            x+=.92*smooth(t_old,5.96,6.51)+.87*smooth(t_old,6.54,7.16)+.90*smooth(t_old,7.19,7.73)
        if t>=27:
            x=1.16+.26*smooth(t,39,43)
        self.camera_at(shot,t,x)
        self.sand.hide_render=not 5.4<=t<14.6
        fall=progress(t,11.15,13.12)
        self.sand.location=(lerp(x+.66,0,smooth(t,8.4,11.15)),-.11,.7-3.8*fall*fall)
        self.stone.hide_render=not 16.05<=t<BREAK
        snap=smooth(t,17.2,19.05)
        self.stone.location=(lerp(x+.62,0,snap),-.11,lerp(.66,-.5,snap))
        for i,grain in enumerate(self.dust):
            u=progress(t,13.12,14.32)
            grain.hide_render=not 13.12<=t<14.32
            grain.location=(.37*u*sin(i*2.4),-.12+.5*u*cos(i*2.4),-2.55+3*u*(1-u))
        for i,rock in enumerate(self.rubble):
            u=progress(t,BREAK,BREAK+.85)
            rock.hide_render=not BREAK<=t<BREAK+.85
            rock.location=(.62*u*sin(i*2.4),-.11+.52*u*cos(i*2.4),-.30+1.2*u-3.0*u*u)
        crack_index=min(9,int(10*progress(t,HITS[0],BREAK)))
        for i,obj in enumerate(self.cracks):
            obj.hide_render=not (HITS[0]<=t<BREAK and i==crack_index)
        for i,(root,head,limbs) in enumerate(self.horde):
            row=i//2
            push=progress(t,5,39)
            zx=(x-1.8-row*1.04) if t<5 else min(-.86-row*.92, -3.75-row*1.04+2.95*push)
            root.location=(max(-7.9,zx), .55+(i%2)*.93,.025)
            root.rotation_euler.z=1.56
            gait=t*8.1+1.3*i
            head.rotation_euler.z=.14*sin(gait*.5)
            for k,(arm,leg) in enumerate(limbs):
                phase=gait+k*pi
                arm.rotation_euler.x=-1.26+.12*sin(phase)
                leg.rotation_euler.x=(.55 if t<39 else .12)*sin(phase)
        bob=.07*abs(sin(t*9)) if t<5 or 21<=t<27 else .014*sin(t*5)
        hx,hy,depth=self.pixel((x,-.35,1.54+bob))
        _,top,_=self.pixel((x,-.35,1.87+bob))
        mood=("panic","worry","shock","determined","panic","determined","angry","grin")[shot]
        pose=Pose(center=(hx,hy),radius=abs(top-hy),expression=mood,shirt=(222,49,52),
                  face_color=(255,249,237),
                  facing=-1 if t>=27 else 1,head_angle=.08*sin(t*3),
                  face_view="front" if t>=39 else "three_quarter",foreground_hand="R")
        if t<5:
            for k,side in enumerate(("L","R")):
                phase=t*9+k*pi
                foot=(x+.41*sin(phase),-.4+.18*k,.28*max(0,cos(phase)))
                pose.foot_pins[side]=self.pixel(foot)[:2]
            pose.hands={"L":(-.94,1.42+.45*sin(t*9)),"R":(.99,1.55-.45*sin(t*9))}
        else:
            for side in ("L","R"):
                foot=planted_foot(side,t_old)
                if t>=27:
                    foot=(x+(-.24 if side=="L" else .24),-.35,0)
                pose.foot_pins[side]=self.pixel(foot)[:2]
        if 5.4<=t<11.2 or 16.05<=t<19.05:
            block=self.sand if t<12 else self.stone
            px,py,bdepth=self.pixel(block.location+Vector((-.38,-.43,.05)))
            pose.hand_pins["R"]=(px,py)
            depth=min(depth,bdepth+.013)
        strike=0
        if 27<=t<39.5:
            strike=max((max(0,1-abs(t-hit)/.44) for hit in HITS),default=0)
            raised=smooth(t,27,29.2)
            pose.hands["R"]=(-.7-1.02*strike,2.04-1.1*raised+1.93*strike)
        self.hero.update(pose)
        self.hero.billboard_to_camera(self.scene.camera,depth=depth-.027)
        self.hero.root.matrix_world @= Matrix.Diagonal((1,1,24,1))
        self.pickaxe.hide_render=not 27.8<=t<40
        if not self.pickaxe.hide_render:
            camera=self.scene.camera
            angle=radians(75-115*strike)
            self.pickaxe.matrix_world=(Matrix.Translation(self.hero.hand_world("R"))
                 @camera.rotation_euler.to_matrix().to_4x4()
                 @Matrix.Rotation(angle,4,"Z")
                 @Matrix.Translation((.24,.19,.026)))
