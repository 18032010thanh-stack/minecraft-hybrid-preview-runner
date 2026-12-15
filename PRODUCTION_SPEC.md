# Five original stickman films — production specification

All films are authored as40-second, native1080×1920,30fps narratives. The reference films inform clarity, weight, contrast and motivated camera changes; their pixels, soundtracks and exact plots are not reused.

## Shared production decisions

Native planar mesh, vertex shading, outlined silhouettes and mathematically controlled contact rig. Absolute-time scene evaluation allows disjoint frame ranges to render in any order. Original score and scene Foley are generated from deterministic authored events. No narration is required for these stories. All image rendering occurs in GitHub Actions.

Primary image risks are silhouette/prop overlap, contact readability and compositing depth. Primary motion risks are discontinuous transitions, sliding planted feet, floating held props and uniform action timing. Each ending must visibly pay off the protagonist’s choice.

## EP01 — CARRY EACH OTHER

Native duration: 40s / 1200 frames.

| Shot | Time (seconds) | Purpose |
|---|---|---|
| 1 | 0–4.4 | Two tempos on a weathered canal bridge |
| 2 | 4.4–8.4 | Quiet repair and an impatient passing traveler |
| 3 | 8.4–12.4 | The damaged board flexes, then gives way |
| 4 | 12.4–16.5 | A look back, a dropped tool, a thrown lifeline |
| 5 | 16.5–23 | Planted feet, several hard pulls, assisted recovery |
| 6 | 23–26.4 | A relieved pause becomes a shared decision |
| 7 | 26.4–32.5 | Carry and lower the replacement board together |
| 8 | 32.5–36.4 | Secure the latch and test the repaired crossing |
| 9 | 36.4–40 | Two people cross into warmer morning light |

Music and Foley direction: restrained canal-night felt piano and low strings; fragile pulse becomes a warm two-part melody after rescue.

Explicit audio events: 36. The canonical event times and per-frame contacts are retained in `stickman/ep01.py`.

## EP02 — FIND THE RHYTHM

Native duration: 40s / 1200 frames.

| Shot | Time (seconds) | Purpose |
|---|---|---|
| 1 | 0–4.5 | One boat, two conflicting tempos, a closed canal lock |
| 2 | 4.5–8.6 | Opposing strokes visibly roll and stall the hull |
| 3 | 8.6–12.5 | Wet blades, frustrated bodies, no useful progress |
| 4 | 12.5–17 | One rower stops forcing and taps the gunwale |
| 5 | 17–20.3 | The second rower listens and answers the beat |
| 6 | 20.3–26 | Matching catches become a smooth accelerating drive |
| 7 | 26–31 | The coordinated boat passes the rising lock gate |
| 8 | 31–35.7 | Last strong strokes carry them into open water |
| 9 | 35.7–40 | Lift the blades, coast, and share a small salute |

Music and Foley direction: water, brushed bass pulse and spare marimba; clashing accents resolve into an exact 1.35 second shared rowing pulse, luminous dawn ending.

Explicit audio events: 56. The canonical event times and per-frame contacts are retained in `stickman/ep02.py`.

## EP03 — NOT WASTED

Native duration: 40s / 1200 frames.

| Shot | Time (seconds) | Purpose |
|---|---|---|
| 1 | 0–4 | A warm workshop, a cold rainy window, and an overambitious form. |
| 2 | 4–8.2 | The wheel accelerates; synchronized hands draw the clay too high. |
| 3 | 8.2–10 | The upper form buckles. Hands release; the body recoils. |
| 4 | 10–14 | A held disappointment becomes attention to a useful fragment. |
| 5 | 14–18 | The fragment is lifted and deliberately returned to a broader base. |
| 6 | 18–24 | Patient hands reform a stable bowl and connect its visible seams. |
| 7 | 24–28 | The wheel settles and firelight catches the repaired form. |
| 8 | 28–34 | A small visitor approaches and places a flower into the bowl. |
| 9 | 34–40 | Relaxed shoulders, a shared quiet look, and the bowl in use. |

Music and Foley direction: Warm felt piano, soft wooden pulse, rain behind glass; rushed tremolo breaks into silence, then a spacious hopeful cadence..

Explicit audio events: 18. The canonical event times and per-frame contacts are retained in `stickman/ep03.py`.

## EP04 — THE WAY BACK

Native duration: 40s / 1200 frames.

| Shot | Time (seconds) | Purpose |
|---|---|---|
| 1 | 0–4 | A courier runs after the last tram with a small living delivery. |
| 2 | 4–7 | A bag spills behind them. Momentum becomes a planted brake and a look back. |
| 3 | 7–11.1 | The courier returns, kneels, and lifts the first rolling item. |
| 4 | 11.1–14.5 | Two people collect the remaining objects and steady the bag together. |
| 5 | 14.5–18 | The tram has gone. A brief disappointed sit leaves room for a response. |
| 6 | 18–22.3 | The traveler unfolds a scooter and offers the handlebars. |
| 7 | 22.3–29.5 | A slow sidewalk glide and accompanying walk carry them onward together. |
| 8 | 29.5–35 | The plant passes through the delivery window and is placed beside an empty pot. |
| 9 | 35–40 | Warm light opens; a grateful handshake completes the changed relationship. |

Music and Foley direction: Light urgent plucked strings over city air; stop for a quiet human choice, then a gentle rolling pulse and warm piano resolution..

Explicit audio events: 35. The canonical event times and per-frame contacts are retained in `stickman/ep04.py`.

## EP05 — KEEP THE BEAT

Native duration: 40s / 1200 frames.

| Shot | Time (seconds) | Purpose |
|---|---|---|
| 1 | 0–4.5 | An empty plaza; effort without an audience. |
| 2 | 4.5–9 | Practice: offbeats become a controlled rhythm. |
| 3 | 9–14 | A listener stops and a real performance begins. |
| 4 | 14–18.8 | Confidence builds; the right stick snaps at contact. |
| 5 | 18.8–22 | The silence lasts; a visible choice to continue. |
| 6 | 22–26.5 | The performer finds a new sound using their palms. |
| 7 | 26.5–34.5 | Listener and crowd join; shared rhythm fills the plaza. |
| 8 | 34.5–37.2 | A final flourishing rhythm, then a clean held ending. |
| 9 | 37.2–40 | Shared bow; what broke changed the performance. |

Music and Foley direction: empty plaza, resilient intimate percussion, shared warm finale.

Explicit audio events: 104. The canonical event times and per-frame contacts are retained in `stickman/ep05.py`.
