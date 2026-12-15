# EP03 / EP04 — R02 native visual review

## Result and scope

The nine supplied R02 native stills confirm the bounded support, occlusion, wall, shadow and typography fixes described below. No new major defect was found in these nine images. This is a focused still review, not a final full-video or integrated-audio approval.

Evidence comes from the actual 1080 × 1920 PNGs in `analysis/r02_stills/ep03/` and `analysis/r02_stills/ep04/`, opened individually through the image-view tool. The accompanying receipts record Blender 4.0.2, Cycles, 16 samples, 30 FPS, native GitHub run `49582614856`, source commit `c926a6f4d3067f944bdf6c3b3f3c2b53dfd30428`.

That R02 commit precedes the later EP04 rider-hip/knee correction. Consequently, R02 frame 800 verifies the ground-shadow correction but cannot verify the new knee clearance. The later correction remains a required check in the full EP04 native frames 600–899 chunk.

## Image-by-image observations

| Episode / frame | Time | Actual observation | Review conclusion |
| --- | ---: | --- | --- |
| EP03 F0030 | 1.000 s | The opening clay form visibly rests on the wheel plate. The working hands and seated body remain readable. Wall panels cover the entire upper viewport and the lamp cable continues beyond the top edge. | The opening support gap, wall strip and detached-cable findings are resolved in this witness. |
| EP03 F0520 | 17.333 s | The broad forming bowl meets the plate, with a narrow contact shadow rather than a visible open gap. There are no loose triangular fragments hanging between bowl and wheel. The potter's right knee remains left of the pedestal. | Reformed-bowl support and fragment occlusion are visually coherent in the joining shot. |
| EP03 F0957 | 31.900 s | The visitor holds the flower high, with its visible stem above the bowl mouth during the carry phase. The raised hand, flower and visitor head have distinct readable silhouettes. Bowl support remains continuous. | This witness supports the new lift–carry–lower path and confirms the carrying pose; it does not establish the complete path's playback cadence. |
| EP03 F1000 | 33.333 s | The flower is inside the bowl. Its submerged stem does not continue down the bowl's front. The front rim supplies occlusion at the insertion point. Both characters remain fully visible with planted feet. | Insertion occlusion is corrected without losing the flower or the hand-to-flower action. |
| EP03 F1170 | 39.000 s | The flower remains in the finished bowl after release. No lower stem is drawn across the bowl face. Bowl, wheel and pedestal read as one supported arrangement. Both actors and the final text fit the wide composition; the wall/cable remain continuous. | Final payoff support, flower occlusion and wide-room framing pass this still check. |
| EP04 F0190 | 6.333 s | One TRAM label sits inside the actual stop sign. No extra floating duplicate appears in the sky. The spilled apple, notebook and coin remain identifiable between the two actors. | Shared text clipping fixes the reported label spill in this witness. |
| EP04 F0800 | 26.667 s | The rider's oval shadow lies on the pavement beneath the scooter, even with both feet above the pavement. The rider remains in the old deeply bent knee pose; its knee approaches/crosses the stem in this pre-correction source. | Ground-shadow fix confirmed. The image is explicitly not evidence for the later knee correction. |
| EP04 F1000 | 33.333 s | The courier's legs, feet and resting hand are fully visible left of the kiosk's foreground wall. The recipient and plant occupy the window; the recipient's lower body is correctly hidden by the counter. No extra floating TRAM label appears. | Courier root shift resolves the former wall-mask clipping while retaining the fixed delivery target. |
| EP04 F1170 | 39.000 s | Both exterior characters' legs and feet are fully visible and separate from the kiosk wall. The delivered plant rests at the window beside the empty pot. Warm interior light and the final title remain readable. | Aftermath framing and the wall-mask correction pass this witness. |

## R01 motion evidence that led to the last bounded fix

Before this R02 still review, both supplied 2.8-second native motion clips were inspected through Video Tool at 10 FPS across the full clip windows. The clips are 1080 × 1920 at 30 FPS and contain no audio.

| Clip | Original interval | Observed motion evidence |
| --- | --- | --- |
| `analysis/r01_motion/ep03/chunk.mp4` | 7.2–10.0 s | Hands trace the tall vessel before failure. First chips are visible by 8.3 s; the wrists release and the torso withdraws as the form compresses through 9.1 s. Feet and stool support remain stable. The recoil holds from about 9.3 s. The support/fragment gaps match the subsequently corrected still findings. No additional motion correction was required in this window. |
| `analysis/r01_motion/ep04/chunk.mp4` | 22.5–25.3 s | Both wrists remain attached to the handlebars, the deck foot stays on the deck, and the pushing foot alternates a ground stance with a lifted recovery. The companion changes into a readable walk as the scooter advances. During recovery around 24.0–24.1 s and 25.0–25.1 s, the bent front knee visibly crosses the scooter stem. This actual image defect, rather than a general preference for a different stance, motivated the later hip correction. |

Video Tool source references were `sediment://file_00000000de3082118844ab4d20a8e1c2` for EP03 and `sediment://file_000000006fa882a78f113dda3b23ff41` for EP04. These observations establish sampled temporal behavior; they do not constitute an integrated audio or final-speed playback pass.

## Later EP04 correction: source verified, native recheck pending

The acceptance pose now rises smoothly to hip height 159 from 21.2–22.3 s. During travel, the rider rises over the supporting deck leg as the pushing foot recovers, then lowers for the next push. Braking settles at hip height 160. The fixed ankle targets, grip targets, scooter displacement, companion timing and story cuts are unchanged. Only the rider's hip-height curve changes over 21.2–29.7 s.

A focused analytical sweep at 300 FPS over 2,550 samples found:

- Zero reachable-endpoint clamps.
- Exact grip contact after 22.3 s. During the final declared acceptance transition just before 22.3 s, the maximum target difference is 0.076 world units.
- The knee's outer edge stays at or behind x = −6.49 relative to the stem centre. The stem's left border is x = −4, giving at least 2.49 world units of separation in the swept interval. The old knee outline reached x = +13.79 beyond the same centre.
- Focused frame geometry builds complete at 22.3, 24.1, 26.667 and 29.6 s. No local production raster render was used.

These are source/geometry results. Native motion must confirm that the corrected silhouette and the upward weight transfer read properly. Check the actual EP04 full chunk covering frames 600–899, especially 24.1 s, 26.667 s and 27.9 s. No additional standalone render workflow is requested unless that review exposes a major unresolved issue.

## Remaining final-review limits

- The R02 still set verifies specific repaired frames, not every intervening pose, prop transfer or shot boundary.
- The complete flower insertion path, scooter unfolding, pickup/deposit actions and final handoffs still need assessment within the full native episode sequence. Their analytic contacts and selected stills are supporting evidence only.
- The EP04 knee correction is absent from this R02 commit and must be checked in the later full native render.
- No audio was present in the R01 raw clips; final music, sound effects, synchronization and full-story pacing have not been approved by this review.
- Source files remain frozen after the bounded knee correction. This review proposes no additional optional polish changes.
