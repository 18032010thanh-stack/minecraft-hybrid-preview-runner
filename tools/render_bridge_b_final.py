"""Bridge B final: existing native rig and vanilla set, reframed for readable action."""
from math import atan2, pi, sin
from pathlib import Path
import sys
import bpy
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.ideas.original.preview_bridge_red import RedBridge, SHOTS, HITS, BREAK, smooth, lerp, progress

FPS=30
class FinalBridge(RedBridge):
    def __init__(self,width=1080,height=1920,fps=FPS):
        super().__init__(width,height,fps)
        self.scene.eevee.taa_render_samples=6
        self.scene.render.image_settings.compression=15
        self.scene["preview_title"]="Bridge Test | Red | Final"

    def camera_at(self,shot,t,x):
        u=smooth(t,SHOTS[shot],SHOTS[shot+1])
        bx=lerp(x+1.18,0,smooth(t,8.4,11.15)) if t<15 else lerp(x+1.06,0,smooth(t,17.2,19.05))
        fall=progress(t,11.15,13.12)
        # Camera stays in front of the runner, dips towards the falling sand,
        # then closes on the original placed tile while keeping B's head in frame.
        poses=(
            ((x+2.25,-5.7,2.4),(x-.45,.2,.91),33),
            ((.65,-6.0,2.7),((x+bx)*.5,-.05,.86),36),
            ((1.45,-6.2,3.8-.45*u),((x+bx)*.5,-.08,.72-.78*u),34),
            ((1.1,-6.4,2.5),((x+bx)*.5,-.08,.85),36),
            ((x+1.10,-5.8,1.9),(x-.45,.04,.90),34),
            ((2.5,-5.9,2.35),(.55,-.03,.96),36),
            ((1.9-.35*u,-5.6+.15*u,2.5),(.50,-.08,.85),39),
            ((2.2+.22*u,-6.8-.35*u,2.6),(.02,.15,.93),34),
        )
        camera=self.scene.camera
        position,target,lens=poses[shot]
        camera.location=position
        camera.rotation_euler=(Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler()
        camera.data.lens=lens
        self.scene.view_layers[0].update()
        # Framing safety: fit the circular head, planted feet and visible target block.
        # This is continuous (not frame-specific corrections); the camera orientation is unchanged.
        def proj(p):
            k=world_to_camera_view(self.scene,camera,Vector(p))
            return k.x,k.y
        cx,cy=proj((x,-.35,1.58))
        _,ty=proj((x,-.35,1.96))
        r=abs(ty-cy)
        points=[(cx-r*1920/1080,cy+r),(cx+r*1920/1080,cy-r)]
        points.extend(proj((x+d,-.35,0)) for d in (-.43,.43))
        if 5.4<=t<14.6 or 16.05<=t<BREAK:
            bz=.7+.18*(1-smooth(t,8.4,11.15))-3.8*fall*fall if t<15 else lerp(.81,-.5,smooth(t,17.2,19.05))
            if t<13.12 or t>=15:
                points.extend(proj((bx+dx,-.11+dy,bz+dz)) for dx in (-.5,.5) for dy in (-.5,.5) for dz in (-.5,.5))
        if t<5 or t>=39:
            zx=x-1.8 if t<5 else -.86
            points.extend(proj((zx+dx,.65,z)) for dx in (-.30,.30) for z in (.1,2.0))
        extent=max(max(abs(px-.5)/.43,abs(py-.5)/.43) for px,py in points)
        if extent>1:
            camera.data.lens=lens/extent
            self.scene.view_layers[0].update()

    def update(self,t):
        super().update(t)
        # Keep the water glints on the river rather than at the origin.
        for i,wake in enumerate(self.wakes):
            wake.location=(.13*sin(i*4),-.4+1.33*i+.06*sin(t*2+i),-2.60)
            wake.scale.x=.14+.16*(.5+.5*sin(t*4+i))
        pose=self.hero.pose_state
        if 5.4<=t<11.15 or 16.05<=t<19.05:
            block=self.sand if t<15 else self.stone
            snap=smooth(t,8.4,11.15) if t<15 else smooth(t,17.2,19.05)
            block.location.x+=(.52 if t<15 else .44)*(1-snap)
            block.location.z+=(.18 if t<15 else .15)*(1-snap)
            pose.hand_pins['R']=self.pixel(block.location+Vector((-.5,-.35,.04)))[:2]
            self.hero.update(pose)
        if not 27.8<=t<40:
            return
        cx,cy=pose.center
        r=pose.radius
        # The hand stays below eye level; at the impact it follows the actual stone top.
        strike=max(max(0,1-abs(t-hit)/.40) for hit in HITS)
        if t>=BREAK: strike*=1-progress(t,BREAK,BREAK+.5)
        target=Vector(self.pixel((.20,-.26,.04))[:2])
        shoulder=Vector((cx-.55*r,cy+1.12*r))
        direction=(shoulder-target).normalized()
        impact=target+direction*(2.10*r)
        rest=Vector((cx-1.20*r,cy+1.72*r))
        grip=rest.lerp(impact,strike)
        grip.y=max(grip.y,cy+1.25*r)
        pose.hand_pins["R"]=tuple(grip)
        pose.bend["R"]=-1
        self.hero.update(pose)
        camera=self.scene.camera
        # Sprite handle-to-head direction, in the camera plane, follows the stone.
        wind=Vector((-1.0,.38))
        contact=(target-grip).normalized()
        aim=wind.lerp(contact,strike).normalized()
        angle=atan2(-aim.y,aim.x)-pi/4
        self.pickaxe.matrix_world=(Matrix.Translation(self.hero.hand_world("R"))
                 @camera.rotation_euler.to_matrix().to_4x4()
                 @Matrix.Rotation(angle,4,"Z")
                 @Matrix.Translation((.29,.27,.026)))

if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    output=Path(args[0]); output.mkdir(parents=True,exist_ok=True)
    production=FinalBridge()
    numbers=range(int(args[1]),int(args[2])) if len(args)==3 else [int(v) for v in args[1].split(",")]
    for frame in numbers:
        production.scene.frame_set(frame+1)
        production.update(frame/FPS)
        production.scene.render.filepath=str(output/f"{frame:05}.png")
        bpy.ops.render.render(write_still=True)
