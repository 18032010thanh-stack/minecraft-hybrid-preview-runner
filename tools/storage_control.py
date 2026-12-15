#!/usr/bin/env python3
"""Bounded storage preflight and conservative cleanup for Minecraft Hybrid.

No mutation is the default. Cleanup requires a fresh live inventory, --apply,
Stage 2 authorization and a committed registry with verified replacement proof.
This script never changes billing, retention limits, Git refs, releases or LFS.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

REPOSITORY = "lufyffq/T-m-t-i-nguy-n-x-n"
BRANCH = "minecraft-hybrid-11-20261215"
REF = "refs/heads/" + BRANCH
API = "https://api.github.com/repos/" + REPOSITORY
STANDARD_PUBLIC_RUNNERS = {"ubuntu-24.04", "ubuntu-22.04"}
PROTECTED_NAME = re.compile(r"final|baseline|checkpoint|source|rig|animation|asset|knowledge|timeline|audit|blend", re.I)
PROTECTED_CLASSES = {"final", "baseline", "source", "asset", "rig", "animation", "blend", "checkpoint", "knowledge", "timeline", "audit", "qa_evidence"}


def utcnow():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_time(value):
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def append_event(path, event):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"timestamp": utcnow(), "repository": REPOSITORY, "branch": BRANCH, **event}
    with path.open("a", encoding="utf-8") as output:
        fcntl.flock(output.fileno(), fcntl.LOCK_EX)
        output.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")
        output.flush()
        os.fsync(output.fileno())
        fcntl.flock(output.fileno(), fcntl.LOCK_UN)


class APIError(RuntimeError):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class GitHub:
    def __init__(self, token=None):
        self.token = token or os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")

    def request(self, suffix, method="GET"):
        if not suffix.startswith("/") and suffix:
            raise ValueError("Repository-relative API path required")
        if method not in {"GET", "DELETE"}:
            raise ValueError("Only inventory GET and individually validated DELETE are supported")
        if method == "DELETE" and not re.fullmatch(r"/actions/(artifacts|caches)/[0-9]+", suffix):
            raise ValueError("Deletion is limited to one artifact/cache ID")
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2026-03-10", "User-Agent": "minecraft-hybrid-storage-control/1"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        try:
            with urllib.request.urlopen(urllib.request.Request(API + suffix, headers=headers, method=method), timeout=30) as response:
                raw = response.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as error:
            raise APIError(error.code, "GitHub returned HTTP " + str(error.code)) from None
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            # No retry after an uncertain mutation; never print headers or tokens.
            raise APIError(None, "GitHub transport failed: " + type(error).__name__) from None

    def pages(self, suffix, field=None):
        values = []
        expected = None
        separator = "&" if "?" in suffix else "?"
        for page in range(1, 101):
            result = self.request(f"{suffix}{separator}per_page=100&page={page}")
            if field:
                expected = result.get("total_count", expected)
                items = result[field]
            else:
                items = result
            values.extend(items)
            if len(items) < 100:
                if expected is not None and len(values) != expected:
                    raise APIError(None, "Inventory changed during pagination; repeat before cleanup")
                return values
        raise APIError(None, "Inventory page bound exceeded; completeness unknown")

    def active_runs(self):
        # Query each live state, avoiding a scan of all completed run history.
        states = ("queued", "in_progress", "waiting", "requested", "pending")
        found = {}
        for state in states:
            suffix = "/actions/runs?" + urllib.parse.urlencode({"branch": BRANCH, "status": state})
            for run in self.pages(suffix, "workflow_runs"):
                if run.get("head_branch") == BRANCH and run.get("status") != "completed":
                    found[run["id"]] = {key: run.get(key) for key in ("id", "status", "head_sha", "head_branch")}
        return list(found.values())


def scoped(snapshot, registry=None):
    for obj in [snapshot] + ([registry] if registry is not None else []):
        if obj.get("repository") != REPOSITORY or obj.get("branch") != BRANCH:
            raise ValueError("Storage operation outside the authorized Minecraft project")


def collect(client):
    started = time.monotonic()
    snapshot = {"schema_version": 1, "checked_at": utcnow(), "repository": REPOSITORY, "branch": BRANCH}
    jobs = {
        "repository": lambda: client.request(""),
        "head": lambda: client.request("/branches/" + urllib.parse.quote(BRANCH, safe="")),
        "artifacts": lambda: client.pages("/actions/artifacts", "artifacts"),
        "caches": lambda: client.pages("/actions/caches", "actions_caches"),
        "cache_limit": lambda: client.request("/actions/cache/storage-limit"),
        "releases": lambda: client.pages("/releases"),
        "active_runs": client.active_runs,
    }
    results, errors = {}, {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
        futures = {executor.submit(action): key for key, action in jobs.items()}
        for future in concurrent.futures.as_completed(futures):
            key = futures[future]
            try:
                results[key] = future.result()
            except Exception as error:
                errors[key] = {"status": getattr(error, "status", None), "reason": str(error)}
    repo = results.get("repository", {})
    snapshot.update(private=repo.get("private"), repository_size_kib=repo.get("size"), repository_size_bytes_approx=repo["size"] * 1024 if "size" in repo else None, head_sha=results.get("head", {}).get("commit", {}).get("sha"))
    for kind, project_filter in (("artifacts", lambda row: row.get("workflow_run", {}).get("head_branch") == BRANCH), ("caches", lambda row: row.get("ref") == REF)):
        rows = results.get(kind)
        selected = [row for row in rows or [] if project_filter(row)]
        snapshot[kind] = {"complete": rows is not None, "total_count": len(rows) if rows is not None else None, "total_bytes": sum(row["size_in_bytes"] for row in rows) if rows is not None else None, "project_count": len(selected) if rows is not None else None, "project_bytes": sum(row["size_in_bytes"] for row in selected) if rows is not None else None, "project": selected, "error": errors.get(kind)}
    releases = results.get("releases")
    snapshot["releases"] = {"complete": releases is not None, "total_count": len(releases) if releases is not None else None, "total_asset_bytes": sum(asset["size"] for release in releases for asset in release.get("assets", [])) if releases is not None else None, "error": errors.get("releases")}
    snapshot["runs"] = {"complete": "active_runs" in results, "active": results.get("active_runs", []), "error": errors.get("active_runs")}
    limit_gb = results.get("cache_limit", {}).get("max_cache_size_gb")
    snapshot["quota"] = {"artifact_remaining_bytes": None, "cache_limit_gb": limit_gb, "lfs_remaining_bytes": None, "cost_exposure": "unknown", "reason": "Account billing is not inferred from repository inventory. Limits and paid settings are never changed."}
    try:
        pointer_scan = subprocess.run(["git", "grep", "-I", "-l", "^version https://git-lfs.github.com/spec/v1$", "HEAD", "--", "."], capture_output=True, text=True, check=False)
        snapshot["git_lfs"] = {"current_tree_tracking_detected": bool(pointer_scan.stdout) if pointer_scan.returncode in (0, 1) else None, "current_tree_pointer_paths": pointer_scan.stdout.splitlines(), "account_usage_bytes": None, "account_quota_remaining_bytes": None}
    except OSError:
        snapshot["git_lfs"] = {"current_tree_tracking_detected": None, "account_usage_bytes": None, "account_quota_remaining_bytes": None}
    snapshot["errors"] = errors
    snapshot["collection_seconds"] = round(time.monotonic() - started, 3)
    return snapshot


def preflight(snapshot, incoming_bytes, runner, maximum_batch_bytes):
    scoped(snapshot)
    reasons = []
    if incoming_bytes < 0 or maximum_batch_bytes < 1:
        raise ValueError("Byte estimates must be nonnegative, and batch cap positive")
    if snapshot.get("private") is not False:
        reasons.append("Public repository status is unverified")
    if runner not in STANDARD_PUBLIC_RUNNERS:
        reasons.append("Only explicit standard public Ubuntu runner labels are authorized")
    if incoming_bytes > maximum_batch_bytes:
        reasons.append("Split this batch: its estimate exceeds the declared batch cap")
    remaining = snapshot.get("quota", {}).get("artifact_remaining_bytes")
    if remaining is not None and incoming_bytes > remaining:
        reasons.append("Incoming bytes exceed verified artifact headroom")
    current = snapshot.get("artifacts", {}).get("total_bytes")
    now = dt.datetime.now(dt.timezone.utc)
    preservation = [{"id": row["id"], "name": row.get("name"), "expires_at": row.get("expires_at"), "action": "verify a durable restore copy before expiry"} for row in snapshot.get("artifacts", {}).get("project", []) if row.get("expired") or row.get("expires_at") and parse_time(row["expires_at"]) <= now + dt.timedelta(hours=72)]
    return {"decision": "blocked" if reasons else "allow_bounded_public_standard", "reasons": reasons, "runner": runner, "incoming_estimate_bytes": incoming_bytes, "maximum_batch_bytes": maximum_batch_bytes, "repository_artifact_bytes_before": current, "repository_artifact_bytes_projected": current + incoming_bytes if current is not None else None, "verified_quota_remaining_bytes": remaining, "quota_status": "known" if remaining is not None else "unknown", "expiry_preservation_alerts": preservation, "paid_settings_changed": False, "note": "Unknown quota does not stop a bounded standard-CPU public batch. This is not a claim that account storage is unlimited or free."}


def cleanup_plan(snapshot, registry, now=None):
    scoped(snapshot, registry)
    now = now or dt.datetime.now(dt.timezone.utc)
    blockers, candidates, preserved = [], [], []
    if registry.get("stage2_authorized") is not True:
        blockers.append("Stage 2 authorization missing")
    if not snapshot.get("runs", {}).get("complete"):
        blockers.append("Active-run inventory incomplete")
    active = [run for run in snapshot.get("runs", {}).get("active", []) if str(run["id"]) != os.environ.get("GITHUB_RUN_ID")]
    if active:
        blockers.append("Project workflows are active; postpone deletion")
    for kind in ("artifact", "cache"):
        bucket = snapshot.get(kind + "s", {})
        if not bucket.get("complete"):
            continue
        rows = {row["id"]: row for row in bucket.get("project", [])}
        protected = set(registry.get("protected_" + kind + "_ids", []))
        if kind == "artifact":
            for checkpoint in registry.get("checkpoints", []):
                if checkpoint.get("latest_recoverable") or checkpoint.get("qa_state") in ("pending", "unknown", None):
                    protected.update(checkpoint.get("artifact_ids", []))
        for identifier, row in rows.items():
            reason = None
            record = registry.get("resources", {}).get(f"{kind}:{identifier}", {})
            if identifier in protected:
                reason = "explicit protection or recoverable/pending-QA checkpoint"
            elif kind == "artifact" and PROTECTED_NAME.search(row.get("name", "")):
                reason = "protected artifact name"
            elif kind == "cache" and row.get("key") in registry.get("protected_cache_keys", []):
                reason = "cache key used by current workflow"
            elif record.get("class") in PROTECTED_CLASSES:
                reason = "protected resource class"
            elif record.get("qa_state") not in ("passed", "rejected", "not_required"):
                reason = "QA pending or unknown"
            elif record.get("in_use") is not False or record.get("dependencies_cleared") is not True:
                reason = "usage/dependency clearance missing"
            elif record.get("references_checked_commit") != snapshot.get("head_sha") or not snapshot.get("head_sha"):
                reason = "dependency clearance does not match current commit"
            elif record.get("deletion_reason") not in ("identical_archive", "verified_superseded"):
                reason = "no supported replacement reason"
            replacement = record.get("replacement", {})
            target = rows.get(replacement.get("id"))
            if reason is None:
                if not target or target["id"] == identifier or target.get("expired"):
                    reason = "replacement missing, expired or same object"
                elif replacement.get("restored") is not True or replacement.get("qa_state") != "passed" or replacement.get("content_coverage") != "full":
                    reason = "replacement restore/QA/content coverage unverified"
                elif not replacement.get("verification_receipt") or not replacement.get("verified_at"):
                    reason = "replacement verification evidence missing"
                elif kind == "artifact":
                    digest = target.get("digest")
                    if not digest or replacement.get("sha256") != digest.removeprefix("sha256:"):
                        reason = "replacement digest proof missing or mismatched"
                    elif record["deletion_reason"] == "identical_archive" and (row.get("digest") != digest or row.get("size_in_bytes") != target.get("size_in_bytes")):
                        reason = "archives are not byte-identical"
                    elif not target.get("expires_at") or parse_time(target["expires_at"]) <= now + dt.timedelta(days=7):
                        reason = "replacement lacks seven days of retention"
                elif replacement.get("version") != target.get("version"):
                    reason = "cache replacement version unverified"
            if reason:
                preserved.append({"kind": kind, "id": identifier, "reason": reason})
            else:
                candidates.append({"kind": kind, "id": identifier, "size_in_bytes": row["size_in_bytes"], "reason": record["deletion_reason"], "replacement_id": target["id"], "fingerprint": row.get("digest") or row.get("version"), "name": row.get("name") or row.get("key")})
    # Never delete a replacement selected by another candidate in this batch.
    targets = {(row["kind"], row["replacement_id"]) for row in candidates}
    final = []
    for row in candidates:
        if (row["kind"], row["id"]) in targets:
            preserved.append({"kind": row["kind"], "id": row["id"], "reason": "replacement for another cleanup candidate"})
        else:
            final.append(row)
    return {"blockers": blockers, "candidates": final, "preserved": preserved, "candidate_bytes": sum(row["size_in_bytes"] for row in final), "deleted": [], "confirmed_deleted_bytes": 0}


def apply_cleanup(client, registry, log_path):
    if not client.token:
        raise ValueError("Authenticated Actions write permission is required; no credential is requested or inferred")
    before = collect(client)
    plan = cleanup_plan(before, registry)
    append_event(log_path, {"event": "cleanup_preflight", "mode": "apply", "inventory": before, "plan": plan})
    if plan["blockers"]:
        return plan
    for candidate in plan["candidates"]:
        # Recheck all dependencies before every mutation, not only once per batch.
        fresh = collect(client)
        allowed = cleanup_plan(fresh, registry)
        match = next((row for row in allowed["candidates"] if row == candidate), None)
        if allowed["blockers"] or match is None:
            append_event(log_path, {"event": "cleanup_skipped", "candidate": candidate, "reason": "Live state changed"})
            continue
        suffix = f"/actions/{candidate['kind']}s/{candidate['id']}"
        try:
            client.request(suffix, method="DELETE")
        except APIError as error:
            append_event(log_path, {"event": "cleanup_uncertain", "candidate": candidate, "reason": str(error), "actual_reclaimed_bytes": None})
            raise
        # Absence in a complete refreshed list verifies removal. Billing meters may lag.
        after = collect(client)
        bucket = after.get(candidate["kind"] + "s", {})
        absent = bucket.get("complete") and candidate["id"] not in {row["id"] for row in bucket.get("project", [])}
        append_event(log_path, {"event": "cleanup_result", "candidate": candidate, "verified_absent": bool(absent), "inventory_before_bytes": fresh[candidate["kind"] + "s"].get("total_bytes"), "inventory_after_bytes": bucket.get("total_bytes"), "confirmed_deleted_object_bytes": candidate["size_in_bytes"] if absent else None, "actual_quota_reclaimed_bytes": None, "note": "Object removal and quota/billing-meter reclamation are different measurements."})
        if absent:
            plan["deleted"].append(candidate)
            plan["confirmed_deleted_bytes"] += candidate["size_in_bytes"]
        else:
            raise RuntimeError("Deletion outcome unverified; stop without retrying")
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("snapshot", "preflight", "cleanup", "record-transfer"))
    parser.add_argument("--snapshot", help="Read an existing inventory for a dry run/preflight only")
    parser.add_argument("--registry", default="evidence/storage_registry.json")
    parser.add_argument("--output", default="evidence/storage_result.json")
    parser.add_argument("--log", default="STORAGE_MANAGEMENT.jsonl")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--incoming-bytes", type=int, default=0)
    parser.add_argument("--max-batch-bytes", type=int, default=256 * 1024 * 1024)
    parser.add_argument("--runner", default="ubuntu-24.04")
    parser.add_argument("--transfer-direction", choices=("upload", "download", "skipped_duplicate"))
    parser.add_argument("--transfer-file")
    parser.add_argument("--elapsed-seconds", type=float)
    parser.add_argument("--destination-receipt")
    args = parser.parse_args()
    if args.apply and (args.command != "cleanup" or args.snapshot):
        parser.error("--apply is only valid for cleanup using fresh live inventory")
    client = GitHub()
    if args.command == "record-transfer":
        if not args.transfer_direction or not args.transfer_file or args.elapsed_seconds is None or args.elapsed_seconds < 0 or not args.destination_receipt:
            parser.error("A completed transfer requires direction, file, elapsed seconds and a verified destination receipt")
        path = Path(args.transfer_file)
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        result = {"event": "transfer", "direction": args.transfer_direction, "file": path.name, "bytes": path.stat().st_size, "sha256": digest.hexdigest(), "elapsed_seconds": args.elapsed_seconds, "destination_receipt": args.destination_receipt, "avoided_upload_bytes": path.stat().st_size if args.transfer_direction == "skipped_duplicate" else 0}
    elif args.command == "cleanup" and args.apply:
        result = apply_cleanup(client, load_json(args.registry), args.log)
    else:
        snapshot = load_json(args.snapshot) if args.snapshot else collect(client)
        scoped(snapshot)
        if args.command == "snapshot":
            result = snapshot
        elif args.command == "preflight":
            result = preflight(snapshot, args.incoming_bytes, args.runner, args.max_batch_bytes)
            result["inventory"] = snapshot
        else:
            result = cleanup_plan(snapshot, load_json(args.registry))
            result["mode"] = "dry_run"
    write_json(args.output, result)
    append_event(args.log, {"event": args.command, "mode": "apply" if args.apply else "read_only", "result": result})
    print(json.dumps({key: result[key] for key in ("decision", "mode", "blockers", "candidate_bytes", "confirmed_deleted_bytes", "quota_status") if key in result}, ensure_ascii=False))
    if result.get("decision") == "blocked":
        return 2
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, APIError, RuntimeError) as error:
        print("storage_control: " + str(error), file=sys.stderr)
        raise SystemExit(2)
