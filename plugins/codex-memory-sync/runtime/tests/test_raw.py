"""Behavioral tests for local-only raw Codex backups."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from memory_sync.raw import sync_codex
from memory_sync.storage import ensure_safe_root, read_json, store_lock, SyncError


class RawTests(unittest.TestCase):
    """Exercise hash comparison, input boundaries and partial recovery."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get("MEMORY_SYNC_TEST_TMP"))
        self.base = Path(self.tmp.name)
        self.home = self.base / "codex"
        self.source = self.home / "memories"
        self.source.mkdir(parents=True)
        self.root = ensure_safe_root(self.base / "backup", self.home)

    def tearDown(self):
        self.tmp.cleanup()

    def sync(self):
        with store_lock(self.root):
            return sync_codex(self.root, self.home)

    def test_byte_identical_incremental_and_missing_preserved(self):
        source = self.source / "MEMORY.md"
        source.write_bytes(b"one\r\n")
        first = self.sync()
        target = self.root / "raw/codex/memories/MEMORY.md"
        self.assertEqual(first["copied"], 1)
        self.assertEqual(target.read_bytes(), b"one\r\n")
        self.assertEqual(self.sync()["unchanged"], 1)
        source.write_bytes(b"two\n")
        self.assertEqual(self.sync()["copied"], 1)
        source.unlink()
        self.assertEqual(self.sync()["missing"], 1)
        self.assertEqual(target.read_bytes(), b"two\n")

    def test_exclusion_and_secret_detection(self):
        (self.source / "auth.json").write_text('{"token":"example"}')
        (self.source / "MEMORY.md").write_text("safe summary")
        nested = self.source / "rollout_summaries"
        nested.mkdir()
        (nested / "ok.md").write_text("ordinary text")
        (nested / "bad.md").write_text("api_key = ghp_" + "a" * 30)
        result = self.sync()
        self.assertEqual(result["copied"], 2)
        self.assertEqual(result["skipped"], 1)
        self.assertFalse((self.root / "raw/codex/memories/auth.json").exists())
        self.assertFalse((self.root / "raw/codex/memories/rollout_summaries/bad.md").exists())
        self.assertEqual(result["stores"]["memories"], "partial")

    def test_write_failure_retains_successful_watermark(self):
        (self.source / "MEMORY.md").write_text("first")
        self.sync()
        manifest = self.root / "raw/codex-manifest.json"
        prior = read_json(manifest, {})["stores"]["memories"]["last_success"]
        (self.source / "MEMORY.md").write_text("second")
        from memory_sync import raw
        original = raw.write_atomic
        def fail_one(path, data):
            if path.name == "MEMORY.md":
                raise OSError("simulated failure")
            return original(path, data)
        with patch("memory_sync.raw.write_atomic", side_effect=fail_one):
            self.assertEqual(self.sync()["stores"]["memories"], "partial")
        self.assertEqual(read_json(manifest, {})["stores"]["memories"]["last_success"], prior)
        self.assertEqual((self.root / "raw/codex/memories/MEMORY.md").read_text(), "first")

    def test_overlap_rejected(self):
        with self.assertRaises(SyncError):
            ensure_safe_root(self.home / "backup", self.home)

    def test_repo_root_rejected(self):
        with self.assertRaises(SyncError):
            ensure_safe_root(Path(__file__).resolve().parents[1] / "private-data", self.home)

    def test_repair_corrupt_target(self):
        (self.source / "MEMORY.md").write_text("correct")
        self.sync()
        (self.root / "raw/codex/memories/MEMORY.md").write_text("corrupt")
        self.assertEqual(self.sync()["copied"], 1)


if __name__ == "__main__":
    unittest.main()
