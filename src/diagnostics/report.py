"""Markdown rendering for diagnostic reports."""

from __future__ import annotations

from typing import Any


def format_markdown(report: dict[str, Any]) -> str:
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
