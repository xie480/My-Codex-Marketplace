"""Test the public CLI with isolated synthetic directories."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_records import package
from memory_sync.__main__ import write_export
from memory_sync.storage import SyncError

class CLITests(unittest.TestCase):
    """Verify exit codes and actual output through the published entry point."""

    def test_private_export_cannot_enter_repo(self):
        with self.assertRaises(SyncError):
            write_export(Path(__file__).resolve().parents[1] / "private-test.json", b"{}")

    def test_cli_sync_and_export(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("MEMORY_SYNC_TEST_TMP")) as tmp:
            base = Path(tmp)
            path = base / "delta.json"
            path.write_text(json.dumps(package()), encoding="utf-8")
            root = base / "vault"
            home = base / "codex"
            args = [sys.executable, "-B", "-m", "memory_sync", "--root", str(root), "--codex-home", str(home)]
            result = subprocess.run([*args, "sync", "--no-codex", "--package", str(path)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["packages"][0]["changed"], 1)
            result = subprocess.run([*args, "export", "--format", "json"], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(json.loads(result.stdout)[0]["text"], "Quality first")
            result = subprocess.run([*args, "status"], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(json.loads(result.stdout)["sources"]["chatgpt"]["status"], "not_synced")
            result = subprocess.run([*args, "sync"], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout)["status"], "partial")


if __name__ == "__main__":
    unittest.main()
