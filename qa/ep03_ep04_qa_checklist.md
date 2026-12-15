# EP03 / EP04 native review checklist

> **Historical planning checklist — superseded for current delivery status.** The R01/R02 status notes and checklist rows below are retained as originally recorded; their pending items are not the current delivery summary and have not been relabeled PASS. Actual later observations are in [EP03_EP04_R03_REVIEW.md](EP03_EP04_R03_REVIEW.md); current scope and limits are in [STICKMAN_5_FILMS_DELIVERY_REPORT.md](../STICKMAN_5_FILMS_DELIVERY_REPORT.md). Subjective audio listening and uninterrupted full-speed audiovisual review are unverified, and overall quality at or above the references is not certified; see [REFERENCE_QUALITY_COMPARISON_FINAL.md](REFERENCE_QUALITY_COMPARISON_FINAL.md).

Status: R01 native still review and the two targeted R01 motion windows are complete. Bounded fixes are in source; focused native R02 rechecks and full integrated audio/story QA remain pending. Do not turn a successful workflow or zero reach errors into a visual quality pass.

## Verified before native rendering

- EP03: all 1,200 authored potter/visitor pose samples are reachable with zero endpoint clamping. The closest right-leg outer edge is x = -12.68; the wheel pedestal starts at x = -9, so the leg no longer enters the pedestal. Close-shot floor framing was moved to approximately screen y1500.
- EP04: all 1,200 authored courier/traveler/recipient pose samples are reachable with zero endpoint clamping. Changed scooter-offer and blind-cord poses also passed.
- 400 `frame(t)` geometry evaluations per episode: finite coordinates, z below 15, no invalid polygons. Maximum observed shape counts: EP03 478, EP04 880 before shared background/glow revisions.
- Intended hand/contact numerical errors are at floating-point noise. This proves endpoint agreement, not the appearance of contact, limb overlap, object continuity or timing.
- EP03 visitor intentionally enters from offscreen at 28–29.3 s. EP04 traveler is outside the camera during portions of the initial chase and early delivery shot; those are declared entrances, not missing-frame errors.
- No local production raster rendering was performed.

## Scheduled high-risk motion proof

| Episode | Native frames at 30 FPS | Time | What the moving proof must resolve |
| --- | --- | --- | --- |
| EP03 | 216–299 inclusive | 7.2–10.0 s | Tall form contact, release, collapse, fragment trajectories, recoiling pose, foot/stool/pedestal separation. |
| EP04 | 675–758 inclusive | 22.5–25.3 s | Handlebars fixed to both hands, one deck foot fixed to the deck, other foot planted during push and lifted during recovery, wheel rotation and companion pacing. |

Additional focused windows only if stills or the first proof expose a concrete unresolved issue: EP03 30.8–33.8 s for flower insertion; EP04 9.4–12.4 s for pickup and bag return; EP04 17.4–20.2 s for articulated unfolding.

## EP03 — NOT WASTED

| Shot | Time | Visual / story check | Motion / contact check | Audio check |
| --- | --- | --- | --- | --- |
| 1 | 0–4 | Workshop reads as a specific pottery room: shelves, kiln, stool, wheel, hanging tools and framed rainy window. Clay and working hands dominate. | Feet remain planted while the upper body shapes the clay. Clay shape changes coherently. Wheel marks convey rotation without pulling the object sideways. | Low wheel texture; no dramatic impact before the failure. |
| 2 | 4–8.2 | Taller ambition is visibly different from the opening form. Hands and rim remain readable at the closer scale. | Faster shaping looks intentionally hurried; wrist targets follow the clay surface. Forward lean supplies reach while the knee stays behind the pedestal. | Growing urgency/wheel activity supports the visual acceleration. |
| 3 | 8.2–10 | Collapse is a clear consequential failure, with fragments and a readable recoil. Dust does not conceal the entire action. | Hands release before the form falls through them. Fragments travel to the wheel rather than teleporting. Foot and stool contact remain credible. | Crack at 8.21 s, ceramic contact near 8.58 s, short decay. |
| 4 | 10–14 | The frustrated hold has time to register. Attention then turns toward one useful fragment. | Head/torso and the reaching wrist express a change of intention. Fragment contact at approximately 13.8 s is visible. | A quiet window leaves the reaction readable. |
| 5 | 14–18 | The chosen fragment is visibly reused in a broader form. | Fragment stays attached to the hand through its lift/arc, joins by 17.5 s, and never returns to its old location. The other hand stabilizes the base. | Small ceramic accent at 17.5 s. |
| 6 | 18–24 | The new bowl has a broader stable silhouette. Gold seams remain on its surface, not floating beyond its contour. | Hand pressure and changing form stay synchronized. No leg/pedestal penetration; no hand overextension. Gold appears progressively. | Patient wheel rhythm; restrained seam chime. |
| 7 | 24–28 | The finished shape gets a calm reveal in motivated kiln/lamp light. | Wheel visibly settles; hands withdraw without jerking. Pose relaxes rather than switching to an unrelated idle. | Music leaves space for the reveal. |
| 8 | 28–34 | Small visitor clearly enters with a flower. The flower's purpose is visible before the end title. | Feet walk and settle; flower follows the holding hand, enters the bowl, and remains after release. Foreground rim correctly occludes the inserted stem. | Small approach footsteps; ceramic contact near 32.8 s. |
| 9 | 34–40 | A usable object and a relationship complete the meaning. Text follows the payoff. | Potter's shoulders/arms settle; visitor looks toward the bowl. No frozen full-scene hold: small purposeful body and flower movement remains. | Warm resolution without covering the quiet shared moment. |

## EP04 — THE WAY BACK

| Shot | Time | Visual / story check | Motion / contact check | Audio check |
| --- | --- | --- | --- | --- |
| 1 | 0–4 | Tram direction, courier urgency and living delivery are legible. Fixed stop/bench/scooter details establish the place. | Courier accelerates; carried plant stays attached to the bag. Tram motion and parallax agree on travel direction. | Tram/bell and growing foot rhythm. |
| 2 | 4–7 | Spill occurs behind the courier, making the choice to turn back clear. | Groceries fall, bounce and roll to consistent floor positions. Courier brakes through weight shift and planted feet, then faces back. | Spill at 4.18 s; brake at 5.34 s; tram sound moves away. |
| 3 | 7–11.1 | The return and helping action are visible, not implied by a cut to completed work. | Returning steps become a kneel; wrist reaches the apple at ground level, then lifts it on an arc to the open bag. Hands do not pass through knees or bag. | Return steps, cloth movement, quiet deposit. |
| 4 | 11.1–14.5 | Notebook and coin provide separate helping actions. The traveler contributes. | Notebook stays in the courier's hand until deposit; coin stays in the traveler's hand until deposit. Neither reappears on the ground. Bag handles remain near the stabilizing hands. | Small cloth/tap/coin sounds are synchronized and restrained. |
| 5 | 14.5–18 | The lost tram and disappointed bench sit have a readable pause. Scooter was visible before being offered. | Butt/seat and foot/floor contact remain credible. Body turns attention to the traveler rather than endlessly gesturing. | Quiet at 15.2–17.7 s. |
| 6 | 18–22.3 | Scooter unfolds from a previously visible object. Offer is deliberate and comprehensible. | Stem rotates around its real hinge; both hands follow their visible targets. Traveler takes actual steps while moving the scooter. Courier rises, accepts and boards without foot sliding. | Metal movement, latch near 19.7 s, gentle acceptance movement. |
| 7 | 22.3–29.5 | Both people continue together on an empty sidewalk. Scooter speed is modest and the companion stays narratively present. | Push foot remains fixed in world space during stance, then swings clear; deck foot remains attached to the deck; both wrists remain on the bars. No growing knee/hip stretch. | Rolling texture, soft pushes/steps, gentle stop. |
| 8 | 29.5–35 | Plant moves from courier to recipient and is placed beside the visible empty pot. Recipient's lower body belongs behind the counter. | Shared handoff has a definite transfer point. Pot stays at the delivered location. Blind cord follows the recipient's wrist; blind begins opening only after grasp at 34.65 s. | Pot contact near 33.95 s and blind pull at 34.65 s. |
| 9 | 35–40 | Warm window and reciprocal handshake show the changed relationship before the title. | Hands coincide during the handshake, make a small shared movement, then separate. Both characters settle toward the window; no limb pop or through-body motion. | A quiet gratitude beat and warm resolution. |

## Reference-intent comparison

- Both stories retain the references' simple readable silhouettes, purposeful environment detail, varied camera distance, physical consequence and visible aftermath.
- EP03 changes setting, mechanism and emotional action: craft failure becomes reuse and then usefulness to another person. It does not reuse a race or obstacle course plot.
- EP04 gives the choice a real short-term cost, foreshadows the scooter before the offer, and closes with a delivered living object and a reciprocal human gesture.
- Potential remaining risks are actual motion timing and visual hierarchy. Native stills alone cannot establish that the pottery collapse, patient work, scooter push and final handoffs feel convincing at playback speed.

## Review recording

For each native revision record only the actual issue, affected frame/time interval, severity, correction and recheck result. Re-render changed intervals only when possible. Current visual QA: **R01 reviewed; R02 fixes pending**. Current motion QA: **two targeted R01 windows reviewed**. Current integrated audio/story QA: **pending**.

### R01 native still review

All eight full-resolution PNGs for each episode were visually inspected: F0030, F0190, F0370, F0520, F0660, F0800, F1000 and F1170. Files: `analysis/r01_stills/ep03/` and `analysis/r01_stills/ep04/`.

| Confirmed issue | Native evidence | Bounded correction | Affected range | Status |
| --- | --- | --- | --- | --- |
| EP03 clay/bowl appeared above its wheel support | Clear gap in F0520, F0660, F0800, F1000 and F1170 | Raised wheel plates, spokes, tools and pedestal by 10 world units so support centre equals the unchanged clay base y133. Added a narrow contact shadow; settled loose fragments onto the same support plane. | Entire wheel; fragments 8.25–18 s | Source fixed; native R02 pending. |
| EP03 inserted flower stem continued down the front of the bowl | F1000 and F1170 | Clipped the submerged stem below the mouth during lowering and after placement. Added a lift–carry–lower path: lift31.0–31.5, carry31.5–32.35 with cut-end exactly at mouth height, lower32.35–32.8. Flower height and final hand position are unchanged. | 31.0–40 s | Source fixed; native R02 pending. |
| EP03 room wall and hanging cable ended within wide views | F0030 and F1170 show a dark strip above the wall; cable starts in midair | Extended wall panels and cable above the visible viewport. | Most visible 0–4 s and final wide shot | Source fixed; native R02 pending. |
| EP04 shop foreground mask clipped courier's leg/resting hand | F1000 and F1170 | Moved delivery/aftermath courier root and feet 40 world units left, with a smooth approach from 29.7 s. Fixed handoff/window targets remain unchanged; rest hands and bag take-out start move with the body. | 29.7–40 s | Source fixed; native R02 pending. |
| EP04 scooter shadow floated at elevated foot height | F0800 | Explicit ground plane y0 for the scooter rider shadow, independent of elevated feet. | 22.3–29.7 s | Source fixed; native R02 pending. |
| Offscreen labels leaked into adjacent atlas tiles | EP04 F0190/F0660/F1000 have extra floating TRAM labels | Reported to root for shared font/tile clipping. No duplicate episode workaround. | Shared renderer issue | Root owns correction. |

Post-fix analytic evidence: zero reach errors across 1,200 revised EP03 potter samples and 1,200 revised EP04 courier samples. EP03 maximum right-leg outer edge remains x=-12.68, with pedestal edge x=-9. EP04 maximum delivery leg and toe outer edge is x=1093.67, with foreground wall edge x=1095. Changed contact points and frame construction pass focused checks. The flower path has zero endpoint clamping and exact wrist attachment through90native-frame samples; its cut-end remains at or above the rim before lowering.

EP04 F0370 has dense bodies and props, but the two heads, active notebook and open bag remain distinguishable. No unsupported whole-shot layout change was made. F0660's close offer pose has not yet been covered by a moving proof. The subsequent scooter motion was inspected as recorded below.

### R01 targeted native motion review

Both raw clips are1080×1920,30fps,2.8s with no audio. They were inspected through Video Tool at10fps across the complete clip window, four cursor pages per clip. This is temporal frame inspection, not an integrated audio or final-speed playback pass.

- EP03 source`sediment://file_00000000de3082118844ab4d20a8e1c2`, local`analysis/r01_motion/ep03/chunk.mp4`, original time7.2–10.0s. At7.2–8.2 the working hands trace the tall vessel surface. First visible chips appear by8.3; wrists release and the torso withdraws as the form compresses through9.1. Feet/stool remain stable. A clear recoil hold begins by9.3. Existing base/fragment support-plane issues match the already fixed R01 still findings; no additional source edit was needed for this window.
- EP04 source`sediment://file_000000006fa882a78f113dda3b23ff41`, local`analysis/r01_motion/ep04/chunk.mp4`, original time22.5–25.3s. The deck foot stays on the deck, both hands stay on the handlebar, the pushing foot remains in a ground stance then recovers, and the companion changes into walking while the tracking camera preserves direction. At24.0–24.1 and25.0–25.1 the recovery knee visibly crossed the scooter stem. The existing elevated-shadow and floating text problems also appear and are already addressed by the R02 fixes/shared font clipping.

The EP04 knee issue received one bounded motion correction: acceptance now rises tohip y159; push retains that supported height, and recovery rises over the deck leg before settling for the next push. The fixed ankle paths, grip paths, scooter displacement and story times are unchanged. Braking settles tohip y160. Affected interval21.2–29.7s. A300fps analytical sweep of2,550samples found zero reach clamps. The knee outer edge previously reached13.79world units beyond the stem centre; after correction it stays at or behind−6.49, leaving2.49world units to the stem's left border at−4. Grip contact is exact after22.3s; the declared final acceptance transition differs by at most0.076world units before22.3s. This geometric result awaits native R02 F0800 recheck.

Recommended R02 witness frames: EP03 F0030/F0520/F0957/F1000/F1170; EP04 F0190/F0800/F1000/F1170. EP04 F0723 is an optional additional witness for the former recovery-knee crossing. Sources are frozen following this bounded correction; no other polish edits are proposed.
