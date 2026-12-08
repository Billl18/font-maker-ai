#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

check_deps() {
  local py_bin="$1"
  "$py_bin" -c "import fontTools, potrace, uharfbuzz, PIL, numpy" 2>/dev/null
}

if command -v python3 >/dev/null 2>&1 && check_deps python3; then
  echo "[ok] Font Maker dependencies already ready (python3)."
  exit 0
fi

if [ -x "$ROOT/.venv/bin/python" ] && check_deps "$ROOT/.venv/bin/python"; then
  echo "[ok] Font Maker dependencies already ready (.venv)."
  echo "[tip] Run scripts via $ROOT/.venv/bin/python"
  exit 0
fi

echo "[setup] Installing Font Maker Python packages for Linux/macOS..."
if pip3 install --quiet --break-system-packages -r "$ROOT/requirements.txt" 2>/dev/null; then
  :
elif pip3 install --quiet -r "$ROOT/requirements.txt" 2>/dev/null; then
  :
else
  echo "[setup] Creating local virtualenv (.venv) for PEP-668 environment..."
  python3 -m venv "$ROOT/.venv"
  "$ROOT/.venv/bin/pip" install --quiet -r "$ROOT/requirements.txt"
  echo "[ok] Font Maker dependencies ready in $ROOT/.venv/bin/python"
  exit 0
fi

if check_deps python3; then
  echo "[ok] Font Maker dependencies ready (python3)."
else
  echo "[error] Failed to verify Python packages." >&2
  exit 1
fi
