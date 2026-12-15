"""Actual OpenSSL round trip plus tampering/path rejection; no external services."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("private_artifact", Path(__file__).parents[1] / "tools" / "private_artifact.py")
private = importlib.util.module_from_spec(spec)
spec.loader.exec_module(private)


class PrivateArtifact(unittest.TestCase):
    def test_real_cms_roundtrip_and_tamper(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            key, cert = root / "private.key", root / "public.crt"
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(key), "-out", str(cert), "-subj", "/CN=ephemeral-test-only", "-days", "1"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            os.chmod(key, 0o600)
            source = root / "input"
            (source / "scene").mkdir(parents=True)
            payload = bytes(range(256)) * 1024
            (source / "scene" / "render.bin").write_bytes(payload)
            (source / "frame.json").write_text('{"frame":1}')
            (source / "accidental.key").write_bytes(key.read_bytes())
            (source / "misnamed.txt").write_bytes(key.read_bytes())
            cipher, receipt = root / "output.cms", root / "receipt.json"
            public = private.pack(source, cert, cipher, receipt)
            self.assertNotIn("scene", json.dumps(public))
            self.assertNotIn(b"render.bin", cipher.read_bytes())
            recovered = root / "restored"
            self.assertTrue(private.unpack(cipher, cert, key, receipt, recovered)["manifest_verified"])
            self.assertEqual((recovered / "scene" / "render.bin").read_bytes(), payload)
            self.assertFalse((recovered / "accidental.key").exists())
            self.assertFalse((recovered / "misnamed.txt").exists())
            damaged = bytearray(cipher.read_bytes())
            damaged[len(damaged) // 2] ^= 1
            cipher.write_bytes(damaged)
            with self.assertRaises(ValueError):
                private.unpack(cipher, cert, key, receipt, root / "tampered")
            self.assertFalse((root / "tampered").exists())
            # Even a matching external receipt cannot bypass GCM authentication.
            public["ciphertext_sha256"] = private.sha256(cipher)
            receipt.write_text(json.dumps(public))
            with self.assertRaises(RuntimeError):
                private.unpack(cipher, cert, key, receipt, root / "gcm-tampered")
            self.assertFalse((root / "gcm-tampered").exists())

    def test_path_traversal_and_absolute_names_rejected(self):
        for path in ("../bad", "/bad", "payload/../bad", "payload\\bad", "./bad", "payload//bad"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                private.safe_path(path)


if __name__ == "__main__":
    unittest.main()
