"""Build KuroDex's local historical SQLite database (data/pokedex.db) from PokéAPI CSVs.

Reconstructs exact historical snapshots for Generations I–IX:
- Historical types (pokemon_types_past.csv)
- Historical base stats (pokemon_stats_past.csv, including Gen 1 Special)
- Historical abilities (pokemon_abilities_past.csv, Gen 1-2 none, Gen 3-4 no hidden)
- Historical type chart (type_efficacy_past.csv)
- Historical moves (move_changelog.csv + Gen 1-3 physical/special split by type)
- Per-game learnsets, encounters, regional dexes, evolutions, and Spanish localizations
"""

from __future__ import annotations

import csv
import gzip
import json
import re
import sqlite3
import sys
import time
from collections import defaultdict
from pathlib import Path

from etl.download_csvs import ensure_pokeapi_csvs
from etl.mechanics_catalog import (
    _sanitize_pokeapi_prose,
    localize_item_name_pt_br,
    resolve_ability_effects,
    resolve_item_category,
    synthesize_item_effects,
    synthesize_move_effects,
)

SPANISH_LANG_ID = 7
SPANISH_LATAM_LANG_ID = 14
ENGLISH_LANG_ID = 9

GENERATIONS_DATA = [
    (1, "I", "Generación I", "Kanto"),
    (2, "II", "Generación II", "Johto"),
    (3, "III", "Generación III", "Hoenn"),
    (4, "IV", "Generación IV", "Sinnoh"),
    (5, "V", "Generación V", "Teselia"),
    (6, "VI", "Generación VI", "Kalos"),
    (7, "VII", "Generación VII", "Alola"),
    (8, "VIII", "Generación VIII", "Galar"),
    (9, "IX", "Generación IX", "Paldea"),
]

# (id, vg_id, version_ids, name, short_name, region_title, gen_id, max_species,
#  has_abilities, has_split, has_fairy, has_megas, regional_pokedex_ids)
GAMES_DATA = [
    (1, 1, [1, 2], "Pokémon Rojo y Azul (Gen I)", "Rojo y Azul", "Kanto (Gen I)", 1, 151, 0, 0, 0, 0, [2]),
    (2, 2, [3], "Pokémon Amarillo (Gen I)", "Amarillo", "Kanto (Gen I)", 1, 151, 0, 0, 0, 0, [2]),
    (3, 3, [4, 5], "Pokémon Oro y Plata (Gen II)", "Oro y Plata", "Johto (Gen II)", 2, 251, 0, 0, 0, 0, [3]),
    (4, 4, [6], "Pokémon Cristal (Gen II)", "Cristal", "Johto (Gen II)", 2, 251, 0, 0, 0, 0, [3]),
    (5, 5, [7, 8], "Pokémon Rubí y Zafiro (Gen III)", "Rubí y Zafiro", "Hoenn (Gen III)", 3, 386, 1, 0, 0, 0, [4]),
    (6, 6, [9], "Pokémon Esmeralda (Gen III)", "Esmeralda", "Hoenn (Gen III)", 3, 386, 1, 0, 0, 0, [4]),
    (7, 7, [10, 11], "Pokémon Rojo Fuego y Verde Hoja (Gen III)", "Rojo Fuego / Verde Hoja", "Kanto (Gen III)", 3, 386, 1, 0, 0, 0, [2]),
    (8, 8, [12, 13], "Pokémon Diamante y Perla (Gen IV)", "Diamante y Perla", "Sinnoh (Gen IV)", 4, 493, 1, 1, 0, 0, [5]),
    (9, 9, [14], "Pokémon Platino (Gen IV)", "Platino", "Sinnoh (Gen IV)", 4, 493, 1, 1, 0, 0, [6]),
    (10, 10, [15, 16], "Pokémon HeartGold y SoulSilver (Gen IV)", "HeartGold / SoulSilver", "Johto (Gen IV)", 4, 493, 1, 1, 0, 0, [7]),
    (11, 11, [17, 18], "Pokémon Blanco y Negro (Gen V)", "Blanco y Negro", "Teselia (Gen V)", 5, 649, 1, 1, 0, 0, [8]),
    (12, 14, [21, 22], "Pokémon Negro 2 y Blanco 2 (Gen V)", "Negro 2 y Blanco 2", "Teselia (Gen V)", 5, 649, 1, 1, 0, 0, [9]),
    (13, 15, [23, 24], "Pokémon X e Y (Gen VI)", "X e Y", "Kalos (Gen VI)", 6, 721, 1, 1, 1, 1, [12, 13, 14]),
    (14, 16, [25, 26], "Pokémon Rubí Omega y Zafiro Alfa (Gen VI)", "Rubí Omega / Zafiro Alfa", "Hoenn (Gen VI)", 6, 721, 1, 1, 1, 1, [15]),
    (15, 17, [27, 28], "Pokémon Sol y Luna (Gen VII)", "Sol y Luna", "Alola (Gen VII)", 7, 807, 1, 1, 1, 1, [16]),
    (16, 18, [29, 30], "Pokémon Ultrasol y Ultraluna (Gen VII)", "Ultrasol y Ultraluna", "Alola (Gen VII)", 7, 807, 1, 1, 1, 1, [21]),
    (17, 20, [33, 34, 35, 36], "Pokémon Espada y Escudo (Gen VIII)", "Espada y Escudo", "Galar (Gen VIII)", 8, 898, 1, 1, 1, 0, [27]),
    (18, 23, [37, 38], "Pokémon Diamante Brillante y Perla Reluciente (Gen VIII)", "DB / PR", "Sinnoh (Gen VIII)", 8, 493, 1, 1, 1, 0, [5]),
    (19, 24, [39], "Leyendas Pokémon: Arceus (Gen VIII)", "Leyendas: Arceus", "Hisui (Gen VIII)", 8, 905, 0, 1, 1, 0, [30]),
    (20, 25, [40, 41, 42, 43, 52, 53], "Pokémon Escarlata y Púrpura (Gen IX)", "Escarlata y Púrpura", "Paldea (Gen IX)", 9, 1025, 1, 1, 1, 0, [31]),
]

# Official type badge colors and pre-Gen 4 special flag
TYPE_METADATA: dict[int, tuple[str, int]] = {
    1: ("#9fa19f", 0),   # normal
    2: ("#ff8000", 0),   # fighting
    3: ("#81b9ef", 0),   # flying
    4: ("#9141cb", 0),   # poison
    5: ("#915121", 0),   # ground
    6: ("#afa981", 0),   # rock
    7: ("#91a119", 0),   # bug
    8: ("#704170", 0),   # ghost
    9: ("#60a1b8", 0),   # steel
    10: ("#e62829", 1),  # fire (special pre-gen4)
    11: ("#2980ef", 1),  # water (special pre-gen4)
    12: ("#3fa129", 1),  # grass (special pre-gen4)
    13: ("#fac000", 1),  # electric (special pre-gen4)
    14: ("#ef4179", 1),  # psychic (special pre-gen4)
    15: ("#3dcef3", 1),  # ice (special pre-gen4)
    16: ("#5060e1", 1),  # dragon (special pre-gen4)
    17: ("#624d4e", 1),  # dark (special pre-gen4)
    18: ("#ef70ef", 1),  # fairy
}

# Defensive ability type modifiers: (ability_identifier, attacking_type_identifier, multiplier, note)
DEFENSIVE_ABILITY_MODIFIERS: list[tuple[str, str, float, str]] = [
    ("levitate", "ground", 0.0, "Inmunidad a Tierra"),
    ("earth-eater", "ground", 0.0, "Absorbe Tierra"),
    ("water-absorb", "water", 0.0, "Absorbe Agua"),
    ("storm-drain", "water", 0.0, "Atrae e inmuniza Agua"),
    ("dry-skin", "water", 0.0, "Absorbe Agua"),
    ("dry-skin", "fire", 1.25, "Recibe 25% más daño de Fuego"),
    ("volt-absorb", "electric", 0.0, "Absorbe Eléctrico"),
    ("lightning-rod", "electric", 0.0, "Inmunidad a Eléctrico"),
    ("motor-drive", "electric", 0.0, "Inmunidad a Eléctrico (+Vel)"),
    ("flash-fire", "fire", 0.0, "Inmunidad a Fuego"),
    ("well-baked-body", "fire", 0.0, "Inmunidad a Fuego (+Def)"),
    ("sap-sipper", "grass", 0.0, "Inmunidad a Planta (+Atq)"),
    ("thick-fat", "fire", 0.5, "Reduce daño de Fuego a la mitad"),
    ("thick-fat", "ice", 0.5, "Reduce daño de Hielo a la mitad"),
    ("heatproof", "fire", 0.5, "Reduce daño de Fuego a la mitad"),
    ("water-bubble", "fire", 0.5, "Reduce daño de Fuego a la mitad"),
    ("purifying-salt", "ghost", 0.5, "Reduce daño de Fantasma a la mitad"),
    ("fluffy", "fire", 2.0, "Duplica el daño de Fuego"),
]

PARADOX_SPECIES_IDS = {
    984, 985, 986, 987, 988, 989, 990, 991, 992, 993, 994, 995,
    1005, 1006, 1007, 1008, 1009, 1010,
    1020, 1021, 1022, 1023,
}

STAT_ID_TO_KEY = {
    1: "hp",
    2: "atk",
    3: "def",
    4: "spa",
    5: "spd",
    6: "spe",
    9: "special",
}

DAMAGE_CLASS_MAP = {
    1: "status",
    2: "physical",
    3: "special",
}

MOVE_METHOD_MAP = {
    1: "level-up",
    2: "egg",
    3: "tutor",
    4: "machine",
}

REGIONAL_SUFFIXES = {
    "alola": ("Alola", 7),
    "galar": ("Galar", 8),
    "hisui": ("Hisui", 8),
    "paldea": ("Paldea", 9),
}


def _read_csv(csv_dir: Path, filename: str) -> list[dict[str, str]]:
    path = csv_dir / filename
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _clean_text(text: str) -> str:
    if not text:
        return ""
    cleaned = re.sub(r"[\r\n\f]+", " ", text)
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    return cleaned.strip()


def _pick_localized(
    by_lang: dict[int, str],
    fallback: str = "",
) -> str:
    return (
        by_lang.get(SPANISH_LANG_ID)
        or by_lang.get(SPANISH_LATAM_LANG_ID)
        or by_lang.get(ENGLISH_LANG_ID)
        or fallback
    )


def _load_modern_flavor_text(
    csv_dir: Path,
    filename: str,
    id_col: str,
) -> dict[int, dict[int, str]]:
    """Read a *_flavor_text.csv sorted by version_group_id ASC to retain the latest modern text."""
    rows = _read_csv(csv_dir, filename)
    rows.sort(key=lambda r: int(r["version_group_id"]) if r.get("version_group_id") else 0)
    result: dict[int, dict[int, str]] = defaultdict(dict)
    for row in rows:
        lid = int(row["language_id"])
        if lid in (SPANISH_LANG_ID, SPANISH_LATAM_LANG_ID, ENGLISH_LANG_ID):
            cleaned = _clean_text(row["flavor_text"])
            if cleaned:
                result[int(row[id_col])][lid] = cleaned
    return result


def _humanize_identifier(identifier: str) -> str:
    return " ".join(part.capitalize() for part in identifier.split("-") if part)


def _format_showdown_name(species_en: str, form_identifier: str, is_default: bool) -> str:
    if is_default or not form_identifier:
        return species_en
    suffix = "-".join(part.capitalize() for part in form_identifier.split("-") if part)
    return f"{species_en}-{suffix}"


def _format_spanish_form_name(form_identifier: str, localized_form_name: str, is_default: bool) -> str:
    if is_default or not form_identifier:
        return "Base"
    translations = {
        "alola": "Forma de Alola",
        "galar": "Forma de Galar",
        "hisui": "Forma de Hisui",
        "paldea": "Forma de Paldea",
        "mega": "Mega",
        "mega-x": "Mega X",
        "mega-y": "Mega Y",
        "primal": "Primigenio",
        "origin": "Forma Origen",
        "therian": "Forma Tótem",
        "incarnate": "Forma Avatar",
        "wash": "Rotom Lavado",
        "heat": "Rotom Calor",
        "frost": "Rotom Frío",
        "fan": "Rotom Ventilador",
        "mow": "Rotom Corte",
        "attack": "Forma Ataque",
        "defense": "Forma Defensa",
        "speed": "Forma Velocidad",
        "sunny": "Forma Sol",
        "rainy": "Forma Lluvia",
        "snowy": "Forma Nieve",
        "sandy": "Tronco Arena",
        "trash": "Tronco Basura",
        "black": "Kyurem Negro",
        "white": "Kyurem Blanco",
        "resolute": "Forma Brío",
        "pirouette": "Forma Danza",
        "blade": "Forma Filo",
        "unbound": "Desatado",
        "dusk": "Crepuscular",
        "dawn": "Alba",
        "midnight": "Nocturna",
        "school": "Forma Banco",
        "crowned": "Espada/Escudo",
        "ice": "Hielo",
        "shadow": "Espectral",
        "gmax": "Forma Gigamax",
        "eternamax": "Dinamax Infinito",
        "zen": "Modo Daruma",
        "galar-zen": "Galar (Modo Daruma)",
        "noice": "Cara Deshielo",
        "hangry": "Forma Voraz",
        "busted": "Disfraz Roto",
        "amped-gmax": "Gigamax (Aguda)",
        "low-key-gmax": "Gigamax (Grave)",
        "single-strike-gmax": "Gigamax (Brusco)",
        "rapid-strike-gmax": "Gigamax (Fluido)",
        "paldea-combat-breed": "Paldea (Combatiente)",
        "paldea-blaze-breed": "Paldea (Ardiente)",
        "paldea-aqua-breed": "Paldea (Acuática)",
    }
    if form_identifier in translations:
        return translations[form_identifier]
    if localized_form_name:
        return (
            localized_form_name
            .replace("Gigantamax Form", "Forma Gigamax")
            .replace("Paldean Form", "Forma de Paldea")
            .replace("Hisuian Form", "Forma de Hisui")
            .replace("Galarian Form", "Forma de Galar")
            .replace("Alolan Form", "Forma de Alola")
        )
    return _humanize_identifier(form_identifier)


def _should_include_form(identifier: str, is_default: bool, form_identifier: str) -> bool:
    """Keep all default species plus Regional, Mega/Primal, Gigantamax/Eternamax, and battle forms."""
    if is_default:
        return True
    excluded_tokens = (
        "-totem",
        "-cap",
        "-cosplay",
        "-rock-star",
        "-belle",
        "-pop-star",
        "-phd",
        "-libre",
        "-starter",
        "-gulping",
        "-gorging",
        "-active",
        "-meteor",
        "-dada",
        "-build",
        "-mode",
        "-plumage",
        "-family",
        "-roaming",
        "-stretchy",
        "-droopy",
        "-curly",
    )
    if any(tok in identifier for tok in excluded_tokens):
        return False
    if form_identifier and any(k in form_identifier for k in ("totem", "cosplay", "cap")):
        return False
    return True


def _resolve_past_by_gen(
    past_by_gen: dict[int, list[dict[str, str]]],
    target_gen: int,
) -> list[dict[str, str]] | None:
    """Return the entries for the smallest past_gen >= target_gen, or None if current applies."""
    applicable = [g for g in past_by_gen if g >= target_gen]
    if not applicable:
        return None
    return past_by_gen[min(applicable)]


def build_database(csv_dir: Path, db_path: Path) -> None:
    """Build the complete SQLite database from PokéAPI CSV files."""
    t0 = time.perf_counter()
    csv_dir = ensure_pokeapi_csvs(csv_dir)
    schema_path = Path(__file__).resolve().parent / "schema.sql"

    db_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_db = db_path.with_suffix(".db.tmp")
    if tmp_db.exists():
        tmp_db.unlink()

    # Preserve existing user tables if rebuilding an existing pokedex.db
    preserved_user_data: dict[str, list[tuple]] = {}
    if db_path.exists():
        try:
            old_conn = sqlite3.connect(str(db_path))
            for tbl in ("user_teams", "user_tracker", "tracker_profiles", "profile_tracker"):
                exists = old_conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (tbl,)
                ).fetchone()
                if exists:
                    cols = [r[1] for r in old_conn.execute(f"PRAGMA table_info({tbl})").fetchall()]
                    rows_old = old_conn.execute(f"SELECT {', '.join(cols)} FROM {tbl}").fetchall()
                    if rows_old:
                        preserved_user_data[tbl] = (cols, rows_old)
            old_conn.close()
        except sqlite3.Error:
            preserved_user_data.clear()

    conn = sqlite3.connect(str(tmp_db))
    conn.execute("PRAGMA journal_mode = OFF")
    conn.execute("PRAGMA synchronous = OFF")
    conn.execute("PRAGMA temp_store = MEMORY")
    conn.execute("PRAGMA foreign_keys = OFF")
    conn.executescript(schema_path.read_text(encoding="utf-8"))

    # 1. Generations & Games
    conn.executemany(
        "INSERT INTO generations (id, roman_numeral, name, region_name) VALUES (?, ?, ?, ?)",
        GENERATIONS_DATA,
    )
    conn.executemany(
        """
        INSERT INTO games (
            id, version_group_id, version_ids_json, name, short_name, region_title,
            generation_id, max_species_id, has_abilities, has_physical_special_split,
            has_fairy_type, has_megas, regional_pokedex_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                gid, vg_id, json.dumps(v_ids), name, short_name, region_title,
                gen_id, max_sp, has_ab, has_split, has_fairy, has_megas,
                dex_ids[0] if dex_ids else None,
            )
            for gid, vg_id, v_ids, name, short_name, region_title, gen_id, max_sp,
                has_ab, has_split, has_fairy, has_megas, dex_ids in GAMES_DATA
        ],
    )

    vg_to_gen = {
        int(r["id"]): int(r["generation_id"])
        for r in _read_csv(csv_dir, "version_groups.csv")
    }

    # 2. Types (1..18)
    type_names_map: dict[int, dict[int, str]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "type_names.csv"):
        tid = int(row["type_id"])
        lid = int(row["local_language_id"])
        if tid in TYPE_METADATA and lid in (SPANISH_LANG_ID, ENGLISH_LANG_ID):
            type_names_map[tid][lid] = row["name"]

    type_id_by_ident: dict[str, int] = {}
    type_debut_gen: dict[int, int] = {}
    type_is_special_pre4: dict[int, int] = {}
    type_rows = []
    for row in _read_csv(csv_dir, "types.csv"):
        tid = int(row["id"])
        if tid not in TYPE_METADATA:
            continue
        ident = row["identifier"]
        debut = int(row["generation_id"])
        color_hex, is_spec = TYPE_METADATA[tid]
        name_es = _pick_localized(type_names_map[tid], _humanize_identifier(ident))
        name_en = type_names_map[tid].get(ENGLISH_LANG_ID, _humanize_identifier(ident))
        type_id_by_ident[ident] = tid
        type_debut_gen[tid] = debut
        type_is_special_pre4[tid] = is_spec
        type_rows.append((tid, ident, name_es, name_en, debut, color_hex, is_spec))

    conn.executemany(
        """
        INSERT INTO types (id, identifier, name, name_en, debut_generation_id, color_hex, is_special_pre_gen4)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        type_rows,
    )

    # 3. Type Efficacy (Gen 1..9)
    current_efficacy: dict[tuple[int, int], float] = {}
    for row in _read_csv(csv_dir, "type_efficacy.csv"):
        atk_t = int(row["damage_type_id"])
        def_t = int(row["target_type_id"])
        if atk_t in TYPE_METADATA and def_t in TYPE_METADATA:
            current_efficacy[(atk_t, def_t)] = int(row["damage_factor"]) / 100.0

    past_efficacy: dict[tuple[int, int], dict[int, float]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "type_efficacy_past.csv"):
        atk_t = int(row["damage_type_id"])
        def_t = int(row["target_type_id"])
        gen_id = int(row["generation_id"])
        if atk_t in TYPE_METADATA and def_t in TYPE_METADATA:
            past_efficacy[(atk_t, def_t)][gen_id] = int(row["damage_factor"]) / 100.0

    efficacy_rows = []
    for gen_id in range(1, 10):
        active_types = [tid for tid, debut in type_debut_gen.items() if debut <= gen_id]
        for atk_t in active_types:
            for def_t in active_types:
                mult = current_efficacy.get((atk_t, def_t), 1.0)
                past_map = past_efficacy.get((atk_t, def_t))
                if past_map:
                    applicable = [pg for pg in past_map if pg >= gen_id]
                    if applicable:
                        mult = past_map[min(applicable)]
                efficacy_rows.append((gen_id, atk_t, def_t, mult))

    conn.executemany(
        "INSERT INTO type_efficacy (generation_id, attacking_type_id, defending_type_id, multiplier) VALUES (?, ?, ?, ?)",
        efficacy_rows,
    )

    # 4. Abilities & Defensive Modifiers
    ability_names_map: dict[int, dict[int, str]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "ability_names.csv"):
        lid = int(row["local_language_id"])
        if lid in (SPANISH_LANG_ID, SPANISH_LATAM_LANG_ID, ENGLISH_LANG_ID):
            ability_names_map[int(row["ability_id"])][lid] = row["name"]

    ability_desc_map = _load_modern_flavor_text(csv_dir, "ability_flavor_text.csv", "ability_id")
    ability_prose_en: dict[int, str] = {}
    for row in _read_csv(csv_dir, "ability_prose.csv"):
        lid = int(row["local_language_id"])
        aid = int(row["ability_id"])
        prose_clean = _sanitize_pokeapi_prose(row["short_effect"] or row["effect"])
        if lid == ENGLISH_LANG_ID and prose_clean:
            ability_prose_en[aid] = prose_clean
        if lid in (SPANISH_LANG_ID, SPANISH_LATAM_LANG_ID, ENGLISH_LANG_ID) and lid not in ability_desc_map[aid]:
            if prose_clean:
                ability_desc_map[aid][lid] = prose_clean

    ability_id_by_ident: dict[str, int] = {}
    ability_debut_gen: dict[int, int] = {}
    ability_rows = []
    for row in _read_csv(csv_dir, "abilities.csv"):
        if row["is_main_series"] != "1":
            continue
        aid = int(row["id"])
        ident = row["identifier"]
        debut = int(row["generation_id"])
        name_es = _pick_localized(ability_names_map[aid], _humanize_identifier(ident))
        name_en = ability_names_map[aid].get(ENGLISH_LANG_ID, _humanize_identifier(ident))
        desc = _pick_localized(ability_desc_map[aid], "")
        desc_en = ability_desc_map[aid].get(ENGLISH_LANG_ID) or ability_prose_en.get(aid, "")
        ability_id_by_ident[ident] = aid
        ability_debut_gen[aid] = debut
        ability_rows.append((aid, ident, name_es, name_en, desc, desc_en, debut))

    conn.executemany(
        """
        INSERT INTO abilities (id, identifier, name, name_en, description, description_en, debut_generation_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        ability_rows,
    )

    mod_rows = []
    for ab_ident, type_ident, mult, note in DEFENSIVE_ABILITY_MODIFIERS:
        aid = ability_id_by_ident.get(ab_ident)
        tid = type_id_by_ident.get(type_ident)
        if aid and tid:
            mod_rows.append((aid, tid, mult, note))
    conn.executemany(
        "INSERT OR REPLACE INTO ability_modifiers (ability_id, attacking_type_id, multiplier, note) VALUES (?, ?, ?, ?)",
        mod_rows,
    )

    # 5. Natures
    nature_names_map: dict[int, dict[int, str]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "nature_names.csv"):
        lid = int(row["local_language_id"])
        if lid in (SPANISH_LANG_ID, ENGLISH_LANG_ID):
            nature_names_map[int(row["nature_id"])][lid] = row["name"]

    nature_rows = []
    for row in _read_csv(csv_dir, "natures.csv"):
        nid = int(row["id"])
        ident = row["identifier"]
        inc_id = int(row["increased_stat_id"])
        dec_id = int(row["decreased_stat_id"])
        inc_stat = None if inc_id == dec_id else STAT_ID_TO_KEY.get(inc_id)
        dec_stat = None if inc_id == dec_id else STAT_ID_TO_KEY.get(dec_id)
        name_es = _pick_localized(nature_names_map[nid], _humanize_identifier(ident))
        name_en = nature_names_map[nid].get(ENGLISH_LANG_ID, _humanize_identifier(ident))
        nature_rows.append((nid, ident, name_es, name_en, inc_stat, dec_stat))

    conn.executemany(
        "INSERT INTO natures (id, identifier, name, name_en, increased_stat, decreased_stat) VALUES (?, ?, ?, ?, ?, ?)",
        nature_rows,
    )

    # 6. Species (names, genus, flavor text, evolutions, biology)
    sp_names_map: dict[int, dict[int, str]] = defaultdict(dict)
    sp_genus_map: dict[int, dict[int, str]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "pokemon_species_names.csv"):
        lid = int(row["local_language_id"])
        if lid in (SPANISH_LANG_ID, ENGLISH_LANG_ID):
            sid = int(row["pokemon_species_id"])
            sp_names_map[sid][lid] = row["name"]
            if row["genus"]:
                sp_genus_map[sid][lid] = row["genus"]

    sp_flavor_map: dict[int, dict[int, str]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "pokemon_species_flavor_text.csv"):
        lid = int(row["language_id"])
        if lid in (SPANISH_LANG_ID, ENGLISH_LANG_ID):
            sid = int(row["species_id"])
            sp_flavor_map[sid][lid] = _clean_text(row["flavor_text"])

    growth_rate_names: dict[int, dict[int, str]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "growth_rate_prose.csv"):
        lid = int(row["local_language_id"])
        if lid in (SPANISH_LANG_ID, ENGLISH_LANG_ID):
            growth_rate_names[int(row["growth_rate_id"])][lid] = row["name"]

    egg_group_names: dict[int, dict[int, str]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "egg_group_prose.csv"):
        lid = int(row["local_language_id"])
        if lid in (SPANISH_LANG_ID, ENGLISH_LANG_ID):
            egg_group_names[int(row["egg_group_id"])][lid] = row["name"]

    species_egg_groups: dict[int, list[str]] = defaultdict(list)
    for row in _read_csv(csv_dir, "pokemon_egg_groups.csv"):
        sid = int(row["species_id"])
        egid = int(row["egg_group_id"])
        species_egg_groups[sid].append(_pick_localized(egg_group_names[egid], f"Grupo {egid}"))

    item_names_map: dict[int, dict[int, str]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "item_names.csv"):
        lid = int(row["local_language_id"])
        if lid in (SPANISH_LANG_ID, SPANISH_LATAM_LANG_ID, ENGLISH_LANG_ID):
            item_names_map[int(row["item_id"])][lid] = row["name"]

    move_names_preview: dict[int, dict[int, str]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "move_names.csv"):
        lid = int(row["local_language_id"])
        if lid in (SPANISH_LANG_ID, ENGLISH_LANG_ID):
            move_names_preview[int(row["move_id"])][lid] = row["name"]

    trigger_labels_es = {
        2: "Intercambio",
        4: "Espacio libre + Poké Ball",
        5: "Girar con Confite",
        6: "Torre de las Sombras/Aguas",
        7: "3 golpes críticos",
        8: "3 golpes críticos",
        9: "Recibir 49+ PS de daño",
        10: "999 Monedas Gimmighoul",
        11: "Modo Fuerte/Rápido",
        12: "Subir nivel (Especial)",
    }

    evo_detail_map: dict[int, str] = {}
    # Prefer latest version_group_id (modern evolution rules like Piedra Hoja/Hielo for Leafeon/Glaceon)
    evo_csv_rows = _read_csv(csv_dir, "pokemon_evolution.csv")
    evo_csv_rows.sort(
        key=lambda r: (
            int(r["version_group_id"]) if r.get("version_group_id") else 0,
            1 if r.get("trigger_item_id") else 0,
            1 if r.get("is_default") == "1" else 0,
        )
    )
    for row in evo_csv_rows:
        sid = int(row["evolved_species_id"])
        parts: list[str] = []
        trig = int(row["evolution_trigger_id"]) if row.get("evolution_trigger_id") else 0

        if row.get("minimum_level"):
            parts.append(f"Nv. {row['minimum_level']}")
        elif trig == 2:
            if row.get("trade_species_id"):
                tsid = int(row["trade_species_id"])
                tname = _pick_localized(sp_names_map[tsid], "especie")
                parts.append(f"Intercambio por {tname}")
            else:
                parts.append("Intercambio")
        elif trig in trigger_labels_es:
            parts.append(trigger_labels_es[trig])

        if row.get("trigger_item_id"):
            item_id = int(row["trigger_item_id"])
            parts.append(_pick_localized(item_names_map[item_id], "Objeto"))
        if row.get("held_item_id"):
            item_id = int(row["held_item_id"])
            parts.append(f"Con {_pick_localized(item_names_map[item_id], 'Objeto')}")
        if row.get("known_move_id"):
            mid = int(row["known_move_id"])
            parts.append(f"Saber {_pick_localized(move_names_preview[mid], 'movimiento')}")
        if row.get("known_move_type_id"):
            mtid = int(row["known_move_type_id"])
            parts.append(f"Mov. {_pick_localized(type_names_map[mtid], 'tipo')}")
        if row.get("used_move_id"):
            umid = int(row["used_move_id"])
            cnt = row.get("minimum_move_count") or ""
            suffix = f" ({cnt}×)" if cnt else ""
            parts.append(f"Usar {_pick_localized(move_names_preview[umid], 'mov.')}{suffix}")
        if row.get("minimum_happiness"):
            parts.append("Amistad")
        elif row.get("minimum_affection"):
            parts.append("Afecto")
        if row.get("minimum_beauty"):
            parts.append("Belleza")
        if row.get("time_of_day"):
            tod_es = {"day": "Día", "night": "Noche", "dusk": "Crepúsculo"}.get(row["time_of_day"], row["time_of_day"])
            parts.append(tod_es)
        if row.get("gender_id"):
            g_es = {"1": "♀", "2": "♂"}.get(row["gender_id"], "")
            if g_es:
                parts.append(g_es)
        if row.get("relative_physical_stats") in ("-1", "0", "1"):
            rel_es = {"1": "Atq > Def", "-1": "Atq < Def", "0": "Atq = Def"}[row["relative_physical_stats"]]
            parts.append(rel_es)
        if row.get("party_species_id"):
            psid = int(row["party_species_id"])
            parts.append(f"{_pick_localized(sp_names_map[psid], 'Pokémon')} en equipo")
        if row.get("party_type_id"):
            ptid = int(row["party_type_id"])
            parts.append(f"Tipo {_pick_localized(type_names_map[ptid], '')} en equipo")
        if row.get("needs_overworld_rain") == "1":
            parts.append("Lluvia")
        if row.get("turn_upside_down") == "1":
            parts.append("Girar consola")
        if row.get("near_special_rock") == "1" and not row.get("trigger_item_id"):
            parts.append("Roca especial")
        if row.get("minimum_steps"):
            parts.append(f"{row['minimum_steps']} pasos")
        if row.get("minimum_damage_taken") and trig != 9:
            parts.append(f"{row['minimum_damage_taken']}+ PS daño")

        if parts:
            evo_detail_map[sid] = " · ".join(parts)
        elif sid not in evo_detail_map:
            evo_detail_map[sid] = "Evolución especial"

    species_debut_gen: dict[int, int] = {}
    species_name_en: dict[int, str] = {}
    species_rows = []
    for row in _read_csv(csv_dir, "pokemon_species.csv"):
        sid = int(row["id"])
        ident = row["identifier"]
        debut = int(row["generation_id"])
        if debut > 9:
            continue
        name_es = _pick_localized(sp_names_map[sid], _humanize_identifier(ident))
        name_en = sp_names_map[sid].get(ENGLISH_LANG_ID, _humanize_identifier(ident))
        genus = _pick_localized(sp_genus_map[sid], "")
        flavor = _pick_localized(sp_flavor_map[sid], "")
        evo_chain = int(row["evolution_chain_id"]) if row["evolution_chain_id"] else None
        evo_from = int(row["evolves_from_species_id"]) if row["evolves_from_species_id"] else None
        is_leg = 1 if row["is_legendary"] == "1" else 0
        is_myth = 1 if row["is_mythical"] == "1" else 0
        is_para = 1 if sid in PARADOX_SPECIES_IDS else 0
        gender_rate = int(row["gender_rate"]) if row["gender_rate"] else -1
        capture_rate = int(row["capture_rate"]) if row["capture_rate"] else 45
        base_hap = int(row["base_happiness"]) if row["base_happiness"] else 50
        gr_id = int(row["growth_rate_id"]) if row["growth_rate_id"] else 0
        growth = _pick_localized(growth_rate_names[gr_id], "")
        eggs = ", ".join(species_egg_groups.get(sid, []))

        species_debut_gen[sid] = debut
        species_name_en[sid] = name_en
        species_rows.append((
            sid, ident, name_es, name_en, genus, flavor, debut,
            evo_chain, evo_from, evo_detail_map.get(sid, ""),
            is_leg, is_myth, is_para, gender_rate, capture_rate,
            base_hap, growth, eggs,
        ))

    conn.executemany(
        """
        INSERT INTO pokemon_species (
            id, identifier, name, name_en, genus, flavor_text, debut_generation_id,
            evolution_chain_id, evolves_from_species_id, evolution_detail,
            is_legendary, is_mythical, is_paradox, gender_rate, capture_rate,
            base_happiness, growth_rate, egg_groups
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        species_rows,
    )

    # 7. Regional Dex Entries per Game
    dex_entries_by_pokedex: dict[int, list[tuple[int, int]]] = defaultdict(list)
    for row in _read_csv(csv_dir, "pokemon_dex_numbers.csv"):
        dex_id = int(row["pokedex_id"])
        sid = int(row["species_id"])
        order_num = int(row["pokedex_number"])
        if sid in species_debut_gen:
            dex_entries_by_pokedex[dex_id].append((order_num, sid))

    reg_dex_rows = []
    for game_tuple in GAMES_DATA:
        game_id = game_tuple[0]
        dex_ids = game_tuple[12]
        seen_sp: set[int] = set()
        running_order = 1
        for dex_id in dex_ids:
            for _, sid in sorted(dex_entries_by_pokedex.get(dex_id, [])):
                if sid not in seen_sp:
                    seen_sp.add(sid)
                    reg_dex_rows.append((game_id, sid, running_order))
                    running_order += 1

    conn.executemany(
        "INSERT OR IGNORE INTO regional_dex_entries (game_id, species_id, entry_order) VALUES (?, ?, ?)",
        reg_dex_rows,
    )

    # 8. Pokemon Forms
    form_meta_by_pokemon_id: dict[int, dict[str, str]] = {}
    form_names_by_form_id: dict[int, dict[int, str]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "pokemon_form_names.csv"):
        lid = int(row["local_language_id"])
        if lid in (SPANISH_LANG_ID, ENGLISH_LANG_ID) and row["form_name"]:
            form_names_by_form_id[int(row["pokemon_form_id"])][lid] = row["form_name"]

    for row in _read_csv(csv_dir, "pokemon_forms.csv"):
        pid = int(row["pokemon_id"])
        if pid not in form_meta_by_pokemon_id or row["is_default"] == "1":
            form_meta_by_pokemon_id[pid] = row

    included_forms: dict[int, tuple[int, int]] = {}  # form_id -> (species_id, debut_gen)
    form_rows = []
    for row in _read_csv(csv_dir, "pokemon.csv"):
        pid = int(row["id"])
        sid = int(row["species_id"])
        if sid not in species_debut_gen:
            continue
        ident = row["identifier"]
        is_default = row["is_default"] == "1"
        fmeta = form_meta_by_pokemon_id.get(pid)
        form_ident = fmeta["form_identifier"] if fmeta else ""
        if not _should_include_form(ident, is_default, form_ident):
            continue

        is_mega = 1 if (fmeta and fmeta["is_mega"] == "1") or "-mega" in ident or "-primal" in ident else 0
        is_regional = 0
        regional_region = None
        debut_gen = species_debut_gen[sid]

        if fmeta and fmeta.get("introduced_in_version_group_id"):
            vg_id = int(fmeta["introduced_in_version_group_id"])
            form_vg_gen = vg_to_gen.get(vg_id, debut_gen)
            if not is_default:
                debut_gen = max(debut_gen, form_vg_gen)

        for suffix, (_, reg_gen) in REGIONAL_SUFFIXES.items():
            if f"-{suffix}" in ident or form_ident.startswith(suffix):
                is_regional = 1
                regional_region = suffix
                debut_gen = max(debut_gen, reg_gen)
                break

        if is_mega:
            # Standard Megas debuted in Gen 6 (exclude Gen 9 Z-A megas if debut > 9 or keep Gen 6)
            if debut_gen > 9:
                continue
            if debut_gen < 6:
                debut_gen = 6

        if "-gmax" in ident or "-eternamax" in ident:
            debut_gen = max(debut_gen, 8)

        if debut_gen > 9:
            continue

        loc_name = ""
        if fmeta:
            fid = int(fmeta["id"])
            loc_name = _pick_localized(form_names_by_form_id[fid], "")

        form_name = _format_spanish_form_name(form_ident, loc_name, is_default)
        showdown_name = _format_showdown_name(species_name_en[sid], form_ident, is_default)
        height_dm = int(row["height"]) if row["height"] else 0
        weight_hg = int(row["weight"]) if row["weight"] else 0

        included_forms[pid] = (sid, debut_gen)
        form_rows.append((
            pid, sid, ident, form_name, showdown_name,
            1 if is_default else 0, is_mega, is_regional, regional_region,
            debut_gen, height_dm, weight_hg,
        ))

    conn.executemany(
        """
        INSERT INTO pokemon_forms (
            id, species_id, identifier, form_name, showdown_name,
            is_default, is_mega, is_regional, regional_region,
            debut_generation_id, height_dm, weight_hg
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        form_rows,
    )

    # 9. Historical Pokemon Gen Data (Types, Stats, Abilities, Sprite paths)
    cur_types: dict[int, dict[int, int]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "pokemon_types.csv"):
        pid = int(row["pokemon_id"])
        tid = int(row["type_id"])
        if pid in included_forms and tid in TYPE_METADATA:
            cur_types[pid][int(row["slot"])] = tid

    past_types: dict[int, dict[int, list[dict[str, str]]]] = defaultdict(lambda: defaultdict(list))
    for row in _read_csv(csv_dir, "pokemon_types_past.csv"):
        pid = int(row["pokemon_id"])
        if pid in included_forms:
            past_types[pid][int(row["generation_id"])].append(row)

    cur_stats: dict[int, dict[str, int]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "pokemon_stats.csv"):
        pid = int(row["pokemon_id"])
        skey = STAT_ID_TO_KEY.get(int(row["stat_id"]))
        if pid in included_forms and skey:
            cur_stats[pid][skey] = int(row["base_stat"])

    past_stats: dict[int, dict[int, dict[str, int]]] = defaultdict(lambda: defaultdict(dict))
    for row in _read_csv(csv_dir, "pokemon_stats_past.csv"):
        pid = int(row["pokemon_id"])
        skey = STAT_ID_TO_KEY.get(int(row["stat_id"]))
        if pid in included_forms and skey:
            past_stats[pid][int(row["generation_id"])][skey] = int(row["base_stat"])

    cur_abilities: dict[int, dict[int, int]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "pokemon_abilities.csv"):
        pid = int(row["pokemon_id"])
        aid = int(row["ability_id"])
        if pid in included_forms and aid in ability_debut_gen:
            cur_abilities[pid][int(row["slot"])] = aid

    past_abilities: dict[int, dict[int, list[dict[str, str]]]] = defaultdict(lambda: defaultdict(list))
    for row in _read_csv(csv_dir, "pokemon_abilities_past.csv"):
        pid = int(row["pokemon_id"])
        if pid in included_forms:
            past_abilities[pid][int(row["generation_id"])].append(row)

    gen_data_rows = []
    for pid, (_, debut_gen) in included_forms.items():
        base_types = cur_types.get(pid, {})
        if 1 not in base_types:
            continue
        base_stats = cur_stats.get(pid, {})
        base_abs = cur_abilities.get(pid, {})

        for gen_id in range(debut_gen, 10):
            # Types at gen_id
            types_slots = dict(base_types)
            past_t_rows = _resolve_past_by_gen(past_types.get(pid, {}), gen_id)
            if past_t_rows is not None:
                types_slots = {
                    int(r["slot"]): int(r["type_id"])
                    for r in past_t_rows
                    if int(r["type_id"]) in TYPE_METADATA
                }
            # Guard against types that didn't exist in gen_id (e.g. Fairy pre-Gen 6)
            t1 = types_slots.get(1)
            t2 = types_slots.get(2)
            if t1 is None or type_debut_gen.get(t1, 99) > gen_id:
                t1 = 1  # Normal fallback
            if t2 is not None and type_debut_gen.get(t2, 99) > gen_id:
                t2 = None
            if t2 == t1:
                t2 = None

            # Stats at gen_id
            stats = {
                "hp": base_stats.get("hp", 50),
                "atk": base_stats.get("atk", 50),
                "def": base_stats.get("def", 50),
                "spa": base_stats.get("spa", 50),
                "spd": base_stats.get("spd", 50),
                "spe": base_stats.get("spe", 50),
            }
            p_stat_map = past_stats.get(pid)
            if p_stat_map:
                # Apply historical stats from newest past_gen down to smallest >= gen_id
                for pg in sorted((g for g in p_stat_map if g >= gen_id), reverse=True):
                    for skey, sval in p_stat_map[pg].items():
                        if skey == "special":
                            if gen_id == 1:
                                stats["spa"] = sval
                                stats["spd"] = sval
                        else:
                            stats[skey] = sval

            # Abilities at gen_id
            ab1 = ab2 = abh = None
            if gen_id >= 3:
                ab_slots = dict(base_abs)
                p_ab_map = past_abilities.get(pid)
                if p_ab_map:
                    for pg in sorted((g for g in p_ab_map if g >= gen_id), reverse=True):
                        for r in p_ab_map[pg]:
                            slot = int(r["slot"])
                            raw_aid = r["ability_id"]
                            if raw_aid == "":
                                ab_slots.pop(slot, None)
                            else:
                                aid = int(raw_aid)
                                if aid in ability_debut_gen:
                                    ab_slots[slot] = aid
                cand1 = ab_slots.get(1)
                cand2 = ab_slots.get(2)
                candh = ab_slots.get(3) if gen_id >= 5 else None
                if cand1 and ability_debut_gen.get(cand1, 99) <= gen_id:
                    ab1 = cand1
                if cand2 and ability_debut_gen.get(cand2, 99) <= gen_id and cand2 != ab1:
                    ab2 = cand2
                if candh and ability_debut_gen.get(candh, 99) <= gen_id:
                    abh = candh

            # Historical sprite relative path
            sprite_bucket = f"gen{gen_id}" if gen_id <= 5 else "official"
            sprite_path = f"{sprite_bucket}/{pid}.webp"
            shiny_path = f"{sprite_bucket}/shiny/{pid}.webp"

            gen_data_rows.append((
                pid, gen_id, t1, t2,
                stats["hp"], stats["atk"], stats["def"],
                stats["spa"], stats["spd"], stats["spe"],
                ab1, ab2, abh, sprite_path, shiny_path,
            ))

    conn.executemany(
        """
        INSERT INTO pokemon_gen_data (
            form_id, generation_id, type1_id, type2_id,
            hp, atk, def, spa, spd, spe,
            ability1_id, ability2_id, hidden_ability_id,
            sprite_path, shiny_path
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        gen_data_rows,
    )

    # 10. Moves & Historical Move Gen Data
    move_names_map: dict[int, dict[int, str]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "move_names.csv"):
        lid = int(row["local_language_id"])
        if lid in (SPANISH_LANG_ID, SPANISH_LATAM_LANG_ID, ENGLISH_LANG_ID):
            move_names_map[int(row["move_id"])][lid] = row["name"]

    move_flavor_map = _load_modern_flavor_text(csv_dir, "move_flavor_text.csv", "move_id")

    move_effect_map: dict[int, dict[int, str]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "move_effect_prose.csv"):
        lid = int(row["local_language_id"])
        if lid in (SPANISH_LANG_ID, SPANISH_LATAM_LANG_ID, ENGLISH_LANG_ID):
            move_effect_map[int(row["move_effect_id"])][lid] = _clean_text(row["short_effect"])

    move_meta_map: dict[int, dict[str, str]] = {
        int(row["move_id"]): row
        for row in _read_csv(csv_dir, "move_meta.csv")
    }
    move_stat_changes_map: dict[int, list[tuple[int, int]]] = defaultdict(list)
    for row in _read_csv(csv_dir, "move_meta_stat_changes.csv"):
        move_stat_changes_map[int(row["move_id"])].append(
            (int(row["stat_id"]), int(row["change"]))
        )

    fallback_move_desc = {
        896: "Ataque característico del Starmóvil de tipo Fuego. Puede quemar al objetivo.",
        897: "Ataque característico del Starmóvil de tipo Siniestro. Puede dormir al objetivo.",
        898: "Ataque característico del Starmóvil de tipo Veneno. Puede envenenar al objetivo.",
        899: "Ataque característico del Starmóvil de tipo Lucha. Puede paralizar al objetivo.",
        900: "Ataque característico del Starmóvil de tipo Hada. Puede confundir al objetivo.",
    }

    move_changes: dict[int, list[tuple[int, dict[str, str]]]] = defaultdict(list)
    for row in _read_csv(csv_dir, "move_changelog.csv"):
        mid = int(row["move_id"])
        vg = int(row["changed_in_version_group_id"])
        chg_gen = vg_to_gen.get(vg, 99)
        move_changes[mid].append((chg_gen, row))
    for mid in move_changes:
        move_changes[mid].sort(key=lambda pair: pair[0], reverse=True)

    valid_move_ids: set[int] = set()
    move_rows = []
    move_gen_rows = []
    for row in _read_csv(csv_dir, "moves.csv"):
        mid = int(row["id"])
        tid = int(row["type_id"]) if row["type_id"] else 0
        debut = int(row["generation_id"]) if row["generation_id"] else 99
        if tid not in TYPE_METADATA or debut > 9:
            continue
        ident = row["identifier"]
        name_es = _pick_localized(move_names_map[mid], _humanize_identifier(ident))
        name_en = move_names_map[mid].get(ENGLISH_LANG_ID, _humanize_identifier(ident))
        eff_id = int(row["effect_id"]) if row.get("effect_id") else 0
        cur_eff_chance = (
            int(row["effect_chance"])
            if row.get("effect_chance") and int(row["effect_chance"]) > 0
            else None
        )
        cur_cat = DAMAGE_CLASS_MAP.get(int(row["damage_class_id"] or "1"), "status")
        cur_pow = int(row["power"]) if row["power"] else None
        cur_acc = int(row["accuracy"]) if row["accuracy"] else None
        cur_pp = int(row["pp"]) if row["pp"] else None
        cur_prio = int(row["priority"]) if row["priority"] else 0
        target_id = int(row["target_id"]) if row.get("target_id") else 10

        prose_en_raw = move_effect_map[eff_id].get(ENGLISH_LANG_ID, "")
        prose_en_clean = _sanitize_pokeapi_prose(prose_en_raw, effect_chance=cur_eff_chance)
        desc = (
            _pick_localized(move_flavor_map[mid], "")
            or _sanitize_pokeapi_prose(_pick_localized(move_effect_map[eff_id], ""), effect_chance=cur_eff_chance)
            or fallback_move_desc.get(mid, f"Movimiento de tipo {_pick_localized(type_names_map[tid], '')}.")
        )
        desc_en = move_flavor_map[mid].get(ENGLISH_LANG_ID) or prose_en_clean

        eff_es, eff_pt_br, eff_en = synthesize_move_effects(
            ident,
            damage_class=cur_cat,
            priority=cur_prio,
            target_id=target_id,
            effect_chance=cur_eff_chance,
            meta=move_meta_map.get(mid),
            stat_changes=move_stat_changes_map.get(mid, []),
            prose_en_raw=prose_en_raw,
        )

        valid_move_ids.add(mid)
        move_rows.append((mid, ident, name_es, name_en, desc, desc_en, eff_es, eff_en, eff_pt_br, debut))

        changes = move_changes.get(mid, [])
        for gen_id in range(debut, 10):
            m_tid = tid
            m_pow = cur_pow
            m_acc = cur_acc
            m_pp = cur_pp
            m_prio = cur_prio
            m_eff_chance = cur_eff_chance
            for chg_gen, crow in changes:
                if gen_id < chg_gen:
                    if crow["type_id"] and int(crow["type_id"]) in TYPE_METADATA:
                        m_tid = int(crow["type_id"])
                    if crow["power"]:
                        m_pow = int(crow["power"])
                    if crow["accuracy"]:
                        m_acc = int(crow["accuracy"])
                    if crow["pp"]:
                        m_pp = int(crow["pp"])
                    if crow["priority"]:
                        m_prio = int(crow["priority"])
                    if crow.get("effect_chance"):
                        val_ec = int(crow["effect_chance"])
                        m_eff_chance = val_ec if val_ec > 0 else None

            if type_debut_gen.get(m_tid, 99) > gen_id:
                m_tid = 1  # Normal fallback pre-debut

            if cur_cat == "status":
                m_cat = "status"
            elif gen_id <= 3:
                m_cat = "special" if type_is_special_pre4.get(m_tid, 0) else "physical"
            else:
                m_cat = cur_cat

            move_gen_rows.append((mid, gen_id, m_tid, m_cat, m_pow, m_acc, m_pp, m_prio, m_eff_chance))

    conn.executemany(
        """
        INSERT INTO moves (
            id, identifier, name, name_en, description, description_en,
            effect_es, effect_en, effect_pt_br, debut_generation_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        move_rows,
    )
    conn.executemany(
        """
        INSERT INTO move_gen_data (
            move_id, generation_id, type_id, category, power, accuracy, pp, priority, effect_chance
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        move_gen_rows,
    )

    # 11. Learnsets (filtered to active version groups in GAMES_DATA)
    active_vgs = {g[1] for g in GAMES_DATA}
    learnset_batch = []
    seen_learnsets: set[tuple[int, int, int, str, int]] = set()
    pm_path = csv_dir / "pokemon_moves.csv"
    with pm_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            vg_id = int(row["version_group_id"])
            if vg_id not in active_vgs:
                continue
            pid = int(row["pokemon_id"])
            if pid not in included_forms:
                continue
            mid = int(row["move_id"])
            if mid not in valid_move_ids:
                continue
            method = MOVE_METHOD_MAP.get(int(row["pokemon_move_method_id"]))
            if not method:
                continue
            level = int(row["level"]) if row["level"] else 0
            key = (pid, vg_id, mid, method, level)
            if key not in seen_learnsets:
                seen_learnsets.add(key)
                learnset_batch.append(key)
                if len(learnset_batch) >= 50000:
                    conn.executemany(
                        "INSERT OR IGNORE INTO learnsets (form_id, version_group_id, move_id, method, level) VALUES (?, ?, ?, ?, ?)",
                        learnset_batch,
                    )
                    learnset_batch.clear()
    if learnset_batch:
        conn.executemany(
            "INSERT OR IGNORE INTO learnsets (form_id, version_group_id, move_id, method, level) VALUES (?, ?, ?, ?, ?)",
            learnset_batch,
        )

    # 12. Encounters (aggregated by form_id, game_id, location_name, method)
    version_to_games: dict[int, list[int]] = defaultdict(list)
    for g in GAMES_DATA:
        for vid in g[2]:
            version_to_games[vid].append(g[0])

    loc_names_map: dict[int, dict[int, str]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "location_names.csv"):
        lid = int(row["local_language_id"])
        if lid in (SPANISH_LANG_ID, ENGLISH_LANG_ID):
            loc_names_map[int(row["location_id"])][lid] = row["name"]

    loc_ident_map = {
        int(r["id"]): r["identifier"] for r in _read_csv(csv_dir, "locations.csv")
    }
    area_to_loc: dict[int, str] = {}
    for row in _read_csv(csv_dir, "location_areas.csv"):
        aid = int(row["id"])
        loc_id = int(row["location_id"])
        fallback = _humanize_identifier(loc_ident_map.get(loc_id, f"location-{loc_id}"))
        area_to_loc[aid] = _pick_localized(loc_names_map[loc_id], fallback)

    enc_method_names: dict[int, dict[int, str]] = defaultdict(dict)
    for row in _read_csv(csv_dir, "encounter_method_prose.csv"):
        lid = int(row["local_language_id"])
        if lid in (SPANISH_LANG_ID, ENGLISH_LANG_ID):
            enc_method_names[int(row["encounter_method_id"])][lid] = row["name"]
    enc_method_ident = {
        int(r["id"]): _humanize_identifier(r["identifier"])
        for r in _read_csv(csv_dir, "encounter_methods.csv")
    }

    slot_info: dict[int, tuple[str, int]] = {}
    for row in _read_csv(csv_dir, "encounter_slots.csv"):
        sid = int(row["id"])
        mid = int(row["encounter_method_id"])
        rarity = int(row["rarity"]) if row["rarity"] else 0
        mname = _pick_localized(enc_method_names[mid], enc_method_ident.get(mid, "Encuentro"))
        slot_info[sid] = (mname, rarity)

    # Aggregate encounter rows per (form_id, game_id, location_name, method)
    enc_agg: dict[tuple[int, int, str, str], list[int]] = {}
    enc_path = csv_dir / "encounters.csv"
    if enc_path.exists():
        with enc_path.open("r", encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                vid = int(row["version_id"])
                game_ids = version_to_games.get(vid)
                if not game_ids:
                    continue
                pid = int(row["pokemon_id"])
                if pid not in included_forms:
                    continue
                area_id = int(row["location_area_id"])
                slot_id = int(row["encounter_slot_id"])
                loc_name = area_to_loc.get(area_id)
                if not loc_name or slot_id not in slot_info:
                    continue
                method_name, rarity = slot_info[slot_id]
                min_lv = int(row["min_level"])
                max_lv = int(row["max_level"])
                for gid in game_ids:
                    ekey = (pid, gid, loc_name, method_name)
                    if ekey not in enc_agg:
                        enc_agg[ekey] = [min_lv, max_lv, rarity]
                    else:
                        cur = enc_agg[ekey]
                        if min_lv < cur[0]:
                            cur[0] = min_lv
                        if max_lv > cur[1]:
                            cur[1] = max_lv
                        cur[2] = min(100, cur[2] + rarity)

    conn.executemany(
        """
        INSERT INTO encounters (form_id, game_id, location_name, method, min_level, max_level, chance)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (pid, gid, loc, meth, vals[0], vals[1], vals[2])
            for (pid, gid, loc, meth), vals in enc_agg.items()
        ],
    )

    # 13. Items (filtered to useful categories with curated ES/PT-BR/EN mechanics)
    item_debut_from_indices: dict[int, int] = {}
    for row in _read_csv(csv_dir, "item_game_indices.csv"):
        iid = int(row["item_id"])
        gen_id = int(row["generation_id"])
        if iid not in item_debut_from_indices or gen_id < item_debut_from_indices[iid]:
            item_debut_from_indices[iid] = gen_id

    item_flavor_rows = _read_csv(csv_dir, "item_flavor_text.csv")
    item_flavor_rows.sort(key=lambda r: int(r["version_group_id"]) if r.get("version_group_id") else 0)
    item_flavor_map: dict[int, dict[int, str]] = defaultdict(dict)
    item_debut_from_flavor: dict[int, int] = {}
    for row in item_flavor_rows:
        iid = int(row["item_id"])
        vg_id = int(row["version_group_id"]) if row.get("version_group_id") else 0
        ft_gen = vg_to_gen.get(vg_id, 99)
        if iid not in item_debut_from_flavor or ft_gen < item_debut_from_flavor[iid]:
            item_debut_from_flavor[iid] = ft_gen
        lid = int(row["language_id"])
        if lid in (SPANISH_LANG_ID, SPANISH_LATAM_LANG_ID, ENGLISH_LANG_ID):
            cleaned_ft = _clean_text(row["flavor_text"])
            if cleaned_ft:
                item_flavor_map[iid][lid] = cleaned_ft

    item_prose_en: dict[int, str] = {}
    for row in _read_csv(csv_dir, "item_prose.csv"):
        if int(row["local_language_id"]) == ENGLISH_LANG_ID:
            cleaned_pr = _sanitize_pokeapi_prose(row["short_effect"] or row["effect"])
            if cleaned_pr:
                item_prose_en[int(row["item_id"])] = cleaned_pr

    item_rows = []
    for row in _read_csv(csv_dir, "items.csv"):
        iid = int(row["id"])
        ident = row["identifier"]
        cid = int(row["category_id"]) if row.get("category_id") else 0
        ckey = resolve_item_category(iid, ident, cid)
        if ckey is None:
            continue
        debut = item_debut_from_indices.get(iid, item_debut_from_flavor.get(iid, 99))
        if debut > 9:
            continue
        debut = max(1, min(9, debut))

        name_en = item_names_map[iid].get(ENGLISH_LANG_ID, _humanize_identifier(ident))
        name_es = _pick_localized(item_names_map[iid], name_en)
        name_pt = localize_item_name_pt_br(ident, name_en)

        desc_es = _pick_localized(item_flavor_map[iid], "")
        desc_en = item_flavor_map[iid].get(ENGLISH_LANG_ID) or item_prose_en.get(iid, "") or desc_es
        desc_pt = ""
        if not desc_es:
            desc_es = desc_en

        eff_es, eff_pt, eff_en = synthesize_item_effects(
            ident,
            ckey,
            item_prose_en.get(iid, ""),
            desc_es,
            desc_en,
            desc_pt,
        )
        fling_power = int(row["fling_power"]) if row.get("fling_power") else None
        cost = int(row["cost"]) if row.get("cost") else 0

        item_rows.append((
            iid, ident, ckey,
            name_es, name_en, name_pt,
            eff_es, eff_en, eff_pt,
            desc_es, desc_en, desc_pt,
            fling_power, cost, debut,
        ))

    conn.executemany(
        """
        INSERT INTO items (
            id, identifier, category_key,
            name, name_en, name_pt_br,
            effect_es, effect_en, effect_pt_br,
            description, description_en, description_pt_br,
            fling_power, cost, debut_generation_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        item_rows,
    )

    # Apply tracked PT-BR & EN localization pack (moves, abilities, species, i18n_lookup)
    i18n_stats = apply_i18n_pack(conn)

    # Populate abilities.effect_es / effect_en / effect_pt_br using curated mechanics + i18n fallback
    ability_eff_updates = []
    for aid, ident, desc_es, desc_en, desc_pt in conn.execute(
        "SELECT id, identifier, description, description_en, description_pt_br FROM abilities"
    ).fetchall():
        eff_es, eff_pt, eff_en = resolve_ability_effects(
            ident,
            ability_prose_en.get(int(aid), ""),
            desc_es or "",
            desc_en or "",
            desc_pt or "",
        )
        ability_eff_updates.append((eff_es, eff_en, eff_pt, int(aid)))
    conn.executemany(
        "UPDATE abilities SET effect_es = ?, effect_en = ?, effect_pt_br = ? WHERE id = ?",
        ability_eff_updates,
    )

    # Restore preserved user tables (profiles, caught builds, saved teams)
    for tbl, (cols, rows_old) in preserved_user_data.items():
        placeholders = ", ".join(["?"] * len(cols))
        conn.executemany(
            f"INSERT OR REPLACE INTO {tbl} ({', '.join(cols)}) VALUES ({placeholders})",
            rows_old,
        )

    conn.commit()
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("ANALYZE")
    conn.close()

    tmp_db.replace(db_path)
    elapsed = time.perf_counter() - t0
    print(
        f"Built {db_path} in {elapsed:.2f}s | "
        f"{len(species_rows)} species, {len(form_rows)} forms, "
        f"{len(gen_data_rows)} gen snapshots, {len(move_rows)} moves, "
        f"{len(item_rows)} items, {len(seen_learnsets)} learnset entries, {len(enc_agg)} encounters | "
        f"i18n pack: {i18n_stats['moves']} moves, {i18n_stats['abilities']} abilities, "
        f"{i18n_stats['species']} species, {i18n_stats['lookup']} lookup rows."
    )


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    cols = {row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def apply_i18n_pack(conn: sqlite3.Connection, pack_path: Path | None = None) -> dict[str, int]:
    """Apply the tracked ES/PT-BR/EN localization pack onto a freshly built SQLite DB."""
    if pack_path is None:
        pack_path = Path(__file__).resolve().parent / "i18n_pack.json.gz"
    if not pack_path.exists():
        return {"moves": 0, "abilities": 0, "species": 0, "lookup": 0}

    for tbl, col in (
        ("moves", "name_pt_br"),
        ("moves", "description_en"),
        ("moves", "description_pt_br"),
        ("moves", "effect_es"),
        ("moves", "effect_en"),
        ("moves", "effect_pt_br"),
        ("abilities", "name_pt_br"),
        ("abilities", "description_en"),
        ("abilities", "description_pt_br"),
        ("abilities", "effect_es"),
        ("abilities", "effect_en"),
        ("abilities", "effect_pt_br"),
        ("pokemon_species", "genus_en"),
        ("pokemon_species", "genus_pt_br"),
        ("pokemon_species", "flavor_text_en"),
        ("pokemon_species", "flavor_text_pt_br"),
        ("pokemon_species", "evolution_detail_en"),
        ("pokemon_species", "evolution_detail_pt_br"),
    ):
        _ensure_column(conn, tbl, col, "TEXT NOT NULL DEFAULT ''")

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS i18n_lookup (
            category TEXT NOT NULL,
            key_text TEXT NOT NULL,
            text_es TEXT NOT NULL,
            text_pt_br TEXT NOT NULL,
            text_en TEXT NOT NULL,
            PRIMARY KEY (category, key_text)
        )
        """
    )

    with gzip.open(pack_path, "rt", encoding="utf-8") as handle:
        pack = json.load(handle)

    move_updates = [
        (vals[0], vals[1], vals[2], int(mid))
        for mid, vals in pack.get("moves", {}).items()
    ]
    if move_updates:
        conn.executemany(
            """
            UPDATE moves
            SET name_pt_br = ?,
                description_en = COALESCE(NULLIF(?, ''), description_en),
                description_pt_br = ?
            WHERE id = ?
            """,
            move_updates,
        )

    ability_updates = [
        (vals[0], vals[1], vals[2], int(aid))
        for aid, vals in pack.get("abilities", {}).items()
    ]
    if ability_updates:
        conn.executemany(
            """
            UPDATE abilities
            SET name_pt_br = ?,
                description_en = COALESCE(NULLIF(?, ''), description_en),
                description_pt_br = ?
            WHERE id = ?
            """,
            ability_updates,
        )

    species_updates = [
        (vals[0], vals[1], vals[2], vals[3], vals[4], vals[5], int(sid))
        for sid, vals in pack.get("species", {}).items()
    ]
    if species_updates:
        conn.executemany(
            """
            UPDATE pokemon_species
            SET genus_en = ?, genus_pt_br = ?, flavor_text_en = ?,
                flavor_text_pt_br = ?, evolution_detail_en = ?, evolution_detail_pt_br = ?
            WHERE id = ?
            """,
            species_updates,
        )

    lookup_rows = [
        (row[0], row[1], row[2], row[3], row[4])
        for row in pack.get("lookup", [])
    ]
    if lookup_rows:
        conn.executemany(
            """
            INSERT OR REPLACE INTO i18n_lookup (category, key_text, text_es, text_pt_br, text_en)
            VALUES (?, ?, ?, ?, ?)
            """,
            lookup_rows,
        )

    return {
        "moves": len(move_updates),
        "abilities": len(ability_updates),
        "species": len(species_updates),
        "lookup": len(lookup_rows),
    }


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    csv_dir = project_root / "data" / "pokeapi_csv"
    db_path = project_root / "data" / "pokedex.db"
    build_database(csv_dir, db_path)


if __name__ == "__main__":
    main()
