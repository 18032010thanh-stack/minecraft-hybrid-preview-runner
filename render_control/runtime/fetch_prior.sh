#!/usr/bin/env bash
# Explicit history only. Cross-run receipts will be checked against current dependencies.
set -euo pipefail
out="${1:?output directory}"; mkdir -p "$out"
ids="${RUN_IDS:-}"; [[ -z "$ids" ]] && exit 0
[[ "$ids" =~ ^[1-9][0-9]*(,[1-9][0-9]*)*$ ]] || { echo 'Invalid run IDs' >&2; exit 2; }
IFS=, read -ra entries <<< "$ids"
((${#entries[@]} <= 10)) || { echo 'Select at most 10 prior runs' >&2; exit 2; }
for id in "${entries[@]}"; do
  timeout 300 gh run download "$id" --repo "${GITHUB_REPOSITORY:?}" --pattern 'render-frames-*' --dir "$out/$id"
done
