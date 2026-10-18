#!/bin/bash
# Manual trigger for the Stonic-AI safe auto-updater.
# Usage:  bash scripts/update.sh            (or: python3 scripts/auto_update.py)
# Safe: stash -> pull --ff-only -> stash pop. Never force-pushes, never merges,
# and aborts (keeping your local changes) if anything looks off.
set -u
cd "$(dirname "$0")/.." || exit 1
exec python3 scripts/auto_update.py "$@"
