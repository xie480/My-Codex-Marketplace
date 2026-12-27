from __future__ import annotations

import os
from pathlib import Path
import sys

PLUGIN = Path(__file__).resolve().parents[3]
RUNTIME = PLUGIN / "runtime"
sys.path.insert(0, str(RUNTIME))
sys.dont_write_bytecode = True


def external_path(value: str | Path, label: str) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        raise ValueError(f"{label} must be an absolute path")
    resolved = path.resolve()
    if resolved.is_relative_to(PLUGIN) or PLUGIN.is_relative_to(resolved):
        raise ValueError(f"{label} must be separate from the plugin installation")
    if any((p / ".git").exists() for p in (resolved, *resolved.parents)):
        raise ValueError(f"{label} must not be inside a Git worktree")
    return resolved

from memory_sync.__main__ import build_parser, main


def cli() -> int:
    argv = sys.argv[1:]
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if not argv:
        argv = ["--help"]
    # Require explicit private root; upstream historically used a fixed D: path.
    parser = build_parser()
    parser.set_defaults(root=None)
    args = parser.parse_args(argv)
    value = args.root or os.environ.get("MEMORY_SYNC_ROOT")
    if not value:
        parser.error("Choose an authorized external --root (or MEMORY_SYNC_ROOT).")
    try:
        root = external_path(value, "--root")
        codex_set = any(a == "--codex-home" or a.startswith("--codex-home=") for a in argv)
        if args.command == "sync" and not args.no_codex:
            if not (codex_set or os.environ.get("CODEX_HOME")):
                raise ValueError("Raw memory backup needs an explicitly authorized --codex-home or CODEX_HOME.")
            if not args.codex_home.is_absolute():
                raise ValueError("--codex-home must be absolute.")
        output = getattr(args, "output", None)
        if output:
            external_path(output, "--output")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    if not args.root:
        argv = ["--root", str(root), *argv]
    return main(argv)


if __name__ == "__main__":
    raise SystemExit(cli())
