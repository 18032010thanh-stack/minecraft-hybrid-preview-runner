#!/usr/bin/env python3
"""Read-only Actions status plus an explicit, opt-in issue notification."""
import argparse
import datetime as dt
import json
import os
import re
import urllib.request
from pathlib import Path

API = "https://api.github.com"
ATTENTION = {"failure", "timed_out", "cancelled", "startup_failure", "action_required"}


def api(path, data=None):
    headers = {"Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28",
               "User-Agent": "render-control-v1"}
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if data is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(data).encode()
    with urllib.request.urlopen(urllib.request.Request(API + path, data=data, headers=headers), timeout=20) as response:
        return json.load(response)


def collect(get, path, key, query=""):
    out = []
    page = 1
    sep = "&" if query else "?"
    while True:
        response = get(f"{path}{query}{sep}per_page=100&page={page}")
        batch = response[key] if key else response
        out.extend(batch)
        if len(batch) < 100:
            return out
        page += 1


def snapshot(repo, run_id, get=api):
    root = f"/repos/{repo}/actions/runs/{run_id}"
    run = get(root)
    jobs = collect(get, root + "/jobs", "jobs", "?filter=latest")
    artifacts = collect(get, root + "/artifacts", "artifacts")
    rows = []
    for j in jobs:
        steps = j.get("steps") or []
        rows.append({
            "id": j["id"], "name": j["name"], "status": j["status"],
            "conclusion": j.get("conclusion"),
            "created_at": j.get("created_at"), "started_at": j.get("started_at"), "completed_at": j.get("completed_at"),
            "steps": [{k:s.get(k) for k in ("name","status","conclusion","started_at","completed_at")} for s in steps],
            "active_steps": [s["name"] for s in steps if s["status"] == "in_progress"],
            "failed_steps": [s["name"] for s in steps if s.get("conclusion") in ATTENTION],
            "url": j.get("html_url") or f"https://github.com/{repo}/actions/runs/{run_id}/job/{j['id']}"
        })
    files = [{"id": a["id"], "name": a["name"], "bytes": a.get("size_in_bytes"),
              "created_at": a.get("created_at"), "expires_at": a.get("expires_at"),
              "expired": a.get("expired", False), "digest": a.get("digest"),
              "url": f"https://github.com/{repo}/actions/runs/{run_id}/artifacts/{a['id']}"}
             for a in artifacts]
    return {"repository": repo, "run_id": run_id, "run_attempt": run.get("run_attempt", 1),
            "observed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "run_status": run["status"], "run_conclusion": run.get("conclusion"),
            "run_url": run["html_url"], "head_sha": run.get("head_sha"),
            "jobs": rows, "artifacts": files}


def clean(value):
    return str(value or "-").replace("|", r"\|").replace("\n", " ").replace("\r", " ").replace("@", "@\u200b")


def markdown(s):
    jobs = s["jobs"]
    count = lambda pred: sum(pred(j) for j in jobs)
    lines = [
        "# Render Control - status snapshot",
        f"Observed UTC: {s['observed_at']}",
        f"[Run {s['run_id']}]({s['run_url']}) / attempt {s['run_attempt']}",
        f"Run: **{clean(s['run_status'])} / {clean(s['run_conclusion'])}**",
        f"Success: {count(lambda j:j['conclusion']=='success')}; "
        f"attention: {count(lambda j:j['conclusion'] in ATTENTION)}; "
        f"running: {count(lambda j:j['status']=='in_progress')}; "
        f"other: {count(lambda j:j['status']!='in_progress' and j['conclusion']!='success' and j['conclusion'] not in ATTENTION)}.",
        "",
        "| Job | State | Active or failed steps |",
        "| --- | --- | --- |"
    ]
    for j in jobs:
        steps = "; ".join(j["failed_steps"] or j["active_steps"])
        lines.append(f"| [{clean(j['name'])}]({j['url']}) | {clean(j['conclusion'] or j['status'])} | {clean(steps)} |")
    lines += ["", "## Available artifacts"]
    available = [a for a in s["artifacts"] if not a["expired"]]
    if not available:
        lines.append("None observed.")
    for a in available:
        lines.append(f"- [{clean(a['name'])}]({a['url']}) - ID {a['id']}, {a['bytes']} bytes; expires {a['expires_at']}.")
    lines += ["", "Artifact available does not mean downloaded, decoded, or visually approved.",
              "A snapshot taken inside a reporting job can show the run still in progress."]
    return "\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"))
    p.add_argument("--run", type=int, required=True)
    p.add_argument("--json", type=Path)
    p.add_argument("--markdown", type=Path)
    p.add_argument("--issue", type=int, help="Opt-in post of status to one issue in this repo")
    p.add_argument("--mention", help="Optional GitHub login to notify; requires --issue")
    a = p.parse_args()
    if not a.repo or not re.fullmatch(r"[\w.-]+/[\w.-]+", a.repo) or a.run < 1:
        p.error("Invalid repository or run ID")
    if a.issue is not None and (a.issue < 1 or a.repo != os.environ.get("GITHUB_REPOSITORY")):
        p.error("Issue writes only allowed in the workflow's own repository")
    if a.mention and (not a.issue or not re.fullmatch(r"[A-Za-z0-9-]{1,39}", a.mention)):
        p.error("Invalid mention")
    s = snapshot(a.repo, a.run)
    report = markdown(s)
    if a.json:
        a.json.write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8")
    if a.markdown:
        a.markdown.write_text(report, encoding="utf-8")
    print(report, end="")
    if a.issue:
        path = f"/repos/{a.repo}/issues/{a.issue}/comments"
        marker = f"<!-- render-control:{a.run}:{s['run_attempt']} -->"
        # One end-of-workload notification per attempt; do not duplicate it on restart.
        comments = collect(api, path, None)
        if not any(marker in (c.get("body") or "") for c in comments):
            body = marker + "\n" + (f"@{a.mention} " if a.mention else "") + "Render Control report.\n\n" + report
            comment = api(path, {"body": body})
            print("NOTIFICATION_COMMENT=" + comment["html_url"])
        else:
            print("NOTIFICATION_ALREADY_POSTED")


if __name__ == "__main__":
    main()
