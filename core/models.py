"""Domain dataclasses for KuroDex. Pure Python, zero GUI dependencies.

Internal integer IDs (form_id, species_id, etc.) are strictly for internal
storage, ordering, and relational joins — NEVER rendered in any UI element.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from core.i18n import (
    localize_gender_none,
    localize_learn_method,
    localize_move_category,
    localize_nature_summary,
    localize_rarity,
)


@dataclass(frozen=True, slots=True)
class GameContext:
    """Historical game context governing active species, sprites, and mechanics."""

    id: int
    version_group_id: int
    name: str
    short_name: str
    region_title: str
    generation_id: int
    max_species_id: int
    has_abilities: bool
    has_physical_special_split: bool
    has_fairy_type: bool
    has_megas: bool
    regional_pokedex_id: int | None = None
    is_global_catalog: bool = False

    @property
    def roman_generation(self) -> str:
        if self.is_global_catalog:
            return "I–IX"
        romans = {
            1: "I", 2: "II", 3: "III", 4: "IV", 5: "V",
            6: "VI", 7: "VII", 8: "VIII", 9: "IX",
        }
        return romans.get(self.generation_id, str(self.generation_id))


@dataclass(frozen=True, slots=True)
class TypeInfo:
    """Elemental type definition with localized Spanish name and badge color."""

    id: int
    identifier: str
    name: str
    name_en: str
    color_hex: str
    is_special_pre_gen4: bool


@dataclass(frozen=True, slots=True)
class AbilityInfo:
    """Ability metadata."""

    id: int
    identifier: str
    name: str
    name_en: str
    description: str
    effect_text: str = ""

    @property
    def primary_effect(self) -> str:
        return self.effect_text or self.description


@dataclass(frozen=True, slots=True)
class MoveInfo:
    """Historical move snapshot for a specific generation."""

    id: int
    identifier: str
    name: str
    name_en: str
    description: str
    type_info: TypeInfo
    category: str  # 'physical', 'special', 'status'
    power: int | None
    accuracy: int | None
    pp: int | None
    priority: int = 0
    effect_chance: int | None = None
    effect_text: str = ""

    @property
    def category_es(self) -> str:
        return localize_move_category(self.category)

    @property
    def primary_effect(self) -> str:
        return self.effect_text or self.description


@dataclass(frozen=True, slots=True)
class ItemInfo:
    """Historical item metadata and battle/usage mechanics."""

    id: int
    identifier: str
    name: str
    name_en: str
    category_key: str
    effect_text: str
    description: str
    fling_power: int | None = None
    cost: int = 0
    debut_generation_id: int = 1

    @property
    def primary_effect(self) -> str:
        return self.effect_text or self.description


@dataclass(frozen=True, slots=True)
class LearnsetEntry:
    """A move learned by a Pokémon in a specific game."""

    move: MoveInfo
    method: str  # 'level-up', 'machine', 'egg', 'tutor'
    level: int

    @property
    def method_es(self) -> str:
        return localize_learn_method(self.method)

    @property
    def level_display(self) -> str:
        if self.method == "level-up":
            if self.level == 0:
                return "Evo"
            return str(self.level)
        return self.method_es


@dataclass(frozen=True, slots=True)
class EncounterEntry:
    """Wild capture location entry in a specific game."""

    location_name: str
    method: str
    min_level: int
    max_level: int
    chance: int

    @property
    def level_range_display(self) -> str:
        if self.min_level == self.max_level:
            return f"Nv. {self.min_level}"
        return f"Nv. {self.min_level}–{self.max_level}"


@dataclass(frozen=True, slots=True)
class NatureInfo:
    """Pokémon nature stat modifiers."""

    id: int
    identifier: str
    name: str
    name_en: str
    increased_stat: str | None
    decreased_stat: str | None

    @property
    def is_neutral(self) -> bool:
        return self.increased_stat is None

    @property
    def summary_es(self) -> str:
        return localize_nature_summary(self.increased_stat, self.decreased_stat)


@dataclass(frozen=True, slots=True)
class EvolutionStage:
    """Single stage inside a species' evolutionary chain."""

    species_id: int
    default_form_id: int
    name: str
    evolves_from_species_id: int | None
    evolution_detail: str
    sprite_path: str
    shiny_path: str
    is_available_in_gen: bool

    @property
    def dex_number_str(self) -> str:
        return f"#{self.species_id:03d}"


@dataclass(frozen=True, slots=True)
class TrackerProfile:
    """User-defined custom playthrough / ROM hack / Living Dex progress profile."""

    profile_id: int
    name: str
    base_game_id: int = 0  # 0 = Global (all species), or specific game_id
    notes: str = ""
    updated_at: str = ""


@dataclass(frozen=True, slots=True)
class TrackerEntry:
    """Per-profile (or per-game) Living Dex tracking record including personal competitive build."""

    game_id: int
    form_id: int
    caught: bool
    shiny_caught: bool
    nickname: str = ""
    notes: str = ""
    level: int = 50
    ability_id: int | None = None
    nature_id: int | None = None
    item: str = ""
    move_ids: list[int] = field(default_factory=list)
    profile_id: int | None = None


@dataclass(slots=True)
class PokemonForm:
    """Complete historical snapshot of a Pokémon form in an active game/generation."""

    form_id: int
    species_id: int
    identifier: str
    name: str
    name_en: str
    genus: str
    flavor_text: str
    form_name: str
    showdown_name: str
    is_default: bool
    is_mega: bool
    is_regional: bool
    is_legendary: bool
    is_mythical: bool
    is_paradox: bool
    type1: TypeInfo
    type2: TypeInfo | None
    hp: int
    atk: int
    defense: int
    spa: int
    spd: int
    spe: int
    ability1: AbilityInfo | None
    ability2: AbilityInfo | None
    hidden_ability: AbilityInfo | None
    sprite_path: str
    shiny_path: str
    height_dm: int = 0
    weight_hg: int = 0
    gender_rate: int = -1
    capture_rate: int = 45
    base_happiness: int = 50
    growth_rate: str = ""
    egg_groups: str = ""
    caught: bool = False
    shiny_caught: bool = False
    nickname: str = ""
    notes: str = ""
    caught_level: int = 50
    caught_ability_id: int | None = None
    caught_nature_id: int | None = None
    caught_item: str = ""
    caught_move_ids: list[int] = field(default_factory=list)

    @property
    def dex_number_str(self) -> str:
        return f"#{self.species_id:03d}"

    @property
    def display_name(self) -> str:
        if self.is_default or self.form_name == "Base":
            return self.name
        return f"{self.name} ({self.form_name})"

    @property
    def labeled_name(self) -> str:
        return f"{self.dex_number_str} {self.display_name}"

    @property
    def is_gmax(self) -> bool:
        return "-gmax" in self.identifier or "-eternamax" in self.identifier

    @property
    def form_category(self) -> str:
        if self.is_default:
            return "base"
        if self.is_mega:
            return "mega"
        if self.is_gmax:
            return "gmax"
        if self.is_regional:
            return "regional"
        return "special"

    @property
    def bst(self) -> int:
        return self.hp + self.atk + self.defense + self.spa + self.spd + self.spe

    @property
    def types(self) -> list[TypeInfo]:
        return [self.type1, self.type2] if self.type2 else [self.type1]

    @property
    def regular_abilities(self) -> list[AbilityInfo]:
        result: list[AbilityInfo] = []
        if self.ability1:
            result.append(self.ability1)
        if self.ability2:
            result.append(self.ability2)
        return result

    @property
    def all_abilities(self) -> list[tuple[AbilityInfo, bool]]:
        result: list[tuple[AbilityInfo, bool]] = [(ab, False) for ab in self.regular_abilities]
        if self.hidden_ability:
            result.append((self.hidden_ability, True))
        return result

    @property
    def rarity_label(self) -> str:
        return localize_rarity(self.is_paradox, self.is_mythical, self.is_legendary)

    @property
    def height_m(self) -> float:
        return self.height_dm / 10.0

    @property
    def weight_kg(self) -> float:
        return self.weight_hg / 10.0

    @property
    def gender_display(self) -> str:
        if self.gender_rate < 0:
            return localize_gender_none()
        female_pct = (self.gender_rate / 8.0) * 100.0
        male_pct = 100.0 - female_pct
        return f"{male_pct:.1f}% ♂ / {female_pct:.1f}% ♀"


@dataclass(frozen=True, slots=True)
class DefensiveProfile:
    """Computed defensive multipliers grouped by severity for a Pokémon + ability."""

    multipliers: dict[TypeInfo, float]
    weaknesses: list[tuple[TypeInfo, float]]       # > 1.0 (sorted desc)
    resistances: list[tuple[TypeInfo, float]]      # 0 < m < 1.0 (sorted asc)
    immunities: list[TypeInfo]                     # == 0.0
    neutrals: list[TypeInfo]                       # == 1.0


@dataclass(slots=True)
class TeamMember:
    """Editable slot inside the Team Builder (1 to 6 slots)."""

    slot_index: int
    pokemon: PokemonForm
    active_ability: AbilityInfo | None = None
    nature: NatureInfo | None = None
    moves: list[MoveInfo] = field(default_factory=list)
    item: str = ""

    def effective_ability(self, has_abilities: bool) -> AbilityInfo | None:
        if not has_abilities:
            return None
        return self.active_ability or self.pokemon.ability1

    def effective_speed_score(self) -> int:
        base = self.pokemon.spe
        if self.nature:
            if self.nature.increased_stat == "spe":
                return round(base * 1.1)
            if self.nature.decreased_stat == "spe":
                return round(base * 0.9)
        return base


@dataclass(frozen=True, slots=True)
class SavedTeam:
    """Persisted user team record."""

    team_id: int
    game_id: int
    team_name: str
    slots: list[dict]
    updated_at: str


@dataclass(frozen=True, slots=True)
class SpeedTierEntry:
    """Entry in the Speed Tiers comparative ladder."""

    name: str
    base_speed: int
    effective_speed: int
    is_team_member: bool
    note: str = ""


@dataclass(frozen=True, slots=True)
class TeamAnalysisReport:
    """Complete strategic diagnostic for a 1..6 member team."""

    active_types: list[TypeInfo]
    defensive_matrix: list[dict[TypeInfo, float]]   # parallel to team members
    weak_counts: dict[TypeInfo, int]
    resist_counts: dict[TypeInfo, int]
    immune_counts: dict[TypeInfo, int]
    critical_alerts: list[str]
    warnings: list[str]
    covered_types: list[TypeInfo]
    uncovered_types: list[TypeInfo]
    physical_attackers: int
    special_attackers: int
    mixed_attackers: int
    member_roles: list[str]
    speed_tiers: list[SpeedTierEntry]
    balance_score: int


@dataclass(frozen=True, slots=True)
class Recommendation:
    """Candidate Pokémon recommendation from TeamRecommender."""

    pokemon: PokemonForm
    suggested_ability: AbilityInfo | None
    score: float
    reasons: list[str]
    covered_weaknesses: list[TypeInfo]
    new_offensive_coverage: list[TypeInfo]
