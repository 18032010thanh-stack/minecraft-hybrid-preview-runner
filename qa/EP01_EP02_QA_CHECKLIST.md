# EP01 / EP02 — native proof QA checklist

> **Historical planning checklist — superseded for current delivery status.** The R01/R02 status notes and checklist rows below are retained as originally recorded; their `PENDING` entries are not the current delivery summary and have not been relabeled PASS. Actual later observations are in [EP01_EP02_R03_REVIEW.md](EP01_EP02_R03_REVIEW.md); current scope and limits are in [STICKMAN_5_FILMS_DELIVERY_REPORT.md](../STICKMAN_5_FILMS_DELIVERY_REPORT.md). Subjective audio listening and uninterrupted full-speed audiovisual review are unverified, and overall quality at or above the references is not certified; see [REFERENCE_QUALITY_COMPARISON_FINAL.md](REFERENCE_QUALITY_COMPARISON_FINAL.md).

Prepared 2026-12-15. Scope: the two original 40-second episodes authored in production/stickman/ep01.py and ep02.py.

**Native review status: R01 reviewed; bounded corrections frozen for R02.** See `analysis/EP01_EP02_R01_REVIEW.md` for all 16 still observations, the two short silent motion windows, concrete failures and exact corrections. The checklist items below remain pending for complete-shot/final acceptance where coverage is partial. Analytic pose/contact sweeps establish consistency only; they do not establish rendered visibility, convincing movement, story clarity, or sound quality.

Episode sources are frozen for focused cloud-rendered R02 evidence. No local production/proof rendering is permitted.

## How to record a decision

For every reviewed item, record the native artifact name, source commit, time/frame, result (PASS / FAIL / NOT COVERED), and an exact observation. A still can establish silhouette, framing or contact at its own moment; it cannot establish a smooth transition, a convincing impact or pacing. A successful render job alone is not a quality pass.

Use these severities:

- **Blocker:** unreadable causal story beat; wrong/absent ending; a principal actor or required prop cropped at the decisive moment; detached grip; a body/object visibly passing through a solid surface; broken frames, missing scene elements, wrong output format, or unusable audio.
- **Major:** action is technically present but does not read at normal playback; repeated visible sliding; distracting jumps or timing; oversized empty sky that diminishes the action; excessive banding/noise; an important environmental consequence is hidden.
- **Minor:** local decorative overlap, a small background tangent or a nonessential flourish that does not impair the action.

Do not mark a whole shot PASS when only one sampled moment was supplied. Use NOT COVERED for absent coverage, particularly sound and transitions.

## Shared native acceptance checks

| Area | Observable pass | Observable fail / review focus | Status |
|---|---|---|---|
| Character silhouette | Both round heads, torsos, limbs and identities remain readable against the actual rendered background. White/cyan and gray/gold remain distinct. | Black outlines merge into rails, boat gunwale or architectural edges; elbows make an unreadable knot; accessories jump sides. | PENDING |
| Framing | Important action uses the portrait frame purposefully. Required hands, feet, rope, board, oar blades or gate clearance are visible at the moment that explains the action. | Actor bounds pass numerically but a contact is hidden by depth order, a prop goes outside the frame, or large empty sky makes seated/crouched action too small. | PENDING |
| Native edge quality | At final display size, body edges and small contact props remain stable and clean during movement. | Sparkling/noisy outlines, jagged hand circles, flickering thin rope or vanishing oar shafts. R00 EP05 had only four samples; next native proof uses 16. | PENDING |
| Light and depth | Glow is transparent/soft, light supports the focal action, and buildings/water/foreground separate coherently. | Opaque circles, hard concentric bands, background discs masking scenery, or glow bleaching the actor/prop. Shared true-alpha glow change requires fresh evidence. | PENDING |
| Shot changes | A cut changes viewpoint for a reason while preserving actor identity, direction and the current object state. | Instant unexplained position/prop change, camera reverses spatial meaning, or a cut hides the key causal event. | PENDING |
| Foot and seat support | Planted feet stay put during force; seated hips remain on seats; moving feet have readable swing and support. | Skating during pull, bouncing above seat, feet entering bridge/boat walls, or unsupported apparent hovering. | PENDING |
| Accents and labels | Intro title and final caption remain inside the frame, unobscured and legible. The final caption follows the physical payoff. | Caption carries an ending not shown by the action; title or lock signage is clipped or disproportionately large. | PENDING |
| Sound | Original mix supports the actions; key impact/entry/tap sounds coincide within roughly 1–2 frames when their visual event is sharp. Quiet holds remain audible and intentional. | Floating unrelated impacts, missed paired beats, clipping, excessive score level, abrupt audio cut, or a sound falsely suggesting a completed action. | PENDING |
| Delivery | Final native MP4 is 1080×1920, 30 fps, 40 seconds as authored; audio and video finish cleanly. Editable source and build provenance agree with the reviewed version. | Wrong framing/length/fps, missing audio, review from an older commit, or a different final than the accepted proof. | PENDING |

# EP01 — CARRY EACH OTHER

## Shot-by-shot story and motion checks

| Shot / interval | Required visible action and recommended evidence | Observable pass | Observable fail | Status |
|---|---|---|---|---|
| 1 — 0.0–4.4 s (frames 0–131) | Establish canal, damaged bridge, impatient traveler and quiet repairer. Inspect about 1.0 and 3.0 s, plus movement if available. | Traveler advances with urgency while repairer remains occupied at the railing shoe. Architecture, water and bridge depth identify a canal crossing. The two behaviors contrast without explanatory labels. | Both figures appear stationary, their directions are ambiguous, repairer is not visibly doing anything, or the bridge reads as an unexplained flat line. | PENDING |
| 2 — 4.4–8.4 s (132–251) | Repair close-up; inspect wrench/bolt around 4.8, 5.5, 6.4 s. Traveler can intentionally pass out of this close shot. | Hand, wrench and fixed bolt read as one repair action, with a small deliberate wrist movement and firm crouched support. The passing traveler reinforces the two tempos. | Tool floats, misses the bolt, vanishes behind stored plank/rail, or both hands appear fused. Cropping the nonprincipal passing traveler alone is not a failure. | PENDING |
| 3 — 8.4–12.4 s (252–371) | Wobble before break; crack about 10.75 s, break 11.2 s, water/debris about 11.8 s, rail catch by 12.0 s. | Reduced pace and raised arms precede the fall. The board visibly changes from support to fragments. Traveler drops under gravity and catches the damaged rail; the held hand and hanging body can be followed. | Cut jumps directly to a hanging pose without the failure reading, fragments move upward without cause, a limb passes through intact deck, or the caught hand is detached from the rail. Repairer can intentionally be cropped in this shot. | PENDING |
| 4 — 12.4–16.5 s (372–494) | Hanging/reach; repairer chooses rescue. Wrench starts falling 13.7 s and lands about 14.25 s; rope throw 14.7–15.7 s. | A brief reaction gives the danger time to register. Tool follows a visible fall and remains on the deck. Rope can be traced from fixed anchor through repairer's hands to the approaching/free traveler hand; attachment is clear by 15.7 s. | Rope appears already attached with no readable transfer, tool teleports distractingly, anchor is hidden, both traveler hands look unsupported before the catch, or water/rail obscures the rescue. | PENDING |
| 5 — 16.5–23.0 s (495–689) | Repeated planted pulls and assisted ascent. Priority motion proof is 20.8–23.3 s (624–698) across the next shot boundary. | Repairer plants both feet and leans back under load. Traveler advances in response, supports against the edge, raises feet above the lip before moving onto the deck and transfers weight upward. Rope remains held and plausibly taut. | Repairer skates, both actors translate like rigid icons, rope endpoint separates, ascent looks like levitation, or a foot/knee clips through the bridge side. | PENDING |
| 6 — 23.0–26.4 s (690–791) | Safe rise completes by 23.3 s; acknowledgment through about 24.8 s; both turn toward spare board. | The danger clearly ends before the acknowledgment. There is a readable pause and shared gesture, followed by a common decision to retrieve the material. Both return in a coherent direction. | Relief is skipped, gesture reads as another attack/pull, recovered traveler is still visibly unsupported, or the spare board appears without its prior storage context. | PENDING |
| 7 — 26.4–32.5 s (792–974) | Lift 26.4–27.3 s, carry 27.3–30.6 s, lower 30.6–32.5 s. Inspect 26.4, 27.0, 29.5, 31.5 and 32.5 s. | Both crouch/lift together; all gripping hands remain on the same board while walking. Board remains rigid and visibly spans the damaged opening at placement. Lowering has anticipation and a controlled finish. | Board appears to change length, hands drift through it, material intersects torsos distractingly, a walker steps into the still-open gap, or the board suddenly snaps into the final location. | PENDING |
| 8 — 32.5–36.4 s (975–1091) | Latch turns 33.1–33.8 s, then traveler rises and the pair begin crossing after 35.4 s. | Traveler actively secures the repair. Hand follows the latch end while it rotates, latch finishes flat/closed, and first crossing steps meet a continuous support surface. Repairer now observes the traveler's contribution. | Latch is too small or hidden to understand, hand leaves it before closure, board floats above/below feet, or both walk before the bridge visibly becomes usable. | PENDING |
| 9 — 36.4–40.0 s (1092–1199) | Shared crossing and warming light. Caption begins after 37.15 s. | Both continue across the repaired path at compatible pace. Warmth follows the visible cooperative result; caption reinforces a conclusion already shown. Last movement and music end comfortably. | One figure leaves the other, the plank remains broken, final line replaces the payoff, caption blocks faces, or the ending feels abruptly truncated. | PENDING |

## EP01 contact and continuity probes

| Probe | Exact thing to inspect | Analytic evidence already available | What still requires native evidence |
|---|---|---|---|
| Repair contact | Wrist/tool/bolt around 4.8–6.4 s | Reachable limb targets. | Tool actually appears to engage the visible bolt, not another overlapping prop. |
| Rail catch | Traveler hand near world (45,80), 12.0–15.7 s | Reachable hand target. | Target coincides convincingly with rendered broken rail; contact does not look like hovering. |
| Rescue rope | Anchor, both repairer grips and traveler right wrist from 15.7 s onward | Endpoint error approximately zero. | Rope depth, thickness, sag and hand overlap read as continuous load-bearing contact. |
| Lip crossing | 21.6–23.3 s; feet lift before crossing world x=35 | Direct trajectory check confirms ankle targets are at/above support height before crossing the lip. | Knee, outline thickness and deck edge do not create visible clipping despite correct ankle targets. |
| Shared board | 26.4–32.5 s | Both actors' grip heights match the moving board. | Fingers wrap/read on the board, depth order remains stable, and both visibly share its weight. |
| Latch | 33.1–33.8 s | Hand target follows the rotating end; error approximately zero. | Latch is readable at portrait display size and is visibly closed before crossing. |
| Persistent objects | Dropped wrench, broken fragments, anchor coil, spare rack, installed board | State changes are authored deterministically. | Props do not disappear distractingly between camera cuts or appear in contradictory locations. |

### EP01 known review risks

- The selected story described rising water; current source holds the water plane at world y=-315 and communicates danger through rain, hanging height and surface activity. Native review must not claim that water visibly rises. If an actual rising-water beat remains required, this is an unresolved story-detail issue for a later revision.
- Spare-plank rack, low repair hand and rear railing overlap in the same projected region. Native depth/readability needs inspection.
- The final patch is authored flush with the walking surface; inspect the junctions and foot outlines for an apparent gap or overlap.
- The 23.0 s shot cut occurs during the final 0.3 s of recovery. The 20.8–23.3 s clip intentionally tests whether this cut preserves the action.
- Rescue is several seconds long. It must show renewed effort and progress, not merely a slow vertical translation.

# EP02 — FIND THE RHYTHM

## Shot-by-shot story and motion checks

| Shot / interval | Required visible action and recommended evidence | Observable pass | Observable fail | Status |
|---|---|---|---|---|
| 1 — 0.0–4.5 s (0–134) | Boat, two competing rowers and nearby closed lock; inspect about 1.0 and 3.0 s. | One shared vessel and two independent tempos are immediately clear. The closed gate is identifiable before it opens. Waterfront/buoy gives a fixed reference for poor progress. | Vessel appears as two boats, both strokes already look coordinated, or gate cropping makes the later opening unmotivated. The lock is near the right edge in the authored establishing view. | PENDING |
| 2 — 4.5–8.6 s (135–257) | Strong opposing strokes, hull rocking and water reaction. Asynchronous motion risk window: 5.0–7.7 s (150–230). | Different stroke timing is obvious. Hands remain on handles, oars pivot through locks, bodies lean independently, and the hull rolls without useful sustained travel. | Oars clip through bodies, near/far order reverses, handles slide through palms, boat rocks without relating to effort, or both cycles look accidentally identical. | PENDING |
| 3 — 8.6–12.5 s (258–374) | Continued wasted effort, then stopping begins at 11.0 s. | Water disturbance and shoulders/lean show frustration; fixed shore detail makes the lack of progress visible. Stop is a deceleration, not a pose replacement. | Action feels like productive steady rowing, water spray hides the blades, torso/arms snap to rest at 11 s, or the viewer cannot see why they stop. | PENDING |
| 4 — 12.5–17.0 s (375–509) | Calm settling; first rower taps 14.6 and 15.95 s while partner listens. | Blade is out/parked, one hand keeps control of the oar and the other visibly taps the gunwale with preparation, contact and rebound. Partner attends to that gesture. A quiet pause contrasts with prior force. | Tapping hand hits open air, disappears behind hull, both hands abandon the oar, partner continues rowing, or taps are too small/fast to perceive. | PENDING |
| 5 — 17.0–20.3 s (510–608) | Partner answers taps at 17.3 and 18.65 s; both prepare 19.25–20.0 s; first shared catch at 20.0–20.135 s. | Response is visibly learned rather than simultaneous from the start. Both deliberately set their blades for the first common catch. The gate begins lifting in the environment. | Answering gesture is absent, oars teleport across the hull at setup, gate changes state without motion, or first shared stroke occurs before the agreement reads. | PENDING |
| 6 — 20.3–26.0 s (609–779) | Matching cycles accelerate the boat. Priority proof: 20.0–22.7 s (600–680), including two complete cycles. | Both catches, drives, releases and recoveries align. Body lean and blades produce an increasingly consistent wake and forward motion relative to shore. | Hands are mathematically attached but shafts appear to telescope, blade phases mismatch, boat slides forward with no visible propulsion, or recovery blades remain submerged. | PENDING |
| 7 — 26.0–31.0 s (780–929) | Pass under the visibly raised lock, with turbulence at its exit. Inspect about 27.0, 28.5 and 30.0 s. | Opening provides visible clearance over heads/oars. Boat moves through a coherent passage while both maintain the rhythm, and turbulent water appears near the outlet. | Hull or head passes through a closed panel/tower, passage happens only behind an opaque foreground wall, gate lift lacks enough clearance, or boat/wake freezes at the camera transition. | PENDING |
| 8 — 31.0–35.7 s (930–1070) | Final productive strokes; rowing stops at 34.85 s, then boat coasts. | Several useful strokes continue the established rhythm; blades lift and forward movement persists under momentum. Speed eases naturally rather than stopping with the arms. | Action repeats indefinitely without change, oars jump to parked state, hull suddenly stops or speeds up without cause, or the final release is cropped. | PENDING |
| 9 — 35.7–40.0 s (1071–1199) | Settle, shared salute rises 36.2–37.0 s, holds 37.0–37.8 s, releases by 38.8 s; caption after 37.6 s. | Each keeps the other hand on an oar. Free hands visibly meet at one point, their pose communicates agreement, and the boat coasts into warmer open water. Caption follows this physical payoff. | Hands pass through/stop short of each other, held oars drift, figures lose seat contact, caption hides the gesture, or final warming substitutes for a relationship change. | PENDING |

## EP02 timing and contact probes

Shared cycle duration is 1.35 s; first cycle starts at t=20.0 s.

| Phase | Normalized cycle | First cycle, absolute time | Required visible behavior |
|---|---|---|---|
| Catch | 0.00–0.10 | 20.000–20.135 s | Blade descends from air into water; handle remains held. |
| Power | 0.10–0.55 | 20.135–20.7425 s | Submerged blade sweeps under load while torso leans through the stroke. |
| Release | 0.55–0.66 | 20.7425–20.891 s | Blade exits water and water response trails it. |
| Recovery | 0.66–1.00 | 20.891–21.350 s | Blade stays raised/feathered as hands and torso reset. |
| Next catch | next cycle | 21.350–21.485 s | Both repeat together, without a discontinuity at the cycle boundary. |

| Probe | Exact thing to inspect | Analytic evidence already available | What still requires native evidence |
|---|---|---|---|
| Oar grips | Both wrists on shaft during rowing; one grip retained during taps/salute | Maximum measured grip discrepancy less than 1.2e-13 world units. | Depth order and wrist geometry visually show a grip. No shaft appears to pass through a palm or torso. |
| Oarlocks | Each shaft passes through its hull-fixed pivot throughout rocking | Shared local geometry and one rigid boat transform. | Hardware remains visible and oar movement reads as rotation rather than sliding along the gunwale. |
| Blade/water | Entry, submerged drive, exit and raised recovery | Analytic stage and world blade position exported. | Actual visible waterline, shape and spray match immersion; blade does not hover while producing a splash. |
| Projection | Drive changes projected shaft/blade orientation | Authored as a planar projection with foreshortening. | It reads as a sweep through depth rather than arbitrary stretching/telescoping. This cannot be passed from contact error alone. |
| Seats/feet | Hips remain near seats and planted feet stay inside the hull during roll | Actor and hull share the same transform. | Hull lip does not cut through torso or make actors look pasted on its front. |
| Taps | 14.6, 15.95, 17.3, 18.65 s | Tap target reaches the gunwale height; response begins on later beats. | Contact/rebound is discernible, audio matches it, and the quiet hold conveys listening. |
| Gate clearance | Lift begins 16.5 s and completes 24.5 s; boat passes after opening | Gate bottom and clearance exported in metadata. | Perspective/depth order genuinely shows a usable opening; no tower/chain masks the causal change. |
| Salute | 37.0–37.8 s | Free-wrist separation zero during hold. | Rendered hands meet visibly and stay separate from faces, oar shafts and caption. |

### EP02 known review risks

- The establishing lock is near the right frame edge. Verify that the closed barrier reads before relying on its later opening.
- Seated poses occupy less vertical space than standing ones. The EP05 canary showed a large empty upper frame; check whether EP02 close action should be framed higher or closer after actual native evidence.
- Near-oar shaft, front gunwale and hand redraw ordering may hide one grip despite exact targets.
- Projected oar length varies across the sweep; assess whether this gives convincing depth or an unwanted stretching effect.
- Two rowers share one side-view boat projection. The different far/near oar layers must remain visually distinct throughout asynchronous strokes.

# Evidence and three-round review record

| Round | Required evidence and purpose | EP01 status | EP02 status |
|---|---|---|---|
| Native round 1 | 16-sample still coverage across all nine shots, plus EP01 624:699 and EP02 600:681 moving proofs. Diagnose framing, depth and physical readability. Unsynchronized EP02 stills must also be inspected. | REVIEWED; rope/fastening/framing defects recorded | REVIEWED; active blade crop/label/chimney defects recorded |
| Native round 2 | Review corrected native frames/motion at every failed risk window; compare each correction to its recorded observation. A changed shared material requires fresh native evidence. | FROZEN, native correction proof pending | FROZEN, native correction proof pending |
| Native round 3 | Review assembled final full-length MP4 with original sound. Check causal continuity, complete pace arc, captions, sound timing, final technical format and source/build identity. | PENDING | PENDING |

Analytic checks already completed: 1,200 poses per episode, no unreachable limbs, no principal actor bounds violations after camera corrections, deterministic sampled geometry, serializable metadata and valid shape depth. These are prerequisites only.

**Current decision: R01 native defects were assessed and bounded source corrections completed. Focused R02 native proof and full-length R03 with audio remain pending. Neither episode is final.**

