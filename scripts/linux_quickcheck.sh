#!/usr/bin/env bash
set -euo pipefail

echo "=== Host & Kernel ==="
hostname
uname -a

echo ""
echo "=== CPU ==="
if command -v lscpu >/dev/null 2>&1; then
  lscpu | grep -E "Model name|CPU\(s\):" || true
else
  nproc || true
fi

echo ""
echo "=== Memory ==="
free -h

echo ""
echo "=== Disk Usage ==="
df -h -x tmpfs -x devtmpfs

echo ""
echo "=== Network Interfaces ==="
if command -v ip >/dev/null 2>&1; then
  ip -br a
else
  hostname -I || true
fi
