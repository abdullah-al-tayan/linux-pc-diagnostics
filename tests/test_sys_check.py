"""Unit tests for sys_check diagnostic toolkit."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from sys_check import collect_report, evaluate_warnings, format_markdown  # noqa: E402


class TestSysCheck(unittest.TestCase):
    def test_evaluate_warnings_low_disk_and_dns(self) -> None:
        disks = [{"path": "/", "total_gb": 100.0, "used_gb": 95.0, "free_gb": 5.0, "free_pct": 5.0}]
        dns = {"host": "invalid.local", "ok": False, "error": "lookup failed"}
        warnings = evaluate_warnings(disks, dns, min_free_disk_pct=10.0)
        self.assertEqual(len(warnings), 2)
        self.assertIn("Low disk space", warnings[0])
        self.assertIn("DNS lookup failed", warnings[1])

    def test_evaluate_warnings_clean(self) -> None:
        disks = [{"path": "/", "total_gb": 100.0, "used_gb": 40.0, "free_gb": 60.0, "free_pct": 60.0}]
        dns = {"host": "example.com", "ok": True, "resolved_ip": "93.184.216.34"}
        self.assertEqual(evaluate_warnings(disks, dns, min_free_disk_pct=10.0), [])

    def test_collect_report_and_markdown(self) -> None:
        report = collect_report(min_free_disk_pct=0.0)
        for key in ("timestamp_utc", "hostname", "os", "cpu_logical_cores", "memory", "disks", "status"):
            self.assertIn(key, report)
        self.assertEqual(report["status"], "ok")
        self.assertGreaterEqual(len(report["disks"]), 1)

        md = format_markdown(report)
        self.assertIn("# System Diagnostic Report (OK)", md)
        self.assertIn("## Disks", md)


if __name__ == "__main__":
    unittest.main()
