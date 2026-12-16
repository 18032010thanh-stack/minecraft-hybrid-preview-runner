# Preview still performance

Both canary ranges, the complete frame counts and the exact output settings are specified. The handoff archives were extracted and all 13 manifest rows passed SHA-256 and byte-count validation. The seven selected CC0 textures matched the current Git checkout. The D: drive had 8.5 GiB available at preflight.

The selected A board reused eight previous images. Run `49787824577` generated nine B frames in three parallel jobs of three frames each. Each job built its scene once.

| B runner | Frames | Blender render stage |
|---|---|---:|
| Approach | 12, 48, 58 | 57.14 s |
| Drop | 68, 91, 128 | 71.96 s |
| Crossing | 168, 210, 253 | 79.45 s |

Aggregate render work was 208.55 runner-seconds. The longest render stage was 79.45 seconds. These figures exclude queueing, runtime restoration, artifact transfer and visual review. Total wall time and account credits were not measured.
