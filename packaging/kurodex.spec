# -*- mode: python ; coding: utf-8 -*-
"""Cross-platform PyInstaller spec for KuroDex (Windows & Linux)."""

import sys
from pathlib import Path

block_cipher = None
project_root = Path(SPECPATH).parent

datas = [
    (str(project_root / "ui_desktop" / "styles" / "carbon_crimson.qss"), "ui_desktop/styles"),
    (str(project_root / "ui_desktop" / "assets" / "kurodex_icon.png"), "ui_desktop/assets"),
    (str(project_root / "ui_desktop" / "assets" / "kurodex_icon.ico"), "ui_desktop/assets"),
    (str(project_root / "ui_desktop" / "assets" / "chevron_down.svg"), "ui_desktop/assets"),
]

db_file = project_root / "data" / "pokedex.db"
if db_file.exists():
    datas.append((str(db_file), "data"))

icon_file = (
    str(project_root / "ui_desktop" / "assets" / "kurodex_icon.ico")
    if sys.platform.startswith("win")
    else str(project_root / "ui_desktop" / "assets" / "kurodex_icon.png")
)

a = Analysis(
    [str(project_root / "kurodex.py")],
    pathex=[str(project_root)],
    binaries=[],
    datas=datas,
    hiddenimports=["PySide6.QtSvg"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtPdf", "PySide6.Qt3DCore"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="KuroDex",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    icon=icon_file,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="KuroDex",
)
