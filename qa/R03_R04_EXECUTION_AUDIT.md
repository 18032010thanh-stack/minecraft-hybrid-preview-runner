# R03/R04 native execution and artifact audit

All **24 native render jobs completed successfully**: 20 baseline jobs produced 6,000 frames and four bounded EP05 repair jobs produced another 420 frames. The final five-film timeline remains 6,000 frames; the repaired 420 frames replace baseline frames rather than extend the films. Each film is 40 seconds, 1,200 frames, 1080 × 1920 at 30 fps. All 24 receipts identify Cycles at 16 samples.

## Execution scope and timing

Times below use Asia/Bangkok (ICT, UTC+7); the JSON preserves original UTC timestamps. Runner time sums overlapping jobs. It is not elapsed project time or a billing estimate.

| Run | Native result | Workflow result | Created → completed (ICT) | Workflow wall | Summed runner time | Peak native jobs |
|---|---:|---|---|---:|---:|---:|
| [R03](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237) | 20/20 succeeded | success | 2026-12-15 23:03:51 ICT → 2026-12-15 23:35:44 ICT | 31m 53s | 7h 33m 08s | 20 |
| [R04](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49591721553) | 4/4 succeeded | failure | 2026-12-15 23:37:53 ICT → 2026-12-15 23:47:39 ICT | 9m 46s | 31m 20s | 4 |

R03 and R04 together occupied **8h 04m 28s of summed runner intervals**, spread across two workflows whose combined wall time was **41m 39s**. The observed window from the start of R03 to the end of R04 was **43m 48s**, including a 2m 09s gap between runs. That gap is not evidence of inactivity: review and preparation outside these workflows are not measured. Earlier proof runs and the later overlay/audio master workflow are excluded.

## Native processing measurements

The narrower Blender render timing comes from the native receipts. The workflow render step also includes geometry construction, Blender startup, exact atlas cropping, and manifest work. These quantities should not be substituted for one another.

| Run | Frames | Queue per native job | Dependency install per native job | Sum of native runner intervals | Native jobs occupied wall span | Sum of Blender batch rendering | Weighted rendering seconds/frame |
|---|---:|---:|---:|---:|---:|---:|---:|
| R03 | 6,000 | 3–4s | 26–68s | 7h 31m 17s | 29m 50s | 6h 44m 48s | 4.048 |
| R04 | 420 | 2–3s | 35–46s | 30m 36s | 8m 54s | 24m 51s | 3.550 |

Queue is the interval from a job being created to its runner starting. It excludes time waiting for the preceding preflight job. All native jobs in these two runs succeeded on their first attempt; the artifact inventory and timing report use complete final `filter=all` job listings. Frame mixes differ between the baseline and repair runs, so their averages are not a controlled renderer speed comparison.

## R04 auxiliary collector failure

[R04 proof collector job 152717987980](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49591721553/job/152717987980) failed during its dependency installation, before it downloaded or assembled inspection artifacts. At 16:47:36 UTC, `apt update` received HTTP 403 for Microsoft’s unrelated Ubuntu 24.04 repository metadata, and exited with code 100. The four native jobs had already rendered, encoded, and uploaded all requested repair spans.

Consequently, the R04 workflow badge is `failure`, while its four native render jobs and their artifacts are successful. No native render was repeated to address that collector failure. The separate post workflow uses the runner’s existing signed Ubuntu sources for its apt invocation; package signature verification remains enabled.

## Native job and compact inventory

Frame intervals are zero-based and end-exclusive. Each compact includes its video, native manifest, render receipt, and chunk receipt. All 24 compact receipt sets are present locally; archive digests, byte sizes, retention timestamps, and the corresponding native PNG archive IDs are retained in the JSON inventory.

| Run | Episode | Frames | Native job | Compact artifact | Native PNG artifact |
|---|---|---:|---:|---:|---:|
| R03 | EP01 | [0, 300) | [152684001499](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001499) | 16902704798 | 16903567093 |
| R03 | EP01 | [300, 600) | [152684001639](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001639) | 16904121001 | 16903116359 |
| R03 | EP01 | [600, 900) | [152684001680](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001680) | 16903977546 | 16903379335 |
| R03 | EP01 | [900, 1200) | [152684001579](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001579) | 16905216439 | 16905256381 |
| R03 | EP02 | [0, 300) | [152684001683](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001683) | 16903213007 | 16904447180 |
| R03 | EP02 | [300, 600) | [152684001798](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001798) | 16904600471 | 16904505598 |
| R03 | EP02 | [600, 900) | [152684001842](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001842) | 16902713738 | 16902733755 |
| R03 | EP02 | [900, 1200) | [152684001764](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001764) | 16904451328 | 16903531229 |
| R03 | EP03 | [0, 300) | [152684001790](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001790) | 16902903131 | 16903832602 |
| R03 | EP03 | [300, 600) | [152684001677](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001677) | 16905360355 | 16905285722 |
| R03 | EP03 | [600, 900) | [152684001762](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001762) | 16904258754 | 16903112986 |
| R03 | EP03 | [900, 1200) | [152684001840](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001840) | 16902693693 | 16903236317 |
| R03 | EP04 | [0, 300) | [152684001674](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001674) | 16904261031 | 16904696323 |
| R03 | EP04 | [300, 600) | [152684001731](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001731) | 16904576379 | 16903136429 |
| R03 | EP04 | [600, 900) | [152684001930](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001930) | 16903511340 | 16903827108 |
| R03 | EP04 | [900, 1200) | [152684001910](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001910) | 16904405705 | 16905250081 |
| R03 | EP05 | [0, 300) | [152684001906](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001906) | 16902554144 | 16904791157 |
| R03 | EP05 | [300, 600) | [152684001887](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001887) | 16903271424 | 16904116157 |
| R03 | EP05 | [600, 900) | [152684001835](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001835) | 16904635628 | 16904650668 |
| R03 | EP05 | [900, 1200) | [152684001911](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49584188237/job/152684001911) | 16904062114 | 16904086243 |
| R04 | EP05 | [300, 420) | [152710867157](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49591721553/job/152710867157) | 16904449387 | 16904279551 |
| R04 | EP05 | [420, 480) | [152710867222](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49591721553/job/152710867222) | 16904979954 | 16903209595 |
| R04 | EP05 | [780, 900) | [152710867091](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49591721553/job/152710867091) | 16905956829 | 16903834596 |
| R04 | EP05 | [900, 1020) | [152710867234](https://github.com/lufyffq/T-m-t-i-nguy-n-x-n/actions/runs/49591721553/job/152710867234) | 16906196025 | 16906795184 |

## Retained delivery and editing inputs

| Purpose | Run | Artifact ID |
|---|---|---:|
| Original five-film native assembly and original scores | R03 | 16903354772 |
| Editable EP01 | R03 | 16903661962 |
| Editable EP02 | R03 | 16904588359 |
| Editable EP03 | R03 | 16903422810 |
| Editable EP04 | R03 | 16903041671 |
| Repaired editable EP05 | R04 | 16904494322 |

R03 retained 47 artifacts: 20 native PNG archives, 20 compact videos with receipts, five editable scenes, one source/preflight package, and one complete native candidate package. R04 retained 10 artifacts: four native PNG archives, four compact videos with receipts, one repaired editable scene, and one source/preflight package. R03’s earlier EP05 editable remains an auditable baseline; the R04 editable is the current repaired source. Native and compact artifacts expire after 14 days; source, editable, and complete candidate artifacts expire after 30 days. Exact expiration timestamps are in the inventory; these GitHub retention windows are separate from any Library delivery copies.

## Source and evidence

- R03 source commit: `2172fb133047ac87e5812f2198e27234f37b8775`.
- R04 repair source commit: `b77be4ba7f74a53fa894aa68908d645dda30c287`.
- [R03_R04_EXECUTION_AUDIT.json](R03_R04_EXECUTION_AUDIT.json): complete job timestamps, queue and phase metrics, all 24 receipt digests, and measurement limits.
- [R03_R04_ARTIFACT_INVENTORY.json](R03_R04_ARTIFACT_INVENTORY.json): all 57 public artifact records, GitHub digests, sizes, and expiry timestamps.
- [EP05_R04_REVIEW.md](EP05_R04_REVIEW.md): separate sampled native visual review of the repaired child entrance and crowd continuity.

This audit contains public GitHub metadata and receipt summaries only. It does not contain signed transport URLs, credentials, or borrowed reference media. A successful render is technical evidence; episode review, exact geometry/decoded-frame equivalence, and final audio/assembly checks are recorded separately.
