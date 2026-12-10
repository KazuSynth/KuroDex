"""Historical type-effectiveness engine with defensive ability modifiers.

Supports exact rules for Generations I–IX:
- Gen 1: Ghost -> Psychic = 0x, Bug <-> Poison = 2x, Ice -> Fire = 1x, no Dark/Steel/Fairy
- Gen 2–5: Steel resists Ghost & Dark (0.5x), no Fairy
- Gen 6+: Fairy active, Steel neutral to Ghost & Dark
- Ability modifiers: Levitate, Thick Fat, Water Absorb, Dry Skin, Storm Drain,
  Volt Absorb, Lightning Rod, Motor Drive, Flash Fire, Well-Baked Body, Sap Sipper,
  Earth Eater, Heatproof, Water Bubble, Purifying Salt, Fluffy, Wonder Guard,
  Filter, Solid Rock, Prism Armor.
"""

from __future__ import annotations

from core.models import AbilityInfo, DefensiveProfile, GameContext, MoveInfo, PokemonForm, TypeInfo

SUPER_EFFECTIVE_REDUCERS = {"filter", "solid-rock", "prism-armor"}


class TypeEngine:
    """Stateless-per-generation type effectiveness calculator."""

    def __init__(
        self,
        game: GameContext,
        active_types: list[TypeInfo],
        efficacy_map: dict[tuple[int, int], float],
        ability_modifiers: dict[int, dict[int, float]],
    ) -> None:
        self._game = game
        self._active_types = active_types
        self._types_by_id = {t.id: t for t in active_types}
        self._efficacy = efficacy_map
        self._ability_modifiers = ability_modifiers

    @property
    def game(self) -> GameContext:
        return self._game

    @property
    def active_types(self) -> list[TypeInfo]:
        return self._active_types

    def single_type_multiplier(self, attacking_type_id: int, defending_type_id: int) -> float:
        """Return historical multiplier for attacking_type vs defending_type."""
        return self._efficacy.get((attacking_type_id, defending_type_id), 1.0)

    def defensive_multiplier(
        self,
        attacking_type_id: int,
        def_type1_id: int,
        def_type2_id: int | None = None,
        ability: AbilityInfo | None = None,
    ) -> float:
        """Compute full defensive multiplier: Type1 x Type2 x AbilityModifier."""
        mult = self.single_type_multiplier(attacking_type_id, def_type1_id)
        if def_type2_id is not None and def_type2_id != def_type1_id:
            mult *= self.single_type_multiplier(attacking_type_id, def_type2_id)

        if self._game.has_abilities and ability is not None:
            ab_ident = ability.identifier
            if ab_ident == "wonder-guard":
                return mult if mult > 1.0 else 0.0

            mod_table = self._ability_modifiers.get(ability.id)
            if mod_table and attacking_type_id in mod_table:
                mult *= mod_table[attacking_type_id]

            if ab_ident in SUPER_EFFECTIVE_REDUCERS and mult > 1.0:
                mult *= 0.75

        return round(mult, 4)

    def defensive_profile(
        self,
        pokemon: PokemonForm,
        ability: AbilityInfo | None = None,
    ) -> DefensiveProfile:
        """Compute complete defensive profile across all types active in this generation."""
        active_ab = ability if self._game.has_abilities else None
        t1 = pokemon.type1.id
        t2 = pokemon.type2.id if pokemon.type2 else None

        multipliers: dict[TypeInfo, float] = {}
        weaknesses: list[tuple[TypeInfo, float]] = []
        resistances: list[tuple[TypeInfo, float]] = []
        immunities: list[TypeInfo] = []
        neutrals: list[TypeInfo] = []

        for atk_type in self._active_types:
            m = self.defensive_multiplier(atk_type.id, t1, t2, ability=active_ab)
            multipliers[atk_type] = m
            if m == 0.0:
                immunities.append(atk_type)
            elif m > 1.0:
                weaknesses.append((atk_type, m))
            elif m < 1.0:
                resistances.append((atk_type, m))
            else:
                neutrals.append(atk_type)

        weaknesses.sort(key=lambda pair: (-pair[1], pair[0].name))
        resistances.sort(key=lambda pair: (pair[1], pair[0].name))

        return DefensiveProfile(
            multipliers=multipliers,
            weaknesses=weaknesses,
            resistances=resistances,
            immunities=immunities,
            neutrals=neutrals,
        )

    def offensive_super_effective_targets(self, attacking_type_id: int) -> list[TypeInfo]:
        """Return all active types that attacking_type_id hits for > 1x damage."""
        return [
            def_t
            for def_t in self._active_types
            if self.single_type_multiplier(attacking_type_id, def_t.id) > 1.0
        ]

    def effective_move_category(self, move: MoveInfo) -> str:
        """Return 'physical', 'special', or 'status' respecting Gen 1–3 split rules."""
        if move.category == "status":
            return "status"
        if not self._game.has_physical_special_split:
            return "special" if move.type_info.is_special_pre_gen4 else "physical"
        return move.category
