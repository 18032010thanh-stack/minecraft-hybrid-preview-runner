# EP03 / EP04 — R03 native chunk review

Review source: commit `2172fb133047ac87e5812f2198e27234f37b8775`, GitHub production run `49584188237`. Only compact encoded artifacts are downloaded for this review. No frozen production source is changed.

Status: **native visual sample review complete for EP03 and EP04**. All eight compact chunks are downloaded and validated, all story spans have sparse native overview coverage, and the action/contact windows described below have denser temporal coverage. Results apply to the actual inspected frames, not every production frame. Raw compact chunks contain no audio, so they cannot establish final music, sound-effect or synchronization quality.

## Validated media

| Episode | Frames (start inclusive, end exclusive) | Global time | Artifact | Validation | Video Tool source |
| --- | --- | --- | --- | --- | --- |
| EP03 | 0–300 | 0.0–10.0 s | `16902903131` | All three SHA256 values and source commit match; 1080×1920, 30 FPS, 300 frames, 10.0 s, no audio | `sediment://file_00000000f7fc820bbbc17a73a8ec6f16` |
| EP03 | 900–1200 | 30.0–40.0 s | `16902693693` | MP4, native manifest and native receipt SHA256 match chunk.json; source commit matches; 1080×1920, 30 FPS, 300 frames, 10.0 s, no audio | `sediment://file_000000007060820b830ffc013f3e4535` |
| EP03 | 300–600 | 10.0–20.0 s | `16905360355` | All three SHA256 values and source commit match; 1080×1920, 30 FPS, 300 frames, 10.0 s, no audio | `sediment://file_000000001ad481f884a6f1b5643c7828` |
| EP03 | 600–900 | 20.0–30.0 s | `16904258754` | All three SHA256 values and source commit match; 1080×1920, 30 FPS, 300 frames, 10.0 s, no audio | `sediment://file_0000000088cc820bbf1fd4059f32471d` |
| EP04 | 0–300 | 0.0–10.0 s | `16904261031` | All three SHA256 values and source commit match; 1080×1920, 30 FPS, 300 frames, 10.0 s, no audio | `sediment://file_000000005a3882a7a7ccd1fb0a3d0a84` |
| EP04 | 300–600 | 10.0–20.0 s | `16904576379` | Same validation | `sediment://file_000000001cb4820b9790f0e11f4b3282` |
| EP04 | 600–900 | 20.0–30.0 s | `16903511340` | Same validation | `sediment://file_000000006b64820b99e104efc544c889` |
| EP04 | 900–1200 | 30.0–40.0 s | `16904405705` | Same validation | `sediment://file_000000001578820bb47af7bc75b85ff6` |

Local evidence: `analysis/r03_chunks/ep03/` and `analysis/r03_chunks/ep04/` contain per-range folders with compact MP4s and chunk/native manifests and receipts. The downloaded ZIPs contain no full native PNG sequences. Per-range `download_verification.json` records are present except for the first EP03 900–1200 download, whose same checks were reported by the download tool invocation.

## Observed R03 results

### EP03 — opening, pressure and collapse, 0.0–10.0 s

The native chunk was inspected at 0/2/4/6/8 s, followed by all 11 samples at 5 FPS over 7.8–10.0 s, including its cursor continuation.

- The opening wider view establishes the potter, kiln, shelves, hanging lamp and rainy window. The title is legible in the 2 s sample. The wall and lamp cable continue above the framed view without the former short-wall cutoff.
- The progressively taller clay remains supported by the plate in the 0/2/4/6/8 s samples. Hands follow the opposing clay sides; the seated body and visible floor contacts remain coherent as the camera moves closer.
- At 8.2 s the vase is still tall. By 8.4 s the body begins leaning away and small fragments separate. Through 8.6–9.0 s the hands release and recoil, the clay loses height, and fragments descend toward the plate.
- By 9.2 s the form is low and the fragments have settled around it. The brief impact particles clear by 9.4 s, leaving a readable collapsed form and held recoil through 9.8 s.
- The seated feet remain on the wooden floor throughout these inspected frames, and the near knee does not intersect the pedestal. No residual bowl/plate gap was found.

**Finding:** no new material support, action-contact or framing defect was found in the inspected opening and collapse sequence.

### EP03 — flower insertion and payoff, 30.0–40.0 s

Inspection used the actual native encoded clip: a sparse overview at local times 0/2/4/6/8 s, followed by all 16 Video Tool samples at 4 FPS over local 0.8–4.6 s (global 30.8–34.6 s). Cursor pages were fully inspected.

- At 30.8–31.05 s, the visitor finishes approaching and holds the flower in front of the upper body. The visible foot positions change from the final step into a planted stance.
- From 31.3–31.55 s, the flower rises with the holding hand. The hand then carries it left above the bowl at 31.8–32.3 s; it does not cut sideways through the bowl wall.
- From 32.55–32.8 s, the stem lowers through the bowl mouth. The front rim supplies the expected overlap, and no submerged stem is drawn down the bowl's front face.
- The flower remains fixed in the bowl while the hand separates through 33.55–34.55 s. It does not follow the releasing wrist or reappear in the original carried position.
- Bowl-to-wheel support remains visibly continuous throughout the inspected interaction. The potter remains seated with stable feet, and the visitor stays on the floor.
- The 36 s and 38 s overview samples retain the inserted flower and both characters. The camera widens for the final title; the title is readable at 38 s, and the wall and hanging cable remain continuous to the top of frame.

**Finding:** no new material contact, object-continuity or framing defect was found in these inspected samples. The former bowl support and flower-stem defects remain resolved in the moving sequence. This conclusion covers the reviewed flower/release sequence and sampled payoff; it does not establish integrated audio quality.

### EP03 — frustration, reuse and broad bowl, 10.0–20.0 s

The actual encoded clip was reviewed at global 10/12/14/16/18 s, then at 3 FPS over 13.6–18.0 s. All 14 targeted samples, including the cursor continuation, were inspected.

- The 10 s and 12 s samples show the collapsed low form and fragments resting on the raised plate, with the potter's hand lifted toward the back of the head. By 13.6–13.93 s the torso leans forward and the active wrist reaches the fragment plane.
- At the 14 s shot change, the camera moves closer and the clay is shown as a broader shallow base. This is a visible change across a cut, rather than a gradual width transformation within the preceding shot. It reads as an abbreviated craft step; the subsequent bowl growth is continuous in the inspected samples.
- The active wrist rises from the fragment plane through 14.27–16.93 s and approaches the rim while the other hand supports the lower side. The small carried fragment is largely hidden by the wrist at this scale, so the exact fragment edge is not continuously visible.
- The bowl base remains on the plate. The potter's planted feet and seat position remain consistent, and the near knee stays clear of the pedestal.
- By 17.6–17.93 s, the wrist has joined the bowl side; the picked fragment does not reappear on the wheel. The 18 s overview shows the wider formed bowl without the former fragments protruding underneath it.

**Finding:** no new material support, body-contact or persistent-fragment defect was found in this reviewed chunk. The small fragment's individual outline is a visibility limitation; the larger hand arc and resulting bowl remain legible.

### EP03 — patient work, settling and visitor entrance, 20.0–30.0 s

The native chunk was inspected at global 20/22/24/26/28 s, followed by all 12 samples at 2 FPS over 24.1–29.9 s, including its cursor continuation.

- The bowl grows broader/deeper while the gold seams become visible through the 20/22/24 s overview samples. Its base continues to meet the wheel plate; no old fragments protrude below the finished bowl.
- The hands begin leaving their working positions after 24.35 s. At 24.6 and 25.1 s they visibly withdraw while the torso relaxes; by 25.6 s the potter has settled into the quieter seated pose.
- The wheel and bowl remain supported and the planted feet remain steady during the 25.6–27.6 s settling samples. The camera eases back without introducing the former wall/cable cutoff.
- The wider 28.1–28.6 s samples leave space at the right. The visitor enters from that edge at 29.1 s and is fully visible at 29.6 s, carrying the flower toward the potter. This connects coherently to the reviewed 30–40 s interaction, where the approach settles and the flower is raised, carried over the rim and lowered into the bowl.

**Finding:** no new material support, reset, entrance-framing or contact defect was found in this inspected sequence. Across all four chunks, the sampled EP03 story reads as overreach → collapse → disappointment → reuse and patient reforming → visitor gift and shared aftermath.

### EP04 — complete story overview and targeted interactions, 0.0–40.0 s

Every 10-second chunk was reviewed at local 0/2/4/6/8 s, giving 20 native samples across the entire story. Targeted temporal coverage was then inspected as follows. Rates describe sampled video frames; this is not a claim that every production frame was visually examined.

| Global window | Rate | Inspected action |
| --- | --- | --- |
| 4.1–6.8 s | 2 FPS | Bag spill and courier braking/look back |
| 8.5–10.0 s | 4 FPS | Return, kneel and first pickup |
| 10.5–13.9 s | 2 FPS | Apple/notebook deposits and coin recovery |
| 17.0–20.0 s | 2 FPS | Scooter unfolding and offer |
| 21.0–22.6 s | 3 FPS | Approach, rise and boarding |
| 23.9–24.3 s | 10 FPS | First native knee-clearance check |
| 26.5–26.9 s | 10 FPS | Push/recovery knee-clearance check |
| 27.8–28.1 s | 10 FPS | Later knee-clearance check |
| 29.2–30.0 s | 4 FPS | Braking, release and transition to dismount |
| 30.4–35.8 s | 2 FPS | Plant lift, handoff, placement and blind pull; both cursor pages inspected |
| 35.4–38.6 s | 2 FPS | Handshake, release and title appearance |

#### Story and body action

The sampled full sequence reads as chase → spilled bag → choice to return → retrieval → missed tram/pause → scooter offer → shared onward journey → plant delivery → warm shop/thanks. The courier's teal strap and satchel, the traveler's purple scarf and brown bag, and the pale green shopkeeper remain distinguishable. The two moving figures occasionally overlap closely around the shared scooter, but their heads, luggage and actions remain readable.

At 4.1–6.6 s the spilled objects fall and settle while the courier leans back into braking, then looks back. At 8.5–9.75 s the return ends in a lowered kneel and the hand reaches the first item. At 10.5–13.5 s the successive retrieved items travel toward the bag mouth; the later overview does not show deposited objects resetting onto the ground. The closely staged kneeling figures remain readable through their distinct heads and props.

At 17.0–19.5 s the traveler reaches the folded scooter; the handlebar rises around its lower hinge while the holding hands track it, and the pelvis rises as the device opens. At 21.0–22.33 s the scooter moves toward the courier, who rises and reaches for the grips before the riding shot.

#### Scooter knee correction: confirmed in native production

This R03 source includes the revised riding hip. All inspected 23.9–24.2 s, 26.5–26.8 s and 27.8–28.0 s frames show the knees behind the handlebar stem rather than cutting through it. The hip rises over the deck leg during recovery and lowers as the ground foot returns. The stance reads supported and avoids the former excessive crouch. Wrists remain at the grips, the supported foot stays over the deck, and the traveler's independent walking cycle remains visible. The scooter shadow lies on the pavement.

The 29.2–29.45 s samples retain the braking stance at the destination. After the camera changes, the courier releases the grip and moves off the scooter through 29.7–30.4 s; no disappearance of the scooter or plant was found in those samples.

#### Plant, wall mask, blind and handshake

At 30.4 s the courier finishes the approach; by 30.9 s the plant is lifted out of the satchel. At 31.4 s it is extended toward the counter, and at 31.9–32.4 s both the courier and recipient visibly support the handoff. By 32.9 s the courier's hand has separated while the recipient keeps the plant. At 33.4–33.9 s it travels onto the sill; it remains there while the recipient reaches for the blind cord at 34.4 s. The cord and hand meet in the 34.9 s sample, and the blind/light change follows at 35.4 s. The courier remains outside the facade mask with both legs visible.

The two travelers turn toward each other, connect hands by 36.4 s, hold the contact through 37.4 s, and separate through 37.9–38.4 s. Their feet remain on the pavement; the stationary scooter remains behind them. The final title is legible by 38.4 s. No offscreen TRAM/WINDOW GARDEN text leaks were found in the full-story overview.

**Finding:** no new material visual defect was found in the reviewed EP04 overview or the targeted windows. The native production confirms the previously unverified scooter knee correction, and it preserves the prior wall-mask and ground-shadow fixes. This is a visual sample review; raw chunks have no audio and do not establish final music/SFX quality or full-speed audiovisual timing.

## Remaining final-assembly review

- Integrated full-video audio/story review after assembly. Native chunk inspection cannot establish music/SFX levels, silence windows or synchronization because these raw compacts contain no audio.
- No EP03/EP04 source changes are proposed by this completed native visual review. The independent EP05 defect report is separate and does not alter these episodes' conclusions.
