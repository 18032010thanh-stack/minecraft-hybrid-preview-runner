"""Real CMS staging/key-wrap round trips and replay/tamper/deadline regressions.

No production assets, network, GitHub credentials, or Blender rendering.
GitHub identity is mocked only for the isolated receiver unit tests below.
"""
import base64
import contextlib
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[1] / "tools"))
import private_artifact
import runner_private_input as receiver
import stage_private_input as sender


class StagedTransport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workspace = tempfile.TemporaryDirectory()
        cls.root = Path(cls.workspace.name)
        cls.source = cls.root / "source"
        cls.source.mkdir()
        cls.original = os.urandom(150_000)
        (cls.source / "asset.bin").write_bytes(cls.original)
        cls.stage = cls.root / "stage"
        sender.prepare(cls.source, cls.stage, ["canary", "production"], chunk_bytes=32768)
        cls.descriptor = json.loads((cls.stage / "staged_input.json").read_text())
        cls.descriptor_sha = private_artifact.sha256(cls.stage / "staged_input.json")
        cls.challenge_dir = cls.root / "challenge"
        cls.challenge_dir.mkdir()
        cls.job_key = cls.root / "job.key"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-sha256", "-keyout", str(cls.job_key), "-out", str(cls.challenge_dir / "recipient.pem"), "-subj", "/CN=staged-transport-test-only", "-days", "1"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.chmod(cls.job_key, 0o600)
        cls.challenge = {"format": receiver.CHALLENGE_FORMAT, "repository": receiver.REPOSITORY, "branch": receiver.BRANCH, "run_id": "123", "task_id": "canary", "source_commit": "a" * 40, "nonce": "b" * 64, "certificate_sha256": private_artifact.sha256(cls.challenge_dir / "recipient.pem"), "control_path": "control/private_inputs/123/canary.json"}
        (cls.challenge_dir / "challenge.json").write_text(json.dumps(cls.challenge))
        cls.delivery_path = cls.root / "delivery.json"
        sender.make_delivery(cls.stage, cls.challenge_dir, cls.delivery_path, "123", "a" * 40)
        cls.delivery = json.loads(cls.delivery_path.read_text())
        cls.envelope = receiver.validate_key_delivery(cls.delivery, cls.challenge, cls.descriptor_sha)
        cls.chunks = {record["git_blob_sha1"]: base64.b64decode(sender.chunk_payload(cls.stage, index)) for index, record in enumerate(cls.descriptor["chunks"])}

    @classmethod
    def tearDownClass(cls):
        cls.workspace.cleanup()

    def test_actual_key_wrap_and_bundle_restore(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cert, key = receiver.unwrap_staged_key(self.envelope, self.challenge_dir / "recipient.pem", self.job_key, self.challenge, self.descriptor, self.descriptor_sha, root, 30)
            output = root / "restored"
            private_artifact.unpack(self.stage / "input.cms", cert, key, self.stage / "input.receipt.json", output, 1_000_000, 30)
            self.assertEqual((output / "asset.bin").read_bytes(), self.original)
            self.assertEqual(key.stat().st_mode & 0o077, 0)
        self.assertLess(len(self.envelope), 16 * 1024)
        self.assertGreater(self.descriptor["ciphertext_bytes"], len(self.envelope) * 10)
        public = self.delivery_path.read_text() + (self.stage / "staged_input.json").read_text()
        self.assertNotIn("BEGIN PRIVATE KEY", public)
        self.assertNotIn((self.stage / "bundle_private.key").read_text(), public)
        self.assertEqual(b"".join(self.chunks[record["git_blob_sha1"]] for record in self.descriptor["chunks"]), (self.stage / "input.cms").read_bytes())

    def test_outer_binding_and_pinned_descriptor_rejected(self):
        for field in receiver.MATCHED_FIELDS:
            with self.subTest(field=field):
                manifest = copy.deepcopy(self.delivery)
                manifest[field] += "x"
                with self.assertRaises(receiver.TransferError):
                    receiver.validate_key_delivery(manifest, self.challenge, self.descriptor_sha)
        with self.assertRaises(receiver.TransferError):
            receiver.validate_key_delivery(self.delivery, self.challenge, "0" * 64)
        manifest = copy.deepcopy(self.delivery)
        manifest["authorized"] = False
        with self.assertRaises(receiver.TransferError):
            receiver.validate_key_delivery(manifest, self.challenge, self.descriptor_sha)

    def test_authenticated_payload_cannot_be_rebound(self):
        for field in receiver.MATCHED_FIELDS:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as directory:
                wrong = dict(self.challenge)
                wrong[field] += "x"
                with self.assertRaises(receiver.TransferError):
                    receiver.unwrap_staged_key(self.envelope, self.challenge_dir / "recipient.pem", self.job_key, wrong, self.descriptor, self.descriptor_sha, directory, 30)
                self.assertEqual(list(Path(directory).iterdir()), [])

    def test_tampered_envelope_rejected_even_with_updated_outer_hash(self):
        changed = bytearray(self.envelope)
        changed[len(changed) // 2] ^= 1
        manifest = copy.deepcopy(self.delivery)
        manifest["key_envelope"] = {"bytes": len(changed), "sha256": hashlib.sha256(changed).hexdigest(), "base64": base64.b64encode(changed).decode()}
        raw = receiver.validate_key_delivery(manifest, self.challenge, self.descriptor_sha)
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(receiver.TransferError):
                receiver.unwrap_staged_key(raw, self.challenge_dir / "recipient.pem", self.job_key, self.challenge, self.descriptor, self.descriptor_sha, directory, 30)
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_staged_scope_and_size_guards(self):
        changes = [
            lambda item: item.update(task_ids=["another-task"]),
            lambda item: item.update(task_ids=[{}]),
            lambda item: item.update(task_ids=["canary", "canary"]),
            lambda item: item.update(staging_id="../outside"),
            lambda item: item.update(certificate_pem="not-a-certificate"),
            lambda item: item["chunks"][0].update(git_blob_sha1="../bad"),
            lambda item: item["chunks"][0].update(bytes=receiver.MAX_CHUNK_BYTES + 1),
            lambda item: item["receipt"].update(ciphertext_sha256="0" * 64),
        ]
        for change in changes:
            with self.subTest(change=change):
                descriptor = copy.deepcopy(self.descriptor)
                change(descriptor)
                with self.assertRaises(receiver.TransferError):
                    receiver.validate_staged_descriptor(descriptor, "canary", 1_000_000)
        with self.assertRaises(receiver.TransferError):
            receiver.validate_staged_descriptor(self.descriptor, "canary", self.descriptor["ciphertext_bytes"] - 1)
        bad = copy.deepcopy(self.delivery)
        bad["key_envelope"]["bytes"] = receiver.MAX_KEY_ENVELOPE_BYTES + 1
        with self.assertRaises(receiver.TransferError):
            receiver.validate_key_delivery(bad, self.challenge, self.descriptor_sha)

    def test_sender_checks_exact_run_source_and_private_permissions(self):
        for run, commit in [("124", "a" * 40), ("123", "c" * 40)]:
            with tempfile.TemporaryDirectory() as directory:
                with self.assertRaises(ValueError):
                    sender.make_delivery(self.stage, self.challenge_dir, Path(directory) / "delivery.json", run, commit)
        key = self.stage / "bundle_private.key"
        os.chmod(key, 0o644)
        try:
            with tempfile.TemporaryDirectory() as directory:
                with self.assertRaises(ValueError):
                    sender.make_delivery(self.stage, self.challenge_dir, Path(directory) / "delivery.json", "123", "a" * 40)
        finally:
            os.chmod(key, 0o600)

    def test_private_stage_inside_git_checkout_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            checkout = Path(directory)
            (checkout / ".git").mkdir()
            target = checkout / "private-stage"
            with self.assertRaises(ValueError):
                sender.prepare(self.source, target, ["canary"])
            self.assertFalse(target.exists())

    @contextlib.contextmanager
    def job_fixture(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runner = root / "runner"
            runner.mkdir()
            challenge = runner / "challenge"
            shutil.copytree(self.challenge_dir, challenge)
            keys = runner / "keys"
            keys.mkdir()
            shutil.copy(self.job_key, keys / "recipient.key")
            os.chmod(keys / "recipient.key", 0o600)
            checkout = root / "checkout"
            descriptor_path = checkout / "control" / "staged_inputs" / "fixture.json"
            descriptor_path.parent.mkdir(parents=True)
            shutil.copy(self.stage / "staged_input.json", descriptor_path)
            with mock.patch.dict(os.environ, {"RUNNER_TEMP": str(runner), "GITHUB_WORKSPACE": str(checkout), "GITHUB_TOKEN": "isolated-test-no-network"}), mock.patch.object(receiver, "check_job", return_value=("123", "a" * 40)):
                yield root, runner, challenge, keys, descriptor_path

    def fake_reader(self, missing=False, corrupt=False, clock=None):
        delivery, chunks = self.delivery, self.chunks

        class OfflineReader:
            def __init__(self, token, deadline):
                self.deadline = deadline

            def get(self, suffix, limit, allow_404=False):
                if clock is not None and clock[0] >= self.deadline:
                    raise receiver.TransferError("Private input deadline exceeded")
                if suffix.startswith("/contents/"):
                    if missing:
                        return None
                    return {"type": "file", "encoding": "base64", "content": base64.b64encode(json.dumps(delivery).encode()).decode()}
                identity = suffix.removeprefix("/git/blobs/")
                raw = chunks[identity]
                if corrupt:
                    raw = bytes([raw[0] ^ 1]) + raw[1:]
                return {"encoding": "base64", "sha": identity, "size": len(raw), "content": base64.b64encode(raw).decode()}

        return OfflineReader

    def test_receiver_full_staged_path_and_metrics(self):
        with self.job_fixture() as (root, runner, challenge, keys, descriptor):
            with mock.patch.object(receiver, "Reader", self.fake_reader()):
                metrics = receiver.await_input(challenge, keys, runner / "restored", 300, 1_000_000, descriptor, 120)
            self.assertEqual((runner / "restored" / "asset.bin").read_bytes(), self.original)
            self.assertTrue(metrics["restored"])
            self.assertTrue(metrics["key_destroyed"])
            self.assertFalse((keys / "recipient.key").exists())
            self.assertEqual(metrics["downloaded_bytes"], self.descriptor["ciphertext_bytes"])
            self.assertEqual(metrics["downloaded_chunks"], len(self.descriptor["chunks"]))
            self.assertEqual(metrics["reused_ciphertext_bytes"], self.descriptor["ciphertext_bytes"])
            self.assertGreaterEqual(metrics["download_seconds"], 0)
            self.assertGreaterEqual(metrics["decrypt_verify_seconds"], 0)
            self.assertTrue((self.stage / "bundle_private.key").is_file())

    def test_corrupt_blob_installs_nothing_and_destroys_job_key(self):
        with self.job_fixture() as (root, runner, challenge, keys, descriptor):
            with mock.patch.object(receiver, "Reader", self.fake_reader(corrupt=True)):
                with self.assertRaises(receiver.TransferError):
                    receiver.await_input(challenge, keys, runner / "restored", 300, 1_000_000, descriptor, 120)
            self.assertFalse((runner / "restored").exists())
            self.assertFalse((keys / "recipient.key").exists())
            self.assertFalse(list(runner.glob("minecraft-input-cipher-*")))

    def test_missing_manifest_fails_early_and_writes_failure_metrics(self):
        with self.job_fixture() as (root, runner, challenge, keys, descriptor):
            clock = [0.0]

            def sleep(seconds):
                clock[0] += seconds

            metrics_path = root / "metrics.json"
            argv = ["runner_private_input.py", "await", "--challenge-dir", str(challenge), "--key-dir", str(keys), "--destination", str(runner / "restored"), "--timeout", "300", "--manifest-timeout", "2", "--max-bytes", "1000000", "--staged-manifest", str(descriptor), "--metrics", str(metrics_path)]
            with mock.patch.object(receiver, "Reader", self.fake_reader(missing=True, clock=clock)), mock.patch.object(receiver.time, "monotonic", side_effect=lambda: clock[0]), mock.patch.object(receiver.time, "sleep", side_effect=sleep), mock.patch.object(sys, "argv", argv):
                with self.assertRaises(receiver.TransferError):
                    receiver.main()
            metrics = json.loads(metrics_path.read_text())
            self.assertFalse(metrics["restored"])
            self.assertEqual(metrics["failed_phase"], "waiting_manifest")
            self.assertEqual(metrics["waiting_seconds"], 2.0)
            self.assertLessEqual(metrics["total_seconds"], 2.0)
            self.assertEqual(metrics["downloaded_bytes"], 0)
            self.assertTrue(metrics["key_destroyed"])
            self.assertFalse((runner / "restored").exists())

    def test_descriptor_outside_pinned_checkout_rejected(self):
        with self.job_fixture() as (root, runner, challenge, keys, descriptor):
            outside = root / "outside.json"
            shutil.copy(descriptor, outside)
            with self.assertRaises(receiver.TransferError):
                receiver.await_input(challenge, keys, runner / "restored", 300, 1_000_000, outside, 120)
            self.assertFalse((keys / "recipient.key").exists())

    def test_actual_github_guard_still_rejects_local_execution(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(receiver.TransferError):
                receiver.check_job()


if __name__ == "__main__":
    unittest.main()
