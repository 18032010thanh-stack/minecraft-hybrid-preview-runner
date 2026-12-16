# Trail Guide — reference-situation preview

Reference supplied by user: pt19, 1080x1920, nominal 30fps, 1006 video frames, duration 33.576s including audio. Preserve order and underlying ideas; independent drawing/props/title/comment labels, no copied creator handles, reference frames, music or voice. Actor = look 01 Trail Guide; reuse existing HeroRig and native helpers. The reference is white-field 2D with isolated pixel/voxel props, not a fully navigable 3D terrain. All scene timing is an approximate editorial analysis, not frame-accurate source tracing.

| frames inclusive | times | action | animation/camera/asset |
|---|---|---|---|
|0–59|0–2|Intro & cakes|white stage, title, Trail Guide holds cake; orthographic camera, bright emissive face|
|60–239|2–8|Two cake flavors|dark/light pixel cakes, asymmetrical hand pins, gaze/worry and alternating hand movement|
|240–309|8–10.33|Egg breaks glass|wooden base/glass edge geometry, egg arc, crack reveal at contact, reaction|
|310–383|10.33–12.8|Tagged animal locator|brown voxel companion, label, locator dot moves with animal|
|384–494|12.8–16.5|Flail|voxel workbench, core, chain arc around grip, anticipation/settle|
|495–593|16.5–19.8|Chocolate milk armor|milk cup hand movement, brown armor reveal and shock|
|594–644|19.8–21.5|Cushion fort|color block stacking from above, scaled seated character|
|645–677|21.5–22.6|Weapon trims|large hero, pixel blade before/after trim, close-up pose|
|678–824|22.6–27.5|Wolf arrow retrieval|bow, flight, companion fetch/return, hero gaze reaction|
|825–953|27.5–31.8|Carrot armor|carrot handling, orange equipment reveal, worried reaction|
|954–1005|31.8–33.53|Outro|close face zoom and exasperation|

Lighting: standard color transform + emissive 2D outline/shirt/face and shaded pixel cells. Orthographic camera, 1080x1920 30fps. Visual cues derived from reference, no private reference media pushed. Props are authored native shapes; official asset pack is private and not embedded. Foley procedural original, no voice. Technical build check across 11 scenes at start/middle/end via Blender local (no production render). Render control V2 manifest with 1006 exact frames, canary then parallel, actual MP4 decoding, contact sheet. After delivery compare frames at matched times, evaluate face/pose, material, contact, framing, timing, audio and cuts; workflow success != visual QA. Aesthetic limitations until inspected; do not mark approved/final. 

## R2 correction scope (R1 canary + reference review)
- Keep same actor, exact 1006-frame timeline and situation order. Enforce straight vest outline, not circular torso. Use existing rig unchanged outside costume layer.
- Scale/shift cake shot after first reaction, add independently authored impact cues, snowy voxel intro and close face outro; use visual cues from time-aligned reference, not source frames.
- Egg impact: separate wooden base, window, crack and dispersing shards. Name plaque follows companion. Flail uses individual chain links. Horse/wolf have four articulated legs, recognizable muzzle/ears/tail and return contact. Weapon uses existing official item asset plus trim accent; no raw textures committed.
- R2 PNG output compression 65, lossless. Canary changed from 85-frame trim/outro batch to the shorter fort batch to shorten pre-fanout critical path. No frame drop or lower resolution.
- Build-only local smoke test succeeded for every scene at representative frame times. Do not equate this or GitHub success with visual/motion approval.

R1 infrastructure receipt: 49868773846, plan + all 13 render batches succeeded; assembly failed only because ffmpeg was absent on the runner. R2 makes ffmpeg/ffprobe installation explicit before assembly and reduces intermediate PNG volume without changing pixels. R1 visual canary is not accepted. R2 is a candidate until actual rendered video and comparison QA are reviewed.

## R3 implementation (2026-12-17)
Source timeline now 13 groups F0000-1005, including separate bridge and burst. R2 rectilinear costume preserved, authored head-ring/distress variants, textured vanilla cake, glass and oak planks and heavy core, real HUD and bow draw states; independent soft cushion/companion geometry and original held carrot vest concept. No raw third-party pack included. Audio is original stereo foley, not official game audio or reference voice. Technical build passed at start/middle/end 13 scenes on Blender 4.3.2; actual GitHub Blender 5.0.1 frame QA is required. Native probes at 11 high-risk frames; candidate is not final until image, continuity and audio inspection.
R3b: actual 11-frame GitHub QA reviewed. Fixes: correct cake and heavy core model-derived UV crops, defer glass break until after preparation, camera/card timing, short in-reach arm sockets in glass/trim/wolf/carrot, shift flail away from face, visible seated lower limbs, wolf turns on fetch, larger final reaction. Previous early run superseded to avoid full render of known failures.
R3c: R3b 11-frame probe checked; correct UV and visible seated legs confirmed. Last P0 composition pass: move sword blade outside head while keeping grip in reach, align two hands on held carrot armor edge below face, foreground egg and arm, more visible horizontal arrow, flail away from head. Glass foley cues moved to the new collision frame. All build checks remain separate from visual acceptance.
