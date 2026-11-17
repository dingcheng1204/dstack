#!/usr/bin/env bash
# Append one decision row to a TSV log.
# Usage: log.sh <file> <phase> <decision> <reason> <evidence> <result>
set -euo pipefail

if [ "$#" -ne 6 ]; then
  echo "usage: log.sh <file> <phase> <decision> <reason> <evidence> <result>" >&2
  exit 64
fi

file="$1"; shift

# Tabs and newlines inside a field would break the TSV; replace them with spaces.
clean() { printf '%s' "$1" | tr '\t\n\r' '   '; }

if [ ! -f "$file" ]; then
  mkdir -p "$(dirname "$file")"
  printf 'time\tphase\tdecision\treason\tevidence\tresult\n' > "$file"
fi

ts="$(TZ=Asia/Taipei date '+%Y-%m-%d %H:%M')"
printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$ts" "$(clean "$1")" "$(clean "$2")" "$(clean "$3")" "$(clean "$4")" "$(clean "$5")" >> "$file"
