package com.kurodex.app.domain.model

import kotlin.math.roundToInt

data class GameContext(
    val id: Int,
    val versionGroupId: Int,
    val name: String,
    val shortName: String,
    val regionTitle: String,
    val generationId: Int,
    val maxSpeciesId: Int,
    val hasAbilities: Boolean,
    val hasPhysicalSpecialSplit: Boolean,
    val hasFairyType: Boolean,
    val hasMegas: Boolean,
    val regionalPokedexId: Int? = null,
    val isGlobalCatalog: Boolean = false,
) {
    val romanGeneration: String
        get() = if (isGlobalCatalog) {
            "I–IX"
        } else {
            when (generationId) {
                1 -> "I"
                2 -> "II"
                3 -> "III"
                4 -> "IV"
                5 -> "V"
                6 -> "VI"
                7 -> "VII"
                8 -> "VIII"
                9 -> "IX"
                else -> generationId.toString()
            }
        }
}

data class TypeInfo(
    val id: Int,
    val identifier: String,
    val name: String,
    val nameEn: String,
    val colorHex: String,
    val isSpecialPreGen4: Boolean,
)

data class AbilityInfo(
    val id: Int,
    val identifier: String,
    val name: String,
    val nameEn: String,
    val description: String,
    val effectText: String = "",
) {
    val primaryEffect: String get() = effectText.ifBlank { description }
}

data class MoveInfo(
    val id: Int,
    val identifier: String,
    val name: String,
    val nameEn: String,
    val description: String,
    val typeInfo: TypeInfo,
    val category: String, // "physical", "special", "status"
    val power: Int?,
    val accuracy: Int?,
    val pp: Int?,
    val priority: Int = 0,
    val effectChance: Int? = null,
    val effectText: String = "",
) {
    val primaryEffect: String get() = effectText.ifBlank { description }

    val categoryEs: String
        get() = when (category) {
            "physical" -> "Físico"
            "special" -> "Especial"
            "status" -> "Estado"
            else -> category
        }
}

data class ItemInfo(
    val id: Int,
    val identifier: String,
    val name: String,
    val nameEn: String,
    val categoryKey: String,
    val effectText: String,
    val description: String,
    val flingPower: Int? = null,
    val cost: Int = 0,
    val debutGenerationId: Int = 1,
) {
    val primaryEffect: String get() = effectText.ifBlank { description }
}

data class LearnsetEntry(
    val move: MoveInfo,
    val method: String, // "level-up", "machine", "egg", "tutor"
    val level: Int,
) {
    val methodEs: String
        get() = when (method) {
            "level-up" -> "Nivel"
            "machine" -> "MT / MO"
            "egg" -> "Huevo"
            "tutor" -> "Tutor"
            else -> method
        }

    val levelDisplay: String
        get() = if (method == "level-up") {
            if (level == 0) "Evo" else "Nv. $level"
        } else {
            methodEs
        }
}

data class EncounterEntry(
    val locationName: String,
    val method: String,
    val minLevel: Int,
    val maxLevel: Int,
    val chance: Int,
) {
    val levelRangeDisplay: String
        get() = if (minLevel == maxLevel) "Nv. $minLevel" else "Nv. $minLevel–$maxLevel"
}

data class NatureInfo(
    val id: Int,
    val identifier: String,
    val name: String,
    val nameEn: String,
    val increasedStat: String?,
    val decreasedStat: String?,
) {
    val isNeutral: Boolean get() = increasedStat == null

    val summaryEs: String
        get() {
            if (isNeutral) return "Neutra"
            fun label(code: String?): String = when (code) {
                "atk" -> "Atq"
                "def" -> "Def"
                "spa" -> "Atq. Esp"
                "spd" -> "Def. Esp"
                "spe" -> "Vel"
                else -> ""
            }
            return "+${label(increasedStat)} / −${label(decreasedStat)}"
        }
}

data class EvolutionStage(
    val speciesId: Int,
    val defaultFormId: Int,
    val name: String,
    val evolvesFromSpeciesId: Int?,
    val evolutionDetail: String,
    val spritePath: String,
    val shinyPath: String,
    val isAvailableInGen: Boolean,
) {
    val dexNumberStr: String get() = "#%03d".format(speciesId)
}

data class TrackerProfile(
    val profileId: Int,
    val name: String,
    val baseGameId: Int = 0,
    val notes: String = "",
    val updatedAt: String = "",
)

data class TrackerEntry(
    val gameId: Int,
    val formId: Int,
    val caught: Boolean,
    val shinyCaught: Boolean,
    val nickname: String = "",
    val notes: String = "",
    val level: Int = 50,
    val abilityId: Int? = null,
    val natureId: Int? = null,
    val item: String = "",
    val moveIds: List<Int> = emptyList(),
    val profileId: Int? = null,
)

data class PokemonForm(
    val formId: Int,
    val speciesId: Int,
    val identifier: String,
    val name: String,
    val nameEn: String,
    val genus: String,
    val flavorText: String,
    val formName: String,
    val showdownName: String,
    val isDefault: Boolean,
    val isMega: Boolean,
    val isRegional: Boolean,
    val isLegendary: Boolean,
    val isMythical: Boolean,
    val isParadox: Boolean,
    val type1: TypeInfo,
    val type2: TypeInfo?,
    val hp: Int,
    val atk: Int,
    val defense: Int,
    val spa: Int,
    val spd: Int,
    val spe: Int,
    val ability1: AbilityInfo?,
    val ability2: AbilityInfo?,
    val hiddenAbility: AbilityInfo?,
    val spritePath: String,
    val shinyPath: String,
    val heightDm: Int = 0,
    val weightHg: Int = 0,
    val genderRate: Int = -1,
    val captureRate: Int = 45,
    val baseHappiness: Int = 50,
    val growthRate: String = "",
    val eggGroups: String = "",
    val caught: Boolean = false,
    val shinyCaught: Boolean = false,
    val nickname: String = "",
    val notes: String = "",
    val caughtLevel: Int = 50,
    val caughtAbilityId: Int? = null,
    val caughtNatureId: Int? = null,
    val caughtItem: String = "",
    val caughtMoveIds: List<Int> = emptyList(),
) {
    val dexNumberStr: String get() = "#%03d".format(speciesId)

    val displayName: String
        get() = if (isDefault || formName == "Base") name else "$name ($formName)"

    val labeledName: String get() = "$dexNumberStr $displayName"

    val bst: Int get() = hp + atk + defense + spa + spd + spe

    val types: List<TypeInfo> get() = if (type2 != null) listOf(type1, type2) else listOf(type1)

    val regularAbilities: List<AbilityInfo>
        get() = buildList {
            if (ability1 != null) add(ability1)
            if (ability2 != null) add(ability2)
        }

    val allAbilities: List<Pair<AbilityInfo, Boolean>>
        get() = buildList {
            regularAbilities.forEach { add(it to false) }
            if (hiddenAbility != null) add(hiddenAbility to true)
        }

    val isGmax: Boolean
        get() = "-gmax" in identifier || "-eternamax" in identifier

    val formCategory: String
        get() = when {
            isDefault -> "base"
            isMega -> "mega"
            isGmax -> "gmax"
            isRegional -> "regional"
            else -> "special"
        }

    val rarityLabel: String
        get() = when {
            isParadox -> "Paradoja"
            isMythical -> "Singular"
            isLegendary -> "Legendario"
            else -> "Común"
        }

    val heightM: Double get() = heightDm / 10.0
    val weightKg: Double get() = weightHg / 10.0

    val genderDisplay: String
        get() {
            if (genderRate < 0) return "Sin género"
            val femalePct = (genderRate / 8.0) * 100.0
            val malePct = 100.0 - femalePct
            return "%.1f%% ♂ / %.1f%% ♀".format(malePct, femalePct)
        }
}

data class DefensiveProfile(
    val multipliers: Map<TypeInfo, Double>,
    val weaknesses: List<Pair<TypeInfo, Double>>,
    val resistances: List<Pair<TypeInfo, Double>>,
    val immunities: List<TypeInfo>,
    val neutrals: List<TypeInfo>,
)

data class TeamMember(
    val slotIndex: Int,
    val pokemon: PokemonForm,
    val activeAbility: AbilityInfo? = null,
    val nature: NatureInfo? = null,
    val moves: List<MoveInfo> = emptyList(),
    val item: String = "",
) {
    fun effectiveAbility(hasAbilities: Boolean): AbilityInfo? {
        if (!hasAbilities) return null
        return activeAbility ?: pokemon.ability1
    }

    fun effectiveSpeedScore(): Int {
        val base = pokemon.spe
        return when {
            nature?.increasedStat == "spe" -> (base * 1.1).roundToInt()
            nature?.decreasedStat == "spe" -> (base * 0.9).roundToInt()
            else -> base
        }
    }
}

data class SavedTeamSlot(
    val formId: Int,
    val abilityId: Int? = null,
    val natureId: Int? = null,
    val item: String = "",
    val moveIds: List<Int> = emptyList(),
)

data class SavedTeam(
    val teamId: Int,
    val gameId: Int,
    val teamName: String,
    val slots: List<SavedTeamSlot>,
    val updatedAt: String,
)

data class SpeedTierEntry(
    val name: String,
    val baseSpeed: Int,
    val effectiveSpeed: Int,
    val isTeamMember: Boolean,
    val note: String = "",
)

data class TeamAnalysisReport(
    val activeTypes: List<TypeInfo>,
    val defensiveMatrix: List<Map<TypeInfo, Double>>,
    val weakCounts: Map<TypeInfo, Int>,
    val resistCounts: Map<TypeInfo, Int>,
    val immuneCounts: Map<TypeInfo, Int>,
    val criticalAlerts: List<String>,
    val warnings: List<String>,
    val coveredTypes: List<TypeInfo>,
    val uncoveredTypes: List<TypeInfo>,
    val physicalAttackers: Int,
    val specialAttackers: Int,
    val mixedAttackers: Int,
    val memberRoles: List<String>,
    val speedTiers: List<SpeedTierEntry>,
    val balanceScore: Int,
)

data class Recommendation(
    val pokemon: PokemonForm,
    val suggestedAbility: AbilityInfo?,
    val score: Double,
    val reasons: List<String>,
    val coveredWeaknesses: List<TypeInfo>,
    val newOffensiveCoverage: List<TypeInfo>,
)

data class TrackerSummary(
    val total: Int,
    val caught: Int,
    val missing: Int,
    val shiny: Int,
)
