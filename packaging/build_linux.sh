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

if [[ ! -d "data/sprites" ]]; then
  .venv/bin/python -m etl.sync_sprites --full-offline
fi

.venv/bin/pyinstaller --noconfirm --clean packaging/kurodex.spec
.venv/bin/python packaging/copy_runtime_data.py

echo "Build Linux completado en: $ROOT_DIR/dist/KuroDex/KuroDex"
