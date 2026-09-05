#!/usr/bin/env bash
# ==============================================================================
# JARVIS AI - DESKTOP APPLICATION LAUNCHER
# ==============================================================================

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=================================================="
echo "⚡ INITIATING JARVIS AI COMMAND CENTER DESKTOP..."
echo "=================================================="

# Check if node is available
if ! command -v node >/dev/null 2>&1; then
  echo "❌ Error: Node.js is required to run the Desktop App."
  exit 1
fi

# Check if npm dependencies exist
if [ ! -d "node_modules/electron" ]; then
  echo "📦 Installing Electron desktop runner (one-time setup)..."
  npm install
fi

# Launch Electron
echo "🚀 Spawning Desktop Application Window..."
exec ./node_modules/.bin/electron . --log-level=3 "$@"

