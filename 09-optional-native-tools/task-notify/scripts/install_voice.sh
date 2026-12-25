#!/usr/bin/env bash
set -euo pipefail

PLUGIN_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="$PLUGIN_DIR/.venv"

echo "Installing edge-tts into $VENV_DIR..."
if command -v uv >/dev/null 2>&1; then
  [ -d "$VENV_DIR" ] || uv venv "$VENV_DIR" --python python3
  uv pip install --python "$VENV_DIR/bin/python" edge-tts
else
  [ -d "$VENV_DIR" ] || python3 -m venv "$VENV_DIR"
  "$VENV_DIR/bin/pip" install --upgrade edge-tts
fi

echo "Pre-caching neural voice fallback clips..."
python3 "$PLUGIN_DIR/scripts/speak.py" --precache

echo "Testing desktop notification + neural voice..."
python3 "$PLUGIN_DIR/scripts/speak.py" --test
echo "Done! Voice notifications are active."
