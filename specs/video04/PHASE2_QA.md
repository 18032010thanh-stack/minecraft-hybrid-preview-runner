# Phase 2 continuation — native drawing input and color correction

The existing V02–04 preparation is complete: 205 + 264 + 229 = 698 native
contour frames. Phase 2 resumes that cache; it does not trace the videos again.
`tools/verify_drawing_cache.py` checked every cached frame against the supplied
reference decoded through the explicit BT.709 limited-to-full RGB policy. All
698 frame numbers, source hashes, dimensions, frame rates, codec headers and
full gzip CRCs passed. The measured verification wall time was 14.7707 s; the
verifier process peak RSS was 55,216 KiB. These are input checks, not a final
visual acceptance result.

## Why current-cache renders must replace the old R5 colors

The R5 V04 frame 108 payload in `motion_canary_108_120_180.zip` has source hash
`b327b967d19efdb48d6db097fa64b8a4380c1bbc25b84d09ec29fefac00ac99c` and no
`source_rgb_policy` field. The current cache has source hash
`616e78f11f9b29ddf77993a5ebb8846f7a196709301ec79f9636cd6d7f133a4e`, explicitly
records the BT.709 policy and records geometry reuse after color correction.
Both payloads have identical triangulation body bytes, 381,080 vertices and
288 color regions; their palette entries differ. The current source hash also
matches an independent seek to frame 108.

Using the correct source decode, the R5 PNG's measured mean absolute RGB error
at frame 108 is 1.94428 / 255. Over the 13-frame R5 motion sample, frames 108–120,
the mean error is 1.82069 / 255 and mean temporal error residual is 0.38827 / 255.
The earlier retained metric around 0.6 / 255 is not evidence of BT.709 agreement.
A lossless RGB transport made from those GitHub PNGs decodes to exactly the same
pixels, so transport encoding did not cause this discrepancy.

Preserve R5 images and receipts as historical evidence. Produce the complete
V02–04 sequences from the corrected current cache and do not mix old R5 images
into the new sequence. This targets the known palette correction; it is not a
new reconstruction or a reason to restart the project.

## Review and scope

Source/GitHub sheets were inspected for V02 frames 0, 47, 86; V03 frames 0, 90,
158; and V04 frames 0, 118, 180. At sheet scale, composition, silhouettes, facial
detail, leaf detail, editor UI and title placement are close to the reference.
The color comparison above is more precise than that small-scale inspection.
These samples do not establish full-video motion or audio acceptance.

The native contour method reconstructs the supplied drawing per frame; it does
not establish that an independently reusable character rig has been validated.
Rig/acting capability for the six original videos requires separate evidence.

`tools/qa_drawing_sequence.py` compares actual rendered videos frame by frame,
checks metadata/cadence, measures temporal residual, and optionally checks that
the privately muxed AAC packets match the source track. It never renders locally
and never turns a pixel score into an artistic quality percentage. A complete
video still needs the project's comprehensive content, image, motion and sound
review, followed by verification of specific corrections.

## Production staging

V04 frames 32–228 were staged as 13 deterministic, CRC-checked bundles totaling
111,821,696 bytes. Measured staging/verification time: 1.1240 s. Live indexes were
not mutated. Use the staged manifest's index delta when the Git blobs have been
confirmed. A locally calculated Git object SHA is not proof that the object has
been uploaded; the repository coordinator must check the actual remote write.

No final-video acceptance, render speedup, asset-master image improvement or
credit saving is claimed by this checkpoint.
