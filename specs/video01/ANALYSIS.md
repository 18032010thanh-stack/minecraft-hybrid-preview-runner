# VIDEO 01 — Cushions be like

Source: `YTSave.to_Shorts_Media_3RIw4bzBB3A_Cushions-be-like_001_1080p.mp4`. Picture: **269 frames at 30fps, 8.9667s**, 1080×1920. Container/audio: 9.0326s. Frame indices below start at0.

**Status:** observed and specified; Blender-native candidate code built. Not rendered/QA-approved/final. Audio is present, but transcript has not been verified in this analysis.

|Shot|Frames|Seconds|Method|Action|
|---|---:|---:|---|---|
|V01_S01|0–66|0.000–2.233|HYBRID|A row of squat red rectangular cushions recedes through a sunlit Minecraft meadow. Blue-shirt white circular-face drawn rider appears far away and slides seated toward camera. Forward-facing feet remain extended; black arms rest by body.|
|V01_S02|67–93|2.233–3.133|HYBRID|Cut to medium blue rider sitting on red cushion on the near end of a narrow cobblestone bridge. Rider smiling, body upright, left foot angled down and right foot out.|
|V01_S03|94–119|3.133–4.000|HYBRID|Continue seated rider on red cushion over deep terraced valley; no character species change.|
|V01_S04|120–133|4.000–4.467|HYBRID|Rider continues past meadow; tall blades enter foreground.|
|V01_S05|134–160|4.467–5.367|HYBRID|Camera angle changes sharply to coastline; rider and red pads recede along a stone line through reflective water.|
|V01_S06|161–186|5.367–6.233|HYBRID|Very wide side-on view of horizontal suspended bridge across sky. Red pads spaced regularly; rider travels tiny along it.|
|V01_S07|187–213|6.233–7.133|HYBRID|Red cushion waits outside a wooden village house. Orange-shirt drawn resident is initially visible through door window, then opens door and stands partly in doorway, neutral/surprised.|
|V01_S08|214–241|7.133–8.067|HYBRID|Blue rider approaches quickly along centered row of red cushions; seated grin expands from distant small silhouette to close-up.|
|V01_S09|242–268|8.067–8.967|HYBRID|Cut back house. Orange resident shifts from surprise to alarm; blue rider arrives from left onto waiting red pad. Resident retreats/flies inside; black limbs briefly visible beyond open door. Blue remains sitting and smiling.|

## V01_S01 — long_grass_track

**Camera:** 3D perspective; very low to ground, line of cushions diagonal from foreground right to distant left; camera travels and widens.

**Environment/material/light:** Block-pixel grass, lush blade cards, terraced dirt/grass hills, large softly lit blue sky with pale layered clouds.

**Observed samples:** Frame0 empty;10 first tiny rider;54 medium rider;55 one-frame near-camera smear with large cropped-right head;56–66 empty after the rider passes.

**Fidelity requirement:** Minecraft geometry mandatory, 2D rider remains flat line art.

## V01_S02 — bridge_tracking_a

**Camera:** Track rider at head height; perspective frame center; background changes while actor/cushion stay near center.

**Environment/material/light:** Cobblestone bridge spans one-block ledges; grass and exposed dirt descend.

**Observed samples:** 2.4s source head centered approx x540 y990, red cushion near y1240.

**Fidelity requirement:** Native separate camera-facing character layer and 3D occlusion/contact.

## V01_S03 — bridge_tracking_b

**Camera:** Tracking medium view, head stays approximately same size; valley behind.

**Environment/material/light:** Bright pixel cobblestone front face, shaded cliff, dense yellow-green grass, dirt/grass terraces.

**Observed samples:** 3.2s representative.

**Fidelity requirement:** High-risk: camera parallax and block shadows cannot be painted plates.

## V01_S04 — bridge_meadow

**Camera:** Same rider medium framing; changing landscape reveals progress.

**Environment/material/light:** Cobblestone bridge crossing near ground, leafy distant horizon and bright green grass.

**Observed samples:** 4.0s representative.

**Fidelity requirement:** Preserve smile and fixed seated control contours.

## V01_S05 — bridge_water_approach

**Camera:** Fast lateral movement/whip transition; rider partly off left; perspective vanishing point far right.

**Environment/material/light:** Pale block sand in foreground, rippled reflective water, distant coastal wooded land.

**Observed samples:** Frames134–143 empty;144 rider enters partly clipped left;145–148 rapid recession;149–160 tiny held poses.

**Fidelity requirement:** Need motion blur consistent with fast camera change.

## V01_S06 — bridge_side_long

**Camera:** Low shoreline viewpoint with slight horizontal pan; bridge horizontally crosses at approximately y910px.

**Environment/material/light:** Large sun high in pale blue sky, layered clouds, green birches on left, stepped white sand on right, water reflections.

**Observed samples:** Frames161–172 empty. Rider holds at173–174 on right,175–176 at next cushion left,177–178 center,179–180 left,181–182 clipped left. Frames183–186 empty. The tiny face is shaded gray rather than plain white.

**Fidelity requirement:** Hero lighting/high-risk water/reflection shot.

## V01_S07 — house_waiting

**Camera:** Three-quarter facade view; camera slightly pushes/adjusts.

**Environment/material/light:** Oak log pillars, plank facade, cobblestone stair gable, two windows, two lit wall torches, oak door, pixel grass.

**Observed samples:** 6.433 door shut eyes through window; 6.767 resident at open door;7.1 hold.

**Fidelity requirement:** Door leaf occludes resident correctly; native 3D house and 2D resident.

## V01_S08 — incoming_frontal

**Camera:** Frontal low shot, vanishing point centered; apparent actor scale accelerates near camera.

**Environment/material/light:** Grass meadow corridor with block banks and tall grass; pale clouded sky.

**Observed samples:** 7.433 tiny rider;7.767 mid;8.0 close.

**Fidelity requirement:** Use perspective acceleration, not linear 2D scale alone if integrated3D.

## V01_S09 — house_arrival

**Camera:** Same three-quarter house composition, mild camera motion.

**Environment/material/light:** Same house, red pad foreground, doorway reveals gray stone floor.

**Observed samples:** 8.1 resident neutral;8.433 anxious;8.767 blue on pad and orange limbs inside.

**Fidelity requirement:** Highest contact/occlusion requirement: pad landing and door interaction.

## Reconstruction and validation

`src.drawn.cushions_environment.build(1,t,ctx)` now creates genuine Minecraft geometry for all nine shots: visible terrain faces, grass cards, textured bridge blocks, native red cushion shader, block trees, coast, reflective water, and visible wooden house/door geometry. It combines the world with 269 frame-addressed native drawing files, of which222 contain visible character geometry. The47 empty drawing frames match inspected absent-character periods. The renderer reads native vertices and triangles; no original video image plane is used.

Frame94 pad anchors were calibrated in screen coordinates: x390–690, top-front y1237 and bottom y1311. The camera has lens35mm, horizontal sensor36mm and vertical shift.100; pad width.87. These anchor checks do not establish environmental likeness. The MC texture pack is a licensed CC0 candidate, not an approved exact texture match. The manual drawing builder is retained separately as a fallback benchmark.

Build verification completed in Blender4.3.2 for representative shot states. A successful build verifies source validity only. Render is delegated to GitHub. Full-video QA remains at0 of1.

The source audio should be privately synchronized from the original clip; public distribution clearance is handled by the root asset registry. No speech or effects were invented in these specifications.

## Outstanding visual work

GitHub rendered frames are required to judge the world and character together. Major unresolved fidelity items are shot-specific landscape dimensions, sky/cloud structure, lighting and block texture appearance, water/reflections, house/door contact and occlusion, tiny character haze, and isolated motion strokes. Candidate contours and environment geometry must not be described as final replicas. No full QA pass has been consumed.
