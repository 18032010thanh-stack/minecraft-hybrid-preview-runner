"""The comparison option must not alter defaults or unrelated render scopes."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest

spec = importlib.util.spec_from_file_location("native_culling_mode", Path(__file__).parents[1] / "tools/native_culling_mode.py")
mode = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mode)


class Voxel:
    def __init__(self, name, cull_solids=True):
        self.name = name
        self.cull_solids = cull_solids
        self.leaf_geometry_policy = "unchanged"


class ControlledCulling(unittest.TestCase):
    def test_absent_mode_preserves_constructor_and_default(self):
        trees = SimpleNamespace(Voxels=Voxel)
        mode.validate_culling_mode(None, 1, "replica", None)
        with mode.culling_override(trees, None):
            self.assertIs(trees.Voxels, Voxel)
            self.assertTrue(trees.Voxels("default").cull_solids)

    def test_on_off_change_only_existing_flag_and_restore_constructor(self):
        trees = SimpleNamespace(Voxels=Voxel)
        for choice, enabled in (("off", False), ("on", True)):
            mode.validate_culling_mode(choice, 6, "replica", 64)
            with mode.culling_override(trees, choice):
                batch = trees.Voxels("same-mesh")
                self.assertEqual((batch.name, batch.cull_solids, batch.leaf_geometry_policy),
                                 ("same-mesh", enabled, "unchanged"))
            self.assertIs(trees.Voxels, Voxel)
        with self.assertRaises(RuntimeError):
            with mode.culling_override(trees, "off"):
                raise RuntimeError("builder failed")
        self.assertIs(trees.Voxels, Voxel)

    def test_wrong_video_scope_samples_and_mode_rejected(self):
        for values in (("off", 1, "replica", 64), ("on", 5, "replica", 64),
                       ("off", 6, "original", 64), ("on", 6, "reference_study", 64),
                       ("off", 6, "replica", None), ("on", 6, "replica", 16),
                       ("invalid", 6, "replica", 64)):
            with self.subTest(values=values), self.assertRaises(ValueError):
                mode.validate_culling_mode(*values)


if __name__ == "__main__":
    unittest.main()
