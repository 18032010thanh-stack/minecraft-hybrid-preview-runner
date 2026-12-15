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
| Final EP05 clap alignment or its upload | Re-run the failed `align` job in the dedicated clap-alignment workflow. It consumes the pinned completed parent master and regenerates only the EP05 audio replacement and its receipts. See the recovery procedure below. |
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
| `stickman-audio-mastered-RUN` | Five mastered MP4s, original/master WAVs and exact image-preservation proofs | 30 days |
| `stickman-audio-master-check-RUN-ATTEMPT` | Geometry equivalence, overlay and audio verification logs/receipts | 30 days |
| `stickman-clap-alignment-RUN` | EP05 audio-aligned MP4, aligned/master WAVs, updated index/receipt and alignment proof | 30 days |
| `stickman-clap-alignment-check-RUN-ATTEMPT` | Exact alignment request, workflow context, log and available proof/receipt | 30 days |

Save the source, all five editable scenes and accepted final videos in permanent
storage before artifact expiry. A renderer receipt identifies engine, Blender
version, sample count, source commit and frame timings; the manifest records each
PNG checksum. Retain both beside recovered pixels so their origin can be checked.

## Exact bounded repair used for the delivery

R03 rendered the complete five-film source at
`2172fb133047ac87e5812f2198e27234f37b8775`, run `49584188237`.
Full-film review found an insufficiently established listener and an abrupt
background walk-to-clap transition in EP05. R04 source
`b77be4ba7f74a53fa894aa68908d645dda30c287`, run `49591721553`, changes only that
episode's `[10,16)` and `[26,34)` second spans. It does not alter the sound-event
or shot timeline.

`delivery_tools/verify_ep05_equivalence.py` evaluates the original checkpoint and
the repaired episode at all 1,200 frame positions. It rejects any geometry,
color, depth or label change outside the explicitly replaced 420 frames.
`delivery_tools/overlay_native.py` then verifies all 780 retained decoded frames
against R03 and all 420 replacement frames against R04, checks encoded packet
identity and copies the streams without image reencoding. The original normal
full assembler still rejects mixed commits. The separate repair path requires
its independent source, geometry and pixel proofs and records both origins.

`delivery_tools/master_audio.py` masters the original PCM WAVs, verifies sample
timing and silence windows, replaces the AAC soundtrack and proves the encoded
video stream is unchanged. The final MASTER_INDEX and per-film receipts retain
both render commits/runs, the post-production commit/run, source hashes, image
proofs, actual AAC loudness and true peak. Numerical audio checks do not certify
subjective musical or mix quality.

The checked full request is preserved in `checkpoints/R03/render_request.json`.
For a new complete render of the currently edited source, copy that request to
the active `render_request.json`, give the request an appropriate new revision
label and run preflight before committing. That intentionally starts a new full
five-film render. The active R04 request instead selects only the four bounded
EP05 motion spans.

The post workflow can consume the retained compact artifacts while they remain
available. After their expiry, the included source, five editable scenes, audio
generator and full request permit new native rendering; the expired artifact
URLs themselves cannot restore deleted bytes. Final videos and the editable
recovery archive are separately saved in Library.

## Recover the final EP05 clap alignment

The episode source and embedded `.blend` retain the **original `AUDIO` schedule**.
The final EP05 soundtrack is produced by the separate
[alignment helper](delivery_tools/align_ep05_audio.py): it moves the onset of
exactly **17 clap effects later by 0.12 seconds each**, leaving the other 87 of
104 authored events unchanged. It does not change the animation, episode source,
original audio generator or original WAV. Running `tools/audio.py` directly
therefore reproduces the original score; run the alignment stage to recover the
delivered correction.

[clap_alignment_request.json](clap_alignment_request.json) is authoritative for
the parent master run, commit, artifact ID/name and archive checksum, parent
`MASTER_INDEX.json` checksum, generator/master-helper hashes, approved event
counts, shift and mastering preset. The dedicated
[workflow](.github/workflows/stickman_clap_alignment.yml) validates that bounded
request and downloads the explicit parent artifact with digest mismatch treated
as an error. The actual alignment commit and run are written to
`ALIGNMENT_WORKFLOW_CONTEXT.json` and the alignment proof's `context`; do not
substitute the parent run or invent a new identifier in a receipt.

### Reproduce from the pinned parent master

1. Preserve the completed parent master artifact named in the request, including
   all five MP4s, original and mastered WAVs, `source_provenance`, per-film master
   receipts and `MASTER_INDEX.json`, or reconstruct that directory from the two
   delivered ZIPs using the offline procedure below. When recovering from the
   original downloaded parent ZIP,
   compare its SHA-256 with `parent_artifact_sha256` before extraction. Keep this
   parent directory unchanged. The helper independently verifies the index,
   receipts, MP4s, original WAVs and mastered WAVs against the pinned hashes.
2. Use the supplied source version containing the alignment helper and request.
   Python 3, NumPy and FFmpeg/ffprobe are required. The helper verifies the
   original generator and mastering-helper hashes, plus the frozen EP05, art and
   rig source hashes recorded by the parent master. A mismatch requires finding
   the matching preserved source; changing the expected checksum would break
   the recovery chain.
3. Run from the repository root, using a separate, empty output directory
   outside the parent input directory:

   ```bash
   python3 delivery_tools/align_ep05_audio.py \
     --input /path/to/pinned-parent-master \
     --request clap_alignment_request.json \
     --out /path/to/new-empty-alignment-output
   ```

4. Retain the complete output and `EP05_CLAP_ALIGNMENT_PROOF.json`. A successful
   run records `PASS_EP05_CLAP_AUDIO_ALIGNMENT`, exactly 17 changed clap events,
   87 unchanged events, matching native-video stream hashes, and the actual
   validation results. Preserve the workflow audit artifact as well when using
   GitHub Actions. Numerical verification and contact checks do not establish a
   subjective listening pass.
5. Build the final delivery with the unchanged EP01–04 files from the parent
   master and the EP05 replacement MP4/mastered WAV, revised EP05 receipt and
   updated `MASTER_INDEX.json` from the alignment output. Retain the original
   EP05 WAV and the pre-alignment index for provenance. The patch does not carry
   duplicate EP01–04 videos; its five-film index preserves their parent records
   exactly.

### Offline recovery from the two delivered ZIPs

The source/recovery archive contains the three historical EP05 files under
`mastering/source_provenance/pre_alignment_ep05/` with their original names:

- `EP05_KEEP_THE_BEAT_1080P30.mp4`
- `EP05_MASTERED_SCORE.wav`
- `EP05_MASTER_RECEIPT.json`

These are the **pre-alignment** versions required by the pinned-parent checks.
The playable five-film video ZIP contains the corrected final EP05 instead.
`mastering/PRE_ALIGNMENT_MASTER_INDEX.json` preserves the exact parent index.
Together with the unchanged EP01–04 files and the original scores in the
mastering tree, these items permit recovery without retaining a duplicate whole
parent-artifact ZIP.

Extract `STICKMAN_5_FILMS_SOURCE_EDITABLE_RECOVERY.zip` and
`STICKMAN_5_FILMS_VIDEOS_AND_PREVIEWS.zip` into separate directories. The source
archive's `SOURCE_MANIFEST.json` records the individual recovery-file hashes;
the delivery manifest records the ZIP hashes. To reconstruct the parent, use a
new folder and perform these copies in order:

```bash
mkdir -p /path/to/pinned-parent
cp -a /path/to/source-package/mastering/. /path/to/pinned-parent/
cp /path/to/video-package/EP??_*.mp4 /path/to/pinned-parent/
cp /path/to/pinned-parent/source_provenance/pre_alignment_ep05/EP05_KEEP_THE_BEAT_1080P30.mp4 /path/to/pinned-parent/
cp /path/to/pinned-parent/source_provenance/pre_alignment_ep05/EP05_MASTERED_SCORE.wav /path/to/pinned-parent/
cp /path/to/pinned-parent/source_provenance/pre_alignment_ep05/EP05_MASTER_RECEIPT.json /path/to/pinned-parent/
cp /path/to/pinned-parent/PRE_ALIGNMENT_MASTER_INDEX.json /path/to/pinned-parent/MASTER_INDEX.json
```

The last four copies intentionally replace the corrected EP05 movie, corrected
mastered WAV, corrected receipt and updated index **only in the recovery folder**.
Keep the extracted delivery files unchanged. Replace the root `MASTER_INDEX.json`
directly; do not create another nested file with that name. The helper requires
exactly one `MASTER_INDEX.json` anywhere below its input folder.

Before running the audio helper, verify the reconstructed parent against the
authoritative request and its restored index:

```bash
python3 - /path/to/pinned-parent /path/to/source-package/source/clap_alignment_request.json <<'PY'
import hashlib, json, sys
from pathlib import Path

base, request_path = map(Path, sys.argv[1:])
request = json.loads(request_path.read_text())

def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()

index_path = base / 'MASTER_INDEX.json'
assert list(base.rglob('MASTER_INDEX.json')) == [index_path]
assert sha(index_path) == request['parent_index_sha256']
index = json.loads(index_path.read_text())
assert str(index['context']['post_run_id']) == str(request['parent_run_id'])
assert index['context']['post_source_commit'] == request['parent_commit']
for film in index['episodes']:
    assert sha(base / film['filename']) == film['sha256']
    assert sha(base / film['mastered_wav']) == film['mastered_wav_sha256']
    original = base / film['preserved_original_wav']
    assert sha(original) == film['original_wav_sha256']
    assert sha(original.with_suffix('.audio.json')) == film['original_audio_receipt_sha256']
    receipt = base / ('EP' + film['episode'] + '_MASTER_RECEIPT.json')
    assert json.loads(receipt.read_text()) == film
print('Pinned parent index, films, scores and receipts match.')
PY
```

Then invoke the preserved helper from the extracted source archive. Use another
new empty directory for its output:

```bash
python3 /path/to/source-package/source/delivery_tools/align_ep05_audio.py \
  --input /path/to/pinned-parent \
  --request /path/to/source-package/source/clap_alignment_request.json \
  --out /path/to/new-empty-alignment-output
```

This reconstructed folder restores the pinned **file payloads**, not the original
ZIP container bytes. The archived request's `parent_artifact_sha256` applies to
the original downloaded artifact ZIP; a newly zipped recovery folder will have
its own archive checksum. The helper verifies the restored index and file
identities before generation.

The helper first reproduces the parent's original EP05 PCM WAV byte for byte.
It then adjusts clap times through a temporary in-memory adapter while retaining
the normalized event enumeration order. The Foley seed remains
`701000 + 10000 * 5 + original_event_index`; the shifted list is deliberately not
resorted. This retains each event's original sound variation rather than assigning
new random seeds. The adapter is restored after generation, and the helper checks
that `ep05.AUDIO` and `tools/audio.py` were not modified.

The raw aligned PCM must match the original outside the moved clap/echo windows,
and authored quiet windows must remain exactly unchanged. The helper checks the
clap onset against the existing child spectator's actual wrist targets and the
nearest native frame. It then reapplies the requested **+5 dB gain and −2 dBFS
limiter ceiling**, verifies timing against the aligned PCM, and encodes the new
AAC soundtrack. Those raw-PCM checks do not claim that the remastered AAC audio is
byte-identical outside the moved events.

### Alignment outputs and image preservation

| Output | Purpose |
|---|---|
| `EP05_KEEP_THE_BEAT_1080P30.mp4` | EP05 with corrected clap timing; its encoded native video stream is copied unchanged. |
| `EP05_ALIGNED_SCORE.wav` and `EP05_ALIGNED_SCORE.audio.json` | Regenerated PCM before mastering, with the corrected event schedule and adapter provenance. |
| `EP05_MASTERED_SCORE.wav` and `EP05_MASTER_RECEIPT.json` | Corrected mastered score and updated final media/audio measurements. |
| `MASTER_INDEX.json` and `PRE_ALIGNMENT_MASTER_INDEX.json` | Updated five-film records and the exact preserved parent index. |
| `EP05_CLAP_ALIGNMENT_PROOF.json` | Parent identity, event/seed scope, PCM comparisons, hand-contact checks, timing and video-preservation evidence. |

This stage copies the video with `-c:v copy` and requires the before/after encoded
video-stream SHA-256 values to match. It performs no image rendering or image
reencoding. The R03/R04 native-render provenance described above remains intact;
the new MP4 file checksum reflects its changed audio/container.

Existing preview JPEGs remain valid when that unchanged-video proof passes.
Keep their export receipt's **actually observed** input MP4 and master-index
hashes. Record a separate mapping from the pre-alignment MP4 SHA-256 to the
aligned MP4 SHA-256 with their common native-video stream hash; do not relabel
the earlier receipt or re-export the images for an audio-only correction.

For a failed alignment stage, rerun the existing workflow's failed `align` job
with its original request, or rerun the command into a new empty output directory
after preserving the failure audit. This recovery does not require another native
render or a five-film assembly. The workflow's push trigger is scoped to its own
workflow file, alignment helper and request on the production branch; it has no
separate `workflow_dispatch` mode. Preserve either the pinned parent payload or
both delivered ZIPs with the historical EP05 recovery files, plus the alignment
proofs, before artifact expiry. An expired artifact ID cannot recover deleted
bytes. The offline procedure restores the original file payloads from preserved
copies; a newly rendered or newly mastered film has its own provenance rather
than inheriting the old parent checksums.
