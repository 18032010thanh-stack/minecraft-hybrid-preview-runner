"""Exercise native input trust boundaries without importing Blender or rendering."""
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("native_overlay", Path(__file__).parents[1] / "tools/native_input_overlay.py")
overlay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(overlay)


class Scene(dict):
    def __init__(self, foreground, drawings=1, missing="[]"):
        super().__init__(drawing_frame=foreground["frame"], drawing_sha256=foreground["source_decoded_sha256"],
                         missing_texture_assets=missing)
        self.objects = [SimpleNamespace(name=f"NativeDrawing_{index:03d}") for index in range(drawings)]


class NativeInputBoundary(unittest.TestCase):
    asset = "assets/textureless/assets/minecraft/textures/block/oak_leaves.png"

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "checkout"
        self.root.mkdir()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.private = Path(self.temp.name) / "verified"
        self.private.mkdir()
        self.asset_bytes = b"authored-test-asset"
        assets = {self.asset: {"path": self.asset, "videos": [1, 5, 6],
                              "bytes": len(self.asset_bytes),
                              "sha256": hashlib.sha256(self.asset_bytes).hexdigest()}}
        patcher = patch.object(overlay, "ASSETS", assets)
        patcher.start()
        self.addCleanup(patcher.stop)

    def geometry(self, frame, source_hash="a" * 64, **extra):
        data = {"schema": "native-drawing-foreground/2", "source_frame": frame, "source_fps": 30,
                "size": [1080, 1920], "raster_planes": False, "minecraft_background_included": False,
                "source_decoded_sha256": source_hash, "mask_pixels": 1,
                "shapes": [{"rgb": [0, 0, 0], "loops": [[[0, 0], [1, 0], [0, 1]]]}]}
        data.update(extra)
        return gzip.compress(json.dumps(data).encode(), mtime=0)

    def bundle(self, files):
        records = []
        for name, raw in files.items():
            target = self.private / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            records.append({"path": name, "size": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
        (self.private / overlay.MANIFEST).write_text(json.dumps({"format": overlay.FORMAT, "files": records}))

    def valid_bundle(self, frame=194):
        self.bundle({overlay.foreground_path(1, frame): self.geometry(frame), self.asset: self.asset_bytes})

    def test_valid_bundle_installs_data_and_validates_builder_layer(self):
        self.valid_bundle()
        result = overlay.prepare_native_inputs(self.root, self.private, 1, [194])
        self.assertEqual(result["files_installed"], 2)
        self.assertTrue(result["private_manifest_rechecked"])
        self.assertFalse((self.root / overlay.MANIFEST).exists())
        self.assertEqual((self.root / self.asset).stat().st_mode & 0o111, 0)
        self.assertEqual(overlay.validate_built_scene(Scene(result["foregrounds"][0]), 1, result["foregrounds"][0]), [])

    def test_tracked_current_override_wins_over_old_private_cache(self):
        self.valid_bundle(94)
        name = overlay.foreground_path(1, 94)
        public = self.root / name
        public.parent.mkdir(parents=True)
        current = self.geometry(94, "b" * 64)
        public.write_bytes(current)
        subprocess.run(["git", "-C", str(self.root), "add", name], check=True)
        result = overlay.prepare_native_inputs(self.root, self.private, 1, [94])
        self.assertEqual(public.read_bytes(), current)
        self.assertEqual(result["foregrounds"][0]["source_decoded_sha256"], "b" * 64)
        self.assertIn(name, result["public_overrides_preserved"])

    def test_missing_requested_foreground_aborts_before_any_copy(self):
        self.valid_bundle(193)
        with self.assertRaisesRegex(ValueError, "Missing requested native foreground"):
            overlay.prepare_native_inputs(self.root, self.private, 1, [194])
        self.assertFalse((self.root / "src").exists())
        self.assertFalse((self.root / "assets").exists())

    def test_unsafe_executable_key_and_unapproved_paths_rejected(self):
        self.valid_bundle()
        manifest_path = self.private / overlay.MANIFEST
        original = json.loads(manifest_path.read_text())
        for name in ("render_native.py", "src/drawn/payload.py", ".git/config", "recipient.key",
                     "recipient.pem", "../escape.json.gz", "/tmp/escape.png",
                     "src/drawn/data/video01/000269.json.gz", "assets/raw_reference.mp4"):
            with self.subTest(path=name):
                self.assertFalse(overlay.allowed_path(name))
                bad = json.loads(json.dumps(original))
                bad["files"][0]["path"] = name
                manifest_path.write_text(json.dumps(bad))
                with self.assertRaisesRegex(ValueError, "unsafe or unapproved"):
                    overlay.prepare_native_inputs(self.root, self.private, 1, [194])
        self.assertFalse((self.root / "src").exists())

    def test_unmanifested_file_and_symlinks_rejected(self):
        self.valid_bundle()
        extra = self.private / overlay.foreground_path(1, 193)
        extra.write_bytes(self.geometry(193))
        with self.assertRaisesRegex(ValueError, "differs from its verified manifest"):
            overlay.prepare_native_inputs(self.root, self.private, 1, [194])
        extra.unlink()
        source_asset = self.private / self.asset
        outside = Path(self.temp.name) / "asset.png"
        outside.write_bytes(self.asset_bytes)
        source_asset.unlink()
        source_asset.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "symlink"):
            overlay.prepare_native_inputs(self.root, self.private, 1, [194])
        source_asset.unlink()
        source_asset.write_bytes(self.asset_bytes)
        (self.root / "src").symlink_to(self.private / "src", target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "symlink"):
            overlay.prepare_native_inputs(self.root, self.private, 1, [194])

    def test_authenticated_but_unapproved_asset_is_rejected(self):
        self.bundle({overlay.foreground_path(1, 194): self.geometry(194), self.asset: b"different artwork"})
        with self.assertRaisesRegex(ValueError, "approved dependency"):
            overlay.prepare_native_inputs(self.root, self.private, 1, [194])
        self.assertFalse((self.root / "src").exists())

    def test_wrong_frame_and_source_plate_metadata_rejected(self):
        for raw in (self.geometry(193), self.geometry(194, raster_planes=True),
                    self.geometry(194, minecraft_background_included=True)):
            self.bundle({overlay.foreground_path(1, 194): raw, self.asset: self.asset_bytes})
            with self.assertRaisesRegex(ValueError, "metadata does not match"):
                overlay.prepare_native_inputs(self.root, self.private, 1, [194])
        self.assertFalse((self.root / "src").exists())

    def test_untracked_conflict_is_not_overwritten(self):
        self.valid_bundle()
        path = self.root / overlay.foreground_path(1, 194)
        path.parent.mkdir(parents=True)
        current = self.geometry(194, "c" * 64)
        path.write_bytes(current)
        with self.assertRaisesRegex(ValueError, "Conflicting untracked"):
            overlay.prepare_native_inputs(self.root, self.private, 1, [194])
        self.assertEqual(path.read_bytes(), current)

    def test_missing_required_asset_and_scene_placeholders_fail_closed(self):
        self.bundle({overlay.foreground_path(1, 194): self.geometry(194)})
        with self.assertRaisesRegex(ValueError, "required asset"):
            overlay.prepare_native_inputs(self.root, self.private, 1, [194])
        foreground = {"frame": 194, "source_decoded_sha256": "a" * 64, "shape_count": 1}
        with self.assertRaisesRegex(ValueError, "omitted native foreground"):
            overlay.validate_built_scene(Scene(foreground, drawings=0), 1, foreground)
        missing = Scene(foreground)
        missing["drawing_frame"] = 193
        with self.assertRaisesRegex(ValueError, "did not load"):
            overlay.validate_built_scene(missing, 1, foreground)
        with self.assertRaisesRegex(ValueError, "undeclared asset fallback"):
            overlay.validate_built_scene(Scene(foreground, missing='["oak_log"]'), 5, foreground)
        self.assertEqual(overlay.validate_built_scene(Scene(foreground, missing='["note_block"]'), 5, foreground), ["note_block"])


if __name__ == "__main__":
    unittest.main()
