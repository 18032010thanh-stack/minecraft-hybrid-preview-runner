#!/usr/bin/env python3
"""Encrypt private render bundles using a recipient certificate; never publish keys.

The public receipt contains only ciphertext metadata. Plain filenames and hashes
are inside the authenticated ciphertext. Requires OpenSSL 3 with CMS AES-GCM.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import tarfile
import tempfile
import time

FORMAT = "minecraft-private-artifact-v1"
MANIFEST = "MANIFEST.private.json"
KEY_SUFFIXES = {".key", ".pem", ".p12", ".pfx", ".jks"}
KEY_DIRS = {".git", ".ssh", "keys", "secrets", ".secrets"}
MAX_BYTES = 16 * 1024 ** 3


def sha256(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def safe_path(name):
    path = PurePosixPath(name)
    if not name or "\\" in name or "\0" in name or path.is_absolute() or any(part in ("..", ".") for part in name.split("/")) or path.as_posix() != name:
        raise ValueError("Unsafe archive path")
    return path


def source_files(root):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Input must be a directory")
    found = []
    for directory, names, files in os.walk(root, followlinks=False):
        base = Path(directory)
        names[:] = sorted(name for name in names if name not in KEY_DIRS)
        for name in names:
            if (base / name).is_symlink():
                raise ValueError("Input directory contains a symlink")
        for name in sorted(files):
            path = base / name
            if path.is_symlink() or not path.is_file():
                raise ValueError("Only regular files may be bundled")
            if path.suffix.lower() in KEY_SUFFIXES:
                continue
            with path.open("rb") as stream:
                header = stream.read(256)
            if b"PRIVATE KEY-----" in header:
                continue
            relative = path.relative_to(root).as_posix()
            safe_path(relative)
            if relative == MANIFEST:
                raise ValueError("Input uses the reserved private manifest path")
            found.append((path, {"path": relative, "size": path.stat().st_size, "sha256": sha256(path)}))
    if not found:
        raise ValueError("No eligible input files")
    return found


def tar_entry(archive, name, size, stream):
    entry = tarfile.TarInfo(name)
    entry.size = size
    entry.mode = 0o600
    entry.mtime = 0
    archive.addfile(entry, stream)


def pack(source, certificate, output, receipt):
    root = Path(source).resolve(strict=True)
    certificate = Path(certificate).resolve(strict=True)
    output, receipt = Path(output).resolve(), Path(receipt).resolve()
    for destination in (output, receipt):
        if destination.exists() or destination == root or root in destination.parents:
            raise ValueError("Output/receipt must be new paths outside the input directory")
        destination.parent.mkdir(parents=True, exist_ok=True)
    if output == receipt:
        raise ValueError("Ciphertext and receipt paths must differ")
    files = source_files(root)
    manifest = {"format": FORMAT, "files": [record for _, record in files]}
    data = json.dumps(manifest, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    handle, temporary = tempfile.mkstemp(prefix=".private-cipher-", dir=output.parent)
    os.close(handle)
    temporary = Path(temporary)
    process = None
    try:
        process = subprocess.Popen([
            "openssl", "cms", "-encrypt", "-aes-256-gcm", "-binary", "-stream", "-outform", "DER",
            "-recip", str(certificate), "-keyopt", "rsa_padding_mode:oaep", "-keyopt", "rsa_oaep_md:sha256", "-keyopt", "rsa_mgf1_md:sha256",
            "-out", str(temporary),
        ], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        with gzip.GzipFile(fileobj=process.stdin, mode="wb", compresslevel=1, mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w|") as archive:
                tar_entry(archive, MANIFEST, len(data), io.BytesIO(data))
                for path, record in files:
                    with path.open("rb") as stream:
                        tar_entry(archive, "payload/" + record["path"], record["size"], stream)
                    if path.stat().st_size != record["size"] or sha256(path) != record["sha256"]:
                        raise ValueError("Input changed while packaging")
        process.stdin.close()
        process.stdin = None
        _, _ = process.communicate(timeout=300)
        if process.returncode != 0:
            raise RuntimeError("OpenSSL CMS encryption failed")
        os.replace(temporary, output)
        public = {"format": FORMAT, "created_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "encryption": "CMS-AES-256-GCM-RSA-OAEP-SHA256", "certificate_sha256": sha256(certificate), "ciphertext_sha256": sha256(output), "ciphertext_bytes": output.stat().st_size}
        receipt.write_text(json.dumps(public, indent=2) + "\n", encoding="utf-8")
        return public
    except BaseException:
        if process is not None and process.poll() is None:
            process.kill()
            process.communicate()
        temporary.unlink(missing_ok=True)
        raise


def verify_private_key_access(private_key):
    if os.name != "nt":
        if private_key.stat().st_mode & 0o077:
            raise ValueError("Private key permissions must be 0600 or stricter")
        return
    script = """
        $ErrorActionPreference = 'Stop'
        $key = [System.IO.File]::GetAccessControl($env:CODEX_ARTIFACT_KEY_PATH)
        $identity = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
        $allow = @($key.GetAccessRules($true, $true, [System.Security.Principal.SecurityIdentifier]) |
                   Where-Object { $_.AccessControlType -eq 'Allow' })
        $other = @($allow | Where-Object { $_.IdentityReference.Value -ne $identity.Value })
        if (!$key.AreAccessRulesProtected -or $key.GetOwner([System.Security.Principal.SecurityIdentifier]).Value -ne $identity.Value -or !$allow.Count -or $other.Count) { exit 1 }
    """
    checked = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                             env={**os.environ, "CODEX_ARTIFACT_KEY_PATH": str(private_key)},
                             stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    if checked.returncode:
        raise ValueError("Windows private key must have a protected ACL owned by and limited to the current account")


def unpack(ciphertext, certificate, private_key, receipt, destination, max_bytes=MAX_BYTES, timeout=300):
    deadline = time.monotonic() + timeout

    def remaining():
        seconds = deadline - time.monotonic()
        if seconds <= 0:
            raise RuntimeError("Private artifact restore deadline exceeded")
        return seconds

    ciphertext = Path(ciphertext).resolve(strict=True)
    certificate = Path(certificate).resolve(strict=True)
    private_key = Path(private_key).resolve(strict=True)
    destination = Path(destination).resolve()
    if destination.exists():
        raise ValueError("Restore destination must not exist")
    verify_private_key_access(private_key)
    public = json.loads(Path(receipt).read_text(encoding="utf-8"))
    if public.get("format") != FORMAT or public.get("certificate_sha256") != sha256(certificate) or public.get("ciphertext_sha256") != sha256(ciphertext) or public.get("ciphertext_bytes") != ciphertext.stat().st_size:
        raise ValueError("Ciphertext or recipient certificate does not match the expected receipt")
    if max_bytes < 1:
        raise ValueError("Restore size bound must be positive")
    if ciphertext.stat().st_size > max_bytes + 1024 * 1024:
        raise ValueError("Ciphertext exceeds the declared restore size bound")
    destination.parent.mkdir(parents=True, exist_ok=True)
    # OpenSSL may write plaintext before checking the final authentication tag.
    # Keep it private, wait for a successful exit, then inspect and extract.
    with tempfile.TemporaryDirectory(prefix=".private-restore-", dir=destination.parent) as temporary:
        temporary = Path(temporary)
        os.chmod(temporary, 0o700)
        archive_path = temporary / "authenticated.tar.gz"
        with archive_path.open("xb") as stream:
            os.chmod(archive_path, 0o600)
            result = subprocess.run(["openssl", "cms", "-decrypt", "-binary", "-inform", "DER", "-in", str(ciphertext), "-recip", str(certificate), "-inkey", str(private_key)], stdout=stream, stderr=subprocess.PIPE, timeout=remaining())
        if result.returncode != 0:
            raise RuntimeError("CMS authentication/decryption failed; no restored files installed")
        restored = temporary / "payload"
        restored.mkdir(mode=0o700)
        seen, total, manifest = {}, 0, None
        with tarfile.open(archive_path, mode="r|gz") as archive:
            for member in archive:
                remaining()
                name = safe_path(member.name)
                if not member.isfile() or member.name in seen or member.size < 0:
                    raise ValueError("Archive contains a nonregular or duplicate member")
                total += member.size
                if total > max_bytes:
                    raise ValueError("Restore exceeds declared size bound")
                stream = archive.extractfile(member)
                if member.name == MANIFEST:
                    if manifest is not None or member.size > 32 * 1024 * 1024:
                        raise ValueError("Invalid private manifest")
                    manifest = json.loads(stream.read())
                    seen[member.name] = None
                    continue
                if len(name.parts) < 2 or name.parts[0] != "payload":
                    raise ValueError("Archive member outside payload")
                relative = PurePosixPath(*name.parts[1:]).as_posix()
                if relative == MANIFEST:
                    raise ValueError("Payload uses the reserved manifest path")
                target = restored.joinpath(*name.parts[1:])
                target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                digest, count = hashlib.sha256(), 0
                with target.open("xb") as output:
                    os.chmod(target, 0o600)
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        remaining()
                        digest.update(chunk)
                        count += len(chunk)
                        output.write(chunk)
                seen[member.name] = {"path": relative, "size": count, "sha256": digest.hexdigest()}
        if not manifest or manifest.get("format") != FORMAT or not isinstance(manifest.get("files"), list):
            raise ValueError("Private manifest missing or invalid")
        records = manifest["files"]
        expected = {}
        for record in records:
            if not isinstance(record, dict) or set(record) != {"path", "size", "sha256"} or not isinstance(record["path"], str) or not isinstance(record["size"], int) or record["size"] < 0 or not isinstance(record["sha256"], str) or len(record["sha256"]) != 64:
                raise ValueError("Invalid private manifest record")
            safe_path(record["path"])
            name = "payload/" + record["path"]
            if name in expected:
                raise ValueError("Duplicate private manifest entry")
            expected[name] = record
        actual = {name: record for name, record in seen.items() if name != MANIFEST}
        if actual != expected or not actual:
            raise ValueError("Restored bytes do not match private manifest")
        (restored / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        os.chmod(restored / MANIFEST, 0o600)
        os.replace(restored, destination)
    return {"format": FORMAT, "restored": True, "manifest_verified": True, "ciphertext_sha256": public["ciphertext_sha256"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    encrypt = commands.add_parser("pack")
    encrypt.add_argument("--source", required=True)
    encrypt.add_argument("--certificate", required=True)
    encrypt.add_argument("--output", required=True)
    encrypt.add_argument("--receipt", required=True)
    decrypt = commands.add_parser("unpack")
    decrypt.add_argument("--input", required=True)
    decrypt.add_argument("--certificate", required=True)
    decrypt.add_argument("--private-key", required=True)
    decrypt.add_argument("--receipt", required=True)
    decrypt.add_argument("--destination", required=True)
    decrypt.add_argument("--max-bytes", type=int, default=MAX_BYTES)
    decrypt.add_argument("--timeout", type=float, default=300)
    args = parser.parse_args()
    if args.command == "pack":
        result = pack(args.source, args.certificate, args.output, args.receipt)
    else:
        result = unpack(args.input, args.certificate, args.private_key, args.receipt, args.destination, args.max_bytes, args.timeout)
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError, tarfile.TarError) as error:
        raise SystemExit("private_artifact: " + str(error)) from None
