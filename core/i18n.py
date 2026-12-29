"""Pure-Python localization engine for KuroDex (Español, Português Brasileiro, English).

Supports 'auto' (detects OS/device language automatically) plus explicit selection:
- 'auto'  -> resolves to 'pt_BR' if OS locale starts with 'pt', 'en' if 'en', else 'es'
- 'es'    -> Español
- 'pt_BR' -> Português (Brasil)
- 'en'    -> English

Zero GUI/Qt imports so it remains 100% pure-Python and testable headlessly.
"""

from __future__ import annotations

import locale
import os

SUPPORTED_LANGUAGES: tuple[str, ...] = ("auto", "es", "pt_BR", "en")

LANGUAGE_DISPLAY_NAMES: dict[str, str] = {
    "es": "Español",
    "pt_BR": "Português (Brasil)",
    "en": "English",
}

_ACTIVE_LANGUAGE: str = "es"
_LANGUAGE_PREFERENCE: str = "auto"


def detect_system_language(system_locale: str | None = None) -> str:
    """Resolve an OS/device locale string to 'es', 'pt_BR', or 'en'."""
    candidates: list[str] = []
    if system_locale:
        candidates.append(system_locale)
    for env_key in ("LC_ALL", "LC_MESSAGES", "LANGUAGE", "LANG"):
        val = os.environ.get(env_key, "").strip()
        if val:
            candidates.append(val.split(":")[0])
    try:
        loc, _enc = locale.getlocale()
        if loc:
            candidates.append(loc)
    except Exception:
        pass

    for raw in candidates:
        norm = raw.strip().lower().replace("-", "_")
        if not norm or norm in ("c", "posix"):
            continue
        if norm.startswith("pt"):
            return "pt_BR"
        if norm.startswith("en"):
            return "en"
        if norm.startswith("es"):
            return "es"
    return "es"


def resolve_language(pref: str | None, system_locale: str | None = None) -> str:
    """Convert a user preference ('auto', 'es', 'pt_BR', 'en') into a concrete language code."""
    clean = (pref or "auto").strip()
    norm = clean.lower().replace("-", "_")
    if norm in ("", "auto", "system"):
        return detect_system_language(system_locale)
    if norm.startswith("pt"):
        return "pt_BR"
    if norm.startswith("en"):
        return "en"
    if norm.startswith("es"):
        return "es"
    return detect_system_language(system_locale)


def set_language_preference(pref: str, system_locale: str | None = None) -> str:
    """Set global active language preference and return the resolved language code."""
    global _ACTIVE_LANGUAGE, _LANGUAGE_PREFERENCE
    norm = (pref or "auto").strip()
    if norm not in SUPPORTED_LANGUAGES:
        norm = "auto"
    _LANGUAGE_PREFERENCE = norm
    _ACTIVE_LANGUAGE = resolve_language(norm, system_locale=system_locale)
    return _ACTIVE_LANGUAGE


def get_language_preference() -> str:
    return _LANGUAGE_PREFERENCE


def get_active_language() -> str:
    return _ACTIVE_LANGUAGE


# Initialize automatically from the device's OS locale on import
set_language_preference("auto")


# ---------------------------------------------------------------------------
# Pokémon Domain Localization Tables (Types, Natures, Forms, Generations)
# ---------------------------------------------------------------------------

TYPE_NAMES_BY_LANG: dict[str, dict[str, str]] = {
    "es": {
        "normal": "Normal",
        "fire": "Fuego",
        "water": "Agua",
        "electric": "Eléctrico",
        "grass": "Planta",
        "ice": "Hielo",
        "fighting": "Lucha",
        "poison": "Veneno",
        "ground": "Tierra",
        "flying": "Volador",
        "psychic": "Psíquico",
        "bug": "Bicho",
        "rock": "Roca",
        "ghost": "Fantasma",
        "dragon": "Dragón",
        "dark": "Siniestro",
        "steel": "Acero",
        "fairy": "Hada",
    },
    "pt_BR": {
        "normal": "Normal",
        "fire": "Fogo",
        "water": "Água",
        "electric": "Elétrico",
        "grass": "Planta",
        "ice": "Gelo",
        "fighting": "Lutador",
        "poison": "Venenoso",
        "ground": "Terrestre",
        "flying": "Voador",
        "psychic": "Psíquico",
        "bug": "Inseto",
        "rock": "Pedra",
        "ghost": "Fantasma",
        "dragon": "Dragão",
        "dark": "Sombrio",
        "steel": "Aço",
        "fairy": "Fada",
    },
    "en": {
        "normal": "Normal",
        "fire": "Fire",
        "water": "Water",
        "electric": "Electric",
        "grass": "Grass",
        "ice": "Ice",
        "fighting": "Fighting",
        "poison": "Poison",
        "ground": "Ground",
        "flying": "Flying",
        "psychic": "Psychic",
        "bug": "Bug",
        "rock": "Rock",
        "ghost": "Ghost",
        "dragon": "Dragon",
        "dark": "Dark",
        "steel": "Steel",
        "fairy": "Fairy",
    },
}

NATURE_NAMES_PT: dict[str, str] = {
    "hardy": "Forte",
    "lonely": "Solitária",
    "brave": "Valente",
    "adamant": "Firme",
    "naughty": "Travessa",
    "bold": "Ousada",
    "docile": "Dócil",
    "relaxed": "Tranquila",
    "impish": "Agitada",
    "lax": "Relaxada",
    "timid": "Tímida",
    "hasty": "Apressada",
    "serious": "Séria",
    "jolly": "Alegre",
    "naive": "Ingênua",
    "modest": "Modesta",
    "mild": "Mansa",
    "quiet": "Quieta",
    "bashful": "Acanhada",
    "rash": "Imprudente",
    "calm": "Calma",
    "gentle": "Gentil",
    "sassy": "Atrevida",
    "careful": "Cuidadosa",
    "quirky": "Peculiar",
}

STAT_SHORT_BY_LANG: dict[str, dict[str, str]] = {
    "es": {"hp": "PS", "atk": "Atq", "def": "Def", "spa": "Atq. Esp", "spd": "Def. Esp", "spe": "Vel"},
    "pt_BR": {"hp": "PS", "atk": "Atq", "def": "Def", "spa": "Atq. Esp", "spd": "Def. Esp", "spe": "Vel"},
    "en": {"hp": "HP", "atk": "Atk", "def": "Def", "spa": "Sp. Atk", "spd": "Sp. Def", "spe": "Spe"},
}

GENERATION_META_BY_LANG: dict[str, dict[int, tuple[str, str, str]]] = {
    "es": {
        0: ("Todos los Pokémon (Enciclopedia Global)", "Todos los Pokémon", "Enciclopedia Global (Gen I–IX)"),
        1: ("Generación I — Kanto", "Gen I", "Kanto (Gen I)"),
        2: ("Generación II — Johto", "Gen II", "Johto (Gen II)"),
        3: ("Generación III — Hoenn", "Gen III", "Hoenn (Gen III)"),
        4: ("Generación IV — Sinnoh", "Gen IV", "Sinnoh (Gen IV)"),
        5: ("Generación V — Teselia", "Gen V", "Teselia (Gen V)"),
        6: ("Generación VI — Kalos", "Gen VI", "Kalos (Gen VI)"),
        7: ("Generación VII — Alola", "Gen VII", "Alola (Gen VII)"),
        8: ("Generación VIII — Galar", "Gen VIII", "Galar (Gen VIII)"),
        9: ("Generación IX — Paldea", "Gen IX", "Paldea (Gen IX)"),
    },
    "pt_BR": {
        0: ("Todos os Pokémon (Enciclopédia Global)", "Todos os Pokémon", "Enciclopédia Global (Ger I–IX)"),
        1: ("Geração I — Kanto", "Ger I", "Kanto (Ger I)"),
        2: ("Geração II — Johto", "Ger II", "Johto (Ger II)"),
        3: ("Geração III — Hoenn", "Ger III", "Hoenn (Ger III)"),
        4: ("Geração IV — Sinnoh", "Ger IV", "Sinnoh (Ger IV)"),
        5: ("Geração V — Unova", "Ger V", "Unova (Ger V)"),
        6: ("Geração VI — Kalos", "Ger VI", "Kalos (Ger VI)"),
        7: ("Geração VII — Alola", "Ger VII", "Alola (Ger VII)"),
        8: ("Geração VIII — Galar", "Ger VIII", "Galar (Ger VIII)"),
        9: ("Geração IX — Paldea", "Ger IX", "Paldea (Ger IX)"),
    },
    "en": {
        0: ("All Pokémon (Global Encyclopedia)", "All Pokémon", "Global Encyclopedia (Gen I–IX)"),
        1: ("Generation I — Kanto", "Gen I", "Kanto (Gen I)"),
        2: ("Generation II — Johto", "Gen II", "Johto (Gen II)"),
        3: ("Generation III — Hoenn", "Gen III", "Hoenn (Gen III)"),
        4: ("Generation IV — Sinnoh", "Gen IV", "Sinnoh (Gen IV)"),
        5: ("Generation V — Unova", "Gen V", "Unova (Gen V)"),
        6: ("Generation VI — Kalos", "Gen VI", "Kalos (Gen VI)"),
        7: ("Generation VII — Alola", "Gen VII", "Alola (Gen VII)"),
        8: ("Generation VIII — Galar", "Gen VIII", "Galar (Gen VIII)"),
        9: ("Generation IX — Paldea", "Gen IX", "Paldea (Gen IX)"),
    },
}


def localize_type_name(identifier: str, fallback_es: str, fallback_en: str = "", lang: str | None = None) -> str:
    code = lang or _ACTIVE_LANGUAGE
    mapping = TYPE_NAMES_BY_LANG.get(code, TYPE_NAMES_BY_LANG["es"])
    return mapping.get(identifier.lower(), fallback_en if code == "en" and fallback_en else fallback_es)


def localize_nature_name(identifier: str, fallback_es: str, fallback_en: str = "", lang: str | None = None) -> str:
    code = lang or _ACTIVE_LANGUAGE
    if code == "en":
        return fallback_en or fallback_es
    if code == "pt_BR":
        return NATURE_NAMES_PT.get(identifier.lower(), fallback_es)
    return fallback_es


def localize_form_name(form_name_es: str, lang: str | None = None) -> str:
    code = lang or _ACTIVE_LANGUAGE
    if code == "es" or not form_name_es:
        return form_name_es
    if code == "en":
        exact = {
            "Base": "Base",
            "Forma de Alola": "Alolan Form",
            "Forma de Galar": "Galarian Form",
            "Forma de Hisui": "Hisuian Form",
            "Forma de Paldea": "Paldean Form",
            "Forma Gigamax": "Gigantamax",
            "Dinamax Infinito": "Eternamax",
            "Regresión Primigenia": "Primal Reversion",
            "Primigenio": "Primal",
            "Forma Origen": "Origin Forme",
            "Forma Modificada": "Altered Forme",
            "Forma Cielo": "Sky Forme",
            "Forma Tierra": "Land Forme",
            "Forma Ataque": "Attack Forme",
            "Forma Defensa": "Defense Forme",
            "Forma Velocidad": "Speed Forme",
        }
        if form_name_es in exact:
            return exact[form_name_es]
        return (
            form_name_es.replace("Forma de Alola", "Alolan")
            .replace("Forma de Galar", "Galarian")
            .replace("Forma de Hisui", "Hisuian")
            .replace("Forma de Paldea", "Paldean")
            .replace("Forma Gigamax", "Gigantamax")
            .replace("Forma ", "")
        )
    if code == "pt_BR":
        exact_pt = {
            "Base": "Base",
            "Forma de Alola": "Forma de Alola",
            "Forma de Galar": "Forma de Galar",
            "Forma de Hisui": "Forma de Hisui",
            "Forma de Paldea": "Forma de Paldea",
            "Forma Gigamax": "Gigantamax",
            "Dinamax Infinito": "Eternamax",
            "Regresión Primigenia": "Reversão Primitiva",
            "Primigenio": "Primitivo",
        }
        if form_name_es in exact_pt:
            return exact_pt[form_name_es]
        return form_name_es.replace("Forma Gigamax", "Gigantamax").replace("Primigenio", "Primitivo")
    return form_name_es


def localize_generation_meta(gen_id: int, is_global: bool = False, lang: str | None = None) -> tuple[str, str, str]:
    code = lang or _ACTIVE_LANGUAGE
    table = GENERATION_META_BY_LANG.get(code, GENERATION_META_BY_LANG["es"])
    key = 0 if is_global else gen_id
    return table.get(key, table[9])


def localize_move_category(category: str, lang: str | None = None) -> str:
    code = lang or _ACTIVE_LANGUAGE
    table = {
        "es": {"physical": "Físico", "special": "Especial", "status": "Estado"},
        "pt_BR": {"physical": "Físico", "special": "Especial", "status": "Status"},
        "en": {"physical": "Physical", "special": "Special", "status": "Status"},
    }.get(code, {"physical": "Físico", "special": "Especial", "status": "Estado"})
    return table.get(category, category)


def localize_item_category(category_key: str, lang: str | None = None) -> str:
    code = lang or _ACTIVE_LANGUAGE
    table = {
        "es": {
            "all": "Todos",
            "held_battle": "Combate",
            "berries": "Bayas",
            "evolution": "Evolución",
            "medicine": "Medicina",
            "balls": "Poké Balls",
            "training": "Entrenamiento",
        },
        "pt_BR": {
            "all": "Todos",
            "held_battle": "Combate",
            "berries": "Frutas (Berries)",
            "evolution": "Evolução",
            "medicine": "Medicina",
            "balls": "Poké Bolas",
            "training": "Treino",
        },
        "en": {
            "all": "All",
            "held_battle": "Battle / Held",
            "berries": "Berries",
            "evolution": "Evolution",
            "medicine": "Medicine",
            "balls": "Poké Balls",
            "training": "Training",
        },
    }.get(code, {
        "all": "Todos",
        "held_battle": "Combate",
        "berries": "Bayas",
        "evolution": "Evolución",
        "medicine": "Medicina",
        "balls": "Poké Balls",
        "training": "Entrenamiento",
    })
    return table.get(category_key, category_key)


def localize_learn_method(method: str, lang: str | None = None) -> str:
    code = lang or _ACTIVE_LANGUAGE
    table = {
        "es": {"level-up": "Nivel", "machine": "MT / MO", "egg": "Huevo", "tutor": "Tutor"},
        "pt_BR": {"level-up": "Nível", "machine": "TM / HM", "egg": "Ovo", "tutor": "Tutor"},
        "en": {"level-up": "Level", "machine": "TM / HM", "egg": "Egg", "tutor": "Tutor"},
    }.get(code, {"level-up": "Nivel", "machine": "MT / MO", "egg": "Huevo", "tutor": "Tutor"})
    return table.get(method, method)


def localize_growth_rate(rate: str, lang: str | None = None) -> str:
    code = lang or _ACTIVE_LANGUAGE
    key = (rate or "").strip().lower()
    table = {
        "es": {
            "slow": "Lento",
            "medium": "Medio",
            "fast": "Rápido",
            "medium slow": "Parabólico",
            "medium-slow": "Parabólico",
            "slow then very fast": "Errático",
            "erratic": "Errático",
            "fast then very slow": "Fluctuante",
            "fluctuating": "Fluctuante",
        },
        "pt_BR": {
            "slow": "Lento",
            "medium": "Médio",
            "fast": "Rápido",
            "medium slow": "Médio-Lento",
            "medium-slow": "Médio-Lento",
            "slow then very fast": "Errático",
            "erratic": "Errático",
            "fast then very slow": "Flutuante",
            "fluctuating": "Flutuante",
        },
        "en": {
            "slow": "Slow",
            "medium": "Medium",
            "fast": "Fast",
            "medium slow": "Medium Slow",
            "medium-slow": "Medium Slow",
            "slow then very fast": "Erratic",
            "erratic": "Erratic",
            "fast then very slow": "Fluctuating",
            "fluctuating": "Fluctuating",
        },
    }.get(code, {})
    return table.get(key, rate)


def localize_egg_groups(egg_groups_es: str, lang: str | None = None) -> str:
    code = lang or _ACTIVE_LANGUAGE
    if not egg_groups_es or code == "es":
        return egg_groups_es
    mapping = {
        "pt_BR": {
            "Monstruo": "Monstro",
            "Agua 1": "Água 1",
            "Agua 2": "Água 2",
            "Agua 3": "Água 3",
            "Bicho": "Inseto",
            "Volador": "Voador",
            "Campo": "Campo",
            "Hada": "Fada",
            "Planta": "Planta",
            "Humanoide": "Humanoide",
            "Mineral": "Mineral",
            "Amorfo": "Amorfo",
            "Ditto": "Ditto",
            "Dragón": "Dragão",
            "Desconocido": "Desconhecido",
            "Sin huevos": "Sem Ovos",
        },
        "en": {
            "Monstruo": "Monster",
            "Agua 1": "Water 1",
            "Agua 2": "Water 2",
            "Agua 3": "Water 3",
            "Bicho": "Bug",
            "Volador": "Flying",
            "Campo": "Field",
            "Hada": "Fairy",
            "Planta": "Grass",
            "Humanoide": "Human-Like",
            "Mineral": "Mineral",
            "Amorfo": "Amorphous",
            "Ditto": "Ditto",
            "Dragón": "Dragon",
            "Desconocido": "Undiscovered",
            "Sin huevos": "No Eggs",
        },
    }.get(code, {})
    parts = [mapping.get(p.strip(), p.strip()) for p in egg_groups_es.split(",")]
    return ", ".join(parts)


def localize_rarity(is_paradox: bool, is_mythical: bool, is_legendary: bool, lang: str | None = None) -> str:
    if is_paradox:
        return tr("rarity_paradox", lang)
    if is_mythical:
        return tr("rarity_mythical", lang)
    if is_legendary:
        return tr("rarity_legendary", lang)
    return tr("rarity_common", lang)


def localize_gender_none(lang: str | None = None) -> str:
    code = lang or _ACTIVE_LANGUAGE
    return {"pt_BR": "Sem gênero", "en": "Genderless"}.get(code, "Sin género")


def localize_nature_summary(increased: str | None, decreased: str | None, lang: str | None = None) -> str:
    code = lang or _ACTIVE_LANGUAGE
    if increased is None:
        return {"pt_BR": "Neutra", "en": "Neutral"}.get(code, "Neutra")
    labels = {
        "es": {"atk": "Atq", "def": "Def", "spa": "Atq. Esp", "spd": "Def. Esp", "spe": "Vel"},
        "pt_BR": {"atk": "Atq", "def": "Def", "spa": "Atq. Esp", "spd": "Def. Esp", "spe": "Vel"},
        "en": {"atk": "Atk", "def": "Def", "spa": "Sp. Atk", "spd": "Sp. Def", "spe": "Spe"},
    }.get(code, {"atk": "Atq", "def": "Def", "spa": "Atq. Esp", "spd": "Def. Esp", "spe": "Vel"})
    return f"+{labels.get(increased, '')} / −{labels.get(decreased or '', '')}"


def localize_stat_name_full(code_stat: str, lang: str | None = None) -> str:
    code = lang or _ACTIVE_LANGUAGE
    table = {
        "es": {"atk": "Ataque", "def": "Defensa", "spa": "Ataque Especial", "spd": "Defensa Especial", "spe": "Velocidad"},
        "pt_BR": {"atk": "Ataque", "def": "Defesa", "spa": "Ataque Especial", "spd": "Defesa Especial", "spe": "Velocidade"},
        "en": {"atk": "Attack", "def": "Defense", "spa": "Sp. Attack", "spd": "Sp. Defense", "spe": "Speed"},
    }.get(code, {})
    return table.get(code_stat, {"pt_BR": "— (Neutra)", "en": "— (Neutral)"}.get(code, "— (Neutra)"))


# ---------------------------------------------------------------------------
# UI Translation Catalog
# ---------------------------------------------------------------------------

UI_STRINGS: dict[str, dict[str, str]] = {
    "es": {
        # Navigation
        "nav_pokedex": "Pokédex",
        "nav_compare": "Comparar",
        "nav_team": "Equipos",
        "nav_encyclopedia": "Enciclopedia",
        "nav_tracker": "Progreso\nCaptura",
        "nav_tracker_short": "Progreso",
        "nav_backup": "Respaldo",
        "nav_help": "Ayuda",
        "nav_more": "Más",
        "nav_language": "Idioma",
        # Language selector
        "lang_auto": "Automático (Sistema)",
        "lang_es": "Español",
        "lang_pt_BR": "Português (Brasil)",
        "lang_en": "English",
        "lang_dialog_title": "Idioma / Language",
        "lang_changed_toast": "Idioma cambiado a {lang}.",
        # Top bar & filters
        "gen_filter_placeholder": "Filtrar por generación...",
        "search_placeholder": "Buscar por #número, nombre, tipo o habilidad... (Ctrl+F)",
        "filter_type1_all": "Tipo: Todos",
        "filter_type2_all": "Tipo 2: Todos",
        "filter_rarity_all": "Rareza: Todos",
        "rarity_common": "Común",
        "rarity_legendary": "Legendario",
        "rarity_mythical": "Singular",
        "rarity_paradox": "Paradoja",
        "filter_caught_all": "Capturados: Todos",
        "filter_caught": "Capturados",
        "filter_missing": "Faltantes",
        "filter_shiny": "Variocolor (Shiny)",
        "filter_forms_default": "Formas: Base",
        "filter_forms_all": "Todas las formas",
        "filter_forms_regional": "Regionales (Alola/Galar/Hisui/Paldea)",
        "filter_forms_mega": "Megaevoluciones / Primigenias",
        "filter_forms_gmax": "Gigamax / Dinamax Infinito",
        "filter_forms_special": "Otras formas especiales",
        "clear_filters": "Limpiar filtros",
        "badge_global": "GLOBAL",
        "badge_gen": "GEN {roman}",
        # Pokédex catalog & detail
        "catalog_title": "Catálogo de Especies — {region}",
        "scope_regional": "Dex Regional",
        "scope_national": "Nacional Gen {roman}",
        "scope_only_regional": "Solo Regional",
        "counter_species": "{count} especies registradas",
        "counter_forms": "{count} formas registradas",
        "tab_all": "Todos",
        "back_to_catalog": "← Volver al catálogo",
        "select_pokemon_prompt": "Selecciona un Pokémon",
        "shiny_normal_btn": "Normal / Shiny",
        "shiny_active_btn": "Variocolor (Shiny)",
        "generation_label": "Generación:",
        "single_form_label": "Forma única · Última versión (Gen {roman})",
        "total_label": "Total: {bst}",
        "weaknesses_title": "Debilidades (2x / 4x)",
        "resistances_title": "Resistencias (0.5x / 0x)",
        "none_label": "Ninguna",
        "no_abilities_gen": "Las habilidades no existen en Gen {roman}",
        "ability_primary": "Principal",
        "ability_hidden": "Oculta",
        "tab_moves": "Movimientos",
        "tab_locations": "Ubicaciones",
        "tab_biology": "Biología",
        "method_all": "Todos",
        "method_level": "Nivel",
        "method_machine": "MT/MO",
        "method_egg": "Huevo",
        "method_tutor": "Tutor",
        "col_lvl": "Nv.",
        "col_move": "Movimiento",
        "col_type": "Tipo",
        "col_cat": "Cat.",
        "col_pow": "Pot.",
        "col_acc": "Prec.",
        "col_location": "Ubicación",
        "col_method": "Método",
        "col_level": "Nivel",
        "col_chance": "Prob.",
        "bio_height": "Altura",
        "bio_weight": "Peso",
        "bio_gender": "Género",
        "bio_capture": "Ratio captura",
        "bio_growth": "Crecimiento",
        "bio_eggs": "Grupos huevo",
        "personal_notes_title": "Notas personales (partida activa)",
        "nickname_placeholder": "Apodo personal...",
        "notes_placeholder": "Notas de captura, ruta, naturaleza...",
        "save_notes": "Guardar notas",
        "caught_btn": "Capturado (Living Dex)",
        "caught_btn_active": "Capturado ✓",
        "add_to_team_btn": "+ Añadir al Equipo",
        "no_moves_msg": "Sin movimientos registrados en {short_name}. Cambia la generación arriba.",
        "no_wild_msg": "No salvaje en {short_name} (evolución, evento o intercambio)",
        "no_desc_msg": "Sin descripción enciclopédica disponible.",
        # Backup & Help
        "backup_title": "Respaldo",
        "backup_hint": "Módulo de Respaldo de KuroDex — listo para futuras funciones de copia de seguridad.",
        "help_shortcuts_title": "KuroDex — Atajos de Teclado",
        "help_rules_title": "Reglas Históricas por Generación",
        # Compare / Team / Tracker
        "compare_title": "Comparador de Especies",
        "compare_side_a": "Pokémon A",
        "compare_side_b": "Pokémon B",
        "compare_pick_btn": "Seleccionar Pokémon...  ▾",
        "team_title": "Constructor Estratégico de Equipos",
        "tracker_title": "Progreso de Captura",
        # Encyclopedia (Move Dex / Item Dex / Ability Dex / Natures)
        "encyclopedia_title": "Enciclopedia Histórica — {short_name} (Gen {roman})",
        "tab_move_dex": "Move Dex (Movimientos)",
        "tab_item_dex": "Item Dex (Objetos)",
        "tab_ability_dex": "Ability Dex (Habilidades)",
        "tab_natures": "Tabla de Naturalezas",
        "search_move_placeholder": "Buscar movimiento por nombre o efecto...",
        "search_item_placeholder": "Buscar objeto por nombre o efecto...",
        "search_ability_placeholder": "Buscar habilidad por nombre o efecto...",
        "search_nature_placeholder": "Buscar naturaleza...",
        "cat_all": "Categoría: Todas",
        "item_category_all": "Categoría: Todas",
        "cat_physical": "Físico",
        "cat_special": "Especial",
        "cat_status": "Estado",
        "col_category_full": "Categoría",
        "col_power_full": "Potencia",
        "col_accuracy_full": "Precisión",
        "col_pp": "PP",
        "col_effect_prio": "% Ef. / Prio",
        "col_item": "Objeto",
        "col_effect": "Efecto",
        "col_ability": "Habilidad",
        "col_description": "Descripción",
        "col_nature": "Naturaleza",
        "col_en_showdown": "Inglés (Showdown)",
        "col_stat_up": "Sube (+10%)",
        "col_stat_down": "Baja (−10%)",
        "nature_filter_up": "Sube (+10%): Todas",
        "nature_filter_down": "Baja (−10%): Todas",
        "nature_filter_neutral_only": "Solo neutras",
        "move_select_hint": "Selecciona un movimiento para ver su descripción y especies que lo aprenden.",
        "item_select_hint": "Selecciona un objeto para ver su efecto exacto y detalles.",
        "ability_select_hint": "Selecciona una habilidad para ver qué especies la tienen en la entrega activa.",
        "abilities_gen12_notice": "Las habilidades debutaron en la Gen III. Cambia a Gen III o superior para consultarlas.",
        "item_meta_category": "Categoría",
        "item_meta_debut": "Debut",
        "item_meta_fling": "Lanzamiento",
        "item_meta_cost": "Precio",
        "item_gen_label": "Gen {roman}",
        "move_effect_label": "Mecánica",
        "move_flavor_label": "Descripción oficial",
        "priority_label": "Prioridad {prio}",
        "effect_chance_label": "{chance}% prob.",
        "no_items_found": "No se encontraron objetos con los filtros actuales.",
        "learned_by": "Aprendido en {short_name} por: {preview}{extra}",
        "no_learners": "Ninguna especie registrada aprende este movimiento en {short_name}.",
        "abilities_inactive_in": "Las habilidades no estaban activas en {short_name}.",
        "species_with_ability": "Especies con {name}: {preview}{extra}",
        "no_ability_holders": "Ninguna especie registrada tiene {name} en {short_name}.",
        "no_description_short": "Sin descripción.",
        "more_suffix": " (+{n} más)",
        "lvl_evo_tip": "Aprendido automáticamente al evolucionar",
        "lvl_relearn_tip": "Movimiento inicial / Recordador de movimientos (Nv. 1)",
        "form_prefix": "Forma: {name}{tag}",
        # Compare View
        "compare_header": "Comparador Lado a Lado",
        "compare_swap": "Intercambiar",
        "compare_diff_title": "Diferencias (A vs B)",
        "compare_tie": "Empate",
        "compare_verdict_lead": "{name} lidera en Total (+{diff}) y gana en {wins} de 6 stats.",
        "compare_verdict_tie": "Empate exacto en Total ({bst}).",
        "compare_pick_title": "Seleccionar Pokémon para comparar",
        "compare_pick_tip": "Abrir lista de Pokémon con sprites estilo Nintendo DS",
        "compare_search_gen": "Buscar generación...",
        "compare_gen_item": "Generación: {name}",
        "compare_weak": "Debilidades",
        "compare_res_imm": "Resistencias e Inmunidades",
        "compare_no_ab_gen": "Sin habilidades en Gen {roman}",
        "compare_caught_tag": "★ Capturado (Nv. {level})",
        "compare_moves_prefix": "Movs: {moves}",
        # DS Picker & Evolution Strip
        "picker_title": "Seleccionar Pokémon",
        "picker_search_ph": "Buscar por #número, nombre, forma o tipo...",
        "picker_only_caught": "Solo mis capturados (con mi build)",
        "picker_include_forms": "Incluir formas (Regionales / Megas / Gigamax)",
        "evo_none": "Sin cadena evolutiva registrada",
        "evo_method_tip": "Método: {detail}",
        "evo_from": "Evoluciona de {parent}: {detail}",
        "evo_to": "Evoluciona a {child}: {detail}",
        "evo_multi": "Tiene {count} evoluciones posibles (método visible en cada tarjeta)",
        # Team View
        "team_slot_add": "+ Ranura {slot}\nAñadir Pokémon",
        "team_remove_tip": "Quitar de esta ranura",
        "team_nature_ph": "Naturaleza...",
        "team_item_ph": "Objeto (opcional, ej. Restos)",
        "team_move_ph": "Mov. {n}...",
        "team_no_ability": "Sin habilidad",
        "team_hidden_short": " (Oc.)",
        "team_saved_combo": "Equipos guardados...",
        "team_default_name": "Mi Equipo",
        "team_new_name": "Nuevo Equipo",
        "team_name_ph": "Nombre del equipo...",
        "btn_save": "Guardar",
        "btn_clear": "Limpiar",
        "btn_delete": "Eliminar",
        "btn_suggest": "Sugerir Pokémon",
        "showdown_tip": "Importar / Exportar formato Pokémon Showdown",
        "showdown_title": "Importar / Exportar formato Pokémon Showdown",
        "showdown_hint": "Copia el texto para exportarlo a Pokémon Showdown, o pega un equipo y pulsa Importar:",
        "showdown_copy": "Copiar al portapapeles",
        "showdown_close": "Cerrar",
        "showdown_import": "Importar equipo",
        "team_diag_title": "Diagnóstico Estratégico en Tiempo Real",
        "team_balance": "Balance: {score} / 100",
        "team_tab_matrix": "Matriz Defensiva (Habilidades)",
        "team_tab_offense": "Cobertura Ofensiva y Split",
        "team_tab_speed": "Verificador de Velocidad (Speed Tiers)",
        "team_tab_recs": "Recomendaciones Inteligentes",
        "team_offense_empty": "Añade Pokémon para analizar la cobertura ofensiva y el balance Físico/Especial.",
        "team_covered_title": "Tipos cubiertos con daño supereficaz",
        "team_uncovered_title": "Tipos sin cobertura supereficaz",
        "team_full_cov": "¡Cobertura total sobre todos los tipos activos!",
        "team_speed_col_base": "Vel. Base",
        "team_speed_col_eff": "Vel. Efectiva",
        "team_speed_col_ref": "Referencia",
        "team_rec_hint": "Pulsa «Sugerir Pokémon» para calcular incorporaciones óptimas según las debilidades y reglas del juego activo.",
        "team_no_recs": "No se encontraron recomendaciones adicionales.",
        "team_add_btn": "+ Añadir",
        "team_split_modern": "División Físico/Especial individual (Gen IV+)",
        "team_split_classic": "Regla clásica por tipo elemental (Gen {roman})",
        "team_offense_summary": "{rule}  •  Físicos: {phys}  |  Especiales: {spec}  |  Mixtos: {mixed}  •  Cobertura: {cov}/{total} tipos",
        "team_col_weak": "Déb.",
        "team_col_res": "Res.",
        "team_col_imm": "Inm.",
        "team_full_msg": "El equipo ya tiene 6 integrantes. Libera una ranura para añadir más.",
        "team_added_msg": "{name} añadido al equipo (ranura {slot}).",
        "team_added_build_msg": "{name} añadido al equipo (ranura {slot}) con su configuración guardada.",
        "team_need_one_msg": "Añade al menos un Pokémon antes de guardar.",
        "team_saved_msg": "Equipo «{name}» guardado localmente.",
        "team_deleted_msg": "Equipo eliminado.",
        "team_imported_msg": "Importados {count} integrantes desde Showdown.",
        "team_import_warn_title": "Aviso de importación histórica",
        # Tracker View
        "tracker_profile_lbl": "Partida / Progreso:",
        "tracker_name_ph": "Nombre personalizado (ej. Radical Red, Nuzlocke #2...)",
        "tracker_base_gen_ph": "Generación base...",
        "tracker_base_gen_tip": "Generación base para esta partida (puedes usar Global para HackROMs)",
        "tracker_save_prof": "Guardar partida",
        "tracker_new_prof": "+ Nueva partida",
        "tracker_stat_caught": "Capturados",
        "tracker_stat_missing": "Faltantes",
        "tracker_stat_shiny": "Variocolor (Shiny)",
        "tracker_stat_pct": "Completado",
        "tracker_search_ph": "Filtrar por #número, especie, tipo o apodo...",
        "tracker_status_all": "Estado: Todos",
        "tracker_edit_btn": "Editar ficha →",
        "tracker_back_list": "← Volver a la lista",
        "tracker_editor_title": "Configuración de Pokémon Capturado",
        "tracker_select_prompt": "Selecciona una especie",
        "tracker_chk_caught": "Capturado",
        "tracker_form_nick": "Apodo:",
        "tracker_form_level": "Nivel:",
        "tracker_form_ability": "Habilidad:",
        "tracker_form_nature": "Naturaleza:",
        "tracker_form_item": "Objeto:",
        "tracker_form_move": "Mov. {n}:",
        "tracker_form_notes": "Notas:",
        "tracker_save_cfg": "Guardar configuración",
        "tracker_send_team": "+ Enviar al Equipo",
        "tracker_compare_btn": "Comparar",
        "tracker_col_species": "Especie",
        "tracker_col_types": "Tipos",
        "tracker_col_caught": "Capt.",
        "tracker_col_shiny": "Shiny",
        "tracker_col_lvl": "Nv.",
        "tracker_col_nature": "Naturaleza",
        "tracker_col_build": "Build / Apodo",
        "tracker_yes": "Sí",
        "tracker_no": "No",
        "tracker_undef": "Sin definir",
        "tracker_no_ab_gen": "Sin habilidades en esta generación",
        "tracker_item_ph": "Objeto equipado (ej. Restos, Vidaesfera)",
        "tracker_notes_ph": "Ruta de captura, IVs/EVs, notas...",
        "tracker_search_nat": "Buscar naturaleza...",
        "tracker_search_move": "Buscar movimiento {n}...",
        "tracker_move_opt": "Movimiento {n}...",
        "tracker_custom_prof_default": "Partida personalizada {n}",
        # Team Analyzer & Recommender
        "role_phys_wall": "Muro Físico",
        "role_spec_wall": "Muro Especial",
        "role_bal_tank": "Tanque Equilibrado",
        "role_fast_mixed": "Atacante Mixto Rápido",
        "role_mixed": "Atacante Mixto",
        "role_fast_phys": "Atacante Físico Rápido",
        "role_bulky_phys": "Luchador Físico (Bulky)",
        "role_phys": "Atacante Físico",
        "role_fast_spec": "Atacante Especial Rápido",
        "role_bulky_spec": "Atacante Especial (Bulky)",
        "role_spec": "Atacante Especial",
        "role_support": "Soporte / Utilidad",
        "alert_crit_weak": "Debilidad crítica a {type}: {w} integrantes son débiles (resistencias/inmunidades: {safe}).",
        "alert_no_switchin": "Sin respuesta segura ante {type}: {w} débil(es) y ninguna resistencia ni inmunidad al cambio.",
        "warn_shared_weak": "Cuidado con {type}: 2 integrantes débiles con solo {safe} resistencia(s).",
        "warn_all_phys": "Desbalance ofensivo: todo el equipo ataca por el lado Físico (vulnerable a muros físicos).",
        "warn_all_spec": "Desbalance ofensivo: todo el equipo ataca por el lado Especial (vulnerable a muros especiales).",
        "speed_your_team": "Tu equipo{nat}",
        "speed_fast_threat": "Amenaza rápida",
        "rec_immunity": "Aporta inmunidad a {types}{ab}",
        "rec_with_ab": " (con {ab})",
        "rec_resist": "Resiste debilidades clave: {types}",
        "rec_new_cov": "Cobertura supereficaz nueva: {types}",
        "rec_bal_phys": "Equilibra el equipo con daño Físico",
        "rec_bal_spec": "Equilibra el equipo con daño Especial",
        "rec_high_speed": "Aporta velocidad alta (Vel base {spe})",
        "rec_solid_bst": "Sólido balance general (Total {bst})",
        # Help View
        "help_sc_1": "Enfocar el buscador instantáneo (nombre, tipo, habilidad o #número)",
        "help_sc_2": "Alternar entre sprite Normal y Variocolor (Shiny) en la ficha técnica",
        "help_sc_3": "Marcar o desmarcar la especie activa como Capturada en tu partida",
        "help_sc_4": "Cambiar entre Pokédex, Comparador, Equipos, Enciclopedia y Progreso",
        "help_sc_5": "Navegar por la cuadrícula de especies sin usar el ratón",
        "help_sc_arrows": "Flechas ↑ ↓ ← →",
        "help_r1_h": "Generación I — Kanto",
        "help_r1_t": "15 tipos (sin Acero, Siniestro ni Hada). Fantasma no afecta a Psíquico (0x), Bicho y Veneno son mutuamente supereficaces (2x), Hielo es neutro contra Fuego, sin habilidades y ataque Físico/Especial determinado por el tipo.",
        "help_r2_h": "Generación II–III — Johto y Hoenn",
        "help_r2_t": "Se incorporan Acero y Siniestro (Acero resiste Fantasma y Siniestro). En Gen III nacen las habilidades (sin habilidades ocultas). La división Físico/Especial sigue dependiendo del tipo elemental.",
        "help_r3_h": "Generación IV–V — Sinnoh y Teselia",
        "help_r3_t": "A partir de Gen IV cada movimiento tiene categoría propia (Físico/Especial/Estado). En Gen V aparecen las Habilidades Ocultas. Especies como Clefairy siguen siendo tipo Normal.",
        "help_r4_h": "Generación VI–IX — Kalos, Alola, Galar y Paldea",
        "help_r4_t": "Se añade el tipo Hada, Acero deja de resistir Fantasma y Siniestro, se aplican ajustes históricos de estadísticas y habilidades (ej. Gengar pierde Levitación en Gen VII), formas regionales y Megaevoluciones según generación.",
    },
    "pt_BR": {
        # Navigation
        "nav_pokedex": "Pokédex",
        "nav_compare": "Comparar",
        "nav_team": "Equipes",
        "nav_encyclopedia": "Enciclopédia",
        "nav_tracker": "Progresso\nCaptura",
        "nav_tracker_short": "Progresso",
        "nav_backup": "Backup",
        "nav_help": "Ajuda",
        "nav_more": "Mais",
        "nav_language": "Idioma",
        # Language selector
        "lang_auto": "Automático (Sistema)",
        "lang_es": "Español",
        "lang_pt_BR": "Português (Brasil)",
        "lang_en": "English",
        "lang_dialog_title": "Idioma / Language",
        "lang_changed_toast": "Idioma alterado para {lang}.",
        # Top bar & filters
        "gen_filter_placeholder": "Filtrar por geração...",
        "search_placeholder": "Buscar por #número, nome, tipo ou habilidade... (Ctrl+F)",
        "filter_type1_all": "Tipo: Todos",
        "filter_type2_all": "Tipo 2: Todos",
        "filter_rarity_all": "Raridade: Todos",
        "rarity_common": "Comum",
        "rarity_legendary": "Lendário",
        "rarity_mythical": "Mítico",
        "rarity_paradox": "Paradoxo",
        "filter_caught_all": "Capturados: Todos",
        "filter_caught": "Capturados",
        "filter_missing": "Faltando",
        "filter_shiny": "Brilhante (Shiny)",
        "filter_forms_default": "Formas: Base",
        "filter_forms_all": "Todas as formas",
        "filter_forms_regional": "Regionais (Alola/Galar/Hisui/Paldea)",
        "filter_forms_mega": "Megaevoluções / Primitivas",
        "filter_forms_gmax": "Gigantamax / Eternamax",
        "filter_forms_special": "Outras formas especiais",
        "clear_filters": "Limpar filtros",
        "badge_global": "GLOBAL",
        "badge_gen": "GER {roman}",
        # Pokédex catalog & detail
        "catalog_title": "Catálogo de Espécies — {region}",
        "scope_regional": "Dex Regional",
        "scope_national": "Nacional Ger {roman}",
        "scope_only_regional": "Só Regional",
        "counter_species": "{count} espécies registradas",
        "counter_forms": "{count} formas registradas",
        "tab_all": "Todos",
        "back_to_catalog": "← Voltar ao catálogo",
        "select_pokemon_prompt": "Selecione um Pokémon",
        "shiny_normal_btn": "Normal / Shiny",
        "shiny_active_btn": "Brilhante (Shiny)",
        "generation_label": "Geração:",
        "single_form_label": "Forma única · Última versão (Ger {roman})",
        "total_label": "Total: {bst}",
        "weaknesses_title": "Fraquezas (2x / 4x)",
        "resistances_title": "Resistências (0.5x / 0x)",
        "none_label": "Nenhuma",
        "no_abilities_gen": "Habilidades não existem na Ger {roman}",
        "ability_primary": "Principal",
        "ability_hidden": "Oculta",
        "tab_moves": "Golpes",
        "tab_locations": "Locais",
        "tab_biology": "Biologia",
        "method_all": "Todos",
        "method_level": "Nível",
        "method_machine": "TM/HM",
        "method_egg": "Ovo",
        "method_tutor": "Tutor",
        "col_lvl": "Nv.",
        "col_move": "Golpe",
        "col_type": "Tipo",
        "col_cat": "Cat.",
        "col_pow": "Pod.",
        "col_acc": "Prec.",
        "col_location": "Local",
        "col_method": "Método",
        "col_level": "Nível",
        "col_chance": "Prob.",
        "bio_height": "Altura",
        "bio_weight": "Peso",
        "bio_gender": "Gênero",
        "bio_capture": "Taxa captura",
        "bio_growth": "Crescimento",
        "bio_eggs": "Grupos de ovo",
        "personal_notes_title": "Notas pessoais (save ativo)",
        "nickname_placeholder": "Apelido pessoal...",
        "notes_placeholder": "Notas de captura, rota, natureza...",
        "save_notes": "Salvar notas",
        "caught_btn": "Capturado (Living Dex)",
        "caught_btn_active": "Capturado ✓",
        "add_to_team_btn": "+ Adicionar à Equipe",
        "no_moves_msg": "Sem golpes registrados em {short_name}. Troque a geração acima.",
        "no_wild_msg": "Não selvagem em {short_name} (evolução, evento ou troca)",
        "no_desc_msg": "Sem descrição enciclopédica disponível.",
        # Backup & Help
        "backup_title": "Backup",
        "backup_hint": "Módulo de Backup do KuroDex — reservado para futuras opções de sincronização.",
        "help_shortcuts_title": "KuroDex — Atalhos de Teclado",
        "help_rules_title": "Regras Históricas por Geração",
        # Compare / Team / Tracker
        "compare_title": "Comparador de Espécies",
        "compare_side_a": "Pokémon A",
        "compare_side_b": "Pokémon B",
        "compare_pick_btn": "Selecionar Pokémon...  ▾",
        "team_title": "Construtor Estratégico de Equipes",
        "tracker_title": "Progresso de Captura",
        # Encyclopedia (Move Dex / Item Dex / Ability Dex / Natures)
        "encyclopedia_title": "Enciclopédia Histórica — {short_name} (Ger {roman})",
        "tab_move_dex": "Move Dex (Golpes)",
        "tab_item_dex": "Item Dex (Itens)",
        "tab_ability_dex": "Ability Dex (Habilidades)",
        "tab_natures": "Tabela de Naturezas",
        "search_move_placeholder": "Buscar golpe por nome ou efeito...",
        "search_item_placeholder": "Buscar item por nome ou efeito...",
        "search_ability_placeholder": "Buscar habilidade por nome ou efeito...",
        "search_nature_placeholder": "Buscar natureza...",
        "cat_all": "Categoria: Todas",
        "item_category_all": "Categoria: Todas",
        "cat_physical": "Físico",
        "cat_special": "Especial",
        "cat_status": "Status",
        "col_category_full": "Categoria",
        "col_power_full": "Poder",
        "col_accuracy_full": "Precisão",
        "col_pp": "PP",
        "col_effect_prio": "% Ef. / Prio",
        "col_item": "Item",
        "col_effect": "Efeito",
        "col_ability": "Habilidade",
        "col_description": "Descrição",
        "col_nature": "Natureza",
        "col_en_showdown": "Inglês (Showdown)",
        "col_stat_up": "Sobe (+10%)",
        "col_stat_down": "Desce (−10%)",
        "nature_filter_up": "Sobe (+10%): Todos",
        "nature_filter_down": "Desce (−10%): Todos",
        "nature_filter_neutral_only": "Apenas neutras",
        "move_select_hint": "Selecione um golpe para ver sua descrição e espécies que o aprendem.",
        "item_select_hint": "Selecione um item para ver seu efeito exato e detalhes.",
        "ability_select_hint": "Selecione uma habilidade para ver quais espécies a possuem na geração ativa.",
        "abilities_gen12_notice": "As habilidades estrearam na Ger III. Mude para Ger III ou superior para consultá-las.",
        "item_meta_category": "Categoria",
        "item_meta_debut": "Estreia",
        "item_meta_fling": "Arremesso",
        "item_meta_cost": "Preço",
        "item_gen_label": "Ger {roman}",
        "move_effect_label": "Mecânica",
        "move_flavor_label": "Descrição oficial",
        "priority_label": "Prioridade {prio}",
        "effect_chance_label": "{chance}% chance",
        "no_items_found": "Nenhum item encontrado com os filtros atuais.",
        "learned_by": "Aprendido em {short_name} por: {preview}{extra}",
        "no_learners": "Nenhuma espécie registrada aprende este golpe em {short_name}.",
        "abilities_inactive_in": "As habilidades não estavam ativas em {short_name}.",
        "species_with_ability": "Espécies com {name}: {preview}{extra}",
        "no_ability_holders": "Nenhuma espécie registrada possui {name} em {short_name}.",
        "no_description_short": "Sem descrição.",
        "more_suffix": " (+{n} mais)",
        "lvl_evo_tip": "Aprendido automaticamente ao evoluir",
        "lvl_relearn_tip": "Golpe inicial / Lembrador de golpes (Nv. 1)",
        "form_prefix": "Forma: {name}{tag}",
        # Compare View
        "compare_header": "Comparador Lado a Lado",
        "compare_swap": "Inverter",
        "compare_diff_title": "Diferenças (A vs B)",
        "compare_tie": "Empate",
        "compare_verdict_lead": "{name} lidera no Total (+{diff}) e vence em {wins} de 6 atributos.",
        "compare_verdict_tie": "Empate exato no Total ({bst}).",
        "compare_pick_title": "Selecionar Pokémon para comparar",
        "compare_pick_tip": "Abrir lista de Pokémon com sprites estilo Nintendo DS",
        "compare_search_gen": "Buscar geração...",
        "compare_gen_item": "Geração: {name}",
        "compare_weak": "Fraquezas",
        "compare_res_imm": "Resistências e Imunidades",
        "compare_no_ab_gen": "Sem habilidades na Ger {roman}",
        "compare_caught_tag": "★ Capturado (Nv. {level})",
        "compare_moves_prefix": "Golpes: {moves}",
        # DS Picker & Evolution Strip
        "picker_title": "Selecionar Pokémon",
        "picker_search_ph": "Buscar por #número, nome, forma ou tipo...",
        "picker_only_caught": "Só meus capturados (com minha build)",
        "picker_include_forms": "Incluir formas (Regionais / Megas / Gigantamax)",
        "evo_none": "Sem linha evolutiva registrada",
        "evo_method_tip": "Método: {detail}",
        "evo_from": "Evolui de {parent}: {detail}",
        "evo_to": "Evolui para {child}: {detail}",
        "evo_multi": "Possui {count} evoluções possíveis (método visível em cada cartão)",
        # Team View
        "team_slot_add": "+ Espaço {slot}\nAdicionar Pokémon",
        "team_remove_tip": "Remover deste espaço",
        "team_nature_ph": "Natureza...",
        "team_item_ph": "Item (opcional, ex. Sobras)",
        "team_move_ph": "Golpe {n}...",
        "team_no_ability": "Sem habilidade",
        "team_hidden_short": " (Oc.)",
        "team_saved_combo": "Equipes salvas...",
        "team_default_name": "Minha Equipe",
        "team_new_name": "Nova Equipe",
        "team_name_ph": "Nome da equipe...",
        "btn_save": "Salvar",
        "btn_clear": "Limpar",
        "btn_delete": "Excluir",
        "btn_suggest": "Sugerir Pokémon",
        "showdown_tip": "Importar / Exportar formato Pokémon Showdown",
        "showdown_title": "Importar / Exportar formato Pokémon Showdown",
        "showdown_hint": "Copie o texto para exportar ao Pokémon Showdown ou cole uma equipe e clique em Importar:",
        "showdown_copy": "Copiar para a área de transferência",
        "showdown_close": "Fechar",
        "showdown_import": "Importar equipe",
        "team_diag_title": "Diagnóstico Estratégico em Tempo Real",
        "team_balance": "Equilíbrio: {score} / 100",
        "team_tab_matrix": "Matriz Defensiva (Habilidades)",
        "team_tab_offense": "Cobertura Ofensiva e Divisão",
        "team_tab_speed": "Verificador de Velocidade (Speed Tiers)",
        "team_tab_recs": "Recomendações Inteligentes",
        "team_offense_empty": "Adicione Pokémon para analisar a cobertura ofensiva e o equilíbrio Físico/Especial.",
        "team_covered_title": "Tipos cobertos com dano supereficaz",
        "team_uncovered_title": "Tipos sem cobertura supereficaz",
        "team_full_cov": "Cobertura total sobre todos os tipos ativos!",
        "team_speed_col_base": "Vel. Base",
        "team_speed_col_eff": "Vel. Efetiva",
        "team_speed_col_ref": "Referência",
        "team_rec_hint": "Clique em «Sugerir Pokémon» para calcular adições ideais segundo as fraquezas e regras da geração ativa.",
        "team_no_recs": "Nenhuma recomendação adicional encontrada.",
        "team_add_btn": "+ Adicionar",
        "team_split_modern": "Divisão Físico/Especial individual (Ger IV+)",
        "team_split_classic": "Regra clássica por tipo elemental (Ger {roman})",
        "team_offense_summary": "{rule}  •  Físicos: {phys}  |  Especiais: {spec}  |  Mistos: {mixed}  •  Cobertura: {cov}/{total} tipos",
        "team_col_weak": "Fraq.",
        "team_col_res": "Res.",
        "team_col_imm": "Imun.",
        "team_full_msg": "A equipe já tem 6 integrantes. Libere um espaço para adicionar mais.",
        "team_added_msg": "{name} adicionado à equipe (espaço {slot}).",
        "team_added_build_msg": "{name} adicionado à equipe (espaço {slot}) com sua configuração salva.",
        "team_need_one_msg": "Adicione pelo menos um Pokémon antes de salvar.",
        "team_saved_msg": "Equipe «{name}» salva localmente.",
        "team_deleted_msg": "Equipe excluída.",
        "team_imported_msg": "Importados {count} integrantes do Showdown.",
        "team_import_warn_title": "Aviso de importação histórica",
        # Tracker View
        "tracker_profile_lbl": "Save / Progresso:",
        "tracker_name_ph": "Nome personalizado (ex. Radical Red, Nuzlocke #2...)",
        "tracker_base_gen_ph": "Geração base...",
        "tracker_base_gen_tip": "Geração base para este save (use Global para HackROMs)",
        "tracker_save_prof": "Salvar perfil",
        "tracker_new_prof": "+ Novo save",
        "tracker_stat_caught": "Capturados",
        "tracker_stat_missing": "Faltando",
        "tracker_stat_shiny": "Brilhante (Shiny)",
        "tracker_stat_pct": "Concluído",
        "tracker_search_ph": "Filtrar por #número, espécie, tipo ou apelido...",
        "tracker_status_all": "Status: Todos",
        "tracker_edit_btn": "Editar ficha →",
        "tracker_back_list": "← Voltar para a lista",
        "tracker_editor_title": "Configuração de Pokémon Capturado",
        "tracker_select_prompt": "Selecione uma espécie",
        "tracker_chk_caught": "Capturado",
        "tracker_form_nick": "Apelido:",
        "tracker_form_level": "Nível:",
        "tracker_form_ability": "Habilidade:",
        "tracker_form_nature": "Natureza:",
        "tracker_form_item": "Item:",
        "tracker_form_move": "Golpe {n}:",
        "tracker_form_notes": "Notas:",
        "tracker_save_cfg": "Salvar configuração",
        "tracker_send_team": "+ Enviar à Equipe",
        "tracker_compare_btn": "Comparar",
        "tracker_col_species": "Espécie",
        "tracker_col_types": "Tipos",
        "tracker_col_caught": "Capt.",
        "tracker_col_shiny": "Shiny",
        "tracker_col_lvl": "Nv.",
        "tracker_col_nature": "Natureza",
        "tracker_col_build": "Build / Apelido",
        "tracker_yes": "Sim",
        "tracker_no": "Não",
        "tracker_undef": "Não definida",
        "tracker_no_ab_gen": "Sem habilidades nesta geração",
        "tracker_item_ph": "Item equipado (ex. Sobras, Orbe da Vida)",
        "tracker_notes_ph": "Rota de captura, IVs/EVs, notas...",
        "tracker_search_nat": "Buscar natureza...",
        "tracker_search_move": "Buscar golpe {n}...",
        "tracker_move_opt": "Golpe {n}...",
        "tracker_custom_prof_default": "Save personalizado {n}",
        # Team Analyzer & Recommender
        "role_phys_wall": "Muralha Física",
        "role_spec_wall": "Muralha Especial",
        "role_bal_tank": "Tanque Equilibrado",
        "role_fast_mixed": "Atacante Misto Rápido",
        "role_mixed": "Atacante Misto",
        "role_fast_phys": "Atacante Físico Rápido",
        "role_bulky_phys": "Lutador Físico (Bulky)",
        "role_phys": "Atacante Físico",
        "role_fast_spec": "Atacante Especial Rápido",
        "role_bulky_spec": "Atacante Especial (Bulky)",
        "role_spec": "Atacante Especial",
        "role_support": "Suporte / Utilidade",
        "alert_crit_weak": "Fraqueza crítica a {type}: {w} integrantes são fracos (resistências/imunidades: {safe}).",
        "alert_no_switchin": "Sem resposta segura contra {type}: {w} fraco(s) e nenhuma resistência ou imunidade na troca.",
        "warn_shared_weak": "Cuidado com {type}: 2 integrantes fracos com apenas {safe} resistência(s).",
        "warn_all_phys": "Desequilíbrio ofensivo: toda a equipe ataca pelo lado Físico (vulnerável a muralhas físicas).",
        "warn_all_spec": "Desequilíbrio ofensivo: toda a equipe ataca pelo lado Especial (vulnerável a muralhas especiais).",
        "speed_your_team": "Sua equipe{nat}",
        "speed_fast_threat": "Ameaça rápida",
        "rec_immunity": "Garante imunidade a {types}{ab}",
        "rec_with_ab": " (com {ab})",
        "rec_resist": "Resiste a fraquezas-chave: {types}",
        "rec_new_cov": "Nova cobertura supereficaz: {types}",
        "rec_bal_phys": "Equilibra a equipe com dano Físico",
        "rec_bal_spec": "Equilibra a equipe com dano Especial",
        "rec_high_speed": "Adiciona alta velocidade (Vel base {spe})",
        "rec_solid_bst": "Bom equilíbrio geral (Total {bst})",
        # Help View
        "help_sc_1": "Focar a busca instantânea (nome, tipo, habilidade ou #número)",
        "help_sc_2": "Alternar entre sprite Normal e Brilhante (Shiny) na ficha técnica",
        "help_sc_3": "Marcar ou desmarcar a espécie ativa como Capturada no seu save",
        "help_sc_4": "Alternar entre Pokédex, Comparador, Equipes, Enciclopédia e Progresso",
        "help_sc_5": "Navegar pela grade de espécies sem usar o mouse",
        "help_sc_arrows": "Setas ↑ ↓ ← →",
        "help_r1_h": "Geração I — Kanto",
        "help_r1_t": "15 tipos (sem Aço, Sombrio nem Fada). Fantasma não afeta Psíquico (0x), Inseto e Venenoso são mutuamente supereficazes (2x), Gelo é neutro contra Fogo, sem habilidades e dano Físico/Especial definido pelo tipo.",
        "help_r2_h": "Geração II–III — Johto e Hoenn",
        "help_r2_t": "Adicionados Aço e Sombrio (Aço resiste a Fantasma e Sombrio). Na Ger III surgem as habilidades (sem habilidades ocultas). A divisão Físico/Especial continua dependendo do tipo elemental.",
        "help_r3_h": "Geração IV–V — Sinnoh e Unova",
        "help_r3_t": "A partir da Ger IV cada golpe possui categoria própria (Físico/Especial/Status). Na Ger V surgem as Habilidades Ocultas. Espécies como Clefairy ainda são tipo Normal.",
        "help_r4_h": "Geração VI–IX — Kalos, Alola, Galar e Paldea",
        "help_r4_t": "Adicionado o tipo Fada, Aço deixa de resistir a Fantasma e Sombrio, ajustes históricos de atributos e habilidades são aplicados (ex.: Gengar perde Levitação na Ger VII), formas regionais e Megaevoluções conforme a geração.",
    },
    "en": {
        # Navigation
        "nav_pokedex": "Pokédex",
        "nav_compare": "Compare",
        "nav_team": "Teams",
        "nav_encyclopedia": "Encyclopedia",
        "nav_tracker": "Capture\nTracker",
        "nav_tracker_short": "Tracker",
        "nav_backup": "Backup",
        "nav_help": "Help",
        "nav_more": "More",
        "nav_language": "Language",
        # Language selector
        "lang_auto": "Auto (Device)",
        "lang_es": "Español",
        "lang_pt_BR": "Português (Brasil)",
        "lang_en": "English",
        "lang_dialog_title": "Language / Idioma",
        "lang_changed_toast": "Language switched to {lang}.",
        # Top bar & filters
        "gen_filter_placeholder": "Filter by generation...",
        "search_placeholder": "Search by #number, name, type or ability... (Ctrl+F)",
        "filter_type1_all": "Type: All",
        "filter_type2_all": "Type 2: All",
        "filter_rarity_all": "Rarity: All",
        "rarity_common": "Common",
        "rarity_legendary": "Legendary",
        "rarity_mythical": "Mythical",
        "rarity_paradox": "Paradox",
        "filter_caught_all": "Caught: All",
        "filter_caught": "Caught",
        "filter_missing": "Missing",
        "filter_shiny": "Shiny",
        "filter_forms_default": "Forms: Base",
        "filter_forms_all": "All Forms",
        "filter_forms_regional": "Regional (Alola/Galar/Hisui/Paldea)",
        "filter_forms_mega": "Mega / Primal Forms",
        "filter_forms_gmax": "Gigantamax / Eternamax",
        "filter_forms_special": "Other Special Forms",
        "clear_filters": "Clear filters",
        "badge_global": "GLOBAL",
        "badge_gen": "GEN {roman}",
        # Pokédex catalog & detail
        "catalog_title": "Species Catalog — {region}",
        "scope_regional": "Regional Dex",
        "scope_national": "National Gen {roman}",
        "scope_only_regional": "Regional Only",
        "counter_species": "{count} species registered",
        "counter_forms": "{count} forms registered",
        "tab_all": "All",
        "back_to_catalog": "← Back to catalog",
        "select_pokemon_prompt": "Select a Pokémon",
        "shiny_normal_btn": "Normal / Shiny",
        "shiny_active_btn": "Shiny",
        "generation_label": "Generation:",
        "single_form_label": "Single form · Latest version (Gen {roman})",
        "total_label": "Total: {bst}",
        "weaknesses_title": "Weaknesses (2x / 4x)",
        "resistances_title": "Resistances (0.5x / 0x)",
        "none_label": "None",
        "no_abilities_gen": "Abilities do not exist in Gen {roman}",
        "ability_primary": "Primary",
        "ability_hidden": "Hidden",
        "tab_moves": "Moves",
        "tab_locations": "Locations",
        "tab_biology": "Biology",
        "method_all": "All",
        "method_level": "Level",
        "method_machine": "TM/HM",
        "method_egg": "Egg",
        "method_tutor": "Tutor",
        "col_lvl": "Lv.",
        "col_move": "Move",
        "col_type": "Type",
        "col_cat": "Cat.",
        "col_pow": "Pow.",
        "col_acc": "Acc.",
        "col_location": "Location",
        "col_method": "Method",
        "col_level": "Level",
        "col_chance": "Rate",
        "bio_height": "Height",
        "bio_weight": "Weight",
        "bio_gender": "Gender",
        "bio_capture": "Catch Rate",
        "bio_growth": "Growth Rate",
        "bio_eggs": "Egg Groups",
        "personal_notes_title": "Personal notes (active playthrough)",
        "nickname_placeholder": "Personal nickname...",
        "notes_placeholder": "Capture notes, route, nature...",
        "save_notes": "Save notes",
        "caught_btn": "Caught (Living Dex)",
        "caught_btn_active": "Caught ✓",
        "add_to_team_btn": "+ Add to Team",
        "no_moves_msg": "No moves recorded in {short_name}. Switch generation above.",
        "no_wild_msg": "Not wild in {short_name} (evolution, event, or trade)",
        "no_desc_msg": "No encyclopedia entry available.",
        # Backup & Help
        "backup_title": "Backup",
        "backup_hint": "KuroDex Backup module — reserved for future sync & backup tools.",
        "help_shortcuts_title": "KuroDex — Keyboard Shortcuts",
        "help_rules_title": "Historical Rules by Generation",
        # Compare / Team / Tracker
        "compare_title": "Species Comparator",
        "compare_side_a": "Pokémon A",
        "compare_side_b": "Pokémon B",
        "compare_pick_btn": "Select Pokémon...  ▾",
        "team_title": "Strategic Team Builder",
        "tracker_title": "Capture Progress",
        # Encyclopedia (Move Dex / Item Dex / Ability Dex / Natures)
        "encyclopedia_title": "Historical Encyclopedia — {short_name} (Gen {roman})",
        "tab_move_dex": "Move Dex (Moves)",
        "tab_item_dex": "Item Dex (Items)",
        "tab_ability_dex": "Ability Dex (Abilities)",
        "tab_natures": "Natures Table",
        "search_move_placeholder": "Search move by name or effect...",
        "search_item_placeholder": "Search item by name or effect...",
        "search_ability_placeholder": "Search ability by name or effect...",
        "search_nature_placeholder": "Search nature...",
        "cat_all": "Category: All",
        "item_category_all": "Category: All",
        "cat_physical": "Physical",
        "cat_special": "Special",
        "cat_status": "Status",
        "col_category_full": "Category",
        "col_power_full": "Power",
        "col_accuracy_full": "Accuracy",
        "col_pp": "PP",
        "col_effect_prio": "Ef. % / Prio",
        "col_item": "Item",
        "col_effect": "Effect",
        "col_ability": "Ability",
        "col_description": "Description",
        "col_nature": "Nature",
        "col_en_showdown": "English (Showdown)",
        "col_stat_up": "Boosts (+10%)",
        "col_stat_down": "Lowers (−10%)",
        "nature_filter_up": "Boosts (+10%): All",
        "nature_filter_down": "Lowers (−10%): All",
        "nature_filter_neutral_only": "Neutral only",
        "move_select_hint": "Select a move to view its description and species that learn it.",
        "item_select_hint": "Select an item to view its exact effect and details.",
        "ability_select_hint": "Select an ability to view which species have it in the active generation.",
        "abilities_gen12_notice": "Abilities debuted in Gen III. Switch to Gen III or later to browse them.",
        "item_meta_category": "Category",
        "item_meta_debut": "Debut",
        "item_meta_fling": "Fling Power",
        "item_meta_cost": "Cost",
        "item_gen_label": "Gen {roman}",
        "move_effect_label": "Mechanics",
        "move_flavor_label": "Official description",
        "priority_label": "Priority {prio}",
        "effect_chance_label": "{chance}% chance",
        "no_items_found": "No items match the current filters.",
        "learned_by": "Learned in {short_name} by: {preview}{extra}",
        "no_learners": "No recorded species learn this move in {short_name}.",
        "abilities_inactive_in": "Abilities were not active in {short_name}.",
        "species_with_ability": "Species with {name}: {preview}{extra}",
        "no_ability_holders": "No recorded species have {name} in {short_name}.",
        "no_description_short": "No description.",
        "more_suffix": " (+{n} more)",
        "lvl_evo_tip": "Learned automatically upon evolving",
        "lvl_relearn_tip": "Starting move / Move Reminder (Lv. 1)",
        "form_prefix": "Form: {name}{tag}",
        # Compare View
        "compare_header": "Side-by-Side Comparator",
        "compare_swap": "Swap",
        "compare_diff_title": "Differences (A vs B)",
        "compare_tie": "Tie",
        "compare_verdict_lead": "{name} leads in Total (+{diff}) and wins {wins} of 6 stats.",
        "compare_verdict_tie": "Exact tie in Total ({bst}).",
        "compare_pick_title": "Select Pokémon to compare",
        "compare_pick_tip": "Open Nintendo DS-style Pokémon list with sprites",
        "compare_search_gen": "Search generation...",
        "compare_gen_item": "Generation: {name}",
        "compare_weak": "Weaknesses",
        "compare_res_imm": "Resistances & Immunities",
        "compare_no_ab_gen": "No abilities in Gen {roman}",
        "compare_caught_tag": "★ Caught (Lv. {level})",
        "compare_moves_prefix": "Moves: {moves}",
        # DS Picker & Evolution Strip
        "picker_title": "Select Pokémon",
        "picker_search_ph": "Search by #number, name, form, or type...",
        "picker_only_caught": "Caught only (with my build)",
        "picker_include_forms": "Include forms (Regional / Mega / Gigantamax)",
        "evo_none": "No evolution chain recorded",
        "evo_method_tip": "Method: {detail}",
        "evo_from": "Evolves from {parent}: {detail}",
        "evo_to": "Evolves into {child}: {detail}",
        "evo_multi": "Has {count} possible evolutions (method shown on each card)",
        # Team View
        "team_slot_add": "+ Slot {slot}\nAdd Pokémon",
        "team_remove_tip": "Remove from this slot",
        "team_nature_ph": "Nature...",
        "team_item_ph": "Item (optional, e.g. Leftovers)",
        "team_move_ph": "Move {n}...",
        "team_no_ability": "No ability",
        "team_hidden_short": " (HA)",
        "team_saved_combo": "Saved teams...",
        "team_default_name": "My Team",
        "team_new_name": "New Team",
        "team_name_ph": "Team name...",
        "btn_save": "Save",
        "btn_clear": "Clear",
        "btn_delete": "Delete",
        "btn_suggest": "Suggest Pokémon",
        "showdown_tip": "Import / Export Pokémon Showdown format",
        "showdown_title": "Import / Export Pokémon Showdown format",
        "showdown_hint": "Copy the text to export to Pokémon Showdown, or paste a team and click Import:",
        "showdown_copy": "Copy to clipboard",
        "showdown_close": "Close",
        "showdown_import": "Import team",
        "team_diag_title": "Real-Time Strategic Diagnostics",
        "team_balance": "Balance: {score} / 100",
        "team_tab_matrix": "Defensive Matrix (Abilities)",
        "team_tab_offense": "Offensive Coverage & Split",
        "team_tab_speed": "Speed Tiers Checker",
        "team_tab_recs": "Smart Recommendations",
        "team_offense_empty": "Add Pokémon to analyze offensive coverage and Physical/Special balance.",
        "team_covered_title": "Types covered with super-effective damage",
        "team_uncovered_title": "Types without super-effective coverage",
        "team_full_cov": "Full coverage across all active types!",
        "team_speed_col_base": "Base Spe",
        "team_speed_col_eff": "Eff. Spe",
        "team_speed_col_ref": "Reference",
        "team_rec_hint": "Click «Suggest Pokémon» to calculate optimal additions based on weaknesses and active generation rules.",
        "team_no_recs": "No additional recommendations found.",
        "team_add_btn": "+ Add",
        "team_split_modern": "Individual Physical/Special split (Gen IV+)",
        "team_split_classic": "Classic type-based split (Gen {roman})",
        "team_offense_summary": "{rule}  •  Physical: {phys}  |  Special: {spec}  |  Mixed: {mixed}  •  Coverage: {cov}/{total} types",
        "team_col_weak": "Weak",
        "team_col_res": "Res.",
        "team_col_imm": "Imm.",
        "team_full_msg": "Team already has 6 members. Free a slot to add more.",
        "team_added_msg": "{name} added to team (slot {slot}).",
        "team_added_build_msg": "{name} added to team (slot {slot}) with saved build.",
        "team_need_one_msg": "Add at least one Pokémon before saving.",
        "team_saved_msg": "Team «{name}» saved locally.",
        "team_deleted_msg": "Team deleted.",
        "team_imported_msg": "Imported {count} members from Showdown.",
        "team_import_warn_title": "Historical import notice",
        # Tracker View
        "tracker_profile_lbl": "Playthrough / Profile:",
        "tracker_name_ph": "Custom name (e.g. Radical Red, Nuzlocke #2...)",
        "tracker_base_gen_ph": "Base generation...",
        "tracker_base_gen_tip": "Base generation for this playthrough (use Global for ROM Hacks)",
        "tracker_save_prof": "Save profile",
        "tracker_new_prof": "+ New profile",
        "tracker_stat_caught": "Caught",
        "tracker_stat_missing": "Missing",
        "tracker_stat_shiny": "Shiny",
        "tracker_stat_pct": "Completed",
        "tracker_search_ph": "Filter by #number, species, type, or nickname...",
        "tracker_status_all": "Status: All",
        "tracker_edit_btn": "Edit build →",
        "tracker_back_list": "← Back to list",
        "tracker_editor_title": "Captured Pokémon Configuration",
        "tracker_select_prompt": "Select a species",
        "tracker_chk_caught": "Caught",
        "tracker_form_nick": "Nickname:",
        "tracker_form_level": "Level:",
        "tracker_form_ability": "Ability:",
        "tracker_form_nature": "Nature:",
        "tracker_form_item": "Item:",
        "tracker_form_move": "Move {n}:",
        "tracker_form_notes": "Notes:",
        "tracker_save_cfg": "Save configuration",
        "tracker_send_team": "+ Send to Team",
        "tracker_compare_btn": "Compare",
        "tracker_col_species": "Species",
        "tracker_col_types": "Types",
        "tracker_col_caught": "Caught",
        "tracker_col_shiny": "Shiny",
        "tracker_col_lvl": "Lv.",
        "tracker_col_nature": "Nature",
        "tracker_col_build": "Build / Nickname",
        "tracker_yes": "Yes",
        "tracker_no": "No",
        "tracker_undef": "Unset",
        "tracker_no_ab_gen": "No abilities in this generation",
        "tracker_item_ph": "Held item (e.g. Leftovers, Life Orb)",
        "tracker_notes_ph": "Catch route, IVs/EVs, notes...",
        "tracker_search_nat": "Search nature...",
        "tracker_search_move": "Search move {n}...",
        "tracker_move_opt": "Move {n}...",
        "tracker_custom_prof_default": "Custom playthrough {n}",
        # Team Analyzer & Recommender
        "role_phys_wall": "Physical Wall",
        "role_spec_wall": "Special Wall",
        "role_bal_tank": "Balanced Tank",
        "role_fast_mixed": "Fast Mixed Attacker",
        "role_mixed": "Mixed Attacker",
        "role_fast_phys": "Fast Physical Attacker",
        "role_bulky_phys": "Bulky Physical Attacker",
        "role_phys": "Physical Attacker",
        "role_fast_spec": "Fast Special Attacker",
        "role_bulky_spec": "Bulky Special Attacker",
        "role_spec": "Special Attacker",
        "role_support": "Support / Utility",
        "alert_crit_weak": "Critical {type} weakness: {w} members weak (resists/immunities: {safe}).",
        "alert_no_switchin": "No safe switch-in against {type}: {w} weak with zero resists or immunities.",
        "warn_shared_weak": "Watch out for {type}: 2 weak members with only {safe} resist(s).",
        "warn_all_phys": "Offensive imbalance: entire team is Physical (vulnerable to physical walls).",
        "warn_all_spec": "Offensive imbalance: entire team is Special (vulnerable to special walls).",
        "speed_your_team": "Your team{nat}",
        "speed_fast_threat": "Fast threat",
        "rec_immunity": "Provides immunity to {types}{ab}",
        "rec_with_ab": " (with {ab})",
        "rec_resist": "Resists key weaknesses: {types}",
        "rec_new_cov": "New super-effective coverage: {types}",
        "rec_bal_phys": "Balances team with Physical damage",
        "rec_bal_spec": "Balances team with Special damage",
        "rec_high_speed": "Adds high speed (Base Spe {spe})",
        "rec_solid_bst": "Solid overall balance (Total {bst})",
        # Help View
        "help_sc_1": "Focus instant search (name, type, ability, or #number)",
        "help_sc_2": "Toggle between Normal and Shiny sprite in the detail panel",
        "help_sc_3": "Mark or unmark the active species as Caught in your playthrough",
        "help_sc_4": "Switch between Pokédex, Comparator, Teams, Encyclopedia, and Tracker",
        "help_sc_5": "Navigate the species grid without using the mouse",
        "help_sc_arrows": "Arrows ↑ ↓ ← →",
        "help_r1_h": "Generation I — Kanto",
        "help_r1_t": "15 types (no Steel, Dark, or Fairy). Ghost does not affect Psychic (0x), Bug and Poison are mutually super-effective (2x), Ice is neutral vs Fire, no abilities, and Physical/Special is determined by type.",
        "help_r2_h": "Generation II–III — Johto & Hoenn",
        "help_r2_t": "Adds Steel and Dark (Steel resists Ghost and Dark). Gen III introduces abilities (no Hidden Abilities). Physical/Special split still depends on elemental type.",
        "help_r3_h": "Generation IV–V — Sinnoh & Unova",
        "help_r3_t": "From Gen IV onward each move has its own category (Physical/Special/Status). Gen V introduces Hidden Abilities. Species like Clefairy are still Normal-type.",
        "help_r4_h": "Generation VI–IX — Kalos, Alola, Galar & Paldea",
        "help_r4_t": "Adds Fairy type, Steel no longer resists Ghost/Dark, historical stat & ability adjustments apply (e.g. Gengar loses Levitate in Gen VII), regional forms and Mega Evolutions per generation.",
    },
}


def tr(key: str, lang: str | None = None, **kwargs: object) -> str:
    """Translate a UI key for the active (or specified) language with optional formatting."""
    code = lang or _ACTIVE_LANGUAGE
    catalog = UI_STRINGS.get(code, UI_STRINGS["es"])
    template = catalog.get(key) or UI_STRINGS["es"].get(key) or key
    if kwargs:
        try:
            return template.format(**kwargs)
        except (KeyError, ValueError):
            return template
    return template
