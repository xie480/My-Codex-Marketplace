"""Tests of merge invariants, offline replay and user-controlled history."""
import copy
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from memory_sync.records import MemoryStore, validate_package
from memory_sync.storage import ensure_safe_root, SyncError

def record(text="Quality first", **fields):
    """Generate a synthetic record, never real user data."""
    return {"id": "quality", "category": "preference", "project": None,
            "text": text, "confidence": "confirmed", "status": "active",
            "evidence": ["synthetic fixture"], **fields}


def package(source="dot", batch="batch-1", records=None, time="2026-12-25T02:00:00Z"):
    """Build a valid portable fixture."""
    return {"schema": 1, "source": source, "batch_id": batch, "observed_at": time,
            "coverage": "synthetic source", "records": [record()] if records is None else records}


class StoreTests(unittest.TestCase):
    """Verify actual persisted state and repeat operations against a temporary root."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get("MEMORY_SYNC_TEST_TMP"))
        base = Path(self.tmp.name)
        self.root = ensure_safe_root(base / "vault", base / "codex")
        self.store = MemoryStore(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_duplicate_replayed_after_reopen(self):
        first = self.store.apply(package())
        self.assertEqual(first["changed"], 1)
        self.store = MemoryStore(self.root)
        self.assertEqual(self.store.apply(package())["status"], "duplicate")
        self.assertEqual(self.store.status()["history_count"], 1)
        self.assertEqual(len(self.store.search()), 1)

    def test_new_batch_same_semantics_no_history(self):
        self.store.apply(package())
        result = self.store.apply(package(batch="batch-2", records=[record("Quality   first")], time="2026-12-26T02:00:00Z"))
        self.assertEqual(result["changed"], 0)
        self.assertEqual(self.store.status()["history_count"], 1)

    def test_stale_and_omitted_records_do_not_overwrite(self):
        self.store.apply(package(records=[record("Latest")], time="2026-12-26T02:00:00Z"))
        self.store.apply(package(batch="old", records=[record("Old")]))
        self.store.apply(package(batch="empty", records=[], time="2026-12-27T02:00:00Z"))
        self.assertEqual(self.store.search()[0]["text"], "Latest")

    def test_conflict_user_correction_and_no_overwrite(self):
        self.store.apply(package())
        self.store.apply(package(source="chatgpt", records=[record("Speed first")]))
        self.assertTrue(self.store.search()[0]["conflict"])
        self.store.correct(record("User chooses quality"))
        self.store.apply(package(source="chatgpt", batch="next", records=[record("Speed")], time="2026-12-27T02:00:00Z"))
        entry = self.store.search()[0]
        self.assertEqual(entry["text"], "User chooses quality")
        self.assertFalse(entry["conflict"])

    def test_forget_prevents_resurrection_and_export(self):
        self.store.apply(package())
        self.store.forget("quality")
        self.store.apply(package(source="chatgpt"))
        self.assertEqual(self.store.search(), [])
        self.assertNotIn("Quality first", (self.root / "preferences.md").read_text(encoding="utf-8"))
        self.assertEqual(self.store.status()["forgotten"], 1)

    def test_project_export_keeps_only_project(self):
        self.store.apply(package(records=[record("A", id="p-a", category="project", project="a"),
                                           record("B", id="p-b", category="project", project="b")]))
        self.assertEqual([x["id"] for x in self.store.search(project="a")], ["p-a"])
        self.assertTrue((self.root / "projects/a.md").exists())

    def test_restore_preview_then_confirm(self):
        self.store.apply(package())
        second = self.store.apply(package(batch="b2", records=[record("New")], time="2026-12-26T02:00:00Z"))
        preview = self.store.restore(second["history_id"], "quality", "before", False)
        self.assertEqual(preview["target"]["text"], "Quality first")
        self.assertEqual(self.store.search()[0]["text"], "New")
        self.store.restore(second["history_id"], "quality", "before", True)
        self.assertEqual(self.store.search()[0]["text"], "Quality first")

    def test_completed_task_not_reopened(self):
        self.store.apply(package(records=[record("Task", category="task")]))
        done = self.store.apply(package(batch="done", records=[record("Task", category="task", status="completed")], time="2026-12-26T02:00:00Z"))
        self.store.apply(package(source="chatgpt", records=[record("Task", category="task")]))
        with self.assertRaises(SyncError):
            self.store.restore(done["history_id"], "quality", "before", True)
        self.assertEqual(self.store.search()[0]["status"], "completed")

    def test_invalid_package_atomic_and_batch_collision(self):
        self.store.apply(package())
        original = copy.deepcopy(self.store.state)
        with self.assertRaises(SyncError):
            self.store.apply(package(records=[record("changed")]))
        with self.assertRaises(SyncError):
            self.store.apply(package(batch="invalid", records=[record(), record(id="../escape")]))
        self.assertEqual(self.store.state, original)

    def test_credentials_rejected_and_timestamp_required(self):
        with self.assertRaises(SyncError):
            validate_package(package(records=[record("api_key = ghp_" + "a" * 30)]))
        with self.assertRaises(SyncError):
            validate_package(package(time="2026-12-25T08:00:00"))

    def test_view_failure_replays_without_duplicate_history(self):
        with patch.object(MemoryStore, "render", side_effect=OSError("simulated")):
            with self.assertRaises(OSError):
                self.store.apply(package())
        self.store = MemoryStore(self.root)
        self.assertEqual(self.store.apply(package())["status"], "duplicate")
        self.assertEqual(self.store.status()["history_count"], 1)
        self.assertIn("Quality first", (self.root / "preferences.md").read_text(encoding="utf-8"))

    def test_history_integrity(self):
        self.store.apply(package())
        second = self.store.apply(package(batch="b2", records=[record("New")], time="2026-12-26T02:00:00Z"))
        (self.root / "history" / (second["history_id"] + ".json")).write_text("{}")
        with self.assertRaises(SyncError):
            self.store.restore(second["history_id"], "quality", "before", False)


if __name__ == "__main__":
    unittest.main()
