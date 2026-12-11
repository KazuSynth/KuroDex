# -*- mode: python ; coding: utf-8 -*-
"""Cross-platform PyInstaller spec for KuroDex (Windows x64/x86 & Linux)."""

import importlib.util
import os
import sys
from pathlib import Path

block_cipher = None
project_root = Path(SPECPATH).parent

prefer_pyqt5 = os.environ.get("KURODEX_QT_API", "").strip().lower() == "pyqt5"
use_pyside6 = (not prefer_pyqt5) and importlib.util.find_spec("PySide6") is not None

if use_pyside6:
    qt_hiddenimports = ["PySide6.QtSvg"]
    qt_excludes = [
        "PyQt5",
        "PyQt6",
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtPdf",
        "PySide6.Qt3DCore",
    ]
else:
    qt_hiddenimports = ["PyQt5.QtSvg", "PyQt5.sip"]
    qt_excludes = [
        "PySide6",
        "PyQt6",
        "PyQt5.QtWebEngineCore",
        "PyQt5.QtWebEngineWidgets",
        "PyQt5.Qt3DCore",
        "PyQt5.QtQuick",
        "PyQt5.QtQml",
    ]

datas = [
    (str(project_root / "ui_desktop" / "styles" / "carbon_crimson.qss"), "ui_desktop/styles"),
    (str(project_root / "ui_desktop" / "assets" / "kurodex_icon.png"), "ui_desktop/assets"),
    (str(project_root / "ui_desktop" / "assets" / "kurodex_icon.ico"), "ui_desktop/assets"),
    (str(project_root / "ui_desktop" / "assets" / "chevron_down.svg"), "ui_desktop/assets"),
]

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
    hiddenimports=qt_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=qt_excludes,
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
    upx=False,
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
    upx=False,
    upx_exclude=[],
    name="KuroDex",
)
