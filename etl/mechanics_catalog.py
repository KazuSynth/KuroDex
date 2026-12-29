"""Curated ES / PT-BR / EN mechanics catalog & PokéAPI prose sanitizer for KuroDex ETL v2.

Provides exact percentages, multipliers, and clean localized mechanics text for:
- Items (competitive held items, berries, Poké Balls, mints, vitamins, power items, evolution items)
- Moves (synthesized from move_meta.csv, move_meta_stat_changes.csv, move_targets.csv + curated rules)
- Abilities (curated competitive percentages/multipliers + sanitized ability_prose / modern flavor text)
"""

from __future__ import annotations

import re
from typing import Any

# ---------------------------------------------------------------------------
# 1. PokéAPI Prose Sanitizer
# ---------------------------------------------------------------------------

_VEEKUN_LINK_RE = re.compile(r"\[([^\]]+)\]\{[^}]+\}")
_VEEKUN_EMPTY_LINK_RE = re.compile(r"\[\]\{[^:]+:([^}]+)\}")
_EFFECT_CHANCE_PCT_RE = re.compile(r"\$effect_chance\s*%")
_EFFECT_CHANCE_RAW_RE = re.compile(r"\$effect_chance")
_HAS_CHANCE_EN_RE = re.compile(r"\b(Has a|has a)\s+chance\s+(to|of)\b")
_XXX_RE = re.compile(r"\bXXX\b", re.IGNORECASE)


def _sanitize_pokeapi_prose(text: str, effect_chance: int | None = None) -> str:
    """Clean PokéAPI/Veekun prose tokens without ever leaking $effect_chance, links, or XXX."""
    if not text:
        return ""
    cleaned = re.sub(r"[\r\n\f\t]+", " ", text)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    if not cleaned:
        return ""
    if "xxx new effect" in cleaned.lower() or _XXX_RE.search(cleaned):
        return ""

    # Strip Veekun markdown-style links: [text]{type:slug} -> text
    cleaned = _VEEKUN_LINK_RE.sub(r"\1", cleaned)
    cleaned = _VEEKUN_EMPTY_LINK_RE.sub(
        lambda m: m.group(1).replace("-", " "),
        cleaned,
    )

    # Replace $effect_chance% / $effect_chance cleanly
    if effect_chance is not None and effect_chance > 0:
        cleaned = _EFFECT_CHANCE_PCT_RE.sub(f"{effect_chance}%", cleaned)
        cleaned = _EFFECT_CHANCE_RAW_RE.sub(str(effect_chance), cleaned)
        if "%" not in cleaned and _HAS_CHANCE_EN_RE.search(cleaned):
            cleaned = _HAS_CHANCE_EN_RE.sub(
                lambda m: f"{m.group(1)} {effect_chance}% chance {m.group(2)}",
                cleaned,
                count=1,
            )
    else:
        cleaned = _EFFECT_CHANCE_PCT_RE.sub("", cleaned)
        cleaned = _EFFECT_CHANCE_RAW_RE.sub("", cleaned)

    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    cleaned = re.sub(r"\s+([.,;:])", r"\1", cleaned)
    return cleaned.strip()


sanitize_pokeapi_prose = _sanitize_pokeapi_prose


# ---------------------------------------------------------------------------
# 2. Item Categories & Filtering
# ---------------------------------------------------------------------------

ITEM_CATEGORY_MAP: dict[str, set[int]] = {
    "held_battle": {12, 13, 15, 17, 18, 19, 42, 44, 45, 46, 52},
    "berries": {2, 3, 4, 5, 6, 7, 48},
    "evolution": {10},
    "medicine": {1, 26, 27, 28, 29, 30, 50},
    "balls": {33, 34, 39},
    "training": {11, 14, 16, 35, 38},
}

ITEM_CATEGORY_BY_ID: dict[int, str] = {
    cid: key for key, cids in ITEM_CATEGORY_MAP.items() for cid in cids
}


def resolve_item_category(item_id: int, identifier: str, category_id: int) -> str | None:
    """Map PokéAPI item to one of 6 useful category keys, or None to exclude."""
    ckey = ITEM_CATEGORY_BY_ID.get(category_id)
    if ckey is None:
        return None
    if "--bag" in identifier or "--held" in identifier:
        return None
    if 2219 <= item_id <= 2229:
        return None
    if ckey == "balls" and identifier.startswith("la"):
        return None
    if ckey == "held_battle" and item_id >= 2233:
        return None
    return ckey


# ---------------------------------------------------------------------------
# 3. Type / Stat Naming Helpers (ES / PT-BR / EN)
# ---------------------------------------------------------------------------

_TYPE_NAMES: dict[str, tuple[str, str, str]] = {
    "normal": ("Normal", "Normal", "Normal"),
    "fire": ("Fuego", "Fogo", "Fire"),
    "water": ("Agua", "Água", "Water"),
    "electric": ("Eléctrico", "Elétrico", "Electric"),
    "grass": ("Planta", "Planta", "Grass"),
    "ice": ("Hielo", "Gelo", "Ice"),
    "fighting": ("Lucha", "Lutador", "Fighting"),
    "poison": ("Veneno", "Venenoso", "Poison"),
    "ground": ("Tierra", "Terrestre", "Ground"),
    "flying": ("Volador", "Voador", "Flying"),
    "psychic": ("Psíquico", "Psíquico", "Psychic"),
    "bug": ("Bicho", "Inseto", "Bug"),
    "rock": ("Roca", "Pedra", "Rock"),
    "ghost": ("Fantasma", "Fantasma", "Ghost"),
    "dragon": ("Dragón", "Dragão", "Dragon"),
    "dark": ("Siniestro", "Sombrio", "Dark"),
    "steel": ("Acero", "Aço", "Steel"),
    "fairy": ("Hada", "Fada", "Fairy"),
}

_STAT_NAMES_ES = {
    1: "PS", 2: "Ataque", 3: "Defensa", 4: "Atq. Esp.",
    5: "Def. Esp.", 6: "Velocidad", 7: "Precisión", 8: "Evasión",
}
_STAT_NAMES_PT = {
    1: "PS", 2: "Ataque", 3: "Defesa", 4: "Atq. Esp.",
    5: "Def. Esp.", 6: "Velocidade", 7: "Precisão", 8: "Evasão",
}
_STAT_NAMES_EN = {
    1: "HP", 2: "Attack", 3: "Defense", 4: "Sp. Atk",
    5: "Sp. Def", 6: "Speed", 7: "Accuracy", 8: "Evasion",
}

_STAT_SHORT_TUPLE: dict[str, tuple[str, str, str]] = {
    "hp": ("PS", "PS", "HP"),
    "atk": ("Ataque", "Ataque", "Attack"),
    "def": ("Defensa", "Defesa", "Defense"),
    "spa": ("Atq. Esp.", "Atq. Esp.", "Sp. Atk"),
    "spd": ("Def. Esp.", "Def. Esp.", "Sp. Def"),
    "spe": ("Velocidad", "Velocidade", "Speed"),
}


# ---------------------------------------------------------------------------
# 4. Curated Items Catalog (ES, PT-BR, EN) + Systematic Family Generators
# ---------------------------------------------------------------------------

# identifier -> (effect_es, effect_pt_br, effect_en)
ITEM_EFFECTS_CURATED: dict[str, tuple[str, str, str]] = {
    # --- Core competitive held items ---
    "quick-claw": (
        "20% de probabilidad de atacar primero dentro de su rango de prioridad.",
        "20% de chance de agir primeiro dentro da sua faixa de prioridade.",
        "20% chance to move first within the same priority bracket.",
    ),
    "leftovers": (
        "Recupera 1/16 (6.25%) de los PS máx. al final de cada turno.",
        "Recupera 1/16 (6.25%) dos PS máx. ao final de cada turno.",
        "Restores 1/16 (6.25%) of max HP at the end of each turn.",
    ),
    "black-sludge": (
        "Recupera 1/16 (6.25%) de PS por turno si es tipo Veneno; resta 1/8 (12.5%) de PS al resto.",
        "Recupera 1/16 (6.25%) de PS por turno se for tipo Venenoso; perde 1/8 (12.5%) de PS nos demais.",
        "Restores 1/16 (6.25%) max HP per turn for Poison types; drains 1/8 (12.5%) max HP from others.",
    ),
    "life-orb": (
        "+30% (1.3×) al daño de los ataques; el portador pierde 10% de sus PS máx. tras atacar.",
        "+30% (1.3×) no dano dos golpes; o portador perde 10% dos PS máx. ao atacar.",
        "Boosts move damage by +30% (1.3×), but holder loses 10% max HP after each attack.",
    ),
    "choice-band": (
        "+50% (1.5×) al Ataque físico, pero bloquea al portador en el primer movimiento que use.",
        "+50% (1.5×) no Ataque físico, mas trava o portador no primeiro golpe usado.",
        "Boosts Attack by +50% (1.5×), but locks the holder into its first selected move.",
    ),
    "choice-specs": (
        "+50% (1.5×) al Ataque Especial, pero bloquea al portador en el primer movimiento que use.",
        "+50% (1.5×) no Ataque Especial, mas trava o portador no primeiro golpe usado.",
        "Boosts Sp. Atk by +50% (1.5×), but locks the holder into its first selected move.",
    ),
    "choice-scarf": (
        "+50% (1.5×) a la Velocidad, pero bloquea al portador en el primer movimiento que use.",
        "+50% (1.5×) na Velocidade, mas trava o portador no primeiro golpe usado.",
        "Boosts Speed by +50% (1.5×), but locks the holder into its first selected move.",
    ),
    "assault-vest": (
        "+50% (1.5×) a la Defensa Especial, pero impide usar movimientos de Estado.",
        "+50% (1.5×) na Defesa Especial, mas impede o uso de golpes de Status.",
        "Boosts Sp. Def by +50% (1.5×), but prevents using Status moves.",
    ),
    "eviolite": (
        "+50% (1.5×) a la Defensa y Defensa Especial si el portador aún puede evolucionar.",
        "+50% (1.5×) na Defesa e Defesa Especial se o portador ainda puder evoluir.",
        "Boosts Defense and Sp. Def by +50% (1.5×) if the holder can still evolve.",
    ),
    "heavy-duty-boots": (
        "Otorga inmunidad total a las trampas de entrada (Trampa Rocas, Púas, Púas Tóxicas y Red Viscosa).",
        "Concede imunidade total a armadilhas de entrada (Stealth Rock, Spikes, Toxic Spikes e Sticky Web).",
        "Grants full immunity to entry hazards (Stealth Rock, Spikes, Toxic Spikes, Sticky Web).",
    ),
    "focus-sash": (
        "100% de probabilidad de sobrevivir con 1 PS a un golpe letal si tiene los PS al 100% (un uso).",
        "100% de chance de sobreviver com 1 PS a um golpe letal estando com 100% de PS (uso único).",
        "100% chance to survive a lethal hit with 1 HP when at 100% HP (single use).",
    ),
    "focus-band": (
        "10% de probabilidad de resistir un golpe que debilitaría al portador, dejándolo con 1 PS.",
        "10% de chance de sobreviver a um golpe que nocautearia o portador, ficando com 1 PS.",
        "10% chance to endure a hit that would KO the holder, leaving it with 1 HP.",
    ),
    "kings-rock": (
        "Añade 10% de probabilidad de hacer retroceder al rival en ataques que no tienen retroceso propio.",
        "Adiciona 10% de chance de fazer o alvo recuar em golpes sem chance própria de recuo.",
        "Adds a 10% flinch chance to damaging moves that do not already have a flinch chance.",
    ),
    "razor-fang": (
        "Añade 10% de probabilidad de hacer retroceder al rival en ataques que no tienen retroceso propio.",
        "Adiciona 10% de chance de fazer o alvo recuar em golpes sem chance própria de recuo.",
        "Adds a 10% flinch chance to damaging moves that do not already have a flinch chance.",
    ),
    "expert-belt": (
        "+20% (1.2×) de daño a los movimientos supereficaces.",
        "+20% (1.2×) de dano em golpes supereficazes.",
        "Boosts super-effective moves by +20% (1.2×).",
    ),
    "muscle-band": (
        "+10% (1.1×) de potencia a todos los movimientos físicos.",
        "+10% (1.1×) de poder em todos os golpes físicos.",
        "Boosts Physical move power by +10% (1.1×).",
    ),
    "wise-glasses": (
        "+10% (1.1×) de potencia a todos los movimientos especiales.",
        "+10% (1.1×) de poder em todos os golpes especiais.",
        "Boosts Special move power by +10% (1.1×).",
    ),
    "rocky-helmet": (
        "Inflige 1/6 (16.6%) de los PS máx. del atacante cada vez que recibe un movimiento de contacto.",
        "Causa 1/6 (16.6%) dos PS máx. do atacante sempre que sofrer um golpe de contato.",
        "Deals 1/6 (16.6%) of the attacker's max HP whenever hit by a contact move.",
    ),
    "weakness-policy": (
        "Al recibir un ataque supereficaz, sube +2 el Ataque y +2 el Ataque Especial (un uso).",
        "Ao sofrer um golpe supereficaz, aumenta +2 Ataque e +2 Ataque Especial (uso único).",
        "Raises Attack by +2 and Sp. Atk by +2 when hit by a super-effective move (single use).",
    ),
    "booster-energy": (
        "Activa Paleosíntesis o Carga Cuark sin clima/campo (+30% en el stat más alto o +50% en Vel; un uso).",
        "Ativa Protosynthesis ou Quark Drive sem clima/terreno (+30% no maior atributo ou +50% em Vel; uso único).",
        "Activates Protosynthesis or Quark Drive (+30% to highest stat, or +50% to Speed; single use).",
    ),
    "loaded-dice": (
        "Los ataques de 2–5 golpes aciertan siempre 4–5 golpes; mejora la consistencia de golpes múltiples.",
        "Golpes de 2–5 acertos acertam sempre 4–5 golpes; aumenta a consistência de ataques múltiplos.",
        "Multi-hit moves (2–5 hits) always strike 4–5 times; improves multi-hit reliability.",
    ),
    "covert-cloak": (
        "Protege al portador de los efectos secundarios de los ataques rivales (retroceso, estados, bajadas).",
        "Protege o portador dos efeitos secundários de golpes inimigos (recuo, status, quedas de atributo).",
        "Protects the holder from secondary effects of opposing attacks (flinch, status, stat drops).",
    ),
    "clear-amulet": (
        "Evita que los rivales bajen las estadísticas del portador con movimientos o habilidades (ej. Intimidación).",
        "Impede que rivais reduzam os atributos do portador com golpes ou habilidades (ex. Intimidação).",
        "Prevents opposing moves and abilities (e.g. Intimidate) from lowering the holder's stats.",
    ),
    "wide-lens": (
        "+10% (1.1×) a la precisión de los movimientos del portador.",
        "+10% (1.1×) na precisão dos golpes do portador.",
        "Boosts the accuracy of the holder's moves by +10% (1.1×).",
    ),
    "zoom-lens": (
        "+20% (1.2×) a la precisión si el portador actúa después del objetivo en ese turno.",
        "+20% (1.2×) na precisão se o portador agir depois do alvo no turno.",
        "Boosts accuracy by +20% (1.2×) if the holder moves after the target.",
    ),
    "bright-powder": (
        "Reduce en -10% (0.9×) la precisión de los ataques rivales dirigidos al portador.",
        "Reduz em -10% (0.9×) a precisão dos golpes inimigos contra o portador.",
        "Reduces the accuracy of opposing moves targeting the holder by -10% (0.9×).",
    ),
    "lax-incense": (
        "Reduce en -10% (0.9×) la precisión de los ataques rivales dirigidos al portador.",
        "Reduz em -10% (0.9×) a precisão dos golpes inimigos contra o portador.",
        "Reduces the accuracy of opposing moves targeting the holder by -10% (0.9×).",
    ),
    "light-clay": (
        "Extiende la duración de Reflejo, Pantalla de Luz y Velo Aurora de 5 a 8 turnos.",
        "Prolonga a duração de Reflect, Light Screen e Aurora Veil de 5 para 8 turnos.",
        "Extends the duration of Reflect, Light Screen, and Aurora Veil from 5 to 8 turns.",
    ),
    "heat-rock": (
        "Extiende la duración del sol (Día Soleado / Sequía) de 5 a 8 turnos.",
        "Prolonga a duração do sol intenso (Sunny Day / Drought) de 5 para 8 turnos.",
        "Extends harsh sunlight (Sunny Day / Drought) from 5 to 8 turns.",
    ),
    "damp-rock": (
        "Extiende la duración de la lluvia (Danza Lluvia / Llovizna) de 5 a 8 turnos.",
        "Prolonga a duração da chuva (Rain Dance / Drizzle) de 5 para 8 turnos.",
        "Extends rain (Rain Dance / Drizzle) from 5 to 8 turns.",
    ),
    "smooth-rock": (
        "Extiende la duración de la tormenta de arena (Tormenta Arena / Chorro Arena) de 5 a 8 turnos.",
        "Prolonga a duração da tempestade de areia (Sandstorm / Sand Stream) de 5 para 8 turnos.",
        "Extends sandstorm (Sandstorm / Sand Stream) from 5 to 8 turns.",
    ),
    "icy-rock": (
        "Extiende la duración de la nieve o granizo (Paisaje Nevado / Nevada) de 5 a 8 turnos.",
        "Prolonga a duração da neve/granizo (Snowscape / Snow Warning) de 5 para 8 turnos.",
        "Extends snow or hail (Snowscape / Snow Warning) from 5 to 8 turns.",
    ),
    "terrain-extender": (
        "Extiende la duración de los Campos (Eléctrico, Hierba, Niebla, Psíquico) de 5 a 8 turnos.",
        "Prolonga a duração dos Terrenos (Elétrico, Gramado, Nebuloso, Psíquico) de 5 para 8 turnos.",
        "Extends Terrain duration (Electric, Grassy, Misty, Psychic) from 5 to 8 turns.",
    ),
    "scope-lens": (
        "Aumenta en +1 nivel la probabilidad de golpe crítico.",
        "Aumenta em +1 estágio a taxa de acerto crítico.",
        "Raises the holder's critical-hit ratio by +1 stage.",
    ),
    "razor-claw": (
        "Aumenta en +1 nivel la probabilidad de golpe crítico (evoluciona a Sneasel de noche).",
        "Aumenta em +1 estágio a taxa de acerto crítico (evolui Sneasel à noite).",
        "Raises critical-hit ratio by +1 stage (evolves Sneasel when leveling up at night).",
    ),
    "shell-bell": (
        "Recupera 1/8 (12.5%) del daño infligido al objetivo tras cada ataque.",
        "Recupera 1/8 (12.5%) do dano causado ao alvo após cada golpe.",
        "Restores HP equal to 1/8 (12.5%) of the damage dealt by an attack.",
    ),
    "big-root": (
        "Aumenta +30% (1.3×) los PS recuperados por movimientos de drenaje (Gigadrenado, Drenadoras, etc.).",
        "Aumenta +30% (1.3×) os PS recuperados por golpes de drenagem (Giga Drain, Leech Seed, etc.).",
        "Increases HP restored by draining moves (Giga Drain, Leech Seed, etc.) by +30% (1.3×).",
    ),
    "metronome": (
        "+20% de daño acumulativo por cada uso consecutivo del mismo ataque (hasta +100% / 2×).",
        "+20% de dano cumulativo a cada uso consecutivo do mesmo golpe (até +100% / 2×).",
        "Boosts damage by +20% per consecutive use of the same move (up to +100% / 2×).",
    ),
    "air-balloon": (
        "Concede inmunidad a movimientos de tipo Tierra; estalla al recibir cualquier ataque directo.",
        "Concede imunidade a golpes tipo Terrestre; estoura ao sofrer qualquer dano direto.",
        "Grants immunity to Ground moves; pops when the holder takes direct damage.",
    ),
    "white-herb": (
        "Restaura todas las estadísticas reducidas del portador al instante (un uso).",
        "Restaura todos os atributos reduzidos do portador instantaneamente (uso único).",
        "Restores all lowered stats of the holder immediately (single use).",
    ),
    "mental-herb": (
        "Cura Enamoramiento, Mofa, Otra Vez, Tormento, Anulación y Anticura una vez (un uso).",
        "Cura Paixão, Taunt, Encore, Torment, Disable e Heal Block uma vez (uso único).",
        "Cures Infatuation, Taunt, Encore, Torment, Disable, and Heal Block once (single use).",
    ),
    "power-herb": (
        "Permite ejecutar en 1 solo turno movimientos que requieren carga previa (un uso).",
        "Permite executar em 1 único turno golpes que exigem turno de carga (uso único).",
        "Lets two-turn charging moves execute immediately in 1 turn (single use).",
    ),
    "mirror-herb": (
        "Copia los aumentos de estadísticas que reciba un rival una vez (un uso).",
        "Copia os aumentos de atributo recebidos por um oponente uma vez (uso único).",
        "Copies stat boosts gained by an opposing Pokémon once (single use).",
    ),
    "throat-spray": (
        "Sube +1 el Ataque Especial tras usar un movimiento de sonido (un uso).",
        "Aumenta +1 o Ataque Especial após usar um golpe sonoro (uso único).",
        "Raises Sp. Atk by +1 stage after using a sound-based move (single use).",
    ),
    "eject-button": (
        "Si recibe un ataque, obliga al portador a cambiar por un aliado inmediatamente (un uso).",
        "Ao sofrer um golpe, troca o portador imediatamente por um aliado (uso único).",
        "Switches the holder out immediately after taking a hit (single use).",
    ),
    "eject-pack": (
        "Si alguna estadística del portador baja, lo cambia automáticamente por un aliado (un uso).",
        "Se algum atributo do portador cair, troca-o automaticamente por um aliado (uso único).",
        "Forces the holder to switch out immediately whenever any of its stats are lowered (single use).",
    ),
    "red-card": (
        "Al recibir daño, obliga al atacante a ser reemplazado por un compañero aleatorio (un uso).",
        "Ao sofrer dano, força o atacante a trocar por um aliado aleatório (uso único).",
        "Forces the attacker to switch to a random ally after dealing damage (single use).",
    ),
    "shed-shell": (
        "Permite cambiar o huir incluso bajo efectos de atrapamiento (Trampa Arena, Sombratrampa, etc.).",
        "Permite trocar ou fugir mesmo sob efeitos de aprisionamento (Arena Trap, Shadow Tag, etc.).",
        "Allows switching out even when trapped by moves or abilities (Shadow Tag, Arena Trap, etc.).",
    ),
    "safety-goggles": (
        "Protege del daño climático (arena/granizo) y otorga inmunidad a movimientos de polvo y esporas.",
        "Protege contra dano climático (areia/granizo) e concede imunidade a golpes de pó e esporos.",
        "Blocks weather damage and grants immunity to powder and spore moves (e.g. Spore, Sleep Powder).",
    ),
    "protective-pads": (
        "Evita los efectos por contacto al atacar (Casco Dentado, Piel Tosca, Cuerpo Llama, etc.).",
        "Evita efeitos de contato ao atacar (Rocky Helmet, Rough Skin, Flame Body, etc.).",
        "Protects the holder from contact-triggered effects when attacking (Rocky Helmet, Static, etc.).",
    ),
    "ability-shield": (
        "Impide que la habilidad del portador sea cambiada, suprimida o ignorada.",
        "Impede que a habilidade do portador seja trocada, suprimida ou ignorada.",
        "Prevents the holder's Ability from being changed, suppressed, or ignored.",
    ),
    "punching-glove": (
        "+10% (1.1×) de potencia a movimientos de puño y evita que hagan contacto.",
        "+10% (1.1×) de poder em golpes de soco e impede que façam contato.",
        "Boosts punching moves by +10% (1.1×) and prevents them from making contact.",
    ),
    "flame-orb": (
        "Quema al portador al final del turno (útil con Agallas, Escama Especial o Truco).",
        "Queima o portador ao final do turno (útil com Guts, Marvel Scale ou Trick).",
        "Burns the holder at the end of the turn (synergizes with Guts, Marvel Scale, or Trick).",
    ),
    "toxic-orb": (
        "Envenena gravemente al portador al final del turno (útil con Antídoto o Ímpetu Tóxico).",
        "Envenena gravemente o portador ao final do turno (útil com Poison Heal ou Toxic Boost).",
        "Badly poisons the holder at the end of the turn (synergizes with Poison Heal or Toxic Boost).",
    ),
    "iron-ball": (
        "Reduce la Velocidad a la mitad (-50%) y hace vulnerable al tipo Tierra (anula Volador/Levitación).",
        "Reduz a Velocidade pela metade (-50%) e torna vulnerável a Terrestre (anula Voador/Levitação).",
        "Halves Speed (-50%) and grounds the holder, making Flying/Levitate Pokémon hit by Ground.",
    ),
    "lagging-tail": (
        "Hace que el portador actúe siempre al final dentro de su rango de prioridad.",
        "Faz o portador agir sempre por último dentro da sua faixa de prioridade.",
        "Makes the holder always move last within its priority bracket.",
    ),
    "full-incense": (
        "Hace que el portador actúe siempre al final dentro de su rango de prioridad.",
        "Faz o portador agir sempre por último dentro da sua faixa de prioridade.",
        "Makes the holder always move last within its priority bracket.",
    ),
    "sticky-barb": (
        "Resta 1/8 (12.5%) de PS cada turno; se transfiere al atacante si hace contacto sin objeto.",
        "Perde 1/8 (12.5%) de PS por turno; transfere-se ao atacante ao sofrer contato sem item.",
        "Drains 1/8 (12.5%) max HP each turn; transfers to an itemless attacker on contact.",
    ),
    "ring-target": (
        "Anula las inmunidades de tipo del portador (ej. Fantasma recibe Normal/Lucha).",
        "Anula as imunidades de tipo do portador (ex. Fantasma sofre golpes Normal/Lutador).",
        "Negates the holder's type-based immunities (e.g. Ghost can be hit by Normal/Fighting).",
    ),
    "float-stone": (
        "Reduce a la mitad (-50%) el peso del portador (reduce daño de Patada Baja y Hierba Lazo).",
        "Reduz o peso do portador pela metade (-50%) (reduz dano de Low Kick e Grass Knot).",
        "Halves the holder's weight (-50%), reducing damage from Low Kick and Grass Knot.",
    ),
    "binding-band": (
        "Aumenta el daño residual de ataques trampa (Giro Fuego, Torbellino, etc.) de 1/8 a 1/6 (16.6%) PS.",
        "Aumenta o dano residual de golpes de aprisionamento de 1/8 para 1/6 (16.6%) dos PS máx.",
        "Increases residual damage of partial-trapping moves (Fire Spin, Whirlpool, etc.) from 1/8 to 1/6 (16.6%) HP.",
    ),
    "grip-claw": (
        "Hace que los ataques trampa (Giro Fuego, Constricción, etc.) duren siempre 7 turnos.",
        "Faz golpes de aprisionamento (Fire Spin, Wrap, etc.) durarem sempre 7 turnos.",
        "Extends partial-trapping moves (Fire Spin, Wrap, etc.) to always last 7 turns.",
    ),
    "blunder-policy": (
        "Si un movimiento del portador falla por precisión, sube +2 la Velocidad (un uso).",
        "Se um golpe do portador errar por precisão, aumenta +2 a Velocidade (uso único).",
        "Raises Speed by +2 stages if the holder's move misses due to accuracy (single use).",
    ),
    "room-service": (
        "Reduce -1 la Velocidad del portador cuando se activa Espacio Raro (un uso).",
        "Reduz -1 a Velocidade do portador quando Trick Room é ativado (uso único).",
        "Lowers the holder's Speed by -1 stage when Trick Room is active (single use).",
    ),
    "utility-umbrella": (
        "Anula los efectos del sol y la lluvia sobre el portador (daño, precisión y habilidades climáticas).",
        "Anula os efeitos de sol intenso e chuva sobre o portador (dano, precisão e habilidades climáticas).",
        "Negates the effects of harsh sunlight and rain on the holder.",
    ),
    "adrenaline-orb": (
        "Sube +1 la Velocidad si el portador recibe Intimidación (un uso).",
        "Aumenta +1 a Velocidade se o portador for afetado por Intimidação (uso único).",
        "Raises Speed by +1 stage when affected by Intimidate (single use).",
    ),
    "destiny-knot": (
        "En combate comparte el enamoramiento; en crianza hereda 5 de los 12 IVs de los padres.",
        "Em batalha compartilha paixão; na criação transmite 5 dos 12 IVs dos pais.",
        "Shares infatuation in battle; passes down 5 of 12 IVs from parents when breeding.",
    ),
    "smoke-ball": (
        "Garantiza 100% de éxito al huir de combates contra Pokémon salvajes.",
        "Garante 100% de sucesso ao fugir de batalhas contra Pokémon selvagens.",
        "Guarantees 100% escape from wild Pokémon battles.",
    ),
    "light-ball": (
        "Duplica (2×) el Ataque y el Ataque Especial si lo lleva Pikachu.",
        "Dobra (2×) o Ataque e o Ataque Especial quando equipado em Pikachu.",
        "Doubles (2×) both Attack and Sp. Atk when held by Pikachu.",
    ),
    "thick-club": (
        "Duplica (2×) el Ataque si lo llevan Cubone o Marowak.",
        "Dobra (2×) o Ataque quando equipado em Cubone ou Marowak.",
        "Doubles (2×) Attack when held by Cubone or Marowak.",
    ),
    "deep-sea-tooth": (
        "Duplica (2×) el Ataque Especial de Clamperl (lo evoluciona a Huntail al intercambiar).",
        "Dobra (2×) o Ataque Especial de Clamperl (evolui para Huntail por troca).",
        "Doubles (2×) Clamperl's Sp. Atk (evolves Clamperl into Huntail when traded).",
    ),
    "deep-sea-scale": (
        "Duplica (2×) la Defensa Especial de Clamperl (lo evoluciona a Gorebyss al intercambiar).",
        "Dobra (2×) a Defesa Especial de Clamperl (evolui para Gorebyss por troca).",
        "Doubles (2×) Clamperl's Sp. Def (evolves Clamperl into Gorebyss when traded).",
    ),
    "soul-dew": (
        "+20% (1.2×) a ataques de tipo Psíquico y Dragón si lo llevan Latios o Latias.",
        "+20% (1.2×) em golpes tipo Psíquico e Dragão quando equipado em Latios ou Latias.",
        "Boosts Psychic and Dragon moves by +20% (1.2×) when held by Latios or Latias.",
    ),
    "adamant-orb": (
        "+20% (1.2×) a ataques de tipo Acero y Dragón si lo lleva Dialga.",
        "+20% (1.2×) em golpes tipo Aço e Dragão quando equipado em Dialga.",
        "Boosts Steel and Dragon moves by +20% (1.2×) when held by Dialga.",
    ),
    "lustrous-orb": (
        "+20% (1.2×) a ataques de tipo Agua y Dragón si lo lleva Palkia.",
        "+20% (1.2×) em golpes tipo Água e Dragão quando equipado em Palkia.",
        "Boosts Water and Dragon moves by +20% (1.2×) when held by Palkia.",
    ),
    "griseous-orb": (
        "+20% (1.2×) a ataques de tipo Fantasma y Dragón de Giratina (cambia a Forma Origen en Gen IV–VIII).",
        "+20% (1.2×) em golpes Fantasma e Dragão de Giratina (muda para Forma Origem em Ger IV–VIII).",
        "Boosts Ghost and Dragon moves by +20% (1.2×) when held by Giratina.",
    ),
    "rusted-sword": (
        "Transforma a Zacian en Espada Suprema en combate y cambia Cabeza de Hierro por Tajo Supremo.",
        "Transforma Zacian em Espada Coroada em batalha e converte Iron Head em Behemoth Blade.",
        "Changes Zacian to Crowned Sword in battle and turns Iron Head into Behemoth Blade.",
    ),
    "rusted-shield": (
        "Transforma a Zamazenta en Escudo Supremo en combate y cambia Cabeza de Hierro por Embate Supremo.",
        "Transforma Zamazenta em Escudo Coroado em batalha e converte Iron Head em Behemoth Bash.",
        "Changes Zamazenta to Crowned Shield in battle and turns Iron Head into Behemoth Bash.",
    ),
    "wellspring-mask": (
        "Otorga a Ogerpon forma Fuente (Planta/Agua) y +20% (1.2×) al daño de sus ataques.",
        "Concede a Ogerpon a forma Fonte (Planta/Água) e +20% (1.2×) de dano em seus golpes.",
        "Changes Ogerpon to Wellspring Mask (Grass/Water) and boosts its attacks by +20% (1.2×).",
    ),
    "hearthflame-mask": (
        "Otorga a Ogerpon forma Horno (Planta/Fuego) y +20% (1.2×) al daño de sus ataques.",
        "Concede a Ogerpon a forma Fornalha (Planta/Fogo) e +20% (1.2×) de dano em seus golpes.",
        "Changes Ogerpon to Hearthflame Mask (Grass/Fire) and boosts its attacks by +20% (1.2×).",
    ),
    "cornerstone-mask": (
        "Otorga a Ogerpon forma Cimiento (Planta/Roca) y +20% (1.2×) al daño de sus ataques.",
        "Concede a Ogerpon a forma Pedra Angular (Planta/Pedra) e +20% (1.2×) de dano em seus golpes.",
        "Changes Ogerpon to Cornerstone Mask (Grass/Rock) and boosts its attacks by +20% (1.2×).",
    ),
    "electric-seed": (
        "Sube +1 la Defensa al entrar o activarse Campo Eléctrico (un uso).",
        "Aumenta +1 a Defesa sob Terreno Elétrico (uso único).",
        "Raises Defense by +1 stage on Electric Terrain (single use).",
    ),
    "grassy-seed": (
        "Sube +1 la Defensa al entrar o activarse Campo de Hierba (un uso).",
        "Aumenta +1 a Defesa sob Terreno Gramado (uso único).",
        "Raises Defense by +1 stage on Grassy Terrain (single use).",
    ),
    "psychic-seed": (
        "Sube +1 la Defensa Especial al entrar o activarse Campo Psíquico (un uso).",
        "Aumenta +1 a Defesa Especial sob Terreno Psíquico (uso único).",
        "Raises Sp. Def by +1 stage on Psychic Terrain (single use).",
    ),
    "misty-seed": (
        "Sube +1 la Defensa Especial al entrar o activarse Campo de Niebla (un uso).",
        "Aumenta +1 a Defesa Especial sob Terreno Nebuloso (uso único).",
        "Raises Sp. Def by +1 stage on Misty Terrain (single use).",
    ),
    "absorb-bulb": (
        "Sube +1 el Ataque Especial al recibir un movimiento de tipo Agua (un uso).",
        "Aumenta +1 o Ataque Especial ao sofrer golpe tipo Água (uso único).",
        "Raises Sp. Atk by +1 stage when hit by a Water move (single use).",
    ),
    "cell-battery": (
        "Sube +1 el Ataque al recibir un movimiento de tipo Eléctrico (un uso).",
        "Aumenta +1 o Ataque ao sofrer golpe tipo Elétrico (uso único).",
        "Raises Attack by +1 stage when hit by an Electric move (single use).",
    ),
    "luminous-moss": (
        "Sube +1 la Defensa Especial al recibir un movimiento de tipo Agua (un uso).",
        "Aumenta +1 a Defesa Especial ao sofrer golpe tipo Água (uso único).",
        "Raises Sp. Def by +1 stage when hit by a Water move (single use).",
    ),
    "snowball": (
        "Sube +1 el Ataque al recibir un movimiento de tipo Hielo (un uso).",
        "Aumenta +1 o Ataque ao sofrer golpe tipo Gelo (uso único).",
        "Raises Attack by +1 stage when hit by an Ice move (single use).",
    ),
    "lucky-punch": (
        "Sube +2 niveles la probabilidad de golpe crítico si lo lleva Chansey.",
        "Aumenta +2 estágios a taxa de crítico quando equipado em Chansey.",
        "Raises critical-hit ratio by +2 stages when held by Chansey.",
    ),
    "stick": (
        "Sube +2 niveles la probabilidad de golpe crítico si lo lleva Farfetch'd o Sirfetch'd.",
        "Aumenta +2 estágios a taxa de crítico quando equipado em Farfetch'd ou Sirfetch'd.",
        "Raises critical-hit ratio by +2 stages when held by Farfetch'd or Sirfetch'd.",
    ),
    "metal-powder": (
        "Duplica (2×) la Defensa de Ditto antes de transformarse.",
        "Dobra (2×) a Defesa de Ditto antes de se transformar.",
        "Doubles (2×) Ditto's Defense while untransformed.",
    ),
    "quick-powder": (
        "Duplica (2×) la Velocidad de Ditto antes de transformarse.",
        "Dobra (2×) a Velocidade de Ditto antes de se transformar.",
        "Doubles (2×) Ditto's Speed while untransformed.",
    ),

    # --- Berries ---
    "sitrus-berry": (
        "Recupera 25% (1/4) de los PS máx. cuando los PS bajan del 50% (un uso).",
        "Recupera 25% (1/4) dos PS máx. quando os PS caem abaixo de 50% (uso único).",
        "Restores 25% (1/4) of max HP when HP drops to 50% or below (single use).",
    ),
    "oran-berry": (
        "Recupera 10 PS cuando los PS bajan del 50% (un uso).",
        "Recupera 10 PS quando os PS caem abaixo de 50% (uso único).",
        "Restores 10 HP when HP drops to 50% or below (single use).",
    ),
    "lum-berry": (
        "Cura automáticamente cualquier problema de estado o confusión (un uso).",
        "Cura automaticamente qualquer problema de status ou confusão (uso único).",
        "Automatically cures any non-volatile status condition or confusion (single use).",
    ),
    "cheri-berry": (
        "Cura la parálisis automáticamente al llevarla equipada (un uso).",
        "Cura paralisia automaticamente quando equipada (uso único).",
        "Automatically cures paralysis when held (single use).",
    ),
    "chesto-berry": (
        "Despierta al portador del sueño automáticamente (un uso).",
        "Acorda o portador do sono automaticamente (uso único).",
        "Automatically wakes the holder from sleep (single use).",
    ),
    "pecha-berry": (
        "Cura el envenenamiento automáticamente al llevarla equipada (un uso).",
        "Cura envenenamento automaticamente quando equipada (uso único).",
        "Automatically cures poison when held (single use).",
    ),
    "rawst-berry": (
        "Cura las quemaduras automáticamente al llevarla equipada (un uso).",
        "Cura queimadura automaticamente quando equipada (uso único).",
        "Automatically cures burn when held (single use).",
    ),
    "aspear-berry": (
        "Cura la congelación automáticamente al llevarla equipada (un uso).",
        "Cura congelamento automaticamente quando equipada (uso único).",
        "Automatically cures freeze when held (single use).",
    ),
    "persim-berry": (
        "Cura la confusión automáticamente al llevarla equipada (un uso).",
        "Cura confusão automaticamente quando equipada (uso único).",
        "Automatically cures confusion when held (single use).",
    ),
    "leppa-berry": (
        "Restaura 10 PP cuando un movimiento llega a 0 PP (un uso).",
        "Restaura 10 PP quando um golpe chega a 0 PP (uso único).",
        "Restores 10 PP to a move that reaches 0 PP (single use).",
    ),
    "liechi-berry": (
        "Sube +1 el Ataque cuando los PS bajan del 25% (un uso).",
        "Aumenta +1 o Ataque quando os PS caem abaixo de 25% (uso único).",
        "Raises Attack by +1 stage when HP drops to 25% or below (single use).",
    ),
    "ganlon-berry": (
        "Sube +1 la Defensa cuando los PS bajan del 25% (un uso).",
        "Aumenta +1 a Defesa quando os PS caem abaixo de 25% (uso único).",
        "Raises Defense by +1 stage when HP drops to 25% or below (single use).",
    ),
    "salac-berry": (
        "Sube +1 la Velocidad cuando los PS bajan del 25% (un uso).",
        "Aumenta +1 a Velocidade quando os PS caem abaixo de 25% (uso único).",
        "Raises Speed by +1 stage when HP drops to 25% or below (single use).",
    ),
    "petaya-berry": (
        "Sube +1 el Ataque Especial cuando los PS bajan del 25% (un uso).",
        "Aumenta +1 o Ataque Especial quando os PS caem abaixo de 25% (uso único).",
        "Raises Sp. Atk by +1 stage when HP drops to 25% or below (single use).",
    ),
    "apicot-berry": (
        "Sube +1 la Defensa Especial cuando los PS bajan del 25% (un uso).",
        "Aumenta +1 a Defesa Especial quando os PS caem abaixo de 25% (uso único).",
        "Raises Sp. Def by +1 stage when HP drops to 25% or below (single use).",
    ),
    "lansat-berry": (
        "Sube +2 niveles la probabilidad de golpe crítico cuando los PS bajan del 25% (un uso).",
        "Aumenta +2 estágios a taxa de crítico quando os PS caem abaixo de 25% (uso único).",
        "Raises critical-hit ratio by +2 stages when HP drops to 25% or below (single use).",
    ),
    "starf-berry": (
        "Sube +2 una estadística aleatoria cuando los PS bajan del 25% (un uso).",
        "Aumenta +2 um atributo aleatório quando os PS caem abaixo de 25% (uso único).",
        "Sharply raises (+2) a random stat when HP drops to 25% or below (single use).",
    ),
    "custap-berry": (
        "Permite atacar primero en su rango de prioridad cuando los PS bajan del 25% (un uso).",
        "Permite agir primeiro na sua faixa de prioridade quando os PS caem abaixo de 25% (uso único).",
        "Allows the holder to move first in its priority bracket when HP drops to 25% or below (single use).",
    ),
    "micle-berry": (
        "+20% (1.2×) a la precisión del siguiente movimiento cuando los PS bajan del 25% (un uso).",
        "+20% (1.2×) na precisão do próximo golpe quando os PS caem abaixo de 25% (uso único).",
        "Boosts next move's accuracy by +20% (1.2×) when HP drops to 25% or below (single use).",
    ),
    "enigma-berry": (
        "Recupera 25% (1/4) de los PS máx. al recibir un ataque supereficaz (un uso).",
        "Recupera 25% (1/4) dos PS máx. ao sofrer um golpe supereficaz (uso único).",
        "Restores 25% (1/4) of max HP when hit by a super-effective move (single use).",
    ),
    "jaboca-berry": (
        "Inflige 1/8 (12.5%) de PS al atacante al recibir un golpe físico (un uso).",
        "Causa 1/8 (12.5%) dos PS ao atacante ao sofrer um golpe físico (uso único).",
        "Deals 1/8 (12.5%) max HP to the attacker when hit by a Physical move (single use).",
    ),
    "rowap-berry": (
        "Inflige 1/8 (12.5%) de PS al atacante al recibir un golpe especial (un uso).",
        "Causa 1/8 (12.5%) dos PS ao atacante ao sofrer um golpe especial (uso único).",
        "Deals 1/8 (12.5%) max HP to the attacker when hit by a Special move (single use).",
    ),
    "kee-berry": (
        "Sube +1 la Defensa al recibir un ataque físico (un uso).",
        "Aumenta +1 a Defesa ao sofrer um golpe físico (uso único).",
        "Raises Defense by +1 stage when hit by a Physical move (single use).",
    ),
    "maranga-berry": (
        "Sube +1 la Defensa Especial al recibir un ataque especial (un uso).",
        "Aumenta +1 a Defesa Especial ao sofrer um golpe especial (uso único).",
        "Raises Sp. Def by +1 stage when hit by a Special move (single use).",
    ),

    # --- Poké Balls ---
    "master-ball": (
        "Ratio de captura garantizado (100%). Atrapa a cualquier Pokémon salvaje sin fallar.",
        "Taxa de captura garantida (100%). Captura qualquer Pokémon selvagem sem falhar.",
        "Guaranteed 100% catch rate. Captures any wild Pokémon without fail.",
    ),
    "ultra-ball": (
        "Ratio de captura 2× respecto a una Poké Ball estándar.",
        "Taxa de captura 2× em relação a uma Poké Bola padrão.",
        "2× catch rate multiplier compared to a standard Poké Ball.",
    ),
    "great-ball": (
        "Ratio de captura 1.5× respecto a una Poké Ball estándar.",
        "Taxa de captura 1.5× em relação a uma Poké Bola padrão.",
        "1.5× catch rate multiplier compared to a standard Poké Ball.",
    ),
    "poke-ball": (
        "Ratio de captura 1× estándar para Pokémon salvajes.",
        "Taxa de captura 1× padrão para Pokémon selvagens.",
        "Standard 1× catch rate for wild Pokémon.",
    ),
    "quick-ball": (
        "Ratio de captura 5× si se lanza en el primer turno del combate (1× en turnos posteriores).",
        "Taxa de captura 5× se usada no primeiro turno da batalha (1× nos turnos seguintes).",
        "5× catch rate multiplier on turn 1 of battle (1× on later turns).",
    ),
    "dusk-ball": (
        "Ratio de captura 3× de noche o dentro de cuevas y lugares oscuros (1× en el resto).",
        "Taxa de captura 3× à noite ou dentro de cavernas e locais escuros (1× no resto).",
        "3× catch rate multiplier at night or in caves/dark areas (1× otherwise).",
    ),
    "timer-ball": (
        "Aumenta con los turnos transcurridos (1 + 0.3×turnos) hasta un máximo de 4× a partir del turno 10.",
        "Aumenta conforme os turnos passam (1 + 0.3×turnos) até o máximo de 4× a partir do turno 10.",
        "Scales with elapsed turns (1 + 0.3×turns), up to 4× catch rate from turn 10 onward.",
    ),
    "net-ball": (
        "Ratio de captura 3.5× contra Pokémon de tipo Agua o Bicho (1× contra otros tipos).",
        "Taxa de captura 3.5× contra Pokémon dos tipos Água ou Inseto (1× contra outros).",
        "3.5× catch rate multiplier against Water- or Bug-type Pokémon (1× otherwise).",
    ),
    "repeat-ball": (
        "Ratio de captura 3.5× contra especies ya registradas en la Pokédex (1× si es nueva).",
        "Taxa de captura 3.5× contra espécies já registradas na Pokédex (1× se for nova).",
        "3.5× catch rate multiplier on species already registered in the Pokédex (1× otherwise).",
    ),
    "dive-ball": (
        "Ratio de captura 3.5× en combates acuáticos, pescando o usando Surf (1× en tierra).",
        "Taxa de captura 3.5× em batalhas aquáticas, pesca ou Surf (1× em terra).",
        "3.5× catch rate multiplier when surfing, fishing, or underwater (1× otherwise).",
    ),
    "nest-ball": (
        "Ratio de captura mejorado (hasta ~4×) contra Pokémon salvajes de nivel bajo (Nv. < 30).",
        "Taxa de captura aumentada (até ~4×) contra Pokémon selvagens de nível baixo (Nv. < 30).",
        "Boosted catch rate (up to ~4×) against lower-level wild Pokémon (Lv. < 30).",
    ),
    "level-ball": (
        "Ratio 2×, 4× u 8× según cuántas veces el nivel de tu Pokémon supere al del salvaje.",
        "Taxa 2×, 4× ou 8× conforme o nível do seu Pokémon supera o do selvagem.",
        "2×, 4×, or 8× catch rate depending on how much higher your Pokémon's level is.",
    ),
    "lure-ball": (
        "Ratio de captura 4× contra Pokémon encontrados pescando (1× en otros encuentros).",
        "Taxa de captura 4× contra Pokémon encontrados pescando (1× em outros encontros).",
        "4× catch rate multiplier on Pokémon encountered by fishing (1× otherwise).",
    ),
    "heavy-ball": (
        "Aplica bonificación fija de captura a Pokémon muy pesados (+20/+30/+40; penaliza los muy ligeros).",
        "Aplica bônus fixo de captura em Pokémon pesados (+20/+30/+40; penaliza os muito leves).",
        "Adds a flat catch bonus to very heavy Pokémon (+20/+30/+40; penalizes very light ones).",
    ),
    "fast-ball": (
        "Ratio de captura 4× contra Pokémon con Velocidad base ≥ 100 (1× en el resto).",
        "Taxa de captura 4× contra Pokémon com Velocidade base ≥ 100 (1× nos demais).",
        "4× catch rate multiplier on Pokémon with base Speed ≥ 100 (1× otherwise).",
    ),
    "love-ball": (
        "Ratio de captura 8× contra la misma especie y sexo opuesto al Pokémon activo (1× en el resto).",
        "Taxa de captura 8× contra a mesma espécie e sexo oposto ao Pokémon ativo (1× no resto).",
        "8× catch rate multiplier on the same species of opposite gender (1× otherwise).",
    ),
    "moon-ball": (
        "Ratio de captura 4× en líneas evolutivas que usan Piedra Lunar (1× en el resto).",
        "Taxa de captura 4× em linhas evolutivas que usam Pedra da Lua (1× nos demais).",
        "4× catch rate multiplier on evolutionary lines that evolve via Moon Stone (1× otherwise).",
    ),
    "dream-ball": (
        "Ratio de captura 4× contra Pokémon dormidos (1× si están despiertos).",
        "Taxa de captura 4× contra Pokémon adormecidos (1× se acordados).",
        "4× catch rate multiplier on sleeping wild Pokémon (1× otherwise).",
    ),
    "beast-ball": (
        "Ratio de captura 5× contra Ultraentes, pero solo 0.1× contra el resto de Pokémon.",
        "Taxa de captura 5× contra Ultracriaturas, mas apenas 0.1× contra os demais Pokémon.",
        "5× catch rate multiplier against Ultra Beasts, but only 0.1× against all other Pokémon.",
    ),
    "friend-ball": (
        "Ratio 1×; fija la amistad inicial del Pokémon capturado en 150 (200 en juegos clásicos).",
        "Taxa 1×; define a amizade inicial do Pokémon capturado em 150 (200 em jogos clássicos).",
        "1× catch rate; sets the caught Pokémon's starting friendship to 150 (200 in older games).",
    ),
    "luxury-ball": (
        "Ratio 1×; duplica la ganancia de amistad del Pokémon capturado.",
        "Taxa 1×; dobra o ganho de amizade do Pokémon capturado.",
        "1× catch rate; doubles friendship gained by the caught Pokémon.",
    ),
    "heal-ball": (
        "Ratio 1×; restaura al 100% los PS, PP y estado del Pokémon al capturarlo.",
        "Taxa 1×; restaura 100% dos PS, PP e status do Pokémon ao capturá-lo.",
        "1× catch rate; fully restores HP, PP, and status of the caught Pokémon.",
    ),
    "safari-ball": (
        "Ratio de captura 1.5× (Poké Ball especial de la Zona Safari).",
        "Taxa de captura 1.5× (Poké Bola especial da Zona do Safari).",
        "1.5× catch rate multiplier (special Safari Zone Poké Ball).",
    ),
    "sport-ball": (
        "Ratio de captura 1.5× (Poké Ball especial del Concurso de Captura de Bichos).",
        "Taxa de captura 1.5× (Poké Bola especial do Concurso de Captura de Insetos).",
        "1.5× catch rate multiplier (special Bug-Catching Contest Poké Ball).",
    ),
    "premier-ball": (
        "Ratio de captura 1× (edición conmemorativa de Poké Ball).",
        "Taxa de captura 1× (edição comemorativa da Poké Bola).",
        "1× catch rate (commemorative Poké Ball edition).",
    ),
    "cherish-ball": (
        "Ratio de captura 1× (Poké Ball exclusiva de eventos oficiales).",
        "Taxa de captura 1× (Poké Bola exclusiva de eventos oficiais).",
        "1× catch rate (exclusive official event Poké Ball).",
    ),
    "park-ball": (
        "Ratio de captura garantizado (100%) en el Parque Compi.",
        "Taxa de captura garantida (100%) no Pal Park.",
        "Guaranteed 100% catch rate in Pal Park.",
    ),

    # --- Vitamins, Training & Medicine ---
    "hp-up": (
        "Aumenta +10 EVs de PS (hasta el límite de 252 EVs por estadística).",
        "Aumenta +10 EVs de PS (até o limite de 252 EVs por atributo).",
        "Adds +10 HP EVs (up to the 252 EV cap per stat).",
    ),
    "protein": (
        "Aumenta +10 EVs de Ataque (hasta el límite de 252 EVs por estadística).",
        "Aumenta +10 EVs de Ataque (até o limite de 252 EVs por atributo).",
        "Adds +10 Attack EVs (up to the 252 EV cap per stat).",
    ),
    "iron": (
        "Aumenta +10 EVs de Defensa (hasta el límite de 252 EVs por estadística).",
        "Aumenta +10 EVs de Defesa (até o limite de 252 EVs por atributo).",
        "Adds +10 Defense EVs (up to the 252 EV cap per stat).",
    ),
    "calcium": (
        "Aumenta +10 EVs de Ataque Especial (hasta el límite de 252 EVs por estadística).",
        "Aumenta +10 EVs de Ataque Especial (até o limite de 252 EVs por atributo).",
        "Adds +10 Sp. Atk EVs (up to the 252 EV cap per stat).",
    ),
    "zinc": (
        "Aumenta +10 EVs de Defensa Especial (hasta el límite de 252 EVs por estadística).",
        "Aumenta +10 EVs de Defesa Especial (até o limite de 252 EVs por atributo).",
        "Adds +10 Sp. Def EVs (up to the 252 EV cap per stat).",
    ),
    "carbos": (
        "Aumenta +10 EVs de Velocidad (hasta el límite de 252 EVs por estadística).",
        "Aumenta +10 EVs de Velocidade (até o limite de 252 EVs por atributo).",
        "Adds +10 Speed EVs (up to the 252 EV cap per stat).",
    ),
    "power-weight": (
        "Otorga +8 EVs de PS adicionales por combate, pero reduce -50% la Velocidad en combate.",
        "Concede +8 EVs de PS extras por batalha, mas reduz -50% a Velocidade em combate.",
        "Grants +8 bonus HP EVs per battle, while halving (-50%) Speed in battle.",
    ),
    "power-bracer": (
        "Otorga +8 EVs de Ataque adicionales por combate, pero reduce -50% la Velocidad en combate.",
        "Concede +8 EVs de Ataque extras por batalha, mas reduz -50% a Velocidade em combate.",
        "Grants +8 bonus Attack EVs per battle, while halving (-50%) Speed in battle.",
    ),
    "power-belt": (
        "Otorga +8 EVs de Defensa adicionales por combate, pero reduce -50% la Velocidad en combate.",
        "Concede +8 EVs de Defesa extras por batalha, mas reduz -50% a Velocidade em combate.",
        "Grants +8 bonus Defense EVs per battle, while halving (-50%) Speed in battle.",
    ),
    "power-lens": (
        "Otorga +8 EVs de Ataque Especial adicionales por combate, pero reduce -50% la Velocidad en combate.",
        "Concede +8 EVs de Ataque Especial extras por batalha, mas reduz -50% a Velocidade em combate.",
        "Grants +8 bonus Sp. Atk EVs per battle, while halving (-50%) Speed in battle.",
    ),
    "power-band": (
        "Otorga +8 EVs de Defensa Especial adicionales por combate, pero reduce -50% la Velocidad en combate.",
        "Concede +8 EVs de Defesa Especial extras por batalha, mas reduz -50% a Velocidade em combate.",
        "Grants +8 bonus Sp. Def EVs per battle, while halving (-50%) Speed in battle.",
    ),
    "power-anklet": (
        "Otorga +8 EVs de Velocidad adicionales por combate, pero reduce -50% la Velocidad en combate.",
        "Concede +8 EVs de Velocidade extras por batalha, mas reduz -50% a Velocidade em combate.",
        "Grants +8 bonus Speed EVs per battle, while halving (-50%) Speed in battle.",
    ),
    "macho-brace": (
        "Duplica (2×) todos los EVs ganados en combate, pero reduce -50% la Velocidad en combate.",
        "Dobra (2×) todos os EVs ganhos em batalha, mas reduz -50% a Velocidade em combate.",
        "Doubles (2×) all EVs gained in battle, while halving (-50%) Speed in battle.",
    ),
    "lucky-egg": (
        "+50% (1.5×) de puntos de experiencia ganados en combate.",
        "+50% (1.5×) de pontos de experiência ganhos em batalha.",
        "Increases Experience Points gained in battle by +50% (1.5×).",
    ),
    "soothe-bell": (
        "+50% (1.5×) a la ganancia de amistad del portador.",
        "+50% (1.5×) no ganho de amizade do portador.",
        "Boosts friendship gained by the holder by +50% (1.5×).",
    ),
    "amulet-coin": (
        "Duplica (2×) el dinero recibido tras un combate si el portador participa.",
        "Dobra (2×) o dinheiro recebido após a batalha se o portador participar.",
        "Doubles (2×) prize money after battle if the holder participates.",
    ),
    "luck-incense": (
        "Duplica (2×) el dinero recibido tras un combate si el portador participa.",
        "Dobra (2×) o dinheiro recebido após a batalha se o portador participar.",
        "Doubles (2×) prize money after battle if the holder participates.",
    ),
    "everstone": (
        "Impide que el portador evolucione; en crianza hereda la naturaleza y forma regional del padre/madre.",
        "Impede a evolução do portador; na criação transmite a natureza e forma regional.",
        "Prevents evolution; passes down the holder's Nature and regional form when breeding.",
    ),
    "ability-capsule": (
        "Cambia entre las dos habilidades estándar de un Pokémon (no sirve para habilidad oculta).",
        "Alterna entre as duas habilidades padrão de um Pokémon (não muda para habilidade oculta).",
        "Switches a Pokémon between its two standard Abilities (cannot grant Hidden Abilities).",
    ),
    "ability-patch": (
        "Cambia la habilidad estándar de un Pokémon por su Habilidad Oculta (y viceversa desde Gen IX).",
        "Altera a habilidade padrão de um Pokémon para sua Habilidade Oculta (e vice-versa desde Ger IX).",
        "Changes a Pokémon's standard Ability to its Hidden Ability (and back from Gen IX onward).",
    ),
    "rare-candy": (
        "Sube al instante +1 nivel a un Pokémon.",
        "Aumenta instantaneamente +1 nível de um Pokémon.",
        "Instantly raises a Pokémon's level by +1.",
    ),
    "pp-up": (
        "Aumenta +20% los PP máximos base de un movimiento (aplicable hasta 3 veces: +60%).",
        "Aumenta +20% os PP máximos base de um golpe (aplicável até 3 vezes: +60%).",
        "Raises a move's base max PP by +20% (usable up to 3 times for +60%).",
    ),
    "pp-max": (
        "Eleva los PP máximos de un movimiento al máximo posible (+60% sobre el valor base).",
        "Eleva os PP máximos de um golpe ao máximo possível (+60% sobre o valor base).",
        "Raises a move's max PP directly to the maximum (+60% over base PP).",
    ),
    "fresh-start-mochi": (
        "Reinicia a 0 todos los puntos de esfuerzo (EVs) del Pokémon.",
        "Zera todos os pontos de esforço (EVs) do Pokémon.",
        "Resets all of a Pokémon's Effort Values (EVs) back to 0.",
    ),
    "potion": (
        "Restaura 20 PS a un Pokémon.",
        "Restaura 20 PS de um Pokémon.",
        "Restores 20 HP to a Pokémon.",
    ),
    "super-potion": (
        "Restaura 60 PS a un Pokémon (50 PS en Gen I–VI).",
        "Restaura 60 PS de um Pokémon (50 PS em Ger I–VI).",
        "Restores 60 HP to a Pokémon (50 HP in Gen I–VI).",
    ),
    "hyper-potion": (
        "Restaura 120 PS a un Pokémon (200 PS en Gen I–VI).",
        "Restaura 120 PS de um Pokémon (200 PS em Ger I–VI).",
        "Restores 120 HP to a Pokémon (200 HP in Gen I–VI).",
    ),
    "max-potion": (
        "Restaura el 100% de los PS de un Pokémon.",
        "Restaura 100% dos PS de um Pokémon.",
        "Restores 100% of a Pokémon's HP.",
    ),
    "full-restore": (
        "Restaura el 100% de los PS y cura todos los problemas de estado.",
        "Restaura 100% dos PS e cura todos os problemas de status.",
        "Restores 100% HP and cures all status conditions.",
    ),
    "full-heal": (
        "Cura cualquier problema de estado o confusión de un Pokémon.",
        "Cura qualquer problema de status ou confusão de um Pokémon.",
        "Cures any status condition or confusion on a Pokémon.",
    ),
    "revive": (
        "Revive a un Pokémon debilitado con el 50% de sus PS máximos.",
        "Revive um Pokémon nocauteado com 50% dos seus PS máximos.",
        "Revives a fainted Pokémon with 50% of its max HP.",
    ),
    "max-revive": (
        "Revive a un Pokémon debilitado con el 100% de sus PS máximos.",
        "Revive um Pokémon nocauteado com 100% dos seus PS máximos.",
        "Revives a fainted Pokémon with 100% of its max HP.",
    ),
    "x-attack": (
        "Sube +2 el Ataque en combate (+1 en Gen I–VI).",
        "Aumenta +2 o Ataque em batalha (+1 em Ger I–VI).",
        "Raises Attack by +2 stages in battle (+1 in Gen I–VI).",
    ),
    "x-defense": (
        "Sube +2 la Defensa en combate (+1 en Gen I–VI).",
        "Aumenta +2 a Defesa em batalha (+1 em Ger I–VI).",
        "Raises Defense by +2 stages in battle (+1 in Gen I–VI).",
    ),
    "x-sp-atk": (
        "Sube +2 el Ataque Especial en combate (+1 en Gen I–VI).",
        "Aumenta +2 o Ataque Especial em batalha (+1 em Ger I–VI).",
        "Raises Sp. Atk by +2 stages in battle (+1 in Gen I–VI).",
    ),
    "x-sp-def": (
        "Sube +2 la Defensa Especial en combate (+1 en Gen I–VI).",
        "Aumenta +2 a Defesa Especial em batalha (+1 em Ger I–VI).",
        "Raises Sp. Def by +2 stages in battle (+1 in Gen I–VI).",
    ),
    "x-speed": (
        "Sube +2 la Velocidad en combate (+1 en Gen I–VI).",
        "Aumenta +2 a Velocidade em batalha (+1 em Ger I–VI).",
        "Raises Speed by +2 stages in battle (+1 in Gen I–VI).",
    ),
    "x-accuracy": (
        "Sube +2 la Precisión en combate (+1 en Gen I–VI).",
        "Aumenta +2 a Precisão em batalha (+1 em Ger I–VI).",
        "Raises Accuracy by +2 stages in battle (+1 in Gen I–VI).",
    ),
    "dire-hit": (
        "Sube +2 niveles la probabilidad de golpe crítico en combate.",
        "Aumenta +2 estágios a taxa de acerto crítico em batalha.",
        "Raises critical-hit ratio by +2 stages in battle.",
    ),
    "guard-spec": (
        "Evita que los rivales bajen las estadísticas de tu equipo durante 5 turnos.",
        "Impede que rivais reduzam os atributos da sua equipe por 5 turnos.",
        "Prevents opposing Pokémon from lowering your team's stats for 5 turns.",
    ),

    # --- Evolution Stones & Key Evolution Items ---
    "fire-stone": (
        "Piedra evolutiva: hace evolucionar a especies de tipo Fuego (Vulpix, Growlithe, Eevee, etc.).",
        "Pedra evolutiva: evolui espécies do tipo Fogo (Vulpix, Growlithe, Eevee, etc.).",
        "Evolution stone: evolves certain Fire-line species (Vulpix, Growlithe, Eevee, etc.).",
    ),
    "water-stone": (
        "Piedra evolutiva: hace evolucionar a especies de tipo Agua (Poliwhirl, Shellder, Staryu, Eevee, etc.).",
        "Pedra evolutiva: evolui espécies do tipo Água (Poliwhirl, Shellder, Staryu, Eevee, etc.).",
        "Evolution stone: evolves certain Water-line species (Poliwhirl, Shellder, Staryu, Eevee, etc.).",
    ),
    "thunder-stone": (
        "Piedra evolutiva: hace evolucionar a especies de tipo Eléctrico (Pikachu, Eevee, Eelektrik, etc.).",
        "Pedra evolutiva: evolui espécies do tipo Elétrico (Pikachu, Eevee, Eelektrik, etc.).",
        "Evolution stone: evolves certain Electric-line species (Pikachu, Eevee, Eelektrik, etc.).",
    ),
    "leaf-stone": (
        "Piedra evolutiva: hace evolucionar a especies de tipo Planta (Gloom, Weepinbell, Exeggcute, Eevee, etc.).",
        "Pedra evolutiva: evolui espécies do tipo Planta (Gloom, Weepinbell, Exeggcute, Eevee, etc.).",
        "Evolution stone: evolves certain Grass-line species (Gloom, Weepinbell, Exeggcute, Eevee, etc.).",
    ),
    "moon-stone": (
        "Piedra evolutiva: hace evolucionar a Clefairy, Jigglypuff, Nidorina, Nidorino, Skitty y Munna.",
        "Pedra evolutiva: evolui Clefairy, Jigglypuff, Nidorina, Nidorino, Skitty e Munna.",
        "Evolution stone: evolves Clefairy, Jigglypuff, Nidorina, Nidorino, Skitty, and Munna.",
    ),
    "sun-stone": (
        "Piedra evolutiva: hace evolucionar a Gloom, Sunkern, Cottonee, Petilil y Helioptile.",
        "Pedra evolutiva: evolui Gloom, Sunkern, Cottonee, Petilil e Helioptile.",
        "Evolution stone: evolves Gloom, Sunkern, Cottonee, Petilil, and Helioptile.",
    ),
    "shiny-stone": (
        "Piedra evolutiva: hace evolucionar a Togetic, Roselia, Minccino y Floette.",
        "Pedra evolutiva: evolui Togetic, Roselia, Minccino e Floette.",
        "Evolution stone: evolves Togetic, Roselia, Minccino, and Floette.",
    ),
    "dusk-stone": (
        "Piedra evolutiva: hace evolucionar a Murkrow, Misdreavus, Lampent y Doublade.",
        "Pedra evolutiva: evolui Murkrow, Misdreavus, Lampent e Doublade.",
        "Evolution stone: evolves Murkrow, Misdreavus, Lampent, and Doublade.",
    ),
    "dawn-stone": (
        "Piedra evolutiva: evoluciona a Kirlia macho en Gallade y a Snorunt hembra en Froslass.",
        "Pedra evolutiva: evolui Kirlia macho em Gallade e Snorunt fêmea em Froslass.",
        "Evolution stone: evolves male Kirlia into Gallade and female Snorunt into Froslass.",
    ),
    "ice-stone": (
        "Piedra evolutiva: hace evolucionar a Vulpix/Sandshrew de Alola, Darumaka de Galar, Eevee y Cetoddle.",
        "Pedra evolutiva: evolui Vulpix/Sandshrew de Alola, Darumaka de Galar, Eevee e Cetoddle.",
        "Evolution stone: evolves Alolan Vulpix/Sandshrew, Galarian Darumaka, Eevee, and Cetoddle.",
    ),
}

# Type-boosting held items (+20% / 1.2×)
_TYPE_BOOST_ITEMS: dict[str, str] = {
    "silk-scarf": "normal",
    "charcoal": "fire",
    "mystic-water": "water",
    "sea-incense": "water",
    "wave-incense": "water",
    "miracle-seed": "grass",
    "rose-incense": "grass",
    "magnet": "electric",
    "never-melt-ice": "ice",
    "black-belt": "fighting",
    "poison-barb": "poison",
    "soft-sand": "ground",
    "sharp-beak": "flying",
    "twisted-spoon": "psychic",
    "odd-incense": "psychic",
    "silver-powder": "bug",
    "hard-stone": "rock",
    "rock-incense": "rock",
    "spell-tag": "ghost",
    "dragon-fang": "dragon",
    "black-glasses": "dark",
    "metal-coat": "steel",
    "fairy-feather": "fairy",
}

_PLATE_TO_TYPE: dict[str, str] = {
    "flame-plate": "fire",
    "splash-plate": "water",
    "zap-plate": "electric",
    "meadow-plate": "grass",
    "icicle-plate": "ice",
    "fist-plate": "fighting",
    "toxic-plate": "poison",
    "earth-plate": "ground",
    "sky-plate": "flying",
    "mind-plate": "psychic",
    "insect-plate": "bug",
    "stone-plate": "rock",
    "spooky-plate": "ghost",
    "draco-plate": "dragon",
    "dread-plate": "dark",
    "iron-plate": "steel",
    "pixie-plate": "fairy",
    "blank-plate": "normal",
}

_RESIST_BERRY_TO_TYPE: dict[str, str] = {
    "occa-berry": "fire",
    "passho-berry": "water",
    "wacan-berry": "electric",
    "rindo-berry": "grass",
    "yache-berry": "ice",
    "chople-berry": "fighting",
    "kebia-berry": "poison",
    "shuca-berry": "ground",
    "coba-berry": "flying",
    "payapa-berry": "psychic",
    "tanga-berry": "bug",
    "charti-berry": "rock",
    "kasib-berry": "ghost",
    "haban-berry": "dragon",
    "colbur-berry": "dark",
    "babiri-berry": "steel",
    "roseli-berry": "fairy",
    "chilan-berry": "normal",
}

_PINCH_HEAL_BERRIES = {"figy-berry", "wiki-berry", "mago-berry", "aguav-berry", "iapapa-berry"}

_EV_REDUCE_BERRIES: dict[str, str] = {
    "pomeg-berry": "hp",
    "kelpsy-berry": "atk",
    "qualot-berry": "def",
    "hondew-berry": "spa",
    "grepa-berry": "spd",
    "tamato-berry": "spe",
}

_MINT_STATS: dict[str, tuple[str | None, str | None]] = {
    "lonely-mint": ("atk", "def"),
    "adamant-mint": ("atk", "spa"),
    "naughty-mint": ("atk", "spd"),
    "brave-mint": ("atk", "spe"),
    "bold-mint": ("def", "atk"),
    "impish-mint": ("def", "spa"),
    "lax-mint": ("def", "spd"),
    "relaxed-mint": ("def", "spe"),
    "modest-mint": ("spa", "atk"),
    "mild-mint": ("spa", "def"),
    "rash-mint": ("spa", "spd"),
    "quiet-mint": ("spa", "spe"),
    "calm-mint": ("spd", "atk"),
    "gentle-mint": ("spd", "def"),
    "careful-mint": ("spd", "spa"),
    "sassy-mint": ("spd", "spe"),
    "timid-mint": ("spe", "atk"),
    "hasty-mint": ("spe", "def"),
    "jolly-mint": ("spe", "spa"),
    "naive-mint": ("spe", "spd"),
    "serious-mint": (None, None),
}

_WING_STATS: dict[str, str] = {
    "health-wing": "hp",
    "muscle-wing": "atk",
    "resist-wing": "def",
    "genius-wing": "spa",
    "clever-wing": "spd",
    "swift-wing": "spe",
}

_MOCHI_STATS: dict[str, str] = {
    "health-mochi": "hp",
    "muscle-mochi": "atk",
    "resist-mochi": "def",
    "genius-mochi": "spa",
    "clever-mochi": "spd",
    "swift-mochi": "spe",
}

_EXP_CANDY_XP: dict[str, str] = {
    "exp-candy-xs": "100",
    "exp-candy-s": "800",
    "exp-candy-m": "3,000",
    "exp-candy-l": "10,000",
    "exp-candy-xl": "30,000",
}


def synthesize_item_effects(
    identifier: str,
    category_key: str,
    prose_en: str,
    desc_es: str,
    desc_en: str,
    desc_pt_br: str,
) -> tuple[str, str, str]:
    """Return (effect_es, effect_pt_br, effect_en) for an item with exact percentages/multipliers."""
    if identifier in ITEM_EFFECTS_CURATED:
        return ITEM_EFFECTS_CURATED[identifier]

    # Type boosters (+20% / 1.2×)
    if identifier in _TYPE_BOOST_ITEMS:
        t_es, t_pt, t_en = _TYPE_NAMES[_TYPE_BOOST_ITEMS[identifier]]
        extra_es = " (evoluciona a Onix y Scyther al intercambiar)" if identifier == "metal-coat" else ""
        extra_pt = " (evolui Onix e Scyther por troca)" if identifier == "metal-coat" else ""
        extra_en = " (evolves Onix and Scyther when traded)" if identifier == "metal-coat" else ""
        return (
            f"+20% (1.2×) de potencia a movimientos de tipo {t_es}{extra_es}.",
            f"+20% (1.2×) de poder em golpes do tipo {t_pt}{extra_pt}.",
            f"Boosts {t_en}-type moves by +20% (1.2×){extra_en}.",
        )

    # Arceus Plates (+20% / 1.2×)
    if identifier in _PLATE_TO_TYPE:
        t_es, t_pt, t_en = _TYPE_NAMES[_PLATE_TO_TYPE[identifier]]
        return (
            f"+20% (1.2×) a movimientos de tipo {t_es}; cambia el tipo de Arceus y Sentencia a {t_es}.",
            f"+20% (1.2×) em golpes do tipo {t_pt}; muda o tipo de Arceus e Judgment para {t_pt}.",
            f"Boosts {t_en}-type moves by +20% (1.2×); changes Arceus and Judgment to {t_en}-type.",
        )

    # Type-resist berries (-50% / 0.5×)
    if identifier in _RESIST_BERRY_TO_TYPE:
        t_key = _RESIST_BERRY_TO_TYPE[identifier]
        t_es, t_pt, t_en = _TYPE_NAMES[t_key]
        if t_key == "normal":
            return (
                "Reduce en -50% (0.5×) el daño recibido de un movimiento de tipo Normal (un uso).",
                "Reduz em -50% (0.5×) o dano recebido de um golpe do tipo Normal (uso único).",
                "Reduces damage taken from a Normal-type move by -50% (0.5×) (single use).",
            )
        return (
            f"Reduce en -50% (0.5×) el daño de un ataque supereficaz de tipo {t_es} (un uso).",
            f"Reduz em -50% (0.5×) o dano de um golpe supereficaz do tipo {t_pt} (uso único).",
            f"Reduces damage from a super-effective {t_en}-type attack by -50% (0.5×) (single use).",
        )

    # Pinch-heal 33% berries (Figy/Wiki/Mago/Aguav/Iapapa)
    if identifier in _PINCH_HEAL_BERRIES:
        return (
            "Recupera 33% (1/3) de los PS máx. cuando los PS bajan del 25% (confunde si no gusta el sabor; un uso).",
            "Recupera 33% (1/3) dos PS máx. quando os PS caem abaixo de 25% (confunde se não gostar do sabor; uso único).",
            "Restores 33% (1/3) max HP at 25% HP or below (confuses if nature dislikes flavor; single use).",
        )

    # EV-reducing berries
    if identifier in _EV_REDUCE_BERRIES:
        s_es, s_pt, s_en = _STAT_SHORT_TUPLE[_EV_REDUCE_BERRIES[identifier]]
        return (
            f"Reduce -10 EVs de {s_es} y aumenta la amistad del Pokémon.",
            f"Reduz -10 EVs de {s_pt} e aumenta a amizade do Pokémon.",
            f"Lowers {s_en} EVs by -10 and raises the Pokémon's friendship.",
        )

    # Nature Mints (+10% / -10%)
    if identifier in _MINT_STATS:
        inc, dec = _MINT_STATS[identifier]
        if inc is None:
            return (
                "Cambia el efecto de la naturaleza a Neutra (sin +10% ni −10% en estadísticas).",
                "Altera o efeito da natureza para Neutra (sem +10% nem −10% nos atributos).",
                "Changes stat modifiers to a Neutral nature (no +10% or −10% stat modifiers).",
            )
        i_es, i_pt, i_en = _STAT_SHORT_TUPLE[inc]
        d_es, d_pt, d_en = _STAT_SHORT_TUPLE[dec]
        return (
            f"Modifica los bonificadores de naturaleza: +10% {i_es} / −10% {d_es}.",
            f"Modifica os bônus de natureza: +10% {i_pt} / −10% {d_pt}.",
            f"Changes nature stat modifiers to +10% {i_en} / −10% {d_en}.",
        )

    # Wings (+1 EV)
    if identifier in _WING_STATS:
        s_es, s_pt, s_en = _STAT_SHORT_TUPLE[_WING_STATS[identifier]]
        return (
            f"Aumenta +1 EV de {s_es} (hasta el límite de 252 EVs).",
            f"Aumenta +1 EV de {s_pt} (até o limite de 252 EVs).",
            f"Adds +1 {s_en} EV (up to the 252 EV cap).",
        )

    # Mochis (+10 EV)
    if identifier in _MOCHI_STATS:
        s_es, s_pt, s_en = _STAT_SHORT_TUPLE[_MOCHI_STATS[identifier]]
        return (
            f"Aumenta +10 EVs de {s_es} (hasta el límite de 252 EVs).",
            f"Aumenta +10 EVs de {s_pt} (até o limite de 252 EVs).",
            f"Adds +10 {s_en} EVs (up to the 252 EV cap).",
        )

    # Exp. Candies
    if identifier in _EXP_CANDY_XP:
        xp = _EXP_CANDY_XP[identifier]
        return (
            f"Otorga {xp} puntos de experiencia a un Pokémon.",
            f"Concede {xp} pontos de experiência a um Pokémon.",
            f"Grants {xp} Experience Points to a Pokémon.",
        )

    # Type Gems (+30% / 1.3×, single use)
    if identifier.endswith("-gem"):
        t_key = identifier[:-4]
        if t_key in _TYPE_NAMES:
            t_es, t_pt, t_en = _TYPE_NAMES[t_key]
            return (
                f"+30% (1.3×) al primer movimiento de tipo {t_es} (+50% en Gen V; un uso).",
                f"+30% (1.3×) no primeiro golpe do tipo {t_pt} (+50% na Ger V; uso único).",
                f"Boosts the holder's first {t_en}-type move by +30% (1.3×) (+50% in Gen V; single use).",
            )

    # Silvally Memories
    if identifier.endswith("-memory"):
        t_key = identifier[:-7]
        if t_key in _TYPE_NAMES:
            t_es, t_pt, t_en = _TYPE_NAMES[t_key]
            return (
                f"Cambia a Silvally y Multiataque al tipo {t_es}.",
                f"Muda Silvally e Multi-Attack para o tipo {t_pt}.",
                f"Changes Silvally and Multi-Attack to {t_en}-type.",
            )

    # Tera Shards
    if identifier.endswith("-tera-shard"):
        t_key = identifier[:-11]
        if t_key in _TYPE_NAMES:
            t_es, t_pt, t_en = _TYPE_NAMES[t_key]
            return (
                f"Permite cambiar el teratipo de un Pokémon a {t_es} (se requieren 50 teralitos).",
                f"Permite mudar o Tera Tipo de um Pokémon para {t_pt} (requer 50 fragmentos).",
                f"Changes a Pokémon's Tera Type to {t_en} (requires 50 shards).",
            )

    # Mega Stones
    if category_key == "held_battle" and (
        identifier.endswith("ite")
        or identifier.endswith("ite-x")
        or identifier.endswith("ite-y")
    ):
        return (
            "Megapiedra: permite megaevolucionar a su Pokémon correspondiente durante el combate.",
            "Megapedra: permite Megaevoluir o Pokémon correspondente durante a batalha.",
            "Mega Stone: allows its corresponding Pokémon to Mega Evolve in battle.",
        )

    # Clean fallback from sanitized prose / modern flavor text
    clean_en = _sanitize_pokeapi_prose(prose_en) or desc_en or desc_es
    clean_es = desc_es or clean_en
    clean_pt = desc_pt_br or clean_en or clean_es
    return (clean_es, clean_pt, clean_en)


# ---------------------------------------------------------------------------
# 5. PT-BR Item Names Map (common/competitive + systematic rules, fallback EN)
# ---------------------------------------------------------------------------

ITEM_NAMES_PT_BR: dict[str, str] = {
    # Competitive held items
    "leftovers": "Sobras",
    "life-orb": "Orbe da Vida",
    "choice-band": "Faixa da Escolha",
    "choice-specs": "Óculos da Escolha",
    "choice-scarf": "Lenço da Escolha",
    "assault-vest": "Colete de Assalto",
    "eviolite": "Evolito",
    "heavy-duty-boots": "Botas Pesadas",
    "focus-sash": "Faixa de Foco",
    "focus-band": "Fita de Foco",
    "quick-claw": "Garra Rápida",
    "kings-rock": "Pedra do Rei",
    "razor-fang": "Presa Afiada",
    "razor-claw": "Garra Afiada",
    "expert-belt": "Cinto de Especialista",
    "muscle-band": "Faixa Muscular",
    "wise-glasses": "Óculos Sábios",
    "rocky-helmet": "Capacete Rochoso",
    "weakness-policy": "Seguro de Fraqueza",
    "booster-energy": "Energia Impulsionadora",
    "loaded-dice": "Dado Viciado",
    "covert-cloak": "Manto Furtivo",
    "clear-amulet": "Amuleto Puro",
    "wide-lens": "Lente Ampla",
    "zoom-lens": "Lente Zoom",
    "bright-powder": "Pó Brilhante",
    "light-clay": "Argila Luminosa",
    "heat-rock": "Rocha de Calor",
    "damp-rock": "Rocha Úmida",
    "smooth-rock": "Rocha Lisa",
    "icy-rock": "Rocha Gelada",
    "terrain-extender": "Extensor de Terreno",
    "black-sludge": "Lodo Negro",
    "scope-lens": "Lente de Mira",
    "shell-bell": "Sino Concha",
    "big-root": "Grande Raiz",
    "metronome": "Metrônomo",
    "air-balloon": "Balão de Ar",
    "white-herb": "Erva Branca",
    "mental-herb": "Erva Mental",
    "power-herb": "Erva Poderosa",
    "mirror-herb": "Erva Espelho",
    "throat-spray": "Spray de Garganta",
    "eject-button": "Botão de Ejeção",
    "eject-pack": "Mochila de Ejeção",
    "red-card": "Cartão Vermelho",
    "shed-shell": "Casca Solta",
    "safety-goggles": "Óculos de Proteção",
    "protective-pads": "Almofadas Protetoras",
    "ability-shield": "Escudo de Habilidade",
    "punching-glove": "Luva de Soco",
    "flame-orb": "Orbe de Chama",
    "toxic-orb": "Orbe Tóxico",
    "iron-ball": "Bola de Ferro",
    "lagging-tail": "Cauda Lenta",
    "sticky-barb": "Farpa Pegajosa",
    "ring-target": "Alvo de Anel",
    "float-stone": "Pedra Flutuante",
    "binding-band": "Faixa de Amarração",
    "grip-claw": "Garra de Aperto",
    "blunder-policy": "Seguro de Erro",
    "room-service": "Serviço de Quarto",
    "utility-umbrella": "Guarda-Chuva Utilitário",
    "adrenaline-orb": "Orbe de Adrenalina",
    "destiny-knot": "Nó do Destino",
    "smoke-ball": "Bola de Fumaça",
    "light-ball": "Bola Luminosa",
    "thick-club": "Clava Grossa",
    "soul-dew": "Orvalho da Alma",
    "silk-scarf": "Lenço de Seda",
    "charcoal": "Carvão",
    "mystic-water": "Água Mística",
    "miracle-seed": "Semente Milagrosa",
    "magnet": "Ímã",
    "never-melt-ice": "Gelo Eterno",
    "black-belt": "Faixa Preta",
    "poison-barb": "Farpa Venenosa",
    "soft-sand": "Areia Macia",
    "sharp-beak": "Bico Afiado",
    "twisted-spoon": "Colher Torta",
    "silver-powder": "Pó de Prata",
    "hard-stone": "Pedra Dura",
    "spell-tag": "Amuleto Feitiço",
    "dragon-fang": "Presa de Dragão",
    "black-glasses": "Óculos Escuros",
    "metal-coat": "Revestimento Metálico",
    "fairy-feather": "Pena de Fada",
    "rusted-sword": "Espada Enferrujada",
    "rusted-shield": "Escudo Enferrujado",
    # Berries
    "sitrus-berry": "Fruta Sitrus",
    "oran-berry": "Fruta Oran",
    "lum-berry": "Fruta Lum",
    "cheri-berry": "Fruta Cheri",
    "chesto-berry": "Fruta Chesto",
    "pecha-berry": "Fruta Pecha",
    "rawst-berry": "Fruta Rawst",
    "aspear-berry": "Fruta Aspear",
    "persim-berry": "Fruta Persim",
    "leppa-berry": "Fruta Leppa",
    # Balls
    "master-ball": "Bola Mestra",
    "ultra-ball": "Ultra Bola",
    "great-ball": "Grande Bola",
    "poke-ball": "Poké Bola",
    "quick-ball": "Bola Veloz",
    "dusk-ball": "Bola Crepúsculo",
    "timer-ball": "Bola Cronômetro",
    "net-ball": "Bola Rede",
    "repeat-ball": "Bola Repetição",
    "dive-ball": "Bola Mergulho",
    "nest-ball": "Bola Ninho",
    "level-ball": "Bola Nível",
    "lure-ball": "Bola Isca",
    "heavy-ball": "Bola Pesada",
    "fast-ball": "Bola Rápida",
    "love-ball": "Bola Amor",
    "moon-ball": "Bola Lua",
    "dream-ball": "Bola Sonho",
    "beast-ball": "Bola Criatura",
    "friend-ball": "Bola Amigo",
    "luxury-ball": "Bola Luxo",
    "heal-ball": "Bola Cura",
    "premier-ball": "Bola Premier",
    "safari-ball": "Bola Safari",
    "sport-ball": "Bola Esporte",
    "cherish-ball": "Bola Estimada",
    "park-ball": "Bola Parque",
    # Evolution stones
    "fire-stone": "Pedra do Fogo",
    "water-stone": "Pedra da Água",
    "thunder-stone": "Pedra do Trovão",
    "leaf-stone": "Pedra da Folha",
    "moon-stone": "Pedra da Lua",
    "sun-stone": "Pedra do Sol",
    "shiny-stone": "Pedra Brilhante",
    "dusk-stone": "Pedra do Crepúsculo",
    "dawn-stone": "Pedra do Alvorecer",
    "ice-stone": "Pedra do Gelo",
    "oval-stone": "Pedra Oval",
    "dragon-scale": "Escama de Dragão",
    "prism-scale": "Escama Prisma",
    "protector": "Protetor",
    "reaper-cloth": "Manto Ceifador",
    "linking-cord": "Cabo de Conexão",
    "metal-alloy": "Liga Metálica",
    # Vitamins / Medicine / Training
    "hp-up": "Mais PS",
    "protein": "Proteína",
    "iron": "Ferro",
    "calcium": "Cálcio",
    "zinc": "Zinco",
    "carbos": "Carboidrato",
    "rare-candy": "Doce Raro",
    "pp-up": "Mais PP",
    "pp-max": "PP Máximo",
    "ability-capsule": "Cápsula de Habilidade",
    "ability-patch": "Adesivo de Habilidade",
    "potion": "Poção",
    "super-potion": "Super Poção",
    "hyper-potion": "Hiper Poção",
    "max-potion": "Poção Máxima",
    "full-restore": "Restauração Completa",
    "full-heal": "Cura Total",
    "revive": "Reviver",
    "max-revive": "Reviver Máximo",
    "antidote": "Antídoto",
    "burn-heal": "Cura Queimadura",
    "ice-heal": "Cura Gelo",
    "awakening": "Despertar",
    "paralyze-heal": "Cura Paralisia",
    "ether": "Éter",
    "max-ether": "Éter Máximo",
    "elixir": "Elixir",
    "max-elixir": "Elixir Máximo",
    "macho-brace": "Braçadeira Macho",
    "lucky-egg": "Ovo da Sorte",
    "soothe-bell": "Sino Calmante",
    "amulet-coin": "Moeda Amuleto",
    "everstone": "Pedra Eterna",
    "exp-share": "Compartilhar Exp.",
    "power-weight": "Peso Poderoso",
    "power-bracer": "Braçadeira Poderosa",
    "power-belt": "Cinto Poderoso",
    "power-lens": "Lente Poderosa",
    "power-band": "Faixa Poderosa",
    "power-anklet": "Tornozeleira Poderosa",
    "x-attack": "Ataque X",
    "x-defense": "Defesa X",
    "x-sp-atk": "Atq. Esp. X",
    "x-sp-def": "Def. Esp. X",
    "x-speed": "Velocidade X",
    "x-accuracy": "Precisão X",
    "dire-hit": "Acerto Crítico X",
    "guard-spec": "Guarda Especial",
    "fresh-start-mochi": "Mochi Recomeço",
}

_MINT_PT_PREFIX: dict[str, str] = {
    "lonely": "Solitária",
    "adamant": "Firme",
    "naughty": "Travessa",
    "brave": "Valente",
    "bold": "Ousada",
    "impish": "Agitada",
    "lax": "Relaxada",
    "relaxed": "Tranquila",
    "modest": "Modesta",
    "mild": "Mansa",
    "rash": "Imprudente",
    "quiet": "Quieta",
    "calm": "Calma",
    "gentle": "Gentil",
    "careful": "Cuidadosa",
    "sassy": "Atrevida",
    "timid": "Tímida",
    "hasty": "Apressada",
    "jolly": "Alegre",
    "naive": "Ingênua",
    "serious": "Séria",
}


def localize_item_name_pt_br(identifier: str, name_en: str) -> str:
    """Return Brazilian Portuguese item name with clean fallback to English name."""
    if identifier in ITEM_NAMES_PT_BR:
        return ITEM_NAMES_PT_BR[identifier]
    if identifier.endswith("-mint"):
        base = identifier[:-5]
        if base in _MINT_PT_PREFIX:
            return f"Menta {_MINT_PT_PREFIX[base]}"
    if identifier.endswith("-berry") and name_en.endswith(" Berry"):
        return f"Fruta {name_en[:-6]}"
    if identifier.endswith("-gem"):
        t_key = identifier[:-4]
        if t_key in _TYPE_NAMES:
            return f"Gema {_TYPE_NAMES[t_key][1]}"
    if identifier.endswith("-tera-shard"):
        t_key = identifier[:-11]
        if t_key in _TYPE_NAMES:
            return f"Fragmento Tera {_TYPE_NAMES[t_key][1]}"
    if identifier.endswith("-memory"):
        t_key = identifier[:-7]
        if t_key in _TYPE_NAMES:
            return f"Memória {_TYPE_NAMES[t_key][1]}"
    if identifier in _PLATE_TO_TYPE:
        return f"Placa {_TYPE_NAMES[_PLATE_TO_TYPE[identifier]][1]}"
    return name_en


# ---------------------------------------------------------------------------
# 6. Curated Move Mechanics & Structured Move Synthesizer (ES / PT-BR / EN)
# ---------------------------------------------------------------------------

MOVE_EFFECTS_CURATED: dict[str, tuple[str, str, str]] = {
    "stealth-rock": (
        "Coloca rocas en el campo rival: daña a quien entre (12.5% base, escalado por debilidad a Roca: 3.12% a 50%).",
        "Espalha rochas no campo rival: causa dano na entrada (12.5% base, escalando pela fraqueza a Pedra: 3.12% a 50%).",
        "Sets entry hazard on opposing field: deals 12.5% base HP on switch-in (3.12% to 50% by Rock effectiveness).",
    ),
    "spikes": (
        "Coloca hasta 3 capas de púas (dañan a rivales no voladores al entrar: 12.5% / 16.7% / 25% PS).",
        "Coloca até 3 camadas de espinhos (causam dano a rivais no chão ao entrar: 12.5% / 16.7% / 25% PS).",
        "Lays up to 3 layers of spikes (grounded switch-ins take 12.5% / 16.7% / 25% max HP).",
    ),
    "toxic-spikes": (
        "Coloca hasta 2 capas: 1 capa envenena y 2 capas envenenan gravemente al entrar (absorbido por tipo Veneno).",
        "Coloca até 2 camadas: 1 camada envenena e 2 camadas envenenam gravemente na entrada (absorvido por Venenoso).",
        "Lays up to 2 layers: 1 poisons and 2 badly poison grounded switch-ins (absorbed by Poison types).",
    ),
    "sticky-web": (
        "Coloca una red en el campo rival que baja -1 la Velocidad de los Pokémon en tierra al entrar.",
        "Coloca uma teia no campo rival que reduz -1 a Velocidade de Pokémon no chão ao entrar.",
        "Sets a web on the opposing field that lowers Speed by -1 stage for grounded switch-ins.",
    ),
    "rapid-spin": (
        "Elimina trampas de entrada, Drenadoras y ataduras propias; sube +1 la Velocidad del usuario.",
        "Remove armadilhas de entrada, Leech Seed e prisões próprias; aumenta +1 a Velocidade do usuário.",
        "Removes user-side entry hazards, Leech Seed, and binding; raises user's Speed by +1 stage.",
    ),
    "defog": (
        "Reduce -1 la Evasión del rival y despeja trampas, pantallas rivales y campos activos.",
        "Reduz -1 a Evasão do alvo e remove armadilhas, telas rivais e terrenos ativos.",
        "Lowers target's Evasion by -1 stage and clears entry hazards, opposing screens, and terrains.",
    ),
    "reflect": (
        "Reduce a la mitad (-50% en individuales, -33% en dobles) el daño físico recibido durante 5 turnos (8 con Refleluz).",
        "Reduz o dano físico recebido pela metade (-50% em simples, -33% em duplas) por 5 turnos (8 com Light Clay).",
        "Reduces Physical damage taken by 50% (33% in Doubles) for 5 turns (8 with Light Clay).",
    ),
    "light-screen": (
        "Reduce a la mitad (-50% en individuales, -33% en dobles) el daño especial recibido durante 5 turnos (8 con Refleluz).",
        "Reduz o dano especial recebido pela metade (-50% em simples, -33% em duplas) por 5 turnos (8 com Light Clay).",
        "Reduces Special damage taken by 50% (33% in Doubles) for 5 turns (8 with Light Clay).",
    ),
    "aurora-veil": (
        "Solo usable con nieve/granizo: reduce el daño físico y especial durante 5 turnos (8 con Refleluz).",
        "Usável apenas sob neve/granizo: reduz dano físico e especial por 5 turnos (8 com Light Clay).",
        "Usable only in snow/hail: reduces both Physical and Special damage for 5 turns (8 with Light Clay).",
    ),
    "u-turn": (
        "Tras causar daño, el usuario cambia inmediatamente por un aliado del equipo (pivot).",
        "Após causar dano, o usuário troca imediatamente por um aliado da equipe (pivô).",
        "After dealing damage, the user immediately switches out to an ally (pivot).",
    ),
    "volt-switch": (
        "Tras causar daño, el usuario cambia inmediatamente por un aliado del equipo (pivot).",
        "Após causar dano, o usuário troca imediatamente por um aliado da equipe (pivô).",
        "After dealing damage, the user immediately switches out to an ally (pivot).",
    ),
    "flip-turn": (
        "Tras causar daño, el usuario cambia inmediatamente por un aliado del equipo (pivot).",
        "Após causar dano, o usuário troca imediatamente por um aliado da equipe (pivô).",
        "After dealing damage, the user immediately switches out to an ally (pivot).",
    ),
    "parting-shot": (
        "Baja -1 el Ataque y -1 el Ataque Especial del rival y cambia al usuario por un aliado.",
        "Reduz -1 o Ataque e -1 o Ataque Especial do alvo e troca o usuário por um aliado.",
        "Lowers target's Attack and Sp. Atk by -1 stage, then switches the user out.",
    ),
    "teleport": (
        "Prioridad -6. Cambia de forma segura al usuario por un aliado tras actuar los rivales.",
        "Prioridade -6. Troca com segurança o usuário por um aliado após os rivais agirem.",
        "Priority -6. Safely switches the user out to an ally after opponents move.",
    ),
    "baton-pass": (
        "Cambia al usuario por un aliado transfiriendo sus cambios de estadísticas y Sustituto.",
        "Troca o usuário por um aliado transferindo seus aumentos de atributo e Substitute.",
        "Switches the user out, passing its stat stage changes and Substitute to the incoming ally.",
    ),
    "sunny-day": (
        "Invoca sol intenso 5 turnos (8 con Roca Calor): +50% Fuego, -50% Agua.",
        "Invoca sol intenso por 5 turnos (8 com Heat Rock): +50% Fogo, -50% Água.",
        "Summons harsh sunlight for 5 turns (8 with Heat Rock): +50% Fire, -50% Water.",
    ),
    "rain-dance": (
        "Invoca lluvia 5 turnos (8 con Roca Lluvia): +50% Agua, -50% Fuego; Trueno y Vendaval no fallan.",
        "Invoca chuva por 5 turnos (8 com Damp Rock): +50% Água, -50% Fogo; Thunder e Hurricane não erram.",
        "Summons rain for 5 turns (8 with Damp Rock): +50% Water, -50% Fire; Thunder & Hurricane never miss.",
    ),
    "sandstorm": (
        "Invoca tormenta de arena 5 turnos (8 con Roca Suave): +50% Def. Esp. a Roca; 1/16 PS/turno a otros tipos.",
        "Invoca tempestade de areia por 5 turnos (8 com Smooth Rock): +50% Def. Esp. para Pedra; 1/16 PS/turno aos demais.",
        "Summons sandstorm for 5 turns (8 with Smooth Rock): +50% Sp. Def for Rock; 1/16 HP/turn to non-Rock/Ground/Steel.",
    ),
    "snowscape": (
        "Invoca nieve 5 turnos (8 con Roca Helada): +50% Defensa a Pokémon de tipo Hielo.",
        "Invoca neve por 5 turnos (8 com Icy Rock): +50% Defesa para Pokémon do tipo Gelo.",
        "Summons snow for 5 turns (8 with Icy Rock): boosts Ice-type Defense by +50%.",
    ),
    "hail": (
        "Invoca granizo 5 turnos (8 con Roca Helada): inflige 1/16 PS por turno a Pokémon no tipo Hielo.",
        "Invoca granizo por 5 turnos (8 com Icy Rock): causa 1/16 PS por turno a Pokémon que não sejam Gelo.",
        "Summons hail for 5 turns (8 with Icy Rock): deals 1/16 max HP per turn to non-Ice Pokémon.",
    ),
    "electric-terrain": (
        "Activa Campo Eléctrico 5 turnos (8 con Cubresuelos): +30% Eléctrico y evita sueño en tierra.",
        "Ativa Terreno Elétrico por 5 turnos (8 com Terrain Extender): +30% Elétrico e impede sono no chão.",
        "Sets Electric Terrain for 5 turns (8 with Terrain Extender): +30% Electric moves and prevents sleep on grounded Pokémon.",
    ),
    "grassy-terrain": (
        "Activa Campo de Hierba 5 turnos: +30% Planta, cura 1/16 PS/turno y reduce a la mitad Terremoto.",
        "Ativa Terreno Gramado por 5 turnos: +30% Planta, cura 1/16 PS/turno e reduz Earthquake pela metade.",
        "Sets Grassy Terrain for 5 turns: +30% Grass moves, heals 1/16 HP/turn, and halves Earthquake damage.",
    ),
    "psychic-terrain": (
        "Activa Campo Psíquico 5 turnos: +30% Psíquico y bloquea movimientos con prioridad sobre Pokémon en tierra.",
        "Ativa Terreno Psíquico por 5 turnos: +30% Psíquico e bloqueia golpes com prioridade em Pokémon no chão.",
        "Sets Psychic Terrain for 5 turns: +30% Psychic moves and blocks priority moves against grounded Pokémon.",
    ),
    "misty-terrain": (
        "Activa Campo de Niebla 5 turnos: -50% daño Dragón y evita problemas de estado en tierra.",
        "Ativa Terreno Nebuloso por 5 turnos: -50% dano Dragão e impede problemas de status no chão.",
        "Sets Misty Terrain for 5 turns: halves Dragon damage and prevents status conditions on grounded Pokémon.",
    ),
    "trick-room": (
        "Prioridad -7. Invierte el orden de Velocidad durante 5 turnos (los más lentos actúan primero).",
        "Prioridade -7. Inverte a ordem de Velocidade por 5 turnos (os mais lentos agem primeiro).",
        "Priority -7. Reverses Speed turn order for 5 turns (slower Pokémon move first).",
    ),
    "tailwind": (
        "Duplica (2×) la Velocidad de todo el equipo durante 4 turnos.",
        "Dobra (2×) a Velocidade de toda a equipe por 4 turnos.",
        "Doubles (2×) the Speed of the user's team for 4 turns.",
    ),
    "protect": (
        "Prioridad +4. Protege completamente al usuario ese turno (falla con mayor frecuencia si se usa seguido).",
        "Prioridade +4. Protege totalmente o usuário neste turno (chance reduzida em usos consecutivos).",
        "Priority +4. Completely blocks opposing moves this turn (success rate drops on consecutive uses).",
    ),
    "detect": (
        "Prioridad +4. Protege completamente al usuario ese turno (falla con mayor frecuencia si se usa seguido).",
        "Prioridade +4. Protege totalmente o usuário neste turno (chance reduzida em usos consecutivos).",
        "Priority +4. Completely blocks opposing moves this turn (success rate drops on consecutive uses).",
    ),
    "fake-out": (
        "Prioridad +3. Solo funciona en el primer turno en campo; 100% de hacer retroceder al objetivo.",
        "Prioridade +3. Funciona apenas no primeiro turno em campo; 100% de chance de fazer o alvo recuar.",
        "Priority +3. Works only on the user's first turn out; 100% chance to make the target flinch.",
    ),
    "sucker-punch": (
        "Prioridad +1. Ataca primero, pero falla si el objetivo no selecciona un movimiento ofensivo.",
        "Prioridade +1. Age primeiro, mas falha se o alvo não estiver usando um golpe de dano.",
        "Priority +1. Strikes first, but fails if the target is not using a damaging move.",
    ),
    "extreme-speed": (
        "Prioridad +2. Ataca antes que la mayoría de movimientos con prioridad (+1).",
        "Prioridade +2. Ataca antes da maioria dos golpes com prioridade (+1).",
        "Priority +2. Strikes before standard +1 priority moves.",
    ),
    "knock-off": (
        "+50% (1.5×) de potencia si el objetivo lleva un objeto eliminable, y se lo retira el resto del combate.",
        "+50% (1.5×) de poder se o alvo segurar um item removível, retirando-o pelo resto da batalha.",
        "Deals +50% (1.5×) damage if the target holds a removable item, and knocks it off.",
    ),
    "facade": (
        "Duplica su potencia (140) si el usuario está quemado, paralizado o envenenado; ignora merma de quemadura.",
        "Dobra o poder (140) se o usuário estiver queimado, paralisado ou envenenado; ignora redução de queimadura.",
        "Doubles power to 140 if user is burned, paralyzed, or poisoned; ignores burn Attack drop.",
    ),
    "hex": (
        "Duplica su potencia (130) si el objetivo sufre un problema de estado.",
        "Dobra o poder (130) se o alvo estiver sob algum problema de status.",
        "Doubles power to 130 if the target has a status condition.",
    ),
    "venoshock": (
        "Duplica su potencia (130) si el objetivo está envenenado.",
        "Dobra o poder (130) se o alvo estiver envenenado.",
        "Doubles power to 130 if the target is poisoned.",
    ),
    "acrobatics": (
        "Duplica su potencia (110) si el usuario no lleva objeto equipado.",
        "Dobra o poder (110) se o usuário não estiver segurando nenhum item.",
        "Doubles power to 110 if the user is not holding an item.",
    ),
    "body-press": (
        "Calcula el daño usando la Defensa del usuario en lugar de su Ataque.",
        "Calcula o dano usando a Defesa do usuário em vez do Ataque.",
        "Calculates damage using the user's Defense stat instead of Attack.",
    ),
    "foul-play": (
        "Calcula el daño usando el Ataque del objetivo en lugar del Ataque del usuario.",
        "Calcula o dano usando o Ataque do alvo em vez do Ataque do usuário.",
        "Calculates damage using the target's Attack stat instead of the user's.",
    ),
    "psyshock": (
        "Ataque especial que calcula el daño contra la Defensa física del objetivo.",
        "Golpe especial que calcula o dano contra a Defesa física do alvo.",
        "Special attack that inflicts damage using the target's Defense instead of Sp. Def.",
    ),
    "psystrike": (
        "Ataque especial que calcula el daño contra la Defensa física del objetivo.",
        "Golpe especial que calcula o dano contra a Defesa física do alvo.",
        "Special attack that inflicts damage using the target's Defense instead of Sp. Def.",
    ),
    "secret-sword": (
        "Ataque especial que calcula el daño contra la Defensa física del objetivo.",
        "Golpe especial que calcula o dano contra a Defesa física do alvo.",
        "Special attack that inflicts damage using the target's Defense instead of Sp. Def.",
    ),
    "freeze-dry": (
        "10% de congelar al objetivo. Es supereficaz (2×) contra el tipo Agua.",
        "10% de chance de congelar o alvo. É supereficaz (2×) contra o tipo Água.",
        "10% chance to freeze the target. Super-effective (2×) against Water types.",
    ),
    "scald": (
        "30% de probabilidad de quemar al objetivo; descongela al usuario y al objetivo.",
        "30% de chance de queimar o alvo; descongela o usuário e o alvo.",
        "30% chance to burn the target; thaws frozen user or target.",
    ),
    "wicked-blow": (
        "Siempre acierta golpe crítico (ignora subidas de Defensa del rival y bajadas de Ataque propias).",
        "Sempre acerta golpe crítico (ignora aumentos de Defesa do alvo e quedas de Ataque próprias).",
        "Always lands a critical hit (ignores target's Defense boosts and user's Attack drops).",
    ),
    "surging-strikes": (
        "Golpea 3 veces y cada golpe es siempre crítico.",
        "Acerta 3 vezes e cada acerto é sempre golpe crítico.",
        "Hits 3 times, and every hit is guaranteed to be a critical hit.",
    ),
    "flower-trick": (
        "Nunca falla y siempre acierta golpe crítico.",
        "Nunca erra e sempre acerta golpe crítico.",
        "Never misses and always lands a critical hit.",
    ),
    "frost-breath": (
        "Siempre acierta golpe crítico.",
        "Sempre acerta golpe crítico.",
        "Always lands a critical hit.",
    ),
    "storm-throw": (
        "Siempre acierta golpe crítico.",
        "Sempre acerta golpe crítico.",
        "Always lands a critical hit.",
    ),
    "substitute": (
        "Crea un señuelo usando 25% (1/4) de los PS máx. que absorbe ataques y problemas de estado.",
        "Cria um substituto usando 25% (1/4) dos PS máx. que absorve golpes e efeitos de status.",
        "Creates a decoy using 25% (1/4) max HP that absorbs attacks and status conditions.",
    ),
    "encore": (
        "Obliga al objetivo a repetir su último movimiento durante 3 turnos.",
        "Obriga o alvo a repetir seu último golpe por 3 turnos.",
        "Forces the target to repeat its last used move for 3 turns.",
    ),
    "taunt": (
        "Impide al objetivo usar movimientos de Estado durante 3 turnos.",
        "Impede o alvo de usar golpes de Status por 3 turnos.",
        "Prevents the target from using Status moves for 3 turns.",
    ),
    "toxic": (
        "Envenena gravemente al objetivo (el daño aumenta cada turno); nunca falla si lo usa un tipo Veneno.",
        "Envenena gravemente o alvo (o dano aumenta a cada turno); nunca erra se usado por tipo Venenoso.",
        "Badly poisons the target (escalating damage each turn); never misses when used by Poison types.",
    ),
    "will-o-wisp": (
        "Quema al objetivo (1/16 PS por turno y reduce a la mitad su daño físico).",
        "Queima o alvo (1/16 PS por turno e reduz pela metade o dano físico).",
        "Burns the target (1/16 max HP per turn and halves Physical damage).",
    ),
    "thunder-wave": (
        "Paraliza al objetivo (-50% Velocidad y 25% de no poder atacar); no afecta a Tierra ni Eléctrico.",
        "Paralisa o alvo (-50% Velocidade e 25% de não atacar); não afeta Terrestre nem Elétrico.",
        "Paralyzes the target (halves Speed and 25% chance to be immobilized); fails on Ground/Electric.",
    ),
    "spore": (
        "Duerme al objetivo (100% de precisión; no afecta a tipo Planta ni Gafas Protectoras).",
        "Faz o alvo dormir (100% de precisão; não afeta tipo Planta nem Safety Goggles).",
        "Puts the target to sleep (100% accuracy; blocked by Grass types and Safety Goggles).",
    ),
    "roost": (
        "Recupera el 50% de los PS máx.; pierde el tipo Volador hasta el final del turno.",
        "Recupera 50% dos PS máx.; perde o tipo Voador até o final do turno.",
        "Restores 50% of max HP; removes the user's Flying type until the end of the turn.",
    ),
    "recover": (
        "Recupera el 50% de los PS máx. del usuario.",
        "Recupera 50% dos PS máx. do usuário.",
        "Restores 50% of the user's max HP.",
    ),
    "slack-off": (
        "Recupera el 50% de los PS máx. del usuario.",
        "Recupera 50% dos PS máx. do usuário.",
        "Restores 50% of the user's max HP.",
    ),
    "soft-boiled": (
        "Recupera el 50% de los PS máx. del usuario.",
        "Recupera 50% dos PS máx. do usuário.",
        "Restores 50% of the user's max HP.",
    ),
    "synthesis": (
        "Recupera 50% PS (66.7% bajo sol; 25% en lluvia, arena o nieve).",
        "Recupera 50% PS (66.7% sob sol; 25% em chuva, areia ou neve).",
        "Restores 50% max HP (66.7% in sun; 25% in rain, sand, or snow).",
    ),
    "moonlight": (
        "Recupera 50% PS (66.7% bajo sol; 25% en lluvia, arena o nieve).",
        "Recupera 50% PS (66.7% sob sol; 25% em chuva, areia ou neve).",
        "Restores 50% max HP (66.7% in sun; 25% in rain, sand, or snow).",
    ),
    "morning-sun": (
        "Recupera 50% PS (66.7% bajo sol; 25% en lluvia, arena o nieve).",
        "Recupera 50% PS (66.7% sob sol; 25% em chuva, areia ou neve).",
        "Restores 50% max HP (66.7% in sun; 25% in rain, sand, or snow).",
    ),
    "wish": (
        "Al final del turno siguiente, recupera el 50% de los PS máx. del usuario al Pokémon activo.",
        "Ao final do próximo turno, cura 50% dos PS máx. do usuário no Pokémon ativo.",
        "At the end of the next turn, heals the active ally for 50% of the user's max HP.",
    ),
    "leech-seed": (
        "Drena 1/8 (12.5%) de los PS máx. del rival cada turno para curar al usuario (no afecta a Planta).",
        "Drena 1/8 (12.5%) dos PS máx. do alvo por turno para curar o usuário (não afeta tipo Planta).",
        "Drains 1/8 (12.5%) of the target's max HP each turn to heal the user (fails on Grass types).",
    ),
    "earthquake": (
        "Golpea a todos los Pokémon adyacentes; inflige doble daño si el objetivo está bajo tierra (Excavar).",
        "Atinge todos os Pokémon adjacentes; causa dano dobrado em alvos usando Dig.",
        "Hits all adjacent Pokémon; deals double damage to targets using Dig.",
    ),
    "explosion": (
        "Debilita al usuario tras causar daño masivo a todos los Pokémon adyacentes.",
        "Nocauteia o usuário após causar dano massivo a todos os Pokémon adjacentes.",
        "Faints the user after dealing massive damage to all adjacent Pokémon.",
    ),
    "self-destruct": (
        "Debilita al usuario tras causar daño masivo a todos los Pokémon adyacentes.",
        "Nocauteia o usuário após causar dano massivo a todos os Pokémon adjacentes.",
        "Faints the user after dealing massive damage to all adjacent Pokémon.",
    ),
    "population-bomb": (
        "Golpea hasta 10 veces seguidas (comprueba precisión en cada golpe).",
        "Acerta até 10 vezes seguidas (verifica precisão em cada golpe).",
        "Hits up to 10 consecutive times (each hit checks accuracy independently).",
    ),
    "rage-fist": (
        "Su potencia aumenta +50 por cada golpe recibido por el usuario durante el combate (hasta 350).",
        "Seu poder aumenta +50 a cada golpe sofrido pelo usuário durante a batalha (até 350).",
        "Base power increases by +50 for each time the user has been hit in battle (up to 350).",
    ),
    "last-respects": (
        "Su potencia aumenta +50 por cada aliado debilitado en tu equipo.",
        "Seu poder aumenta +50 para cada aliado nocauteado na sua equipe.",
        "Base power increases by +50 for each fainted ally in the user's party.",
    ),
    "make-it-rain": (
        "Golpea a ambos rivales en dobles y baja -1 el Ataque Especial del usuario.",
        "Atinge ambos os rivais em duplas e reduz -1 o Ataque Especial do usuário.",
        "Hits all opposing Pokémon and lowers the user's Sp. Atk by -1 stage.",
    ),
    "salt-cure": (
        "Inflige 1/8 (12.5%) de PS cada turno al objetivo (1/4 / 25% si es tipo Agua o Acero).",
        "Causa 1/8 (12.5%) dos PS por turno ao alvo (1/4 / 25% se for tipo Água ou Aço).",
        "Deals 1/8 (12.5%) max HP per turn to the target (1/4 / 25% to Water and Steel types).",
    ),
    "shed-tail": (
        "Usa el 50% de los PS máx. para crear un Sustituto y cambiar inmediatamente por un aliado.",
        "Usa 50% dos PS máx. para criar um Substitute e trocar imediatamente por um aliado.",
        "Spends 50% max HP to create a Substitute and immediately switch to an ally.",
    ),
    "revival-blessing": (
        "Revive a un aliado debilitado del equipo con el 50% de sus PS máximos.",
        "Revive um aliado nocauteado da equipe com 50% dos seus PS máximos.",
        "Revives a fainted party ally with 50% of its max HP.",
    ),
}

_AILMENT_LABELS: dict[int, tuple[str, str, str]] = {
    1: ("paralizar", "paralisar", "paralyze"),
    2: ("dormir", "fazer dormir", "put to sleep"),
    3: ("congelar", "congelar", "freeze"),
    4: ("quemar", "queimar", "burn"),
    5: ("envenenar", "envenenar", "poison"),
    6: ("confundir", "confundir", "confuse"),
    7: ("enamorar", "apaixonar", "infatuate"),
    8: ("atrapar (daño por turno)", "prender (dano por turno)", "trap (damage over time)"),
    18: ("drenar PS por turno", "drenar PS por turno", "seed (drain HP each turn)"),
}


def _fmt_stat_list(changes: list[tuple[int, int]], lang: str) -> str:
    table = {"es": _STAT_NAMES_ES, "pt_BR": _STAT_NAMES_PT, "en": _STAT_NAMES_EN}[lang]
    parts: list[str] = []
    for stat_id, delta in changes:
        sname = table.get(stat_id)
        if not sname:
            continue
        sign = f"+{delta}" if delta > 0 else str(delta)
        parts.append(f"{sign} {sname}")
    return ", ".join(parts)


def synthesize_move_effects(
    identifier: str,
    *,
    damage_class: str,
    priority: int,
    target_id: int,
    effect_chance: int | None,
    meta: dict[str, str] | None,
    stat_changes: list[tuple[int, int]],
    prose_en_raw: str,
) -> tuple[str, str, str]:
    """Synthesize concise, exact (effect_es, effect_pt_br, effect_en) for a move."""
    if identifier in MOVE_EFFECTS_CURATED:
        return MOVE_EFFECTS_CURATED[identifier]

    es_parts: list[str] = []
    pt_parts: list[str] = []
    en_parts: list[str] = []

    if priority != 0:
        sign = f"+{priority}" if priority > 0 else str(priority)
        es_parts.append(f"Prioridad {sign}")
        pt_parts.append(f"Prioridade {sign}")
        en_parts.append(f"Priority {sign}")

    meta_cat = int(meta["meta_category_id"]) if meta and meta.get("meta_category_id") else 0
    ailment_id = int(meta["meta_ailment_id"]) if meta and meta.get("meta_ailment_id") else 0
    min_hits = int(meta["min_hits"]) if meta and meta.get("min_hits") else 0
    max_hits = int(meta["max_hits"]) if meta and meta.get("max_hits") else 0
    drain = int(meta["drain"]) if meta and meta.get("drain") else 0
    healing = int(meta["healing"]) if meta and meta.get("healing") else 0
    crit_rate = int(meta["crit_rate"]) if meta and meta.get("crit_rate") else 0
    ailment_chance = int(meta["ailment_chance"]) if meta and meta.get("ailment_chance") else 0
    flinch_chance = int(meta["flinch_chance"]) if meta and meta.get("flinch_chance") else 0
    stat_chance = int(meta["stat_chance"]) if meta and meta.get("stat_chance") else 0

    # OHKO
    if meta_cat == 9:
        es_parts.append("Debilita de un golpe si acierta (ignora estadísticas)")
        pt_parts.append("Nocauteia em um golpe se acertar")
        en_parts.append("One-hit KO if it connects")

    # Multi-hit
    if min_hits and max_hits:
        if min_hits == max_hits:
            es_parts.append(f"Golpea {min_hits} veces")
            pt_parts.append(f"Acerta {min_hits} vezes")
            en_parts.append(f"Hits {min_hits} times")
        else:
            es_parts.append(f"Golpea {min_hits}–{max_hits} veces")
            pt_parts.append(f"Acerta {min_hits}–{max_hits} vezes")
            en_parts.append(f"Hits {min_hits}–{max_hits} times")

    # High / Guaranteed crit
    if crit_rate >= 6:
        es_parts.append("Siempre acierta golpe crítico")
        pt_parts.append("Sempre acerta golpe crítico")
        en_parts.append("Always lands a critical hit")
    elif crit_rate >= 1:
        es_parts.append("Alto índice de golpe crítico (+1 nivel)")
        pt_parts.append("Alta taxa de golpe crítico (+1 estágio)")
        en_parts.append("High critical-hit ratio (+1 stage)")

    # Ailments
    if ailment_id in _AILMENT_LABELS:
        a_es, a_pt, a_en = _AILMENT_LABELS[ailment_id]
        pct = ailment_chance or (effect_chance if damage_class != "status" else 0)
        if pct and pct < 100:
            es_parts.append(f"{pct}% de {a_es} al objetivo")
            pt_parts.append(f"{pct}% de chance de {a_pt} o alvo")
            en_parts.append(f"{pct}% chance to {a_en} the target")
        elif damage_class != "status" and pct == 100:
            es_parts.append(f"100% de {a_es} al objetivo")
            pt_parts.append(f"100% de chance de {a_pt} o alvo")
            en_parts.append(f"100% chance to {a_en} the target")
        elif damage_class == "status":
            es_parts.append(f"Provoca {a_es} en el objetivo")
            pt_parts.append(f"Causa {a_pt} no alvo")
            en_parts.append(f"Inflicts {a_en} on the target")

    # Flinch
    if flinch_chance > 0:
        es_parts.append(f"{flinch_chance}% de hacer retroceder al objetivo")
        pt_parts.append(f"{flinch_chance}% de chance de fazer o alvo recuar")
        en_parts.append(f"{flinch_chance}% chance to make the target flinch")

    # Stat changes
    if stat_changes:
        s_es = _fmt_stat_list(stat_changes, "es")
        s_pt = _fmt_stat_list(stat_changes, "pt_BR")
        s_en = _fmt_stat_list(stat_changes, "en")
        affects_user = (
            target_id in (7, 5, 13)
            or meta_cat == 7
            or (meta_cat == 2 and all(d > 0 for _, d in stat_changes))
        )
        pct = stat_chance or (effect_chance if (damage_class != "status" and not ailment_id and not flinch_chance) else 0)
        if affects_user:
            if pct and pct < 100:
                es_parts.append(f"{pct}% de modificar al usuario ({s_es})")
                pt_parts.append(f"{pct}% de alterar o usuário ({s_pt})")
                en_parts.append(f"{pct}% chance to alter user's stats ({s_en})")
            else:
                es_parts.append(f"Usuario: {s_es}")
                pt_parts.append(f"Usuário: {s_pt}")
                en_parts.append(f"User: {s_en}")
        else:
            if pct and pct < 100:
                es_parts.append(f"{pct}% de modificar al objetivo ({s_es})")
                pt_parts.append(f"{pct}% de alterar o alvo ({s_pt})")
                en_parts.append(f"{pct}% chance to alter target's stats ({s_en})")
            else:
                es_parts.append(f"Objetivo: {s_es}")
                pt_parts.append(f"Alvo: {s_pt}")
                en_parts.append(f"Target: {s_en}")

    # Drain / Recoil
    if drain > 0:
        es_parts.append(f"Recupera {drain}% del daño infligido")
        pt_parts.append(f"Recupera {drain}% do dano causado")
        en_parts.append(f"Restores {drain}% of damage dealt")
    elif drain < 0:
        rec = abs(drain)
        es_parts.append(f"Retroceso: recibe {rec}% del daño infligido")
        pt_parts.append(f"Recuo: sofre {rec}% do dano causado")
        en_parts.append(f"Recoil: user takes {rec}% of damage dealt")

    # Healing
    if healing > 0:
        es_parts.append(f"Recupera {healing}% de los PS máx.")
        pt_parts.append(f"Recupera {healing}% dos PS máx.")
        en_parts.append(f"Restores {healing}% of max HP")

    # Force switch
    if meta_cat == 12:
        es_parts.append("Obliga al objetivo a cambiar por un aliado")
        pt_parts.append("Força o alvo a trocar por um aliado")
        en_parts.append("Forces the target to switch out")

    # Multi-target in doubles
    if target_id == 11:
        es_parts.append("Golpea a todos los rivales en dobles")
        pt_parts.append("Atinge todos os rivais em duplas")
        en_parts.append("Hits all opposing Pokémon in Doubles")
    elif target_id == 9:
        es_parts.append("Golpea a todos los demás Pokémon en campo")
        pt_parts.append("Atinge todos os outros Pokémon em campo")
        en_parts.append("Hits all other Pokémon on the field")

    clean_prose_en = _sanitize_pokeapi_prose(prose_en_raw, effect_chance=effect_chance)
    is_generic_en = clean_prose_en.lower() in (
        "inflicts regular damage with no additional effect.",
        "inflicts regular damage.",
        "",
    )

    eff_es = ". ".join(es_parts) + ("." if es_parts else "")
    eff_pt = ". ".join(pt_parts) + ("." if pt_parts else "")

    if en_parts:
        eff_en = ". ".join(en_parts) + "."
    elif not is_generic_en:
        eff_en = clean_prose_en
    else:
        eff_en = ""

    return (eff_es, eff_pt, eff_en)


# ---------------------------------------------------------------------------
# 7. Curated Abilities Mechanics Catalog (ES / PT-BR / EN)
# ---------------------------------------------------------------------------

ABILITY_EFFECTS_CURATED: dict[str, tuple[str, str, str]] = {
    "stench": (
        "Añade un 10% de probabilidad de hacer retroceder al objetivo al infligir daño directo.",
        "Adiciona 10% de chance de fazer o alvo recuar ao causar dano direto.",
        "Gives damaging moves a 10% chance to make the target flinch.",
    ),
    "intimidate": (
        "Al entrar al combate, reduce -1 el Ataque de todos los Pokémon rivales.",
        "Ao entrar em batalha, reduz -1 o Ataque de todos os Pokémon rivais.",
        "Lowers the Attack of all opposing Pokémon by -1 stage upon entering battle.",
    ),
    "huge-power": (
        "Duplica (2×) el Ataque físico del Pokémon en combate.",
        "Dobra (2×) o Ataque físico do Pokémon em batalha.",
        "Doubles (2×) the Pokémon's Attack stat in battle.",
    ),
    "pure-power": (
        "Duplica (2×) el Ataque físico del Pokémon en combate.",
        "Dobra (2×) o Ataque físico do Pokémon em batalha.",
        "Doubles (2×) the Pokémon's Attack stat in battle.",
    ),
    "technician": (
        "+50% (1.5×) de potencia a todos los movimientos con potencia base de 60 o menos.",
        "+50% (1.5×) de poder em todos os golpes com poder base de 60 ou menos.",
        "Boosts moves with 60 or less base power by +50% (1.5×).",
    ),
    "sheer-force": (
        "+30% (1.3×) a movimientos con efectos secundarios, anulando dichos efectos (y el retroceso de Vidaesfera).",
        "+30% (1.3×) em golpes com efeitos secundários, anulando esses efeitos (e o recuo de Life Orb).",
        "Boosts moves with secondary effects by +30% (1.3×), removing those effects (and Life Orb recoil).",
    ),
    "tough-claws": (
        "+30% (1.3×) de potencia a todos los movimientos que hacen contacto.",
        "+30% (1.3×) de poder em todos os golpes que fazem contato.",
        "Boosts contact moves by +30% (1.3×).",
    ),
    "adaptability": (
        "Aumenta la bonificación por mismo tipo (STAB) de 1.5× a 2×.",
        "Aumenta o bônus do mesmo tipo (STAB) de 1.5× para 2×.",
        "Increases Same-Type Attack Bonus (STAB) from 1.5× to 2×.",
    ),
    "regenerator": (
        "Recupera 1/3 (33.3%) de los PS máximos cada vez que sale del combate.",
        "Recupera 1/3 (33.3%) dos PS máximos sempre que sai de batalha.",
        "Restores 1/3 (33.3%) of max HP whenever the Pokémon switches out.",
    ),
    "multiscale": (
        "Reduce a la mitad (-50% / 0.5×) el daño recibido cuando tiene los PS al 100%.",
        "Reduz pela metade (-50% / 0.5×) o dano sofrido estando com 100% de PS.",
        "Halves (-50% / 0.5×) incoming damage when at 100% HP.",
    ),
    "shadow-shield": (
        "Reduce a la mitad (-50% / 0.5×) el daño recibido con PS al 100% (no puede ser ignorada).",
        "Reduz pela metade (-50% / 0.5×) o dano sofrido com 100% de PS (não pode ser ignorada).",
        "Halves (-50% / 0.5×) incoming damage at 100% HP (cannot be ignored).",
    ),
    "flame-body": (
        "30% de probabilidad de quemar al atacante al recibir un golpe de contacto (reduce a la mitad pasos de huevo).",
        "30% de chance de queimar o atacante ao sofrer contato (reduz pela metade passos para chocar ovos).",
        "30% chance to burn an attacker on contact (halves steps needed to hatch Eggs).",
    ),
    "static": (
        "30% de probabilidad de paralizar al atacante al recibir un golpe de contacto.",
        "30% de chance de paralisar o atacante ao sofrer um golpe de contato.",
        "30% chance to paralyze an attacker on contact.",
    ),
    "poison-point": (
        "30% de probabilidad de envenenar al atacante al recibir un golpe de contacto.",
        "30% de chance de envenenar o atacante ao sofrer um golpe de contato.",
        "30% chance to poison an attacker on contact.",
    ),
    "effect-spore": (
        "30% de causar estado al contacto (11% sueño, 10% parálisis, 9% veneno).",
        "30% de causar status no contato (11% sono, 10% paralisia, 9% veneno).",
        "30% chance to inflict a status on contact (11% sleep, 10% paralysis, 9% poison).",
    ),
    "serene-grace": (
        "Duplica (2×) la probabilidad de que se activen los efectos secundarios de los movimientos.",
        "Dobra (2×) a chance de ativação dos efeitos secundários dos golpes.",
        "Doubles (2×) the probability of secondary effects on the user's moves.",
    ),
    "iron-fist": (
        "+20% (1.2×) de potencia a los movimientos basados en puños.",
        "+20% (1.2×) de poder em golpes baseados em socos.",
        "Boosts punching moves by +20% (1.2×).",
    ),
    "strong-jaw": (
        "+50% (1.5×) de potencia a los movimientos basados en mordiscos.",
        "+50% (1.5×) de poder em golpes baseados em mordidas.",
        "Boosts biting moves by +50% (1.5×).",
    ),
    "mega-launcher": (
        "+50% (1.5×) de potencia a los movimientos de pulsos y auras (Esfera Aural, Pulso Umbrío, etc.).",
        "+50% (1.5×) de poder em golpes de pulso e aura (Aura Sphere, Dark Pulse, etc.).",
        "Boosts pulse and aura moves (Aura Sphere, Dark Pulse, etc.) by +50% (1.5×).",
    ),
    "sharpness": (
        "+50% (1.5×) de potencia a los movimientos cortantes (Tajo Umbrío, Espada Santa, etc.).",
        "+50% (1.5×) de poder em golpes cortantes (Night Slash, Sacred Sword, etc.).",
        "Boosts slicing moves (Night Slash, Sacred Sword, etc.) by +50% (1.5×).",
    ),
    "reckless": (
        "+20% (1.2×) de potencia a los movimientos con daño de retroceso.",
        "+20% (1.2×) de poder em golpes com dano de recuo.",
        "Boosts moves with recoil or crash damage by +20% (1.2×).",
    ),
    "sand-force": (
        "+30% (1.3×) a movimientos de tipo Roca, Tierra y Acero en tormenta de arena; inmune al daño de arena.",
        "+30% (1.3×) em golpes Pedra, Terrestre e Aço na tempestade de areia; imune ao dano da areia.",
        "Boosts Rock, Ground, and Steel moves by +30% (1.3×) in sandstorm; immune to sand damage.",
    ),
    "analytic": (
        "+30% (1.3×) de potencia si el usuario actúa después que el objetivo en ese turno.",
        "+30% (1.3×) de poder se o usuário agir depois do alvo no turno.",
        "Boosts move power by +30% (1.3×) if the user moves last in the turn.",
    ),
    "tinted-lens": (
        "Duplica (2×) el daño de los ataques poco eficaces del usuario.",
        "Dobra (2×) o dano dos golpes pouco eficazes do usuário.",
        "Doubles (2×) the damage of the user's not-very-effective moves.",
    ),
    "sniper": (
        "Los golpes críticos infligen 2.25× de daño en lugar del 1.5× estándar.",
        "Golpes críticos causam 2.25× de dano em vez do padrão 1.5×.",
        "Critical hits deal 2.25× damage instead of the standard 1.5×.",
    ),
    "skill-link": (
        "Los movimientos multigolpe (2–5 golpes) aciertan siempre el máximo de 5 golpes.",
        "Golpes de múltiplos acertos (2–5) acertam sempre o máximo de 5 golpes.",
        "Multi-hit moves (2–5 hits) always strike the maximum 5 times.",
    ),
    "hustle": (
        "+50% (1.5×) al Ataque físico, pero reduce -20% (0.8×) la precisión de ataques físicos.",
        "+50% (1.5×) no Ataque físico, mas reduz -20% (0.8×) a precisão dos golpes físicos.",
        "Boosts Attack by +50% (1.5×), but lowers accuracy of Physical moves by -20% (0.8×).",
    ),
    "guts": (
        "+50% (1.5×) al Ataque al sufrir un problema de estado; ignora la reducción de Ataque por quemadura.",
        "+50% (1.5×) no Ataque sob problema de status; ignora a redução de Ataque por queimadura.",
        "Boosts Attack by +50% (1.5×) when statused; ignores burn's Attack penalty.",
    ),
    "marvel-scale": (
        "+50% (1.5×) a la Defensa al sufrir un problema de estado.",
        "+50% (1.5×) na Defesa sob problema de status.",
        "Boosts Defense by +50% (1.5×) when affected by a status condition.",
    ),
    "quick-feet": (
        "+50% (1.5×) a la Velocidad al sufrir un problema de estado; ignora la merma de Velocidad por parálisis.",
        "+50% (1.5×) na Velocidade sob problema de status; ignora a redução de paralisia.",
        "Boosts Speed by +50% (1.5×) when statused; ignores paralysis Speed drop.",
    ),
    "toxic-boost": (
        "+50% (1.5×) al daño físico mientras el usuario está envenenado.",
        "+50% (1.5×) no dano físico enquanto o usuário estiver envenenado.",
        "Boosts Physical attack power by +50% (1.5×) while poisoned.",
    ),
    "flare-boost": (
        "+50% (1.5×) al daño especial mientras el usuario está quemado.",
        "+50% (1.5×) no dano especial enquanto o usuário estiver queimado.",
        "Boosts Special attack power by +50% (1.5×) while burned.",
    ),
    "solar-power": (
        "+50% (1.5×) al Ataque Especial bajo sol intenso, pero pierde 1/8 (12.5%) de PS cada turno.",
        "+50% (1.5×) no Ataque Especial sob sol intenso, mas perde 1/8 (12.5%) de PS por turno.",
        "Boosts Sp. Atk by +50% (1.5×) in harsh sunlight, losing 1/8 (12.5%) max HP per turn.",
    ),
    "swift-swim": (
        "Duplica (2×) la Velocidad durante la lluvia.",
        "Dobra (2×) a Velocidade durante a chuva.",
        "Doubles (2×) Speed in rain.",
    ),
    "chlorophyll": (
        "Duplica (2×) la Velocidad bajo sol intenso.",
        "Dobra (2×) a Velocidade sob sol intenso.",
        "Doubles (2×) Speed in harsh sunlight.",
    ),
    "sand-rush": (
        "Duplica (2×) la Velocidad en tormenta de arena y otorga inmunidad al daño de arena.",
        "Dobra (2×) a Velocidade em tempestade de areia e concede imunidade ao dano da areia.",
        "Doubles (2×) Speed in sandstorm and grants immunity to sandstorm damage.",
    ),
    "slush-rush": (
        "Duplica (2×) la Velocidad bajo nieve o granizo.",
        "Dobra (2×) a Velocidade sob neve ou granizo.",
        "Doubles (2×) Speed in snow or hail.",
    ),
    "surge-surfer": (
        "Duplica (2×) la Velocidad sobre Campo Eléctrico.",
        "Dobra (2×) a Velocidade sobre Terreno Elétrico.",
        "Doubles (2×) Speed on Electric Terrain.",
    ),
    "unburden": (
        "Duplica (2×) la Velocidad al consumir o perder el objeto equipado (hasta salir del campo).",
        "Dobra (2×) a Velocidade ao consumir ou perder o item equipado (até sair de campo).",
        "Doubles (2×) Speed after consuming or losing its held item until switching out.",
    ),
    "speed-boost": (
        "Sube +1 la Velocidad al final de cada turno en combate.",
        "Aumenta +1 a Velocidade ao final de cada turno em batalha.",
        "Raises Speed by +1 stage at the end of every turn.",
    ),
    "prankster": (
        "Añade +1 de prioridad a movimientos de Estado (no surten efecto contra rivales de tipo Siniestro).",
        "Concede +1 de prioridade a golpes de Status (não afetam rivais do tipo Sombrio).",
        "Gives +1 priority to Status moves (fails against Dark-type targets).",
    ),
    "gale-wings": (
        "Añade +1 de prioridad a movimientos de tipo Volador cuando tiene los PS al 100%.",
        "Concede +1 de prioridade a golpes tipo Voador estando com 100% de PS.",
        "Gives +1 priority to Flying-type moves when at 100% HP.",
    ),
    "triage": (
        "Añade +3 de prioridad a movimientos que restauran PS (Síntesis, Beso Drenaje, Gigadrenado, etc.).",
        "Concede +3 de prioridade a golpes de cura (Synthesis, Draining Kiss, Giga Drain, etc.).",
        "Gives +3 priority to HP-restoring moves (Synthesis, Draining Kiss, Giga Drain, etc.).",
    ),
    "magic-guard": (
        "Solo puede recibir daño por ataques directos (inmune a trampas, veneno, quemadura, clima y Vidaesfera).",
        "Só sofre dano de ataques diretos (imune a armadilhas, veneno, queimadura, clima e Life Orb).",
        "Takes damage only from direct attacks (immune to hazards, status, weather, recoil, and Life Orb).",
    ),
    "magic-bounce": (
        "Refleja hacia el rival los movimientos de Estado dirigidos (Trampa Rocas, Mofa, Fuego Fatuo, etc.).",
        "Reflete de volta ao rival golpes de Status (Stealth Rock, Taunt, Will-O-Wisp, etc.).",
        "Bounces back targeted Status moves (Stealth Rock, Taunt, Will-O-Wisp, etc.) to the user.",
    ),
    "unaware": (
        "Ignora los cambios de estadísticas del rival al atacar y al defender.",
        "Ignora as alterações de atributos do rival ao atacar e ao defender.",
        "Ignores the opponent's stat stage changes when attacking and taking hits.",
    ),
    "contrary": (
        "Invierte todos los cambios de estadísticas (+ pasa a − y − pasa a +).",
        "Inverte todas as alterações de atributos (+ vira − e − vira +).",
        "Reverses all stat stage changes (raises become drops and vice versa).",
    ),
    "simple": (
        "Duplica (2×) cualquier subida o bajada de estadísticas del usuario.",
        "Dobra (2×) qualquer aumento ou redução de atributos do usuário.",
        "Doubles (2×) all stat stage raises and drops on this Pokémon.",
    ),
    "sturdy": (
        "Sobrevive siempre con 1 PS a un golpe letal si tiene los PS al 100%; inmune a movimientos fulminantes (OHKO).",
        "Sobrevive sempre com 1 PS a um golpe letal com 100% de PS; imune a golpes OHKO.",
        "Survives any KO hit with 1 HP when at 100% HP; immune to OHKO moves.",
    ),
    "levitate": (
        "Otorga inmunidad total a movimientos de tipo Tierra, Púas, Púas Tóxicas y Red Viscosa.",
        "Concede imunidade total a golpes tipo Terrestre, Spikes, Toxic Spikes e Sticky Web.",
        "Grants full immunity to Ground-type moves, Spikes, Toxic Spikes, and Sticky Web.",
    ),
    "flash-fire": (
        "Inmunidad a ataques de tipo Fuego; al absorber uno, potencia +50% (1.5×) los ataques de Fuego propios.",
        "Imunidade a golpes tipo Fogo; ao absorver um, fortalece +50% (1.5×) os próprios golpes de Fogo.",
        "Immune to Fire moves; absorbing one boosts the holder's Fire moves by +50% (1.5×).",
    ),
    "water-absorb": (
        "Inmunidad a tipo Agua; recupera 25% (1/4) de los PS máx. al recibir un ataque de Agua.",
        "Imunidade a tipo Água; recupera 25% (1/4) dos PS máx. ao sofrer golpe de Água.",
        "Immune to Water moves; heals 25% (1/4) max HP when hit by a Water move.",
    ),
    "volt-absorb": (
        "Inmunidad a tipo Eléctrico; recupera 25% (1/4) de los PS máx. al recibir un ataque Eléctrico.",
        "Imunidade a tipo Elétrico; recupera 25% (1/4) dos PS máx. ao sofrer golpe Elétrico.",
        "Immune to Electric moves; heals 25% (1/4) max HP when hit by an Electric move.",
    ),
    "earth-eater": (
        "Inmunidad a tipo Tierra; recupera 25% (1/4) de los PS máx. al recibir un ataque de Tierra.",
        "Imunidade a tipo Terrestre; recupera 25% (1/4) dos PS máx. ao sofrer golpe Terrestre.",
        "Immune to Ground moves; heals 25% (1/4) max HP when hit by a Ground move.",
    ),
    "dry-skin": (
        "Inmune a Agua (+25% PS), recibe +25% (1.25×) de Fuego; recupera 1/8 PS en lluvia y pierde 1/8 en sol.",
        "Imune a Água (+25% PS), sofre +25% (1.25×) de Fogo; cura 1/8 PS na chuva e perde 1/8 no sol.",
        "Immune to Water (+25% HP), takes +25% (1.25×) Fire damage; heals 1/8 HP in rain, loses 1/8 in sun.",
    ),
    "thick-fat": (
        "Reduce a la mitad (0.5×) el daño recibido por movimientos de tipo Fuego y Hielo.",
        "Reduz pela metade (0.5×) o dano recebido de golpes tipo Fogo e Gelo.",
        "Halves (0.5×) incoming damage from Fire- and Ice-type moves.",
    ),
    "heatproof": (
        "Reduce a la mitad (0.5×) el daño recibido de tipo Fuego y el daño por quemadura.",
        "Reduz pela metade (0.5×) o dano de tipo Fogo e o dano por queimadura.",
        "Halves (0.5×) incoming Fire-type damage and burn damage.",
    ),
    "water-bubble": (
        "Duplica (2×) la potencia de ataques de Agua propios, reduce a la mitad (0.5×) el daño de Fuego y evita quemadura.",
        "Dobra (2×) golpes de Água próprios, reduz pela metade (0.5×) dano de Fogo e impede queimadura.",
        "Doubles (2×) own Water move power, halves (0.5×) incoming Fire damage, and prevents burn.",
    ),
    "purifying-salt": (
        "Otorga inmunidad a problemas de estado y reduce a la mitad (0.5×) el daño recibido de tipo Fantasma.",
        "Concede imunidade a problemas de status e reduz pela metade (0.5×) o dano de tipo Fantasma.",
        "Grants immunity to status conditions and halves (0.5×) incoming Ghost-type damage.",
    ),
    "fluffy": (
        "Reduce a la mitad (0.5×) el daño de ataques de contacto, pero duplica (2×) el daño de tipo Fuego.",
        "Reduz pela metade (0.5×) dano de golpes de contato, mas dobra (2×) o dano de tipo Fogo.",
        "Halves (0.5×) damage from contact moves, but doubles (2×) incoming Fire-type damage.",
    ),
    "fur-coat": (
        "Duplica (2×) la Defensa física del Pokémon en combate.",
        "Dobra (2×) a Defesa física do Pokémon em batalha.",
        "Doubles (2×) the Pokémon's Defense stat in battle.",
    ),
    "ice-scales": (
        "Reduce a la mitad (0.5×) el daño recibido por movimientos Especiales.",
        "Reduz pela metade (0.5×) o dano recebido de golpes Especiais.",
        "Halves (0.5×) incoming damage from Special moves.",
    ),
    "filter": (
        "Reduce en -25% (0.75×) el daño recibido de ataques supereficaces.",
        "Reduz em -25% (0.75×) o dano recebido de golpes supereficazes.",
        "Reduces incoming super-effective damage by -25% (0.75×).",
    ),
    "solid-rock": (
        "Reduce en -25% (0.75×) el daño recibido de ataques supereficaces.",
        "Reduz em -25% (0.75×) o dano recebido de golpes supereficazes.",
        "Reduces incoming super-effective damage by -25% (0.75×).",
    ),
    "prism-armor": (
        "Reduce en -25% (0.75×) el daño recibido de ataques supereficaces (no puede ser ignorada).",
        "Reduz em -25% (0.75×) o dano recebido de golpes supereficazes (não pode ser ignorada).",
        "Reduces incoming super-effective damage by -25% (0.75×) (cannot be ignored).",
    ),
    "friend-guard": (
        "Reduce en -25% (0.75×) el daño que reciben los aliados en combates dobles.",
        "Reduz em -25% (0.75×) o dano sofrido por aliados em batalhas em dupla.",
        "Reduces damage taken by allies by -25% (0.75×) in Doubles.",
    ),
    "rough-skin": (
        "Inflige 1/8 (12.5%) de los PS máx. del atacante al recibir un movimiento de contacto.",
        "Causa 1/8 (12.5%) dos PS máx. do atacante ao sofrer um golpe de contato.",
        "Deals 1/8 (12.5%) of the attacker's max HP when hit by a contact move.",
    ),
    "iron-barbs": (
        "Inflige 1/8 (12.5%) de los PS máx. del atacante al recibir un movimiento de contacto.",
        "Causa 1/8 (12.5%) dos PS máx. do atacante ao sofrer um golpe de contato.",
        "Deals 1/8 (12.5%) of the attacker's max HP when hit by a contact move.",
    ),
    "poison-touch": (
        "30% de probabilidad de envenenar al objetivo al golpear con un movimiento de contacto.",
        "30% de chance de envenenar o alvo ao acertar um golpe de contato.",
        "30% chance to poison the target when landing a contact move.",
    ),
    "cursed-body": (
        "30% de probabilidad de anular durante 4 turnos el movimiento con el que le acierten.",
        "30% de chance de desabilitar por 4 turnos o golpe que o atingir.",
        "30% chance to disable the attacker's move for 4 turns when hit.",
    ),
    "poison-heal": (
        "Recupera 1/8 (12.5%) de los PS máx. por turno estando envenenado en lugar de perder PS.",
        "Recupera 1/8 (12.5%) dos PS máx. por turno quando envenenado em vez de perder PS.",
        "Restores 1/8 (12.5%) max HP per turn while poisoned instead of taking poison damage.",
    ),
    "shed-skin": (
        "33% de probabilidad al final de cada turno de curar su problema de estado.",
        "33% de chance ao final de cada turno de curar seu problema de status.",
        "33% chance at the end of each turn to cure its status condition.",
    ),
    "natural-cure": (
        "Cura automáticamente cualquier problema de estado al salir del combate.",
        "Cura automaticamente qualquer problema de status ao sair de batalha.",
        "Automatically cures any status condition upon switching out.",
    ),
    "drizzle": (
        "Invoca lluvia durante 5 turnos al entrar al combate (8 turnos con Roca Lluvia).",
        "Invoca chuva por 5 turnos ao entrar em batalha (8 turnos com Damp Rock).",
        "Summons rain for 5 turns upon entering battle (8 turns with Damp Rock).",
    ),
    "drought": (
        "Invoca sol intenso durante 5 turnos al entrar al combate (8 turnos con Roca Calor).",
        "Invoca sol intenso por 5 turnos ao entrar em batalha (8 turnos com Heat Rock).",
        "Summons harsh sunlight for 5 turns upon entering battle (8 turns with Heat Rock).",
    ),
    "sand-stream": (
        "Invoca tormenta de arena durante 5 turnos al entrar al combate (8 turnos con Roca Suave).",
        "Invoca tempestade de areia por 5 turnos ao entrar em batalha (8 turnos com Smooth Rock).",
        "Summons sandstorm for 5 turns upon entering battle (8 turns with Smooth Rock).",
    ),
    "snow-warning": (
        "Invoca nieve (granizo pre-Gen IX) durante 5 turnos al entrar al combate (8 turnos con Roca Helada).",
        "Invoca neve (granizo pré-Ger IX) por 5 turnos ao entrar em batalha (8 turnos com Icy Rock).",
        "Summons snow (hail pre-Gen IX) for 5 turns upon entering battle (8 turns with Icy Rock).",
    ),
    "electric-surge": (
        "Activa Campo Eléctrico durante 5 turnos al entrar al combate (+30% Eléctrico en tierra).",
        "Ativa Terreno Elétrico por 5 turnos ao entrar em batalha (+30% Elétrico no chão).",
        "Sets Electric Terrain for 5 turns upon switching in (+30% Electric moves on ground).",
    ),
    "grassy-surge": (
        "Activa Campo de Hierba durante 5 turnos al entrar al combate (+30% Planta y cura 1/16 PS/turno).",
        "Ativa Terreno Gramado por 5 turnos ao entrar em batalha (+30% Planta e cura 1/16 PS/turno).",
        "Sets Grassy Terrain for 5 turns upon switching in (+30% Grass moves and 1/16 HP/turn heal).",
    ),
    "psychic-surge": (
        "Activa Campo Psíquico durante 5 turnos al entrar al combate (+30% Psíquico y bloquea prioridad).",
        "Ativa Terreno Psíquico por 5 turnos ao entrar em batalha (+30% Psíquico e bloqueia prioridade).",
        "Sets Psychic Terrain for 5 turns upon switching in (+30% Psychic moves and blocks priority).",
    ),
    "misty-surge": (
        "Activa Campo de Niebla durante 5 turnos al entrar al combate (-50% Dragón y evita estados).",
        "Ativa Terreno Nebuloso por 5 turnos ao entrar em batalha (-50% Dragão e evita status).",
        "Sets Misty Terrain for 5 turns upon switching in (halves Dragon damage and blocks status).",
    ),
    "protosynthesis": (
        "Con sol o Energía Potenciadora, sube +30% la estadística más alta (+50% si es Velocidad).",
        "Sob sol ou Energia Impulsionadora, aumenta +30% o maior atributo (+50% se for Velocidade).",
        "In sun or with Booster Energy, boosts highest stat by +30% (+50% if Speed).",
    ),
    "quark-drive": (
        "Con Campo Eléctrico o Energía Potenciadora, sube +30% la estadística más alta (+50% si es Velocidad).",
        "Sob Terreno Elétrico ou Energia Impulsionadora, aumenta +30% o maior atributo (+50% se for Velocidade).",
        "On Electric Terrain or with Booster Energy, boosts highest stat by +30% (+50% if Speed).",
    ),
    "orichalcum-pulse": (
        "Invoca sol intenso 5 turnos y aumenta +33% (1.33×) el Ataque del usuario bajo sol.",
        "Invoca sol intenso por 5 turnos e aumenta +33% (1.33×) o Ataque do usuário sob sol.",
        "Summons harsh sunlight for 5 turns and boosts user's Attack by +33% (1.33×) in sun.",
    ),
    "hadron-engine": (
        "Activa Campo Eléctrico 5 turnos y aumenta +33% (1.33×) el Ataque Especial sobre él.",
        "Ativa Terreno Elétrico por 5 turnos e aumenta +33% (1.33×) o Ataque Especial sobre ele.",
        "Sets Electric Terrain for 5 turns and boosts user's Sp. Atk by +33% (1.33×) on it.",
    ),
    "sword-of-ruin": (
        "Reduce en -25% (0.75×) la Defensa de todos los demás Pokémon en el campo.",
        "Reduz em -25% (0.75×) a Defesa de todos os outros Pokémon em campo.",
        "Lowers the Defense of all other Pokémon on the field by -25% (0.75×).",
    ),
    "beads-of-ruin": (
        "Reduce en -25% (0.75×) la Defensa Especial de todos los demás Pokémon en el campo.",
        "Reduz em -25% (0.75×) a Defesa Especial de todos os outros Pokémon em campo.",
        "Lowers the Sp. Def of all other Pokémon on the field by -25% (0.75×).",
    ),
    "tablets-of-ruin": (
        "Reduce en -25% (0.75×) el Ataque de todos los demás Pokémon en el campo.",
        "Reduz em -25% (0.75×) o Ataque de todos os outros Pokémon em campo.",
        "Lowers the Attack of all other Pokémon on the field by -25% (0.75×).",
    ),
    "vessel-of-ruin": (
        "Reduce en -25% (0.75×) el Ataque Especial de todos los demás Pokémon en el campo.",
        "Reduz em -25% (0.75×) o Ataque Especial de todos os outros Pokémon em campo.",
        "Lowers the Sp. Atk of all other Pokémon on the field by -25% (0.75×).",
    ),
    "supreme-overlord": (
        "+10% al Ataque y Ataque Especial por cada aliado debilitado (hasta +50% / 1.5× con 5 aliados).",
        "+10% no Ataque e Ataque Especial por cada aliado nocauteado (até +50% / 1.5× com 5 aliados).",
        "Boosts Attack and Sp. Atk by +10% per fainted ally (up to +50% / 1.5× with 5 fainted).",
    ),
    "good-as-gold": (
        "Otorga inmunidad total a todos los movimientos de Estado usados por otros Pokémon.",
        "Concede imunidade total a todos os golpes de Status usados por outros Pokémon.",
        "Grants full immunity to all Status moves used by other Pokémon.",
    ),
    "compound-eyes": (
        "+30% (1.3×) a la precisión de todos los movimientos del Pokémon.",
        "+30% (1.3×) na precisão de todos os golpes do Pokémon.",
        "Boosts the accuracy of the Pokémon's moves by +30% (1.3×).",
    ),
    "super-luck": (
        "Aumenta en +1 nivel la probabilidad de golpe crítico.",
        "Aumenta em +1 estágio a taxa de acerto crítico.",
        "Raises the Pokémon's critical-hit ratio by +1 stage.",
    ),
    "overgrow": (
        "+50% (1.5×) a movimientos de tipo Planta cuando los PS son 1/3 (33%) o menos.",
        "+50% (1.5×) em golpes tipo Planta quando os PS estiverem em 1/3 (33%) ou menos.",
        "Boosts Grass-type moves by +50% (1.5×) when HP is 1/3 (33%) or below.",
    ),
    "blaze": (
        "+50% (1.5×) a movimientos de tipo Fuego cuando los PS son 1/3 (33%) o menos.",
        "+50% (1.5×) em golpes tipo Fogo quando os PS estiverem em 1/3 (33%) ou menos.",
        "Boosts Fire-type moves by +50% (1.5×) when HP is 1/3 (33%) or below.",
    ),
    "torrent": (
        "+50% (1.5×) a movimientos de tipo Agua cuando los PS son 1/3 (33%) o menos.",
        "+50% (1.5×) em golpes tipo Água quando os PS estiverem em 1/3 (33%) ou menos.",
        "Boosts Water-type moves by +50% (1.5×) when HP is 1/3 (33%) or below.",
    ),
    "swarm": (
        "+50% (1.5×) a movimientos de tipo Bicho cuando los PS son 1/3 (33%) o menos.",
        "+50% (1.5×) em golpes tipo Inseto quando os PS estiverem em 1/3 (33%) ou menos.",
        "Boosts Bug-type moves by +50% (1.5×) when HP is 1/3 (33%) or below.",
    ),
    "pixilate": (
        "Convierte ataques de tipo Normal en tipo Hada y los potencia +20% (1.2×).",
        "Converte golpes tipo Normal em tipo Fada e aumenta seu poder em +20% (1.2×).",
        "Turns Normal-type moves into Fairy-type and boosts their power by +20% (1.2×).",
    ),
    "aerilate": (
        "Convierte ataques de tipo Normal en tipo Volador y los potencia +20% (1.2×).",
        "Converte golpes tipo Normal em tipo Voador e aumenta seu poder em +20% (1.2×).",
        "Turns Normal-type moves into Flying-type and boosts their power by +20% (1.2×).",
    ),
    "refrigerate": (
        "Convierte ataques de tipo Normal en tipo Hielo y los potencia +20% (1.2×).",
        "Converte golpes tipo Normal em tipo Gelo e aumenta seu poder em +20% (1.2×).",
        "Turns Normal-type moves into Ice-type and boosts their power by +20% (1.2×).",
    ),
    "galvanize": (
        "Convierte ataques de tipo Normal en tipo Eléctrico y los potencia +20% (1.2×).",
        "Converte golpes tipo Normal em tipo Elétrico e aumenta seu poder em +20% (1.2×).",
        "Turns Normal-type moves into Electric-type and boosts their power by +20% (1.2×).",
    ),
    "defiant": (
        "Sube +2 el Ataque cada vez que un rival reduce alguna estadística del portador.",
        "Aumenta +2 o Ataque sempre que um rival reduzir algum atributo do portador.",
        "Raises Attack by +2 stages whenever an opponent lowers any of the holder's stats.",
    ),
    "competitive": (
        "Sube +2 el Ataque Especial cada vez que un rival reduce alguna estadística del portador.",
        "Aumenta +2 o Ataque Especial sempre que um rival reduzir algum atributo do portador.",
        "Raises Sp. Atk by +2 stages whenever an opponent lowers any of the holder's stats.",
    ),
    "moxie": (
        "Sube +1 el Ataque cada vez que debilita a otro Pokémon con un ataque directo.",
        "Aumenta +1 o Ataque sempre que nocautear outro Pokémon com um golpe direto.",
        "Raises Attack by +1 stage whenever it KOs another Pokémon directly.",
    ),
    "disguise": (
        "Bloquea el primer ataque directo recibido en combate (pierde 1/8 de PS al romperse el disfraz).",
        "Bloqueia o primeiro ataque direto recebido em batalha (perde 1/8 de PS ao quebrar o disfarce).",
        "Blocks the first direct attack taken in battle (loses 1/8 max HP when busted).",
    ),
    "protean": (
        "Cambia el tipo del usuario al del movimiento que va a usar (una vez por entrada desde Gen IX).",
        "Muda o tipo do usuário para o do golpe usado (uma vez por entrada desde Ger IX).",
        "Changes the user's type to match the move it uses (once per switch-in from Gen IX).",
    ),
    "libero": (
        "Cambia el tipo del usuario al del movimiento que va a usar (una vez por entrada desde Gen IX).",
        "Muda o tipo do usuário para o do golpe usado (uma vez por entrada desde Ger IX).",
        "Changes the user's type to match the move it uses (once per switch-in from Gen IX).",
    ),
    "toxic-chain": (
        "30% de probabilidad de envenenar gravemente al objetivo con cualquier ataque.",
        "30% de chance de envenenar gravemente o alvo com qualquer ataque.",
        "30% chance to badly poison the target with any damaging move.",
    ),
}


def resolve_ability_effects(
    identifier: str,
    prose_en: str,
    desc_es: str,
    desc_en: str,
    desc_pt_br: str,
) -> tuple[str, str, str]:
    """Return (effect_es, effect_pt_br, effect_en) for an ability."""
    if identifier in ABILITY_EFFECTS_CURATED:
        return ABILITY_EFFECTS_CURATED[identifier]
    eff_en = _sanitize_pokeapi_prose(prose_en) or desc_en or desc_es
    eff_es = desc_es or eff_en
    eff_pt = desc_pt_br or desc_es or eff_en
    return (eff_es, eff_pt, eff_en)
