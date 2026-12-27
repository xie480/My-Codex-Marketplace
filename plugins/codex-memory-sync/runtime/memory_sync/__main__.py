"""Command line entry point for manual and scheduled memory synchronization."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .raw import MANIFEST as RAW_MANIFEST, sync_codex
from .records import CATEGORIES, MemoryStore, load_package, validate_record
from .storage import (
    CODEX_HOME, DEFAULT_ROOT, SyncError, checked_path, ensure_safe_root,
    json_bytes, read_json, store_lock, utc_now, write_atomic,
)

LOG = "sync-log.jsonl"


def build_parser() -> argparse.ArgumentParser:
    """Define the documented CLI; data is passed as JSON, not shell fragments."""
    parser = argparse.ArgumentParser(prog="memory-sync")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--codex-home", type=Path, default=CODEX_HOME)
    subs = parser.add_subparsers(dest="command", required=True)
    sync = subs.add_parser("sync", help="incrementally back up Codex and apply summary deltas")
    sync.add_argument("--package", type=Path, action="append", default=[])
    sync.add_argument("--no-codex", action="store_true", help="only apply supplied structured packages")
    subs.add_parser("status", help="show actual source coverage and backup status")
    for command in ("search", "show", "export", "load"):
        read = subs.add_parser(command, help="query or export portable memory context")
        read.add_argument("--query", default="")
        read.add_argument("--project")
        read.add_argument("--category", choices=CATEGORIES)
        read.add_argument("--format", choices=("json", "markdown"), default="markdown" if command in ("export", "load") else "json")
        if command in ("export", "load"):
            read.add_argument("--output", type=Path, help="write a new export file, never overwrite")
    correct = subs.add_parser("correct", help="apply an explicit user correction")
    correct.add_argument("--record", type=Path, required=True)
    forget = subs.add_parser("forget", help="exclude a record from future merges and exports")
    forget.add_argument("record_id")
    forget.add_argument("--confirm", action="store_true")
    restore = subs.add_parser("restore", help="preview a version; add --confirm to apply")
    restore.add_argument("history_id")
    restore.add_argument("record_id")
    restore.add_argument("--side", choices=("before", "after"), default="before")
    restore.add_argument("--confirm", action="store_true")
    return parser


def log_sync(root: Path, report: dict) -> None:
    """Append a bounded operational summary, never record private memory text."""
    path = checked_path(root, LOG)
    entry = {"at": utc_now(), "status": report["status"],
             "raw": report.get("raw", {}).get("stores", {}),
             "packages": [{"status": p["status"], "changed": p.get("changed", 0)}
                          for p in report.get("packages", [])]}
    with path.open("ab") as handle:
        handle.write((json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
        handle.flush()


def sync(store: MemoryStore, args: argparse.Namespace) -> tuple[dict, int]:
    """Attempt each source independently. Partial success is never reported as full."""
    report = {"status": "ok", "packages": []}
    if not args.no_codex:
        try:
            raw = sync_codex(store.root, args.codex_home)
            report["raw"] = raw
            if any(value != "ok" for value in raw["stores"].values()):
                report["status"] = "partial"
        except (OSError, SyncError) as exc:
            report["raw"] = {"status": "failed", "reason": str(exc) if isinstance(exc, SyncError) else type(exc).__name__}
            report["status"] = "partial"
    for path in args.package:
        try:
            report["packages"].append(store.apply(load_package(path)))
        except (OSError, SyncError) as exc:
            report["packages"].append({"status": "failed", "reason": str(exc) if isinstance(exc, SyncError) else type(exc).__name__})
            report["status"] = "partial"
    if args.no_codex and not args.package:
        raise SyncError("Supply at least one package with --no-codex")
    store.render()
    log_sync(store.root, report)
    return report, 0 if report["status"] == "ok" else 2


def write_export(path: Path, data: bytes) -> None:
    """An export must be a new explicitly named file; never overwrite another file."""
    if path.suffix.lower() not in (".json", ".md"):
        raise SyncError("Export filename must end in .json or .md")
    if not path.parent.is_dir():
        raise SyncError("Export parent directory does not exist")
    if path.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        raise SyncError("Private memory exports cannot be written into the source repository")
    with path.open("xb") as handle:
        handle.write(data)


def run(args: argparse.Namespace) -> tuple[dict | list | str, int]:
    """Route one command under a process lock."""
    root = ensure_safe_root(args.root, args.codex_home)
    with store_lock(root):
        store = MemoryStore(root)
        if args.command == "sync":
            return sync(store, args)
        if args.command == "status":
            raw = read_json(checked_path(root, RAW_MANIFEST), {"stores": {}})["stores"]
            summary = {
                name: {key: value for key, value in item.items() if key != "files"}
                | {"backed_up_files": len(item.get("files", {}))}
                for name, item in raw.items()
            }
            return {**store.status(), "raw": summary}, 0
        if args.command in ("search", "show", "export", "load"):
            records = store.search(args.query, args.project, args.category)
            content = records if args.format == "json" else store.markdown(records, args.project or "Memory context")
            output = getattr(args, "output", None)
            if output:
                data = json_bytes(content) if args.format == "json" else content.encode("utf-8")
                write_export(output, data)
                return {"status": "exported", "records": len(records), "path": str(output)}, 0
            return content, 0
        if args.command == "correct":
            return store.correct(validate_record(read_json(args.record, None))), 0
        if args.command == "forget":
            if not args.confirm:
                return {"status": "confirmation_required", "note": "Forget suppresses future references, history is retained."}, 2
            return store.forget(args.record_id), 0
        if args.command == "restore":
            return store.restore(args.history_id, args.record_id, args.side, args.confirm), 0
        raise SyncError("Unsupported command")


def main(argv: list[str] | None = None) -> int:
    """Print machine-readable outcomes and return a nonzero code on failure."""
    try:
        args = build_parser().parse_args(argv)
        result, code = run(args)
        if isinstance(result, str):
            sys.stdout.write(result)
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        return code
    except (OSError, SyncError) as exc:
        reason = str(exc) if isinstance(exc, SyncError) else type(exc).__name__
        print(json.dumps({"status": "failed", "reason": reason}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
