# EP05 clap alignment execution audit

[Alignment run 49599630459](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49599630459) completed successfully on commit `44171d89e4ea7be79cdd414462085b5333fbde00`. It moved exactly **17 EP05 clap effects by +0.12 seconds** into the child’s existing hand-contact motion. The original native video stream was preserved, and EP01–04 records and media remained unchanged.

## Actual execution times

| Item | UTC | Asia/Bangkok |
|---|---|---|
| Workflow created | 2026-12-15T17:13:51Z | 2026-12-16 00:13:51 ICT |
| Workflow completed | 2026-12-15T17:15:14Z | 2026-12-16 00:15:14 ICT |
| Runner started | 2026-12-15T17:13:54Z | 2026-12-16 00:13:54 ICT |
| Runner completed | 2026-12-15T17:15:13Z | 2026-12-16 00:15:13 ICT |

**Workflow wall time was 83 seconds; the single runner interval was 79 seconds, with 2 seconds of queue time after job creation.** The alignment helper itself completed in 8.1447 seconds. These figures describe this workflow only, not the complete project or a billing estimate.

| Step | Seconds | Result |
|---|---:|---|
| Set up job | 3 | success |
| Run actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803 | 3 | success |
| Validate the bounded parent master request | 1 | success |
| Install audio and media verification tools | 44 | success |
| Download the completed five-film parent master | 11 | success |
| Align only clap effects and verify untouched native video | 8 | success |
| Preserve alignment audit | 2 | success |
| Publish only the EP05 audio replacement and updated receipts | 4 | success |
| Post Run actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803 | 0 | success |
| Complete job | 0 | success |

The final head-filtered Actions API query confirms one workflow on this commit: the dedicated clap alignment workflow. Neither the original native renderer workflow nor the earlier master workflow ran.

## Event, PCM, and contact proof

- The unchanged original generator reproduced the parent EP05 PCM WAV byte-for-byte.
- The event list retained all 104 events: 17 clap times changed, while the other 87 events and original enumeration order stayed unchanged. The Foley seed for each event therefore stayed the same.
- Raw PCM remained exactly equal outside the moved clap and echo windows, covering 1,545,456 samples per channel. The authored 18.55–21.8-second quiet interval also remained exactly equal.
- Actual child wrist points were captured through the existing native `_spectator` rig without creating a rendered frame. Original wrist-center gaps were 32.12–33.0721 world units, beyond the 11.68-unit contact diameter. Aligned gaps were 7.4825–7.7834, inside contact. All 17 nearest 30 fps frames also passed; the largest gap was 8.5462.
- All 17 corrected clap timing correlations measured **0 samples of lag** after the existing oversampled limiter.

The final encoded video stream SHA-256 before and after alignment is identical:

`f6e032ee20040492af7808201ff508b7c8eac5c548ed9d16668f063e2b700541`

The full 1200-frame decode count passed at 1080 × 1920, 30 fps, 40.0 seconds, limited-range BT.709, H.264/yuv420p. The final soundtrack is stereo 48 kHz AAC with exactly 1,920,000 decoded samples per channel and no additional padding samples. These are media/profile checks, not a subjective listening claim.

## Actual final EP05 audio measurements

| Measurement | GitHub final result |
|---|---:|
| Integrated loudness | −16.9 LUFS |
| Loudness range | 7.0 LU |
| True peak | −1.8 dBTP |

Use these encoded AAC measurements for the final delivery. The local preflight audio check had a slightly different true peak and is not substituted for this result. Original  +5 dB gain and the oversampled −2 dBFS limiter preset remain unchanged.

## Published artifacts

| Artifact | ID | ZIP bytes | SHA-256 |
|---|---:|---:|---|
| stickman-clap-alignment-49599630459 | 16908792477 | 35,314,068 | `a4e21f237307a164d2b18816850226ade0df4b7acbb92546abd4426ce2115dec` |
| stickman-clap-alignment-check-49599630459-1 | 16908812256 | 10,696 | `177148d1381daa1b8adb121e498e893af64232f72acf44de8631b39462b72ce5` |

| Artifact ID | Expiration UTC | Expiration Asia/Bangkok |
|---:|---|---|
| 16908792477 | 2027-01-14T17:15:07Z | 2027-01-15 00:15:07 ICT |
| 16908812256 | 2027-01-14T17:15:05Z | 2027-01-15 00:15:05 ICT |

The small audit ZIP was downloaded and its size and SHA-256 were verified before this report was written. The root delivery step separately verifies the replacement-media ZIP. The replacement artifact contains exactly eight files: EP05 MP4, aligned PCM score and receipt, mastered PCM score, updated EP05 master receipt, updated five-film index, pre-alignment index, and alignment proof. It is applied to the existing verified parent package, retaining the other four films and original-score provenance.

## Provenance and evidence

- Parent master: run 49594826669, artifact 16908015167, commit `9e30d3193229b64612464a54e7dfc480cb925099`.
- Alignment: run 49599630459, job 152739039990, commit `44171d89e4ea7be79cdd414462085b5333fbde00`.
- Parent MASTER_INDEX SHA-256: `002d2a13e81bb92c7cb7819941cba258163979f8477a7d1d41e8bd0b60487c50`.
- Alignment helper SHA-256: `0a4acf95b52808af1c3c8654fa97bbf5f8a67a3f3a031952250f4142d1f867cc`.
- Final EP05 MP4 SHA-256: `8304a7a36dd497665c1e6c2b77bf36a5ea4272b59847646c823d1305a2070b69`.
- [CLAP_ALIGNMENT_EXECUTION_AUDIT.json](CLAP_ALIGNMENT_EXECUTION_AUDIT.json) contains complete public job/step timestamps, artifact metadata, source endpoints, actual contact/timing measurements, and proof/receipt digests.

The updated master context retains both the original post run/commit and the latest alignment run/commit. No signed download URLs, credentials, reference media, or new native imagery are included in this audit.
