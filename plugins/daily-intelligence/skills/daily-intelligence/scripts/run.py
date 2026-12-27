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

from daily_intelligence.cli import build_parser, main


def cli() -> int:
    argv = sys.argv[1:]
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if not argv:
        argv = ["--help"]
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command != "dry-run":
        value = args.data_dir or os.environ.get("DAILY_INTELLIGENCE_DATA")
        if not value:
            parser.error("Choose an authorized external --data-dir (or DAILY_INTELLIGENCE_DATA).")
        try:
            root = external_path(value, "--data-dir")
            if args.command == "read-report":
                selected = Path(args.path).expanduser().resolve()
                if not selected.is_relative_to(root):
                    raise ValueError("read-report path must stay within the selected data directory")
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
        if not args.data_dir:
            argv = ["--data-dir", str(root), *argv]
    # The installed cache is never a deployment directory. This adapter does
    # not send emails and never starts host notification or schedule services.
    os.environ["DI_EMAIL_ENABLED"] = "false"
    return main(argv)


if __name__ == "__main__":
    raise SystemExit(cli())
