# Five original stickman films

Independent production branch. Scope: five new 40-second 1080×1920,30fps films.
This branch does not replace or alter any earlier WILLFORGE production.

| Episode | Title | Original dramatic action |
|---|---|---|
| 01 | CARRY EACH OTHER | Rivals choose cooperation during a broken bridge rescue. |
| 02 | FIND THE RHYTHM | Two rowers learn to stop competing with their own boat. |
| 03 | NOT WASTED | A craftsperson turns the failed work into a different useful object. |
| 04 | THE WAY BACK | A courier's choice to help creates an unexpected way forward. |
| 05 | KEEP THE BEAT | A broken drumstick prompts a shared new performance. |

## Native production

All image frames are rendered by Blender on GitHub Actions. The procedural
planar mesh uses native vertex color shading, native font geometry and an
orthographic camera. The source rig uses mathematical contact-driven IK.
There are no reference frame textures and no AI image/video generation.

`render_request.json` specifies immutable global frame ranges or sparse proof
frames. One Blender process renders each shard. Multiple independent instants
may be packed into a native-resolution atlas; the wrapper only crops exact
1080×1920 regions and never upscales. Receipts retain source hashes, commit,
run ID, sample count, Blender version and per-batch timings.

Use `python tools/preflight.py --request render_request.json` for analytic
checks. Rendering wrapper intentionally requires GitHub Actions. Review the
actual visual/moving output before expanding a changed foundation.

## Editing

The `stickman` modules are the canonical editable source. Each saved `.blend`
includes the relevant source files and native geometry. Run its trusted
`NATIVE_TIMELINE.py` text to scrub the procedural animation; no external image
asset is needed. This is planar procedural animation, not a conventional 3D
armature. Geometry, camera, text, colors, pose targets and timing are editable.

## Evidence and status

Five full-length films have been rendered and mastered: 200 seconds and 6,000
native production frame positions. See [the delivery report](STICKMAN_5_FILMS_DELIVERY_REPORT.md),
[current progress](PROGRESS.json), and [editing/recovery instructions](EDITING_AND_RECOVERY.md).
The delivery report distinguishes completed media from aesthetic acceptance.
Native imagery, dense motion samples, full-frame integrity, authored sound
timing and audio levels have evidence; continuous full-speed playback and
subjective audio listening were not performed. The target of matching or
exceeding the references is not certified. Historical proof/checklist records
are retained as history and do not override the final report.

The supplied reference videos are used privately for study only and are not
redistributed here. Original music and sound effects are authored in code.
