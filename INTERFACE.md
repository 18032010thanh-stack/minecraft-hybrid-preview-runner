# Production interface

Project root: `/workspace/scratch/7f5a5852b867/production`.
All final/proof image rendering is Blender on GitHub Actions. Local Python geometry, analysis and validation are allowed; do not render production locally.

## Shared modules owned by root

`stickman.art` exports `Canvas`, `Camera`, `mix`, `ease`, `clamp`, `lerp`, `rnd`, `PI`.
Coordinates: screen 1080 by 1920, x right/y down. World x right/y UP. World actor standing head ~y285, feet y10. Typical camera scale 1.8–2.5 and floor screen y1450. A standing character has hip y160, shoulder y252, head y299, head radius25, legs 82+82, arms75+75; white strokes width14, outer stroke20. Scale frames for medium/wide shots rather than changing body proportions.

`Camera(cx=0, cy=0, scale=2.0, sx=540, sy=1450)`; `cam.p((x,y)) -> screen tuple`; `cam.scale` property. Optional subtle camera shake belongs in sx/sy only around impacts.

`Canvas()` has `.shapes`, `.labels` and `.meta` dict. Shapes are `(points, color, z)` where points are screen tuples, color is RGB bytes OR list of per-vertex RGB bytes. Larger z is closer. z must remain <15; camera z30. Set scene background z=-8, distant=-6, mid=-4, props=-1 to1, characters2 to4, foreground6, labels10.

Methods (return None):
- `poly(points,color,z=0)`; `rect(x,y,w,h,color,z=0)`
- `line(a,b,width,color,z=0)`; `path(points,width,color,z=0,closed=False)` with rounded joints
- `disc(x,y,r,color,z=0,n=32)`; `ellipse(x,y,rx,ry,color,z=0,n=40)`
- `gradient(x,y,w,h,top,bottom,z=-8)` vertex gradient, not banded strips
- `glow(x,y,r,color,background=(8,18,32),strength=.4,z=-5,rings=12)`; soft layered light, use behind foreground props
- `text(text,x,y,size=32,color=(240,245,250),align='CENTER',z=10)` native Blender font geometry; no source images
- `wp(cam,points,width,color,z=0,closed=False)` world path
- `wl(cam,a,b,width,color,z=0)` world line
- `wr(cam,x,y,w,h,color,z=0)` world rectangle whose bottom is y; height upwards
- `wd(cam,x,y,r,color,z=0,n=32)` world disc
- `wpoly(cam,points,color,z=0)`

`stickman.rig` exports:
- `pose(hip=(0,160),lean=0.0,feet=None,hands=None,head_tilt=0.0,face=1) -> dict`. Angles radians: positive lean toward +x. Feet/hands each ordered [left,right] WORLD tuples, labels left/right are visual limbs. Defaults stand. Stable signed IK, clamped reachable endpoints. Returned points keys hip, chest, neck, head, hip_l/r, knee_l/r, ankle_l/r, shoulder_l/r, elbow_l/r, wrist_l/r. `_meta` contains reach errors and intended endpoints. For exact hand target, choose hip so target is in reach, rather than rely on clamp.
- `walk(x,t=0,floor=0,face=1,energy=1.0,stride=145) -> dict` uses displacement-driven phase and fixed world stance contacts. x and stride world units. Energy affects hip lean and arm amplitude; not a license for constant speed. Episode determines variable x(t).
- `draw_actor(canvas,cam,points,color=(245,249,252),accent=(92,205,225),z=2,head_radius=25,shadow=True)` black outlined white flat native geometry, accent wristband. Returns nothing. Hands support visible contact; white joints hide black seam internally.

`stickman.world` exports:
- `sky(canvas,t=0,palette='night',sun=0,camera_x=0)` gradient, atmospheric celestial light and clouds.
- `city(canvas,cam,t=0,palette='night',base=1160,density=1.0)` layered parallax skyline, meaningful windows/rooftops.
- `ground(canvas,cam,t=0,y=0,left=-3000,right=3000,theme='stone',depth=420)` shaded bevel slab, seams and top highlights.
- `rain(canvas,t,intensity=1,wind=.3,z=6)` deterministic analytic streaks, no external texture.
- `sparks(canvas,cam,origin,t,age,color=(255,193,97),count=22,z=5)` ballistic particles; age >=0 seconds.
- `dust(canvas,cam,origin,age,amount=1,z=1)` restrained rings/puffs.
- `water(canvas,cam,t,y=-70,left=-3000,right=3000,warm=0,z=-2)` layered reflective water surface.

## Episode module contract

Each assigned module `stickman/ep01.py` etc exports `ID`, `TITLE`, `DURATION` (40.0 default), `FPS=30`, `SHOTS` (list of start/end/purpose dictionaries), `AUDIO` dict describing music mood and event list, and `frame(t) -> Canvas` for t in [0,DURATION). `c.meta` must include `episode`, `time`, `shot`, `action` and any contact metrics meaningful to current action. Expose scene state for independent analytic QA. Deterministic with absolute t; no random state or frame-order dependence.

Each episode should have 7–10 motivated shots, varied scale/timing, anticipations, contact holds and aftermath. At least one calm reaction hold and one accelerating sequence. Do not loop generic running for entire film. Labels sparse, readable 36–48 screen px; end caption appears after visible payoff. Keep principal action in x110..970 and y350..1610 at intended shot. No copied logos or reference pixels/audio.

Only edit your assigned episode files. Shared helper needs: message root; do not edit root modules. Scratch code development and analytic tests allowed. Root integrates/pushes via GitHub MCP. Source imports can be checked once core files exist.

## Selected original stories

EP01 CARRY EACH OTHER (40s): On a damaged canal footbridge, one impatient traveler races ahead while a quiet repairer tightens the railing and boards. The traveler breaks through, suspended over rising water. The repairer drops their tool, braces/anchors rope, catches and hauls the traveler up; traveler helps secure the final plank. Two walk across together in warming light. No victory trophy, no reference plot copied. Main motions run, crouch/repair, abrupt fall, hanging/reach, planted pull, assisted recovery, cooperative carry. Distinctive canal architecture, riveted bridge, debris, ripples, lamp reflections.

EP02 FIND THE RHYTHM (40s): Two rowers in one boat compete with each other. Opposing power strokes spin/rock boat near a closed narrow lock. One stops, taps a steady beat; the other listens; their oars synchronize. They accelerate through turbulent water at the opening, then rest with a shared small salute. Camera starts wide then close hand/oar/face body language, tracking side and final wide dawn. Physically show blade entering/leaving water and stroke force; hands attached to oar handles. Distinctive waterfront/lock gates, reeds, boat hull, oarlocks.

EP03 NOT WASTED (40s): A potter tries to shape a tall clay vase, rushes, and it collapses/cracks. Frustration pause; sees useful fragments. Patiently reforms and joins them into a broad, stable bowl with luminous golden seams. A small visitor places a flower in the finished bowl; potter lowers tense shoulders. Visible craft actions/objects carry the meaning. Workshop with spinning wheel, shelves, warm kiln and rainy window; camera highlights synchronized hands on clay and visible before/after form. Keep lines and scale cinematic, not a slideshow.

EP04 THE WAY BACK (40s): City courier chases a departing tram, sees an older traveler spill a bag, brakes and turns back. They kneel and gather the rolling items; tram leaves. Courier sits briefly disappointed. Traveler unfolds a compact kick scooter and offers it; both travel toward the delivery window, courier hands over a small plant, recipient puts it next to an empty pot and opens warm window light. End on changed relationship, not a text-only moral. Physically distinct run, brake/pivot, kneel, reach, handoff, scoot and balance. No dangerous riding or traffic confrontation.

EP05 KEEP THE BEAT (40s, root): Street drummer practices to an empty plaza, rhythm develops through missed hits and repetition. At first public performance a stick snaps just as people gather. Drummer freezes, then changes to palms/rim taps and builds a new rhythm. A child/second figure claps, audience joins, final shared bow amid warm plaza light. Strong intentional percussion synchronization, anticipation/strike/rebound and hand/stick exact contact. Original authored audio, no copied music.

Quality remains unproven until native renders and moving clips pass review. Current FINAL=0/5; never mark final because workflow succeeded.
