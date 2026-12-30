"""Cross-platform system and hardware triage CLI."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from diagnostics.checks import (
    check_dns,
    collect_report,
    evaluate_warnings,
    get_disk_info,
    get_memory_info,
)
from diagnostics.report import format_markdown

__all__ = [
    "get_memory_info",
    "get_disk_info",
    "check_dns",
    "evaluate_warnings",
    "collect_report",
    "format_markdown",
    "build_parser",
    "main",
]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run a quick cross-platform hardware and system diagnostic check."
    )
    parser.add_argument("--disk", action="append", dest="disks", default=None)
    parser.add_argument("--dns-host", default=None)
    parser.add_argument("--min-free-disk-pct", type=float, default=10.0)
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    report = collect_report(
        disk_paths=args.disks,
        dns_host=args.dns_host,
        min_free_disk_pct=args.min_free_disk_pct,
    )
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(format_markdown(report), end="")
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
