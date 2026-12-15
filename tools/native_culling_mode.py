"""Explicit V06 comparison switch; absent mode preserves the production default."""
from contextlib import contextmanager


def validate_culling_mode(mode, video, scope, samples):
    if mode is None:
        return
    if mode not in ("on", "off") or video != 6 or scope != "replica" or samples != 64:
        raise ValueError("Explicit solid-face comparison requires native video06 replica and --samples 64")


@contextmanager
def culling_override(trees, mode):
    """Change only the existing constructor flag during scene construction."""
    if mode is None:
        yield
        return
    if mode not in ("on", "off"):
        raise ValueError("Unknown solid-face culling comparison mode")
    original = trees.Voxels

    class ComparisonVoxels(original):
        def __init__(self, name, cull_solids=True):
            super().__init__(name, cull_solids=mode == "on")

    try:
        trees.Voxels = ComparisonVoxels
        yield
    finally:
        trees.Voxels = original
