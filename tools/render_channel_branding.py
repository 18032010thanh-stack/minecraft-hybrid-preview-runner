"""Native Blender branding from the existing drawn HeroRig."""
import sys
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.common.native_contours import reset_scene
from src.ideas import native as N
from src.ideas.original.rig import HeroRig, Pose
from src.ideas.original.preview_costumes import sky_pilot
out=Path(sys.argv[sys.argv.index("--")+1]).resolve()
out.mkdir(parents=True,exist_ok=True)
N.WIDTH=N.HEIGHT=800
scene=reset_scene(800,800,30)
scene.camera.data.ortho_scale=8
scene.display.render_aa="32"
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGB"
N.polygon("Apricot background",((0,0),(800,0),(800,800),(0,800)),(255,185,135),-2)
N.ellipse("Soft circular backdrop",400,400,342,342,(255,211,169),z=-1)
hero=HeroRig("SkyPilotLogo")
p=Pose(center=(392,340),radius=154,head_angle=-.08,expression="grin",gaze=(.12,-.08),hands={"L":(-.72,2.18),"R":(1.45,.26)},foreground_hand="R",bend={"L":1,"R":-1})
hero.update(p)
sky_pilot(hero)
for key,obj in hero.objects.items():
    if key.startswith("leg_"):obj.hide_render=True
# Two native ink strokes suggest a friendly wave.
N.line("Wave short",((650,322),(671,309)),(59,39,32),7,z=.75)
N.line("Wave long",((654,350),(679,350)),(59,39,32),7,z=.75)
scene.render.filepath=str(out/"CHANNEL_LOGO.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/"CHANNEL_LOGO.blend"))
