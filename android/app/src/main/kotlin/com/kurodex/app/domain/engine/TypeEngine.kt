package com.kurodex.app.domain.engine

import com.kurodex.app.domain.model.AbilityInfo
import com.kurodex.app.domain.model.DefensiveProfile
import com.kurodex.app.domain.model.GameContext
import com.kurodex.app.domain.model.MoveInfo
import com.kurodex.app.domain.model.PokemonForm
import com.kurodex.app.domain.model.TypeInfo
import kotlin.math.round

private val SUPER_EFFECTIVE_REDUCERS = setOf("filter", "solid-rock", "prism-armor")

class TypeEngine(
    val game: GameContext,
    val activeTypes: List<TypeInfo>,
    private val efficacyMap: Map<Pair<Int, Int>, Double>,
    private val abilityModifiers: Map<Int, Map<Int, Double>>,
) {
    fun singleTypeMultiplier(attackingTypeId: Int, defendingTypeId: Int): Double {
        return efficacyMap[attackingTypeId to defendingTypeId] ?: 1.0
    }

    fun defensiveMultiplier(
        attackingTypeId: Int,
        defType1Id: Int,
        defType2Id: Int? = null,
        ability: AbilityInfo? = null,
    ): Double {
        var mult = singleTypeMultiplier(attackingTypeId, defType1Id)
        if (defType2Id != null && defType2Id != defType1Id) {
            mult *= singleTypeMultiplier(attackingTypeId, defType2Id)
        }

        if (game.hasAbilities && ability != null) {
            val abIdent = ability.identifier
            if (abIdent == "wonder-guard") {
                return if (mult > 1.0) round4(mult) else 0.0
            }

            val modTable = abilityModifiers[ability.id]
            val mod = modTable?.get(attackingTypeId)
            if (mod != null) {
                mult *= mod
            }

            if (abIdent in SUPER_EFFECTIVE_REDUCERS && mult > 1.0) {
                mult *= 0.75
            }
        }

        return round4(mult)
    }

    fun defensiveProfile(
        pokemon: PokemonForm,
        ability: AbilityInfo? = null,
    ): DefensiveProfile {
        val activeAb = if (game.hasAbilities) ability else null
        val t1 = pokemon.type1.id
        val t2 = pokemon.type2?.id

        val multipliers = LinkedHashMap<TypeInfo, Double>()
        val weaknesses = mutableListOf<Pair<TypeInfo, Double>>()
        val resistances = mutableListOf<Pair<TypeInfo, Double>>()
        val immunities = mutableListOf<TypeInfo>()
        val neutrals = mutableListOf<TypeInfo>()

        for (atkType in activeTypes) {
            val m = defensiveMultiplier(atkType.id, t1, t2, activeAb)
            multipliers[atkType] = m
            when {
                m == 0.0 -> immunities.add(atkType)
                m > 1.0 -> weaknesses.add(atkType to m)
                m < 1.0 -> resistances.add(atkType to m)
                else -> neutrals.add(atkType)
            }
        }

        weaknesses.sortWith(compareByDescending<Pair<TypeInfo, Double>> { it.second }.thenBy { it.first.name })
        resistances.sortWith(compareBy<Pair<TypeInfo, Double>> { it.second }.thenBy { it.first.name })

        return DefensiveProfile(
            multipliers = multipliers,
            weaknesses = weaknesses,
            resistances = resistances,
            immunities = immunities,
            neutrals = neutrals,
        )
    }

    fun offensiveSuperEffectiveTargets(attackingTypeId: Int): List<TypeInfo> {
        return activeTypes.filter { defT ->
            singleTypeMultiplier(attackingTypeId, defT.id) > 1.0
        }
    }

    fun effectiveMoveCategory(move: MoveInfo): String {
        if (move.category == "status") return "status"
        if (!game.hasPhysicalSpecialSplit) {
            return if (move.typeInfo.isSpecialPreGen4) "special" else "physical"
        }
        return move.category
    }

    private fun round4(v: Double): Double = round(v * 10000.0) / 10000.0
}
