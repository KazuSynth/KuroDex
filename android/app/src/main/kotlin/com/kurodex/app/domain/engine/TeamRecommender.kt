package com.kurodex.app.domain.engine

import com.kurodex.app.domain.model.AbilityInfo
import com.kurodex.app.domain.model.PokemonForm
import com.kurodex.app.domain.model.Recommendation
import com.kurodex.app.domain.model.TeamMember
import com.kurodex.app.domain.model.TypeInfo
import com.kurodex.app.domain.repository.PokedexDataSource
import kotlin.math.min
import kotlin.math.round

class TeamRecommender(
    private val repo: PokedexDataSource,
    private val gameId: Int,
) {
    private val game = repo.getGame(gameId)
    private val engine = repo.getTypeEngine(gameId)
    private val analyzer = TeamAnalyzer(game, engine)

    private fun bestAbilityForTeam(
        candidate: PokemonForm,
        urgentWeakTypeIds: Set<Int>,
    ): AbilityInfo? {
        if (!game.hasAbilities) return null
        val abilities = candidate.allAbilities.map { it.first }
        if (abilities.isEmpty()) return null
        var bestAb = abilities.first()
        var bestGain = -1.0
        for (ab in abilities) {
            var gain = 0.0
            for (wtId in urgentWeakTypeIds) {
                val mult = engine.defensiveMultiplier(
                    wtId,
                    candidate.type1.id,
                    candidate.type2?.id,
                    ab,
                )
                if (mult == 0.0) gain += 3.0
                else if (mult < 1.0) gain += 1.5
            }
            if (gain > bestGain) {
                bestGain = gain
                bestAb = ab
            }
        }
        return bestAb
    }

    fun recommend(
        currentTeam: List<TeamMember>,
        replaceSlot: Int? = null,
        regionalOnly: Boolean = false,
        allowLegendaries: Boolean = false,
        limit: Int = 8,
    ): List<Recommendation> {
        val baseTeam = currentTeam.filter { replaceSlot == null || it.slotIndex != replaceSlot }
        val report = analyzer.analyze(baseTeam)

        val existingSpeciesIds = currentTeam.map { it.pokemon.speciesId }.toSet()
        val existingTypeCombos = baseTeam.map { m -> m.pokemon.types.map { it.id }.toSet() }.toSet()

        val urgentWeakTypes = LinkedHashMap<Int, TypeInfo>()
        val sharedWeakTypeIds = mutableSetOf<Int>()
        for (t in report.activeTypes) {
            val w = report.weakCounts[t] ?: 0
            val safe = (report.resistCounts[t] ?: 0) + (report.immuneCounts[t] ?: 0)
            if (w >= 2 || (w >= 1 && safe == 0)) {
                urgentWeakTypes[t.id] = t
            }
            if (w >= 2) sharedWeakTypeIds.add(t.id)
        }

        val uncoveredTypeIds = report.uncoveredTypes.map { it.id }.toSet()
        val typesById = report.activeTypes.associateBy { it.id }

        val needsPhysical = report.specialAttackers > report.physicalAttackers + 1
        val needsSpecial = report.physicalAttackers > report.specialAttackers + 1
        val needsSpeed = baseTeam.none { it.pokemon.spe >= 100 }

        var candidates = repo.listPokemon(
            gameId = gameId,
            regionalOnly = regionalOnly,
            includeAltForms = false,
        )
        if (candidates.size < 20) {
            candidates = repo.listPokemon(
                gameId = gameId,
                regionalOnly = false,
                includeAltForms = false,
            )
        }

        val scored = mutableListOf<Recommendation>()
        for (cand in candidates) {
            if (cand.speciesId in existingSpeciesIds) continue
            if (!allowLegendaries && (cand.isLegendary || cand.isMythical)) continue
            if (cand.bst < 420) continue

            val suggestedAb = bestAbilityForTeam(cand, urgentWeakTypes.keys)
            val profile = engine.defensiveProfile(cand, suggestedAb)

            var score = 0.0
            val reasons = mutableListOf<String>()
            val coveredWeaknesses = mutableListOf<TypeInfo>()
            var newOffCov = emptyList<TypeInfo>()

            val immunitiesFixed = mutableListOf<String>()
            val resistsFixed = mutableListOf<String>()
            for ((_, wtInfo) in urgentWeakTypes) {
                val mult = profile.multipliers[wtInfo] ?: 1.0
                val wCount = report.weakCounts[wtInfo] ?: 0
                val weight = when {
                    wCount >= 3 -> 14.0
                    wCount == 2 -> 10.0
                    else -> 7.0
                }
                if (mult == 0.0) {
                    score += weight * 1.35
                    coveredWeaknesses.add(wtInfo)
                    immunitiesFixed.add(wtInfo.name)
                } else if (mult <= 0.5) {
                    score += weight
                    coveredWeaknesses.add(wtInfo)
                    resistsFixed.add(wtInfo.name)
                }
            }

            if (immunitiesFixed.isNotEmpty()) {
                val abSuffix = if (suggestedAb != null) " (con ${suggestedAb.name})" else ""
                reasons.add("Aporta inmunidad a ${immunitiesFixed.take(3).joinToString(", ")}$abSuffix")
            }
            if (resistsFixed.isNotEmpty()) {
                reasons.add("Resiste debilidades clave: ${resistsFixed.take(3).joinToString(", ")}")
            }

            for ((atkType, mult) in profile.weaknesses) {
                if (atkType.id in sharedWeakTypeIds) {
                    score -= if (mult >= 4.0) 14.0 else 9.0
                } else if ((report.weakCounts[atkType] ?: 0) >= 1 && mult >= 4.0) {
                    score -= 6.0
                }
            }

            val candCombo = cand.types.map { it.id }.toSet()
            if (candCombo in existingTypeCombos) {
                score -= 12.0
            }

            val candSeIds = mutableSetOf<Int>()
            for (stab in cand.types) {
                for (target in engine.offensiveSuperEffectiveTargets(stab.id)) {
                    if (target.id in uncoveredTypeIds) candSeIds.add(target.id)
                }
            }
            if (candSeIds.isNotEmpty()) {
                newOffCov = candSeIds.sorted().mapNotNull { typesById[it] }
                score += min(newOffCov.size, 5) * 4.5
                reasons.add("Cobertura supereficaz nueva: ${newOffCov.take(3).joinToString(", ") { it.name }}")
            }

            val isPhys = cand.atk > cand.spa + 10
            val isSpec = cand.spa > cand.atk + 10
            if (needsPhysical && isPhys) {
                score += 7.0
                reasons.add("Equilibra el equipo con daño Físico")
            } else if (needsSpecial && isSpec) {
                score += 7.0
                reasons.add("Equilibra el equipo con daño Especial")
            }

            if (needsSpeed && cand.spe >= 100) {
                score += 6.0
                reasons.add("Aporta velocidad alta (Vel base ${cand.spe})")
            }

            score += min(cand.bst, 600) / 55.0

            if (reasons.isEmpty()) {
                reasons.add("Sólido balance general (Total ${cand.bst})")
            }

            scored.add(
                Recommendation(
                    pokemon = cand,
                    suggestedAbility = suggestedAb,
                    score = round(score * 100.0) / 100.0,
                    reasons = reasons,
                    coveredWeaknesses = coveredWeaknesses,
                    newOffensiveCoverage = newOffCov,
                )
            )
        }

        scored.sortWith(
            compareByDescending<Recommendation> { it.score }
                .thenByDescending { it.pokemon.bst }
                .thenBy { it.pokemon.name }
        )
        return scored.take(limit)
    }
}
