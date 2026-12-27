"""Local persistence primitives: restricted paths, atomic updates and process locks."""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

SCHEMA_VERSION = 1
DEFAULT_ROOT = Path(os.environ.get("MEMORY_SYNC_ROOT", r"D:\AIStudio\Memory"))
CODEX_HOME = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
LOCK_FILE = ".sync.lock"
SECRET_PATTERNS = (
    re.compile(r"(?i)\b(?:sk-(?:proj-|live-)?[a-z0-9_-]{18,}|gh[pousr]_[a-z0-9]{25,}|github_pat_[a-z0-9_]{25,}|AIza[a-z0-9_-]{30,})\b"),
    re.compile(r"(?i)-----BEGIN (?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----"),
    re.compile(r"(?im)\b(?:password|api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|authorization|cookie)\s*[:=]\s*[\x22\x27]?(?:Bearer\s+)?[a-z0-9_./+=@!#$%^&*-]{12,}(?![a-z0-9])"),
)

class SyncError(Exception):
    """A recoverable, user-visible failure in a memory sync operation."""


def utc_now() -> str:
    """Return an RFC 3339 timestamp with an explicit time zone."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256(data: bytes) -> str:
    """Calculate the stable digest used for provenance and idempotency."""
    return hashlib.sha256(data).hexdigest()


def json_bytes(value: Any) -> bytes:
    """Serialize canonical JSON for deterministic comparison and hashing."""
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def read_json(path: Path, default: Any) -> Any:
    """Read JSON without silently treating corrupted state as an empty store."""
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise SyncError(f"Invalid JSON state: {path.name}") from exc


def is_reparse(path: Path) -> bool:
    """Detect symlinks and Windows junctions without following them."""
    try:
        attrs = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(attrs.st_mode) or bool(
        getattr(attrs, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )


def checked_path(root: Path, relative: Path | str) -> Path:
    """Reject traversal and existing reparse points in a controlled directory."""
    rel = Path(relative)
    if rel.is_absolute() or rel.drive or ".." in rel.parts or any(":" in part for part in rel.parts):
        raise SyncError("Unsafe relative path")
    if is_reparse(root):
        raise SyncError("Memory root cannot be a symbolic link or junction")
    result = root
    for part in rel.parts:
        result = result / part
        if is_reparse(result):
            raise SyncError("Symbolic links and junctions are not accepted")
    if not result.resolve().is_relative_to(root.resolve()):
        raise SyncError("Path escapes memory root")
    return result


def ensure_safe_root(root: Path, codex_home: Path = CODEX_HOME) -> Path:
    """Prevent writing inside the original Codex home or a redirected directory."""
    root = root.absolute()
    for ancestor in (root, *root.parents):
        if is_reparse(ancestor):
            raise SyncError("Memory root has a redirected ancestor")
    resolved = root.resolve()
    source = codex_home.resolve()
    if resolved.is_relative_to(source) or source.is_relative_to(resolved):
        raise SyncError("Memory root and original Codex storage must be separate")
    repo = Path(__file__).resolve().parents[1]
    if resolved.is_relative_to(repo):
        raise SyncError("Private memory data cannot be inside the source repository")
    root.mkdir(parents=True, exist_ok=True)
    return root


def contains_secret(data: bytes) -> bool:
    """Detect likely credentials, without ever printing matched values.

    This conservative detector is not a guarantee that any document is anonymized.
    """
    try:
        value = data.decode("utf-8-sig")
    except UnicodeError as exc:
        raise SyncError("Non-UTF-8 memory text is not eligible") from exc
    return any(pattern.search(value) for pattern in SECRET_PATTERNS)


def write_atomic(path: Path, data: bytes) -> bool:
    """Write a file atomically after checking whether its content has changed."""
    if path.exists() and path.read_bytes() == data:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        # Same directory ensures the replace occurs on the same filesystem.
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".memory-", delete=False) as out:
            temporary = Path(out.name)
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary, path)
        temporary = None
        if sha256(path.read_bytes()) != sha256(data):
            raise SyncError("Post-write hash verification failed")
        return True
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


@contextmanager
def store_lock(root: Path) -> Iterator[None]:
    """Serialize readers that repair views and all writers; OS releases on exit."""
    lock = checked_path(root, LOCK_FILE)
    with lock.open("a+b") as handle:
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise SyncError("Another memory sync is running; retry later") from exc
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
