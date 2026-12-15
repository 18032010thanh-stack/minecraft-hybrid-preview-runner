"""Full 22-second authored V07 candidate: Piston Back Scratcher.

Semantic posing, real CC0-textured cuboid props and native chicken drawings.
Builds all 660 frames, but does not imply rendered/audio/visual acceptance.
The earlier contact diagnostic is preserved in contact_proof07.py.
"""
from __future__ import annotations
import json
import math
import bpy
from mathutils import Vector
from ...common.native_contours import reset_scene
from .. import native as N
from .rig import HeroRig, Pose
from .chicken import ChickenPose, ChickenRig, body_left_at_y
from .motion import blend, ease, smooth, progress, blink
from .contact_proof07 import _bar, _cuboid, TEXTURE_FILES

FPS=30
FRAME_COUNT=660
DURATION=22
GROUND_Y=1325
STEP_Y=1120
PECK_POINT=(810,1293)
PECK_TIME=16.60
STATUS='ORIGINAL07_FULL_STORY_NATIVE_CANDIDATE_NOT_VISUALLY_APPROVED'
BEATS=((0,2.5,'itch'),(2.5,5,'failed_scratch_and_lever'),(5,8,'gentle_bliss'),
       (8,11,'three_accelerating_scratches'),(11,15,'two_failed_stop_reaches'),
       (15,18,'chicken_stops_clock'),(18,22,'chicken_takes_the_spot'))

# start, approach, contact hold, recovery, acting intensity
PULSES=((5.25,.55,.65,.55,.35),(8.12,.13,.11,.65,.62),
        (9.34,.10,.08,.48,.82),(10.35,.06,.08,.30,1.0)) + tuple(
        (start,.06,.06,.22,1.0) for start in (11.25,12.05,12.80,13.50,14.12,14.72,15.30,15.86,16.26))
FINAL_PULSE=(20.12,.48,1.00,.35,.35)


def _pulse(t,event):
    start,attack,hold,recovery,_=event
    if t<start or t>=start+attack+hold+recovery:return 0.0
    if t<start+attack:return smooth((t-start)/attack)
    if t<start+attack+hold:return 1.0
    return 1-smooth((t-start-attack-hold)/recovery)


def extension_at(t):
    if t>=18:return _pulse(t,FINAL_PULSE)
    if t>=PECK_TIME:return 0.0
    return max((_pulse(t,event) for event in PULSES),default=0.0)


def drive_at(t):
    if t>=PECK_TIME:return 0.0
    return max((_pulse(t,event)*event[4] for event in PULSES),default=0.0)


def _lever_amount(t):
    if t<19.48:return smooth(progress(t,4.35,4.65))
    if t<19.96:return 1-smooth(progress(t,19.48,19.70))
    return smooth(progress(t,19.96,20.16))


def lever_tip(t):return blend((867,1099),(918,1130),_lever_amount(t))


def _pixel(pose,point):
    return (pose.center[0]+point[0]*pose.radius*pose.squash[0],
            pose.center[1]+point[1]*pose.radius*pose.squash[1])


def _arc(a,b,u,height):
    q=smooth(u)
    return (a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q-height*math.sin(math.pi*u))


def hero_pose(t):
    # Drawing cadence affects expressions/itch gestures, never pinned contacts.
    held=math.floor(t*15)/15
    drive=drive_at(t);lag=drive_at(t-.075)
    p=Pose(center=(715+23*drive,750+5*drive),radius=142)
    p.body_lean=.08*drive;p.squash=(1+.025*drive,1-.020*drive)
    p.hip=(0,2.06);p.head_angle=.06*lag-.045*drive
    p.head_offset=(-.045*lag,.018*lag)
    p.foot_pins={'L':(660,GROUND_Y),'R':(798,GROUND_Y)}
    p.knee_bend={'L':.07*drive,'R':-.05*drive}
    p.hands={'L':(-.75,2.15),'R':(.76,2.20)}
    p.blink=blink(held,.7);p.gaze=(.4,0)
    if t<2.5:
        scratch=math.sin(held*17)*.11 if .45<t<2.15 else 0
        p.expression='worry';p.face_view='three_quarter';p.facing=-1
        p.head_angle=-.10+.04*math.sin(held*5)
        p.hands['L']=(-.38,.85+scratch);p.rear_hand='L'
        p.hands['R']=(.60,1.78);p.body_lean=-.055
    elif t<3.45:
        reach=smooth(progress(t,2.50,3.06))
        p.expression='determined' if t<3.06 else 'tired'
        p.face_view='profile';p.facing=-1;p.head_angle=-.16*reach
        p.hands['L']=blend((-.38,.85),(.02,1.64),reach);p.rear_hand='L'
        p.hands['R']=(.62,1.80);p.body_lean=-.10*reach
    elif t<5.12:
        p.expression='skeptical' if t<3.75 else 'determined'
        p.face_view='three_quarter';p.facing=1;p.foreground_hand='R'
        # Keep the relaxed rear-side arm on the belly, clear of the moving
        # plate. An arm hanging between piston and shirt would spoil contact.
        p.hands['L']=blend((.02,1.64),(.02,1.95),smooth(progress(t,3.45,3.85)))
        p.bend['L']=-1
        start=_pixel(p,(.76,2.20));anticipation=(start[0]-13,start[1]-20)
        if t<3.85:target=blend(start,anticipation,ease(progress(t,3.55,3.85)))
        elif t<4.35:target=blend(anticipation,lever_tip(t),smooth(progress(t,3.85,4.35)))
        elif t<4.82:target=lever_tip(t)
        else:target=blend(lever_tip(t),start,smooth(progress(t,4.82,5.12)))
        p.hand_pins['R']=target
    elif t<8:
        p.expression='shock' if 5.68<t<5.90 else 'bliss'
        p.head_angle=-.065+.06*lag;p.hands={'L':(.02,1.95),'R':(.80,2.12)}
        p.bend['L']=-1
        p.gaze=(-.3,0)
    elif t<11:
        p.expression='bliss' if t<8.30 else 'skeptical' if t<9.44 else 'worry' if t<10.41 else 'shock'
        p.head_angle=.11*lag-.055*drive;p.gaze=(-.7,-.15)
        p.hands={'L':(-.83,1.75-.25*drive),'R':(.86,1.80-.28*drive)}
    elif t<15:
        p.expression='panic' if t>=12.05 else 'determined'
        p.face_view='three_quarter';p.facing=1;p.foreground_hand='R'
        p.gaze=(.9,.35);p.hands['L']=(-.88,1.42-.20*drive)
        base=_pixel(p,(.77,2.12));target=base
        # Near misses keep the round hand clear of the lever grip, then the
        # next impact throws the arm upward before another deliberate attempt.
        for start,peak,hit,end,near in ((11.40,11.96,12.05,12.50,(880,1110)),
                                       (12.98,13.43,13.50,14.02,(889,1103))):
            if start<=t<end:
                anticipation=(base[0]-17,base[1]-20)
                if t<start+.14:target=blend(base,anticipation,ease(progress(t,start,start+.14)))
                elif t<peak:target=blend(anticipation,near,smooth(progress(t,start+.14,peak)))
                elif t<hit:target=near
                elif t<hit+.10:target=blend(near,(824,984),ease(progress(t,hit,hit+.10)))
                else:target=blend((824,984),base,smooth(progress(t,hit+.10,end)))
        p.hand_pins['R']=target
        p.head_angle=.13*lag-.07*drive
    elif t<PECK_TIME:
        p.expression='panic';p.face_view='three_quarter';p.facing=1
        p.hands={'L':(-.85,1.36),'R':(.84,1.36)};p.gaze=(.7,.6)
    elif t<18:
        relief=smooth(progress(t,16.72,17.24))
        p.expression='shock' if t<16.92 else 'bliss' if t<17.55 else 'smile'
        p.hands={'L':blend((-.85,1.36),(-.76,2.28),relief),
                 'R':blend((.84,1.36),(.76,2.28),relief)}
        p.center=(715,750+7*relief);p.head_angle=.06*relief;p.gaze=(.7,.8)
    else:
        move=smooth(progress(t,18.05,19.10))
        p.center=(715+190*move,750-12*math.sin(math.pi*move))
        p.face_view='three_quarter';p.facing=-1;p.gaze=(-.7,.8)
        p.expression='skeptical';p.head_angle=.04
        if t<18.55:
            p.foot_pins['R']=_arc((798,GROUND_Y),(998,GROUND_Y),progress(t,18.05,18.55),55)
        else:
            p.foot_pins['R']=(998,GROUND_Y)
            p.foot_pins['L']=_arc((660,GROUND_Y),(860,GROUND_Y),progress(t,18.55,19.10),48)
        p.knee_bend={'L':.13*math.sin(math.pi*progress(t,18.55,19.10)),
                     'R':-.16*math.sin(math.pi*progress(t,18.05,18.55))}
        if 19.15<=t<20.55:
            p.foreground_hand='L';start=_pixel(p,(-.75,2.15))
            if t<19.45:target=blend(start,lever_tip(t),smooth(progress(t,19.15,19.45)))
            elif t<20.24:target=lever_tip(t)
            else:target=blend(lever_tip(t),start,smooth(progress(t,20.24,20.55)))
            p.hand_pins['L']=target
        if t>=21.20:
            p.face_view='front';p.gaze=(0,0);p.expression='embarrassed'
            p.head_angle=-.035;p.hands['R']=(.76,2.26)
    return p


def chicken_pose(t):
    if t<15:return None
    r=60;walk=progress(t,15,16.20);cx=1160-240*walk
    p=ChickenPose(center=(cx,GROUND_Y-1.7*r),radius=r)
    if t<16.20:
        phase=((t-15)/.40)%1
        p.center=(cx,p.center[1]+2*(1-math.cos(phase*math.tau*2)))
        for side,offset in (('L',0),('R',.5)):
            u=(phase+offset)%1
            rel=20*(1-4*u) if u<.5 else -20+40*ease((u-.5)*2)
            lift=0 if u<.5 else 17*math.sin(math.pi*(u-.5)*2)
            p.foot_pins[side]=(cx-rel+(-12 if side=='L' else 12),GROUND_Y-lift)
    else:
        p.foot_pins={'L':(902,GROUND_Y),'R':(938,GROUND_Y)}
    if 16.20<=t<17.20:
        rest=(920-r*1.64,GROUND_Y-1.7*r-.27*r)
        if t<16.42:target=blend(rest,(rest[0]+7,rest[1]-8),ease(progress(t,16.20,16.42)))
        elif t<16.60:target=blend((rest[0]+7,rest[1]-8),PECK_POINT,smooth(progress(t,16.42,16.60)))
        elif t<16.72:target=PECK_POINT
        else:target=blend(PECK_POINT,rest,smooth(progress(t,16.72,17.20)))
        p.beak_pin=target;p.head_angle=.65*smooth(progress(t,16.40,16.60))*(1-smooth(progress(t,16.72,17.20)))
    if 17.20<=t<18.08:
        p.head_angle=-.12;p.wing=.35;p.expression='curious'
    if t>=18.08:
        u=progress(t,18.08,19.12)
        end=(680,STEP_Y-1.7*r)
        p.center=_arc((920,GROUND_Y-1.7*r),end,u,135)
        p.foot_pins={}
        p.wing=math.sin(math.pi*u);p.head_angle=-.16*math.sin(math.pi*u)
        if t>=19.12:
            p.center=end;p.foot_pins={'L':(662,STEP_Y),'R':(698,STEP_Y)}
            p.facing=1;p.wing=.42*(1-smooth(progress(t,19.12,19.58)))
        if t>=20.12:
            ext=extension_at(t)
            p.center=(end[0]+8*ext,end[1]+2*ext)
            p.squash=(1+.025*ext,1-.02*ext)
            p.expression='bliss' if t>=20.55 else 'curious'
            p.head_angle=-.08*ext
    return p


def _torso_left_at_y(pose,y):
    lean=pose.body_lean;hc=pose.hip[0]+lean;hy=pose.hip[1]
    a=_pixel(pose,(-.43+lean*.15,1.02));b=_pixel(pose,(hc-.41,hy))
    if not min(a[1],b[1])<=y<=max(a[1],b[1]):
        raise ValueError('Piston contact lies outside hero shirt')
    u=(y-a[1])/(b[1]-a[1])
    return a[0]+(b[0]-a[0])*u-.205*pose.radius/2


def _painted_left_at_y(obj,pixel_y):
    """Intersect the actual evaluated native ink geometry, including bevel.

    This is a geometric 2.5D contact query, not a pixel/image comparison. Using
    the drawn curve avoids assuming its AUTO handles form a straight torso.
    """
    evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=evaluated.to_mesh()
    try:
        target=(960-pixel_y)/100
        vertices=[evaluated.matrix_world@vertex.co for vertex in mesh.vertices]
        intersections=[]
        for edge in mesh.edges:
            a,b=(vertices[index] for index in edge.vertices)
            if min(a.y,b.y)<=target<=max(a.y,b.y) and abs(b.y-a.y)>1e-12:
                u=(target-a.y)/(b.y-a.y)
                intersections.append((a.x+(b.x-a.x)*u)*100+540)
        if not intersections:raise ValueError('Piston landmark lies outside drawn ink geometry')
        return min(intersections)
    finally:evaluated.to_mesh_clear()


def _piston(t,hero,chicken,rig,bird):
    a,b=math.radians(20),math.radians(15)
    u=Vector((math.cos(a),0,math.sin(a)))
    v=Vector((-math.sin(a)*math.sin(b),math.cos(b),math.cos(a)*math.sin(b)))
    w=u.cross(v);axes=(u,v,w);root=Vector(N.point(270,950,-.5))
    _cuboid('PistonBody',root,(2.10,2.10,1.40),
            ('block/piston_side.png',)*4+('block/piston_bottom.png','block/piston_inner.png'),axes)
    corner=-v*.96-w*.67;corner_y=950-corner.y*100
    recipient='chicken' if t>=19.12 else 'hero'
    outline=bird.objects['body_outline'] if recipient=='chicken' else rig.objects['shirt_outline']
    back_x=_painted_left_at_y(outline,corner_y)
    contact_front=((back_x-540)/100-root.x-corner.x)/u.x
    extension=extension_at(t);front=1.43+(contact_front-1.43)*extension
    _cuboid('PistonMovingHead',root+u*(front-.11),(.22,1.92,1.34),
            ('block/piston_side.png',)*4+('block/piston_top.png','block/piston_top.png'),axes)
    _bar('PistonRod',root+u*.90,root+u*(front-.22),.13,(151,154,158))
    point=root+u*front+corner;contact_pixel=(point.x*100+540,corner_y)
    return {'extension_fraction':extension,'recipient':recipient,
            'plate_corner_pixels':list(contact_pixel),'back_target_pixels':[back_x,corner_y],
            'silhouette_gap_pixels':back_x-contact_pixel[0],
            'expected_contact':extension>=.999999,'contact_is_projected_2_5d':True}


def _stage(scene,t,hero,chicken):
    scene.render.engine='BLENDER_EEVEE_NEXT';scene.eevee.taa_render_samples=32
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.8,.82,.86,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.65
    N.polygon('WorkshopBackdrop',[(-1200,-1200),(2280,-1200),(2280,3120),(-1200,3120)],(249,248,244),z=-4)
    N.polygon('StageGround',[(-1200,GROUND_Y),(2280,GROUND_Y),(2280,3120),(-1200,3120)],(237,236,231),z=-3)
    N.ellipse('HeroGroundContact',hero.center[0]+14,1328,108,15,(208,207,202),z=-.45)
    N.ellipse('MachineGroundContact',282,1327,157,17,(211,210,204),z=-.55)
    N.ellipse('LeverGroundContact',908,1325,87,11,(211,210,204),z=-.55)
    _cuboid('PistonPedestal',N.point(270,1184,-.72),(1.58,2.5,.94),('block/oak_planks.png',)*6)
    _cuboid('PistonStandFoot',N.point(270,1306,-.54),(3.05,.38,1.5),('block/oak_planks.png',)*6)
    _cuboid('LeverPedestal',N.point(905,1276,.12),(.80,.85,.58),('block/cobblestone.png',)*6)
    _cuboid('ChickenStepSeat',N.point(680,1127,-.65),(1.70,.14,1.05),('block/oak_planks.png',)*6)
    for x in (620,740):_cuboid('ChickenStepLeg',N.point(x,1227,-.80),(.22,1.96,.70),('block/oak_planks.png',)*6)
    _cuboid('ClockBox',N.point(475,1271,.20),(.58,.47,.30),('block/cobblestone.png',)*6)
    powered=_lever_amount(t)>.5
    _bar('ManualRedstoneCable',N.point(396,1310,-.10),N.point(865,1310,-.10),.035,(163,36,28) if powered else (95,71,65))
    color=(191,42,27) if powered and t<PECK_TIME else (91,70,65)
    broken=t>PECK_TIME
    _bar('ClockLoopLeft',N.point(504,1282,.80),N.point(795 if broken else 810,1293,.80),.035,color)
    _bar('ClockLoopRight',N.point(825 if broken else 810,1305 if broken else 1293,.80),N.point(505,1300,.80),.035,color)
    lamp=(255,109,47) if powered and t<PECK_TIME and extension_at(t)>.1 else (76,60,53)
    N.ellipse('ClockIndicator',475,1263,8,8,lamp,z=.81)
    if broken:
        for x,y in ((805,1310),(823,1317)):N.polygon('BrokenClockDust',[(x,y),(x+7,y-2),(x+6,y+5),(x-1,y+5)],(142,45,32),z=.82)
    if chicken:
        shadow_y=STEP_Y+5 if t>=19.12 else GROUND_Y+3
        N.ellipse('ChickenGroundContact',chicken.center[0],shadow_y,52,9,(194,192,185),z=.59 if t>=19.12 else -.40)
    for name,loc,energy,size in [('Key',(-4,6,9),650,6),('Fill',(6,1,7),250,5)]:
        light=bpy.data.lights.new('Original07'+name,'AREA');light.energy=energy;light.shape='DISK';light.size=size
        ob=bpy.data.objects.new(light.name,light);scene.collection.objects.link(ob);ob.location=loc
        ob.rotation_euler=(Vector((-.3,-1.7,0))-ob.location).to_track_quat('-Z','Y').to_euler()
    if 5<=t<8:
        q=smooth(progress(t,5,6.2));scale=19.2-1.8*q;target=blend((560,960),(610,940),q);shot='bliss_push'
    elif 8<=t<11:scale=15.8;target=(690,950);shot='accelerating_contact_closeup'
    else:scale=19.2;target=(560,960);shot='final_two_shot' if t>=18 else 'workshop_wide'
    scene.camera.data.ortho_scale=scale;scene.camera.location.x=(target[0]-540)/100;scene.camera.location.y=(960-target[1])/100
    scene['camera_shot']=shot
    if t<2.30:
        y=215-500*smooth(progress(t,1.85,2.30))
        N.rounded_box('IdeaCard',125,y,830,150,25,(255,255,255),stroke=(15,15,15),width=8,z=1.1)
        N.text('IdeaTitle','PISTON BACK SCRATCHER',540,y+58,48,align='CENTER',z=1.12)
        N.text('IdeaSubtitle','One tiny itch.',540,y+105,30,(80,80,80),align='CENTER',z=1.12)
    if .45<t<3.15:
        for d in (-1,0,1):
            x=hero.center[0]-94+d*11;y=950+d*14
            N.line('ItchMark',[(x-7,y-12),(x,y-4),(x-6,y+4)],(112,77,48),4,z=.56)


def build(t,ctx):
    frame=int(ctx.get('frame',round(t*FPS)))
    if not 0<=frame<FRAME_COUNT:raise ValueError('V07 full story requires frame 0–659')
    t=frame/FPS
    missing=[name for name in TEXTURE_FILES if not (N.TEXTURE_ROOT/name).is_file()]
    if missing:raise FileNotFoundError('Missing checked CC0 story textures: '+', '.join(missing))
    hero=hero_pose(t);chicken=chicken_pose(t)
    scene=reset_scene(ctx.get('width',1080),ctx.get('height',1920),FPS)
    _stage(scene,t,hero,chicken)
    rig=HeroRig('Original07Hero').update(hero)
    bird=ChickenRig('Original07Chicken').update(chicken) if chicken else None
    scene.view_layers[0].update()
    piston=_piston(t,hero,chicken,rig,bird)
    base=Vector(N.point(905,1233,.54));tip=Vector(N.point(*lever_tip(t),.54))
    _bar('LeverHinge',base+Vector((-.20,0,0)),base+Vector((.20,0,0)),.12,(80,80,78))
    axis=(tip-base).normalized();side=Vector((axis.y,-axis.x,0));depth=Vector((0,0,1))
    _cuboid('LeverHandle',(base+tip)/2,(.16,(tip-base).length,.16),('block/lever.png',)*6,(side,axis,depth))
    _cuboid('LeverGrip',tip,(.27,.27,.27),('block/lever.png',)*6)
    scene.view_layers[0].update()
    expected_hand='R' if 4.35<=t<4.82 else 'L' if 19.45<=t<20.24 else ''
    grip_errors={side:(rig.hand_world(side)-tip).length for side in ('L','R')}
    beak_error=(bird.beak_world()-Vector(N.point(*PECK_POINT,ChickenRig.BEAK_DEPTH))).length if bird else None
    beat=next(name for start,end,name in BEATS if start<=t<end)
    metrics={'frame':frame,'time_seconds':t,'beat':beat,'expression':hero.expression,
             'face_view':hero.face_view,'hand_contact_expected':expected_hand,
             'hand_to_lever_world_distance':grip_errors,'feet_pixels':{k:list(v) for k,v in rig.foot_pixels.items()},
             'piston':piston,'clock_loop_broken':t>PECK_TIME,'clock_disabled':t>=PECK_TIME,
             'chicken_present':bird is not None,'chicken_beak_to_wire_breakpoint_world_distance':beak_error,
             'chicken_peck_contact_expected':abs(t-PECK_TIME)<.5/FPS,
             'chicken_beak_held_at_breakpoint':16.60<=t<16.72,
             'chicken_feet_pixels':{k:list(v) for k,v in bird.foot_pixels.items()} if bird else {},
             'camera_shot':scene['camera_shot']}
    scene['production_status']=STATUS;scene['original_video_id']=7
    scene['story_frame_count']=FRAME_COUNT;scene['story_duration_seconds']=DURATION
    scene['story_timeline_implemented']=True;scene['story_complete']=False
    scene['visual_approval']=False;scene['audio_complete']=False
    scene['reads_reference_frames']=False
    scene['proof_technique']='AUTHORED_SEMANTIC_POSES_NATIVE_CHICKEN_AND_CC0_3D_PROPS'
    scene['proof_metrics']=json.dumps(metrics,sort_keys=True)
    return scene

