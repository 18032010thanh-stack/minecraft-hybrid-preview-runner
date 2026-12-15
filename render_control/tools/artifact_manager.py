#!/usr/bin/env python3
"""Manage verified Actions ZIPs by immutable artifact ID, not by filename.

Plan is read-only. Sync requires an explicit ID. Ingest supports connector-downloaded
ZIPs with a matching API digest. Single writer per cache directory.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from status import snapshot


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def api_hash(artifact):
    digest = artifact.get("digest")
    if not digest:
        return None
    if not re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest):
        raise ValueError("Unsupported artifact digest")
    return digest.split(":", 1)[1].lower()


def location(root, repo, run_id, artifact_id):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) or any(x in {".", ".."} for x in repo.split("/")):
        raise ValueError("Invalid repo")
    if not isinstance(run_id, int) or run_id < 1 or not isinstance(artifact_id, int) or artifact_id < 1:
        raise ValueError("Invalid run/artifact ID")
    directory = root / repo / str(run_id)
    return directory / f"{artifact_id}.zip", directory / f"{artifact_id}.json"


def identity(state, artifact):
    return {"repository": state["repository"], "run_id": state["run_id"], "artifact_id": artifact["id"]}


def inspect(root, state, artifact):
    ident = identity(state, artifact)
    archive, receipt = location(root, ident["repository"], ident["run_id"], ident["artifact_id"])
    reason = "No verified local receipt"
    try:
        r = json.loads(receipt.read_text(encoding="utf-8"))
        if any(r.get(k) != v for k, v in ident.items()) or r.get("zip_crc") != "PASS":
            raise ValueError("Receipt identity or validation mismatch")
        if archive.stat().st_size != r["bytes"]:
            raise ValueError("Local file size changed")
        actual = sha256(archive)
        if actual != r["sha256"] or (api_hash(artifact) and actual != api_hash(artifact)):
            raise ValueError("Local or remote digest mismatch")
        expected = artifact.get("bytes")
        if expected is not None and archive.stat().st_size != expected:
            raise ValueError("API archive size mismatch")
        return {"id": artifact["id"], "name": artifact["name"], "action": "REUSE",
                "reason": "Verified receipt and matching local SHA256", "archive": str(archive),
                "sha256": actual, "remote_digest_verified": bool(api_hash(artifact))}
    except (OSError, ValueError, KeyError, TypeError) as e:
        reason = str(e)
    return {"id": artifact["id"], "name": artifact["name"],
            "action": "UNAVAILABLE" if artifact.get("expired") else "DOWNLOAD",
            "reason": reason, "archive": str(archive)}


def store(root, state, artifact, acquire, source):
    existing = inspect(root, state, artifact)
    if existing["action"] == "REUSE":
        return existing
    if artifact.get("expired"):
        raise ValueError("Artifact expired and no valid local receipt")
    ident = identity(state, artifact)
    archive, receipt = location(root, ident["repository"], ident["run_id"], ident["artifact_id"])
    archive.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=archive.parent, prefix=".artifact-") as tmp:
        temp = Path(tmp) / "download.zip"
        acquire(temp)
        actual = sha256(temp)
        expected = api_hash(artifact)
        if source == "ingest" and not expected:
            raise ValueError("Ingest requires an API SHA256 to establish artifact identity")
        if expected and actual != expected:
            raise ValueError("Downloaded ZIP SHA256 differs from API")
        size = temp.stat().st_size
        if artifact.get("bytes") is not None and size != artifact["bytes"]:
            raise ValueError("Downloaded ZIP size differs from API")
        with zipfile.ZipFile(temp) as z:
            if not any(not i.is_dir() for i in z.infolist()):
                raise ValueError("Empty artifact ZIP")
            if z.testzip() is not None:
                raise ValueError("ZIP CRC failure")
        record = {**ident, "name": artifact["name"], "sha256": actual, "bytes": size,
                  "zip_crc": "PASS", "remote_digest_verified": bool(expected), "source": source,
                  "verified_at": dt.datetime.now(dt.timezone.utc).isoformat()}
        receipt_tmp = Path(tmp) / "receipt.json"
        receipt_tmp.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        os.replace(temp, archive)
        os.replace(receipt_tmp, receipt)
    return {**record, "action": "STORED", "archive": str(archive)}


def download(root, state, artifact):
    # gh handles GitHub's archive redirect. No credentials in arguments or files.
    repo = state["repository"]
    aid = artifact["id"]

    def acquire(path):
        with path.open("wb") as f:
            subprocess.run(["gh", "api", "--method", "GET",
                            f"repos/{repo}/actions/artifacts/{aid}/zip"],
                           stdout=f, check=True, timeout=120)

    return store(root, state, artifact, acquire, "github_api")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--snapshot", type=Path)
    src.add_argument("--run", type=int)
    p.add_argument("--repo", default=__import__("os").environ.get("GITHUB_REPOSITORY"))
    p.add_argument("--root", type=Path, required=True)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--sync", type=int, metavar="ARTIFACT_ID")
    mode.add_argument("--ingest", nargs=2, metavar=("ARTIFACT_ID", "ZIP"))
    args = p.parse_args()
    if args.run and not args.repo:
        p.error("--repo required outside GitHub Actions")
    state = json.loads(args.snapshot.read_text()) if args.snapshot else snapshot(args.repo, args.run)
    files = state["artifacts"]
    if args.sync is None and args.ingest is None:
        result = [inspect(args.root, state, a) for a in files]
    else:
        aid = args.sync if args.sync is not None else int(args.ingest[0])
        matches = [a for a in files if a["id"] == aid]
        if len(matches) != 1:
            p.error("Artifact must belong to the selected run")
        a = matches[0]
        if args.ingest:
            result = store(args.root, state, a, lambda path: shutil.copyfile(args.ingest[1], path), "ingest")
        else:
            result = download(args.root, state, a)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
