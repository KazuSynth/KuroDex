"""Intelligent Team Recommender for KuroDex. Pure Python, zero GUI dependencies.

Queries only species legal in the active game and scores candidates by:
+ Immunity / resistance to shared or uncovered team weaknesses
+ Super-effective STAB coverage against currently uncovered types
+ Physical / Special balance correction (respecting Gen 1–3 split)
+ Competitive stat total & speed tier utility
- Penalty for worsening shared team weaknesses
- Penalty for duplicating an existing teammate's exact typing
"""

from __future__ import annotations

from core.models import AbilityInfo, PokemonForm, Recommendation, TeamMember, TypeInfo
from core.repository import PokedexRepository
from core.team_analyzer import TeamAnalyzer


class TeamRecommender:
    """Suggests synergistic additions or replacements for an active team."""

    def __init__(self, repo: PokedexRepository, game_id: int) -> None:
        self._repo = repo
        self._game_id = game_id
        self._game = repo.get_game(game_id)
        self._engine = repo.get_type_engine(game_id)
        self._analyzer = TeamAnalyzer(self._game, self._engine)

    def _best_ability_for_team(
        self,
        candidate: PokemonForm,
        urgent_weak_type_ids: set[int],
    ) -> AbilityInfo | None:
        if not self._game.has_abilities:
            return None
        abilities = [ab for ab, _ in candidate.all_abilities]
        if not abilities:
            return None
        best_ab = abilities[0]
        best_gain = -1.0
        for ab in abilities:
            gain = 0.0
            for wt_id in urgent_weak_type_ids:
                mult = self._engine.defensive_multiplier(
                    wt_id,
                    candidate.type1.id,
                    candidate.type2.id if candidate.type2 else None,
                    ability=ab,
                )
                if mult == 0.0:
                    gain += 3.0
                elif mult < 1.0:
                    gain += 1.5
            if gain > best_gain:
                best_gain = gain
                best_ab = ab
        return best_ab

    def recommend(
        self,
        current_team: list[TeamMember],
        *,
        replace_slot: int | None = None,
        regional_only: bool = True,
        allow_legendaries: bool = False,
        limit: int = 8,
    ) -> list[Recommendation]:
        """Return top scored candidate Pokémon for adding or replacing a slot."""
        base_team = [
            m for m in current_team
            if replace_slot is None or m.slot_index != replace_slot
        ]
        report = self._analyzer.analyze(base_team)

        existing_species_ids = {m.pokemon.species_id for m in current_team}
        existing_type_combos = {
            frozenset(t.id for t in m.pokemon.types) for m in base_team
        }

        # Identify high-priority defensive vulnerabilities
        urgent_weak_types: dict[int, TypeInfo] = {}
        shared_weak_type_ids: set[int] = set()
        for t in report.active_types:
            w = report.weak_counts[t]
            safe = report.resist_counts[t] + report.immune_counts[t]
            if w >= 2 or (w >= 1 and safe == 0):
                urgent_weak_types[t.id] = t
            if w >= 2:
                shared_weak_type_ids.add(t.id)

        uncovered_type_ids = {t.id for t in report.uncovered_types}
        types_by_id = {t.id: t for t in report.active_types}

        # Determine offensive side imbalance
        needs_physical = report.special_attackers > report.physical_attackers + 1
        needs_special = report.physical_attackers > report.special_attackers + 1
        needs_speed = not any(m.pokemon.spe >= 100 for m in base_team)

        candidates = self._repo.list_pokemon(
            self._game_id,
            regional_only=regional_only,
            include_alt_forms=False,
        )
        # If regional dex is empty or too small, fall back to full generation catalog
        if len(candidates) < 20:
            candidates = self._repo.list_pokemon(
                self._game_id,
                regional_only=False,
                include_alt_forms=False,
            )

        scored: list[Recommendation] = []
        for cand in candidates:
            if cand.species_id in existing_species_ids:
                continue
            if not allow_legendaries and (cand.is_legendary or cand.is_mythical):
                continue
            if cand.bst < 420:
                continue

            suggested_ab = self._best_ability_for_team(cand, set(urgent_weak_types))
            profile = self._engine.defensive_profile(cand, ability=suggested_ab)

            score = 0.0
            reasons: list[str] = []
            covered_weaknesses: list[TypeInfo] = []
            new_off_cov: list[TypeInfo] = []

            # 1. Defensive synergy bonuses
            immunities_fixed = []
            resists_fixed = []
            for wt_id, wt_info in urgent_weak_types.items():
                mult = profile.multipliers.get(wt_info, 1.0)
                w_count = report.weak_counts[wt_info]
                weight = 14.0 if w_count >= 3 else (10.0 if w_count == 2 else 7.0)
                if mult == 0.0:
                    score += weight * 1.35
                    covered_weaknesses.append(wt_info)
                    immunities_fixed.append(wt_info.name)
                elif mult <= 0.5:
                    score += weight
                    covered_weaknesses.append(wt_info)
                    resists_fixed.append(wt_info.name)

            if immunities_fixed:
                ab_suffix = f" (con {suggested_ab.name})" if suggested_ab else ""
                reasons.append(f"Aporta inmunidad a {', '.join(immunities_fixed[:3])}{ab_suffix}")
            if resists_fixed:
                reasons.append(f"Resiste debilidades clave: {', '.join(resists_fixed[:3])}")

            # 2. Penalties for aggravating shared weaknesses
            worsened = []
            for atk_type, mult in profile.weaknesses:
                if atk_type.id in shared_weak_type_ids:
                    penalty = 14.0 if mult >= 4.0 else 9.0
                    score -= penalty
                    worsened.append(atk_type.name)
                elif report.weak_counts.get(atk_type, 0) >= 1 and mult >= 4.0:
                    score -= 6.0

            # 3. Penalty for duplicating exact teammate typing
            cand_combo = frozenset(t.id for t in cand.types)
            if cand_combo in existing_type_combos:
                score -= 12.0

            # 4. Offensive coverage against uncovered types
            cand_se_ids: set[int] = set()
            for stab in cand.types:
                for target in self._engine.offensive_super_effective_targets(stab.id):
                    if target.id in uncovered_type_ids:
                        cand_se_ids.add(target.id)
            if cand_se_ids:
                new_off_cov = [types_by_id[tid] for tid in sorted(cand_se_ids) if tid in types_by_id]
                score += min(len(new_off_cov), 5) * 4.5
                reasons.append(
                    f"Cobertura supereficaz nueva: {', '.join(t.name for t in new_off_cov[:3])}"
                )

            # 5. Physical / Special balance
            is_phys = cand.atk > cand.spa + 10
            is_spec = cand.spa > cand.atk + 10
            if needs_physical and is_phys:
                score += 7.0
                reasons.append("Equilibra el equipo con daño Físico")
            elif needs_special and is_spec:
                score += 7.0
                reasons.append("Equilibra el equipo con daño Especial")

            # 6. Speed tier utility
            if needs_speed and cand.spe >= 100:
                score += 6.0
                reasons.append(f"Aporta velocidad alta (Vel base {cand.spe})")

            # 7. Base stat total quality tie-breaker (bounded so synergy always wins over raw BST)
            score += min(cand.bst, 600) / 55.0

            if not reasons:
                reasons.append(f"Sólido balance general (Total {cand.bst})")

            scored.append(
                Recommendation(
                    pokemon=cand,
                    suggested_ability=suggested_ab,
                    score=round(score, 2),
                    reasons=reasons,
                    covered_weaknesses=covered_weaknesses,
                    new_offensive_coverage=new_off_cov,
                )
            )

        scored.sort(key=lambda r: (-r.score, -r.pokemon.bst, r.pokemon.name))
        return scored[:limit]
