# VIDEO 04 — Every car sunshade ever

Source: `YTSave.to_Shorts_Media_rfs286VUk9w_Every-car-sunshade-ever_001_1080p.mp4`. Picture: **229 frames at 30fps, 7.6333s**, 1080×1920. Container/audio: 7.6858s. Frame indices below start at0.

**Status:** observed and specified; Blender-native candidate code built. Not rendered/QA-approved/final. Audio is present, but transcript has not been verified in this analysis.

|Shot|Frames|Seconds|Method|Action|
|---|---:|---:|---|---|
|V04_S01|0–117|0.000–3.933|DRAWN|Persistent top white title Every car sunshade ever:. Front of blue sedan: orange driver on right, white bunny/three-lobed-ear character in blue on left. Both initially relaxed; driver lifts gray coiled sunshade, wrestles its two lobes. Bunny turns, complains/angry then shocked. Shade suddenly spreads wide across windshield and pushes bunny aside.|
|V04_S02|118–171|3.933–5.733|DRAWN|Cut low side of same blue sedan. Bunny ears initially seen through closed passenger window; door opens and bunny flies/lands toward camera with gray shade behind. Bunny fills foreground, shocked then angry crying with blue tears; orange driver remains calmly visible small inside.|
|V04_S03|172–228|5.733–7.633|DRAWN|Cut back frontal car. Bunny points/complains; driver holds gray sunshade folded vertically with uneasy expression. Shade springs wide again, pushing bunny left/back.|

## V04_S01 — front_sunshade_struggle

**Camera:** Frontal medium-wide parked sedan; very limited camera movement; windshield characters framed upper-middle, large hood bottom.

**Environment/material/light:** Black windshield rim, gray seats/headrests, rearview mirror, translucent glass reflections, gray parking bays and grass strip; tan/yellow headlights and dark grille.

**Observed samples:** 0 smile/cute bunny; .8 bunny notices, shade appears;1.6 vertical lobes and angry faces;2.4 struggle;3.2 wide shade over bunny.

**Fidelity requirement:** Most distinctive elements: bunny ears, spring-loop folding shape, small facial redrawn controls and bright title strip.

## V04_S02 — side_ejection_reaction

**Camera:** Low exterior passenger-side view; foreground bunny approaches very rapidly, large head and ears; fixed car background.

**Environment/material/light:** Blue sky and bright sun upper-right, blue sedan side with dark window, open door at right edge, seat silhouettes, dark speckled asphalt. Title remains fixed at top.

**Observed samples:** 4.0 side door closed;4.8 huge bunny shocked;5.6 crying angry bunny.

**Fidelity requirement:** Perspective scale jump is intentional; preserve bunny silhouette and open door foreground occlusion.

## V04_S03 — front_repeat

**Camera:** Same first front view and persistent title.

**Environment/material/light:** Same windshield, seats, hood and title strip.

**Observed samples:** 6.4 bunny angry pointing, driver neutral;7.2 shade wide and bunny obscured.

**Fidelity requirement:** Repeated action is original ending, must not replace with invented resolution.

## Reconstruction and validation

The implementation uses native mesh fills, flattened Bezier outline curves, controlled drawing layers, per-shot camera transforms, and deterministic frame-addressable construction. It contains authored control contours rather than input-frame image planes. The manual candidate requires side-by-side render inspection; source-derived native vector contours can retain more precise outlines.

Build verification completed in Blender4.3.2 for representative shot states. A successful build verifies source validity only. Render is delegated to GitHub. Full-video QA remains at0 of1.

The source audio should be privately synchronized from the original clip; public distribution clearance is handled by the root asset registry. No speech or effects were invented in these specifications.
