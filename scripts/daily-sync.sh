#!/usr/bin/env bash
# Daily library refresh: new vicharan darshan + today's LA murti darshan.
# Schedule (macOS):  crontab -e  →  30 7 * * *  /path/to/BapslaScreen/scripts/daily-sync.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$ROOT/.cache"
"$ROOT/scripts/bapsla" library sync --days "${1:-3}" >> "$ROOT/.cache/daily-sync.log" 2>&1
"$ROOT/scripts/bapsla" murti sync --days 1 >> "$ROOT/.cache/daily-sync.log" 2>&1
"$ROOT/scripts/bapsla" library stats | head -6
