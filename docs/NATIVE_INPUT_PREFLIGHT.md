# Native private inputs for V01, V05 and V06

The existing builders read foreground geometry and several textures directly
from the checkout. Setting `MINECRAFT_PRIVATE_INPUT` alone did not make those
files available, and the builders could continue with a missing actor layer.
`render_native.py` now runs `tools/native_input_overlay.py` before importing the
scene builder for these three videos.

## Accepted data and precedence

The authenticated input receiver still restores the private bundle outside the
checkout. The native preflight rechecks every manifest size/hash, rejects all
paths outside the explicit allowlist, and verifies the current candidate asset
hashes in `docs/native_input_dependencies.json`. It permits only:

- `src/drawn/data/video01/000000.json.gz` through `000268.json.gz`.
- `src/standalone/data/video05/000000.json.gz` through `000733.json.gz`.
- `src/standalone/data/video06/000000.json.gz` through `000488.json.gz`.
- The 45 exact PNG/HDR paths listed in the dependency manifest, totalling
  5,501,615 bytes. The per-video unions contain 14, 13 and 29 files respectively.

No Python, Git metadata, keys, certificates, reference media, index files,
arbitrary JSON or extra texture-pack files are installed. The receiver's
`MANIFEST.private.json` is checked in place and is not copied. Source and
destination symlinks are rejected. Tracked checkout files take precedence over
older private copies; a conflicting untracked file fails preflight. New files
are created exclusively, without executable permissions.

Build the staging directory from the merged current worktree using these exact
paths. Do not overlay the old recovery ZIP wholesale: the tracked V01 f94,
V05 f150 and V06 f27 foregrounds differ from its older versions. A bundle may
contain all three videos, or only the requested video's frames and asset union.
Existing public files may be omitted because preflight checks the union of the
checkout and authenticated input. No code or license files are needed inside
this data-only bundle; provenance remains in the source checkpoint.

## Fail-closed behavior

Every requested foreground must exist before any private file is installed or
scene is built. It must declare the correct native schema, frame, 30 fps,
1080x1920 size, decoded-source hash, and absence of raster/background plates.
Valid empty layers remain allowed for reference frames with no drawn actor.
The whole video's required asset union must match the approved hashes. The
renderer fixes texture lookup to this verified Textureless directory.

After construction, the renderer checks the loaded drawing frame/source hash
and the number of native foreground objects. It rejects missing actor markers
and undeclared asset fallbacks before `bpy.ops.render.render`. The receipt
records actual foreground hashes, preserved public overrides, input timing and
known appearance gaps. Existing authored drafts for V05 note block/painting and
V06 autumn biome/zombie skin remain disclosed, with no final-quality claim.

The GitHub Blender command must include `--python-exit-code 1`, before
`--python`, so a preflight exception produces a failed job. The pipeline owner
adds that flag and runs the new unit-test file in CI; this change does not
launch a render or alter private transport/approval settings.

## Smallest representative follow-up

| Video | Frame | Concrete coverage |
| --- | ---: | --- |
| V01 | 194 | Door switches open on the existing exact frame; current house camera, private foreground, alpha door textures and HDR. |
| V05 | 681 | 22.7-second far-half chest break; closed surviving section, current final-room camera, private foreground and chest atlas. |
| V06 | 180 | Spruce landscape with dense terrain and the existing leaf-pixel geometry; private foreground and spruce assets. |

These are three unique frames. A controlled opaque-face benchmark uses V06
f180 twice: the current `Voxels(cull_solids=False)` baseline and the same current
source with `cull_solids=True`. Hold Blender 4.3.2, 1080x1920, 64 samples, camera,
asset/foreground hashes, previous leaf optimization and four Blender threads
constant. Both variants run on GitHub. The native CLI now accepts
`--solid-face-culling off` or `--solid-face-culling on` only for V06 replica
rendering with an explicit `--samples 64`. The optional request field is
`solid_face_culling`; the production owner forwards it through the existing
matrix and validates the same restriction before allocating workers.

When the option is absent, the existing constructor and production default are
unchanged. An explicit mode changes only `Voxels.cull_solids` during scene
construction, restoring the original constructor afterward, including on a
build error. It does not change the leaf geometry, materials, camera or input
files. Receipts record the selected mode, vertex counts, solid/leaf face counts,
foreground hash and pinned dependency-manifest hash. Use the same source commit,
frame 180 and staged native bundle for the two benchmark requests, with
`samples: 64` and only `solid_face_culling` changed between `off` and `on`.

Record face/vertex counts, build/render/total time, peak RSS, output hashes and
pixel difference, then inspect the selected pair. Do not credit any speedup
until that pair completes. V01/V05 use separate geometry builders, so this
opaque-voxel change cannot establish their performance improvement. The old
310-to-91.396827522-second f27 result measured the previous leaf optimization
and predates subsequent geometry changes; it is not the new baseline.

## Verification at this checkpoint

- Nine focused pure-Python tests pass: accepted data, public override
  preservation, missing requested frames/assets, unsafe/executable/key paths,
  unmanifested files, source/destination symlinks, changed approved assets,
  wrong frame/source-plate metadata, untracked conflicts and scene omissions.
- Preflight on restored real files passes for V01 f194, V05 f681 and V06 f180.
- All 1,492 restored foreground JSON files were separately decoded and checked
  for frame/fps/dimensions; no metadata mismatch was found. This checks cache
  structure, not complete visual segmentation or full-motion quality.
- Three additional mode tests pass for default preservation, controlled flag
  changes/restoration, and invalid video/scope/sample combinations. The native
  input/mode test suite now contains 12 passing tests.
- A Blender 4.3.2 build-only comparison at lighter V06 f27 removes 944 of 1,512
  solid faces while retaining 21,708 leaf polygons. Camera, foreground and leaf
  geometry/UV/material hashes match exactly across the two modes. This checks
  the switch, not a render speedup or image-equivalence result.
- Owned Python files compile. No local render, GitHub render launch,
  new production frame or final acceptance is implied by these checks.
