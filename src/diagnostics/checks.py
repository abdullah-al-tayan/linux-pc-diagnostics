"""OS, CPU, memory, disk, and DNS health checks (stdlib only)."""

from __future__ import annotations

import ctypes
from datetime import datetime, timezone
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
