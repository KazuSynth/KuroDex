package com.kurodex.app.domain.engine

import com.kurodex.app.domain.model.GameContext
import com.kurodex.app.domain.model.PokemonForm
import com.kurodex.app.domain.model.SpeedTierEntry
import com.kurodex.app.domain.model.TeamAnalysisReport
import com.kurodex.app.domain.model.TeamMember
import com.kurodex.app.domain.model.TypeInfo
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

fun classifyRole(member: TeamMember, hasSplit: Boolean): String {
    val p = member.pokemon
    var offensePhys = p.atk
    var offenseSpec = p.spa
    val bulkPhys = (p.hp + p.defense) / 2.0
    val bulkSpec = (p.hp + p.spd) / 2.0

    if (member.moves.isNotEmpty()) {
        var physCnt = 0
        var specCnt = 0
        for (mv in member.moves) {
            if (mv.category == "status") continue
            val cat = if (!hasSplit) {
                if (mv.typeInfo.isSpecialPreGen4) "special" else "physical"
            } else {
                mv.category
            }
            if (cat == "physical") physCnt++
            else if (cat == "special") specCnt++
        }
        if (physCnt > specCnt && physCnt >= 2) offensePhys += 12
        else if (specCnt > physCnt && specCnt >= 2) offenseSpec += 12
    }

    val maxOff = max(offensePhys, offenseSpec)
    val maxBulk = max(bulkPhys, bulkSpec)

    if (maxBulk >= 95.0 && maxBulk >= maxOff) {
        if (bulkPhys >= bulkSpec + 12) return "Muro Físico"
        if (bulkSpec >= bulkPhys + 12) return "Muro Especial"
        return "Tanque Equilibrado"
    }

    if (abs(offensePhys - offenseSpec) <= 12 && maxOff >= 85) {
        return if (p.spe >= 90) "Atacante Mixto Rápido" else "Atacante Mixto"
    }

    if (offensePhys > offenseSpec) {
        if (p.spe >= 95) return "Atacante Físico Rápido"
        if (bulkPhys >= 85) return "Luchador Físico (Bulky)"
        return "Atacante Físico"
    }

    if (p.spe >= 95) return "Atacante Especial Rápido"
    if (bulkSpec >= 85) return "Atacante Especial (Bulky)"
    return "Atacante Especial"
}

class TeamAnalyzer(
    private val game: GameContext,
    private val engine: TypeEngine,
) {
    fun analyze(
        members: List<TeamMember>,
        speedBenchmarks: List<PokemonForm> = emptyList(),
    ): TeamAnalysisReport {
        val activeTypes = engine.activeTypes
        val defensiveMatrix = mutableListOf<Map<TypeInfo, Double>>()
        val weakCounts = LinkedHashMap<TypeInfo, Int>().apply { activeTypes.forEach { put(it, 0) } }
        val resistCounts = LinkedHashMap<TypeInfo, Int>().apply { activeTypes.forEach { put(it, 0) } }
        val immuneCounts = LinkedHashMap<TypeInfo, Int>().apply { activeTypes.forEach { put(it, 0) } }

        for (member in members) {
            val ab = member.effectiveAbility(game.hasAbilities)
            val profile = engine.defensiveProfile(member.pokemon, ab)
            defensiveMatrix.add(profile.multipliers)
            for ((atkType, mult) in profile.multipliers) {
                when {
                    mult == 0.0 -> immuneCounts[atkType] = (immuneCounts[atkType] ?: 0) + 1
                    mult > 1.0 -> weakCounts[atkType] = (weakCounts[atkType] ?: 0) + 1
                    mult < 1.0 -> resistCounts[atkType] = (resistCounts[atkType] ?: 0) + 1
                }
            }
        }

        val criticalAlerts = mutableListOf<String>()
        val warnings = mutableListOf<String>()
        for (atkType in activeTypes) {
            val w = weakCounts[atkType] ?: 0
            val safeSwitchIns = (resistCounts[atkType] ?: 0) + (immuneCounts[atkType] ?: 0)
            when {
                w >= 3 -> criticalAlerts.add(
                    "Debilidad crítica a ${atkType.name}: $w integrantes son débiles (resistencias/inmunidades: $safeSwitchIns)."
                )
                w >= 1 && safeSwitchIns == 0 && members.size >= 2 -> criticalAlerts.add(
                    "Sin respuesta segura ante ${atkType.name}: $w débil(es) y ninguna resistencia ni inmunidad al cambio."
                )
                w == 2 && safeSwitchIns < 2 && members.size >= 3 -> warnings.add(
                    "Cuidado con ${atkType.name}: 2 integrantes débiles con solo $safeSwitchIns resistencia(s)."
                )
            }
        }

        val coveredIds = mutableSetOf<Int>()
        var physicalAttackers = 0
        var specialAttackers = 0
        var mixedAttackers = 0
        val memberRoles = mutableListOf<String>()

        for (member in members) {
            memberRoles.add(classifyRole(member, game.hasPhysicalSpecialSplit))
            val attackingMoves = member.moves.filter { it.category != "status" }
            if (attackingMoves.isNotEmpty()) {
                var physM = 0
                var specM = 0
                for (mv in attackingMoves) {
                    engine.offensiveSuperEffectiveTargets(mv.typeInfo.id).forEach { coveredIds.add(it.id) }
                    when (engine.effectiveMoveCategory(mv)) {
                        "physical" -> physM++
                        "special" -> specM++
                    }
                }
                when {
                    physM > 0 && specM > 0 && abs(physM - specM) <= 1 -> mixedAttackers++
                    physM >= specM -> physicalAttackers++
                    else -> specialAttackers++
                }
            } else {
                var stabPhys = 0
                var stabSpec = 0
                for (stabType in member.pokemon.types) {
                    engine.offensiveSuperEffectiveTargets(stabType.id).forEach { coveredIds.add(it.id) }
                    if (!game.hasPhysicalSpecialSplit) {
                        if (stabType.isSpecialPreGen4) stabSpec++ else stabPhys++
                    }
                }
                if (!game.hasPhysicalSpecialSplit) {
                    when {
                        stabPhys > 0 && stabSpec > 0 -> mixedAttackers++
                        stabSpec > stabPhys -> specialAttackers++
                        else -> physicalAttackers++
                    }
                } else {
                    when {
                        abs(member.pokemon.atk - member.pokemon.spa) <= 12 -> mixedAttackers++
                        member.pokemon.atk > member.pokemon.spa -> physicalAttackers++
                        else -> specialAttackers++
                    }
                }
            }
        }

        val coveredTypes = activeTypes.filter { it.id in coveredIds }
        val uncoveredTypes = activeTypes.filter { it.id !in coveredIds }

        if (members.size >= 3) {
            if (physicalAttackers > 0 && specialAttackers == 0 && mixedAttackers == 0) {
                warnings.add("Desbalance ofensivo: todo el equipo ataca por el lado Físico (vulnerable a muros físicos).")
            } else if (specialAttackers > 0 && physicalAttackers == 0 && mixedAttackers == 0) {
                warnings.add("Desbalance ofensivo: todo el equipo ataca por el lado Especial (vulnerable a muros especiales).")
            }
        }

        val speedEntries = mutableListOf<SpeedTierEntry>()
        val teamSpeciesIds = members.map { it.pokemon.speciesId }.toSet()
        for (member in members) {
            val effSpe = member.effectiveSpeedScore()
            val nat = member.nature
            val natNote = if (nat != null && (nat.increasedStat == "spe" || nat.decreasedStat == "spe")) {
                " (${nat.name})"
            } else {
                ""
            }
            speedEntries.add(
                SpeedTierEntry(
                    name = member.pokemon.displayName,
                    baseSpeed = member.pokemon.spe,
                    effectiveSpeed = effSpe,
                    isTeamMember = true,
                    note = "Tu equipo$natNote",
                )
            )
        }
        for (bench in speedBenchmarks) {
            if (bench.speciesId in teamSpeciesIds) continue
            speedEntries.add(
                SpeedTierEntry(
                    name = bench.displayName,
                    baseSpeed = bench.spe,
                    effectiveSpeed = bench.spe,
                    isTeamMember = false,
                    note = "Amenaza rápida",
                )
            )
        }
        speedEntries.sortWith(
            compareByDescending<SpeedTierEntry> { it.effectiveSpeed }
                .thenByDescending { it.isTeamMember }
                .thenBy { it.name }
        )

        val score = if (members.isEmpty()) {
            0
        } else {
            val coverageRatio = coveredTypes.size.toDouble() / max(1, activeTypes.size)
            var s = (45.0 + coverageRatio * 40.0).roundToInt()
            s -= criticalAlerts.size * 12
            s -= warnings.size * 5
            if (physicalAttackers > 0 && (specialAttackers > 0 || mixedAttackers > 0)) s += 10
            if (members.any { it.pokemon.spe >= 95 }) s += 5
            max(0, min(100, s))
        }

        return TeamAnalysisReport(
            activeTypes = activeTypes,
            defensiveMatrix = defensiveMatrix,
            weakCounts = weakCounts,
            resistCounts = resistCounts,
            immuneCounts = immuneCounts,
            criticalAlerts = criticalAlerts,
            warnings = warnings,
            coveredTypes = coveredTypes,
            uncoveredTypes = uncoveredTypes,
            physicalAttackers = physicalAttackers,
            specialAttackers = specialAttackers,
            mixedAttackers = mixedAttackers,
            memberRoles = memberRoles,
            speedTiers = speedEntries,
            balanceScore = score,
        )
    }
}
