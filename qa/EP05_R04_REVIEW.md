# EP05 R04 — bounded native repair review

Source commit: `b77be4ba7f74a53fa894aa68908d645dda30c287`. GitHub run: `49591721553`. Reviewer: reference_pair_b. This review uses compact native artifacts only. No frozen source is modified.

Status: **visual repair review complete**. The repaired child entrance, child clap transition and prior audience pose discontinuity are confirmed in actual native frames. No further material visual defect was found in the inspected windows, and no further source change is proposed. All raw compact chunks have no audio; final assembled audiovisual verification is separate.

## Verified media

| Frames, start inclusive/end exclusive | Global time | Artifact | Native validation | Video Tool source |
| --- | --- | --- | --- | --- |
| 300–420 | 10–14 s | `16904449387` | MP4, native manifest and receipt hashes match chunk.json; source/run provenance matches; 1080×1920, 30 FPS, 120 frames, 4 s, no audio | `sediment://file_000000002af4820bb0c1fb503b1e640c` |
| 420–480 | 14–16 s | `16904979954` | MP4, native manifest and receipt hashes match chunk.json; source/run provenance matches; 1080×1920, 30 FPS, 60 frames, 2 s, no audio | `sediment://file_000000006168820ba9db2e595f84bbf4` |
| 780–900 | 26–30 s | `16905956829` | All three hashes and source/run provenance match; 1080×1920, 30 FPS, 120 frames, 4 s, no audio | `sediment://file_00000000959c820ba47b287cdfd71406` |
| 900–1020 | 30–34 s | `16906196025` | All three hashes and source/run provenance match; 1080×1920, 30 FPS, 120 frames, 4 s, no audio | `sediment://file_00000000201c81f892dec97de7ad9ed6` |

Evidence is saved under `analysis/r04_chunks/ep05/`, including each compact MP4, manifests, receipt and `download_verification.json`.

## Observed results

### 10–14 s child entrance and settling

Actual overview samples: global 10, 11, 12 and 13 s at 1 FPS. Dense inspection: every native frame from 11.000 through 13.466667 s, 75 frames at 30 FPS. These are displayed Video Tool frames, not conclusions from the source implementation.

The child enters progressively from the left. At 11.5 s only a small entering limb is visible, at 11.633 s the head starts to appear, and by about 11.9 s the whole body is clearly inside the frame. At 12 s the smaller figure is visibly walking toward the performer, separate from the grey adult entering from the right. Across 12.233–12.700 s the final step lowers, the bent legs straighten gradually, and the body decelerates into the standing listener pose. The adjacent 12.666667/12.700000/12.733333 s frames show no whole-body replacement or abrupt foot/hip jump. Through 13.466667 s the child holds its place with both feet on the visible floor while the adult passes behind the performer.

The repaired shot now establishes the child as a listener before the 14 s close camera. The child is fully visible for the inspected portion from about 11.9 through 13.466667 s; it is not merely a clipped edge glimpse. This resolves the establishment defect recorded in the R03 independent review.

### 14–16 s performance close-up

Actual inspected samples: global 14.0, 14.5, 15.0 and 15.5 s, at 2 FPS. The stick/hand action continues coherently, the drum remains supported, and the performer remains seated with visible planted feet. The close camera excludes the smaller listener after the wider shot has already established the child. No additional interaction or framing defect was identified in these samples.

### 26–30 s child clap and beginning of the gathering

Actual overview samples: global 26, 27, 28 and 29 s at 1 FPS. Targeted samples: 26.5/26.6/26.7/26.8/26.9/27.0/27.1 s, at 10 FPS.

The wider shot at 26.5 s shows the child with arms lowered and both feet planted. Through 26.7–27.1 s the hands and forearms rise progressively into the clapping position while the head, torso and floor contacts remain stable. No abrupt whole-body replacement was seen in these samples. The 27 and 28 s overview frames retain the child joining the performer. At 29 s the first arriving audience members enter from the left behind the child; the performer and instrument remain distinct in front.

This confirms the child arm transition in the inspected repaired frames.

### 30–34 s gathering and prior 32.4 s discontinuity

Actual overview samples: global 30, 31, 32 and 33 s at 1 FPS. Dense inspection: all 12 native frames from 32.233333 through 32.600000 s, at 30 FPS, including the previously defective adjacent frames 32.400000 and 32.433333 s.

The audience fills the left and right sides progressively in the sparse overview. At the dense target boundary, the arriving right-side spectator settles gradually: the legs and hips approach the standing pose while the hands rise into the clap, with the feet remaining near the support plane. The prior whole-body jump at 32.400→32.433 s is absent in the actual repaired adjacent frames. The surrounding visible arrival also continues progressively within this window; no new distracting snap was seen. The performer, drum and nearest audience silhouettes remain readable.

## Scope and remaining assembly gate

This review covers native compact evidence for all four repaired spans, with dense inspection of both requested repair boundaries and the child clap arm transition. Sparse overview does not imply inspection of every frame outside those dense windows. The unchanged hand release, palm restart, bow and final caption are separately recorded in `EP05_R03_UNCHANGED_REVIEW.md`; the original defects remain documented in `EP05_R03_INDEPENDENT_REVIEW.md`.

Final assembly must use the four verified R04 spans in place of their R03 counterparts. Exact assembled splice continuity and audiovisual synchronization are not established by separate silent chunks and remain the final assembly verification task. No audio was heard or judged in this review.
