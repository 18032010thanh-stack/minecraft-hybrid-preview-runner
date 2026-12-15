# Editing and targeted recovery

The canonical production source is this repository. Each episode is a 40-second
film at 1080 × 1920 and 30 fps: 1,200 native frames, numbered `000000.png` through
`001199.png`. Production image rendering runs on GitHub Actions.

## Open and edit an episode

Download `stickman-editable-RUN-epNN` and open `EPNN_EDITABLE.blend` in Blender.
The files were produced with Blender 4.0.2; use that version when reproducing a
render. The saved scene contains native planar mesh, font objects, camera and
embedded Python source. Its procedural contact rig regenerates geometry as the
timeline changes.

1. In Blender's Scripting workspace, choose `NATIVE_TIMELINE.py` in the Text
   Editor and run it. This explicitly activates the authored timeline for the
   current file. The saved pose remains visible before activation.
2. Scrub frames 1–1200. Blender frame 1 corresponds to production PNG frame 0;
   time in seconds is `(Blender frame − 1) / 30`.
3. Edit `source/stickman/epNN.py` for action, pose targets, props, camera, shot
   timing and `AUDIO` events. `rig.py`, `art.py` and `world.py` contain shared
   geometry and contact helpers. Run `NATIVE_TIMELINE.py` again after changing
   embedded code so the new definitions take effect.
4. Copy accepted code changes back into the corresponding repository files.
   Embedded text edits stay in that `.blend`; they do not update the repository.
   Run analytic preflight, then request native proof frames on GitHub Actions
   before starting a full replacement render.

The timeline rebuilds its generated mesh and text objects. Direct mesh edits are
therefore temporary unless the timeline is disabled and the edited pose is saved
as a separate static scene. Use the source parameters for changes that must persist
through animation. Music and Foley are generated separately from `AUDIO` events;
the editable scene does not contain the final soundtrack.

Blender's Text Editor supports manual execution of the selected script; see the
[official Text Editor manual](https://docs.blender.org/manual/en/4.0/editors/text_editor.html).

## Fonts and portability

The save step preloads and retains DejaVu Sans even when the saved pose has no
labels, then calls `bpy.ops.file.pack_all()` before writing the scene. The font
is packed inside the `.blend`, and timeline generation first reuses its existing
font datablock. The runtime also recognizes the packed font by name or filename
before trying the Linux installation path. A Windows editor should therefore
keep the packaged typography without installing a system font. Keep the packed
font datablock when editing. Its license is included in `THIRD_PARTY_NOTICES.md`.

The embedded episode and shared geometry source make the scene self-contained
for timeline inspection. Keep the external source archive for production changes,
audio synthesis, validation and a reproducible GitHub Actions run.

## Requests and full assembly

Use `mode: "proof"` for sparse stills or bounded motion excerpts. Sparse frame
lists use CSV strings, for example `"frames": "0,240,600,1199"`. Each episode's
requested frame numbers must be unique across its jobs. A proof can contain only
sparse jobs; its collector then produces native inspection sheets without clips.

Use `mode: "full"` for the five complete films. The planned request has 20 jobs:
four contiguous 300-frame spans per episode, covering `[0,300)`, `[300,600)`,
`[600,900)` and `[900,1200)`. End values are exclusive. Set `max_parallel: 20`;
the workflow caps this value at 20 and defaults to 8. GitHub's actual available
runner capacity can still limit simultaneous execution. Use
`cancel-in-progress: false` for the full production run so a later push does not
discard useful work.

Run the analytic gate from the repository root:

```bash
python3 tools/preflight.py --request render_request.json
```

Final assembly requires exactly contiguous coverage, matching source hashes and
the same commit for every shard. It verifies transit checksums, decodes and counts
all 1,200 video frames, checks 30 fps, 1080 × 1920, BT.709 and stereo 48 kHz audio,
and performs an audio decode check. Encoded shards are concatenated without
re-encoding their video. A technical pass remains a candidate until image,
motion and story/audio review are complete.

## Recover a failed stage

| Failure | Smallest useful recovery |
|---|---|
| Dependency install or one native shard | Re-run that failed job once on the existing run. Inspect the repeated failure before another attempt. |
| Native pixels complete, encoding or upload failed | Preserve the native archive first. A job rerun repeats that job's rendering; encoding-only recovery needs a deliberate workflow using the verified existing pixels. |
| Final assembly, original audio generation or final upload | Re-run the failed final job. It consumes existing compact shards; it does not render the films again. |
| A visual/source change is required | Make a new commit, inspect new proof output, then render the approved source. Current assembly rejects mixing commits; an old shard cannot be relabeled as new. |

GitHub reruns use the original event's commit and ref, and rerunning a failed job
also reruns jobs that depend on it. Use **Re-run failed jobs** or the specific job
rerun rather than starting the entire workflow again. See
[GitHub's rerun documentation](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs).

`recovery` is not an executable workflow mode in this version; use `proof` or
`full` and the existing-run recovery procedure. Preserve successful artifacts
before superseding a proof run. Native render jobs have a 40-minute limit and
matrix `fail-fast` is disabled. Native dependency installation has a six-minute
overall limit: package transfer gets 150 seconds on the configured mirror, then
one 90-second transfer attempt through the standard Ubuntu archive if the Azure
mirror times out. Completed downloads are retained, and package configuration
runs separately. Each phase logs elapsed time. Proof/final tool installation
retains its five-minute step limit.

## Keep these files

| Artifact | Contents | Requested retention |
|---|---|---:|
| `stickman-source-check-RUN-ATTEMPT` | Source ZIP, request, preflight and environment records | 30 days |
| `stickman-editable-RUN-epNN` | One `.blend` per requested film, plus manifest and renderer receipt | 30 days |
| `stickman-native-RUN-LABEL` | Exact native PNGs, manifest, receipt and any saved scene | 14 days |
| `stickman-encoded-RUN-LABEL` | Compact video shard, range/checksum record and source receipts | 14 days |
| `stickman-native-proof-RUN` | Inspection sheets, native samples and synchronized proof clips when requested | 30 days |
| `stickman-full-native-candidates-RUN` | Five assembled candidates, original WAV scores and assembly receipts | 30 days |

Save the source, all five editable scenes and accepted final videos in permanent
storage before artifact expiry. A renderer receipt identifies engine, Blender
version, sample count, source commit and frame timings; the manifest records each
PNG checksum. Retain both beside recovered pixels so their origin can be checked.
