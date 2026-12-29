"""Parameterized SQLite repository for KuroDex. Pure Python, zero GUI dependencies."""

from __future__ import annotations

import json
import sqlite3
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from core.i18n import (
    get_active_language,
    localize_egg_groups,
    localize_form_name,
    localize_generation_meta,
    localize_growth_rate,
    localize_nature_name,
    localize_type_name,
)
from core.models import (
    AbilityInfo,
    EncounterEntry,
    EvolutionStage,
    GameContext,
    ItemInfo,
    LearnsetEntry,
    MoveInfo,
    NatureInfo,
    PokemonForm,
    SavedTeam,
    TeamMember,
    TrackerEntry,
    TrackerProfile,
    TypeInfo,
)
from core.type_engine import TypeEngine

ALL_GAMES_ID = 0
LATEST_MAINLINE_GAME_ID = 20  # Escarlata y Púrpura (Gen IX) fallback for global tracker writes
_UNSET = object()

# Canonical Generation contexts (1 representative game_id per Generation I..IX)
# Preserves all existing DB foreign keys while presenting a clean Generation-based UX.
GENERATION_CANONICAL_GAME_IDS: dict[int, int] = {
    1: 2,   # Gen I — Amarillo / Rojo y Azul
    2: 4,   # Gen II — Cristal / Oro y Plata
    3: 6,   # Gen III — Esmeralda / Rubí / Zafiro / RFVH
    4: 9,   # Gen IV — Platino / Diamante / Perla / HGSS
    5: 11,  # Gen V — Teselia (Blanco y Negro / B2N2)
    6: 14,  # Gen VI — Kalos / Hoenn (X/Y / ROZA)
    7: 16,  # Gen VII — Alola (Sol/Luna / USUL)
    8: 17,  # Gen VIII — Galar / Hisui (Espada/Escudo / DBPR / PLA)
    9: 20,  # Gen IX — Paldea (Escarlata y Púrpura)
}

GENERATION_LABELS: dict[int, tuple[str, str, str]] = {
    1: ("Generación I — Kanto", "Gen I", "Kanto (Gen I)"),
    2: ("Generación II — Johto", "Gen II", "Johto (Gen II)"),
    3: ("Generación III — Hoenn", "Gen III", "Hoenn (Gen III)"),
    4: ("Generación IV — Sinnoh", "Gen IV", "Sinnoh (Gen IV)"),
    5: ("Generación V — Teselia", "Gen V", "Teselia (Gen V)"),
    6: ("Generación VI — Kalos", "Gen VI", "Kalos (Gen VI)"),
    7: ("Generación VII — Alola", "Gen VII", "Alola (Gen VII)"),
    8: ("Generación VIII — Galar", "Gen VIII", "Galar (Gen VIII)"),
    9: ("Generación IX — Paldea", "Gen IX", "Paldea (Gen IX)"),
}

GLOBAL_CATALOG_GAME = GameContext(
    id=ALL_GAMES_ID,
    version_group_id=25,
    name="Todos los Pokémon (Enciclopedia Global)",
    short_name="Todos los Pokémon",
    region_title="Enciclopedia Global (Gen I–IX)",
    generation_id=9,
    max_species_id=1025,
    has_abilities=True,
    has_physical_special_split=True,
    has_fairy_type=True,
    has_megas=True,
    regional_pokedex_id=None,
    is_global_catalog=True,
)


def _normalize_search(text: str) -> str:
    """Case-insensitive, accent-insensitive normalization for fast search."""
    decomposed = unicodedata.normalize("NFKD", text.strip().lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


class PokedexRepository:
    """Thread-safe-friendly read/write gateway to local pokedex.db."""

    def __init__(self, db_path: str | Path) -> None:
        self._db_path = Path(db_path)
        if not self._db_path.exists():
            raise FileNotFoundError(f"Base de datos no encontrada: {self._db_path}")

        self._conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._configure_pragmas()
        self._ensure_schema_migrations()

        self._games_cache: dict[int, GameContext] = {}
        self._types_cache: dict[int, TypeInfo] = {}
        self._abilities_cache: dict[int, AbilityInfo] = {}
        self._ability_mods_cache: dict[int, dict[int, float]] | None = None
        self._natures_cache: list[NatureInfo] | None = None
        self._type_engines: dict[int, TypeEngine] = {}
        self._catalog_cache: dict[tuple[int, bool, str, int | None], list[PokemonForm]] = {}
        move_cols = {row["name"] for row in self._conn.execute("PRAGMA table_info(moves)").fetchall()}
        self._has_move_i18n = {"name_pt_br", "description_en", "description_pt_br"}.issubset(move_cols)
        self._has_move_effect_cols = {"effect_es", "effect_en", "effect_pt_br"}.issubset(move_cols)
        mgd_cols = {row["name"] for row in self._conn.execute("PRAGMA table_info(move_gen_data)").fetchall()}
        self._has_move_effect_chance = "effect_chance" in mgd_cols
        ab_cols = {row["name"] for row in self._conn.execute("PRAGMA table_info(abilities)").fetchall()}
        self._has_ability_desc_en = "description_en" in ab_cols
        self._has_ability_pt_br = {"name_pt_br", "description_pt_br"}.issubset(ab_cols)
        self._has_ability_effect_cols = {"effect_es", "effect_en", "effect_pt_br"}.issubset(ab_cols)
        sp_cols = {row["name"] for row in self._conn.execute("PRAGMA table_info(pokemon_species)").fetchall()}
        self._has_species_i18n = {"genus_en", "genus_pt_br", "flavor_text_en", "flavor_text_pt_br"}.issubset(sp_cols)
        tables = {r[0] for r in self._conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        self._has_i18n_lookup = "i18n_lookup" in tables
        self._has_items_table = "items" in tables
        self._evo_i18n: dict[str, tuple[str, str]] = {}
        self._enc_i18n: dict[str, tuple[str, str]] = {}
        self._reload_static_caches()

    @property
    def db_path(self) -> Path:
        return self._db_path

    def _configure_pragmas(self) -> None:
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.execute("PRAGMA journal_mode = WAL")
        self._conn.execute("PRAGMA synchronous = NORMAL")
        self._conn.execute("PRAGMA busy_timeout = 5000")
        self._conn.execute("PRAGMA cache_size = -64000")
        self._conn.execute("PRAGMA temp_store = MEMORY")

    def _ensure_schema_migrations(self) -> None:
        """Idempotently add newer user_tracker build columns to existing pokedex.db files."""
        cols = {
            row["name"]
            for row in self._conn.execute("PRAGMA table_info(user_tracker)").fetchall()
        }
        additions = [
            ("level", "INTEGER NOT NULL DEFAULT 50"),
            ("ability_id", "INTEGER REFERENCES abilities(id)"),
            ("nature_id", "INTEGER REFERENCES natures(id)"),
            ("item", "TEXT NOT NULL DEFAULT ''"),
            ("move_ids_json", "TEXT NOT NULL DEFAULT '[]'"),
        ]
        with self._conn:
            for col_name, col_def in additions:
                if col_name not in cols:
                    self._conn.execute(f"ALTER TABLE user_tracker ADD COLUMN {col_name} {col_def}")

            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tracker_profiles (
                    profile_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    base_game_id INTEGER NOT NULL DEFAULT 0,
                    notes TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS profile_tracker (
                    profile_id INTEGER NOT NULL REFERENCES tracker_profiles(profile_id) ON DELETE CASCADE,
                    form_id INTEGER NOT NULL REFERENCES pokemon_forms(id),
                    caught INTEGER NOT NULL DEFAULT 0,
                    shiny_caught INTEGER NOT NULL DEFAULT 0,
                    nickname TEXT NOT NULL DEFAULT '',
                    notes TEXT NOT NULL DEFAULT '',
                    level INTEGER NOT NULL DEFAULT 50,
                    ability_id INTEGER REFERENCES abilities(id),
                    nature_id INTEGER REFERENCES natures(id),
                    item TEXT NOT NULL DEFAULT '',
                    move_ids_json TEXT NOT NULL DEFAULT '[]',
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (profile_id, form_id)
                )
                """
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_profile_tracker_prof ON profile_tracker(profile_id, caught, shiny_caught)"
            )
            count = self._conn.execute("SELECT COUNT(*) FROM tracker_profiles").fetchone()[0]
            if count == 0:
                now = datetime.now(timezone.utc).isoformat()
                self._conn.execute(
                    "INSERT INTO tracker_profiles (name, base_game_id, notes, updated_at) VALUES (?, ?, ?, ?)",
                    ("Mi Partida Principal", ALL_GAMES_ID, "Progreso personalizable (original o HackROM)", now),
                )

    def reload_caches(self) -> None:
        """Clear and reload all in-memory caches after external DB updates."""
        self._games_cache.clear()
        self._types_cache.clear()
        self._abilities_cache.clear()
        self._ability_mods_cache = None
        self._natures_cache = None
        self._type_engines.clear()
        self._reload_static_caches()

    def close(self) -> None:
        self._conn.close()

    def _reload_static_caches(self) -> None:
        for row in self._conn.execute(
            """
            SELECT id, version_group_id, name, short_name, region_title,
                   generation_id, max_species_id, has_abilities,
                   has_physical_special_split, has_fairy_type, has_megas,
                   regional_pokedex_id
            FROM games
            ORDER BY id
            """
        ):
            self._games_cache[row["id"]] = GameContext(
                id=row["id"],
                version_group_id=row["version_group_id"],
                name=row["name"],
                short_name=row["short_name"],
                region_title=row["region_title"],
                generation_id=row["generation_id"],
                max_species_id=row["max_species_id"],
                has_abilities=bool(row["has_abilities"]),
                has_physical_special_split=bool(row["has_physical_special_split"]),
                has_fairy_type=bool(row["has_fairy_type"]),
                has_megas=bool(row["has_megas"]),
                regional_pokedex_id=row["regional_pokedex_id"],
            )

        lang = get_active_language()
        self._catalog_cache.clear()
        for row in self._conn.execute(
            "SELECT id, identifier, name, name_en, color_hex, is_special_pre_gen4 FROM types ORDER BY id"
        ):
            self._types_cache[row["id"]] = TypeInfo(
                id=row["id"],
                identifier=row["identifier"],
                name=localize_type_name(row["identifier"], row["name"], row["name_en"], lang),
                name_en=row["name_en"],
                color_hex=row["color_hex"],
                is_special_pre_gen4=bool(row["is_special_pre_gen4"]),
            )

        ab_cols_sql = ["id", "identifier", "name", "name_en", "description"]
        if self._has_ability_desc_en:
            ab_cols_sql.append("description_en")
        if self._has_ability_pt_br:
            ab_cols_sql.extend(["name_pt_br", "description_pt_br"])
        if self._has_ability_effect_cols:
            ab_cols_sql.extend(["effect_es", "effect_en", "effect_pt_br"])
        for row in self._conn.execute(f"SELECT {', '.join(ab_cols_sql)} FROM abilities ORDER BY id"):
            ab_name, ab_desc, ab_effect = self._localized_ability_fields(row, lang)
            self._abilities_cache[row["id"]] = AbilityInfo(
                id=row["id"],
                identifier=row["identifier"],
                name=ab_name,
                name_en=row["name_en"],
                description=ab_desc,
                effect_text=ab_effect,
            )

        self._evo_i18n.clear()
        self._enc_i18n.clear()
        if self._has_i18n_lookup:
            for row in self._conn.execute(
                "SELECT category, key_text, text_es, text_pt_br, text_en FROM i18n_lookup"
            ):
                if row["category"] == "evo":
                    self._evo_i18n[row["key_text"]] = (row["text_pt_br"], row["text_en"])
                elif row["category"] == "encounter_method":
                    self._enc_i18n[row["key_text"]] = (row["text_es"], row["text_pt_br"])

    def _localized_ability_fields(self, row: sqlite3.Row, lang: str) -> tuple[str, str, str]:
        name_es = row["name"]
        name_en = row["name_en"] or name_es
        desc_es = row["description"] or ""
        eff_es = row["effect_es"] if self._has_ability_effect_cols else ""
        eff_en = row["effect_en"] if self._has_ability_effect_cols else ""
        eff_pt = row["effect_pt_br"] if self._has_ability_effect_cols else ""
        if lang == "en":
            desc_en = row["description_en"] if self._has_ability_desc_en and row["description_en"] else desc_es
            return name_en, desc_en, (eff_en or desc_en)
        if lang == "pt_BR":
            name_pt = (row["name_pt_br"] if self._has_ability_pt_br else "") or name_en or name_es
            desc_pt = (row["description_pt_br"] if self._has_ability_pt_br else "") or desc_es
            return name_pt, desc_pt, (eff_pt or desc_pt)
        return name_es, desc_es, (eff_es or desc_es)

    def _localize_evo_detail(self, detail_es: str, lang: str) -> str:
        if not detail_es or lang == "es":
            return detail_es
        pair = self._evo_i18n.get(detail_es)
        if pair is not None:
            return pair[0] if lang == "pt_BR" else pair[1]
        if lang == "en" and detail_es.startswith("Nv. "):
            return "Lv. " + detail_es[4:]
        return detail_es

    def _localize_encounter_method(self, method_en: str, lang: str) -> str:
        if not method_en or lang == "en":
            return method_en
        pair = self._enc_i18n.get(method_en)
        if pair is not None:
            return pair[0] if lang == "es" else pair[1]
        return method_en

    # ------------------------------------------------------------------
    # Context, Types, Natures, TypeEngine
    # ------------------------------------------------------------------

    def _global_catalog_game(self) -> GameContext:
        full_name, short_name, region_title = localize_generation_meta(0, is_global=True)
        return GameContext(
            id=ALL_GAMES_ID,
            version_group_id=25,
            name=full_name,
            short_name=short_name,
            region_title=region_title,
            generation_id=9,
            max_species_id=1025,
            has_abilities=True,
            has_physical_special_split=True,
            has_fairy_type=True,
            has_megas=True,
            regional_pokedex_id=None,
            is_global_catalog=True,
        )

    def list_games(self, *, include_global: bool = False) -> list[GameContext]:
        games = list(self._games_cache.values())
        if include_global:
            return [self._global_catalog_game(), *games]
        return games

    def list_generations(self, *, include_global: bool = True) -> list[GameContext]:
        """Return one clean GameContext per Generation (I..IX), optionally prefixed with Global."""
        result: list[GameContext] = [self._global_catalog_game()] if include_global else []
        for gen_id in range(1, 10):
            base = self._games_cache[GENERATION_CANONICAL_GAME_IDS[gen_id]]
            full_name, short_name, region_title = localize_generation_meta(gen_id, is_global=False)
            max_sp = 905 if gen_id == 8 else base.max_species_id
            result.append(
                GameContext(
                    id=base.id,
                    version_group_id=base.version_group_id,
                    name=full_name,
                    short_name=short_name,
                    region_title=region_title,
                    generation_id=gen_id,
                    max_species_id=max_sp,
                    has_abilities=base.has_abilities,
                    has_physical_special_split=base.has_physical_special_split,
                    has_fairy_type=base.has_fairy_type,
                    has_megas=base.has_megas,
                    regional_pokedex_id=base.regional_pokedex_id,
                    is_global_catalog=False,
                )
            )
        return result

    def get_generation_context(self, generation_id: int) -> GameContext:
        for ctx in self.list_generations(include_global=False):
            if ctx.generation_id == generation_id:
                return ctx
        return self._global_catalog_game()

    def get_game(self, game_id: int) -> GameContext:
        if game_id == ALL_GAMES_ID:
            return self._global_catalog_game()
        if game_id not in self._games_cache:
            raise KeyError(f"Juego no encontrado: {game_id}")
        # Return clean generation-labeled context if it's a canonical generation ID
        for gen_id, canonical_id in GENERATION_CANONICAL_GAME_IDS.items():
            if game_id == canonical_id:
                return self.get_generation_context(gen_id)
        return self._games_cache[game_id]

    def get_games_for_species(self, species_id: int) -> list[GameContext]:
        """Return all mainline games where a given species existed historically."""
        row = self._conn.execute(
            "SELECT debut_generation_id FROM pokemon_species WHERE id = ?",
            (species_id,),
        ).fetchone()
        if row is None:
            return self.list_games()
        debut_gen = int(row["debut_generation_id"])
        return [
            g for g in self._games_cache.values()
            if g.generation_id >= debut_gen and species_id <= g.max_species_id
        ]

    def get_generations_for_species(self, species_id: int) -> list[GameContext]:
        """Return all Generations (I..IX) where a given species existed historically."""
        row = self._conn.execute(
            "SELECT debut_generation_id FROM pokemon_species WHERE id = ?",
            (species_id,),
        ).fetchone()
        debut_gen = int(row["debut_generation_id"]) if row is not None else 1
        return [
            g for g in self.list_generations(include_global=False)
            if g.generation_id >= debut_gen and species_id <= g.max_species_id
        ]

    def get_generations_for_form(self, form_id: int, species_id: int) -> list[GameContext]:
        """Return all Generations (I..IX) where a specific form legally exists."""
        avail_gens = self.get_generations_for_species(species_id)
        if not avail_gens:
            return [self.get_generation_context(9)]

        row = self._conn.execute(
            "SELECT identifier, is_mega, debut_generation_id FROM pokemon_forms WHERE id = ?",
            (form_id,),
        ).fetchone()
        if row is None:
            return avail_gens

        ident = str(row["identifier"])
        is_mega = bool(row["is_mega"])
        debut = int(row["debut_generation_id"])

        # Only keep generations that actually have pokemon_gen_data rows for this form
        gen_rows = self._conn.execute(
            "SELECT generation_id FROM pokemon_gen_data WHERE form_id = ?",
            (form_id,),
        ).fetchall()
        present_gens = {int(r["generation_id"]) for r in gen_rows}

        filtered = [
            g for g in avail_gens
            if g.generation_id >= debut and (not present_gens or g.generation_id in present_gens)
        ]
        if is_mega:
            mega_only = [g for g in filtered if g.has_megas]
            if mega_only:
                filtered = mega_only
        elif "-gmax" in ident or "-eternamax" in ident:
            g8 = [g for g in filtered if g.generation_id == 8]
            if g8:
                filtered = g8

        return filtered or avail_gens

    def get_latest_generation_for_form(self, form_id: int, species_id: int) -> GameContext:
        """Return the latest Generation context where this specific form is valid.

        - Base forms (or Pokémon without extra forms): latest generation where the species exists.
        - Mega / Primal forms: Gen VII (latest mainline generation with Mega Evolution).
        - Gigantamax / Eternamax forms: Gen VIII (generation with Gigantamax).
        - Regional / other forms: latest generation where the form exists.
        """
        avail_gens = self.get_generations_for_species(species_id)
        if not avail_gens:
            return self.get_generation_context(9)

        row = self._conn.execute(
            "SELECT identifier, is_default, is_mega, debut_generation_id FROM pokemon_forms WHERE id = ?",
            (form_id,),
        ).fetchone()
        if row is not None:
            ident = str(row["identifier"])
            is_mega = bool(row["is_mega"])
            debut = int(row["debut_generation_id"])
            if is_mega:
                mega_gens = [g for g in avail_gens if g.has_megas and g.generation_id >= debut]
                if mega_gens:
                    return mega_gens[-1]
            if "-gmax" in ident or "-eternamax" in ident:
                for g in avail_gens:
                    if g.generation_id == 8:
                        return g
            valid_gens = [g for g in avail_gens if g.generation_id >= debut]
            if valid_gens:
                return valid_gens[-1]

        return avail_gens[-1]

    def get_latest_game_with_learnset(self, form_id: int, species_id: int) -> GameContext | None:
        """Return the most recent Generation context where this form actually has learnset data."""
        avail_gens = self.get_generations_for_species(species_id)
        if not avail_gens:
            return None
        rows = self._conn.execute(
            """
            SELECT DISTINCT g.generation_id
            FROM learnsets l
            INNER JOIN games g ON g.version_group_id = l.version_group_id
            WHERE l.form_id = ?
            """,
            (form_id,),
        ).fetchall()
        gens_with_moves = {int(r["generation_id"]) for r in rows}
        for ctx in reversed(avail_gens):
            if ctx.generation_id in gens_with_moves:
                return ctx
        return avail_gens[-1]

    def list_types(self, generation_id: int) -> list[TypeInfo]:
        rows = self._conn.execute(
            "SELECT id FROM types WHERE debut_generation_id <= ? ORDER BY id",
            (generation_id,),
        ).fetchall()
        return [self._types_cache[r["id"]] for r in rows]

    def get_type_chart(self, generation_id: int) -> dict[tuple[int, int], float]:
        rows = self._conn.execute(
            """
            SELECT attacking_type_id, defending_type_id, multiplier
            FROM type_efficacy
            WHERE generation_id = ?
            """,
            (generation_id,),
        ).fetchall()
        return {(r["attacking_type_id"], r["defending_type_id"]): float(r["multiplier"]) for r in rows}

    def get_ability_modifiers(self) -> dict[int, dict[int, float]]:
        if self._ability_mods_cache is None:
            mods: dict[int, dict[int, float]] = {}
            for row in self._conn.execute(
                "SELECT ability_id, attacking_type_id, multiplier FROM ability_modifiers"
            ):
                mods.setdefault(row["ability_id"], {})[row["attacking_type_id"]] = float(row["multiplier"])
            self._ability_mods_cache = mods
        return self._ability_mods_cache

    def get_type_engine(self, game_id: int) -> TypeEngine:
        if game_id not in self._type_engines:
            game = self.get_game(game_id)
            self._type_engines[game_id] = TypeEngine(
                game=game,
                active_types=self.list_types(game.generation_id),
                efficacy_map=self.get_type_chart(game.generation_id),
                ability_modifiers=self.get_ability_modifiers(),
            )
        return self._type_engines[game_id]

    def list_natures(
        self,
        *,
        search: str = "",
        increased_stat: str | None = None,
        decreased_stat: str | None = None,
        neutral_only: bool = False,
    ) -> list[NatureInfo]:
        if self._natures_cache is None:
            lang = get_active_language()
            rows = self._conn.execute(
                """
                SELECT id, identifier, name, name_en, increased_stat, decreased_stat
                FROM natures
                ORDER BY name
                """
            ).fetchall()
            self._natures_cache = [
                NatureInfo(
                    id=r["id"],
                    identifier=r["identifier"],
                    name=localize_nature_name(r["identifier"], r["name"], r["name_en"], lang),
                    name_en=r["name_en"],
                    increased_stat=r["increased_stat"],
                    decreased_stat=r["decreased_stat"],
                )
                for r in rows
            ]
            self._natures_cache.sort(key=lambda n: n.name)

        results = list(self._natures_cache)
        if neutral_only:
            results = [n for n in results if n.is_neutral]
        else:
            if increased_stat:
                results = [n for n in results if n.increased_stat == increased_stat]
            if decreased_stat:
                results = [n for n in results if n.decreased_stat == decreased_stat]

        norm = _normalize_search(search)
        if norm:
            results = [
                n for n in results
                if norm in _normalize_search(f"{n.name} {n.name_en} {n.identifier} {n.summary_es}")
            ]
        return results

    # ------------------------------------------------------------------
    # Pokémon Catalog, Detail, Forms & Evolution
    # ------------------------------------------------------------------

    def _row_to_pokemon_form(self, row: sqlite3.Row, has_abilities: bool) -> PokemonForm:
        t1 = self._types_cache[row["type1_id"]]
        t2 = self._types_cache[row["type2_id"]] if row["type2_id"] is not None else None
        ab1 = self._abilities_cache.get(row["ability1_id"]) if has_abilities and row["ability1_id"] else None
        ab2 = self._abilities_cache.get(row["ability2_id"]) if has_abilities and row["ability2_id"] else None
        abh = self._abilities_cache.get(row["hidden_ability_id"]) if has_abilities and row["hidden_ability_id"] else None
        move_ids_raw = row["move_ids_json"] if "move_ids_json" in row.keys() else "[]"
        try:
            move_ids = [int(x) for x in json.loads(move_ids_raw or "[]")]
        except (ValueError, TypeError):
            move_ids = []
        lang = get_active_language()
        mon_name = row["name_en"] if lang == "en" and row["name_en"] else row["name"]
        genus = row["genus"]
        flavor = row["flavor_text"]
        if self._has_species_i18n:
            if lang == "en":
                genus = row["genus_en"] or genus
                flavor = row["flavor_text_en"] or flavor
            elif lang == "pt_BR":
                genus = row["genus_pt_br"] or genus
                flavor = row["flavor_text_pt_br"] or flavor
        return PokemonForm(
            form_id=row["form_id"],
            species_id=row["species_id"],
            identifier=row["identifier"],
            name=mon_name,
            name_en=row["name_en"],
            genus=genus,
            flavor_text=flavor,
            form_name=localize_form_name(row["form_name"], lang),
            showdown_name=row["showdown_name"],
            is_default=bool(row["is_default"]),
            is_mega=bool(row["is_mega"]),
            is_regional=bool(row["is_regional"]),
            is_legendary=bool(row["is_legendary"]),
            is_mythical=bool(row["is_mythical"]),
            is_paradox=bool(row["is_paradox"]),
            type1=t1,
            type2=t2,
            hp=row["hp"],
            atk=row["atk"],
            defense=row["def"],
            spa=row["spa"],
            spd=row["spd"],
            spe=row["spe"],
            ability1=ab1,
            ability2=ab2,
            hidden_ability=abh,
            sprite_path=row["sprite_path"],
            shiny_path=row["shiny_path"],
            height_dm=row["height_dm"],
            weight_hg=row["weight_hg"],
            gender_rate=row["gender_rate"],
            capture_rate=row["capture_rate"],
            base_happiness=row["base_happiness"],
            growth_rate=localize_growth_rate(row["growth_rate"], lang),
            egg_groups=localize_egg_groups(row["egg_groups"], lang),
            caught=bool(row["caught"]),
            shiny_caught=bool(row["shiny_caught"]),
            nickname=row["nickname"] or "",
            notes=row["notes"] or "",
            caught_level=int(row["caught_level"]) if "caught_level" in row.keys() and row["caught_level"] else 50,
            caught_ability_id=row["caught_ability_id"] if "caught_ability_id" in row.keys() else None,
            caught_nature_id=row["caught_nature_id"] if "caught_nature_id" in row.keys() else None,
            caught_item=(row["caught_item"] or "") if "caught_item" in row.keys() else "",
            caught_move_ids=move_ids,
        )

    def list_pokemon(
        self,
        game_id: int,
        *,
        regional_only: bool = True,
        include_alt_forms: bool = False,
        form_filter: str = "default",
        search: str = "",
        type_id: int | None = None,
        type2_id: int | None = None,
        rarity: str = "all",
        caught_filter: str = "all",
        profile_id: int | None = None,
    ) -> list[PokemonForm]:
        """Return filtered catalog of Pokémon forms available in the selected game."""
        game = self.get_game(game_id)
        use_regional = regional_only and not game.is_global_catalog
        tracker_game_id = LATEST_MAINLINE_GAME_ID if game.is_global_catalog else game_id
        order_clause = (
            "ORDER BY rde.entry_order, pf.is_default DESC, pf.id"
            if use_regional
            else "ORDER BY ps.id, pf.is_default DESC, pf.id"
        )
        tracker_join = (
            "LEFT JOIN profile_tracker ut ON ut.profile_id = :profile_id AND ut.form_id = pf.id"
            if profile_id is not None
            else "LEFT JOIN user_tracker ut ON ut.game_id = :tracker_game_id AND ut.form_id = pf.id"
        )
        sql = f"""
            SELECT
                pf.id AS form_id,
                pf.species_id,
                pf.identifier,
                ps.name,
                ps.name_en,
                ps.genus,
                ps.flavor_text,
                {("ps.genus_en, ps.genus_pt_br, ps.flavor_text_en, ps.flavor_text_pt_br," if self._has_species_i18n else "")}
                pf.form_name,
                pf.showdown_name,
                pf.is_default,
                pf.is_mega,
                pf.is_regional,
                ps.is_legendary,
                ps.is_mythical,
                ps.is_paradox,
                pgd.type1_id,
                pgd.type2_id,
                pgd.hp, pgd.atk, pgd.def, pgd.spa, pgd.spd, pgd.spe,
                pgd.ability1_id, pgd.ability2_id, pgd.hidden_ability_id,
                pgd.sprite_path, pgd.shiny_path,
                pf.height_dm, pf.weight_hg,
                ps.gender_rate, ps.capture_rate, ps.base_happiness,
                ps.growth_rate, ps.egg_groups,
                COALESCE(ut.caught, 0) AS caught,
                COALESCE(ut.shiny_caught, 0) AS shiny_caught,
                COALESCE(ut.nickname, '') AS nickname,
                COALESCE(ut.notes, '') AS notes,
                COALESCE(ut.level, 50) AS caught_level,
                ut.ability_id AS caught_ability_id,
                ut.nature_id AS caught_nature_id,
                COALESCE(ut.item, '') AS caught_item,
                COALESCE(ut.move_ids_json, '[]') AS move_ids_json
            FROM pokemon_forms pf
            INNER JOIN pokemon_species ps ON ps.id = pf.species_id
            INNER JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = :gen_id
            {("INNER JOIN regional_dex_entries rde ON rde.species_id = ps.id AND rde.game_id = :game_id" if use_regional else "")}
            {tracker_join}
            WHERE ps.id <= :max_species
              AND ps.debut_generation_id <= :gen_id
              AND pf.debut_generation_id <= :gen_id
        """
        named_params: dict[str, object] = {
            "game_id": game_id,
            "tracker_game_id": tracker_game_id,
            "profile_id": profile_id,
            "gen_id": game.generation_id,
            "max_species": game.max_species_id,
        }

        effective_form_filter = "all" if (include_alt_forms and form_filter == "default") else form_filter
        cache_key = (game_id, use_regional, effective_form_filter, profile_id)
        base_results = self._catalog_cache.get(cache_key)
        if base_results is None:
            if effective_form_filter == "default":
                sql += " AND pf.is_default = 1"
            elif effective_form_filter == "regional":
                sql += " AND pf.is_regional = 1"
            elif effective_form_filter == "mega":
                sql += " AND pf.is_mega = 1"
                if not game.is_global_catalog and not game.has_megas:
                    sql += " AND 1 = 0"
            elif effective_form_filter == "gmax":
                sql += " AND (pf.identifier LIKE '%-gmax%' OR pf.identifier LIKE '%-eternamax%')"
                if not game.is_global_catalog and game.generation_id != 8:
                    sql += " AND 1 = 0"
            elif effective_form_filter == "special":
                sql += (
                    " AND pf.is_default = 0 AND pf.is_mega = 0 AND pf.is_regional = 0"
                    " AND pf.identifier NOT LIKE '%-gmax%' AND pf.identifier NOT LIKE '%-eternamax%'"
                )
            else:
                if not game.is_global_catalog:
                    if not game.has_megas:
                        sql += " AND pf.is_mega = 0"
                    if game.generation_id != 8:
                        sql += " AND pf.identifier NOT LIKE '%-gmax%' AND pf.identifier NOT LIKE '%-eternamax%'"

            sql += f" {order_clause}"
            rows = self._conn.execute(sql, named_params).fetchall()
            base_results = [self._row_to_pokemon_form(r, game.has_abilities) for r in rows]
            if len(self._catalog_cache) >= 8:
                self._catalog_cache.pop(next(iter(self._catalog_cache)))
            self._catalog_cache[cache_key] = base_results

        results = list(base_results)
        if type_id is not None:
            results = [m for m in results if m.type1.id == type_id or (m.type2 is not None and m.type2.id == type_id)]
        if type2_id is not None:
            results = [m for m in results if m.type1.id == type2_id or (m.type2 is not None and m.type2.id == type2_id)]

        if rarity == "common":
            results = [m for m in results if not (m.is_legendary or m.is_mythical or m.is_paradox)]
        elif rarity == "legendary":
            results = [m for m in results if m.is_legendary]
        elif rarity == "mythical":
            results = [m for m in results if m.is_mythical]
        elif rarity == "paradox":
            results = [m for m in results if m.is_paradox]

        if caught_filter == "caught":
            results = [m for m in results if m.caught]
        elif caught_filter == "missing":
            results = [m for m in results if not m.caught]
        elif caught_filter == "shiny":
            results = [m for m in results if m.shiny_caught]

        norm_query = _normalize_search(search)
        if norm_query:
            filtered: list[PokemonForm] = []
            for mon in results:
                haystack_parts = [
                    str(mon.species_id),
                    mon.dex_number_str,
                    mon.name,
                    mon.name_en,
                    mon.form_name,
                    mon.type1.name,
                    mon.type1.name_en,
                    mon.type2.name if mon.type2 else "",
                    mon.type2.name_en if mon.type2 else "",
                    mon.ability1.name if mon.ability1 else "",
                    mon.ability2.name if mon.ability2 else "",
                    mon.hidden_ability.name if mon.hidden_ability else "",
                    mon.nickname,
                ]
                haystack = _normalize_search(" ".join(haystack_parts))
                if norm_query in haystack:
                    filtered.append(mon)
            results = filtered

        return results

    def get_pokemon_form(
        self,
        form_id: int,
        game_id: int,
        *,
        profile_id: int | None = None,
    ) -> PokemonForm | None:
        game = self.get_game(game_id)
        tracker_game_id = LATEST_MAINLINE_GAME_ID if game.is_global_catalog else game_id
        tracker_join = (
            "LEFT JOIN profile_tracker ut ON ut.profile_id = :profile_id AND ut.form_id = pf.id"
            if profile_id is not None
            else "LEFT JOIN user_tracker ut ON ut.game_id = :tracker_game_id AND ut.form_id = pf.id"
        )
        row = self._conn.execute(
            f"""
            SELECT
                pf.id AS form_id,
                pf.species_id,
                pf.identifier,
                ps.name,
                ps.name_en,
                ps.genus,
                ps.flavor_text,
                {("ps.genus_en, ps.genus_pt_br, ps.flavor_text_en, ps.flavor_text_pt_br," if self._has_species_i18n else "")}
                pf.form_name,
                pf.showdown_name,
                pf.is_default,
                pf.is_mega,
                pf.is_regional,
                ps.is_legendary,
                ps.is_mythical,
                ps.is_paradox,
                pgd.type1_id,
                pgd.type2_id,
                pgd.hp, pgd.atk, pgd.def, pgd.spa, pgd.spd, pgd.spe,
                pgd.ability1_id, pgd.ability2_id, pgd.hidden_ability_id,
                pgd.sprite_path, pgd.shiny_path,
                pf.height_dm, pf.weight_hg,
                ps.gender_rate, ps.capture_rate, ps.base_happiness,
                ps.growth_rate, ps.egg_groups,
                COALESCE(ut.caught, 0) AS caught,
                COALESCE(ut.shiny_caught, 0) AS shiny_caught,
                COALESCE(ut.nickname, '') AS nickname,
                COALESCE(ut.notes, '') AS notes,
                COALESCE(ut.level, 50) AS caught_level,
                ut.ability_id AS caught_ability_id,
                ut.nature_id AS caught_nature_id,
                COALESCE(ut.item, '') AS caught_item,
                COALESCE(ut.move_ids_json, '[]') AS move_ids_json
            FROM pokemon_forms pf
            INNER JOIN pokemon_species ps ON ps.id = pf.species_id
            INNER JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = :gen_id
            {tracker_join}
            WHERE pf.id = :form_id
            """,
            {
                "form_id": form_id,
                "tracker_game_id": tracker_game_id,
                "profile_id": profile_id,
                "gen_id": game.generation_id,
            },
        ).fetchone()
        if not row:
            return None
        return self._row_to_pokemon_form(row, game.has_abilities)

    def get_forms_for_species(
        self,
        species_id: int,
        game_id: int,
        *,
        profile_id: int | None = None,
        include_all_forms: bool = False,
    ) -> list[PokemonForm]:
        game = self.get_game(game_id)
        show_all = include_all_forms or game.is_global_catalog
        effective_gen_id = 9 if show_all else game.generation_id
        tracker_game_id = LATEST_MAINLINE_GAME_ID if game.is_global_catalog else game_id
        tracker_join = (
            "LEFT JOIN profile_tracker ut ON ut.profile_id = :profile_id AND ut.form_id = pf.id"
            if profile_id is not None
            else "LEFT JOIN user_tracker ut ON ut.game_id = :tracker_game_id AND ut.form_id = pf.id"
        )
        sql = f"""
            SELECT
                pf.id AS form_id,
                pf.species_id,
                pf.identifier,
                ps.name,
                ps.name_en,
                ps.genus,
                ps.flavor_text,
                {("ps.genus_en, ps.genus_pt_br, ps.flavor_text_en, ps.flavor_text_pt_br," if self._has_species_i18n else "")}
                pf.form_name,
                pf.showdown_name,
                pf.is_default,
                pf.is_mega,
                pf.is_regional,
                ps.is_legendary,
                ps.is_mythical,
                ps.is_paradox,
                pgd.type1_id,
                pgd.type2_id,
                pgd.hp, pgd.atk, pgd.def, pgd.spa, pgd.spd, pgd.spe,
                pgd.ability1_id, pgd.ability2_id, pgd.hidden_ability_id,
                pgd.sprite_path, pgd.shiny_path,
                pf.height_dm, pf.weight_hg,
                ps.gender_rate, ps.capture_rate, ps.base_happiness,
                ps.growth_rate, ps.egg_groups,
                COALESCE(ut.caught, 0) AS caught,
                COALESCE(ut.shiny_caught, 0) AS shiny_caught,
                COALESCE(ut.nickname, '') AS nickname,
                COALESCE(ut.notes, '') AS notes,
                COALESCE(ut.level, 50) AS caught_level,
                ut.ability_id AS caught_ability_id,
                ut.nature_id AS caught_nature_id,
                COALESCE(ut.item, '') AS caught_item,
                COALESCE(ut.move_ids_json, '[]') AS move_ids_json
            FROM pokemon_forms pf
            INNER JOIN pokemon_species ps ON ps.id = pf.species_id
            INNER JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = :gen_id
            {tracker_join}
            WHERE pf.species_id = :species_id
              AND pf.debut_generation_id <= :gen_id
        """
        if not show_all:
            if not game.has_megas:
                sql += " AND pf.is_mega = 0"
            if game.generation_id != 8:
                sql += " AND pf.identifier NOT LIKE '%-gmax%' AND pf.identifier NOT LIKE '%-eternamax%'"
        sql += " ORDER BY pf.is_default DESC, pf.is_regional DESC, pf.is_mega DESC, pf.id"
        rows = self._conn.execute(
            sql,
            {
                "species_id": species_id,
                "tracker_game_id": tracker_game_id,
                "profile_id": profile_id,
                "gen_id": effective_gen_id,
            },
        ).fetchall()
        return [self._row_to_pokemon_form(r, True if show_all else game.has_abilities) for r in rows]

    # Region-exclusive evolved species -> required regional form on their pre-evolution
    _REGIONAL_ONLY_EVOLUTIONS: dict[int, str] = {
        862: "galar",          # Obstagoon <- Linoone (Galar)
        863: "galar",          # Perrserker <- Meowth (Galar)
        864: "galar",          # Cursola <- Corsola (Galar)
        865: "galar",          # Sirfetch'd <- Farfetch'd (Galar)
        866: "galar",          # Mr. Rime <- Mr. Mime (Galar)
        867: "galar",          # Runerigus <- Yamask (Galar)
        902: "white-striped",  # Basculegion <- Basculin (Raya Blanca)
        903: "hisui",          # Sneasler <- Sneasel (Hisui)
        904: "hisui",          # Overqwil <- Qwilfish (Hisui)
        980: "paldea",         # Clodsire <- Wooper (Paldea)
    }

    # Base evolutions that do NOT apply when viewing the regional pre-evolution
    _BASE_EVOS_HIDDEN_FOR_REGION: dict[str, set[int]] = {
        "galar": {53, 563},    # Persian (Kanto), Cofagrigus
        "hisui": {461},        # Weavile
        "paldea": {195},       # Quagsire
    }

    _REGIONAL_EVO_DETAIL_OVERRIDES: dict[tuple[str, int], str] = {
        ("alola", 26): "Piedra Trueno (Alola)",
        ("alola", 28): "Piedra Hielo",
        ("alola", 38): "Piedra Hielo",
        ("alola", 53): "Amistad",
        ("alola", 103): "Piedra Hoja (Alola)",
        ("alola", 105): "Nv. 28 · Noche (Alola)",
        ("galar", 80): "Brazal Galanuez",
        ("galar", 110): "Nv. 35 (Galar)",
        ("galar", 199): "Corona Galanuez",
        ("galar", 555): "Piedra Hielo",
        ("hisui", 59): "Piedra Fuego",
        ("hisui", 101): "Piedra Hoja",
        ("hisui", 157): "Nv. 36 (Hisui)",
        ("hisui", 503): "Nv. 36 (Hisui)",
        ("hisui", 549): "Piedra Solar (Hisui)",
        ("hisui", 628): "Nv. 54 (Hisui)",
        ("hisui", 705): "Nv. 40 (Hisui)",
        ("hisui", 713): "Nv. 37 (Hisui)",
        ("hisui", 724): "Nv. 36 (Hisui)",
    }

    _BASE_EVO_DETAIL_OVERRIDES: dict[int, str] = {
        28: "Nv. 22",
        38: "Piedra Fuego",
        53: "Nv. 28",
        80: "Nv. 37",
        199: "Intercambio · Roca del Rey",
        555: "Nv. 35",
    }

    def get_evolution_chain(
        self,
        species_id: int,
        game_id: int,
        *,
        form_id: int | None = None,
    ) -> list[EvolutionStage]:
        game = self.get_game(game_id)
        chain_row = self._conn.execute(
            "SELECT evolution_chain_id FROM pokemon_species WHERE id = ?",
            (species_id,),
        ).fetchone()
        if not chain_row or chain_row["evolution_chain_id"] is None:
            return []

        # Inspect active form (if any) to adapt the chain for Regional, Mega, Primal, or G-Max forms
        active_region: str | None = None
        active_special_form: sqlite3.Row | None = None
        if form_id is not None:
            frow = self._conn.execute(
                """
                SELECT pf.id, pf.species_id, pf.identifier, pf.form_name, pf.is_default,
                       pf.is_mega, pf.is_regional, pf.regional_region,
                       COALESCE(pgd.sprite_path, '') AS sprite_path,
                       COALESCE(pgd.shiny_path, '') AS shiny_path
                FROM pokemon_forms pf
                LEFT JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = ?
                WHERE pf.id = ?
                """,
                (9 if game.is_global_catalog else game.generation_id, form_id),
            ).fetchone()
            if frow is not None:
                if frow["is_regional"] and frow["regional_region"]:
                    active_region = str(frow["regional_region"])
                elif "white-striped" in str(frow["identifier"]):
                    active_region = "white-striped"
                elif frow["is_mega"] or "-gmax" in str(frow["identifier"]) or "-eternamax" in str(frow["identifier"]):
                    active_special_form = frow

        # If user directly opened a region-exclusive evolved species (e.g. Perrserker, Clodsire, Sneasler),
        # automatically show its matching regional pre-evolution!
        if active_region is None and species_id in self._REGIONAL_ONLY_EVOLUTIONS:
            active_region = self._REGIONAL_ONLY_EVOLUTIONS[species_id]

        gen_for_sprites = 9 if (active_region is not None or active_special_form is not None or game.is_global_catalog) else game.generation_id

        rows = self._conn.execute(
            """
            SELECT
                ps.id AS species_id,
                pf.id AS default_form_id,
                ps.name,
                ps.evolves_from_species_id,
                ps.evolution_detail,
                ps.debut_generation_id,
                COALESCE(pgd.sprite_path, '') AS sprite_path,
                COALESCE(pgd.shiny_path, '') AS shiny_path
            FROM pokemon_species ps
            INNER JOIN pokemon_forms pf ON pf.species_id = ps.id AND pf.is_default = 1
            LEFT JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = ?
            WHERE ps.evolution_chain_id = ?
              AND ps.debut_generation_id <= ?
              AND ps.id <= ?
            ORDER BY ps.evolves_from_species_id IS NOT NULL, ps.evolves_from_species_id, ps.id
            """,
            (gen_for_sprites, chain_row["evolution_chain_id"], game.generation_id, game.max_species_id),
        ).fetchall()

        # Preload regional forms for every species in this chain when viewing a regional branch
        regional_by_species: dict[int, sqlite3.Row] = {}
        if active_region is not None:
            sp_ids = [int(r["species_id"]) for r in rows]
            if sp_ids:
                ph = ", ".join("?" for _ in sp_ids)
                if active_region == "white-striped":
                    reg_rows = self._conn.execute(
                        f"""
                        SELECT pf.id AS form_id, pf.species_id, pf.form_name,
                               COALESCE(pgd.sprite_path, '') AS sprite_path,
                               COALESCE(pgd.shiny_path, '') AS shiny_path
                        FROM pokemon_forms pf
                        LEFT JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = 9
                        WHERE pf.species_id IN ({ph}) AND pf.identifier LIKE '%white-striped%'
                        """,
                        sp_ids,
                    ).fetchall()
                else:
                    reg_rows = self._conn.execute(
                        f"""
                        SELECT pf.id AS form_id, pf.species_id, pf.form_name,
                               COALESCE(pgd.sprite_path, '') AS sprite_path,
                               COALESCE(pgd.shiny_path, '') AS shiny_path
                        FROM pokemon_forms pf
                        LEFT JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = 9
                        WHERE pf.species_id IN ({ph}) AND pf.regional_region = ?
                        ORDER BY pf.id
                        """,
                        [*sp_ids, active_region],
                    ).fetchall()
                for rr in reg_rows:
                    regional_by_species.setdefault(int(rr["species_id"]), rr)

        # Filter rows to match the active form's branch cleanly
        filtered_rows: list[sqlite3.Row] = []
        hidden_base_set = self._BASE_EVOS_HIDDEN_FOR_REGION.get(active_region or "", set())
        for r in rows:
            sid = int(r["species_id"])
            req_reg = self._REGIONAL_ONLY_EVOLUTIONS.get(sid)
            if req_reg is not None and active_region != req_reg:
                continue
            if active_region is not None and sid in hidden_base_set:
                continue
            filtered_rows.append(r)

        # Topological sort from root species so evolution strip displays in exact stage order
        by_parent: dict[int | None, list[sqlite3.Row]] = {}
        present_ids = {int(r["species_id"]) for r in filtered_rows}
        for r in filtered_rows:
            parent = r["evolves_from_species_id"]
            if parent not in present_ids:
                parent = None
            by_parent.setdefault(parent, []).append(r)

        region_short = {
            "alola": "Alola",
            "galar": "Galar",
            "hisui": "Hisui",
            "paldea": "Paldea",
            "white-striped": "Raya Blanca",
        }

        ordered: list[EvolutionStage] = []
        queue = list(by_parent.get(None, []))
        visited: set[int] = set()
        while queue:
            cur = queue.pop(0)
            sid = int(cur["species_id"])
            if sid in visited:
                continue
            visited.add(sid)

            reg_match = regional_by_species.get(sid)
            if reg_match is not None and active_region is not None:
                stage_form_id = int(reg_match["form_id"])
                stage_name = f"{cur['name']} ({region_short.get(active_region, active_region.title())})"
                stage_sprite = reg_match["sprite_path"] or cur["sprite_path"]
                stage_shiny = reg_match["shiny_path"] or cur["shiny_path"]
                stage_detail = self._REGIONAL_EVO_DETAIL_OVERRIDES.get((active_region, sid), cur["evolution_detail"])
            else:
                stage_form_id = int(cur["default_form_id"])
                stage_name = str(cur["name"])
                stage_sprite = cur["sprite_path"]
                stage_shiny = cur["shiny_path"]
                stage_detail = (
                    self._BASE_EVO_DETAIL_OVERRIDES.get(sid, cur["evolution_detail"])
                    if active_region is None
                    else cur["evolution_detail"]
                )

            ordered.append(
                EvolutionStage(
                    species_id=sid,
                    default_form_id=stage_form_id,
                    name=stage_name,
                    evolves_from_species_id=cur["evolves_from_species_id"],
                    evolution_detail=self._localize_evo_detail(stage_detail, get_active_language()),
                    sprite_path=stage_sprite,
                    shiny_path=stage_shiny,
                    is_available_in_gen=cur["debut_generation_id"] <= game.generation_id,
                )
            )
            queue.extend(by_parent.get(sid, []))

        # Append active Mega / Primal / Gigantamax transformation right after its base species
        if active_special_form is not None:
            ident = str(active_special_form["identifier"])
            if "-primal" in ident:
                cond = "Regresión Primigenia"
            elif "-gmax" in ident or "-eternamax" in ident:
                cond = "Factor Gigamax"
            else:
                cond = "Megaevolución"
            lang_now = get_active_language()
            ordered.append(
                EvolutionStage(
                    species_id=int(active_special_form["species_id"]),
                    default_form_id=int(active_special_form["id"]),
                    name=localize_form_name(str(active_special_form["form_name"]), lang_now),
                    evolves_from_species_id=int(active_special_form["species_id"]),
                    evolution_detail=self._localize_evo_detail(cond, lang_now),
                    sprite_path=str(active_special_form["sprite_path"] or ""),
                    shiny_path=str(active_special_form["shiny_path"] or ""),
                    is_available_in_gen=True,
                )
            )

        return ordered

    # ------------------------------------------------------------------
    # Learnsets & Encounters
    # ------------------------------------------------------------------

    def _localized_move_fields(self, row: sqlite3.Row, lang: str) -> tuple[str, str, str]:
        name_es = row["name"]
        name_en = row["name_en"] or name_es
        desc_es = row["description"] or ""
        eff_es = row["effect_es"] if self._has_move_effect_cols else ""
        eff_en = row["effect_en"] if self._has_move_effect_cols else ""
        eff_pt = row["effect_pt_br"] if self._has_move_effect_cols else ""
        if not self._has_move_i18n:
            if lang == "en":
                return name_en, desc_es, eff_en
            if lang == "pt_BR":
                return name_es, desc_es, (eff_pt or eff_es)
            return name_es, desc_es, eff_es
        name_pt = row["name_pt_br"] or name_en or name_es
        desc_en = row["description_en"] or desc_es
        desc_pt = row["description_pt_br"] or desc_en or desc_es
        if lang == "en":
            return name_en, desc_en, eff_en
        if lang == "pt_BR":
            return name_pt, desc_pt, eff_pt
        return name_es, desc_es, eff_es

    def _localized_item_fields(self, row: sqlite3.Row, lang: str) -> tuple[str, str, str]:
        name_es = row["name"]
        name_en = row["name_en"] or name_es
        name_pt = row["name_pt_br"] or name_en or name_es
        eff_es = row["effect_es"] or ""
        eff_en = row["effect_en"] or eff_es
        eff_pt = row["effect_pt_br"] or eff_en or eff_es
        desc_es = row["description"] or ""
        desc_en = row["description_en"] or desc_es
        desc_pt = row["description_pt_br"] or desc_en or desc_es
        if lang == "en":
            return name_en, eff_en, desc_en
        if lang == "pt_BR":
            return name_pt, eff_pt, desc_pt
        return name_es, eff_es, desc_es

    def get_learnset(
        self,
        form_id: int,
        game_id: int,
        method: str | None = None,
        *,
        fallback_to_base_form: bool = True,
        fallback_to_latest_gen: bool = False,
    ) -> list[LearnsetEntry]:
        game = self.get_game(game_id)
        rows = self._query_learnset_rows(form_id, game_id, game, method)
        if not rows and fallback_to_base_form:
            # Gigantamax / Mega / battle forms inherit their species' base learnset when not explicitly duplicated
            base_row = self._conn.execute(
                """
                SELECT pf2.id AS base_form_id
                FROM pokemon_forms pf1
                INNER JOIN pokemon_forms pf2 ON pf2.species_id = pf1.species_id AND pf2.is_default = 1
                WHERE pf1.id = ? AND pf1.is_default = 0
                """,
                (form_id,),
            ).fetchone()
            if base_row is not None:
                rows = self._query_learnset_rows(int(base_row["base_form_id"]), game_id, game, method)
        if not rows and fallback_to_latest_gen:
            sp_row = self._conn.execute("SELECT species_id FROM pokemon_forms WHERE id = ?", (form_id,)).fetchone()
            if sp_row is not None:
                latest_ctx = self.get_latest_game_with_learnset(form_id, int(sp_row["species_id"]))
                if latest_ctx is not None and latest_ctx.id != game_id:
                    rows = self._query_learnset_rows(form_id, latest_ctx.id, latest_ctx, method)
        lang = get_active_language()
        entries: list[LearnsetEntry] = []
        for r in rows:
            mv_name, mv_desc, mv_effect = self._localized_move_fields(r, lang)
            eff_chance = r["effect_chance"] if self._has_move_effect_chance else None
            entries.append(
                LearnsetEntry(
                    move=MoveInfo(
                        id=r["id"],
                        identifier=r["identifier"],
                        name=mv_name,
                        name_en=r["name_en"],
                        description=mv_desc,
                        type_info=self._types_cache[r["type_id"]],
                        category=r["category"],
                        power=r["power"],
                        accuracy=r["accuracy"],
                        pp=r["pp"],
                        priority=r["priority"],
                        effect_chance=eff_chance,
                        effect_text=mv_effect,
                    ),
                    method=r["method"],
                    level=r["level"],
                )
            )
        return entries

    def _query_learnset_rows(
        self,
        form_id: int,
        game_id: int,
        game: GameContext,
        method: str | None,
    ) -> list[sqlite3.Row]:
        is_gen_mode = game_id in GENERATION_CANONICAL_GAME_IDS.values()
        i18n_cols = ", m.name_pt_br, m.description_en, m.description_pt_br" if self._has_move_i18n else ""
        eff_cols = ", m.effect_es, m.effect_en, m.effect_pt_br" if self._has_move_effect_cols else ""
        chance_col = ", mgd.effect_chance" if self._has_move_effect_chance else ""
        if is_gen_mode:
            vg_rows = self._conn.execute(
                "SELECT version_group_id FROM games WHERE generation_id = ?",
                (game.generation_id,),
            ).fetchall()
            vg_ids = [int(r["version_group_id"]) for r in vg_rows] or [game.version_group_id]
            vg_placeholders = ", ".join(str(v) for v in vg_ids)
            sql = f"""
                SELECT
                    m.id, m.identifier, m.name, m.name_en, m.description{i18n_cols}{eff_cols},
                    mgd.type_id, mgd.category, mgd.power, mgd.accuracy, mgd.pp, mgd.priority{chance_col},
                    l.method, MIN(l.level) AS level
                FROM learnsets l
                INNER JOIN moves m ON m.id = l.move_id
                INNER JOIN move_gen_data mgd ON mgd.move_id = m.id AND mgd.generation_id = :gen_id
                WHERE l.form_id = :form_id
                  AND l.version_group_id IN ({vg_placeholders})
            """
            params: dict[str, object] = {"form_id": form_id, "gen_id": game.generation_id}
            if method:
                sql += " AND l.method = :method"
                params["method"] = method
            sql += """
                GROUP BY m.id, l.method
                ORDER BY
                    CASE l.method
                        WHEN 'level-up' THEN 0
                        WHEN 'machine' THEN 1
                        WHEN 'tutor' THEN 2
                        WHEN 'egg' THEN 3
                        ELSE 4
                    END,
                    MIN(l.level),
                    m.name
            """
        else:
            sql = f"""
                SELECT
                    m.id, m.identifier, m.name, m.name_en, m.description{i18n_cols}{eff_cols},
                    mgd.type_id, mgd.category, mgd.power, mgd.accuracy, mgd.pp, mgd.priority{chance_col},
                    l.method, l.level
                FROM learnsets l
                INNER JOIN moves m ON m.id = l.move_id
                INNER JOIN move_gen_data mgd ON mgd.move_id = m.id AND mgd.generation_id = :gen_id
                WHERE l.form_id = :form_id
                  AND l.version_group_id = :vg_id
            """
            params = {
                "form_id": form_id,
                "vg_id": game.version_group_id,
                "gen_id": game.generation_id,
            }
            if method:
                sql += " AND l.method = :method"
                params["method"] = method
            sql += """
                ORDER BY
                    CASE l.method
                        WHEN 'level-up' THEN 0
                        WHEN 'machine' THEN 1
                        WHEN 'tutor' THEN 2
                        WHEN 'egg' THEN 3
                        ELSE 4
                    END,
                    l.level,
                    m.name
            """
        return self._conn.execute(sql, params).fetchall()

    def get_encounters(self, form_id: int, game_id: int) -> list[EncounterEntry]:
        game = self.get_game(game_id)
        if game_id in GENERATION_CANONICAL_GAME_IDS.values():
            rows = self._conn.execute(
                """
                SELECT e.location_name, e.method, MIN(e.min_level) AS min_level,
                       MAX(e.max_level) AS max_level, MAX(e.chance) AS chance
                FROM encounters e
                INNER JOIN games g ON g.id = e.game_id
                WHERE e.form_id = ? AND g.generation_id = ?
                GROUP BY e.location_name, e.method
                ORDER BY MAX(e.chance) DESC, e.location_name
                """,
                (form_id, game.generation_id),
            ).fetchall()
        else:
            rows = self._conn.execute(
                """
                SELECT location_name, method, min_level, max_level, chance
                FROM encounters
                WHERE form_id = ? AND game_id = ?
                ORDER BY chance DESC, location_name
                """,
                (form_id, game_id),
            ).fetchall()
        lang = get_active_language()
        return [
            EncounterEntry(
                location_name=r["location_name"],
                method=self._localize_encounter_method(r["method"], lang),
                min_level=r["min_level"],
                max_level=r["max_level"],
                chance=r["chance"],
            )
            for r in rows
        ]

    # ------------------------------------------------------------------
    # Secondary Encyclopedias (Move Dex, Item Dex & Ability Dex)
    # ------------------------------------------------------------------

    def list_moves(
        self,
        generation_id: int,
        *,
        search: str = "",
        type_id: int | None = None,
        category: str = "all",
    ) -> list[MoveInfo]:
        i18n_cols = ", m.name_pt_br, m.description_en, m.description_pt_br" if self._has_move_i18n else ""
        eff_cols = ", m.effect_es, m.effect_en, m.effect_pt_br" if self._has_move_effect_cols else ""
        chance_col = ", mgd.effect_chance" if self._has_move_effect_chance else ""
        sql = f"""
            SELECT
                m.id, m.identifier, m.name, m.name_en, m.description{i18n_cols}{eff_cols},
                mgd.type_id, mgd.category, mgd.power, mgd.accuracy, mgd.pp, mgd.priority{chance_col}
            FROM moves m
            INNER JOIN move_gen_data mgd ON mgd.move_id = m.id AND mgd.generation_id = :gen_id
            WHERE m.debut_generation_id <= :gen_id
        """
        params: dict[str, object] = {"gen_id": generation_id}
        if type_id is not None:
            sql += " AND mgd.type_id = :type_id"
            params["type_id"] = type_id
        if category in ("physical", "special", "status"):
            sql += " AND mgd.category = :category"
            params["category"] = category
        sql += " ORDER BY m.name"

        rows = self._conn.execute(sql, params).fetchall()
        lang = get_active_language()
        moves: list[MoveInfo] = []
        for r in rows:
            mv_name, mv_desc, mv_effect = self._localized_move_fields(r, lang)
            eff_chance = r["effect_chance"] if self._has_move_effect_chance else None
            moves.append(
                MoveInfo(
                    id=r["id"],
                    identifier=r["identifier"],
                    name=mv_name,
                    name_en=r["name_en"],
                    description=mv_desc,
                    type_info=self._types_cache[r["type_id"]],
                    category=r["category"],
                    power=r["power"],
                    accuracy=r["accuracy"],
                    pp=r["pp"],
                    priority=r["priority"],
                    effect_chance=eff_chance,
                    effect_text=mv_effect,
                )
            )
        if lang != "es":
            moves.sort(key=lambda m: m.name)
        norm = _normalize_search(search)
        if norm:
            moves = [
                mv for mv in moves
                if norm in _normalize_search(
                    f"{mv.name} {mv.name_en} {mv.effect_text} {mv.description} {mv.type_info.name}"
                )
            ]
        return moves

    def list_items(
        self,
        generation_id: int = 9,
        *,
        search: str = "",
        category_key: str = "all",
    ) -> list[ItemInfo]:
        if not self._has_items_table:
            return []
        sql = """
            SELECT
                id, identifier, category_key,
                name, name_en, name_pt_br,
                effect_es, effect_en, effect_pt_br,
                description, description_en, description_pt_br,
                fling_power, cost, debut_generation_id
            FROM items
            WHERE debut_generation_id <= :gen_id
        """
        params: dict[str, object] = {"gen_id": generation_id}
        if category_key and category_key != "all":
            sql += " AND category_key = :category_key"
            params["category_key"] = category_key
        sql += " ORDER BY name"

        rows = self._conn.execute(sql, params).fetchall()
        lang = get_active_language()
        items: list[ItemInfo] = []
        for r in rows:
            it_name, it_effect, it_desc = self._localized_item_fields(r, lang)
            items.append(
                ItemInfo(
                    id=r["id"],
                    identifier=r["identifier"],
                    name=it_name,
                    name_en=r["name_en"],
                    category_key=r["category_key"],
                    effect_text=it_effect,
                    description=it_desc,
                    fling_power=r["fling_power"],
                    cost=r["cost"],
                    debut_generation_id=r["debut_generation_id"],
                )
            )
        items.sort(key=lambda it: _normalize_search(it.name))
        norm = _normalize_search(search)
        if norm:
            items = [
                it for it in items
                if norm in _normalize_search(
                    f"{it.name} {it.name_en} {it.identifier} {it.effect_text} {it.description}"
                )
            ]
        return items

    def list_abilities(self, generation_id: int, *, search: str = "") -> list[AbilityInfo]:
        ab_cols = ["id", "identifier", "name", "name_en", "description"]
        if self._has_ability_desc_en:
            ab_cols.append("description_en")
        if self._has_ability_pt_br:
            ab_cols.extend(["name_pt_br", "description_pt_br"])
        if self._has_ability_effect_cols:
            ab_cols.extend(["effect_es", "effect_en", "effect_pt_br"])
        rows = self._conn.execute(
            f"""
            SELECT {', '.join(ab_cols)}
            FROM abilities
            WHERE debut_generation_id <= ?
            ORDER BY name
            """,
            (generation_id,),
        ).fetchall()
        lang = get_active_language()
        abilities: list[AbilityInfo] = []
        for r in rows:
            ab_name, ab_desc, ab_effect = self._localized_ability_fields(r, lang)
            abilities.append(
                AbilityInfo(
                    id=r["id"],
                    identifier=r["identifier"],
                    name=ab_name,
                    name_en=r["name_en"],
                    description=ab_desc,
                    effect_text=ab_effect,
                )
            )
        if lang != "es":
            abilities.sort(key=lambda a: a.name)
        norm = _normalize_search(search)
        if norm:
            abilities = [
                ab for ab in abilities
                if norm in _normalize_search(f"{ab.name} {ab.name_en} {ab.effect_text} {ab.description}")
            ]
        return abilities

    def get_pokemon_learning_move(self, move_id: int, game_id: int) -> list[PokemonForm]:
        game = self.get_game(game_id)
        rows = self._conn.execute(
            """
            SELECT DISTINCT pf.id AS form_id
            FROM learnsets l
            INNER JOIN pokemon_forms pf ON pf.id = l.form_id
            INNER JOIN pokemon_species ps ON ps.id = pf.species_id
            WHERE l.move_id = ?
              AND l.version_group_id = ?
              AND ps.id <= ?
              AND pf.debut_generation_id <= ?
            ORDER BY ps.id, pf.is_default DESC
            LIMIT 120
            """,
            (move_id, game.version_group_id, game.max_species_id, game.generation_id),
        ).fetchall()
        results: list[PokemonForm] = []
        for r in rows:
            mon = self.get_pokemon_form(r["form_id"], game_id)
            if mon:
                results.append(mon)
        return results

    def get_pokemon_with_ability(self, ability_id: int, game_id: int) -> list[PokemonForm]:
        game = self.get_game(game_id)
        if not game.has_abilities:
            return []
        rows = self._conn.execute(
            """
            SELECT DISTINCT pf.id AS form_id
            FROM pokemon_gen_data pgd
            INNER JOIN pokemon_forms pf ON pf.id = pgd.form_id
            INNER JOIN pokemon_species ps ON ps.id = pf.species_id
            WHERE pgd.generation_id = ?
              AND (pgd.ability1_id = ? OR pgd.ability2_id = ? OR pgd.hidden_ability_id = ?)
              AND ps.id <= ?
            ORDER BY ps.id, pf.is_default DESC
            LIMIT 120
            """,
            (game.generation_id, ability_id, ability_id, ability_id, game.max_species_id),
        ).fetchall()
        results: list[PokemonForm] = []
        for r in rows:
            mon = self.get_pokemon_form(r["form_id"], game_id)
            if mon:
                results.append(mon)
        return results

    # ------------------------------------------------------------------
    # Speed Tier Benchmarks
    # ------------------------------------------------------------------

    def get_top_speed_threats(self, game_id: int, limit: int = 8) -> list[PokemonForm]:
        """Return fastest non-mythical fully evolved / notable threats in this game for Speed Tiers."""
        game = self.get_game(game_id)
        rows = self._conn.execute(
            """
            SELECT pf.id AS form_id
            FROM pokemon_forms pf
            INNER JOIN pokemon_species ps ON ps.id = pf.species_id
            INNER JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = ?
            WHERE pf.is_default = 1
              AND ps.id <= ?
              AND ps.debut_generation_id <= ?
              AND (pgd.hp + pgd.atk + pgd.def + pgd.spa + pgd.spd + pgd.spe) >= 480
            ORDER BY pgd.spe DESC, (pgd.hp + pgd.atk + pgd.def + pgd.spa + pgd.spd + pgd.spe) DESC
            LIMIT ?
            """,
            (game.generation_id, game.max_species_id, game.generation_id, limit),
        ).fetchall()
        return [
            mon for r in rows
            if (mon := self.get_pokemon_form(r["form_id"], game_id)) is not None
        ]

    # ------------------------------------------------------------------
    # Showdown Lookup Helpers
    # ------------------------------------------------------------------

    def find_pokemon_by_showdown_name(self, raw_name: str, game_id: int) -> PokemonForm | None:
        game = self.get_game(game_id)
        target = _normalize_search(raw_name)
        rows = self._conn.execute(
            """
            SELECT pf.id AS form_id, pf.showdown_name, pf.identifier, ps.name, ps.name_en
            FROM pokemon_forms pf
            INNER JOIN pokemon_species ps ON ps.id = pf.species_id
            INNER JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = ?
            WHERE ps.id <= ? AND pf.debut_generation_id <= ?
            """,
            (game.generation_id, game.max_species_id, game.generation_id),
        ).fetchall()
        for r in rows:
            candidates = (r["showdown_name"], r["name_en"], r["name"], r["identifier"])
            if any(_normalize_search(c) == target for c in candidates):
                return self.get_pokemon_form(r["form_id"], game_id)
        return None

    def find_move_by_name(self, raw_name: str, generation_id: int) -> MoveInfo | None:
        target = _normalize_search(raw_name)
        for mv in self.list_moves(generation_id):
            if target in (
                _normalize_search(mv.name_en),
                _normalize_search(mv.name),
                _normalize_search(mv.identifier),
            ):
                return mv
        return None

    def find_ability_by_name(self, raw_name: str, generation_id: int) -> AbilityInfo | None:
        target = _normalize_search(raw_name)
        for ab in self.list_abilities(generation_id):
            if target in (
                _normalize_search(ab.name_en),
                _normalize_search(ab.name),
                _normalize_search(ab.identifier),
            ):
                return ab
        return None

    def find_nature_by_name(self, raw_name: str) -> NatureInfo | None:
        target = _normalize_search(raw_name)
        for nat in self.list_natures():
            if target in (_normalize_search(nat.name_en), _normalize_search(nat.name), _normalize_search(nat.identifier)):
                return nat
        return None

    # ------------------------------------------------------------------
    # User Persistence: Living Dex Tracker & Saved Teams
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Custom Playthrough / ROM Hack Tracker Profiles
    # ------------------------------------------------------------------

    def list_tracker_profiles(self) -> list[TrackerProfile]:
        rows = self._conn.execute(
            """
            SELECT profile_id, name, base_game_id, notes, updated_at
            FROM tracker_profiles
            ORDER BY profile_id ASC
            """
        ).fetchall()
        return [
            TrackerProfile(
                profile_id=r["profile_id"],
                name=r["name"],
                base_game_id=r["base_game_id"],
                notes=r["notes"],
                updated_at=r["updated_at"],
            )
            for r in rows
        ]

    def get_tracker_profile(self, profile_id: int) -> TrackerProfile:
        row = self._conn.execute(
            "SELECT profile_id, name, base_game_id, notes, updated_at FROM tracker_profiles WHERE profile_id = ?",
            (profile_id,),
        ).fetchone()
        if row is None:
            profiles = self.list_tracker_profiles()
            if profiles:
                return profiles[0]
            return self.create_tracker_profile("Mi Partida Principal", ALL_GAMES_ID)
        return TrackerProfile(
            profile_id=row["profile_id"],
            name=row["name"],
            base_game_id=row["base_game_id"],
            notes=row["notes"],
            updated_at=row["updated_at"],
        )

    def create_tracker_profile(
        self,
        name: str,
        base_game_id: int = ALL_GAMES_ID,
        notes: str = "",
    ) -> TrackerProfile:
        clean_name = name.strip() or "Nueva Partida"
        now = datetime.now(timezone.utc).isoformat()
        with self._conn:
            cur = self._conn.execute(
                "INSERT INTO tracker_profiles (name, base_game_id, notes, updated_at) VALUES (?, ?, ?, ?)",
                (clean_name, int(base_game_id), notes.strip(), now),
            )
            pid = int(cur.lastrowid)
        return TrackerProfile(profile_id=pid, name=clean_name, base_game_id=int(base_game_id), notes=notes.strip(), updated_at=now)

    def update_tracker_profile(
        self,
        profile_id: int,
        *,
        name: str | None = None,
        base_game_id: int | None = None,
        notes: str | None = None,
    ) -> TrackerProfile:
        current = self.get_tracker_profile(profile_id)
        new_name = (name.strip() or current.name) if name is not None else current.name
        new_base = int(base_game_id) if base_game_id is not None else current.base_game_id
        new_notes = notes.strip() if notes is not None else current.notes
        now = datetime.now(timezone.utc).isoformat()
        with self._conn:
            self._conn.execute(
                "UPDATE tracker_profiles SET name = ?, base_game_id = ?, notes = ?, updated_at = ? WHERE profile_id = ?",
                (new_name, new_base, new_notes, now, profile_id),
            )
        return TrackerProfile(profile_id=profile_id, name=new_name, base_game_id=new_base, notes=new_notes, updated_at=now)

    def delete_tracker_profile(self, profile_id: int) -> None:
        with self._conn:
            self._conn.execute("DELETE FROM tracker_profiles WHERE profile_id = ?", (profile_id,))
            remaining = self._conn.execute("SELECT COUNT(*) FROM tracker_profiles").fetchone()[0]
            if remaining == 0:
                now = datetime.now(timezone.utc).isoformat()
                self._conn.execute(
                    "INSERT INTO tracker_profiles (name, base_game_id, notes, updated_at) VALUES (?, ?, ?, ?)",
                    ("Mi Partida Principal", ALL_GAMES_ID, "", now),
                )

    def set_tracker_status(
        self,
        game_id: int,
        form_id: int,
        *,
        caught: bool | None = None,
        shiny_caught: bool | None = None,
        nickname: str | None = None,
        notes: str | None = None,
        level: int | None = None,
        ability_id: object = _UNSET,
        nature_id: object = _UNSET,
        item: str | None = None,
        move_ids: list[int] | None = None,
        profile_id: int | None = None,
    ) -> TrackerEntry:
        resolved_game_id = LATEST_MAINLINE_GAME_ID if game_id == ALL_GAMES_ID else game_id
        if profile_id is not None:
            existing = self._conn.execute(
                """
                SELECT caught, shiny_caught, nickname, notes, level, ability_id, nature_id, item, move_ids_json
                FROM profile_tracker
                WHERE profile_id = ? AND form_id = ?
                """,
                (profile_id, form_id),
            ).fetchone()
        else:
            existing = self._conn.execute(
                """
                SELECT caught, shiny_caught, nickname, notes, level, ability_id, nature_id, item, move_ids_json
                FROM user_tracker
                WHERE game_id = ? AND form_id = ?
                """,
                (resolved_game_id, form_id),
            ).fetchone()

        cur_caught = bool(existing["caught"]) if existing else False
        cur_shiny = bool(existing["shiny_caught"]) if existing else False
        cur_nick = existing["nickname"] if existing else ""
        cur_notes = existing["notes"] if existing else ""
        cur_level = int(existing["level"]) if existing and existing["level"] else 50
        cur_ab = existing["ability_id"] if existing else None
        cur_nat = existing["nature_id"] if existing else None
        cur_item = existing["item"] if existing else ""
        try:
            cur_moves = [int(x) for x in json.loads(existing["move_ids_json"] or "[]")] if existing else []
        except (ValueError, TypeError):
            cur_moves = []

        new_caught = cur_caught if caught is None else caught
        new_shiny = cur_shiny if shiny_caught is None else shiny_caught
        if new_shiny:
            new_caught = True
        new_nick = cur_nick if nickname is None else nickname.strip()
        new_notes = cur_notes if notes is None else notes.strip()
        new_level = max(1, min(100, cur_level if level is None else int(level)))
        new_ab = cur_ab if ability_id is _UNSET else ability_id
        new_nat = cur_nat if nature_id is _UNSET else nature_id
        new_item = cur_item if item is None else item.strip()
        new_moves = cur_moves if move_ids is None else [int(m) for m in move_ids[:4] if m is not None]
        now = datetime.now(timezone.utc).isoformat()

        with self._conn:
            if profile_id is not None:
                self._conn.execute(
                    """
                    INSERT INTO profile_tracker (
                        profile_id, form_id, caught, shiny_caught, nickname, notes,
                        level, ability_id, nature_id, item, move_ids_json, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(profile_id, form_id) DO UPDATE SET
                        caught = excluded.caught,
                        shiny_caught = excluded.shiny_caught,
                        nickname = excluded.nickname,
                        notes = excluded.notes,
                        level = excluded.level,
                        ability_id = excluded.ability_id,
                        nature_id = excluded.nature_id,
                        item = excluded.item,
                        move_ids_json = excluded.move_ids_json,
                        updated_at = excluded.updated_at
                    """,
                    (
                        profile_id,
                        form_id,
                        int(new_caught),
                        int(new_shiny),
                        new_nick,
                        new_notes,
                        new_level,
                        new_ab,
                        new_nat,
                        new_item,
                        json.dumps(new_moves),
                        now,
                    ),
                )
            else:
                self._conn.execute(
                    """
                    INSERT INTO user_tracker (
                        game_id, form_id, caught, shiny_caught, nickname, notes,
                        level, ability_id, nature_id, item, move_ids_json, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(game_id, form_id) DO UPDATE SET
                        caught = excluded.caught,
                        shiny_caught = excluded.shiny_caught,
                        nickname = excluded.nickname,
                        notes = excluded.notes,
                        level = excluded.level,
                        ability_id = excluded.ability_id,
                        nature_id = excluded.nature_id,
                        item = excluded.item,
                        move_ids_json = excluded.move_ids_json,
                        updated_at = excluded.updated_at
                    """,
                    (
                        resolved_game_id,
                        form_id,
                        int(new_caught),
                        int(new_shiny),
                        new_nick,
                        new_notes,
                        new_level,
                        new_ab,
                        new_nat,
                        new_item,
                        json.dumps(new_moves),
                        now,
                    ),
                )
        self._catalog_cache.clear()
        return TrackerEntry(
            game_id=resolved_game_id,
            form_id=form_id,
            caught=new_caught,
            shiny_caught=new_shiny,
            nickname=new_nick,
            notes=new_notes,
            level=new_level,
            ability_id=new_ab,
            nature_id=new_nat,
            item=new_item,
            move_ids=new_moves,
            profile_id=profile_id,
        )

    def build_team_member_from_tracker(
        self,
        form_id: int,
        game_id: int,
        slot_index: int = 0,
        *,
        profile_id: int | None = None,
    ) -> TeamMember | None:
        """Hydrate a TeamMember using the user's saved build from Progreso de Captura if configured."""
        game = self.get_game(game_id)
        mon = self.get_pokemon_form(form_id, game_id, profile_id=profile_id)
        if mon is None:
            return None

        ability = mon.ability1 if game.has_abilities else None
        if game.has_abilities and mon.caught_ability_id:
            ability = self._abilities_cache.get(mon.caught_ability_id) or ability

        nature = None
        if mon.caught_nature_id:
            for n in self.list_natures():
                if n.id == mon.caught_nature_id:
                    nature = n
                    break

        moves: list[MoveInfo] = []
        if mon.caught_move_ids:
            all_moves = {m.id: m for m in self.list_moves(game.generation_id)}
            moves = [all_moves[mid] for mid in mon.caught_move_ids if mid in all_moves][:4]

        return TeamMember(
            slot_index=slot_index,
            pokemon=mon,
            active_ability=ability,
            nature=nature,
            moves=moves,
            item=mon.caught_item,
        )

    def get_tracker_summary(
        self,
        game_id: int,
        regional_only: bool = True,
        *,
        profile_id: int | None = None,
    ) -> dict[str, int]:
        game = self.get_game(game_id)
        use_regional = regional_only and not game.is_global_catalog
        tracker_game_id = LATEST_MAINLINE_GAME_ID if game.is_global_catalog else game_id
        tracker_join = (
            "LEFT JOIN profile_tracker ut ON ut.profile_id = :profile_id AND ut.form_id = pf.id"
            if profile_id is not None
            else "LEFT JOIN user_tracker ut ON ut.game_id = :tracker_game_id AND ut.form_id = pf.id"
        )
        reg_join = (
            "INNER JOIN regional_dex_entries rde ON rde.species_id = ps.id AND rde.game_id = :game_id"
            if use_regional
            else ""
        )
        row = self._conn.execute(
            f"""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN COALESCE(ut.caught, 0) = 1 THEN 1 ELSE 0 END) AS caught,
                SUM(CASE WHEN COALESCE(ut.shiny_caught, 0) = 1 THEN 1 ELSE 0 END) AS shiny
            FROM pokemon_forms pf
            INNER JOIN pokemon_species ps ON ps.id = pf.species_id
            INNER JOIN pokemon_gen_data pgd ON pgd.form_id = pf.id AND pgd.generation_id = :gen_id
            {reg_join}
            {tracker_join}
            WHERE ps.id <= :max_species
              AND ps.debut_generation_id <= :gen_id
              AND pf.debut_generation_id <= :gen_id
              AND pf.is_default = 1
            """,
            {
                "game_id": game_id,
                "tracker_game_id": tracker_game_id,
                "profile_id": profile_id,
                "gen_id": game.generation_id,
                "max_species": game.max_species_id,
            },
        ).fetchone()
        total = int(row["total"] or 0) if row else 0
        caught = int(row["caught"] or 0) if row else 0
        shiny = int(row["shiny"] or 0) if row else 0
        return {
            "total": total,
            "caught": caught,
            "missing": total - caught,
            "shiny": shiny,
        }

    def list_teams(self, game_id: int) -> list[SavedTeam]:
        resolved_game_id = LATEST_MAINLINE_GAME_ID if game_id == ALL_GAMES_ID else game_id
        rows = self._conn.execute(
            """
            SELECT team_id, game_id, team_name, slots_json, updated_at
            FROM user_teams
            WHERE game_id = ?
            ORDER BY updated_at DESC, team_id DESC
            """,
            (resolved_game_id,),
        ).fetchall()
        return [
            SavedTeam(
                team_id=r["team_id"],
                game_id=r["game_id"],
                team_name=r["team_name"],
                slots=json.loads(r["slots_json"]),
                updated_at=r["updated_at"],
            )
            for r in rows
        ]

    def save_team(
        self,
        game_id: int,
        team_name: str,
        slots: list[dict],
        team_id: int | None = None,
    ) -> int:
        resolved_game_id = LATEST_MAINLINE_GAME_ID if game_id == ALL_GAMES_ID else game_id
        now = datetime.now(timezone.utc).isoformat()
        payload = json.dumps(slots, ensure_ascii=False)
        with self._conn:
            if team_id is not None:
                self._conn.execute(
                    """
                    UPDATE user_teams
                    SET team_name = ?, slots_json = ?, updated_at = ?
                    WHERE team_id = ? AND game_id = ?
                    """,
                    (team_name.strip() or "Equipo sin nombre", payload, now, team_id, resolved_game_id),
                )
                return team_id
            cur = self._conn.execute(
                """
                INSERT INTO user_teams (game_id, team_name, slots_json, updated_at)
                VALUES (?, ?, ?, ?)
                """,
                (resolved_game_id, team_name.strip() or "Equipo sin nombre", payload, now),
            )
            return int(cur.lastrowid)

    def delete_team(self, team_id: int) -> None:
        with self._conn:
            self._conn.execute("DELETE FROM user_teams WHERE team_id = ?", (team_id,))
