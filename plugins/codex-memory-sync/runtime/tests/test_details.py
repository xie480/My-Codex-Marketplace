"""Rich handoff protocol regression tests for ChatGPT and Dot summaries."""
import os
import tempfile
import unittest
from pathlib import Path

from memory_sync.records import MemoryStore, validate_package
from memory_sync.storage import ensure_safe_root, SyncError
from test_records import package, record


def detail(location=r"D:\Docs\PRD.md", version="v0.2"):
    """Synthetic structured handoff; never user data."""
    return {"goal": "Build a project", "current_state": "PRD accepted",
            "decisions": ["Use Python"], "next_actions": ["Implement"],
            "blockers": [], "artifact_coverage": "verified",
            "artifacts": [{"name": "PRD", "kind": "document", "status": "verified",
                           "location": location, "version": version}]}


def rich(batch="rich-1", record_details=None, source="dot", time="2026-12-26T02:00:00Z"):
    """Build a schema-2 package with a detailed project record."""
    value = package(source, batch, [record("Project", category="project", project="project-a",
                                          details=record_details or detail())], time)
    value["schema"] = 2
    return value


class RichTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get("MEMORY_SYNC_TEST_TMP"))
        base = Path(self.tmp.name)
        self.root = ensure_safe_root(base / "vault", base / "codex")
        self.store = MemoryStore(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_rich_projects_require_details_and_evidence(self):
        value = rich()
        del value["records"][0]["details"]
        with self.assertRaises(SyncError):
            validate_package(value)
        value = rich()
        value["records"][0]["evidence"] = []
        with self.assertRaises(SyncError):
            validate_package(value)

    def test_path_retrieved_in_search_source_view_and_export(self):
        self.store.apply(rich())
        rows = self.store.search(query="PRD.md")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["details"]["artifacts"][0]["location"], r"D:\Docs\PRD.md")
        self.assertIn(r"D:\Docs\PRD.md", (self.root / "sources/dot.md").read_text(encoding="utf-8"))
        self.assertIn("v0.2", (self.root / "projects/project-a.md").read_text(encoding="utf-8"))
        self.assertIn("Build a project", self.store.markdown(rows, "Export"))

    def test_artifact_update_changes_history_but_replay_unique(self):
        self.store.apply(rich())
        value = rich("rich-2", detail(r"D:\Docs\PRD-v3.md", "v0.3"),
                     time="2026-12-27T02:00:00Z")
        self.assertEqual(self.store.apply(value)["changed"], 1)
        self.assertEqual(self.store.apply(value)["status"], "duplicate")
        self.assertEqual(self.store.status()["history_count"], 2)

    def test_legacy_replay_does_not_erase_details(self):
        old = package(records=[record("Project", category="project", project="project-a")])
        self.store.apply(old)
        self.store.apply(rich())
        self.assertEqual(self.store.apply(old)["status"], "duplicate")
        legacy = package(batch="old-format", records=old["records"], time="2026-12-27T02:00:00Z")
        self.store.apply(legacy)
        self.assertEqual(self.store.search()[0]["details"]["artifacts"][0]["name"], "PRD")

    def test_supporting_artifacts_are_not_hidden_or_false_conflicts(self):
        self.store.apply(rich())
        self.store.apply(rich("other", detail("https://example.com/other"), source="chatgpt"))
        item = self.store.search()[0]
        self.assertFalse(item["conflict"])
        self.assertIn("https://example.com/other", self.store.markdown([item], "Export"))
        self.assertIn(r"D:\Docs\PRD.md", self.store.markdown([item], "Export"))

    def test_artifact_unknown_and_invalid_paths(self):
        d = detail()
        d["artifacts"][0]["location"] = None
        with self.assertRaises(SyncError):
            validate_package(rich(record_details=d))
        d["artifacts"][0]["status"] = "unknown"
        d["artifact_coverage"] = "partial"
        validate_package(rich(record_details=d))
        with self.assertRaises(SyncError):
            validate_package(rich(record_details=detail("https://example.com/download?token=secret")))
        with self.assertRaises(SyncError):
            validate_package(rich(record_details=detail("../secret")))
        validate_package(rich(record_details=detail("library:/Study/notes.docx")))


if __name__ == "__main__":
    unittest.main()
