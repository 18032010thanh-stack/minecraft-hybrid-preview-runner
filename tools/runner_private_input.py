#!/usr/bin/env python3
"""Receive an encrypted input bundle inside one GitHub job, without stored secrets.

Only the public certificate/challenge directory may be uploaded. The job's
ephemeral private key and restored input remain under RUNNER_TEMP.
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
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

import private_artifact

REPOSITORY = "lufyffq/T-m-t-i-nguy-n-x-n"
BRANCH = "minecraft-hybrid-11-20261215"
API = "https://api.github.com/repos/" + REPOSITORY
CHALLENGE_FORMAT = "minecraft-private-input-challenge-v1"
DELIVERY_FORMAT = "minecraft-private-input-delivery-v1"
MAX_CHUNK_BYTES = 8_000_000
MATCHED_FIELDS = ("repository", "branch", "run_id", "task_id", "source_commit", "nonce", "certificate_sha256")


class TransferError(RuntimeError):
    pass


def check_job():
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_REPOSITORY") != REPOSITORY or os.environ.get("GITHUB_REF_NAME") != BRANCH:
        raise TransferError("This input receiver is limited to the authorized GitHub project branch")
    run_id, commit = os.environ.get("GITHUB_RUN_ID", ""), os.environ.get("GITHUB_SHA", "")
    if not run_id.isdecimal() or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise TransferError("GitHub run identity is incomplete")
    return run_id, commit


def private_runner_path(path):
    root = Path(os.environ.get("RUNNER_TEMP", "")).resolve()
    if not os.environ.get("RUNNER_TEMP") or not root.is_dir():
        raise TransferError("RUNNER_TEMP is unavailable")
    path = Path(path).resolve()
    if root not in path.parents:
        raise TransferError("Private job data must stay beneath RUNNER_TEMP")
    return path


def init(task_id, challenge_dir, key_dir):
    run_id, commit = check_job()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", task_id):
        raise TransferError("Unsafe task identifier")
    challenge_dir, key_dir = private_runner_path(challenge_dir), private_runner_path(key_dir)
    if challenge_dir == key_dir or challenge_dir in key_dir.parents or key_dir in challenge_dir.parents:
        raise TransferError("Public challenge and private key directories must be separate")
    challenge_dir.mkdir(parents=True, mode=0o700, exist_ok=False)
    key_dir.mkdir(parents=True, mode=0o700, exist_ok=False)
    os.chmod(challenge_dir, 0o700)
    os.chmod(key_dir, 0o700)
    certificate, key = challenge_dir / "recipient.pem", key_dir / "recipient.key"
    old_mask = os.umask(0o077)
    try:
        result = subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:4096", "-nodes", "-sha256", "-keyout", str(key), "-out", str(certificate), "-subj", "/CN=Minecraft-Hybrid-Ephemeral-Input", "-days", "1"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=120)
    finally:
        os.umask(old_mask)
    if result.returncode != 0:
        key.unlink(missing_ok=True)
        raise TransferError("Ephemeral certificate generation failed")
    os.chmod(key, 0o600)
    challenge = {"format": CHALLENGE_FORMAT, "repository": REPOSITORY, "branch": BRANCH, "run_id": run_id, "task_id": task_id, "source_commit": commit, "nonce": secrets.token_hex(32), "certificate_sha256": private_artifact.sha256(certificate), "control_path": f"control/private_inputs/{run_id}/{task_id}.json", "created_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    (challenge_dir / "challenge.json").write_text(json.dumps(challenge, indent=2) + "\n", encoding="utf-8")
    return {"initialized": True, "run_id": run_id, "task_id": task_id, "certificate_sha256": challenge["certificate_sha256"], "control_path": challenge["control_path"]}


def validate_manifest(manifest, challenge, max_bytes):
    if not isinstance(manifest, dict) or manifest.get("format") != DELIVERY_FORMAT or manifest.get("authorized") is not True:
        raise TransferError("Input manifest is not an authorized delivery")
    for field in MATCHED_FIELDS:
        if not isinstance(manifest.get(field), str) or not secrets.compare_digest(manifest[field], str(challenge.get(field, ""))):
            raise TransferError("Input manifest challenge binding mismatch: " + field)
    total = manifest.get("ciphertext_bytes")
    if type(total) is not int or not 0 < total <= max_bytes:
        raise TransferError("Input ciphertext size exceeds the authorized bound")
    digest = manifest.get("ciphertext_sha256")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise TransferError("Input ciphertext digest is invalid")
    chunks = manifest.get("chunks")
    if not isinstance(chunks, list) or not 1 <= len(chunks) <= 2048:
        raise TransferError("Input chunk count is invalid")
    size = 0
    for chunk in chunks:
        if not isinstance(chunk, dict) or type(chunk.get("bytes")) is not int or not 0 < chunk["bytes"] <= MAX_CHUNK_BYTES:
            raise TransferError("Input chunk exceeds its byte bound")
        if not isinstance(chunk.get("git_blob_sha1"), str) or not re.fullmatch(r"[0-9a-f]{40}", chunk["git_blob_sha1"]):
            raise TransferError("Input Git blob identity is invalid")
        if not isinstance(chunk.get("sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", chunk["sha256"]):
            raise TransferError("Input chunk digest is invalid")
        size += chunk["bytes"]
    if size != total:
        raise TransferError("Input chunk sizes do not cover the ciphertext exactly")
    receipt = manifest.get("receipt")
    if not isinstance(receipt, dict) or receipt.get("format") != private_artifact.FORMAT or receipt.get("certificate_sha256") != challenge["certificate_sha256"] or receipt.get("ciphertext_sha256") != digest or receipt.get("ciphertext_bytes") != total:
        raise TransferError("Private-artifact receipt does not match the delivery")
    return chunks


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, file, code, message, headers, url):
        return None


class Reader:
    def __init__(self, token, deadline):
        self.token = token
        self.deadline = deadline
        self.opener = urllib.request.build_opener(NoRedirect)

    def get(self, suffix, limit, allow_404=False):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise TransferError("Private input deadline exceeded")
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2026-03-10", "Authorization": "Bearer " + self.token, "User-Agent": "minecraft-private-input/1"}
        try:
            with self.opener.open(urllib.request.Request(API + suffix, headers=headers), timeout=min(30, remaining)) as response:
                raw = response.read(limit + 1)
            if len(raw) > limit:
                raise TransferError("GitHub response exceeded its declared size limit")
            return json.loads(raw)
        except urllib.error.HTTPError as error:
            if error.code == 404 and allow_404:
                return None
            raise TransferError("GitHub input request failed with HTTP " + str(error.code)) from None
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
            raise TransferError("GitHub input request failed; no credentials logged") from None


def decode_base64(content):
    if not isinstance(content, str):
        raise TransferError("GitHub response has no base64 content")
    try:
        return base64.b64decode("".join(content.split()), validate=True)
    except (ValueError, base64.binascii.Error):
        raise TransferError("GitHub content is not valid base64") from None


def await_input(challenge_dir, key_dir, destination, timeout, max_bytes):
    run_id, commit = check_job()
    if timeout <= 0 or timeout > 1800 or max_bytes <= 0 or max_bytes > 4 * 1024 ** 3:
        raise TransferError("Wait/size bound is invalid")
    challenge_dir, key_dir, destination = private_runner_path(challenge_dir), private_runner_path(key_dir), private_runner_path(destination)
    if destination.exists():
        raise TransferError("Private input destination already exists")
    challenge = json.loads((challenge_dir / "challenge.json").read_text(encoding="utf-8"))
    certificate, key = challenge_dir / "recipient.pem", key_dir / "recipient.key"
    task_id = challenge.get("task_id", "")
    expected_path = f"control/private_inputs/{run_id}/{task_id}.json"
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", task_id) or challenge.get("format") != CHALLENGE_FORMAT or challenge.get("repository") != REPOSITORY or challenge.get("branch") != BRANCH or challenge.get("run_id") != run_id or challenge.get("source_commit") != commit or challenge.get("control_path") != expected_path or challenge.get("certificate_sha256") != private_artifact.sha256(certificate):
        raise TransferError("Local input challenge does not match this job")
    if not key.is_file() or key.stat().st_mode & 0o077:
        raise TransferError("Ephemeral private key is unavailable or permissions are unsafe")
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise TransferError("Read-only GITHUB_TOKEN is unavailable")
    started = time.monotonic()
    client = Reader(token, started + timeout)
    suffix = "/contents/" + urllib.parse.quote(expected_path, safe="/") + "?" + urllib.parse.urlencode({"ref": BRANCH})
    manifest = None
    while manifest is None:
        response = client.get(suffix, limit=1024 * 1024, allow_404=True)
        if response is not None:
            if not isinstance(response, dict) or response.get("type") != "file" or response.get("encoding") != "base64":
                raise TransferError("Control manifest is not a GitHub file")
            try:
                manifest = json.loads(decode_base64(response.get("content")))
            except (ValueError, UnicodeError):
                raise TransferError("Control manifest is not valid JSON") from None
            break
        remaining = client.deadline - time.monotonic()
        if remaining <= 0:
            raise TransferError("Timed out waiting for private input manifest")
        time.sleep(min(5, remaining))
    chunks = validate_manifest(manifest, challenge, max_bytes)
    waited = time.monotonic() - started
    download_start = time.monotonic()
    runner_temp = Path(os.environ["RUNNER_TEMP"])
    with tempfile.TemporaryDirectory(prefix="minecraft-input-cipher-", dir=runner_temp) as temporary:
        temporary = Path(temporary)
        os.chmod(temporary, 0o700)
        cipher = temporary / "input.cms"
        receipt = temporary / "receipt.json"
        combined = hashlib.sha256()
        with cipher.open("xb") as output:
            os.chmod(cipher, 0o600)
            for chunk in chunks:
                payload = client.get("/git/blobs/" + chunk["git_blob_sha1"], limit=MAX_CHUNK_BYTES * 2 + 65536)
                if not isinstance(payload, dict) or payload.get("encoding") != "base64" or payload.get("sha") != chunk["git_blob_sha1"] or payload.get("size") != chunk["bytes"]:
                    raise TransferError("GitHub blob metadata does not match the expected chunk")
                raw = decode_base64(payload.get("content"))
                git_digest = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
                if len(raw) != chunk["bytes"] or git_digest != chunk["git_blob_sha1"] or hashlib.sha256(raw).hexdigest() != chunk["sha256"]:
                    raise TransferError("Downloaded chunk failed integrity verification")
                combined.update(raw)
                output.write(raw)
        if cipher.stat().st_size != manifest["ciphertext_bytes"] or combined.hexdigest() != manifest["ciphertext_sha256"]:
            raise TransferError("Assembled ciphertext failed integrity verification")
        downloaded = time.monotonic() - download_start
        receipt.write_text(json.dumps(manifest["receipt"]), encoding="utf-8")
        os.chmod(receipt, 0o600)
        decrypt_start = time.monotonic()
        remaining = client.deadline - time.monotonic()
        if remaining <= 0:
            raise TransferError("Private input deadline exceeded before decryption")
        private_artifact.unpack(cipher, certificate, key, receipt, destination, max_bytes, remaining)
        decrypted = time.monotonic() - decrypt_start
    key.unlink()
    return {"restored": True, "manifest_verified": True, "key_destroyed": True, "run_id": run_id, "task_id": task_id, "ciphertext_sha256": manifest["ciphertext_sha256"], "ciphertext_bytes": manifest["ciphertext_bytes"], "chunk_count": len(chunks), "waiting_seconds": round(waited, 3), "download_seconds": round(downloaded, 3), "decrypt_verify_seconds": round(decrypted, 3), "total_seconds": round(time.monotonic() - started, 3)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    initialize = commands.add_parser("init")
    initialize.add_argument("--task-id", required=True)
    initialize.add_argument("--challenge-dir", required=True)
    initialize.add_argument("--key-dir", required=True)
    receive = commands.add_parser("await")
    receive.add_argument("--challenge-dir", required=True)
    receive.add_argument("--key-dir", required=True)
    receive.add_argument("--destination", required=True)
    receive.add_argument("--timeout", type=float, default=900)
    receive.add_argument("--max-bytes", type=int, default=600_000_000)
    args = parser.parse_args()
    if args.command == "init":
        result = init(args.task_id, args.challenge_dir, args.key_dir)
    else:
        result = await_input(args.challenge_dir, args.key_dir, args.destination, args.timeout, args.max_bytes)
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except (TransferError, ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
        raise SystemExit("runner_private_input: " + str(error)) from None
