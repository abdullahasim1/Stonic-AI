#!/bin/bash
# =========================================================
# BUILD SCRIPT - Jarvis AI Command Center
# Supports: Linux, Windows, macOS
# =========================================================

set -e

echo "========================================"
echo "  JARVIS AI - CROSS-PLATFORM BUILDER"
echo "========================================"
echo ""

# Check if npm is installed
if ! command -v npm &> /dev/null; then
    echo "ERROR: npm is not installed. Install Node.js first."
    exit 1
fi

# Install dependencies
echo "[1/3] Installing dependencies..."
npm install

echo ""
echo "[2/3] Building for platforms..."
echo ""

# Build based on argument or detect current platform
BUILD_TARGET="${1:-current}"

case "$BUILD_TARGET" in
    "linux")
        echo "Building for Linux (AppImage + deb + rpm)..."
        npm run dist:linux
        ;;
    "win"|"windows")
        echo "Building for Windows (NSIS installer + portable)..."
        npm run dist:win
        ;;
    "mac"|"macos"|"darwin")
        echo "Building for macOS (DMG for Intel + Apple Silicon)..."
        npm run dist:mac
        ;;
    "all")
        echo "Building for ALL platforms..."
        npm run dist:all
        ;;
    "current")
        echo "Building for current platform..."
        npm run dist
        ;;
    *)
        echo "Usage: ./build.sh [linux|win|mac|all|current]"
        exit 1
        ;;
esac

echo ""
echo "[3/3] Build complete!"
echo ""
echo "Output files are in: ./dist/"
echo ""

# List built files
if [ -d "dist" ]; then
    echo "Built artifacts:"
    ls -lh dist/ 2>/dev/null || dir dist\
    ls -lh dist/ 2>/dev/null || true
fi
