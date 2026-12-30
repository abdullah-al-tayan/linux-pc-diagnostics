"""Modular system and hardware triage checks."""

from .checks import check_dns, collect_report, evaluate_warnings, get_disk_info, get_memory_info
from .report import format_markdown

__all__ = [
    "get_memory_info",
    "get_disk_info",
    "check_dns",
    "evaluate_warnings",
    "collect_report",
    "format_markdown",
]
