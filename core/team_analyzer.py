"""Strategic Team Analyzer for KuroDex. Pure Python, zero GUI dependencies.

Evaluates teams of 1..6 Pokémon under the active game's historical rules:
1. Ability-aware Defensive Matrix with critical switch-in & shared-weakness alerts
2. Offensive Coverage (assigned moves or STAB fallback) + Gen 1–3 Physical/Special split
3. Automatic Role Classification
4. Speed Tiers comparative ladder against fast threats in the active game
"""

from __future__ import annotations

from core.models import (
    GameContext,
    PokemonForm,
    SpeedTierEntry,
    TeamAnalysisReport,
    TeamMember,
    TypeInfo,
)
from core.type_engine import TypeEngine


def classify_role(member: TeamMember, has_split: bool) -> str:
    """Classify a team member into a clear strategic archetype based on base stats."""
    p = member.pokemon
    offense_phys = p.atk
    offense_spec = p.spa
    bulk_phys = (p.hp + p.defense) / 2.0
    bulk_spec = (p.hp + p.spd) / 2.0

    # If moves are assigned, slightly weight offensive style toward chosen attacks
    if member.moves:
        phys_cnt = spec_cnt = 0
        for mv in member.moves:
            if mv.category == "status":
                continue
            cat = ("special" if mv.type_info.is_special_pre_gen4 else "physical") if not has_split else mv.category
            if cat == "physical":
                phys_cnt += 1
            elif cat == "special":
                spec_cnt += 1
        if phys_cnt > spec_cnt and phys_cnt >= 2:
            offense_phys += 12
        elif spec_cnt > phys_cnt and spec_cnt >= 2:
            offense_spec += 12

    max_off = max(offense_phys, offense_spec)
    max_bulk = max(bulk_phys, bulk_spec)

    if max_bulk >= 95 and max_bulk >= max_off:
        if bulk_phys >= bulk_spec + 12:
            return "Muro Físico"
        if bulk_spec >= bulk_phys + 12:
            return "Muro Especial"
        return "Tanque Equilibrado"

    if abs(offense_phys - offense_spec) <= 12 and max_off >= 85:
        return "Atacante Mixto Rápido" if p.spe >= 90 else "Atacante Mixto"

    if offense_phys > offense_spec:
        if p.spe >= 95:
            return "Atacante Físico Rápido"
        if bulk_phys >= 85:
            return "Luchador Físico (Bulky)"
        return "Atacante Físico"

    if offense_spec >= offense_phys:
        if p.spe >= 95:
            return "Atacante Especial Rápido"
        if bulk_spec >= 85:
            return "Atacante Especial (Bulky)"
        return "Atacante Especial"

    return "Soporte / Utilidad"


class TeamAnalyzer:
    """Computes full four-dimension strategic diagnostics for a team."""

    def __init__(self, game: GameContext, type_engine: TypeEngine) -> None:
        self._game = game
        self._engine = type_engine

    def analyze(
        self,
        members: list[TeamMember],
        speed_benchmarks: list[PokemonForm] | None = None,
    ) -> TeamAnalysisReport:
        active_types = self._engine.active_types
        defensive_matrix: list[dict[TypeInfo, float]] = []
        weak_counts: dict[TypeInfo, int] = {t: 0 for t in active_types}
        resist_counts: dict[TypeInfo, int] = {t: 0 for t in active_types}
        immune_counts: dict[TypeInfo, int] = {t: 0 for t in active_types}

        # 1. Defensive matrix with ability awareness
        for member in members:
            ab = member.effective_ability(self._game.has_abilities)
            profile = self._engine.defensive_profile(member.pokemon, ability=ab)
            defensive_matrix.append(profile.multipliers)
            for atk_type, mult in profile.multipliers.items():
                if mult == 0.0:
                    immune_counts[atk_type] += 1
                elif mult > 1.0:
                    weak_counts[atk_type] += 1
                elif mult < 1.0:
                    resist_counts[atk_type] += 1

        critical_alerts: list[str] = []
        warnings: list[str] = []
        for atk_type in active_types:
            w = weak_counts[atk_type]
            safe_switchins = resist_counts[atk_type] + immune_counts[atk_type]
            if w >= 3:
                critical_alerts.append(
                    f"Debilidad crítica a {atk_type.name}: {w} integrantes son débiles (resistencias/inmunidades: {safe_switchins})."
                )
            elif w >= 1 and safe_switchins == 0 and len(members) >= 2:
                critical_alerts.append(
                    f"Sin respuesta segura ante {atk_type.name}: {w} débil(es) y ninguna resistencia ni inmunidad al cambio."
                )
            elif w == 2 and safe_switchins < 2 and len(members) >= 3:
                warnings.append(
                    f"Cuidado con {atk_type.name}: 2 integrantes débiles con solo {safe_switchins} resistencia(s)."
                )

        # 2. Offensive coverage & Historical Physical/Special balance
        covered_ids: set[int] = set()
        physical_attackers = 0
        special_attackers = 0
        mixed_attackers = 0
        member_roles: list[str] = []

        for member in members:
            role = classify_role(member, self._game.has_physical_special_split)
            member_roles.append(role)

            attacking_moves = [mv for mv in member.moves if mv.category != "status"]
            if attacking_moves:
                phys_m = 0
                spec_m = 0
                for mv in attacking_moves:
                    for target in self._engine.offensive_super_effective_targets(mv.type_info.id):
                        covered_ids.add(target.id)
                    eff_cat = self._engine.effective_move_category(mv)
                    if eff_cat == "physical":
                        phys_m += 1
                    elif eff_cat == "special":
                        spec_m += 1
                if phys_m > 0 and spec_m > 0 and abs(phys_m - spec_m) <= 1:
                    mixed_attackers += 1
                elif phys_m >= spec_m:
                    physical_attackers += 1
                else:
                    special_attackers += 1
            else:
                # Fallback: estimate offensive coverage via STAB types
                stab_phys = 0
                stab_spec = 0
                for stab_type in member.pokemon.types:
                    for target in self._engine.offensive_super_effective_targets(stab_type.id):
                        covered_ids.add(target.id)
                    if not self._game.has_physical_special_split:
                        if stab_type.is_special_pre_gen4:
                            stab_spec += 1
                        else:
                            stab_phys += 1
                if not self._game.has_physical_special_split:
                    if stab_phys > 0 and stab_spec > 0:
                        mixed_attackers += 1
                    elif stab_spec > stab_phys:
                        special_attackers += 1
                    else:
                        physical_attackers += 1
                else:
                    if abs(member.pokemon.atk - member.pokemon.spa) <= 12:
                        mixed_attackers += 1
                    elif member.pokemon.atk > member.pokemon.spa:
                        physical_attackers += 1
                    else:
                        special_attackers += 1

        covered_types = [t for t in active_types if t.id in covered_ids]
        uncovered_types = [t for t in active_types if t.id not in covered_ids]

        if len(members) >= 3:
            if physical_attackers > 0 and special_attackers == 0 and mixed_attackers == 0:
                warnings.append("Desbalance ofensivo: todo el equipo ataca por el lado Físico (vulnerable a muros físicos).")
            elif special_attackers > 0 and physical_attackers == 0 and mixed_attackers == 0:
                warnings.append("Desbalance ofensivo: todo el equipo ataca por el lado Especial (vulnerable a muros especiales).")

        # 3. Speed Tiers ladder
        speed_entries: list[SpeedTierEntry] = []
        team_species_ids = {m.pokemon.species_id for m in members}
        for member in members:
            eff_spe = member.effective_speed_score()
            nat_note = f" ({member.nature.name})" if member.nature and member.nature.increased_stat == "spe" or (member.nature and member.nature.decreased_stat == "spe") else ""
            speed_entries.append(
                SpeedTierEntry(
                    name=member.pokemon.display_name,
                    base_speed=member.pokemon.spe,
                    effective_speed=eff_spe,
                    is_team_member=True,
                    note=f"Tu equipo{nat_note}",
                )
            )
        for bench in (speed_benchmarks or []):
            if bench.species_id in team_species_ids:
                continue
            speed_entries.append(
                SpeedTierEntry(
                    name=bench.display_name,
                    base_speed=bench.spe,
                    effective_speed=bench.spe,
                    is_team_member=False,
                    note="Amenaza rápida",
                )
            )
        speed_entries.sort(key=lambda e: (-e.effective_speed, not e.is_team_member, e.name))

        # 4. Overall Balance Score (0..100)
        if not members:
            score = 0
        else:
            coverage_ratio = len(covered_types) / max(1, len(active_types))
            score = round(45 + coverage_ratio * 40)
            score -= len(critical_alerts) * 12
            score -= len(warnings) * 5
            if physical_attackers > 0 and (special_attackers > 0 or mixed_attackers > 0):
                score += 10
            if any(m.pokemon.spe >= 95 for m in members):
                score += 5
            score = max(0, min(100, score))

        return TeamAnalysisReport(
            active_types=active_types,
            defensive_matrix=defensive_matrix,
            weak_counts=weak_counts,
            resist_counts=resist_counts,
            immune_counts=immune_counts,
            critical_alerts=critical_alerts,
            warnings=warnings,
            covered_types=covered_types,
            uncovered_types=uncovered_types,
            physical_attackers=physical_attackers,
            special_attackers=special_attackers,
            mixed_attackers=mixed_attackers,
            member_roles=member_roles,
            speed_tiers=speed_entries,
            balance_score=score,
        )
