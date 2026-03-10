#!/bin/bash
# OpenTerminal startup script for Replit
set -e

echo "============================================"
echo "  OPENTERMINAL — Bloomberg-Style Platform"
echo "============================================"

# Auto-detect backend directory (handles nested uploads)
if [ -d "backend" ]; then
  BACKEND_DIR="backend"
elif [ -d "openterminal/backend" ]; then
  BACKEND_DIR="openterminal/backend"
elif [ -d "untitled folder/openterminal/backend" ]; then
  BACKEND_DIR="untitled folder/openterminal/backend"
else
  # Search for main.py to find backend
  MAIN_PY=$(find . -name "main.py" -path "*/backend/*" -type f 2>/dev/null | head -1)
  if [ -n "$MAIN_PY" ]; then
    BACKEND_DIR=$(dirname "$MAIN_PY")
  else
    echo "ERROR: Cannot find backend directory with main.py"
    exit 1
  fi
fi

echo "Found backend at: $BACKEND_DIR"

# Install Python dependencies
echo "[1/2] Installing Python dependencies..."
cd "$BACKEND_DIR"
pip install -q -r requirements.txt

# Start the backend
echo "[2/2] Starting server..."
echo ""
echo "  OpenTerminal is running!"
echo "  Open the Webview tab to see the terminal."
echo ""
export PORT="${PORT:-8000}"
export PYTHONPATH="$(pwd)"
python main.py
