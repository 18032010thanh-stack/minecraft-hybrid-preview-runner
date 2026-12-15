#!/usr/bin/env python3
"""Prepare encrypted input before a runner starts; release only a tiny wrapped key.

This controller-side helper makes no network requests. Upload only ciphertext
chunks, staged_input.json and later the delivery JSON using the authorized
GitHub connector. The bundle_private.key file must stay in private storage.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tempfile
import time

import private_artifact
import runner_private_input as receiver


def write_new_json(path, value):
    path = Path(path).resolve()
    if path.exists():
        raise ValueError("Refusing to replace an existing manifest")
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=".staged-input-", dir=path.parent)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(value, stream, indent=2)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def prepare(source, stage_directory, task_ids, chunk_bytes=receiver.MAX_CHUNK_BYTES):
    started = time.monotonic()
    source, stage = Path(source).resolve(strict=True), Path(stage_directory).resolve()
    if not source.is_dir() or stage.exists() or stage == source or source in stage.parents:
        raise ValueError("Use a new private staging directory outside the source")
    if any((parent / ".git").exists() for parent in (stage, *stage.parents)):
        raise ValueError("Private staging must stay outside every Git checkout")
    if not isinstance(task_ids, list) or not 1 <= len(task_ids) <= 64 or any(not isinstance(task, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", task) for task in task_ids) or len(set(task_ids)) != len(task_ids):
        raise ValueError("An explicit unique task-ID allowlist is required")
    if not 1 <= chunk_bytes <= receiver.MAX_CHUNK_BYTES:
        raise ValueError("Invalid ciphertext chunk size")
    stage.mkdir(parents=True, mode=0o700)
    os.chmod(stage, 0o700)
    # pack() also rejects symlinks and excludes accidental private-key inputs.
    source_bytes = sum(path.stat().st_size for path in source.rglob("*") if path.is_file() and not path.is_symlink())
    if shutil.disk_usage(stage).free < source_bytes * 1.05 + 16 * 1024 * 1024:
        raise ValueError("Insufficient free space for bounded encrypted staging")
    key, certificate = stage / "bundle_private.key", stage / "bundle_certificate.pem"
    old_mask = os.umask(0o077)
    try:
        result = subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:4096", "-nodes", "-sha256", "-keyout", str(key), "-out", str(certificate), "-subj", "/CN=Minecraft-Hybrid-Staged-Input", "-days", "30"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=120)
    finally:
        os.umask(old_mask)
    if result.returncode != 0:
        key.unlink(missing_ok=True)
        raise RuntimeError("Staged input certificate generation failed")
    os.chmod(key, 0o600)
    cipher, receipt_path = stage / "input.cms", stage / "input.receipt.json"
    encryption_started = time.monotonic()
    receipt = private_artifact.pack(source, certificate, cipher, receipt_path)
    encryption_seconds = time.monotonic() - encryption_started
    # Hash offsets in one ciphertext file, rather than duplicating all chunks.
    chunks = []
    hashing_started = time.monotonic()
    with cipher.open("rb") as stream:
        for raw in iter(lambda: stream.read(chunk_bytes), b""):
            chunks.append({"git_blob_sha1": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest(), "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})
    descriptor = {"format": receiver.STAGED_FORMAT, "repository": receiver.REPOSITORY, "branch": receiver.BRANCH, "staging_id": secrets.token_hex(32), "task_ids": task_ids, "created_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "ciphertext_bytes": receipt["ciphertext_bytes"], "ciphertext_sha256": receipt["ciphertext_sha256"], "chunks": chunks, "receipt": receipt, "certificate_pem": certificate.read_text(encoding="ascii")}
    receiver.validate_staged_descriptor(descriptor, task_ids[0], private_artifact.MAX_BYTES)
    descriptor_path = stage / "staged_input.json"
    write_new_json(descriptor_path, descriptor)
    metrics = {"format": "minecraft-staged-input-preparation-v1", "ciphertext_bytes": receipt["ciphertext_bytes"], "chunk_count": len(chunks), "encryption_and_compression_seconds": round(encryption_seconds, 3), "ciphertext_hash_seconds": round(time.monotonic() - hashing_started, 3), "total_seconds": round(time.monotonic() - started, 3), "uploaded": False, "remote_blob_verification": "REQUIRED_BEFORE_RUNNER_LAUNCH", "reused_source": True}
    write_new_json(stage / "stage_metrics.json", metrics)
    return {"staged_descriptor": str(descriptor_path), "ciphertext": str(cipher), "staged_descriptor_sha256": private_artifact.sha256(descriptor_path), **metrics}


def chunk_payload(stage_directory, index):
    stage = Path(stage_directory).resolve(strict=True)
    descriptor = json.loads((stage / "staged_input.json").read_text(encoding="utf-8"))
    receiver.validate_staged_descriptor(descriptor, descriptor["task_ids"][0], private_artifact.MAX_BYTES)
    chunks = descriptor["chunks"]
    if type(index) is not int or not 0 <= index < len(chunks):
        raise ValueError("Ciphertext chunk index is out of range")
    record = chunks[index]
    with (stage / "input.cms").open("rb") as stream:
        stream.seek(sum(chunk["bytes"] for chunk in chunks[:index]))
        raw = stream.read(record["bytes"])
    if len(raw) != record["bytes"] or hashlib.sha256(raw).hexdigest() != record["sha256"] or hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest() != record["git_blob_sha1"]:
        raise ValueError("Local staged chunk no longer matches its descriptor")
    return base64.b64encode(raw).decode("ascii")


def make_delivery(stage_directory, challenge_directory, output, expected_run_id, expected_source_commit):
    started = time.monotonic()
    stage, challenge_dir = Path(stage_directory).resolve(strict=True), Path(challenge_directory).resolve(strict=True)
    descriptor_path = stage / "staged_input.json"
    descriptor = json.loads(descriptor_path.read_text(encoding="utf-8"))
    challenge = json.loads((challenge_dir / "challenge.json").read_text(encoding="utf-8"))
    task_id = challenge.get("task_id", "")
    receiver.validate_staged_descriptor(descriptor, task_id, private_artifact.MAX_BYTES)
    certificate = challenge_dir / "recipient.pem"
    if not isinstance(expected_run_id, str) or not expected_run_id.isdecimal() or not re.fullmatch(r"[0-9a-f]{40}", expected_source_commit) or challenge.get("format") != receiver.CHALLENGE_FORMAT or challenge.get("repository") != receiver.REPOSITORY or challenge.get("branch") != receiver.BRANCH or challenge.get("run_id") != expected_run_id or challenge.get("source_commit") != expected_source_commit or challenge.get("control_path") != f"control/private_inputs/{expected_run_id}/{task_id}.json" or not isinstance(challenge.get("nonce"), str) or not re.fullmatch(r"[0-9a-f]{64}", challenge["nonce"]) or challenge.get("certificate_sha256") != private_artifact.sha256(certificate):
        raise ValueError("Challenge does not match the expected GitHub run, source or certificate")
    bundle_key = stage / "bundle_private.key"
    if not bundle_key.is_file() or bundle_key.stat().st_mode & 0o077:
        raise ValueError("Staged private key is unavailable or permissions are unsafe")
    if private_artifact.sha256(stage / "bundle_certificate.pem") != descriptor["receipt"]["certificate_sha256"]:
        raise ValueError("Staged certificate changed")
    private_pem = bundle_key.read_text(encoding="ascii")
    if not private_pem.startswith("-----BEGIN PRIVATE KEY-----") or len(private_pem) > 16 * 1024:
        raise ValueError("Staged private key is invalid")
    descriptor_digest = private_artifact.sha256(descriptor_path)
    context = {field: challenge[field] for field in receiver.MATCHED_FIELDS}
    plaintext = json.dumps({"format": receiver.KEY_ENVELOPE_FORMAT, **context, "staging_id": descriptor["staging_id"], "staged_descriptor_sha256": descriptor_digest, "bundle_private_key_pem": private_pem}, separators=(",", ":")).encode("utf-8")
    # Deliberate key-wrapping interface, not a bypass of private_artifact.pack().
    # The plaintext is passed in memory; only authenticated ciphertext is saved.
    result = subprocess.run(["openssl", "cms", "-encrypt", "-aes-256-gcm", "-binary", "-outform", "DER", "-recip", str(certificate), "-keyopt", "rsa_padding_mode:oaep", "-keyopt", "rsa_oaep_md:sha256", "-keyopt", "rsa_mgf1_md:sha256"], input=plaintext, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    if result.returncode != 0 or not 0 < len(result.stdout) <= receiver.MAX_KEY_ENVELOPE_BYTES:
        raise RuntimeError("Staged key-envelope encryption failed")
    envelope = result.stdout
    manifest = {"format": receiver.STAGED_DELIVERY_FORMAT, "authorized": True, **context, "staged_descriptor_sha256": descriptor_digest, "key_envelope": {"bytes": len(envelope), "sha256": hashlib.sha256(envelope).hexdigest(), "base64": base64.b64encode(envelope).decode("ascii")}}
    receiver.validate_key_delivery(manifest, challenge, descriptor_digest)
    write_new_json(output, manifest)
    return {"delivery_manifest": str(Path(output).resolve()), "control_path": challenge["control_path"], "staged_descriptor_sha256": descriptor_digest, "key_envelope_bytes": len(envelope), "delivery_bytes": Path(output).stat().st_size, "key_wrapping_seconds": round(time.monotonic() - started, 3)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    stage = commands.add_parser("prepare")
    stage.add_argument("--source", required=True)
    stage.add_argument("--stage-dir", required=True)
    stage.add_argument("--task-id", action="append", required=True)
    stage.add_argument("--chunk-bytes", type=int, default=receiver.MAX_CHUNK_BYTES)
    chunk = commands.add_parser("chunk")
    chunk.add_argument("--stage-dir", required=True)
    chunk.add_argument("--index", type=int, required=True)
    deliver = commands.add_parser("deliver")
    deliver.add_argument("--stage-dir", required=True)
    deliver.add_argument("--challenge-dir", required=True)
    deliver.add_argument("--output", required=True)
    deliver.add_argument("--expected-run-id", required=True)
    deliver.add_argument("--expected-source-commit", required=True)
    args = parser.parse_args()
    if args.command == "prepare":
        result = prepare(args.source, args.stage_dir, args.task_id, args.chunk_bytes)
    elif args.command == "chunk":
        print(chunk_payload(args.stage_dir, args.index))
        return
    else:
        result = make_delivery(args.stage_dir, args.challenge_dir, args.output, args.expected_run_id, args.expected_source_commit)
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
        raise SystemExit("stage_private_input: " + str(error)) from None
