#!/usr/bin/env bash
# ==============================================================================
# JARVIS AI - DESKTOP APPLICATION LAUNCHER
# ==============================================================================

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Ensure logs directory exists
mkdir -p "$SCRIPT_DIR/logs"

# If launched from GUI (non-interactive, not attached to terminal), log all output
if [ ! -t 1 ]; then
  exec >> "$SCRIPT_DIR/logs/desktop_launcher.log" 2>&1
  echo ""
  echo "=== LAUNCH AT $(date) ==="
fi

echo "=================================================="
echo "⚡ INITIATING JARVIS AI COMMAND CENTER DESKTOP..."
echo "=================================================="

# ------------------------------------------------------------------------------
# 1. Environment & Path Resolution (Crucial for GUI Desktop Launch)
# ------------------------------------------------------------------------------
# In GUI double-click launches, interactive .bashrc is not loaded.
# Auto-detect Node.js from NVM or system directories if not currently in PATH.
if ! command -v node >/dev/null 2>&1; then
  # 1. Check standard NVM installation
  export NVM_DIR="$HOME/.nvm"
  if [ -s "$NVM_DIR/nvm.sh" ]; then
    \. "$NVM_DIR/nvm.sh" 2>/dev/null || true
  fi

  # 2. Check direct NVM versions directory
  if ! command -v node >/dev/null 2>&1 && [ -d "$HOME/.nvm/versions/node" ]; then
    LATEST_NODE_DIR=$(find "$HOME/.nvm/versions/node" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | sort -V | tail -n 1)
    if [ -n "$LATEST_NODE_DIR" ] && [ -x "$LATEST_NODE_DIR/bin/node" ]; then
      export PATH="$LATEST_NODE_DIR/bin:$PATH"
    fi
  fi

  # 3. Add standard user and system paths
  export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
fi

# Final check for node
if ! command -v node >/dev/null 2>&1; then
  echo "❌ Error: Node.js could not be located."
  if command -v notify-send >/dev/null 2>&1; then
    notify-send -u critical "Jarvis AI Error" "Node.js could not be found. Please make sure Node.js or NVM is installed."
  fi
  exit 1
fi

echo "✓ Node.js detected: $(which node) ($(node -v 2>/dev/null || true))"

# ------------------------------------------------------------------------------
# 2. Electron Dependency Check
# ------------------------------------------------------------------------------
if [ ! -d "node_modules/electron" ]; then
  echo "📦 Installing Electron desktop runner (one-time setup)..."
  npm install
fi

# ------------------------------------------------------------------------------
# 3. Launch Electron
# ------------------------------------------------------------------------------
echo "🚀 Spawning Desktop Application Window..."
ELECTRON_BIN="./node_modules/.bin/electron"
if [ ! -x "$ELECTRON_BIN" ]; then
  ELECTRON_BIN="$(which electron 2>/dev/null || echo "")"
fi

if [ -z "$ELECTRON_BIN" ]; then
  echo "❌ Error: Electron binary not found."
  if command -v notify-send >/dev/null 2>&1; then
    notify-send -u critical "Jarvis AI Error" "Electron executable not found."
  fi
  exit 1
fi

exec "$ELECTRON_BIN" . --no-sandbox --log-level=3 "$@"

