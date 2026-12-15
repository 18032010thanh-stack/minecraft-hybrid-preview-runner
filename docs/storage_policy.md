# Minecraft Hybrid storage and recovery

The user confirmed Stage 2 on 15 December 2026 and authorized safe cleanup inside this project. This policy applies only to `lufyffq/T-m-t-i-nguy-n-x-n`, branch `minecraft-hybrid-11-20261215`. Other branches/projects are excluded from cleanup even when their storage appears in repository totals.

## Where each result belongs

| Content | Storage and proof |
| --- | --- |
| Source, importer, rig code, manifests, Knowledge Master, compact metrics | Git commit on the existing project branch; preserve parent history. |
| Render frames, preview video, large geometry cache, Blender checkpoint | Actions artifact or a verified durable release asset where public redistribution is permitted. Record artifact/release ID, SHA-256, byte count, version, commit, expiry and a successful restore check. |
| Final video, approved baseline, latest recoverable checkpoint | Protected. An expiring artifact alone is insufficient for long-term retention: preserve a verified durable copy before expiry. |
| Reference video, Minecraft resources/audio, other materials without confirmed public redistribution rights | Keep in the authorized private Library or other approved private location. Commit only source identifiers, hashes and restore instructions. A public-repository Actions artifact is not a private alternative. |
| Reproducible temporary output | Delete locally only after a verified checkpoint exists and no dependent task uses it. |

Do not commit large render sequences to Git history. Bundle per video/scene/batch, compare hashes, and upload only changed bytes. Geometry that can reproduce copyrighted reference images still needs the same distribution review as its input.

## Before a render batch

Run from the project root:

```bash
python tools/storage_control.py preflight --incoming-bytes 134217728 --max-batch-bytes 268435456 --runner ubuntu-24.04 --output evidence/storage_preflight.json
```

`--incoming-bytes` must come from a measured sample or an explicit conservative batch estimate, including frames, blend files and video bundles. The numbers above illustrate a bounded 128 MiB request, not a measured estimate for this project. Split or revise a batch that exceeds its declared cap. Preflight inventories Git metadata, all pages of artifacts/caches/releases, active project runs and current-tree LFS pointers. It records unknown fields if an API is unavailable; unknown is never reported as zero or unlimited.

The connected chat GitHub API does not expose account billing or cache endpoints. On an authorized GitHub runner the script uses `GITHUB_TOKEN` with `actions: read` to attempt cache collection. It does not need or request account billing access to continue a small, bounded batch on standard public Ubuntu CPU runners. It blocks private/unverified repository status and unrecognized/custom/paid runner labels. It never increases cache limits, switches billing settings, purchases capacity or creates repositories. A bounded preflight is not a guarantee of unlimited or cost-free account storage.

For offline evaluation of a previously collected inventory:

```bash
python tools/storage_control.py preflight --snapshot evidence/storage_live.json --incoming-bytes 134217728 --output evidence/storage_preflight.json
```

Refresh before a large upload. An offline inventory is never accepted for actual deletion.

## Safe automatic cleanup

All inherited R1–R5 artifacts start protected because they have not been classified for retirement. Hash comparison found no byte-identical archive duplicates in the initial inventory. A later revision, different size or successful workflow alone does not prove that an older artifact is disposable.

Dry run:

```bash
python tools/storage_control.py cleanup --registry evidence/storage_registry.json --output evidence/storage_cleanup_plan.json
```

Actual cleanup is available to the authorized executor via `--apply`, with `actions: write`. It remains disabled unless the registry establishes all of the following for each individual ID:

- Exact project scope, settled QA and no protection as final/baseline/source/reusable asset/rig/animation/Blender/Knowledge Master/timeline/audit/latest checkpoint.
- Explicit `in_use: false`, `dependencies_cleared: true` and `references_checked_commit` equal to the live branch commit.
- Reason `identical_archive` or `verified_superseded` with a replacement present in the same project inventory.
- Replacement restored successfully, passed QA, covers all retired content, and has a recorded verification receipt. Artifacts require a matching SHA-256 and at least seven days of remaining retention; caches require the verified version.
- No active project run other than the cleanup job itself. A replacement used by another candidate is retained. The current Blender runtime cache key remains protected.

Unknown QA/usage, missing proof, stale dependency clearance or unavailable active-run inventory means retain. This deliberately makes automatic cleanup conservative while rendering, analysis and upload can continue independently. Never set these proof fields to satisfy the script without doing the underlying verification.

Deletion rechecks live state before every object, deletes only its exact artifact/cache ID, then verifies absence in a complete refreshed inventory. It never rewrites Git history, force pushes, deletes releases or touches another project's resources. An uncertain mutation stops without retrying. The log separates confirmed removed object bytes from quota/billing-meter reclamation; the latter remains unknown until measured, because storage meters can lag.

## Registry proof example

```json
{
  "resources": {
    "artifact:OLD_ID": {
      "class": "preview",
      "qa_state": "passed",
      "in_use": false,
      "dependencies_cleared": true,
      "references_checked_commit": "LIVE_COMMIT_SHA",
      "deletion_reason": "verified_superseded",
      "replacement": {
        "id": 123,
        "restored": true,
        "qa_state": "passed",
        "content_coverage": "full",
        "sha256": "ARCHIVE_SHA256_WITHOUT_PREFIX",
        "verified_at": "ACTUAL_UTC_TIMESTAMP",
        "verification_receipt": "evidence/actual_restore_check.json"
      }
    }
  }
}
```

The example is a schema illustration, not deletion authorization for any real ID. Remove an ID from the protection list only after it is no longer protected under the user's rules and the replacement is fully verified. Keep source/rig/asset and final-containing bundles protected rather than treating them as disposable previews.

## Checkpoint and transfer records

`STORAGE_MANAGEMENT.jsonl` records inventory time, before/after bytes, retained counts, reasons, candidate/deleted IDs, missing quota information and verified deletion evidence. Record a completed transfer with its actual duration and durable receipt:

```bash
python tools/storage_control.py record-transfer --transfer-direction upload --transfer-file path/to/bundle.zip --elapsed-seconds 12.4 --destination-receipt evidence/upload_receipt.json
```

The receipt must exist in durable project records and identify a verified destination, not a signed download URL. For an upload avoided by matching an existing hash, use `--transfer-direction skipped_duplicate`; the actual file byte count is recorded as avoided upload bytes. Do not report an attempted transfer as completed.

Inspect artifact expiry on every inventory. Preserve the newest recoverable checkpoint and any pending-QA/final/baseline artifact at least 72 hours before expiry. If unattended monitoring is unavailable, write the exact deadline and restore source into the handoff rather than promising a background watcher. Keep the latest registry and receipts in a Git commit; files in scratch alone are not durable checkpoints.

## Verified initial snapshot

`evidence/storage_live.json` records the 15 December 2026 connector inventory: repository metadata size 24,178 KiB; 146 repository artifacts totaling 3,747,001,026 bytes; 18 Minecraft artifacts totaling 62,811,636 bytes; no releases. Minecraft artifacts expire on 29 December 2026. No object was deleted. Account allowance, remaining quota and cache storage remain unverified in that snapshot.

## Primary API references

- [GitHub Actions artifact API](https://docs.github.com/en/rest/actions/artifacts)
- [GitHub Actions cache API](https://docs.github.com/en/rest/actions/cache)
- [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)

Cache usage values may lag by about five minutes. Public standard runner compute and storage billing must be evaluated separately; do not derive the user's account plan or storage headroom from a generic published allowance.
