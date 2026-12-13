#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

ARCH="${ARCH:-$(uname -m)}"
APPDIR="$ROOT_DIR/build/KuroDex.AppDir"
OUT_APPIMAGE="$ROOT_DIR/dist/KuroDex-Linux-${ARCH}.AppImage"
TOOLS_DIR="$ROOT_DIR/build/tools"

# Pick virtualenv if present (local dev), otherwise active python/pyinstaller (CI)
if [[ -x "$ROOT_DIR/.venv/bin/python" ]]; then
  PYTHON_BIN="$ROOT_DIR/.venv/bin/python"
  PIP_BIN="$ROOT_DIR/.venv/bin/pip"
  PYINSTALLER_BIN="$ROOT_DIR/.venv/bin/pyinstaller"
else
  PYTHON_BIN="$(command -v python3 || command -v python)"
  PIP_BIN="$PYTHON_BIN -m pip"
  PYINSTALLER_BIN="$(command -v pyinstaller || true)"
fi

if [[ "${SKIP_PYINSTALLER:-0}" != "1" ]]; then
  if [[ -z "${PYINSTALLER_BIN:-}" || ! -x "${PYINSTALLER_BIN:-/nonexistent}" ]]; then
    echo "[1/4] Instalando PyInstaller..."
    $PIP_BIN install -q pyinstaller
    if [[ -x "$ROOT_DIR/.venv/bin/pyinstaller" ]]; then
      PYINSTALLER_BIN="$ROOT_DIR/.venv/bin/pyinstaller"
    else
      PYINSTALLER_BIN="$(command -v pyinstaller)"
    fi
  fi

  if [[ ! -f "data/pokedex.db" ]]; then
    echo "[1/4] Construyendo data/pokedex.db..."
    "$PYTHON_BIN" -m etl.build_database
  fi

  if [[ ! -d "data/sprites" ]]; then
    echo "[1/4] Sincronizando sprites offline..."
    "$PYTHON_BIN" -m etl.sync_sprites --full-offline
  fi

  echo "[2/4] Empaquetando KuroDex con PyInstaller..."
  "$PYINSTALLER_BIN" --noconfirm --clean packaging/kurodex.spec
  "$PYTHON_BIN" packaging/copy_runtime_data.py
fi

if [[ ! -x "$ROOT_DIR/dist/KuroDex/KuroDex" ]]; then
  echo "Error: no se encontró dist/KuroDex/KuroDex" >&2
  exit 1
fi

echo "[3/4] Armando estructura AppDir en $APPDIR..."
rm -rf "$APPDIR"
mkdir -p \
  "$APPDIR/usr/bin" \
  "$APPDIR/usr/share/icons/hicolor/256x256/apps" \
  "$APPDIR/usr/share/applications" \
  "$APPDIR/usr/share/metainfo"

cp -a "$ROOT_DIR/dist/KuroDex" "$APPDIR/usr/bin/KuroDex"

# Generate crisp 256x256 PNG icon for AppImage standard compliance
"$PYTHON_BIN" - <<'PY'
from pathlib import Path
from PIL import Image

root = Path(".")
src = root / "ui_desktop" / "assets" / "kurodex_icon.png"
appdir = root / "build" / "KuroDex.AppDir"
img = Image.open(src).convert("RGBA").resize((256, 256), Image.Resampling.LANCZOS)
for dst in (
    appdir / "kurodex.png",
    appdir / ".DirIcon",
    appdir / "usr" / "share" / "icons" / "hicolor" / "256x256" / "apps" / "kurodex.png",
):
    img.save(dst, "PNG")
PY

cat > "$APPDIR/io.github.kazusynth.kurodex.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=KuroDex
Comment=Pokédex histórica 100% offline (Gen I–IX) y analizador de equipos
Exec=KuroDex
Icon=kurodex
Terminal=false
Categories=Game;
StartupWMClass=kurodex
StartupNotify=true
EOF
cp "$APPDIR/io.github.kazusynth.kurodex.desktop" "$APPDIR/usr/share/applications/io.github.kazusynth.kurodex.desktop"

RELEASE_DATE="$(date -u +%Y-%m-%d)"
cat > "$APPDIR/usr/share/metainfo/io.github.kazusynth.kurodex.appdata.xml" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<component type="desktop-application">
  <id>io.github.kazusynth.kurodex</id>
  <metadata_license>CC0-1.0</metadata_license>
  <project_license>MIT</project_license>
  <name>KuroDex</name>
  <summary>Historical offline Pokédex (Gen I–IX) and strategic team analyzer</summary>
  <description>
    <p>
      KuroDex is an offline-first historical Pokédex covering Generations I through IX
      with regional forms, Mega Evolutions, Gigantamax forms, strategic team analysis,
      Showdown import/export, custom capture trackers, and ES/PT-BR/EN localization.
    </p>
  </description>
  <launchable type="desktop-id">io.github.kazusynth.kurodex.desktop</launchable>
  <url type="homepage">https://github.com/KazuSynth/KuroDex</url>
  <content_rating type="oars-1.1" />
  <releases>
    <release version="1.2.0" date="${RELEASE_DATE}" />
  </releases>
  <provides>
    <binary>KuroDex</binary>
  </provides>
</component>
EOF

cat > "$APPDIR/AppRun" <<'EOF'
#!/usr/bin/env bash
set -e
HERE="$(dirname "$(readlink -f "$0")")"
export APPDIR="$HERE"
exec "$HERE/usr/bin/KuroDex/KuroDex" "$@"
EOF
chmod +x "$APPDIR/AppRun"

echo "[4/4] Generando AppImage con appimagetool..."
mkdir -p "$TOOLS_DIR"
RUNTIME_BIN="$TOOLS_DIR/runtime-${ARCH}"
if [[ ! -f "$RUNTIME_BIN" ]]; then
  RUNTIME_URL="https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-${ARCH}"
  echo "      Descargando runtime AppImage desde $RUNTIME_URL..."
  curl -fsSL --retry 3 --retry-delay 2 -o "$RUNTIME_BIN" "$RUNTIME_URL"
fi

if command -v appimagetool >/dev/null 2>&1; then
  APPIMAGETOOL_CMD=(appimagetool)
else
  TOOL_BIN="$TOOLS_DIR/appimagetool-${ARCH}.AppImage"
  if [[ ! -x "$TOOL_BIN" ]]; then
    URL="https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-${ARCH}.AppImage"
    echo "      Descargando appimagetool desde $URL..."
    curl -fsSL --retry 3 --retry-delay 2 -o "$TOOL_BIN" "$URL"
    chmod +x "$TOOL_BIN"
  fi
  APPIMAGETOOL_CMD=("$TOOL_BIN" --appimage-extract-and-run)
fi

rm -f "$OUT_APPIMAGE"
ARCH="$ARCH" "${APPIMAGETOOL_CMD[@]}" --no-appstream --runtime-file "$RUNTIME_BIN" "$APPDIR" "$OUT_APPIMAGE"
chmod +x "$OUT_APPIMAGE"

SIZE_MB="$("$PYTHON_BIN" -c "from pathlib import Path; print(f'{Path(\"$OUT_APPIMAGE\").stat().st_size / (1024*1024):.1f}')")"
echo "AppImage listo: $OUT_APPIMAGE (${SIZE_MB} MB)"
