# VIDEO 02 — Crunchy leaves

Source: `YTSave.to_Shorts_Media_4QeqthL1hT4_Crunchy-leaves_001_1080p.mp4`. Picture: **205 frames at 30fps, 6.8333s**, 1080×1920. Container/audio: 6.8963s. Frame indices below start at0.

**Status:** observed and specified; Blender-native candidate code built. Not rendered/QA-approved/final. Audio is present, but transcript has not been verified in this analysis.

|Shot|Frames|Seconds|Method|Action|
|---|---:|---:|---|---|
|V02_S01|0–46|0.000–1.567|DRAWN|Orange-shirt round-headed figure walks happily in front. Blue-shirt round-headed figure follows while looking down at gray smartphone. Both have black single-stroke limbs and white circular heads.|
|V02_S02|47–84|1.567–2.833|DRAWN_PHOTO_PROP|Cut low to a curled photographic dry tan leaf on drawn pavement. Thick black foot enters from upper-right, rolls toe/sole down, flattens leaf; small leaf fragments fly.|
|V02_S03|85–130|2.833–4.367|DRAWN|Orange figure becomes large foreground horizontal floating figure, arms relaxed and eyes shut with blissful brows. Warm sunbeam and yellow star sparkles illuminate it. Blue remains on path by tree, changes to frightened/worried expression.|
|V02_S04|131–160|4.367–5.367|DRAWN_PHOTO_PROP|Cut to same dry curled leaf/low background. Blue character repeats crushing step; leaf fragments scatter. Warm tint remains from nearby beam.|
|V02_S05|161–204|5.367–6.833|DRAWN|Blue figure now floats sideways low-left; orange figure floats upper-right. Both close eyes in bliss, with tiny blue wet highlights/tears. Two warm vertical sunbeams and sparkles. Camera pulls out to show both above sidewalk.|

## V02_S01 — overhead_walk

**Camera:** Oblique top-down tracking along diagonal pavement from lower-left to upper-right.

**Environment/material/light:** Gray large pavement slabs with dark seams, pale green lawn with drawn tufts, dense scribbled dark-green hedge, upper-left brown tree, large lower-right foreground branch with tan autumn leaves, gray creator signature.

**Observed samples:** 0,.8,1.2,1.45s; walking alternate legs and phone gaze; foreground branch creates depth.

**Fidelity requirement:** Do not replace drawn hedge/tree with voxel scene. Face strokes and phone grip are priority.

## V02_S02 — first_leaf_stomp

**Camera:** Low macro perspective near ground; slight push-in during impact.

**Environment/material/light:** Drawn blue sky/cloud, distant house silhouettes, low gray masonry wall, green hedge and brown tree left; sharp realistic curled leaf contrasts with cartoon world; soft contact shadow.

**Observed samples:** 1.6 leaf;1.7 toe enters;1.95 foot bent;2.2 flattened;2.7 compressed.

**Fidelity requirement:** The reference leaf is PHOTO/realistic, not Minecraft and not generic flat cartoon maple. Needs dedicated matching geometry/material or licensed photo analogue.

## V02_S03 — orange_ecstasy

**Camera:** High oblique view similar to path; orange head large right foreground, body extends left. Camera eases back.

**Environment/material/light:** Pale yellow light cone diagonally from upper-right, translucent oval floor pool, sparkles, leafy hedge, tree trunk, gray creator signature.

**Observed samples:** 2.95 floating starts;3.2 huge orange head right;4.0 blue worried;4.2 hold.

**Fidelity requirement:** Full face redraw into bliss rather than generic smile. Yellow overlay affects every object under light.

## V02_S04 — second_leaf_stomp

**Camera:** Low macro source composition as shot2; foot enters angled from upper-right then rotates down.

**Environment/material/light:** Same photographic leaf, soft shadow, drawn tree/hedge/sky/wall.

**Observed samples:** 4.4 leaf alone;4.6 bent foot enters;4.8 contact;5.0 flat;5.2 held pressure.

**Fidelity requirement:** Preserve reused setting and exact contact timing; no substitute3D Minecraft foot.

## V02_S05 — both_levitate

**Camera:** High oblique/top-down wide scene, receding scale in final seconds.

**Environment/material/light:** Same drawn path, tree, hedge, grass, foreground large brown branch with autumn leaves.

**Observed samples:** 5.4 blue horizontal first;5.6 both;6.4 wider.

**Fidelity requirement:** Preserve two independent beams and negative space; no new ending.

## Reconstruction and validation

The implementation uses native mesh fills, flattened Bezier outline curves, controlled drawing layers, per-shot camera transforms, and deterministic frame-addressable construction. It contains authored control contours rather than input-frame image planes. The manual candidate requires side-by-side render inspection; source-derived native vector contours can retain more precise outlines.

Build verification completed in Blender4.3.2 for representative shot states. A successful build verifies source validity only. Render is delegated to GitHub. Full-video QA remains at0 of1.

The source audio should be privately synchronized from the original clip; public distribution clearance is handled by the root asset registry. No speech or effects were invented in these specifications.
