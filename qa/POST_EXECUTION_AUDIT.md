# Completed native repair and audio mastering

[Post run 49594826669](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49594826669) completed successfully at **23:55:51 ICT on 15 December 2026**. It began at 23:51:58 ICT: **3m 53s of workflow wall time**, including one **3m 49s runner job**. The head-filtered Actions API lists exactly one workflow on post commit `9e30d3193229b64612464a54e7dfc480cb925099`, the dedicated repair/audio workflow. It did not trigger another native image render.

## Verified stages

| Stage | Observed step time | Result |
|---|---:|---|
| Install audio/verification dependencies | 46s | Existing signed Ubuntu sources used successfully |
| Download original native candidates and repair compacts | 4s combined | Both immutable source-run inputs downloaded |
| Compare original and repaired procedural geometry | 118s | All 780 preserved EP05 frames have exactly equal ordered shapes and labels |
| Insert the four native repair spans | 15s | Expected native packet payloads and decoded frame hashes verified for all 1,200 EP05 frames |
| Master original scores and mux five final films | 33s | All five native video streams unchanged by audio mastering |

The complete geometry comparison found 248 frames with changed geometry inside the approved 420-frame replacement region. The other 780 frames were required to be identical, and passed. Replacement bounds remain [300,480) and [780,1020), with zero-based, end-exclusive frame indices. Original audio events and shot timing remain unchanged. EP01–04 retain their original R03 native imagery.

## Final AAC measurements

These are measurements from the completed final encoder run, not the earlier local prototype. All true peaks remain below 0 dBTP.

| Film | Integrated loudness | True peak | Native encoded video preserved by audio mastering |
|---|---:|---:|---|
| EP01 | −16.1 LUFS | −2.0 dBTP | Yes |
| EP02 | −15.8 LUFS | −2.0 dBTP | Yes |
| EP03 | −16.8 LUFS | −1.9 dBTP | Yes |
| EP04 | −16.3 LUFS | −2.2 dBTP | Yes |
| EP05 | −17.0 LUFS | −1.1 dBTP | Yes |

The original PCM scores are retained. Mastering applies the authored +5 dB gain and oversampled limiter, preserving timeline alignment and quiet reaction intervals. Exact video stream hashes, final media profiles, audio sample counts, correlation timing checks, and source/render/post provenance are in each film's master receipt. These numeric checks do not claim subjective audio audition.

## Published artifacts

| Artifact | ID | ZIP bytes | GitHub SHA-256 digest |
|---|---:|---:|---|
| Five mastered films, mastered scores, original-score provenance, and receipts | 16908015167 | 172,560,773 | `ddfc933d0c8f24f995ff6550346825d2ba32c7fc88322336ebf471d6719eb9b6` |
| Geometry, overlay, and mastering audit | 16906771541 | 163,768 | `bf08919cae61924d74955ab4537e5f2b41c3a3ab2ca492cf1ce6bc3d4fa46d1e` |

Both artifacts retain the configured 30-day GitHub lifetime. [POST_EXECUTION_AUDIT.json](POST_EXECUTION_AUDIT.json) records the exact expiration timestamps, all job steps, public metadata sources, structured verifier outputs, and trigger isolation evidence. Actual downloaded ZIP and per-file checksums must be verified by the delivery step; the API digest alone is not a local download verification.

## Provenance

- Native baseline: R03 run `49584188237`, commit `2172fb133047ac87e5812f2198e27234f37b8775`.
- Bounded EP05 native repair: R04 run `49591721553`, commit `b77be4ba7f74a53fa894aa68908d645dda30c287`.
- Geometry, native stream-copy repair, and audio mastering: post run `49594826669`, commit `9e30d3193229b64612464a54e7dfc480cb925099`.
- Native run timing and all 57 source artifacts: [R03_R04_EXECUTION_AUDIT.md](R03_R04_EXECUTION_AUDIT.md).
- Separate repair image/motion review: [EP05_R04_REVIEW.md](EP05_R04_REVIEW.md).

This report contains only public GitHub metadata and selected technical verifier summaries. It contains no signed transport URLs, credentials, or reference media. Final publishing and downloaded-package verification are separate from the workflow success reported here.
