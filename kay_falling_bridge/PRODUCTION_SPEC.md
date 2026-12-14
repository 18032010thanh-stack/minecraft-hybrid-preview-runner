# FALLING BRIDGE — native Blender 2D production

## Input and scope
User-supplied Falling Bridge MP4, 1080 x 1920, 60 fps, exactly 2136 video frames (35.600s). AAC stereo 44.1 kHz, 1536 packets / 35.665850s; preserve the original audio only in the private deliverable, never publish the source footage/audio to GitHub. Use only this new reference and the native EP01 foundation from db7a18adfc684b8d6aab072af7b549bfe6886fec. No QMS2, source images as textures, pixel-derived mesh, volumetric characters, AI art, or later Kay production source. Keep source title, lime/red/blue/gold palette and final outcomes as observed. Separate branch; no changes to EP01.

## Scene / timeline
All four lanes remain synchronized. Timing below is approximate visual observation, not exact source joint recovery. The renderer has 36 sparse head/camera/progress measurements per lane and authored motion between them. Native component art is independent of source images.

| Time (s) | Madness (lime) | Obsession (red) | Discipline (blue) | Motivation (gold) |
|---|---|---|---|---|
| 0–6 | Fast run | Faster run | Steady run | Starts fast; “This is easy!” |
| 6–10 | Continues | Trips, hits deck, “GET UP.” and recovers | Maintains pace | Slows progressively |
| 10–14 | Collapse accelerates behind him | Runs with fatigued forward lean | Crouches, retrieves pouch, “Just in case.” | Larger camera close-up; fatigue |
| 14–17 | Flock interferes; swats birds | Continues despite flock | Carries pouch; protects head | Swats birds, stops |
| 17–23.5 | Failing span, drops, grabs hanging section, climbs beside far cliff | Continues running | Continues running | Bridge overtakes him, falls; lane desaturates |
| 23.5–27.5 | Guard denies passage, struggle, barrier | Approaches far platform | Continues with pouch | Empty collapsing bridge |
| 27.5–31.5 | Jumps barrier, recovers | Guard encounter and impacts; gate damaged | Reaches guard | Empty bridge/cliff |
| 31.5–34.7 | Safe on platform, battered | Safe, exhausted | Presents pouch, guard opens gate, walks through intact | No recovery |
| 34.7–35.6 | BATTERED | EXHAUSTED | INTACT | FELL; heading WHICH ONE ARE YOU? |

## Art / code
- Four independent 1080 x 378 native Blender scenes, one orthographic camera per lane, screen-fixed typography/progress overlay. Native header 246 px, footer 162 px; vstack produces exactly 1080 x 1920. Source separators vary 1 px; normalize to even lane heights for video compatibility.
- Reuse CalibratedRig / Rig2D: persistent torso/head/upper and lower arms/legs, parent-child 2D pivot hierarchy, fixed limb lengths, independently editable actions. Run foot anchors and swing phases, variable progress speed, authored fall/brace/stand/climb/contact poses and transitions. Guard uses independent gray rig and cap geometry.
- 48 bridge spans along a continuous world coordinate track; individual wooden boards, bevels/grain, fasteners, posts, two sagging handrail ropes, bottom rope, suspension cords; span right hinge and timed collapse based on lane progress. Splinters have authored ballistic trajectories. Final Madness span remains hanging temporarily. No per-frame mesh generation.
- Dark navy gradient canyon, layered silhouetted rock profiles and dust. Wooden palette, concrete far platform and cliff, striped hinged barrier, warm lamp and red sensor, soft native gradient glow. Independently animated birds with wing pivots, pouch, abstract injury marks, brief stylized impact rings/flash and subtitles. No third-party asset downloads. Lato/DejaVu fonts are preinstalled; no font files republished.
- Camera tracks semantic head location and scale, preserving independent lane trajectories, zooms for trip/fatigue/guard/fall and stable final rest. Native persistent plane meshes; Z is paint order only. Final Motivation scene uses post-production desaturation below the colored label and above progress UI. 
- Approximation limitations: hand-authored pose/prop trajectories are not exact motion capture, bridge mechanics and impacts are kinematic, and dialogue timing / lighting need visual comparison to the source. No claim of pixel-exact or artistic approval before actual results.

## Execution
Four parallel independent lane jobs; build, save and reopen native .blend, verify planar geometry and sampled limb lengths, render representative risk poses first, then all remaining frames (no duplicate risk render). Encode exact 2136 frames @60fps. Each lane uploads MP4, .blend, receipt, and risk PNGs. Lane 0 also generates native header/footer. Assembly consumes all four lane artifacts, desaturates the lower lane after fall, stacks and verifies exact full dimensions and frame count. Preserve all successful lane artifacts; repair only affected lane if a problem occurs. Use pinned EP01 runtime and pinned actions.

## Acceptance (three checks once actual render exists)
1. Direct visual comparison at same timestamps: bridge/art/color/shading, characters, guard, camera, effects, composition, labels, ending, collisions and silhouettes.
2. Continuous motion review: pacing, stride/fall/climb/pouch/birds/barrier interactions, grounded contact and collapse continuity. Fix visible differences; do not over-optimize subpixel metrics.
3. Full composition/audio verification: full decode, duration, 2136 ordered frames, no lane seam or missing segment, audio mux and sync. Deliver final only after real review; retain source and private AAC. A queued or successful job is not final artistic acceptance.
