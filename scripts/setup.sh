#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

python3 -c "import fontTools, potrace, uharfbuzz, PIL, numpy" 2>/dev/null || {
  echo "[setup] Installing Font Maker Python packages..."
  pip3 install --quiet -r "$ROOT/requirements.txt"
}
echo "[ok] Font Maker dependencies ready."
