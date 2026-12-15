# WILLFORGE EP06 R01 — 365 Days of Squats

## Scope / references
New original episode; no separate EP06 reference was supplied. Style baseline: approved EP01 video run 48740616459 and source commit 977616a38a01e57d0a6fff349aad7917e3c59589; EP04 R04 explicitly approved final run 49474274811 commit fc88fb0c6a40d75f9c87999d0406fcc29ba05b40; EP05 R02 pending review. Do not change prior episodes. Match EP01 identity and R04 continuous cadence, not copy source video pixels. No AI-generated images. Existing park generator and existing licensed sprite/font assets only; no third-party additions. Fictional training counts, stylized motion, not technique advice.

## Shot plan (50 s / 3000 global frames at 60 FPS)
- 0–12 s (0–719): three distinct squatting cadences; Motivation 4 reps until 4.4s, transition to phone 4.4–5.1s. Discipline full standard squat; Obsession faster with no frozen rest sets.
- 12–22 s (720–1319): keep EP04 approved independent head-first turn 12.38–13.25s; Motivation leaves to left by 15.9s. Discipline deep squat, Obsession jumps with max 45px foot lift. Caption follows story.
- 22–29.5 s (1320–1769): rain and floor ripples. Discipline split stance, Obsession switch-jump alternating feet during airborne phase only. Max 58px foot lift.
- 29.5–50 s (1770–2999): winter, strongest music section. Discipline planted pistol squat with visible free leg; Obsession tuck jump 74px body lift + 33px leg tuck; red lower-leg accent. No limb removal. Last caption WHICH ONE ARE YOU? Continuous action to ending.

## Rendering / design
Use established EP01 head radius 35.5px, stroke 22px, upper/lower arm 77/78px, legs 84/84px. The solver preserves all segment lengths; continuous integrated rates with smooth changes and grounded contact constraints. Motion has no stop-start clusters. Fixed orthographic three lanes 180/540/900; inherited virtual x projection .76, stage vertical shift -205. Retain dark multi-depth city silhouettes, warm lanterns, rail and matte court; add restrained perspective station outlines. Use actual Blender Cycles planar meshes with emission materials and depth separation, then existing compositor for park, typography, weather and body-only dim glow. No harsh neon. Vertical motion streaks follow pelvis displacement; landing marks follow foot contact transition. Render true 405x720 portrait active area inside 560x720 canvas, no stretch, no 1080p before explicit preview acceptance.

## Audio
Reuse supplied Fearless Funk privately; original procedural air/foot/landing foley derived from the same global time events. Do not upload the user's music to the public repo; redistribution rights unverified. Existing cut points align with EP04 accepted edit; not a claim of exact beat transcription.

## QA and execution
1. Source motion all 3000 frames: no frozen rate, bone error 3.41e-13 px, no floor penetration, all contacts correct, max projected joint step 41.975 px/frame after fixing the initial 113.45 px wrist swing. Airborne frames Day30/100/365 264/196/546. Actual geometry pass 261110 polygons. Stage-head clearance min 1159.724 in 1100–1580 actor crop.
2. Actual render shards at 560x720 only, six parallel 500-frame shards. Verify full exact frame coverage and native Cycles receipt; inspect the MP4 sample sequences for head, pose, action legibility, contact, lighting and EP01/EP04 style. 
3. Assemble one stream at 60fps; decode all 3000 frames, verify timestamps and seams, produce contact sheet for each chapter; mix and verify audio privately. User approval required before a separately gated 1080p job. No duplicated render and no final claim before real video verification.
