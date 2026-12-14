#!/usr/bin/env python3
"""Install the manifest's pinned font when absent, and verify its exact bytes."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import urllib.request


def ensure_font(manifest_path: Path) -> Path:
    manifest_path = manifest_path.resolve()
    project_root = manifest_path.parent
    font = json.loads(manifest_path.read_text(encoding="utf-8"))["font"]
    target = (project_root / font["path"]).resolve()
    if not target.is_relative_to(project_root):
        raise ValueError("Font path must remain inside the project")

    expected_sha = font["sha256"]
    expected_size = font.get("bytes")

    def verify(content: bytes) -> None:
        if expected_size is not None and len(content) != expected_size:
            raise ValueError(f"Font size mismatch: {len(content)} != {expected_size}")
        digest = hashlib.sha256(content).hexdigest()
        if digest != expected_sha:
            raise ValueError(f"Font SHA-256 mismatch: {digest} != {expected_sha}")

    if target.exists():
        verify(target.read_bytes())
        print(f"Font already present and verified: {font['path']}")
        return target

    source_url = font["source"]
    source_commit = font.get("source_commit", "")
    if len(source_commit) != 40 or f"/{source_commit}/" not in source_url:
        raise ValueError("Font source must identify the verified commit in the manifest")

    print(f"Fetching pinned font: {font['path']}", flush=True)
    request = urllib.request.Request(
        source_url,
        headers={"User-Agent": "xa-don-365-font-fetcher"},
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        content = response.read()
    verify(content)

    target.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=target.parent, prefix=f".{target.name}.", suffix=".tmp", delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(content)
        os.replace(temporary_path, target)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    print(f"Font downloaded and verified: {font['path']} ({expected_sha})")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "assets_manifest.json",
    )
    args = parser.parse_args()
    ensure_font(args.manifest)


if __name__ == "__main__":
    main()
