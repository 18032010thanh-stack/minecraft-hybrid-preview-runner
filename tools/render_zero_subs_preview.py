"""Cloud-rendered Zero Subs review stills."""
import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.common.native_contours import reset_scene
from src.ideas import native
from src.ideas.original.rig import HeroRig, Pose
from tools.zero_subs_stage_assets import prop, texture


def surface(name, color, emission=False):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = .52
    if emission:
        shader.inputs["Emission Color"].default_value = (*color, 1)
        shader.inputs["Emission Strength"].default_value = 1.1
    return material


def box(name, center, size, material, bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel:
        modifier = obj.modifiers.new("Rounded edges", "BEVEL")
        modifier.width, modifier.segments = bevel, 2
    return obj


def area(name, xyz, target, energy, color, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.color, data.shape, data.size = energy, color, "DISK", size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = xyz
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z", "Y").to_euler()


def stage(hall):
    wall = surface("Walls", (.36, .43, .49) if hall else (.20, .24, .32))
    floor = surface("Floor", (.23, .28, .32) if hall else (.22, .115, .073))
    trim = surface("Trim", (.062, .10, .145))
    metal = surface("Locker doors", (.048, .24, .28))
    accent = surface("Ceramic accent", (.58, .22, .076))
    fixture = surface("Diffusers", (.91, .72, .54), True)
    wood = surface("Desk walnut", (.34, .16, .075))
    texture(wall, "painted_plaster_wall", (3,3,1))
    texture(wood, "wood_floor", (2,2,1))
    if not hall:
        texture(floor, "wood_floor", (7,7,1))
    box("Floor", (0, 2, -.14), (7.4, 17, .26), floor)
    box("Back wall", (0, 9.6 if hall else 4.8, 2.5), (7.5, .24, 5), wall)
    for x in (-3.6, 3.6):
        box("Side wall", (x, 2, 2.5), (.18, 17, 5), wall)
        box("Baseboard", (x*.965, 2, .13), (.10, 17, .24), trim)
    if hall:
        banner = surface("School ochre", (.72,.32,.064))
        ivory = surface("School ivory", (.72,.69,.57))
        ceiling = surface("Ceiling", (.49,.48,.43))
        box("Ceiling", (0,3,4.16),(7.4,16,.27),ceiling)
        for side in (-1,1):
            box("Upper wall belt",(side*3.48,2,2.72),(.045,15,.13),banner,.012)
            box("Locker cap",(side*3.31,2.73,2.36),(.53,10.55,.12),trim)
        for x in (-2.2,2.2):
            box("Long floor inlay",(x,2,.009),(.24,15,.013),banner,0)
        for y in (-4.5,-.65,3.35,7.3):
            for x in (-3.43,3.43):
                box("Hall column",(x,y,2.03),(.32,.24,4.05),ivory)
        for side in (-1, 1):
            for i in range(12):
                y = -2+i*.88
                box("Locker", (side*3.32, y, 1.2), (.42, .84, 2.25), metal)
                box("Locker handle", (side*3.085, y-.24, 1.3), (.045, .055, .25), trim, .01)
                for z in (1.76, 1.82):
                    box("Locker vent", (side*3.10, y+.09, z), (.02, .37, .024), trim, 0)
        for y in (-3, .2, 3.4, 6.6):
            box("Ceiling light", (0, y, 3.93), (1.13, .46, .08), fixture)
            area("Soft overhead", (0, y, 3.79), (0, y, 0), 280, (1,.85,.68), 2)
        for y in range(-5, 10):
            box("Floor joint", (0, y, .001), (6.5, .016, .006), trim, 0)
        box("Exit door", (0, 9.42, 1.28), (1.56, .12, 2.55), metal)
        for x in (-.36,.36):
            box("Wired glass door panel",(x,9.351,1.78),(.45,.03,.64),fixture)
            box("Door push bar",(x,9.23,1.03),(.52,.18,.055),trim)
        for i,y in enumerate((-.9,2.30,6.0)):
            side = (-1)**i
            for z in (2.77,2.97,3.21):
                box("Notice card",(side*3.48,y+(z-3)*.8,z),(.055,.46,.17),
                    ivory if z<3.2 else banner)
        prop("metal_trash_can",(-2.01,2.85,.015),.66,12)
        prop("potted_plant_01",(2.44,4.88,.015),1.47,-15)
        prop("wall_clock",(1.50,9.31,2.79),.51,0)
        area("Warm daylight from side hall",(-2.92,3.1,2.82),(.75,1.2,.55),410,(1,.65,.35),2.1)
    else:
        box("Desk top", (0, -.13, .95), (3.4, 1.02, .14), wood)
        for x in (-1.49, 1.49):
            box("Desk leg", (x, -.11, .46), (.18, .66, .90), trim)
        box("Window frame", (1.69, 4.64, 2.45), (2.0, .12, 1.61), trim)
        moon = surface("Blue through window", (.14, .29, .65), True)
        for x in (1.22, 2.15):
            box("Window pane", (x, 4.56, 2.45), (.87, .035, 1.43), moon)
        for z in (1.62, 2.34):
            box("Wall shelf", (-2.02, 4.32, z), (1.8, .60, .12), wood)
            for i in range(5):
                box("Books", (-2.70+i*.25, 4.33, z+.25), (.18, .29, .39),
                    accent if i%2 else metal)
        box("Monitor foot", (.46, .10, 1.08), (.75, .47, .10), trim)
        box("Monitor", (.46, .12, 1.51), (1.13, .13, .64), trim)
        panel = surface("Monitor glow", (.059, .39, .48), True)
        box("Monitor display", (.46, .043, 1.52), (1.03, .018, .53), panel)
        box("Timeline track", (.43, .029, 1.37), (.87, .015, .025), fixture, 0)
        for x in (.10,.40,.70):
            box("Edit clip", (x,.029,1.53), (.24,.014,.145), metal, 0)
        box("Tripod camera", (-1.23, -.36, 1.54), (.41, .33, .27), trim)
        box("Camera lens", (-1.23, -.53, 1.54), (.20, .13, .20), metal)
        box("Record light", (-1.11, -.534, 1.60), (.055, .016, .043), fixture)
        for x,y in ((-1.43,-.52),(-1.02,-.5),(-1.2,-.18)):
            a, b = Vector((x,y,1.03)), Vector((-1.23,-.36,1.41))
            leg = box("Tripod leg",(a+b)/2,(.046,.046,(b-a).length),trim)
            leg.rotation_euler = (b-a).to_track_quat("Z","Y").to_euler()
        prop("desk_lamp_arm_01",(-1.40,.11,1.02),.90,-24)
        prop("classic_laptop",(1.05,-.27,1.03),.60,-25)
        prop("binder_notebook",(-.48,-.48,1.035),.33,18)
        prop("cardboard_box_01",(-1.88,1.70,.02),.75,-12)
        prop("potted_plant_01",(2.13,2.13,.01),1.24,18)
        pinboard = surface("Cork pinboard",(.35,.16,.072))
        paper = surface("Notes ivory",(.81,.72,.45))
        teal = surface("Notes aqua",(.09,.48,.48))
        box("Pinboard",(-1.72,4.49,2.88),(1.70,.091,.92),pinboard)
        for i,(x,z) in enumerate(((-2.21,3.03),(-1.77,2.79),(-1.26,2.98),(-2.24,2.67),(-1.25,2.61))):
            note=box("Pinned note",(x,4.437,z),(.35,.013,.25),paper if i%2 else teal,.008)
            note.rotation_euler.y=(i-2)*.065
        box("Window sill",(1.70,4.43,1.66),(2.16,.37,.09),wood)
        area("Desk practical",(-1.22,.09,1.78),(-.68,-.29,1.01),26,(1,.58,.30),.38)
        area("Window bounce", (2.2,2.6,3.25), (0,0,1), 460, (.38,.60,1), 2.2)
        area("Warm desk key", (-2,-1.8,2.8), (0,.4,1.16), 270, (1,.65,.38), 1.3)


def camera_text(camera, name, body, depth, x, y, size, color):
    data = bpy.data.curves.new(name, "FONT")
    data.body, data.align_x, data.align_y, data.size = body, "CENTER", "CENTER", size
    data.materials.append(native.material(color))
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.matrix_world = camera.matrix_world @ Matrix.Translation((x,y,-depth))
    return obj


def puppet(scene, camera, name, x, y, expression, color, hand=None, desk=False):
    def project(world):
        uv = world_to_camera_view(scene,camera,Vector(world))
        return uv.x*1080, (1-uv.y)*1920, uv.z
    head = 1.64 if not desk else 1.68
    px,py,depth = project((x,y,head))
    _,top,_ = project((x,y,head+.25))
    pose = Pose(center=(px,py), radius=abs(top-py), expression=expression, shirt=color,
                foreground_hand="R", head_angle=.09 if expression=="embarrassed" else -.04)
    if not desk:
        pose.foot_pins = {side: project((x+offset,y,.035))[:2]
                          for side,offset in (("L",-.15),("R",.15))}
    if hand:
        hand_x,hand_y,_ = project(hand)
        pose.hand_pins["R"] = (hand_x,hand_y)
    actor = HeroRig(name)
    actor.update(pose)
    face = native.material((255,249,239), "Zero Subs face highlight")
    face.node_tree.nodes.get("Emission").inputs["Strength"].default_value = 1.55
    actor.objects["head"].data.materials[0] = face
    actor.billboard_to_camera(camera, depth=depth)
    actor.root.matrix_world @= Matrix.Diagonal((1,1,18,1))
    return actor


def phone(camera, hand, number):
    center = hand + camera.matrix_world.to_quaternion() @ Vector((.18,.13,-.024))
    angle = camera.rotation_euler
    def part(name, shift, dims, material):
        obj = box(name, center + camera.matrix_world.to_quaternion() @ Vector(shift), dims, material, .014)
        obj.rotation_euler = angle
    part("Phone shell",(0,0,0),(.34,.56,.075),surface("Phone bezel",(.029,.036,.077)))
    part("Phone screen",(0,0,.046),(.305,.524,.025),surface("Warm display",(.81,.69,.47),True))
    depth_pos = camera.matrix_world.inverted() @ (center + camera.matrix_world.to_quaternion() @ Vector((0,0,.064)))
    camera_text(camera,"Channel heading","CHANNEL",-depth_pos.z,depth_pos.x,depth_pos.y+.15,.041,(43,43,68))
    camera_text(camera,"Count",number,-depth_pos.z,depth_pos.x,depth_pos.y+.016,.084,(39,39,65))
    camera_text(camera,"Count label","SUBSCRIBERS",-depth_pos.z,depth_pos.x,depth_pos.y-.12,.032,(43,43,68))
    return center


SHOTS = {
    2: ((1.03,-4,2.31),(.02,.20,1.52),44,"worry","0","Still zero."),
    6: ((-1.28,-5.2,2.78),(.16,.62,1.50),37,"embarrassed","0","Wait. Zero subscribers?"),
    11: ((-2.75,-4.55,2.54),(-.34,.02,1.40),36,"determined",None,"Then I'll make another."),
    18: ((1.82,-4.05,2.72),(-.18,.17,1.28),38,"tired",None,"TAKE 23"),
    24: ((-.84,-3.85,2.22),(-.18,.30,1.59),40,"shock","1,000","Wait. People are watching?"),
    28: ((.15,-2.72,1.81),(-.30,.29,1.57),56,"smile",None,"Started at zero too? Subscribe."),
    31: ((.87,-4.1,2.25),(.05,.37,1.47),44,"grin","100K",None),
}


def render_frame(seconds, output):
    hall = seconds in (2,6,28,31)
    scene = reset_scene(648,1152,30) if seconds==31 else reset_scene(486,864,30)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.adaptive_threshold = .12
    scene.cycles.use_denoising = False
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.28,.39,.60,1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .21
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    stage(hall)
    camera = scene.camera
    position,target,lens,mood,count,caption = SHOTS[seconds]
    camera.location = position
    camera.rotation_euler = (Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type, camera.data.lens = "PERSP", lens
    camera.data.sensor_fit = "VERTICAL"
    area("Face side key", (1.6,-2.6,3.9), (0,.4,1.4), 310, (1,.84,.69), 2.4)
    scene.view_layers[0].update()
    hx, hy = (-.32,.32) if hall else (-.38,.73)
    hand = (hx+.42,hy-.32,1.31 if seconds!=24 else 1.47) if count else None
    if seconds==24:
        hand = (hx+.15,-.76,1.66)
    hero = puppet(scene,camera,"Creator",hx,hy,mood,(235,86,83),hand)
    if seconds in (6,31):
        puppet(scene,camera,"Classmate",.79,1.01,"grin" if seconds==6 else "shock",(99,143,222))
        if seconds==6:
            puppet(scene,camera,"Second Classmate",1.24,1.67,"smile",(119,194,158))
    if count:
        center = phone(camera,Vector(hand) if seconds==24 else hero.hand_world("R"),count)
        if seconds==31:
            target = world_to_camera_view(scene,camera,center)
            (output/"phone_target.json").write_text(
                json.dumps([target.x,1-target.y]),encoding="utf-8")
    if caption and seconds not in (24,28):
        depth = 1.25
        view = camera.data.view_frame(scene=scene)
        extent = max(abs(vertex.y/vertex.z) for vertex in view)*depth
        width = 2*max(abs(vertex.x/vertex.z) for vertex in view)*depth
        size = min(.031,.86*width/(.62*len(caption)))
        camera_text(camera,"Review caption",caption,depth,0,-.72*extent,size,(255,239,199))
    scene.frame_set(seconds*30+1)
    scene.render.filepath = str(output/f"C_{seconds:02}.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    output = Path(sys.argv[sys.argv.index("--")+1]).resolve()
    output.mkdir(parents=True,exist_ok=True)
    selected = sys.argv[sys.argv.index("--")+2:]
    for seconds in (map(int,selected) if selected else SHOTS):
        render_frame(seconds,output)
