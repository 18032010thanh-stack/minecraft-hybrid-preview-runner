"""Admission prevents the previous no-input fanout before workers start."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("request_validator", Path(__file__).parents[1] / "tools" / "validate_render_request.py")
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)

class RequestAdmission(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / "control/staged_inputs/v04.json"
        self.path.parent.mkdir(parents=True)
        self.descriptor = {
            "format": "minecraft-private-input-staged-v1",
            "repository": "lufyffq/T-m-t-i-nguy-n-x-n",
            "branch": "minecraft-hybrid-11-20261215",
            "task_ids": ["v04-canary"],
            "ciphertext_bytes": 64,
            "chunks": [{"git_blob_sha1": "a" * 40, "sha256": "b" * 64, "bytes": 64}],
        }
        self.path.write_text(json.dumps(self.descriptor))
        self.request = {"authorized": True, "maximum_parallel_jobs": 1,
            "estimated_new_artifact_bytes": 1000, "max_new_artifact_bytes": 2000,
            "tasks": [{"task_id": "v04-canary", "video": "video04", "scope": "replica",
            "renderer": "vectors", "input_mode": "private_ephemeral", "save_blend": True,
            "frames": "0,108,228", "staged_manifest": "control/staged_inputs/v04.json"}]}
        self.project = {"required_final_videos": 12, "videos": [{"frames": 300} for _ in range(6)]}

    def test_prepared_task_is_admitted(self):
        self.assertEqual(len(validator.validate(self.request, self.project, self.root)), 1)

    def test_old_unstaged_request_rejected(self):
        del self.request["tasks"][0]["staged_manifest"]
        with self.assertRaisesRegex(AssertionError, "must be staged"):
            validator.validate(self.request, self.project, self.root)

    def test_culling_benchmark_requires_matching_native_video_and_samples(self):
        request = copy.deepcopy(self.request)
        task = request['tasks'][0]
        task.update(video='video06', renderer='native', input_mode='public_sources', frames='180', samples=64, solid_face_culling='off')
        task.pop('staged_manifest')
        self.assertEqual(len(validator.validate(request, self.project, self.root)), 1)
        for field, value in [('video', 'video05'), ('samples', 32), ('renderer', 'vectors'), ('solid_face_culling', 'auto')]:
            bad = copy.deepcopy(request)
            bad['tasks'][0][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(AssertionError):
                validator.validate(bad, self.project, self.root)
        task.pop('samples')
        with self.assertRaisesRegex(AssertionError, 'explicit 64'):
            validator.validate(request, self.project, self.root)

    def test_missing_descriptor_and_wrong_task_rejected(self):
        self.path.unlink()
        with self.assertRaises(AssertionError):
            validator.validate(self.request, self.project, self.root)
        self.descriptor["task_ids"] = ["different-task"]
        self.path.write_text(json.dumps(self.descriptor))
        with self.assertRaises(AssertionError):
            validator.validate(self.request, self.project, self.root)

    def test_traversal_absolute_and_symlink_escape_rejected(self):
        for value in ("../v04.json", "/tmp/v04.json", "control/staged_inputs/../../../v04.json"):
            with self.subTest(value=value):
                request = copy.deepcopy(self.request)
                request["tasks"][0]["staged_manifest"] = value
                with self.assertRaises(AssertionError):
                    validator.validate(request, self.project, self.root)
        outside = self.root / "outside.json"
        outside.write_text(json.dumps(self.descriptor))
        self.path.unlink()
        self.path.symlink_to(outside)
        with self.assertRaises(AssertionError):
            validator.validate(self.request, self.project, self.root)

    def test_wrong_project_descriptor_and_empty_payload_rejected(self):
        for field, value in (("repository", "other/repo"), ("branch", "main"),
                             ("format", "unrecognized"), ("ciphertext_bytes", 0),
                             ("ciphertext_bytes", 600000001), ("chunks", [])):
            with self.subTest(field=field):
                d = copy.deepcopy(self.descriptor)
                d[field] = value
                self.path.write_text(json.dumps(d))
                with self.assertRaises(AssertionError):
                    validator.validate(self.request, self.project, self.root)

if __name__ == "__main__":
    unittest.main()
