"""Safety checks for destructive cleanup boundaries; no network calls."""
import datetime as dt
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("storage_control", Path(__file__).parents[1] / "tools" / "storage_control.py")
storage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(storage)


class CleanupBoundaries(unittest.TestCase):
    def setUp(self):
        self.now = dt.datetime(2026, 12, 15, tzinfo=dt.timezone.utc)
        self.snapshot = {
            "repository": storage.REPOSITORY, "branch": storage.BRANCH,
            "private": False, "head_sha": "a" * 40,
            "artifacts": {"complete": True, "total_bytes": 200, "project": [
                {"id": 1, "name": "minecraft-preview-old", "size_in_bytes": 100, "digest": "sha256:" + "b" * 64, "expires_at": "2027-01-01T00:00:00Z"},
                {"id": 2, "name": "minecraft-preview-new", "size_in_bytes": 100, "digest": "sha256:" + "b" * 64, "expires_at": "2027-01-02T00:00:00Z"},
            ]},
            "caches": {"complete": True, "project": []},
            "runs": {"complete": True, "active": []}, "quota": {},
        }
        self.registry = {
            "repository": storage.REPOSITORY, "branch": storage.BRANCH,
            "stage2_authorized": True, "resources": {"artifact:1": {
                "class": "preview", "qa_state": "passed", "in_use": False,
                "dependencies_cleared": True, "references_checked_commit": "a" * 40,
                "deletion_reason": "identical_archive", "replacement": {
                    "id": 2, "restored": True, "qa_state": "passed",
                    "content_coverage": "full", "sha256": "b" * 64,
                    "verified_at": "2026-12-15T00:00:00Z",
                    "verification_receipt": "evidence/restore-check.json",
                },
            }},
        }

    def plan(self):
        return storage.cleanup_plan(self.snapshot, self.registry, self.now)

    def test_only_verified_old_duplicate_is_eligible(self):
        plan = self.plan()
        self.assertEqual([row["id"] for row in plan["candidates"]], [1])
        self.assertEqual(plan["confirmed_deleted_bytes"], 0)

    def test_unknown_qa_is_protected(self):
        self.registry["resources"]["artifact:1"]["qa_state"] = "pending"
        self.assertEqual(self.plan()["candidates"], [])

    def test_final_and_latest_checkpoint_are_protected(self):
        self.snapshot["artifacts"]["project"][0]["name"] = "minecraft-FINAL"
        self.assertEqual(self.plan()["candidates"], [])
        self.snapshot["artifacts"]["project"][0]["name"] = "minecraft-preview"
        self.registry["checkpoints"] = [{"latest_recoverable": True, "artifact_ids": [1], "qa_state": "passed"}]
        self.assertEqual(self.plan()["candidates"], [])

    def test_active_run_blocks_deletion(self):
        self.snapshot["runs"]["active"] = [{"id": 123, "status": "in_progress"}]
        self.assertTrue(self.plan()["blockers"])

    def test_missing_run_inventory_blocks_deletion(self):
        self.snapshot["runs"]["complete"] = False
        self.assertTrue(self.plan()["blockers"])

    def test_cross_project_scope_rejected(self):
        self.snapshot["branch"] = "another-project"
        with self.assertRaises(ValueError):
            self.plan()

    def test_stale_dependency_clearance_protected(self):
        self.snapshot["head_sha"] = "c" * 40
        self.assertEqual(self.plan()["candidates"], [])

    def test_changed_digest_or_unverified_restore_protected(self):
        record = self.registry["resources"]["artifact:1"]
        record["replacement"]["sha256"] = "c" * 64
        self.assertEqual(self.plan()["candidates"], [])
        record["replacement"]["sha256"] = "b" * 64
        record["replacement"]["restored"] = False
        self.assertEqual(self.plan()["candidates"], [])

    def test_short_lived_replacement_is_protected(self):
        self.snapshot["artifacts"]["project"][1]["expires_at"] = "2026-12-16T00:00:00Z"
        self.assertEqual(self.plan()["candidates"], [])

    def test_paid_runner_blocked_unknown_quota_bounded_public_allowed(self):
        self.assertEqual(storage.preflight(self.snapshot, 1024, "ubuntu-24.04", 2048)["decision"], "allow_bounded_public_standard")
        self.assertEqual(storage.preflight(self.snapshot, 1024, "paid-gpu-runner", 2048)["decision"], "blocked")
        self.assertEqual(storage.preflight(self.snapshot, 4096, "ubuntu-24.04", 2048)["decision"], "blocked")


if __name__ == "__main__":
    unittest.main()
