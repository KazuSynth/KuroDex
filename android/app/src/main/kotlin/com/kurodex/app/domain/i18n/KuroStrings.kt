package com.kurodex.app.domain.i18n

/**
 * Pure-Kotlin localization engine for KuroDex Android (Español, Português Brasileiro, English).
 * Defaults to "auto", automatically resolving from the device locale (pt -> pt_BR, en -> en, else es).
 */
data class KuroUiStrings(
    val langCode: String,
    // Bottom nav
    val navPokedex: String,
    val navTeams: String,
    val navCompare: String,
    val navTracker: String,
    val navMore: String,
    // Language picker
    val langTitle: String,
    val langAuto: String,
    val langEs: String,
    val langPtBr: String,
    val langEn: String,
    val langShortBadge: String,
    // Splash
    val splashLoading: String,
    val initErrorTitle: String,
    // Pokédex Catalog
    val searchPokedexHint: String,
    val globalShort: String,
    val formBase: String,
    val formAll: String,
    val formRegional: String,
    val formMega: String,
    val formGmax: String,
    val formSpecial: String,
    val noPokemonFound: String,
    val clearFilters: String,
    val catalogFiltersTitle: String,
    val reset: String,
    val rarityLabel: String,
    val rarityAll: String,
    val rarityCommon: String,
    val rarityLegendary: String,
    val rarityMythical: String,
    val rarityParadox: String,
    val formsSectionTitle: String,
    val formsBaseOnly: String,
    val formsAllCount: String,
    val formsMegaPrimal: String,
    val captureStatusTitle: String,
    val allLabel: String,
    val caughtLabel: String,
    val missingLabel: String,
    val shinyLabel: String,
    val type1Label: String,
    val type2Label: String,
    val anyLabel: String,
    val historicalContextTitle: String,
    // Detail
    val normalLabel: String,
    val singleFormSuffix: String,
    val heightLabel: String,
    val weightLabel: String,
    val catchRateLabel: String,
    val genderLabel: String,
    val historicalDataPrefix: String,
    val markCaught: String,
    val markShiny: String,
    val baseStatsTitle: String,
    val abilitiesDefenseTitle: String,
    val tapAbilityHint: String,
    val abilityPrimary: String,
    val abilityHidden: String,
    val activeTag: String,
    val weaknessesLabel: String,
    val immunitiesLabel: String,
    val resistancesLabel: String,
    val evolutionChainTitle: String,
    val encountersTitle: String,
    val movesTitle: String,
    val methodLevel: String,
    val methodMachine: String,
    val methodTutor: String,
    val methodEgg: String,
    val noMovesRecorded: String,
    // Compare / Team / Tracker / More
    val compareTitle: String,
    val compareSubtitle: String,
    val statsComparisonTitle: String,
    val abilitiesSectionTitle: String,
    val weaknessesImmunitiesTitle: String,
    val tapToChange: String,
    val tapToPick: String,
    val teamBuilderTitle: String,
    val trackerTitle: String,
    val moreEncyclopedia: String,
    val moreBackup: String,
    val backupDesc: String,
    val onlyCaughtChip: String,
    val includeFormsChip: String,
    // Move Dex / Item Dex / Ability Dex / Natures
    val dexTabMoves: String,
    val dexTabItems: String,
    val dexTabAbilities: String,
    val dexTabNatures: String,
    val dexSearchMoves: String,
    val dexSearchItems: String,
    val dexSearchAbilities: String,
    val dexSearchNatures: String,
    val dexAllTypes: String,
    val dexAbilitiesGen12Notice: String,
    val dexPriorityLabel: String,
    val dexEffectChanceSuffix: String,
    val dexFlingLabel: String,
    val dexDebutPrefix: String,
    val dexNatureAll: String,
    val dexNatureNeutral: String,
    val dexNatureNeutralBadge: String,
    val dexNatureDownAny: String,
    val dexNoResults: String,
    val catAll: String,
    val catPhysical: String,
    val catSpecial: String,
    val catStatus: String,
    val powShort: String,
    val accShort: String,
    // Stats
    val statHp: String,
    val statAtk: String,
    val statDef: String,
    val statSpa: String,
    val statSpd: String,
    val statSpe: String,
    // Common buttons / sheets
    val btnSave: String,
    val btnLoad: String,
    val btnSuggest: String,
    val btnCancel: String,
    val btnCreate: String,
    val btnClose: String,
    val btnCopy: String,
    val btnImport: String,
    val btnChangePokemon: String,
    val genSearchHint: String,
    val genGlobalSub: String,
    val genUpToPrefix: String,
    val pickerSearchHint: String,
    val evoBranchedFmt: String,
    val genForPokemonPrefix: String,
    // Team Builder
    val teamNameLabel: String,
    val teamSlotPrefix: String,
    val teamDiagTitle: String,
    val teamOffenseBalanceFmt: String,
    val teamOffenseCovTitle: String,
    val teamFullCov: String,
    val teamUncoveredLabel: String,
    val teamCoveredLabel: String,
    val teamSpeedTiersTitle: String,
    val teamSpeedShort: String,
    val teamSmartSuggestions: String,
    val teamSavedTeamsTitle: String,
    val teamNewEmpty: String,
    val teamNoSaved: String,
    val teamMembersSuffix: String,
    val teamShowdownTitle: String,
    val teamShowdownHint: String,
    val teamAbilityLabel: String,
    val teamNatureLabel: String,
    val teamItemLabel: String,
    val teamSearchMoveHint: String,
    val teamApplySlot: String,
    // Tracker
    val trackerSearchHint: String,
    val trackerUncaughtSub: String,
    val trackerCaughtSubFmt: String,
    val trackerProfilesTitle: String,
    val trackerNewBtn: String,
    val trackerNewDialogTitle: String,
    val trackerNewNameLabel: String,
    val trackerNewNotesLabel: String,
    val trackerRenameTitle: String,
    val trackerRenameLabel: String,
    val trackerToTeam: String,
    val trackerCaughtSwitch: String,
    val trackerLevelPrefix: String,
    val trackerNickLabel: String,
    val trackerItemLabel: String,
    val trackerNotesLabel: String,
    val trackerSaveSheetBtn: String,
)

object KuroI18n {
    val SUPPORTED_PREFS = listOf("auto", "es", "pt_BR", "en")

    fun detectDeviceLanguage(localeTag: String?): String {
        val norm = (localeTag ?: "").trim().lowercase().replace('-', '_')
        return when {
            norm.startsWith("pt") -> "pt_BR"
            norm.startsWith("en") -> "en"
            norm.startsWith("es") -> "es"
            else -> "es"
        }
    }

    fun resolveLanguage(pref: String?, deviceLocaleTag: String?): String {
        val norm = (pref ?: "auto").trim().lowercase().replace('-', '_')
        return when {
            norm.isEmpty() || norm == "auto" || norm == "system" -> detectDeviceLanguage(deviceLocaleTag)
            norm.startsWith("pt") -> "pt_BR"
            norm.startsWith("en") -> "en"
            norm.startsWith("es") -> "es"
            else -> detectDeviceLanguage(deviceLocaleTag)
        }
    }

    fun strings(langCode: String): KuroUiStrings = when (langCode) {
        "pt_BR" -> PT_BR_STRINGS
        "en" -> EN_STRINGS
        else -> ES_STRINGS
    }

    private val TYPE_NAMES_PT = mapOf(
        "normal" to "Normal",
        "fire" to "Fogo",
        "water" to "Água",
        "electric" to "Elétrico",
        "grass" to "Planta",
        "ice" to "Gelo",
        "fighting" to "Lutador",
        "poison" to "Venenoso",
        "ground" to "Terrestre",
        "flying" to "Voador",
        "psychic" to "Psíquico",
        "bug" to "Inseto",
        "rock" to "Pedra",
        "ghost" to "Fantasma",
        "dragon" to "Dragão",
        "dark" to "Sombrio",
        "steel" to "Aço",
        "fairy" to "Fada",
    )

    private val NATURE_NAMES_PT = mapOf(
        "hardy" to "Forte",
        "lonely" to "Solitária",
        "brave" to "Valente",
        "adamant" to "Firme",
        "naughty" to "Travessa",
        "bold" to "Ousada",
        "docile" to "Dócil",
        "relaxed" to "Tranquila",
        "impish" to "Agitada",
        "lax" to "Relaxada",
        "timid" to "Tímida",
        "hasty" to "Apressada",
        "serious" to "Séria",
        "jolly" to "Alegre",
        "naive" to "Ingênua",
        "modest" to "Modesta",
        "mild" to "Mansa",
        "quiet" to "Quieta",
        "bashful" to "Acanhada",
        "rash" to "Imprudente",
        "calm" to "Calma",
        "gentle" to "Gentil",
        "sassy" to "Atrevida",
        "careful" to "Cuidadosa",
        "quirky" to "Peculiar",
    )

    fun localizeTypeName(identifier: String, nameEs: String, nameEn: String, langCode: String): String = when (langCode) {
        "en" -> nameEn.ifBlank { nameEs }
        "pt_BR" -> TYPE_NAMES_PT[identifier.lowercase()] ?: nameEs
        else -> nameEs
    }

    fun localizeNatureName(identifier: String, nameEs: String, nameEn: String, langCode: String): String = when (langCode) {
        "en" -> nameEn.ifBlank { nameEs }
        "pt_BR" -> NATURE_NAMES_PT[identifier.lowercase()] ?: nameEs
        else -> nameEs
    }

    fun localizeMoveCategory(category: String, langCode: String): String = when (langCode) {
        "en" -> when (category) {
            "physical" -> "Physical"
            "special" -> "Special"
            "status" -> "Status"
            else -> category
        }
        "pt_BR" -> when (category) {
            "physical" -> "Físico"
            "special" -> "Especial"
            "status" -> "Status"
            else -> category
        }
        else -> when (category) {
            "physical" -> "Físico"
            "special" -> "Especial"
            "status" -> "Estado"
            else -> category
        }
    }

    fun localizeItemCategory(categoryKey: String, langCode: String): String = when (langCode) {
        "pt_BR" -> when (categoryKey) {
            "all" -> "Todos"
            "held_battle" -> "Combate"
            "berries" -> "Frutas (Berries)"
            "evolution" -> "Evolução"
            "medicine" -> "Medicina"
            "balls" -> "Poké Bolas"
            "training" -> "Treino"
            else -> categoryKey
        }
        "en" -> when (categoryKey) {
            "all" -> "All"
            "held_battle" -> "Battle / Held"
            "berries" -> "Berries"
            "evolution" -> "Evolution"
            "medicine" -> "Medicine"
            "balls" -> "Poké Balls"
            "training" -> "Training"
            else -> categoryKey
        }
        else -> when (categoryKey) {
            "all" -> "Todos"
            "held_battle" -> "Combate"
            "berries" -> "Bayas"
            "evolution" -> "Evolución"
            "medicine" -> "Medicina"
            "balls" -> "Poké Balls"
            "training" -> "Entrenamiento"
            else -> categoryKey
        }
    }

    fun localizeStatShort(statCode: String?, langCode: String): String = when (langCode) {
        "en" -> when (statCode) {
            "hp" -> "HP"
            "atk" -> "Atk"
            "def" -> "Def"
            "spa" -> "Sp.Atk"
            "spd" -> "Sp.Def"
            "spe" -> "Spe"
            else -> ""
        }
        else -> when (statCode) {
            "hp" -> "PS"
            "atk" -> "Atq"
            "def" -> "Def"
            "spa" -> "At.Esp"
            "spd" -> "Def.Esp"
            "spe" -> "Vel"
            else -> ""
        }
    }

    fun localizeLearnMethod(method: String, langCode: String): String = when (langCode) {
        "en" -> when (method) {
            "level-up" -> "Level"
            "machine" -> "TM / HM"
            "egg" -> "Egg"
            "tutor" -> "Tutor"
            else -> method
        }
        "pt_BR" -> when (method) {
            "level-up" -> "Nível"
            "machine" -> "TM / HM"
            "egg" -> "Ovo"
            "tutor" -> "Tutor"
            else -> method
        }
        else -> when (method) {
            "level-up" -> "Nivel"
            "machine" -> "MT / MO"
            "egg" -> "Huevo"
            "tutor" -> "Tutor"
            else -> method
        }
    }

    fun localizeLevelDisplay(method: String, level: Int, langCode: String): String {
        if (method == "level-up") {
            if (level == 0) return "Evo"
            return if (langCode == "en") "Lv. $level" else "Nv. $level"
        }
        return localizeLearnMethod(method, langCode)
    }

    fun localizeGrowthRate(rate: String, langCode: String): String {
        val key = rate.trim().lowercase()
        return when (langCode) {
            "pt_BR" -> when (key) {
                "slow" -> "Lento"
                "medium" -> "Médio"
                "fast" -> "Rápido"
                "medium slow", "medium-slow" -> "Médio-Lento"
                "erratic", "slow then very fast" -> "Errático"
                "fluctuating", "fast then very slow" -> "Flutuante"
                else -> rate
            }
            "en" -> when (key) {
                "slow" -> "Slow"
                "medium" -> "Medium"
                "fast" -> "Fast"
                "medium slow", "medium-slow" -> "Medium Slow"
                "erratic", "slow then very fast" -> "Erratic"
                "fluctuating", "fast then very slow" -> "Fluctuating"
                else -> rate
            }
            else -> when (key) {
                "slow" -> "Lento"
                "medium" -> "Medio"
                "fast" -> "Rápido"
                "medium slow", "medium-slow" -> "Parabólico"
                "erratic", "slow then very fast" -> "Errático"
                "fluctuating", "fast then very slow" -> "Fluctuante"
                else -> rate
            }
        }
    }

    fun localizeEggGroups(eggGroupsEs: String, langCode: String): String {
        if (eggGroupsEs.isBlank() || langCode == "es") return eggGroupsEs
        val map = when (langCode) {
            "pt_BR" -> mapOf(
                "Monstruo" to "Monstro", "Agua 1" to "Água 1", "Agua 2" to "Água 2", "Agua 3" to "Água 3",
                "Bicho" to "Inseto", "Volador" to "Voador", "Campo" to "Campo", "Hada" to "Fada",
                "Planta" to "Planta", "Humanoide" to "Humanoide", "Mineral" to "Mineral", "Amorfo" to "Amorfo",
                "Ditto" to "Ditto", "Dragón" to "Dragão", "Desconocido" to "Desconhecido", "Sin huevos" to "Sem Ovos",
            )
            "en" -> mapOf(
                "Monstruo" to "Monster", "Agua 1" to "Water 1", "Agua 2" to "Water 2", "Agua 3" to "Water 3",
                "Bicho" to "Bug", "Volador" to "Flying", "Campo" to "Field", "Hada" to "Fairy",
                "Planta" to "Grass", "Humanoide" to "Human-Like", "Mineral" to "Mineral", "Amorfo" to "Amorphous",
                "Ditto" to "Ditto", "Dragón" to "Dragon", "Desconocido" to "Undiscovered", "Sin huevos" to "No Eggs",
            )
            else -> emptyMap()
        }
        return eggGroupsEs.split(",").joinToString(", ") { part ->
            val p = part.trim()
            map[p] ?: p
        }
    }

    fun localizeNatureSummary(increased: String?, decreased: String?, langCode: String): String {
        if (increased == null) return if (langCode == "en") "Neutral" else "Neutra"
        fun lbl(s: String?): String = when (langCode) {
            "en" -> when (s) {
                "atk" -> "Atk"; "def" -> "Def"; "spa" -> "Sp. Atk"; "spd" -> "Sp. Def"; "spe" -> "Spe"; else -> ""
            }
            else -> when (s) {
                "atk" -> "Atq"; "def" -> "Def"; "spa" -> "Atq. Esp"; "spd" -> "Def. Esp"; "spe" -> "Vel"; else -> ""
            }
        }
        return "+${lbl(increased)} / −${lbl(decreased)}"
    }

    fun localizeFormName(formNameEs: String, langCode: String): String {
        if (langCode == "es" || formNameEs.isBlank()) return formNameEs
        if (langCode == "en") {
            return when (formNameEs) {
                "Base" -> "Base"
                "Forma de Alola" -> "Alolan Form"
                "Forma de Galar" -> "Galarian Form"
                "Forma de Hisui" -> "Hisuian Form"
                "Forma de Paldea" -> "Paldean Form"
                "Forma Gigamax" -> "Gigantamax"
                "Dinamax Infinito" -> "Eternamax"
                "Primigenio" -> "Primal"
                else -> formNameEs
                    .replace("Forma de Alola", "Alolan")
                    .replace("Forma de Galar", "Galarian")
                    .replace("Forma de Hisui", "Hisuian")
                    .replace("Forma de Paldea", "Paldean")
                    .replace("Forma Gigamax", "Gigantamax")
                    .replace("Forma ", "")
            }
        }
        if (langCode == "pt_BR") {
            return when (formNameEs) {
                "Forma Gigamax" -> "Gigantamax"
                "Dinamax Infinito" -> "Eternamax"
                "Primigenio" -> "Primitivo"
                else -> formNameEs.replace("Forma Gigamax", "Gigantamax").replace("Primigenio", "Primitivo")
            }
        }
        return formNameEs
    }

    fun localizeGenerationMeta(genId: Int, isGlobal: Boolean, langCode: String): Triple<String, String, String> {
        if (isGlobal) {
            return when (langCode) {
                "pt_BR" -> Triple("Todos os Pokémon (Enciclopédia Global)", "Enciclopédia Global", "Enciclopédia Global (Ger I–IX)")
                "en" -> Triple("All Pokémon (Global Encyclopedia)", "Global Encyclopedia", "Global Encyclopedia (Gen I–IX)")
                else -> Triple("Todos los Pokémon (Enciclopedia Global)", "Enciclopedia Global", "Enciclopedia Global (Gen I–IX)")
            }
        }
        return when (langCode) {
            "pt_BR" -> when (genId) {
                1 -> Triple("Geração I — Kanto", "Ger I", "Kanto (Ger I)")
                2 -> Triple("Geração II — Johto", "Ger II", "Johto (Ger II)")
                3 -> Triple("Geração III — Hoenn", "Ger III", "Hoenn (Ger III)")
                4 -> Triple("Geração IV — Sinnoh", "Ger IV", "Sinnoh (Ger IV)")
                5 -> Triple("Geração V — Unova", "Ger V", "Unova (Ger V)")
                6 -> Triple("Geração VI — Kalos", "Ger VI", "Kalos (Ger VI)")
                7 -> Triple("Geração VII — Alola", "Ger VII", "Alola (Ger VII)")
                8 -> Triple("Geração VIII — Galar", "Ger VIII", "Galar (Ger VIII)")
                else -> Triple("Geração IX — Paldea", "Ger IX", "Paldea (Ger IX)")
            }
            "en" -> when (genId) {
                1 -> Triple("Generation I — Kanto", "Gen I", "Kanto (Gen I)")
                2 -> Triple("Generation II — Johto", "Gen II", "Johto (Gen II)")
                3 -> Triple("Generation III — Hoenn", "Gen III", "Hoenn (Gen III)")
                4 -> Triple("Generation IV — Sinnoh", "Gen IV", "Sinnoh (Gen IV)")
                5 -> Triple("Generation V — Unova", "Gen V", "Unova (Gen V)")
                6 -> Triple("Generation VI — Kalos", "Gen VI", "Kalos (Gen VI)")
                7 -> Triple("Generation VII — Alola", "Gen VII", "Alola (Gen VII)")
                8 -> Triple("Generation VIII — Galar", "Gen VIII", "Galar (Gen VIII)")
                else -> Triple("Generation IX — Paldea", "Gen IX", "Paldea (Gen IX)")
            }
            else -> when (genId) {
                1 -> Triple("Generación I — Kanto", "Gen I", "Kanto (Gen I)")
                2 -> Triple("Generación II — Johto", "Gen II", "Johto (Gen II)")
                3 -> Triple("Generación III — Hoenn", "Gen III", "Hoenn (Gen III)")
                4 -> Triple("Generación IV — Sinnoh", "Gen IV", "Sinnoh (Gen IV)")
                5 -> Triple("Generación V — Teselia", "Gen V", "Teselia (Gen V)")
                6 -> Triple("Generación VI — Kalos", "Gen VI", "Kalos (Gen VI)")
                7 -> Triple("Generación VII — Alola", "Gen VII", "Alola (Gen VII)")
                8 -> Triple("Generación VIII — Galar", "Gen VIII", "Galar (Gen VIII)")
                else -> Triple("Generación IX — Paldea", "Gen IX", "Paldea (Gen IX)")
            }
        }
    }

    private val ES_STRINGS = KuroUiStrings(
        langCode = "es",
        navPokedex = "Pokédex",
        navTeams = "Equipos",
        navCompare = "Comparar",
        navTracker = "Progreso",
        navMore = "Más",
        langTitle = "Idioma / Language",
        langAuto = "Automático (Dispositivo)",
        langEs = "Español",
        langPtBr = "Português (Brasil)",
        langEn = "English",
        langShortBadge = "ES",
        splashLoading = "Preparando enciclopedia KuroDex...",
        initErrorTitle = "Error al inicializar KuroDex",
        searchPokedexHint = "Buscar Pokémon, #número, tipo o habilidad...",
        globalShort = "Global",
        formBase = "Base",
        formAll = "Todas",
        formRegional = "Regionales",
        formMega = "Megas",
        formGmax = "Gigamax",
        formSpecial = "Especiales",
        noPokemonFound = "No se encontraron Pokémon",
        clearFilters = "Limpiar filtros",
        catalogFiltersTitle = "Filtros del Catálogo",
        reset = "Restablecer",
        rarityLabel = "Rareza",
        rarityAll = "Todas",
        rarityCommon = "Comunes",
        rarityLegendary = "Legendarios",
        rarityMythical = "Singulares",
        rarityParadox = "Paradoja",
        formsSectionTitle = "Formas y Variantes",
        formsBaseOnly = "Solo base",
        formsAllCount = "Todas (1,296)",
        formsMegaPrimal = "Megas / Primigenias",
        captureStatusTitle = "Estado de Captura",
        allLabel = "Todos",
        caughtLabel = "Capturados",
        missingLabel = "Faltantes",
        shinyLabel = "Shiny",
        type1Label = "Tipo 1",
        type2Label = "Tipo 2",
        anyLabel = "Cualquiera",
        historicalContextTitle = "Contexto Histórico / Generación",
        normalLabel = "Normal",
        singleFormSuffix = "Forma única · Última versión",
        heightLabel = "Altura",
        weightLabel = "Peso",
        catchRateLabel = "Captura",
        genderLabel = "Género",
        historicalDataPrefix = "Datos históricos",
        markCaught = "Marcar capturado",
        markShiny = "Marcar Shiny",
        baseStatsTitle = "Estadísticas Base",
        abilitiesDefenseTitle = "Habilidades y Debilidades",
        tapAbilityHint = "Toca una tarjeta de habilidad para recalcular debilidades:",
        abilityPrimary = "Principal",
        abilityHidden = "Oculta",
        activeTag = "Activa",
        weaknessesLabel = "Debilidades",
        immunitiesLabel = "Inmunidades",
        resistancesLabel = "Resistencias",
        evolutionChainTitle = "Línea Evolutiva",
        encountersTitle = "Ubicaciones de Captura",
        movesTitle = "Movimientos",
        methodLevel = "Nivel",
        methodMachine = "MT / MO",
        methodTutor = "Tutor",
        methodEgg = "Huevo",
        noMovesRecorded = "Sin movimientos registrados para este filtro.",
        compareTitle = "Comparador Lado a Lado",
        compareSubtitle = "Toca cualquier tarjeta para elegir en la lista estilo DS (incluye Regionales, Megas y Gigamax).",
        statsComparisonTitle = "Comparación de Estadísticas",
        abilitiesSectionTitle = "Habilidades (Principal y Oculta)",
        weaknessesImmunitiesTitle = "Debilidades e Inmunidades",
        tapToChange = "Tocar para cambiar",
        tapToPick = "Tocar para elegir",
        teamBuilderTitle = "Constructor Estratégico",
        trackerTitle = "Progreso de Captura",
        moreEncyclopedia = "Enciclopedia",
        moreBackup = "Respaldo",
        backupDesc = "Sección reservada para futuras opciones de respaldo y sincronización entre PC y Android.",
        onlyCaughtChip = "Solo capturados",
        includeFormsChip = "Formas (Reg/Mega/G-Max)",
        dexTabMoves = "Movimientos",
        dexTabItems = "Objetos",
        dexTabAbilities = "Habilidades",
        dexTabNatures = "Naturalezas",
        dexSearchMoves = "Buscar movimiento por nombre o efecto...",
        dexSearchItems = "Buscar objeto por nombre o efecto...",
        dexSearchAbilities = "Buscar habilidad por nombre o efecto...",
        dexSearchNatures = "Buscar naturaleza o estadística...",
        dexAllTypes = "Todos",
        dexAbilitiesGen12Notice = "Las habilidades debutaron en la Gen III. Mostrando catálogo de referencia.",
        dexPriorityLabel = "Prio",
        dexEffectChanceSuffix = "% ef.",
        dexFlingLabel = "Lanz.",
        dexDebutPrefix = "Gen",
        dexNatureAll = "Todas",
        dexNatureNeutral = "Neutras",
        dexNatureNeutralBadge = "Neutra",
        dexNatureDownAny = "−Stat: Todas",
        dexNoResults = "Sin resultados para los filtros actuales.",
        catAll = "Todas",
        catPhysical = "Físico",
        catSpecial = "Especial",
        catStatus = "Estado",
        powShort = "Pot",
        accShort = "Prec",
        statHp = "PS",
        statAtk = "Ataque",
        statDef = "Defensa",
        statSpa = "At. Esp",
        statSpd = "Def. Esp",
        statSpe = "Veloc.",
        btnSave = "Guardar",
        btnLoad = "Cargar",
        btnSuggest = "Sugerir",
        btnCancel = "Cancelar",
        btnCreate = "Crear",
        btnClose = "Cerrar",
        btnCopy = "Copiar",
        btnImport = "Importar",
        btnChangePokemon = "Cambiar Pokémon",
        genSearchHint = "Buscar generación o región (ej. Teselia, Gen V)...",
        genGlobalSub = "1,296 formas · Regionales, Megas y Gigamax",
        genUpToPrefix = "Hasta",
        pickerSearchHint = "Buscar por nombre, #número, forma o tipo...",
        evoBranchedFmt = "Evoluciona en (%d formas)",
        genForPokemonPrefix = "Generación para",
        teamNameLabel = "Nombre del equipo",
        teamSlotPrefix = "Ranura",
        teamDiagTitle = "Diagnóstico Estratégico",
        teamOffenseBalanceFmt = "Balance Ofensivo: %d Físico · %d Especial · %d Mixto",
        teamOffenseCovTitle = "Cobertura Ofensiva",
        teamFullCov = "¡Cobertura supereficaz perfecta contra todos los tipos activos!",
        teamUncoveredLabel = "Tipos sin cobertura supereficaz:",
        teamCoveredLabel = "Tipos cubiertos:",
        teamSpeedTiersTitle = "Escala de Velocidad (Speed Tiers)",
        teamSpeedShort = "Vel",
        teamSmartSuggestions = "Sugerencias Inteligentes",
        teamSavedTeamsTitle = "Equipos Guardados",
        teamNewEmpty = "Nuevo vacío",
        teamNoSaved = "Todavía no has guardado ningún equipo en este contexto.",
        teamMembersSuffix = "integrantes",
        teamShowdownTitle = "Importar / Exportar Showdown",
        teamShowdownHint = "Copia este texto o pega un equipo de Pokémon Showdown:",
        teamAbilityLabel = "Habilidad",
        teamNatureLabel = "Naturaleza",
        teamItemLabel = "Objeto equipado (ej. Restos, Vidasfera)",
        teamSearchMoveHint = "Buscar ataque para agregar...",
        teamApplySlot = "Aplicar cambios a la ranura",
        trackerSearchHint = "Buscar en esta partida (#número, nombre, apodo)...",
        trackerUncaughtSub = "Sin capturar",
        trackerCaughtSubFmt = "Nv.%d · %d movs",
        trackerProfilesTitle = "Mis Partidas / HackROMs",
        trackerNewBtn = "+ Nueva",
        trackerNewDialogTitle = "Nueva Partida / HackROM",
        trackerNewNameLabel = "Nombre (ej. Radical Red Nuzlocke)",
        trackerNewNotesLabel = "Notas opcionales",
        trackerRenameTitle = "Renombrar partida",
        trackerRenameLabel = "Nombre de la partida",
        trackerToTeam = "Al equipo",
        trackerCaughtSwitch = "Capturado",
        trackerLevelPrefix = "Nivel",
        trackerNickLabel = "Apodo personal",
        trackerItemLabel = "Objeto equipado",
        trackerNotesLabel = "Notas (ruta, EVs, IVs, estrategia)",
        trackerSaveSheetBtn = "Guardar ficha capturada",
    )

    private val PT_BR_STRINGS = KuroUiStrings(
        langCode = "pt_BR",
        navPokedex = "Pokédex",
        navTeams = "Equipes",
        navCompare = "Comparar",
        navTracker = "Progresso",
        navMore = "Mais",
        langTitle = "Idioma / Language",
        langAuto = "Automático (Dispositivo)",
        langEs = "Español",
        langPtBr = "Português (Brasil)",
        langEn = "English",
        langShortBadge = "PT",
        splashLoading = "Preparando enciclopédia KuroDex...",
        initErrorTitle = "Erro ao iniciar o KuroDex",
        searchPokedexHint = "Buscar Pokémon, #número, tipo ou habilidade...",
        globalShort = "Global",
        formBase = "Base",
        formAll = "Todas",
        formRegional = "Regionais",
        formMega = "Megas",
        formGmax = "Gigantamax",
        formSpecial = "Especiais",
        noPokemonFound = "Nenhum Pokémon encontrado",
        clearFilters = "Limpar filtros",
        catalogFiltersTitle = "Filtros do Catálogo",
        reset = "Redefinir",
        rarityLabel = "Raridade",
        rarityAll = "Todas",
        rarityCommon = "Comuns",
        rarityLegendary = "Lendários",
        rarityMythical = "Míticos",
        rarityParadox = "Paradoxo",
        formsSectionTitle = "Formas e Variantes",
        formsBaseOnly = "Só base",
        formsAllCount = "Todas (1.296)",
        formsMegaPrimal = "Megas / Primitivas",
        captureStatusTitle = "Status de Captura",
        allLabel = "Todos",
        caughtLabel = "Capturados",
        missingLabel = "Faltando",
        shinyLabel = "Shiny",
        type1Label = "Tipo 1",
        type2Label = "Tipo 2",
        anyLabel = "Qualquer",
        historicalContextTitle = "Contexto Histórico / Geração",
        normalLabel = "Normal",
        singleFormSuffix = "Forma única · Última versão",
        heightLabel = "Altura",
        weightLabel = "Peso",
        catchRateLabel = "Captura",
        genderLabel = "Gênero",
        historicalDataPrefix = "Dados históricos",
        markCaught = "Marcar capturado",
        markShiny = "Marcar Shiny",
        baseStatsTitle = "Estatísticas Base",
        abilitiesDefenseTitle = "Habilidades e Fraquezas",
        tapAbilityHint = "Toque em uma habilidade para recalcular fraquezas:",
        abilityPrimary = "Principal",
        abilityHidden = "Oculta",
        activeTag = "Ativa",
        weaknessesLabel = "Fraquezas",
        immunitiesLabel = "Imunidades",
        resistancesLabel = "Resistências",
        evolutionChainTitle = "Linha Evolutiva",
        encountersTitle = "Locais de Captura",
        movesTitle = "Golpes",
        methodLevel = "Nível",
        methodMachine = "TM / HM",
        methodTutor = "Tutor",
        methodEgg = "Ovo",
        noMovesRecorded = "Sem golpes registrados para este filtro.",
        compareTitle = "Comparador Lado a Lado",
        compareSubtitle = "Toque em qualquer cartão para escolher na lista estilo DS (inclui Regionais, Megas e Gigantamax).",
        statsComparisonTitle = "Comparação de Estatísticas",
        abilitiesSectionTitle = "Habilidades (Principal e Oculta)",
        weaknessesImmunitiesTitle = "Fraquezas e Imunidades",
        tapToChange = "Toque para trocar",
        tapToPick = "Toque para escolher",
        teamBuilderTitle = "Construtor Estratégico",
        trackerTitle = "Progresso de Captura",
        moreEncyclopedia = "Enciclopédia",
        moreBackup = "Backup",
        backupDesc = "Seção reservada para futuras opções de backup e sincronização entre PC e Android.",
        onlyCaughtChip = "Só capturados",
        includeFormsChip = "Formas (Reg/Mega/G-Max)",
        dexTabMoves = "Golpes",
        dexTabItems = "Itens",
        dexTabAbilities = "Habilidades",
        dexTabNatures = "Naturezas",
        dexSearchMoves = "Buscar golpe por nome ou efeito...",
        dexSearchItems = "Buscar item por nome ou efeito...",
        dexSearchAbilities = "Buscar habilidade por nome ou efeito...",
        dexSearchNatures = "Buscar natureza ou atributo...",
        dexAllTypes = "Todos",
        dexAbilitiesGen12Notice = "Habilidades estrearam na Ger III. Exibindo catálogo de referência.",
        dexPriorityLabel = "Prio",
        dexEffectChanceSuffix = "% ef.",
        dexFlingLabel = "Arrem.",
        dexDebutPrefix = "Ger",
        dexNatureAll = "Todas",
        dexNatureNeutral = "Neutras",
        dexNatureNeutralBadge = "Neutra",
        dexNatureDownAny = "−Stat: Todas",
        dexNoResults = "Nenhum resultado para os filtros atuais.",
        catAll = "Todas",
        catPhysical = "Físico",
        catSpecial = "Especial",
        catStatus = "Status",
        powShort = "Pod",
        accShort = "Prec",
        statHp = "PS",
        statAtk = "Ataque",
        statDef = "Defesa",
        statSpa = "At. Esp",
        statSpd = "Def. Esp",
        statSpe = "Veloc.",
        btnSave = "Salvar",
        btnLoad = "Carregar",
        btnSuggest = "Sugerir",
        btnCancel = "Cancelar",
        btnCreate = "Criar",
        btnClose = "Fechar",
        btnCopy = "Copiar",
        btnImport = "Importar",
        btnChangePokemon = "Trocar Pokémon",
        genSearchHint = "Buscar geração ou região (ex. Unova, Ger V)...",
        genGlobalSub = "1.296 formas · Regionais, Megas e Gigantamax",
        genUpToPrefix = "Até",
        pickerSearchHint = "Buscar por nome, #número, forma ou tipo...",
        evoBranchedFmt = "Evolui para (%d formas)",
        genForPokemonPrefix = "Geração para",
        teamNameLabel = "Nome da equipe",
        teamSlotPrefix = "Espaço",
        teamDiagTitle = "Diagnóstico Estratégico",
        teamOffenseBalanceFmt = "Equilíbrio Ofensivo: %d Físico · %d Especial · %d Misto",
        teamOffenseCovTitle = "Cobertura Ofensiva",
        teamFullCov = "Cobertura supereficaz perfeita contra todos os tipos ativos!",
        teamUncoveredLabel = "Tipos sem cobertura supereficaz:",
        teamCoveredLabel = "Tipos cobertos:",
        teamSpeedTiersTitle = "Escala de Velocidade (Speed Tiers)",
        teamSpeedShort = "Vel",
        teamSmartSuggestions = "Sugestões Inteligentes",
        teamSavedTeamsTitle = "Equipes Salvas",
        teamNewEmpty = "Nova vazia",
        teamNoSaved = "Você ainda não salvou nenhuma equipe neste contexto.",
        teamMembersSuffix = "integrantes",
        teamShowdownTitle = "Importar / Exportar Showdown",
        teamShowdownHint = "Copie este texto ou cole uma equipe do Pokémon Showdown:",
        teamAbilityLabel = "Habilidade",
        teamNatureLabel = "Natureza",
        teamItemLabel = "Item equipado (ex. Sobras, Orbe da Vida)",
        teamSearchMoveHint = "Buscar golpe para adicionar...",
        teamApplySlot = "Aplicar alterações ao espaço",
        trackerSearchHint = "Buscar neste save (#número, nome, apelido)...",
        trackerUncaughtSub = "Não capturado",
        trackerCaughtSubFmt = "Nv.%d · %d golpes",
        trackerProfilesTitle = "Meus Saves / HackROMs",
        trackerNewBtn = "+ Novo",
        trackerNewDialogTitle = "Novo Save / HackROM",
        trackerNewNameLabel = "Nome (ex. Radical Red Nuzlocke)",
        trackerNewNotesLabel = "Notas opcionais",
        trackerRenameTitle = "Renomear save",
        trackerRenameLabel = "Nome do save",
        trackerToTeam = "À equipe",
        trackerCaughtSwitch = "Capturado",
        trackerLevelPrefix = "Nível",
        trackerNickLabel = "Apelido pessoal",
        trackerItemLabel = "Item equipado",
        trackerNotesLabel = "Notas (rota, EVs, IVs, estratégia)",
        trackerSaveSheetBtn = "Salvar ficha capturada",
    )

    private val EN_STRINGS = KuroUiStrings(
        langCode = "en",
        navPokedex = "Pokédex",
        navTeams = "Teams",
        navCompare = "Compare",
        navTracker = "Tracker",
        navMore = "More",
        langTitle = "Language / Idioma",
        langAuto = "Auto (Device)",
        langEs = "Español",
        langPtBr = "Português (Brasil)",
        langEn = "English",
        langShortBadge = "EN",
        splashLoading = "Preparing KuroDex encyclopedia...",
        initErrorTitle = "Failed to initialize KuroDex",
        searchPokedexHint = "Search Pokémon, #number, type, or ability...",
        globalShort = "Global",
        formBase = "Base",
        formAll = "All",
        formRegional = "Regional",
        formMega = "Megas",
        formGmax = "Gigantamax",
        formSpecial = "Special",
        noPokemonFound = "No Pokémon found",
        clearFilters = "Clear filters",
        catalogFiltersTitle = "Catalog Filters",
        reset = "Reset",
        rarityLabel = "Rarity",
        rarityAll = "All",
        rarityCommon = "Common",
        rarityLegendary = "Legendary",
        rarityMythical = "Mythical",
        rarityParadox = "Paradox",
        formsSectionTitle = "Forms & Variants",
        formsBaseOnly = "Base only",
        formsAllCount = "All (1,296)",
        formsMegaPrimal = "Mega / Primal",
        captureStatusTitle = "Capture Status",
        allLabel = "All",
        caughtLabel = "Caught",
        missingLabel = "Missing",
        shinyLabel = "Shiny",
        type1Label = "Type 1",
        type2Label = "Type 2",
        anyLabel = "Any",
        historicalContextTitle = "Historical Context / Generation",
        normalLabel = "Normal",
        singleFormSuffix = "Single form · Latest version",
        heightLabel = "Height",
        weightLabel = "Weight",
        catchRateLabel = "Catch",
        genderLabel = "Gender",
        historicalDataPrefix = "Historical data",
        markCaught = "Mark caught",
        markShiny = "Mark Shiny",
        baseStatsTitle = "Base Stats",
        abilitiesDefenseTitle = "Abilities & Weaknesses",
        tapAbilityHint = "Tap an ability card to recalculate weaknesses:",
        abilityPrimary = "Primary",
        abilityHidden = "Hidden",
        activeTag = "Active",
        weaknessesLabel = "Weaknesses",
        immunitiesLabel = "Immunities",
        resistancesLabel = "Resistances",
        evolutionChainTitle = "Evolution Line",
        encountersTitle = "Capture Locations",
        movesTitle = "Moves",
        methodLevel = "Level",
        methodMachine = "TM / HM",
        methodTutor = "Tutor",
        methodEgg = "Egg",
        noMovesRecorded = "No moves recorded for this filter.",
        compareTitle = "Side-by-Side Comparator",
        compareSubtitle = "Tap either card to pick from the DS-style list (includes Regional, Mega & Gigantamax forms).",
        statsComparisonTitle = "Base Stats Comparison",
        abilitiesSectionTitle = "Abilities (Primary & Hidden)",
        weaknessesImmunitiesTitle = "Weaknesses & Immunities",
        tapToChange = "Tap to change",
        tapToPick = "Tap to select",
        teamBuilderTitle = "Strategic Team Builder",
        trackerTitle = "Capture Progress",
        moreEncyclopedia = "Encyclopedia",
        moreBackup = "Backup",
        backupDesc = "Reserved for future backup and sync features between PC and Android.",
        onlyCaughtChip = "Caught only",
        includeFormsChip = "Forms (Reg/Mega/G-Max)",
        dexTabMoves = "Moves",
        dexTabItems = "Items",
        dexTabAbilities = "Abilities",
        dexTabNatures = "Natures",
        dexSearchMoves = "Search move by name or effect...",
        dexSearchItems = "Search item by name or effect...",
        dexSearchAbilities = "Search ability by name or effect...",
        dexSearchNatures = "Search nature or stat...",
        dexAllTypes = "All",
        dexAbilitiesGen12Notice = "Abilities debuted in Gen III. Showing reference catalog.",
        dexPriorityLabel = "Prio",
        dexEffectChanceSuffix = "% eff.",
        dexFlingLabel = "Fling",
        dexDebutPrefix = "Gen",
        dexNatureAll = "All",
        dexNatureNeutral = "Neutral",
        dexNatureNeutralBadge = "Neutral",
        dexNatureDownAny = "−Stat: All",
        dexNoResults = "No results for current filters.",
        catAll = "All",
        catPhysical = "Physical",
        catSpecial = "Special",
        catStatus = "Status",
        powShort = "Pow",
        accShort = "Acc",
        statHp = "HP",
        statAtk = "Attack",
        statDef = "Defense",
        statSpa = "Sp. Atk",
        statSpd = "Sp. Def",
        statSpe = "Speed",
        btnSave = "Save",
        btnLoad = "Load",
        btnSuggest = "Suggest",
        btnCancel = "Cancel",
        btnCreate = "Create",
        btnClose = "Close",
        btnCopy = "Copy",
        btnImport = "Import",
        btnChangePokemon = "Change Pokémon",
        genSearchHint = "Search generation or region (e.g. Unova, Gen V)...",
        genGlobalSub = "1,296 forms · Regional, Mega & Gigantamax",
        genUpToPrefix = "Up to",
        pickerSearchHint = "Search by name, #number, form, or type...",
        evoBranchedFmt = "Evolves into (%d forms)",
        genForPokemonPrefix = "Generation for",
        teamNameLabel = "Team name",
        teamSlotPrefix = "Slot",
        teamDiagTitle = "Strategic Diagnostics",
        teamOffenseBalanceFmt = "Offensive Balance: %d Physical · %d Special · %d Mixed",
        teamOffenseCovTitle = "Offensive Coverage",
        teamFullCov = "Perfect super-effective coverage across all active types!",
        teamUncoveredLabel = "Types without super-effective coverage:",
        teamCoveredLabel = "Covered types:",
        teamSpeedTiersTitle = "Speed Tiers",
        teamSpeedShort = "Spe",
        teamSmartSuggestions = "Smart Suggestions",
        teamSavedTeamsTitle = "Saved Teams",
        teamNewEmpty = "New empty",
        teamNoSaved = "No teams saved in this context yet.",
        teamMembersSuffix = "members",
        teamShowdownTitle = "Import / Export Showdown",
        teamShowdownHint = "Copy this text or paste a Pokémon Showdown team:",
        teamAbilityLabel = "Ability",
        teamNatureLabel = "Nature",
        teamItemLabel = "Held item (e.g. Leftovers, Life Orb)",
        teamSearchMoveHint = "Search move to add...",
        teamApplySlot = "Apply changes to slot",
        trackerSearchHint = "Search in this playthrough (#number, name, nickname)...",
        trackerUncaughtSub = "Not caught",
        trackerCaughtSubFmt = "Lv.%d · %d moves",
        trackerProfilesTitle = "My Playthroughs / ROM Hacks",
        trackerNewBtn = "+ New",
        trackerNewDialogTitle = "New Playthrough / ROM Hack",
        trackerNewNameLabel = "Name (e.g. Radical Red Nuzlocke)",
        trackerNewNotesLabel = "Optional notes",
        trackerRenameTitle = "Rename playthrough",
        trackerRenameLabel = "Playthrough name",
        trackerToTeam = "To team",
        trackerCaughtSwitch = "Caught",
        trackerLevelPrefix = "Level",
        trackerNickLabel = "Personal nickname",
        trackerItemLabel = "Held item",
        trackerNotesLabel = "Notes (route, EVs, IVs, strategy)",
        trackerSaveSheetBtn = "Save caught build",
    )
}
