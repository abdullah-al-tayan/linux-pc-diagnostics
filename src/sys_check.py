"""Cross-platform system and hardware triage tool for IT support checks."""

from __future__ import annotations

import argparse
import ctypes
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import shutil
import socket
import sys
from typing import Any


class _MemoryStatusEx(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def _gb(num_bytes: int) -> float:
    return round(num_bytes / (1024**3), 2)


def get_memory_info() -> dict[str, Any]:
    """Read total and available RAM using /proc/meminfo on Linux or Win32 API."""
    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        values: dict[str, int] = {}
        for line in meminfo.read_text(encoding="utf-8").splitlines():
            if ":" not in line:
                continue
            key, rest = line.split(":", 1)
            parts = rest.strip().split()
            if parts and parts[0].isdigit():
                values[key] = int(parts[0]) * 1024
        total = values.get("MemTotal")
        available = values.get("MemAvailable", values.get("MemFree"))
        if total and available is not None:
            return {
                "total_gb": _gb(total),
                "available_gb": _gb(available),
                "free_pct": round((available / total) * 100, 1),
            }

    if sys.platform == "win32":
        status = _MemoryStatusEx()
        status.dwLength = ctypes.sizeof(_MemoryStatusEx)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            total = int(status.ullTotalPhys)
            available = int(status.ullAvailPhys)
            return {
                "total_gb": _gb(total),
                "available_gb": _gb(available),
                "free_pct": round((available / total) * 100, 1) if total else 0.0,
            }

    return {"total_gb": None, "available_gb": None, "free_pct": None}


def get_disk_info(paths: list[str] | None = None) -> list[dict[str, Any]]:
    """Inspect disk space on requested mount points or default root path."""
    targets = paths or [str(Path.cwd().anchor or "/")]
    results: list[dict[str, Any]] = []
    for target in targets:
        try:
            usage = shutil.disk_usage(target)
        except OSError as exc:
            results.append({"path": target, "error": str(exc)})
            continue
        free_pct = round((usage.free / usage.total) * 100, 1) if usage.total else 0.0
        results.append(
            {
                "path": target,
                "total_gb": _gb(usage.total),
                "used_gb": _gb(usage.used),
                "free_gb": _gb(usage.free),
                "free_pct": free_pct,
            }
        )
    return results


def check_dns(host: str) -> dict[str, Any]:
    """Verify basic DNS resolution for a hostname."""
    try:
        resolved = socket.gethostbyname(host)
        return {"host": host, "ok": True, "resolved_ip": resolved}
    except OSError as exc:
        return {"host": host, "ok": False, "error": str(exc)}


def evaluate_warnings(
    disks: list[dict[str, Any]],
    dns_result: dict[str, Any] | None,
    min_free_disk_pct: float,
) -> list[str]:
    """Return human-readable warning strings based on health thresholds."""
    warnings: list[str] = []
    for disk in disks:
        if "error" in disk:
            warnings.append(f"Disk check failed for {disk['path']}: {disk['error']}")
        elif disk["free_pct"] < min_free_disk_pct:
            warnings.append(
                f"Low disk space on {disk['path']}: {disk['free_pct']}% free "
                f"(threshold: {min_free_disk_pct}%)"
            )
    if dns_result is not None and not dns_result.get("ok"):
        warnings.append(
            f"DNS lookup failed for {dns_result['host']}: {dns_result.get('error', 'unknown error')}"
        )
    return warnings


def collect_report(
    disk_paths: list[str] | None = None,
    dns_host: str | None = None,
    min_free_disk_pct: float = 10.0,
) -> dict[str, Any]:
    """Collect a structured hardware and OS diagnostic report."""
    disks = get_disk_info(disk_paths)
    dns_result = check_dns(dns_host) if dns_host else None
    warnings = evaluate_warnings(disks, dns_result, min_free_disk_pct)
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "hostname": socket.gethostname(),
        "os": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python": platform.python_version(),
        },
        "cpu_logical_cores": os.cpu_count(),
        "memory": get_memory_info(),
        "disks": disks,
        "dns": dns_result,
        "status": "warn" if warnings else "ok",
        "warnings": warnings,
    }


def format_markdown(report: dict[str, Any]) -> str:
    """Render diagnostic report dictionary as concise Markdown."""
    mem = report["memory"]
    os_info = report["os"]
    lines = [
        f"# System Diagnostic Report ({report['status'].upper()})",
        "",
        f"- **Timestamp (UTC):** {report['timestamp_utc']}",
        f"- **Hostname:** {report['hostname']}",
        f"- **OS:** {os_info['system']} {os_info['release']} ({os_info['machine']})",
        f"- **Python:** {os_info['python']}",
        f"- **Logical CPU Cores:** {report['cpu_logical_cores']}",
    ]
    if mem.get("total_gb") is not None:
        lines.append(
            f"- **Memory:** {mem['available_gb']} GB available / {mem['total_gb']} GB total ({mem['free_pct']}% free)"
        )
    else:
        lines.append("- **Memory:** unavailable")

    lines.append("")
    lines.append("## Disks")
    for disk in report["disks"]:
        if "error" in disk:
            lines.append(f"- `{disk['path']}`: error ({disk['error']})")
        else:
            lines.append(
                f"- `{disk['path']}`: {disk['free_gb']} GB free / {disk['total_gb']} GB total ({disk['free_pct']}% free)"
            )

    if report["dns"] is not None:
        dns = report["dns"]
        state = f"ok ({dns['resolved_ip']})" if dns["ok"] else f"failed ({dns.get('error')})"
        lines.append("")
        lines.append(f"## DNS\n- `{dns['host']}`: {state}")

    if report["warnings"]:
        lines.append("")
        lines.append("## Warnings")
        for warning in report["warnings"]:
            lines.append(f"- {warning}")

    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run a quick cross-platform hardware and system diagnostic check."
    )
    parser.add_argument(
        "--disk",
        action="append",
        dest="disks",
        default=None,
        help="Mount point or drive path to check (repeatable).",
    )
    parser.add_argument(
        "--dns-host",
        default=None,
        help="Optional hostname to test DNS resolution.",
    )
    parser.add_argument(
        "--min-free-disk-pct",
        type=float,
        default=10.0,
        help="Warn if free disk percentage falls below this value.",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format.",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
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
