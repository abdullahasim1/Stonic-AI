#!/usr/bin/env bash
# ==============================================================================
# JARVIS AI - DESKTOP LAUNCHER & ICON INSTALLER
# ==============================================================================
# This script sets up 1-click desktop launching for Jarvis / Stonic AI on Linux/Ubuntu.
# It installs the .desktop entry to:
#   1. ~/.local/share/applications/ (Ubuntu App Menu / Search / Favorites Dock)
#   2. ~/Desktop/ (Desktop Screen Icon with GNOME trust enabled)

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=================================================="
echo "⚡ INSTALLING JARVIS AI DESKTOP LAUNCHER..."
echo "=================================================="

# 1. Ensure scripts are executable
chmod +x "$SCRIPT_DIR/run_desktop.sh"
chmod +x "$SCRIPT_DIR/jarvis-ai.desktop"

# 2. Register with Ubuntu Application Menu (~/.local/share/applications/)
APP_DIR="$HOME/.local/share/applications"
mkdir -p "$APP_DIR"
cp "$SCRIPT_DIR/jarvis-ai.desktop" "$APP_DIR/jarvis-ai.desktop"
chmod +x "$APP_DIR/jarvis-ai.desktop"

# Refresh desktop database if tool is available
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APP_DIR" 2>/dev/null || true
fi
echo "✓ Installed to Ubuntu Application Menu ($APP_DIR/jarvis-ai.desktop)"

# 3. Place on Desktop Screen (~/Desktop/)
DESKTOP_DIR=""
if command -v xdg-user-dir >/dev/null 2>&1; then
  DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || echo "")"
fi
if [ -z "$DESKTOP_DIR" ] || [ ! -d "$DESKTOP_DIR" ]; then
  DESKTOP_DIR="$HOME/Desktop"
fi

if [ -d "$DESKTOP_DIR" ]; then
  cp "$SCRIPT_DIR/jarvis-ai.desktop" "$DESKTOP_DIR/jarvis-ai.desktop"
  chmod +x "$DESKTOP_DIR/jarvis-ai.desktop"

  # On GNOME / Ubuntu, mark as trusted to allow 1-click launching
  if command -v gio >/dev/null 2>&1; then
    gio set "$DESKTOP_DIR/jarvis-ai.desktop" metadata::trusted true 2>/dev/null || true
  fi
  echo "✓ Installed to Desktop Screen ($DESKTOP_DIR/jarvis-ai.desktop)"
else
  echo "ℹ Desktop folder not found ($DESKTOP_DIR). App will be available via Application Menu / Search."
fi

echo ""
echo "=================================================="
echo "🎉 SUCCESS: JARVIS AI DESKTOP LAUNCHER IS READY!"
echo "=================================================="
echo ""
echo "Ab aap Jarvis AI ko 3 aasaan tareeqon se bina terminal kholey open kar sakte hain:"
echo "  1. Desktop Screen Icon: Apne desktop par 'Jarvis AI Command Center' icon par double-click karein."
echo "  2. Ubuntu Search / Dash: Keyboard se Super (Windows) key dabayein aur 'Jarvis' ya 'Stonic' likh kar Enter karein."
echo "  3. Pin to Dock: App khulne par Ubuntu ke left dock par right-click karke 'Add to Favorites' karein."
echo ""
