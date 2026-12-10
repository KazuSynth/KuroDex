#!/usr/bin/env python3
"""Copy a clean SQLite snapshot and offline WebP sprites into dist/KuroDex/data/."""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DB = ROOT / "data" / "pokedex.db"
SRC_SPRITES = ROOT / "data" / "sprites"
DIST_DATA = ROOT / "dist" / "KuroDex" / "data"


def copy_clean_database() -> None:
    if not SRC_DB.exists():
        raise FileNotFoundError(f"Database not found: {SRC_DB}. Run: python -m etl.build_database")

    DIST_DATA.mkdir(parents=True, exist_ok=True)
    dst_db = DIST_DATA / "pokedex.db"
    if dst_db.exists():
        dst_db.unlink()

    src_conn = sqlite3.connect(str(SRC_DB))
    dst_conn = sqlite3.connect(str(dst_db))
    try:
        src_conn.backup(dst_conn)
        dst_conn.execute("PRAGMA journal_mode = DELETE")
        dst_conn.commit()
    finally:
        dst_conn.close()
        src_conn.close()

    for suffix in ("-wal", "-shm", "-journal"):
        extra = Path(f"{dst_db}{suffix}")
        if extra.exists():
            extra.unlink()

    size_mb = dst_db.stat().st_size / (1024 * 1024)
    print(f"[data] Clean SQLite snapshot -> {dst_db} ({size_mb:.1f} MB)")


def copy_sprites() -> None:
    if not SRC_SPRITES.exists():
        print(f"[data] Skipping sprites (directory not found: {SRC_SPRITES})")
        return

    dst_sprites = DIST_DATA / "sprites"
    if dst_sprites.exists():
        shutil.rmtree(dst_sprites)
    shutil.copytree(SRC_SPRITES, dst_sprites)
    count = sum(1 for _ in dst_sprites.rglob("*.webp"))
    print(f"[data] Copied {count} WebP sprites -> {dst_sprites}")


if __name__ == "__main__":
    copy_clean_database()
    copy_sprites()
