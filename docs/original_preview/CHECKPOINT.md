# Original preview pair checkpoint

The preview branch starts from handoff commit `27fb28b89a6d52fe913974680cd319d4db8f5a77`. The user's review scope is two still-image boards. The writable GitHub fork supplied eight existing drawn frames from run `49782125884` and nine new hybrid stills from run `49787824577`. The hybrid revision corrected face-layer depth, grass tint and distant terrain framing. The inherited rig file is identical to the source baseline. User review is pending.

The three still jobs uploaded encrypted range bundles. The restored images and their hashes are listed in `STILL_PREVIEW_RECEIPT.json`. The sequence requests `49782125884` and `49785976110` were cancelled after preserving the required evidence. Continuing motion work requires a fresh user decision.

## Source and scope

- [Shot and asset specifications](../../specs/original_preview_pair.json) list the planned frames, cut points, textures and sound treatment.
- [The Receipt scene](../../src/ideas/original/preview_receipt.py) contains the animated drawings, camera, and cutaway.
- [Bridge Test scene](../../src/ideas/original/preview_bridge.py) contains the dimensional block world, camera, planted foot timing, and falling sand.
- Both scenes call the existing `HeroRig` and motion helpers. The original rig file, shirt palette, head design and limb proportions are inherited from the verified branch.
- Keep the rig, motion controls, drawing primitives, pinned Blender runtime and verified media transport. Improve authored contact, framing and cadence per scene. Use CC0 materials and authored blocks for the scenes while keeping the supplied proprietary pack in the private handoff.

## Recovery and verification

1. Restore the repository at this checkpoint. For GitHub, push the exact branch to the named public repository with authorized write access. The branch-scoped preview workflow triggers on the initial push. It uses the existing Blender installer, standard public CPU runner preflight and encrypted artifact packer. The private output recipient key remains in the handoff directory outside Git.
2. For Kaggle, use the staging tool with the authenticated account slug and a work directory outside Git. Submit the generated script as a private Kaggle notebook. The notebook contains the selected source and CC0 assets and produces the same media bundle.
3. Each renderer starts with a contiguous canary at production resolution. It packages A and B only after complete frame coverage. Retrieve the two MP4s, combined MP4, contact sheets, stills, Blender snapshots and media receipt. Review action and sound at normal speed. Check the pressure point on A's print button and the hand, landing and foot contacts in B.
4. For Blender editing, work from a blank Blender file with this branch present beside it. Add the local repo path to Python's `sys.path` in the Python Console, then run `from tools.render_original_previews import open_editable; open_editable("A")` or `open_editable("B")`. The source registers the timeline update handler. Downloaded Blender snapshots contain the editable opening geometry and packed assets. The branch contains the animation controls and scene builders for the full range.
5. Record run, artifact, file hashes, technical checks and visual QA. Submit both previews for approval and stop there.

## Historical issue review

All 29 issue titles and remediation entries in the current historical register were reviewed against the preview scope. Historical resolutions stay with their original evidence.

| Issues | Treatment for the pair |
|---|---|
| MC-H001 to MC-H005 | Blender paths and native mesh fills. Explicit BT.709 encode and decode checks. Separate draw and light render engines. |
| MC-H006 to MC-H010 | Existing rig, timed pose reversals and asymmetric contacts. True block depth, perspective, pinned feet and rights-cleared textures. Visual QA remains pending. |
| MC-H011 | Original procedural Foley with no dialogue. Verify audible sync against the technical stream checks after rendering. |
| MC-H012 to MC-H014 | Dedicated preview entry point, independent progress, archive hashes checked, current base pinned. |
| MC-H015 to MC-H018 | Shared cube geometry for repeated world props, one static set build per clip, pinned runtime/cache and per-frame timing receipts. Performance remains unmeasured. |
| MC-H019 to MC-H022 | Minimized input, Git source pin, private delivery, CC0 asset provenance, free-space preflight and atomic frame writes. |
| MC-H023 | Continuous A/B review required before delivery. |
| MC-H024 to MC-H026 | Reference-specific issues inform staging, props and depth. Reference production is outside this preview pair. |
| MC-H027 to MC-H029 | Shot-level acting, separate durable source checkpoint and syntax verification independent of Blender. |

The handoff and repository register supplied the earlier R1–R7 evidence. GitHub history sampled the three most recent branch runs. Raw logs from each historical run were not retrieved during this preview pass.
