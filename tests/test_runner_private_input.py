"""Challenge binding and transport limits; no GitHub credentials or network."""
import copy
import importlib.util
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).parents[1] / "tools"))
import runner_private_input as receiver


class InputManifest(unittest.TestCase):
    def setUp(self):
        self.challenge = {"repository": receiver.REPOSITORY, "branch": receiver.BRANCH, "run_id": "123", "task_id": "video02_canary", "source_commit": "a" * 40, "nonce": "b" * 64, "certificate_sha256": "c" * 64}
        self.manifest = {**self.challenge, "format": receiver.DELIVERY_FORMAT, "authorized": True, "ciphertext_bytes": 64, "ciphertext_sha256": "d" * 64, "chunks": [{"git_blob_sha1": "e" * 40, "sha256": "f" * 64, "bytes": 64}], "receipt": {"format": receiver.private_artifact.FORMAT, "certificate_sha256": "c" * 64, "ciphertext_sha256": "d" * 64, "ciphertext_bytes": 64}}

    def test_expected_manifest_accepted(self):
        self.assertEqual(len(receiver.validate_manifest(self.manifest, self.challenge, 1000)), 1)

    def test_wrong_nonce_run_task_certificate_and_commit_rejected(self):
        for field in receiver.MATCHED_FIELDS:
            with self.subTest(field=field):
                wrong = copy.deepcopy(self.manifest)
                wrong[field] += "x"
                with self.assertRaises(receiver.TransferError):
                    receiver.validate_manifest(wrong, self.challenge, 1000)

    def test_unapproved_oversized_partial_and_bad_receipt_rejected(self):
        modifications = [
            lambda item: item.update(authorized=False),
            lambda item: item.update(ciphertext_bytes=1001),
            lambda item: item["chunks"][0].update(bytes=63),
            lambda item: item["chunks"][0].update(bytes=receiver.MAX_CHUNK_BYTES + 1),
            lambda item: item["receipt"].update(certificate_sha256="a" * 64),
            lambda item: item["chunks"][0].update(git_blob_sha1="../outside"),
        ]
        for modification in modifications:
            item = copy.deepcopy(self.manifest)
            modification(item)
            with self.assertRaises(receiver.TransferError):
                receiver.validate_manifest(item, self.challenge, 1000)


if __name__ == "__main__":
    unittest.main()
