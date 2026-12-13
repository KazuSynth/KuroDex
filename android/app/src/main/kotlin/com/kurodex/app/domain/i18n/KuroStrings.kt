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
    // Move Dex / Ability Dex / Natures
    val dexTabMoves: String,
    val dexTabAbilities: String,
    val dexTabNatures: String,
    val dexSearchMoves: String,
    val dexSearchAbilities: String,
    val catAll: String,
    val catPhysical: String,
    val catSpecial: String,
    val catStatus: String,
    val powShort: String,
    val accShort: String,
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
        dexTabAbilities = "Habilidades",
        dexTabNatures = "Naturalezas",
        dexSearchMoves = "Buscar movimiento o efecto...",
        dexSearchAbilities = "Buscar habilidad o descripción...",
        catAll = "Todas",
        catPhysical = "Físico",
        catSpecial = "Especial",
        catStatus = "Estado",
        powShort = "Pot",
        accShort = "Prec",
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
        dexTabAbilities = "Habilidades",
        dexTabNatures = "Naturezas",
        dexSearchMoves = "Buscar golpe ou efeito...",
        dexSearchAbilities = "Buscar habilidade ou descrição...",
        catAll = "Todas",
        catPhysical = "Físico",
        catSpecial = "Especial",
        catStatus = "Status",
        powShort = "Pod",
        accShort = "Prec",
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
        dexTabAbilities = "Abilities",
        dexTabNatures = "Natures",
        dexSearchMoves = "Search move or effect...",
        dexSearchAbilities = "Search ability or description...",
        catAll = "All",
        catPhysical = "Physical",
        catSpecial = "Special",
        catStatus = "Status",
        powShort = "Pow",
        accShort = "Acc",
    )
}
