# Linux PC Diagnostics

Cross-platform Python and Bash hardware triage toolkit for quick IT support and PC refurbishment checks. Built for inspecting newly acquired or repaired desktops and laptops (Debian/Ubuntu Linux and Windows).

Zero third-party Python dependencies.

## What It Checks

- Operating system, kernel/release, architecture, Python version
- Logical CPU core count
- Total and available RAM (`/proc/meminfo` on Linux, `GlobalMemoryStatusEx` via `ctypes` on Windows)
- Disk capacity and free-space percentage with configurable warning threshold
- Local hostname and optional DNS resolution check
- Overall health status (`ok` or `warn`) reflected in the process exit code

## Usage

Python CLI (works on Linux and Windows):

```bash
python src/sys_check.py --format markdown
python src/sys_check.py --format json --min-free-disk-pct 15
python src/sys_check.py --dns-host example.com
```

Bash quick check (Debian / Ubuntu):

```bash
bash scripts/linux_quickcheck.sh
```

## Exit Codes

- `0`: All checked thresholds passed
- `1`: One or more warnings detected (low free disk space or failed DNS check)

## Tests

```bash
python -m unittest discover -s tests -v
```
