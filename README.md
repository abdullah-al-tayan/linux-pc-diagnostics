# linux-pc-diagnostics

Quick cross-platform triage script for checking OS info, CPU cores, free RAM, disk thresholds, and basic DNS resolution. I wrote it while setting up and checking second-hand Linux/Debian and Windows machines.

## Quick start

Requires Python 3.10 or newer. No external packages needed.

```bash
python3 src/sys_check.py --dns-host example.com
python3 src/sys_check.py --disk / --min-free-disk-pct 15 --format json
```

Exit code is `0` when all checks pass and `1` when any threshold or DNS warning triggers.

On Debian/Ubuntu, `scripts/linux_quickcheck.sh` also runs basic shell commands (`uname`, `free`, `df`, `ip`).

## Project layout

- `src/diagnostics/checks.py`: memory (`/proc/meminfo` or Win32 API), disk usage, DNS check, and warning evaluation.
- `src/diagnostics/report.py`: Markdown formatter.
- `src/sys_check.py`: CLI entry point.
- `scripts/linux_quickcheck.sh`: quick Bash checklist for Linux.
- `tests/test_sys_check.py`: `unittest` checks.

## Running tests

```bash
python3 -m unittest discover -s tests -v
```

## Known limitations

- Does not read SMART disk health or CPU temperatures yet (those usually need `smartctl` / `lm-sensors` and root access on Linux).
