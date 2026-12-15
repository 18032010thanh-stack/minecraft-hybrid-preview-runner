# VIDEO 03 — Seatbelt Singe

Source: `YTSave.to_Shorts_Media_ei-CogBYmVc_Seatbelt-Singe_001_1080p.mp4`. Picture: **264 frames at 30fps, 8.8000s**, 1080×1920. Container/audio: 8.8700s. Frame indices below start at0.

**Status:** observed and specified; Blender-native candidate code built. Not rendered/QA-approved/final. Audio is present, but transcript has not been verified in this analysis.

|Shot|Frames|Seconds|Method|Action|
|---|---:|---:|---|---|
|V03_S01|0–86|0.000–2.900|DRAWN_EDITOR_UI|Visible dark animation-editor interface framing a white stage. Orange smiling figure stands right with raised right hand. Gray seatbelt buckle/short webbing left. Mouse enters type tool and types 105 then degree sign above; buckle becomes selected with transform box and dragged up-right toward raised hand.|
|V03_S02|87–89|2.900–3.000|DRAWN|Brief white flash/crossfade replaces editor with the parked blue sedan and driver.|
|V03_S03|90–157|3.000–5.267|DRAWN|Orange driver holds hot silver buckle at right side of face, hand/arm reddish. Wide worried eyes with white pupils and curved distressed mouth; then closed wincing eyes and a blue tear down right cheek.|
|V03_S04|158–263|5.267–8.800|DRAWN|Cut overhead to blue sedan parked diagonally between white lines. Driver door swings outward left. Orange figure tumbles out headfirst, lies on dark asphalt with burnt red hand. Figure winces, then angry face and raises/reaches with injured hand.|

## V03_S01 — editor_setup

**Camera:** Static frontal screen-capture-like view, slight source crop/zoom.

**Environment/material/light:** Dark UI menu row Modify Text Commands Control Debug Window Help, white stage, scrubbar and gray timeline cells/controls below; sans-serif black105°; eight black transform handles; arrow cursor.

**Observed samples:** 0 cursor left of figure; .8 typed105;1.6 selected buckle left;2.4 buckle above raised hand.

**Fidelity requirement:** UI is part of the original video and must be recreated, not discarded as lead-in. Text is105°, not1050.

## V03_S02 — flash_transition

**Camera:** Editor dissolves to front exterior windshield view.

**Environment/material/light:** Strong white veil hides most details during transition.

**Observed samples:** Native30fps inspected: f82–86 editor zoom; f87–88 brightening; f89 blank white; f90 car faint under white.

**Fidelity requirement:** Native layered alpha transition; no extra shot.

## V03_S03 — hot_buckle_front

**Camera:** Front exterior view through windshield; driver large nearcenter-left; hood dominates bottom; subtle camera move.

**Environment/material/light:** Blue sedan, thick dark body outlines, blue sky/sun upper-right, hot white highlights on roof, gray seats, rearview mirror, gray tinted glass/reflections; parking area/grass beyond.

**Observed samples:** 4.0 worried;4.8 crying.

**Fidelity requirement:** Hot arm red gradient and glints explain joke; keep buckle anatomy and hand contact.

## V03_S04 — fall_outside_car

**Camera:** High three-quarter view; camera slowly drifts/zooms.

**Environment/material/light:** Four-door blue sedan; open driver door shows gray steering wheel/dashboard and seats; blue panel reflections; tires/hubs; asphalt and white bay lines.

**Observed samples:** 5.6 door opening;6.4 person tumbling;7.2 lying pain;8.0 angry.

**Fidelity requirement:** Do not omit door geometry/interior or replace with front view. Film ends with injured character outside.

## Reconstruction and validation

The implementation uses native mesh fills, flattened Bezier outline curves, controlled drawing layers, per-shot camera transforms, and deterministic frame-addressable construction. It contains authored control contours rather than input-frame image planes. The manual candidate requires side-by-side render inspection; source-derived native vector contours can retain more precise outlines.

Build verification completed in Blender4.3.2 for representative shot states. A successful build verifies source validity only. Render is delegated to GitHub. Full-video QA remains at0 of1.

The source audio should be privately synchronized from the original clip; public distribution clearance is handled by the root asset registry. No speech or effects were invented in these specifications.
