#!/usr/bin/env bash
# Set up a repo for dstack (wrapper around skills/init-project/scripts/init.sh).
# Usage: scripts/init-project.sh <path-to-project> [--dry-run]
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec bash "$here/../skills/init-project/scripts/init.sh" "$@"
