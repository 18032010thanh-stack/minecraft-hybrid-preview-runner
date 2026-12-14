# Xà đơn 365 ngày — reference recreation

Independent 2D recreation of the user-provided Motivation / Discipline / Obsession reference. Python computes articulated poses from absolute time. Skia rasterizes imported assets, characters, typography, and weather. GitHub Actions exports PNGs and a 1080×1920 / 60fps visual master.

This branch is a separate project. It does not continue an earlier film and does not use the Roblox master package, its source code, or its production rules. The reference creator's original project/code is unavailable; this is newly implemented reconstruction code.

## Current output target

- 2999 global frames: `000000.png` through `002998.png`.
- Source image duration: 49.983333s; final image timestamp49.966667s.
- Final counters:8 /16,458 /66,359.
- Motion and intermediate timing reconstructed from source observations; visual fidelity is assessed from actual render output, not numeric checks alone.

## GitHub render controls

`render_request.json` selects `proof` or `full`. Push on a `xa-don-365-*` branch starts the workflow.

Proof exports eight stills individually and immediately publishes each as an artifact. It then exports a120-frame motion clip. Full mode produces20 frame groups with complete PNG galleries, verifies all2999 frames, and encodes a silent visual master. Each completed group is published before later groups finish.

Source video/audio is not committed. The user-provided audio may be muxed back into the downloaded visual master for private reference review. Rendering remains on GitHub.

```bash
python -m pip install -r requirements-render.txt
python tools/fetch_fonts.py
python render.py --frames '60' --output out/proof
python render.py --start 0 --end 150 --output out/chunk
python tools/assemble.py --frames out/frames --start 0 --end 2999 --output out/visual_master.mp4
```

## Source and credits

See `assets_manifest.json` and `assets/ATTRIBUTION.md`. Props are imported existing artwork, with documented crops/scales/recolors. Rendered frames do not contain embedded frames from the reference video.

**Smartphone icon by Delapouite (game-icons.net), CC BY3.0; cropped and recolored.** Retain this credit when distributing the video/package.

Anton is a comparison font candidate, not a confirmed identification of the source font. No claim of original-author code or frame-exact reconstruction is made.
