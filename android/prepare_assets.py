#!/usr/bin/env python3
"""Prepare 100% offline assets and launcher icons for KuroDex Android.

Copies a clean, WAL-checkpointed snapshot of data/pokedex.db and all 6,460
WebP sprites from data/sprites/ into android/app/src/main/assets/, and builds
all Android mipmap + adaptive launcher icons from ui_desktop/assets/kurodex_icon.png.
"""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
ANDROID_DIR = ROOT / "android"
ASSETS_DIR = ANDROID_DIR / "app" / "src" / "main" / "assets"
RES_DIR = ANDROID_DIR / "app" / "src" / "main" / "res"
SRC_DB = ROOT / "data" / "pokedex.db"
SRC_SPRITES = ROOT / "data" / "sprites"
SRC_ICON = ROOT / "ui_desktop" / "assets" / "kurodex_icon.png"


def copy_clean_database() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    dst_db = ASSETS_DIR / "pokedex.db"
    if dst_db.exists():
        dst_db.unlink()

    print(f"[1/3] Exporting clean SQLite snapshot -> {dst_db}")
    src_conn = sqlite3.connect(str(SRC_DB))
    dst_conn = sqlite3.connect(str(dst_db))
    try:
        src_conn.backup(dst_conn)
        dst_conn.execute("PRAGMA journal_mode = DELETE")
        dst_conn.execute("PRAGMA user_version = 1")
        dst_conn.commit()
    finally:
        dst_conn.close()
        src_conn.close()

    # Remove any leftover journal files
    for suffix in ("-wal", "-shm", "-journal"):
        extra = Path(f"{dst_db}{suffix}")
        if extra.exists():
            extra.unlink()

    size_mb = dst_db.stat().st_size / (1024 * 1024)
    print(f"      Done ({size_mb:.1f} MB)")


def copy_sprites() -> None:
    dst_sprites = ASSETS_DIR / "sprites"
    print(f"[2/3] Syncing WebP sprites -> {dst_sprites}")
    if dst_sprites.exists():
        shutil.rmtree(dst_sprites)
    shutil.copytree(SRC_SPRITES, dst_sprites)
    count = sum(1 for _ in dst_sprites.rglob("*.webp"))
    print(f"      Done ({count} WebP sprites)")


def build_launcher_icons() -> None:
    print(f"[3/3] Building KuroDex launcher icons from {SRC_ICON}")
    base = Image.open(SRC_ICON).convert("RGBA")

    # Standard mipmap sizes
    densities = {
        "mipmap-mdpi": 48,
        "mipmap-hdpi": 72,
        "mipmap-xhdpi": 96,
        "mipmap-xxhdpi": 144,
        "mipmap-xxxhdpi": 192,
    }
    for folder, px in densities.items():
        out_dir = RES_DIR / folder
        out_dir.mkdir(parents=True, exist_ok=True)

        # Square mipmap icon preserving transparent corners (no dark outer box)
        resized = base.resize((px, px), Image.Resampling.LANCZOS)
        resized.save(out_dir / "ic_launcher.webp", "WEBP", quality=92)

        # Circular icon
        mask = Image.new("L", (px, px), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, px - 1, px - 1), fill=255)
        rnd = Image.new("RGBA", (px, px), (0, 0, 0, 0))
        rnd.paste(resized, (0, 0), mask)
        rnd.save(out_dir / "ic_launcher_round.webp", "WEBP", quality=92)

    # Adaptive icon foreground (432x432 with safe-zone inset ~72%)
    fg_dir = RES_DIR / "drawable-nodpi"
    fg_dir.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGBA", (432, 432), (0, 0, 0, 0))
    inner_px = 304
    inner = base.resize((inner_px, inner_px), Image.Resampling.LANCZOS)
    offset = (432 - inner_px) // 2
    canvas.alpha_composite(inner, (offset, offset))
    canvas.save(fg_dir / "ic_launcher_foreground_img.png", "PNG")

    # Crisp transparent-corner 192px app logo drawable for in-app header
    logo = base.resize((192, 192), Image.Resampling.LANCZOS)
    logo.save(fg_dir / "kurodex_logo.png", "PNG")

    # Update adaptive icon XMLs to point to our foreground image & Carbon Matte background
    (RES_DIR / "values" / "colors.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<resources>\n"
        '    <color name="ic_launcher_background">#0D0F12</color>\n'
        "</resources>\n",
        encoding="utf-8",
    )
    adaptive_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <background android:drawable="@color/ic_launcher_background" />\n'
        '    <foreground android:drawable="@drawable/ic_launcher_foreground_img" />\n'
        "</adaptive-icon>\n"
    )
    anydpi = RES_DIR / "mipmap-anydpi-v26"
    anydpi.mkdir(parents=True, exist_ok=True)
    (anydpi / "ic_launcher.xml").write_text(adaptive_xml, encoding="utf-8")
    (anydpi / "ic_launcher_round.xml").write_text(adaptive_xml, encoding="utf-8")

    # Remove default template vector drawables if present
    for old_name in ("ic_launcher_foreground.xml", "ic_launcher_background.xml"):
        old = RES_DIR / "drawable" / old_name
        if old.exists():
            old.unlink()

    print("      Done (all mipmap densities + adaptive icon + in-app logo)")


if __name__ == "__main__":
    copy_clean_database()
    copy_sprites()
    build_launcher_icons()
    print("KuroDex Android assets ready.")
