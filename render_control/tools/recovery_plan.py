#!/usr/bin/env python3
"""Plan targeted recovery from a timestamped Actions status snapshot.

Read-only. Never dispatches, cancels or reruns a job.
A failed step is not enough evidence to identify a transient failure.
"""
import argparse
import json
from pathlib import Path
from status import snapshot

ATTENTION = {"failure", "timed_out", "cancelled", "startup_failure", "action_required"}
TRANSIENT = {"confirmed_network_timeout", "confirmed_runner_startup", "confirmed_service_unavailable"}
BLOCKED = {"invalid_input", "checksum_mismatch", "out_of_memory", "code_error",
           "permission_denied", "expired_asset", "quality_failure"}


def plan(state, evidence=None, max_attempts=2):
    evidence = evidence or {}
    attempt = int(state.get("run_attempt", 1))
    terminal = state["run_status"] == "completed"
    rows = []
    for job in state["jobs"]:
        jid = job["id"]
        result = job.get("conclusion")
        info = evidence.get(str(jid), {})
        reason = info.get("classification")
        source = info.get("source")
        # Evidence must identify the exact job and attempt. Never infer from name.
        trusted = (info.get("job_id") == jid and info.get("run_attempt") == attempt
                   and isinstance(source, str) and bool(source.strip()))
        if result == "success":
            action, detail = "KEEP", "Preserve successful output; check its receipt separately."
        elif result == "skipped":
            action, detail = "SKIP", "Not a failed workload."
        elif job["status"] != "completed":
            action, detail = "WAIT", "Job is not terminal."
        elif result not in ATTENTION:
            action, detail = "REVIEW", "Unexpected conclusion."
        elif trusted and reason in {"confirmed_chunk_deadline", "confirmed_resource_mismatch"}:
            action, detail = "REPARTITION_FIRST", "Recover valid frames; adjust measured budget or authorized compatible pool; preserve stateful ranges."
        elif trusted and reason in BLOCKED:
            action, detail = "FIX_FIRST", reason
        elif not terminal:
            action, detail = "REVIEW_NOW", "Inspect failed step now; native rerun may require terminal run."
        elif attempt >= max_attempts:
            action, detail = "FIX_FIRST", "Attempt budget exhausted."
        elif trusted and reason in TRANSIENT and result in {"failure", "startup_failure", "timed_out"}:
            action, detail = "RETRY_CANDIDATE", reason
        else:
            action, detail = "REVIEW", "No verified transient cause. Do not blindly retry."
        rows.append({"job_id": jid, "name": job["name"], "conclusion": result,
                     "action": action, "reason": detail, "evidence": source if trusted else None,
                     "failed_steps": job.get("failed_steps", []),
                     "url": job.get("url")})
    return {"repository": state["repository"], "run_id": state["run_id"],
            "run_attempt": attempt, "observed_at": state.get("observed_at"),
            "run_status": state["run_status"], "head_sha": state.get("head_sha"),
            "jobs": rows, "retry_candidates": [r["job_id"] for r in rows if r["action"] == "RETRY_CANDIDATE"],
            "repartition_candidates": [r["job_id"] for r in rows if r["action"] == "REPARTITION_FIRST"],
            "recovery_steps": ["Ingest valid partial PNG receipts from terminal jobs; do not duplicate active work.", "Fix deterministic input/code/quality failures before scheduling.", "Run renderctl.py plan against the current lock and recovered caches, not the old entire batch.", "Use portfolio.py to propose a compatible free pool from explicit authorization and fresh capacity; never evade quotas."],
            "notice": "Read-only plan. Refresh status and verify logs before a native targeted retry; dependent jobs may also rerun."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--snapshot", type=Path)
    source.add_argument("--run", type=int)
    p.add_argument("--repo", default=__import__("os").environ.get("GITHUB_REPOSITORY"))
    p.add_argument("--evidence", type=Path)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    if args.run and not args.repo:
        p.error("--repo required outside GitHub Actions")
    state = json.loads(args.snapshot.read_text()) if args.snapshot else snapshot(args.repo, args.run)
    evidence = json.loads(args.evidence.read_text()) if args.evidence else {}
    result = plan(state, evidence)
    payload = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")


if __name__ == "__main__":
    main()
