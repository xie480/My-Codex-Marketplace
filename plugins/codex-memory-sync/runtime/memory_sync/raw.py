"""Byte-preserving, local-only backup of Codex generated Markdown memories."""
from __future__ import annotations

from pathlib import Path
from typing import Iterator

from .storage import (SCHEMA_VERSION, SyncError, checked_path, contains_secret,
                      is_reparse, json_bytes, read_json, sha256, utc_now, write_atomic)

STORES = ("memories", "memories_v2")
TOP_LEVEL_DOCUMENTS = frozenset({"MEMORY.md", "memory_summary.md", "raw_memories.md"})
MEMORY_DIRS = frozenset({"rollout_summaries", "skills", "extensions"})
ALLOWED_SUFFIXES = frozenset({".md", ".markdown"})
EXCLUDED_STEMS = frozenset({"auth", "credentials", "secrets", "token", "password", "config"})
RAW_DIR = Path("raw") / "codex"
MANIFEST = Path("raw") / "codex-manifest.json"


def _walk(directory: Path) -> Iterator[Path]:
    """Walk only memory document directories, without following reparse points."""
    for item in sorted(directory.iterdir()):
        if item.name.startswith(".") or is_reparse(item):
            continue
        if item.is_dir():
            yield from _walk(item)
        elif (item.is_file() and item.suffix.lower() in ALLOWED_SUFFIXES
              and item.stem.lower() not in EXCLUDED_STEMS):
            yield item


def memory_files(source: Path) -> Iterator[Path]:
    """Enumerate only known generated memory Markdown, never config or sessions."""
    for item in sorted(source.iterdir()):
        if is_reparse(item):
            continue
        if item.name in TOP_LEVEL_DOCUMENTS and item.is_file():
            yield item
        elif item.name in MEMORY_DIRS and item.is_dir():
            yield from _walk(item)


def _read_stable(path: Path) -> tuple[bytes, int]:
    """Detect a Codex write occurring while the snapshot is being read."""
    before = path.stat()
    data = path.read_bytes()
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise SyncError("Source changed during reading")
    return data, after.st_mtime_ns


def sync_codex(root: Path, codex_home: Path) -> dict:
    """Copy changed memory bytes and preserve existing copies for missing sources.

    The caller holds the store lock. Each file is independently atomic; only a
    fully read store advances its successful timestamp. Every failure is explicit.
    """
    path = checked_path(root, MANIFEST)
    state = read_json(path, {"schema": SCHEMA_VERSION, "stores": {}})
    if not isinstance(state, dict) or state.get("schema") != SCHEMA_VERSION or not isinstance(state.get("stores"), dict):
        raise SyncError("Unsupported raw manifest")
    report = {"copied": 0, "unchanged": 0, "missing": 0, "skipped": 0, "errors": [], "stores": {}}
    for name in STORES:
        source = codex_home / name
        previous = state["stores"].get(name, {"files": {}})
        current = previous["files"].copy()
        store_errors = []
        present = set()
        checked = utc_now()
        missing = not source.is_dir() or is_reparse(source)
        if not missing:
            try:
                for file in memory_files(source):
                    relative = file.relative_to(source)
                    key = relative.as_posix()
                    present.add(key)
                    try:
                        if not file.resolve().is_relative_to(source.resolve()) or is_reparse(file):
                            raise SyncError("Unsafe source file")
                        target = checked_path(root, RAW_DIR / name / relative)
                        data, modified = _read_stable(file)
                        if contains_secret(data):
                            raise SyncError("Likely credential; file not copied")
                        digest = sha256(data)
                        if write_atomic(target, data):
                            report["copied"] += 1
                        else:
                            report["unchanged"] += 1
                        current[key] = {"sha256": digest, "size": len(data), "mtime_ns": modified}
                    except (OSError, SyncError) as exc:
                        # Avoid including exception text that could contain source contents.
                        reason = str(exc) if isinstance(exc, SyncError) else type(exc).__name__
                        store_errors.append({"file": key, "reason": reason})
                        report["skipped"] += 1
            except OSError as exc:
                store_errors.append({"file": name, "reason": type(exc).__name__})
        absent = sorted(set(current) - present)
        report["missing"] += len(absent)
        status = "missing" if missing else ("partial" if store_errors or absent else "ok")
        state["stores"][name] = {
            "files": current, "checked_at": checked,
            "last_success": checked if status == "ok" else previous.get("last_success"),
            "status": status, "missing_files": absent, "errors": store_errors,
        }
        report["stores"][name] = status
        report["errors"].extend({"store": name, **e} for e in store_errors)
    write_atomic(path, json_bytes(state))
    return report
