#!/usr/bin/env python3
"""Resolve a checked-in render request or an explicit workflow input."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

DEFAULT_PROOF_FRAMES = [60, 300, 588, 1590, 2280, 2400, 2886, 2998]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, default=Path("render_request.json"))
    parser.add_argument("--override", default="")
    args = parser.parse_args()
    request = json.loads(args.request.read_text(encoding="utf-8"))
    mode = args.override or request.get("mode")
    if mode not in {"proof", "full"}:
        raise SystemExit("render_request.json mode must be proof or full")
    proof_frames = request.get("proof_frames", DEFAULT_PROOF_FRAMES)
    include_motion = request.get("include_motion", True)
    if (not isinstance(proof_frames, list)
            or any(type(frame) is not int or frame not in DEFAULT_PROOF_FRAMES for frame in proof_frames)
            or len(set(proof_frames)) != len(proof_frames)):
        raise SystemExit("proof_frames must be a unique integer subset of the eight configured proof frames")
    if type(include_motion) is not bool:
        raise SystemExit("include_motion must be a JSON boolean")
    if mode == "proof" and not proof_frames and not include_motion:
        raise SystemExit("Proof request selects no still frames or motion clip")
    result = {"mode": mode, "frame_count": 2999, "fps": 60,
              "proof_frames": proof_frames, "include_motion": include_motion,
              "ranges": [[0, 750], [750, 1500], [1500, 2250], [2250, 2999]]}
    if os.environ.get("GITHUB_OUTPUT"):
        with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
            output.write(f"mode={mode}\n")
            output.write("proof_frames=" + json.dumps(proof_frames, separators=(",", ":")) + "\n")
            output.write(f"include_motion={str(include_motion).lower()}\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
