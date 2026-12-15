# EP01 / EP02 — native R01 review and R02 correction record

Reviewed 2026-12-15 by the episode author, independently from the root review. This is a bounded production QA record, not final acceptance.

## Evidence inspected

- All 16 full-size PNGs in `analysis/r01_stills/ep01` and `analysis/r01_stills/ep02`, using `view_image`.
- Both native motion excerpts in `analysis/r01_motion`: EP01 frames 624–698 inclusive (20.8–23.3 seconds, end exclusive); EP02 frames 600–680 inclusive (20.0–22.7 seconds, end exclusive).
- Video Tool metadata registered once for each clip, followed by complete 4 fps frame sequences. EP01's final 0.2 seconds were additionally inspected at 15 fps to check the landing after the shot cut. All returned pages were complete (`next_cursor=null`).
- Native receipts identify Blender 4.0.2, Cycles, 16 samples, 1080×1920 and 30 fps; source commit `0be23ae63a7dfee6408859268c1919b17c92786f`, run `49579251145`.
- Motion clips are silent. Audio was neither available nor assessed. Frame sampling can establish the visible sequence and gross contact behavior; it cannot certify final playback smoothness or full-story pacing.

The R01 evidence precedes the bounded corrections below. It cannot prove that those corrections work in a rendered image. Focused R02 proof remains necessary.

## EP01 still observations

| Native image / time | Observed pass at this instant | Defect or limitation | Decision and correction |
|---|---|---|---|
| `ep01/000030.png`, 1.0 s | Canal, water, layered bridge, traveler and crouched repairer are readable. White/cyan and gray/gold remain distinct; title is legible. | The repair tool's bolt appears weakly supported above the deck. Most upper area is empty sky. Movement and urgency cannot be passed from this frame. | Story establishment is visible. Add a structural shoe/gusset under the repair bolt. No additional establishing-camera change. |
| `ep01/000190.png`, 6.333 s | Repairer's crouched silhouette, wrench and hand are visible. Passing traveler is intentionally secondary and partly cropped. | Tool engagement appears detached from the bridge structure; the close action is low beneath a large empty upper area. | Major repair-readability issue. Add gusset and raise this close camera by 180 screen pixels. |
| `ep01/000370.png`, 12.333 s | Traveler hangs beside the broken opening; left hand meets the bent rail, feet are above water, fragments/ripple support the failure. Cropped repairer is secondary. | The preceding fall, break timing and catch transition are not covered. | Static danger and rail contact read. No source change required from this image. |
| `ep01/000520.png`, 17.333 s | Repairer braces with both feet; anchor and open gap are readable. | Loaded rope/right grip overlaps the traveler's head silhouette and reads ambiguously. Exact endpoint math does not rescue the rendered contact. | Blocker. Move the loaded right grip left/above the head, choose a clear arm pole and release the rope before the hand returns to rest. |
| `ep01/000760.png`, 25.333 s | Both characters return toward the spare material. Feet appear supported in this instant and identities remain clear. | A still does not establish the acknowledgment or natural walking. | No new static blocker. Full movement and reaction remain uncovered. |
| `ep01/000800.png`, 26.667 s | Two crouched figures surround one continuous board. | Lift action is too small/low; gripping hands are substantially hidden in the board region. This single frame does not prove lifting/carrying. | Major framing issue. Tighten the carry camera from scale 1.52 to 1.90 and place the action higher; preserve all grip targets. |
| `ep01/001000.png`, 33.333 s | Replacement plank spans the opening and both figures are at the repair. | Traveler's fastening hand and latch are buried among feet/legs. Securing the bridge cannot be understood. | Blocker. Move latch pivot to x=125, move traveler crouch to hip (55,80), raise the lowering poses and place the fastening hand in front of the legs; raise camera. |
| `ep01/001170.png`, 39.0 s | Both characters cross the repaired area in warming light; final sentence is legible and distinct from faces. | Right chimney appears disconnected above its building. Action remains low. Whole ending pace is not covered. | Lower chimney bases to meet cornices without changing tops; raise end camera 120 pixels. Static narrative payoff already reads. |

## EP02 still observations

| Native image / time | Observed pass at this instant | Defect or limitation | Decision and correction |
|---|---|---|---|
| `ep02/000030.png`, 1.0 s | One boat, two seated rowers, title and waterfront are coherent. The partly cropped wooden gate at right is sufficiently identifiable as a closed barrier. | This instant does not demonstrate competing tempos; seated action is low in frame. | Establishing view retained. Later active shots will be raised and widened for required oar travel. |
| `ep02/000190.png`, 6.333 s | Both grip poses and the different oar states are readable. | White/cyan working blade is cropped at the left edge. Chimneys float above sloping roofs. | Blocker for action framing. Reduce active-shot scale to 1.42 with camera centered at boat+20; extend chimney bases into roofs. |
| `ep02/000370.png`, 12.333 s | Seated stopping pose and raised near blade read. | Far parked blade is partly hidden/left of frame; it is not the required active blade at this instant. Stopping continuity is untested. | No additional instant-specific blocker. Apply raised framing consistently. |
| `ep02/000520.png`, 17.333 s | Both hands are near the gunwale immediately after the responding tap. Identities and seated support are readable. | A stray `LOCK 03` floats in empty sky although the gate is offscreen. A still alone cannot distinguish a tap from a resting hand. | Major native atlas text leak. Root fixes global font/tile culling; episode also guards its world label within a safe screen box. |
| `ep02/000760.png`, 25.333 s | Matching rower poses, changed shoreline and raised gate edge are visible. | Gold working/recovery blade is cropped at right. Floating chimney is conspicuous. | Blocker. Use full-blade active camera and connected chimneys. |
| `ep02/000800.png`, 26.667 s | Raised gate, green lamp and ample head clearance are visible. Boat approaches a readable opening. | Duplicate `LOCK 03` appears upper-left as well as on the gate; passage motion is not covered. | Global label leak correction; gate-shot camera moves from boat+70 to boat+58 for conservative far-blade containment. |
| `ep02/001000.png`, 33.333 s | Gate is now behind the boat and matched seated poses continue into warmer light. | A stray gate label remains over background; far oar is mostly occluded by hull. Full last stroke/release is untested. | Shared label fix and active camera adjustment. Near/far occlusion is coherent at this instant. |
| `ep02/001170.png`, 39.0 s | Coasting pose, warm light and final caption are readable. | Salute has already ended; this frame cannot establish the physical relationship payoff. Chimney gaps persist. | Chimney fix and raised end framing. Salute must be checked in final video around 37.0–37.8 s. |

## Focused native motion observations

### EP01, original 20.8–23.3 seconds

At the beginning of the excerpt, the repairer remains planted on the left deck while torso/arms respond to the load. The traveler is still below the deck lip; the sequence then folds and raises both legs. By roughly 22.3–22.8 s the feet are above the lip before moving inward. After the 23.0 s camera cut, the feet descend to the deck; the additional samples at 23.10, 23.167 and 23.233 s show the landing approaching/completing without crossing the side face of the deck. Direction and identity survive the cut.

The old rope/head overlap is visible throughout much of the excerpt and is a recorded blocker, not a pass. The final part of the ascent is stylized and has a short hanging hold around 20.8–21.6 s before the leg movement. This excerpt shows body articulation rather than a rigid whole-character slide, but it does not establish the pace of the preceding complete rescue. No new blocking defect beyond the already corrected grip was established in this limited sample.

### EP02, original 20.0–22.7 seconds

The two figures share the same catch/drive/recovery sequence over approximately two cycles. Both hands follow their handles; torso lean changes with the drive, and the shore drifts left as forward travel begins. The near blade is visible below the gunwale during power; the far cyan blade emerges below/alongside the hull while much of its shaft is naturally occluded by the near hull wall. Both blades lift/reset together. The boat and seated figures remain coherent through the 20.3 s cut.

The old blade crop is visible at sweep extremes. The floating `LOCK 03` intermittently appears over the sky, confirming the atlas leak in moving evidence as well as stills. Both are addressed by the R02 camera/label changes. The projected shaft length changes noticeably through the sweep, but the stable pivots, paired body movement and entry/recovery sequence make it readable as a stylized depth projection in these samples. This is not a physical-rig certification. No additional blocking motion defect was established here.

The asynchronous motion, actual listening/tapping sequence, full gate transit, final release and salute are outside this motion evidence. Sound timing is not covered.

## Authorized bounded edits frozen for R02

### EP01

- Retarget traveler right hand on a head-relative outside arc during 12.0–23.3 s; loaded interval uses radius 85 at 135 degrees. Loaded arm uses the alternate IK pole on the motivated 16.5 s and 23.0 s cuts.
- Attached rope lasts 15.7–22.7 s. Release falls toward the deck during 22.7–23.5 s instead of remaining attached while the hand returns to rest.
- Add the repair shoe/gusset, reconnect chimneys, and preserve existing environmental narrative.
- Raise/adjust cameras in 4.4–8.4 s, 26.4–32.5 s, 32.5–36.4 s and 36.4–40.0 s.
- Move latch pivot to (125,5); make its hand contact visible ahead of the legs; raise the final board-lowering hip poses. Preserve board position, latch turn 33.1–33.8 s and first crossing time 35.4 s.
- Adapt the stand transition and subsequent walking start to the new fastening pose. All nine shot durations remain unchanged.

### EP02

- Widen active stroke views to scale 1.42, centered at boat+20; raise the action in the portrait frame.
- Pull back from the listening view during 18.8–19.25 s, before the common catch. Shift the gate camera to boat+58 at scale 1.31.
- Raise listening, gate, final-stroke and ending views; leave the establishing camera unchanged.
- Add screen visibility guard to `LOCK 03`; root owns the shared native font bounding-box/tile correction.
- Reconnect chimney bases to their roofs.
- Do not change oar phase, hand targets, boat trajectory, event times or any shot duration.

## Post-edit analytic verification

The frozen source was swept at all 1,200 frame times per episode. Results are saved in `analysis/EP01_EP02_R02_ANALYTIC.json`.

| Check | EP01 | EP02 |
|---|---:|---:|
| Unreachable joint targets | 0 | 0 |
| Principal framing failures in stated safe region | 0 | 0 |
| Maximum rigid limb-length discrepancy | 5.69e-14 world units | 3.56e-13 world units |
| Maximum tested prop contact discrepancy | 2.85e-14 world units | 1.14e-13 world units |
| Loaded rope clearance beyond head and rope outlines | At least 43.43 world units | Not applicable |
| Working blade screen envelope failures, conservative 45-unit radius and 15 px edge guard | Not applicable | 0 |

These checks establish reachable, consistent targets and conservative framing; they do not prove depth visibility, expressive acting, final smoothness or sound. No local frames were rendered.

## Next native evidence and remaining coverage

Requested R02 stills: EP01 frames 190, 520, 670, 800, 1000, 1170; EP02 frames 190, 520, 760, 800, 1170. These target the concrete failures above. Native R02 must show the rope outside the head, a readable fastening action, full required working blades, attached chimneys, usable close/carry framing and absence of atlas label leakage.

Final full-length review is still required for every episode's complete causal sequence and pace, plus the original sound mix. Specific uncovered moments include EP01 failure/throw, acknowledgment and continuous board carry/lower; EP02 asynchronous rowing, answering taps, gate crossing, final blade lift and salute. No whole shot or final episode is declared passed from a single still or a short silent clip.
