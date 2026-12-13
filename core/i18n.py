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


def localize_learn_method(method: str, lang: str | None = None) -> str:
    code = lang or _ACTIVE_LANGUAGE
    table = {
        "es": {"level-up": "Nivel", "machine": "MT / MO", "egg": "Huevo", "tutor": "Tutor"},
        "pt_BR": {"level-up": "Nível", "machine": "TM / HM", "egg": "Ovo", "tutor": "Tutor"},
        "en": {"level-up": "Level", "machine": "TM / HM", "egg": "Egg", "tutor": "Tutor"},
    }.get(code, {"level-up": "Nivel", "machine": "MT / MO", "egg": "Huevo", "tutor": "Tutor"})
    return table.get(method, method)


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
        # Encyclopedia (Move Dex / Ability Dex / Natures)
        "encyclopedia_title": "Enciclopedia Histórica — {short_name} (Gen {roman})",
        "tab_move_dex": "Move Dex (Movimientos)",
        "tab_ability_dex": "Ability Dex (Habilidades)",
        "tab_natures": "Tabla de Naturalezas",
        "search_move_placeholder": "Buscar movimiento...",
        "search_ability_placeholder": "Buscar habilidad por nombre o efecto...",
        "cat_all": "Categoría: Todas",
        "cat_physical": "Físico",
        "cat_special": "Especial",
        "cat_status": "Estado",
        "col_category_full": "Categoría",
        "col_power_full": "Potencia",
        "col_accuracy_full": "Precisión",
        "col_pp": "PP",
        "col_ability": "Habilidad",
        "col_description": "Descripción",
        "col_nature": "Naturaleza",
        "col_en_showdown": "Inglés (Showdown)",
        "col_stat_up": "Sube (+10%)",
        "col_stat_down": "Baja (−10%)",
        "move_select_hint": "Selecciona un movimiento para ver su descripción y especies que lo aprenden.",
        "ability_select_hint": "Selecciona una habilidad para ver qué especies la tienen en la entrega activa.",
        "learned_by": "Aprendido en {short_name} por: {preview}{extra}",
        "no_learners": "Ninguna especie registrada aprende este movimiento en {short_name}.",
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
        # Encyclopedia (Move Dex / Ability Dex / Natures)
        "encyclopedia_title": "Enciclopédia Histórica — {short_name} (Ger {roman})",
        "tab_move_dex": "Move Dex (Golpes)",
        "tab_ability_dex": "Ability Dex (Habilidades)",
        "tab_natures": "Tabela de Naturezas",
        "search_move_placeholder": "Buscar golpe...",
        "search_ability_placeholder": "Buscar habilidade por nome ou efeito...",
        "cat_all": "Categoria: Todas",
        "cat_physical": "Físico",
        "cat_special": "Especial",
        "cat_status": "Status",
        "col_category_full": "Categoria",
        "col_power_full": "Poder",
        "col_accuracy_full": "Precisão",
        "col_pp": "PP",
        "col_ability": "Habilidade",
        "col_description": "Descrição",
        "col_nature": "Natureza",
        "col_en_showdown": "Inglês (Showdown)",
        "col_stat_up": "Sobe (+10%)",
        "col_stat_down": "Desce (−10%)",
        "move_select_hint": "Selecione um golpe para ver sua descrição e espécies que o aprendem.",
        "ability_select_hint": "Selecione uma habilidade para ver quais espécies a possuem na geração ativa.",
        "learned_by": "Aprendido em {short_name} por: {preview}{extra}",
        "no_learners": "Nenhuma espécie registrada aprende este golpe em {short_name}.",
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
        # Encyclopedia (Move Dex / Ability Dex / Natures)
        "encyclopedia_title": "Historical Encyclopedia — {short_name} (Gen {roman})",
        "tab_move_dex": "Move Dex (Moves)",
        "tab_ability_dex": "Ability Dex (Abilities)",
        "tab_natures": "Natures Table",
        "search_move_placeholder": "Search move...",
        "search_ability_placeholder": "Search ability by name or effect...",
        "cat_all": "Category: All",
        "cat_physical": "Physical",
        "cat_special": "Special",
        "cat_status": "Status",
        "col_category_full": "Category",
        "col_power_full": "Power",
        "col_accuracy_full": "Accuracy",
        "col_pp": "PP",
        "col_ability": "Ability",
        "col_description": "Description",
        "col_nature": "Nature",
        "col_en_showdown": "English (Showdown)",
        "col_stat_up": "Boosts (+10%)",
        "col_stat_down": "Lowers (−10%)",
        "move_select_hint": "Select a move to view its description and species that learn it.",
        "ability_select_hint": "Select an ability to view which species have it in the active generation.",
        "learned_by": "Learned in {short_name} by: {preview}{extra}",
        "no_learners": "No recorded species learn this move in {short_name}.",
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
