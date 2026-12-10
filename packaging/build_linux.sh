#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ ! -d ".venv" ]]; then
  python3 -m venv .venv
fi

.venv/bin/pip install -q -r requirements.txt pyinstaller

if [[ ! -f "data/pokedex.db" ]]; then
  .venv/bin/python -m etl.build_database
fi

.venv/bin/pyinstaller --noconfirm --clean packaging/kurodex.spec

if [[ -d "data/sprites" ]]; then
  mkdir -p dist/KuroDex/data/sprites
  cp -r data/sprites/* dist/KuroDex/data/sprites/ 2>/dev/null || true
fi

echo "Build Linux completado en: $ROOT_DIR/dist/KuroDex/KuroDex"
