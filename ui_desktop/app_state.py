"""Application controller, cross-platform QSettings, and Hybrid 50/50 SpriteManager.

Acts as the clean mediator between pure-Python core/ and PySide6 views via Qt signals.
Online PokéAPI fallback downloads strictly into an invisible temporary OS cache
(cleaned on exit) — never saving visible files into the user's project directory.
"""

from __future__ import annotations

import os
import shutil
import sqlite3
import sys
import threading
from pathlib import Path

from ui_desktop.qt_compat import QLocale, QObject, QRunnable, QSettings, Qt, QThreadPool, QTimer, Signal
from ui_desktop.qt_compat import QColor, QFont, QImage, QPainter, QPixmap, QPixmapCache

from core import (
    ALL_GAMES_ID,
    LANGUAGE_DISPLAY_NAMES,
    AbilityInfo,
    EphemeralOnlineSupport,
    GameContext,
    PokedexRepository,
    PokemonForm,
    TeamMember,
    TrackerProfile,
    TypeEngine,
    get_active_language,
    get_language_preference,
    set_language_preference,
    tr,
)

DEFAULT_GAME_ID = ALL_GAMES_ID  # Start in Global Encyclopedia by default


def get_app_root() -> Path:
    """Return writable project/bundle root cleanly on Linux, Windows, and PyInstaller."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_resource_path(relative_path: str) -> Path:
    """Resolve bundled read-only UI assets cleanly on Linux, Windows, and PyInstaller."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        candidate = Path(sys._MEIPASS) / relative_path
        if candidate.exists():
            return candidate
    return get_app_root() / relative_path


def get_user_data_dir() -> Path:
    """Return a standard writable user data directory for read-only bundles (AppImage / Program Files)."""
    if sys.platform.startswith("win"):
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
    return base / "KuroDex"


def _has_full_i18n_schema(db_path: Path) -> bool:
    """Return True if the SQLite database includes full ES/PT-BR/EN localization & encyclopedia schema."""
    conn: sqlite3.Connection | None = None
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        has_lookup = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='i18n_lookup'"
        ).fetchone()
        has_items = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='items'"
        ).fetchone()
        if not (has_lookup and has_items):
            return False
        move_cols = {r[1] for r in conn.execute("PRAGMA table_info(moves)").fetchall()}
        ability_cols = {r[1] for r in conn.execute("PRAGMA table_info(abilities)").fetchall()}
        species_cols = {r[1] for r in conn.execute("PRAGMA table_info(pokemon_species)").fetchall()}
        return (
            "name_pt_br" in move_cols
            and "description_pt_br" in move_cols
            and "effect_es" in move_cols
            and "name_pt_br" in ability_cols
            and "genus_pt_br" in species_cols
        )
    except sqlite3.Error:
        return False
    finally:
        if conn is not None:
            conn.close()


def _migrate_user_tables(old_db: Path, new_db: Path) -> None:
    """Copy user-owned tables from an older user DB into a freshly upgraded copy."""
    old_conn: sqlite3.Connection | None = None
    new_conn: sqlite3.Connection | None = None
    try:
        old_conn = sqlite3.connect(str(old_db))
        new_conn = sqlite3.connect(str(new_db))
        new_conn.execute("PRAGMA foreign_keys = OFF")
        for tbl in ("tracker_profiles", "profile_tracker", "user_tracker", "user_teams"):
            old_exists = old_conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (tbl,)
            ).fetchone()
            new_exists = new_conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (tbl,)
            ).fetchone()
            if not (old_exists and new_exists):
                continue
            old_cols = [r[1] for r in old_conn.execute(f"PRAGMA table_info({tbl})").fetchall()]
            new_cols = {r[1] for r in new_conn.execute(f"PRAGMA table_info({tbl})").fetchall()}
            shared = [c for c in old_cols if c in new_cols]
            if not shared:
                continue
            rows = old_conn.execute(f"SELECT {', '.join(shared)} FROM {tbl}").fetchall()
            if not rows:
                continue
            placeholders = ", ".join(["?"] * len(shared))
            new_conn.execute(f"DELETE FROM {tbl}")
            new_conn.executemany(
                f"INSERT OR REPLACE INTO {tbl} ({', '.join(shared)}) VALUES ({placeholders})",
                rows,
            )
        new_conn.commit()
        new_conn.execute("PRAGMA foreign_keys = ON")
    finally:
        if new_conn is not None:
            new_conn.close()
        if old_conn is not None:
            old_conn.close()


def ensure_writable_database(db_file: Path) -> Path:
    """Copy a read-only bundled pokedex.db (e.g. AppImage SquashFS) to writable user storage.

    If an older user copy already exists without the latest localization schema,
    atomically upgrades it while preserving all user profiles, captures, and teams.
    """
    if not db_file.exists():
        return db_file
    in_appimage = bool(os.environ.get("APPIMAGE") or os.environ.get("APPDIR"))
    is_writable = os.access(db_file, os.W_OK) and os.access(db_file.parent, os.W_OK)
    if is_writable and not in_appimage:
        return db_file

    user_dir = get_user_data_dir()
    user_dir.mkdir(parents=True, exist_ok=True)
    user_db = user_dir / "pokedex.db"
    needs_copy = not user_db.exists() or user_db.stat().st_size == 0
    needs_upgrade = (
        not needs_copy
        and not _has_full_i18n_schema(user_db)
        and _has_full_i18n_schema(db_file)
    )
    if needs_copy or needs_upgrade:
        tmp_db = user_dir / "pokedex.db.tmp"
        if tmp_db.exists():
            tmp_db.unlink()
        shutil.copy2(db_file, tmp_db)
        try:
            os.chmod(tmp_db, 0o644)
        except OSError:
            pass
        if needs_upgrade:
            try:
                _migrate_user_tables(user_db, tmp_db)
            except sqlite3.Error:
                tmp_db.unlink(missing_ok=True)
                return user_db
        for suffix in ("-wal", "-shm"):
            Path(f"{user_db}{suffix}").unlink(missing_ok=True)
        tmp_db.replace(user_db)
    return user_db


class _SpriteFetchTask(QRunnable):
    """Background PokéAPI sprite fetcher writing ONLY into invisible OS temp cache."""

    def __init__(
        self,
        online: EphemeralOnlineSupport,
        form_id: int,
        generation_id: int,
        rel_key: str,
        shiny: bool,
        callback,
    ) -> None:
        super().__init__()
        self._online = online
        self._form_id = form_id
        self._gen_id = generation_id
        self._rel_key = rel_key
        self._shiny = shiny
        self._callback = callback

    def run(self) -> None:
        data = self._online.fetch_sprite_bytes(
            rel_key=self._rel_key,
            form_id=self._form_id,
            generation_id=self._gen_id,
            shiny=self._shiny,
        )
        self._callback(self._rel_key, data is not None)


class _EnrichmentFetchTask(QRunnable):
    """Background 50/50 PokéAPI metadata helper storing strictly in invisible temp cache."""

    def __init__(
        self,
        online: EphemeralOnlineSupport,
        identifier: str,
        species_id: int,
        callback,
    ) -> None:
        super().__init__()
        self._online = online
        self._identifier = identifier
        self._species_id = species_id
        self._callback = callback

    def run(self) -> None:
        data = self._online.fetch_pokemon_enrichment(self._identifier, self._species_id)
        if data is not None:
            self._callback(self._identifier, data)


class _LocalSpriteDecodeTask(QRunnable):
    """Off-UI-thread local WebP -> scaled QImage decoder for buttery 60 FPS scrolling on low-end PCs."""

    def __init__(
        self,
        cache_key: str,
        rel_path: str,
        file_path: Path | None,
        raw_bytes: bytes | None,
        size: int,
        generation_id: int,
        callback,
    ) -> None:
        super().__init__()
        self._cache_key = cache_key
        self._rel_path = rel_path
        self._file_path = file_path
        self._raw_bytes = raw_bytes
        self._size = size
        self._gen_id = generation_id
        self._callback = callback

    def run(self) -> None:
        img = QImage()
        ok = False
        if self._file_path is not None:
            ok = img.load(str(self._file_path))
        elif self._raw_bytes:
            ok = img.loadFromData(self._raw_bytes)
        if ok and not img.isNull():
            mode = (
                Qt.FastTransformation
                if self._gen_id <= 5 and max(img.width(), img.height()) <= 104
                else Qt.SmoothTransformation
            )
            scaled = img.scaled(self._size, self._size, Qt.KeepAspectRatio, mode)
            self._callback(self._cache_key, self._rel_path, scaled)
        else:
            self._callback(self._cache_key, self._rel_path, None)


class SpriteManager(QObject):
    """Hybrid 50/50 local-first sprite cache + async off-thread decode + invisible temporary PokéAPI fallback."""

    sprite_loaded = Signal(str)
    _local_image_ready = Signal(str, str, object)  # cache_key, rel_path, QImage | None

    def __init__(
        self,
        sprites_dir: Path,
        online: EphemeralOnlineSupport,
        cache_mb: int = 96,
        allow_on_demand: bool = True,
    ) -> None:
        super().__init__()
        self._sprites_dir = sprites_dir
        self._online = online
        self._allow_on_demand = allow_on_demand
        self._online.set_enabled(allow_on_demand)
        self._inflight_lock = threading.Lock()
        self._inflight: set[str] = set()
        self._local_inflight: set[str] = set()
        self._failed_once: set[str] = set()
        self._pool = QThreadPool.globalInstance()
        cpu_n = os.cpu_count() or 2
        self._pool.setMaxThreadCount(max(2, min(4, cpu_n)))
        self.set_cache_limit_mb(cache_mb)

        # Coalesce rapid background decode finishes into one 16ms UI repaint batch
        self._pending_loaded: set[str] = set()
        self._flush_timer = QTimer(self)
        self._flush_timer.setSingleShot(True)
        self._flush_timer.setInterval(16)
        self._flush_timer.timeout.connect(self._flush_loaded_batch)
        self._local_image_ready.connect(self._on_local_image_ready)

    @property
    def sprites_dir(self) -> Path:
        return self._sprites_dir

    def set_sprites_dir(self, path: Path) -> None:
        self._sprites_dir = path
        QPixmapCache.clear()

    def set_cache_limit_mb(self, mb: int) -> None:
        QPixmapCache.setCacheLimit(max(16, mb) * 1024)

    def set_allow_on_demand(self, enabled: bool) -> None:
        self._allow_on_demand = enabled
        self._online.set_enabled(enabled)

    def clear_cache(self) -> None:
        with self._inflight_lock:
            self._failed_once.clear()
            self._local_inflight.clear()
        self._online.clear_failed()
        QPixmapCache.clear()

    def _on_local_image_ready(self, cache_key: str, rel_path: str, img: object) -> None:
        with self._inflight_lock:
            self._local_inflight.discard(cache_key)
        if isinstance(img, QImage) and not img.isNull():
            pm = QPixmap.fromImage(img)
            if not pm.isNull():
                QPixmapCache.insert(cache_key, pm)
                self._pending_loaded.add(rel_path)
                if not self._flush_timer.isActive():
                    self._flush_timer.start()

    def _flush_loaded_batch(self) -> None:
        if not self._pending_loaded:
            return
        batch = list(self._pending_loaded)
        self._pending_loaded.clear()
        for rel in batch:
            self.sprite_loaded.emit(rel)

    def _on_fetch_done(self, rel_key: str, ok: bool) -> None:
        with self._inflight_lock:
            self._inflight.discard(rel_key)
            if ok:
                self._failed_once.discard(rel_key)
            else:
                self._failed_once.add(rel_key)
        if ok:
            self.sprite_loaded.emit(rel_key)

    def _find_any_local_sprite(self, form_id: int | None, shiny: bool) -> Path | None:
        if form_id is None:
            return None
        sub = "shiny/" if shiny else ""
        for bucket in ("official", "gen5", "gen4", "gen3", "gen2", "gen1"):
            cand = self._sprites_dir / f"{bucket}/{sub}{form_id}.webp"
            if cand.exists() and cand.stat().st_size > 0:
                return cand
        return None

    def _scale_pixmap(self, raw: QPixmap, size: int, generation_id: int) -> QPixmap:
        mode = (
            Qt.FastTransformation
            if generation_id <= 5 and max(raw.width(), raw.height()) <= 104
            else Qt.SmoothTransformation
        )
        return raw.scaled(size, size, Qt.KeepAspectRatio, mode)

    def get_pixmap(
        self,
        rel_path: str,
        size: int = 84,
        *,
        form_id: int | None = None,
        generation_id: int = 5,
        shiny: bool = False,
        fallback_name: str = "?",
        accent_hex: str = "#262b34",
        async_local: bool = False,
    ) -> QPixmap:
        """Load sprite: RAM -> local offline bundle (sync or off-thread) -> temp cache -> async PokéAPI."""
        cache_key = f"{rel_path}|f{form_id}|s{int(shiny)}@{size}"
        cached = QPixmapCache.find(cache_key)
        if cached is not None and not cached.isNull():
            return cached

        # 1. Local bundled offline sprite
        full_path = self._sprites_dir / rel_path
        if rel_path and full_path.exists():
            if async_local:
                with self._inflight_lock:
                    if cache_key not in self._local_inflight:
                        self._local_inflight.add(cache_key)
                        task = _LocalSpriteDecodeTask(
                            cache_key=cache_key,
                            rel_path=rel_path,
                            file_path=full_path,
                            raw_bytes=None,
                            size=size,
                            generation_id=generation_id,
                            callback=self._local_image_ready.emit,
                        )
                        self._pool.start(task)
                return self._make_placeholder(size, fallback_name, accent_hex)
            raw = QPixmap(str(full_path))
            if not raw.isNull():
                scaled = self._scale_pixmap(raw, size, generation_id)
                QPixmapCache.insert(cache_key, scaled)
                return scaled

        # 2. Invisible temporary online cache (already fetched this session)
        if rel_path:
            temp_bytes = self._online.get_cached_sprite_bytes(rel_path)
            if temp_bytes:
                if async_local:
                    with self._inflight_lock:
                        if cache_key not in self._local_inflight:
                            self._local_inflight.add(cache_key)
                            task = _LocalSpriteDecodeTask(
                                cache_key=cache_key,
                                rel_path=rel_path,
                                file_path=None,
                                raw_bytes=temp_bytes,
                                size=size,
                                generation_id=generation_id,
                                callback=self._local_image_ready.emit,
                            )
                            self._pool.start(task)
                    return self._make_placeholder(size, fallback_name, accent_hex)
                raw = QPixmap()
                if raw.loadFromData(temp_bytes) and not raw.isNull():
                    scaled = self._scale_pixmap(raw, size, generation_id)
                    QPixmapCache.insert(cache_key, scaled)
                    return scaled

        # 3. Queue background 50/50 online fetch into invisible temporary cache (never visible disk)
        should_fetch = False
        if self._allow_on_demand and form_id is not None and rel_path:
            with self._inflight_lock:
                if rel_path not in self._inflight and rel_path not in self._failed_once:
                    self._inflight.add(rel_path)
                    should_fetch = True
        if should_fetch:
            task = _SpriteFetchTask(
                online=self._online,
                form_id=form_id,
                generation_id=generation_id,
                rel_key=rel_path,
                shiny=shiny,
                callback=self._on_fetch_done,
            )
            self._pool.start(task)

        # 4. While fetching (or offline), reuse any local sprite bucket for this form_id
        alt_local = self._find_any_local_sprite(form_id, shiny=shiny)
        if alt_local is not None:
            raw = QPixmap(str(alt_local))
            if not raw.isNull():
                return self._scale_pixmap(raw, size, generation_id)

        return self._make_placeholder(size, fallback_name, accent_hex)

    @staticmethod
    def _make_placeholder(size: int, name: str, accent_hex: str) -> QPixmap:
        key = f"__placeholder__:{name[:2]}:{accent_hex}:{size}"
        cached = QPixmapCache.find(key)
        if cached is not None and not cached.isNull():
            return cached

        pm = QPixmap(size, size)
        pm.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.Antialiasing)

        bg = QColor(accent_hex)
        bg.setAlpha(45)
        border = QColor(accent_hex)
        border.setAlpha(150)

        margin = max(6, size // 10)
        painter.setBrush(bg)
        painter.setPen(border)
        painter.drawEllipse(margin, margin, size - margin * 2, size - margin * 2)

        painter.setPen(QColor("#f3f4f6"))
        font = QFont("Inter", max(12, size // 4), QFont.Bold)
        painter.setFont(font)
        initials = (name[:2] or "?").upper()
        painter.drawText(pm.rect(), Qt.AlignCenter, initials)
        painter.end()

        QPixmapCache.insert(key, pm)
        return pm


class AppController(QObject):
    """Central MVC controller mediating between core/ repository and all Qt views."""

    game_changed = Signal(object)                     # GameContext
    profile_changed = Signal(object)                  # TrackerProfile
    pokemon_selected = Signal(object)                 # PokemonForm
    tracker_updated = Signal(int, bool, bool)         # form_id, caught, shiny_caught
    add_to_team_requested = Signal(object, object)    # PokemonForm, AbilityInfo | None
    add_member_to_team_requested = Signal(object)     # TeamMember
    compare_requested = Signal(int, int)              # species_id, game_id
    grid_columns_changed = Signal(int)
    language_changed = Signal(str)                    # resolved language code: es / pt_BR / en
    database_reloaded = Signal()
    enrichment_loaded = Signal(str, dict)             # identifier, metadata
    status_message = Signal(str)

    def __init__(
        self,
        db_path: Path | None = None,
        sprites_dir: Path | None = None,
        auto_cache_sprites: bool | None = None,
    ) -> None:
        super().__init__()
        self._settings = QSettings("KuroDex", "KuroDex")
        # Initialize language from saved preference (default: 'auto' -> OS/device language)
        saved_lang_pref = str(self._settings.value("ui/language", "auto") or "auto")
        set_language_preference(saved_lang_pref, system_locale=QLocale.system().name())
        root = get_app_root()

        default_db = root / "data" / "pokedex.db"
        if not default_db.exists():
            bundled_db = get_resource_path("data/pokedex.db")
            if bundled_db.exists():
                default_db = bundled_db

        default_sprites = root / "data" / "sprites"
        if not default_sprites.exists():
            bundled_sprites = get_resource_path("data/sprites")
            if bundled_sprites.exists():
                default_sprites = bundled_sprites

        saved_db = Path(str(self._settings.value("paths/db_path", str(default_db))))
        saved_sprites = Path(str(self._settings.value("paths/sprites_dir", str(default_sprites))))

        if db_path is not None:
            resolved_db = db_path
        else:
            candidate_db = (
                saved_db
                if saved_db.exists() and os.access(saved_db, os.W_OK) and os.access(saved_db.parent, os.W_OK)
                else default_db
            )
            resolved_db = ensure_writable_database(candidate_db)

        resolved_sprites = (
            sprites_dir
            if sprites_dir is not None
            else (saved_sprites if saved_sprites.exists() else default_sprites)
        )

        self._repo = PokedexRepository(resolved_db)
        cache_mb = int(self._settings.value("performance/pixmap_cache_mb", 128))
        # Hybrid 50/50 online support enabled by default (stores strictly in invisible temp cache)
        allow_on_demand = True if auto_cache_sprites is None else auto_cache_sprites
        self._online = EphemeralOnlineSupport(enabled=allow_on_demand)
        self._sprites = SpriteManager(
            resolved_sprites,
            online=self._online,
            cache_mb=cache_mb,
            allow_on_demand=allow_on_demand,
        )
        self._enrichment_inflight: set[str] = set()

        # Always start on Global Encyclopedia by default
        self._active_game = self._repo.get_game(DEFAULT_GAME_ID)
        self._selected_pokemon: PokemonForm | None = None

        saved_profile_id = int(self._settings.value("tracker/active_profile_id", 1))
        self._active_profile = self._repo.get_tracker_profile(saved_profile_id)

    @property
    def repo(self) -> PokedexRepository:
        return self._repo

    @property
    def sprites(self) -> SpriteManager:
        return self._sprites

    @property
    def online(self) -> EphemeralOnlineSupport:
        return self._online

    @property
    def settings(self) -> QSettings:
        return self._settings

    @property
    def active_game(self) -> GameContext:
        return self._active_game

    @property
    def active_profile(self) -> TrackerProfile:
        return self._active_profile

    @property
    def active_profile_id(self) -> int:
        return self._active_profile.profile_id

    def request_online_enrichment(self, identifier: str, species_id: int) -> None:
        """Asynchronously fetch supplemental PokéAPI details into invisible temp cache."""
        if not self._online.enabled or identifier in self._enrichment_inflight:
            return
        self._enrichment_inflight.add(identifier)

        def _done(ident: str, payload: dict) -> None:
            self._enrichment_inflight.discard(ident)
            self.enrichment_loaded.emit(ident, payload)

        QThreadPool.globalInstance().start(
            _EnrichmentFetchTask(self._online, identifier, species_id, _done)
        )

    def set_active_profile(self, profile_id: int) -> None:
        prof = self._repo.get_tracker_profile(profile_id)
        self._active_profile = prof
        self._settings.setValue("tracker/active_profile_id", prof.profile_id)
        self.profile_changed.emit(prof)

    def create_profile(self, name: str, base_game_id: int = ALL_GAMES_ID, notes: str = "") -> TrackerProfile:
        prof = self._repo.create_tracker_profile(name, base_game_id=base_game_id, notes=notes)
        self.set_active_profile(prof.profile_id)
        self.status_message.emit(f"Partida «{prof.name}» creada.")
        return prof

    def rename_active_profile(self, name: str, base_game_id: int | None = None, notes: str | None = None) -> TrackerProfile:
        prof = self._repo.update_tracker_profile(
            self._active_profile.profile_id,
            name=name,
            base_game_id=base_game_id,
            notes=notes,
        )
        self._active_profile = prof
        self.profile_changed.emit(prof)
        self.status_message.emit(f"Partida actualizada: «{prof.name}».")
        return prof

    def delete_active_profile(self) -> TrackerProfile:
        old_name = self._active_profile.name
        self._repo.delete_tracker_profile(self._active_profile.profile_id)
        profiles = self._repo.list_tracker_profiles()
        self._active_profile = profiles[0]
        self._settings.setValue("tracker/active_profile_id", self._active_profile.profile_id)
        self.profile_changed.emit(self._active_profile)
        self.status_message.emit(f"Partida «{old_name}» eliminada.")
        return self._active_profile

    @property
    def active_type_engine(self) -> TypeEngine:
        return self._repo.get_type_engine(self._active_game.id)

    @property
    def grid_columns(self) -> int:
        val = int(self._settings.value("ui/grid_columns", 3))
        return val if val in (3, 4, 5) else 3

    def set_grid_columns(self, cols: int) -> None:
        cols = max(3, min(5, cols))
        self._settings.setValue("ui/grid_columns", cols)
        self.grid_columns_changed.emit(cols)

    @property
    def language_preference(self) -> str:
        return get_language_preference()

    @property
    def active_language(self) -> str:
        return get_active_language()

    def set_language(self, pref: str) -> str:
        resolved = set_language_preference(pref, system_locale=QLocale.system().name())
        self._settings.setValue("ui/language", get_language_preference())
        self._repo.reload_caches()
        self._active_game = self._repo.get_game(self._active_game.id)
        self.language_changed.emit(resolved)
        lang_label = LANGUAGE_DISPLAY_NAMES.get(resolved, resolved)
        self.status_message.emit(tr("lang_changed_toast", lang=lang_label))
        return resolved

    def set_game(self, game_id: int) -> None:
        if game_id == self._active_game.id:
            return
        self._active_game = self._repo.get_game(game_id)
        self._settings.setValue("context/game_id", game_id)
        self.game_changed.emit(self._active_game)

    def select_pokemon(self, pokemon: PokemonForm) -> None:
        self._selected_pokemon = pokemon
        self.pokemon_selected.emit(pokemon)

    def select_pokemon_by_form_id(self, form_id: int) -> None:
        mon = self._repo.get_pokemon_form(form_id, self._active_game.id)
        if mon is not None:
            self.select_pokemon(mon)

    def toggle_caught(
        self,
        form_id: int,
        *,
        caught: bool | None = None,
        shiny_caught: bool | None = None,
        game_id: int | None = None,
    ) -> None:
        target_gid = self._active_game.id if game_id is None else game_id
        pid = self._active_profile.profile_id
        current = self._repo.get_pokemon_form(form_id, target_gid, profile_id=pid)
        if current is None:
            return
        next_caught = (not current.caught) if caught is None else caught
        next_shiny = current.shiny_caught if shiny_caught is None else shiny_caught
        if not next_caught:
            next_shiny = False
        entry = self._repo.set_tracker_status(
            target_gid,
            form_id,
            caught=next_caught,
            shiny_caught=next_shiny,
            profile_id=pid,
        )
        self.tracker_updated.emit(form_id, entry.caught, entry.shiny_caught)

    def update_tracker_notes(self, form_id: int, nickname: str, notes: str, *, game_id: int | None = None) -> None:
        target_gid = self._active_game.id if game_id is None else game_id
        entry = self._repo.set_tracker_status(
            target_gid,
            form_id,
            nickname=nickname,
            notes=notes,
            profile_id=self._active_profile.profile_id,
        )
        self.tracker_updated.emit(form_id, entry.caught, entry.shiny_caught)
        self.status_message.emit("Notas de captura guardadas.")

    def save_tracker_build(
        self,
        form_id: int,
        *,
        caught: bool,
        shiny_caught: bool,
        nickname: str,
        notes: str,
        level: int,
        ability_id: int | None,
        nature_id: int | None,
        item: str,
        move_ids: list[int],
        game_id: int | None = None,
    ) -> None:
        target_gid = self._active_game.id if game_id is None else game_id
        entry = self._repo.set_tracker_status(
            target_gid,
            form_id,
            caught=caught,
            shiny_caught=shiny_caught,
            nickname=nickname,
            notes=notes,
            level=level,
            ability_id=ability_id,
            nature_id=nature_id,
            item=item,
            move_ids=move_ids,
            profile_id=self._active_profile.profile_id,
        )
        self.tracker_updated.emit(form_id, entry.caught, entry.shiny_caught)
        self.status_message.emit(f"Guardado en «{self._active_profile.name}».")

    def request_add_to_team(self, pokemon: PokemonForm, ability: AbilityInfo | None = None) -> None:
        member = self._repo.build_team_member_from_tracker(
            pokemon.form_id,
            self._active_game.id,
            profile_id=self._active_profile.profile_id,
        )
        if member is not None:
            if ability is not None and pokemon.caught_ability_id is None:
                member.active_ability = ability
            self.add_member_to_team_requested.emit(member)
        else:
            self.add_to_team_requested.emit(pokemon, ability)

    def request_add_member_to_team(self, member: TeamMember) -> None:
        self.add_member_to_team_requested.emit(member)

    def request_compare(self, species_id: int, game_id: int | None = None) -> None:
        self.compare_requested.emit(species_id, self._active_game.id if game_id is None else game_id)

    def reload_database(self, new_db_path: Path | None = None) -> None:
        if new_db_path is not None and new_db_path != self._repo.db_path:
            self._repo.close()
            self._repo = PokedexRepository(new_db_path)
            self._settings.setValue("paths/db_path", str(new_db_path))
        else:
            self._repo.reload_caches()
        self._sprites.clear_cache()
        self._active_game = self._repo.get_game(self._active_game.id)
        self.database_reloaded.emit()
        self.game_changed.emit(self._active_game)
        self.status_message.emit("Base de datos sincronizada.")

    def close(self) -> None:
        self._sprites._flush_timer.stop()
        self._online.cleanup()
        self._repo.close()
