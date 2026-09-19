#!/bin/bash
# =========================================================
# BUILD SCRIPT - Jarvis AI Command Center (macOS)
# =========================================================

set -e

echo "========================================"
echo "  JARVIS AI - macOS BUILDER"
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
echo "[2/3] Building for macOS..."
echo ""

# Build based on argument
BUILD_TARGET="${1:-current}"

case "$BUILD_TARGET" in
    "mac"|"macos")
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
        echo "Usage: ./build-mac.sh [mac|all|current]"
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
    ls -lh dist/

    # Ad-hoc code sign if on macOS and no Developer ID is configured
    if command -v codesign &> /dev/null; then
        echo "Applying ad-hoc code signature to built apps..."
        find dist/ -maxdepth 2 -name "*.app" -exec codesign --force --deep -s - {} + 2>/dev/null || true
    fi

    echo ""
    echo "NOTE: If macOS Gatekeeper blocks opening an unsigned app, run:"
    echo "  xattr -cr /Applications/\"Jarvis AI Command Center.app\""
    echo ""
fi
