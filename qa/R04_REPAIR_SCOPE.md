# EP05 bounded native repair after full-film QA

R03 source: `2172fb133047ac87e5812f2198e27234f37b8775`; run `49584188237`.

Two actual moving-image findings justify this repair:

- The first child/listener is only clipped at the far-left edge near 13.9 s and excluded by the 14 s close-up. The intended listener beat is not established. Move the entrance earlier, to 10.2–12.7 s, and settle gradually before the existing camera cut.
- At 32.400 to 32.433 s an arriving background spectator switches instantly from a bent walking pose with low hands to standing with raised clapping hands. This is a whole-body transition defect, independently confirmed by two reviewers. Blend the decelerating walk, planted stance, turn and raised hands over the final 0.48 s of each entrance. Blend the child's first clap over 26.6–27.1 s.

Only native EP05 intervals `[300,480)` and `[780,1020)` are rerendered: 420 frames / 14 seconds. Four GitHub jobs cover `[300,420)`, `[420,480)`, `[780,900)`, `[900,1020)`. All bounds are aligned with the original closed 60-frame GOPs.

The original R03 files remain intact. The 780 reused EP05 frames require an exact ordered polygon/color/z/label equivalence check, followed by decoded frame hashes during bitstream-only assembly. The other four films remain unchanged. Audio and the complete shot timeline remain unchanged.

This is a focused repair, not final aesthetic approval. The repaired native motion must be viewed before delivery.
