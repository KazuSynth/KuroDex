package com.kurodex.app.ui

import android.app.Application
import android.content.Context
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.kurodex.app.data.ALL_GAMES_ID
import com.kurodex.app.data.DatabaseAssetHelper
import com.kurodex.app.data.GLOBAL_CATALOG_GAME
import com.kurodex.app.data.PokedexRepository
import com.kurodex.app.data.SpriteLoader
import com.kurodex.app.data.normalizeSearch
import com.kurodex.app.domain.engine.ShowdownCodec
import com.kurodex.app.domain.engine.TeamAnalyzer
import com.kurodex.app.domain.engine.TeamRecommender
import com.kurodex.app.domain.i18n.KuroI18n
import com.kurodex.app.domain.i18n.KuroUiStrings
import com.kurodex.app.domain.model.AbilityInfo
import com.kurodex.app.domain.model.DefensiveProfile
import com.kurodex.app.domain.model.EncounterEntry
import com.kurodex.app.domain.model.EvolutionStage
import com.kurodex.app.domain.model.GameContext
import com.kurodex.app.domain.model.ItemInfo
import com.kurodex.app.domain.model.LearnsetEntry
import com.kurodex.app.domain.model.MoveInfo
import com.kurodex.app.domain.model.NatureInfo
import com.kurodex.app.domain.model.PokemonForm
import com.kurodex.app.domain.model.Recommendation
import com.kurodex.app.domain.model.SavedTeam
import com.kurodex.app.domain.model.SavedTeamSlot
import com.kurodex.app.domain.model.TeamAnalysisReport
import com.kurodex.app.domain.model.TeamMember
import com.kurodex.app.domain.model.TrackerProfile
import com.kurodex.app.domain.model.TrackerSummary
import com.kurodex.app.domain.model.TypeInfo
import java.util.Locale
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

enum class KuroTab {
    POKEDEX,
    TEAM,
    COMPARE,
    TRACKER,
    MORE,
}

data class PokemonDetailState(
    val pokemon: PokemonForm,
    val effectiveGame: GameContext,
    val availableGenerations: List<GameContext>,
    val forms: List<PokemonForm>,
    val evolutionChain: List<EvolutionStage>,
    val selectedAbility: AbilityInfo?,
    val defensiveProfile: DefensiveProfile,
    val learnset: List<LearnsetEntry>,
    val encounters: List<EncounterEntry>,
    val shiny: Boolean = false,
)

data class KuroDexUiState(
    val isInitializing: Boolean = true,
    val initError: String? = null,
    val activeTab: KuroTab = KuroTab.POKEDEX,
    val languagePref: String = "auto",
    val activeLanguage: String = "es",
    val strings: KuroUiStrings = KuroI18n.strings("es"),
    val generations: List<GameContext> = emptyList(),
    val activeGame: GameContext = GLOBAL_CATALOG_GAME,
    val activeTypes: List<TypeInfo> = emptyList(),
    val natures: List<NatureInfo> = emptyList(),

    // Pokédex Catalog
    val searchQuery: String = "",
    val filterType1Id: Int? = null,
    val filterType2Id: Int? = null,
    val filterRarity: String = "all",
    val filterCaught: String = "all",
    val filterForm: String = "default",
    val catalog: List<PokemonForm> = emptyList(),
    val allActiveCatalog: List<PokemonForm> = emptyList(),
    val allFormsCatalog: List<PokemonForm> = emptyList(),
    val detail: PokemonDetailState? = null,

    // Team Builder
    val teamName: String = "Mi Equipo KuroDex",
    val editingTeamId: Int? = null,
    val teamMembers: List<TeamMember> = emptyList(),
    val teamReport: TeamAnalysisReport? = null,
    val savedTeams: List<SavedTeam> = emptyList(),
    val recommendations: List<Recommendation> = emptyList(),
    val isRecommending: Boolean = false,

    // Compare
    val compareLeft: PokemonForm? = null,
    val compareRight: PokemonForm? = null,
    val compareLeftAbility: AbilityInfo? = null,
    val compareRightAbility: AbilityInfo? = null,
    val compareLeftProfile: DefensiveProfile? = null,
    val compareRightProfile: DefensiveProfile? = null,

    // Encyclopedia (0 = Movimientos, 1 = Objetos, 2 = Habilidades, 3 = Naturalezas)
    val dexTabIndex: Int = 0,
    val dexSearch: String = "",
    val dexMoveTypeId: Int? = null,
    val dexMoveCategory: String = "all",
    val dexItemCategory: String = "all",
    val dexNatureIncreasedStat: String? = null,
    val dexNatureDecreasedStat: String? = null,
    val dexNatureNeutralOnly: Boolean = false,
    val moves: List<MoveInfo> = emptyList(),
    val items: List<ItemInfo> = emptyList(),
    val abilities: List<AbilityInfo> = emptyList(),
    val filteredNatures: List<NatureInfo> = emptyList(),

    // Tracker
    val profiles: List<TrackerProfile> = emptyList(),
    val activeProfile: TrackerProfile? = null,
    val trackerSearch: String = "",
    val trackerFilter: String = "all",
    val trackerList: List<PokemonForm> = emptyList(),
    val trackerSummary: TrackerSummary = TrackerSummary(0, 0, 0, 0),
    val editingTrackerPokemon: PokemonForm? = null,
    val editingTrackerLearnset: List<MoveInfo> = emptyList(),

    // Feedback
    val snackbarMessage: String? = null,
)

class KuroDexViewModel(application: Application) : AndroidViewModel(application) {
    val spriteLoader = SpriteLoader(application)
    private lateinit var repo: PokedexRepository
    private val prefs = application.getSharedPreferences("kurodex_prefs", Context.MODE_PRIVATE)

    private val initialPref = prefs.getString("ui_language", "auto") ?: "auto"
    private val initialLang = KuroI18n.resolveLanguage(initialPref, Locale.getDefault().toLanguageTag())

    private val _uiState = MutableStateFlow(
        KuroDexUiState(
            languagePref = initialPref,
            activeLanguage = initialLang,
            strings = KuroI18n.strings(initialLang),
        )
    )
    val uiState: StateFlow<KuroDexUiState> = _uiState.asStateFlow()

    private var catalogJob: Job? = null
    private var detailJob: Job? = null
    private var trackerJob: Job? = null
    private var dexJob: Job? = null
    private var secondaryWarmupJob: Job? = null

    // In-RAM catalog index for zero-SQL search & type/rarity/caught filtering on low-end devices
    private data class CatalogCacheKey(val gameId: Int, val profileId: Int?, val formFilter: String, val lang: String)
    private var catalogCacheKey: CatalogCacheKey? = null
    private var catalogCacheIndexed: List<Pair<PokemonForm, String>> = emptyList()

    private var formsLoadedGameKey: String? = null
    private var trackerLoadedProfileKey: String? = null
    private var dexLoadedGenKey: String? = null

    // In-RAM encyclopedia cache per (generationId, lang) for instant low-end filtering
    private data class DexCacheKey(val generationId: Int, val lang: String)
    private var dexCacheKey: DexCacheKey? = null
    private var dexMovesIndexed: List<Pair<MoveInfo, String>> = emptyList()
    private var dexItemsIndexed: List<Pair<ItemInfo, String>> = emptyList()
    private var dexAbilitiesIndexed: List<Pair<AbilityInfo, String>> = emptyList()
    private var dexNaturesIndexed: List<Pair<NatureInfo, String>> = emptyList()

    private fun invalidateDexCache() {
        dexLoadedGenKey = null
        dexCacheKey = null
        dexMovesIndexed = emptyList()
        dexItemsIndexed = emptyList()
        dexAbilitiesIndexed = emptyList()
        dexNaturesIndexed = emptyList()
    }

    init {
        initializeDatabase()
    }

    private fun invalidateCatalogCache() {
        catalogCacheKey = null
        catalogCacheIndexed = emptyList()
    }

    private fun buildSearchHaystack(mon: PokemonForm): String = normalizeSearch(
        listOfNotNull(
            mon.speciesId.toString(),
            mon.dexNumberStr,
            mon.name,
            mon.nameEn,
            mon.formName,
            mon.type1.name,
            mon.type1.nameEn,
            mon.type2?.name,
            mon.type2?.nameEn,
            mon.ability1?.name,
            mon.ability2?.name,
            mon.hiddenAbility?.name,
            mon.nickname,
        ).joinToString(" ")
    )

    private fun initializeDatabase() {
        viewModelScope.launch {
            runCatching {
                val activeLang = _uiState.value.activeLanguage
                val langPref = _uiState.value.languagePref
                val uiStrings = KuroI18n.strings(activeLang)
                withContext(Dispatchers.IO) {
                    val db = DatabaseAssetHelper.openDatabase(getApplication())
                    repo = PokedexRepository(db, initialLangCode = activeLang)
                    val generations = repo.listGenerations(includeGlobal = true)
                    val globalGame = repo.getGame(ALL_GAMES_ID)
                    val types = repo.listTypes(globalGame.generationId)
                    val profiles = repo.listTrackerProfiles()
                    val activeProfile = profiles.first()
                    val catalog = repo.listPokemon(
                        gameId = globalGame.id,
                        regionalOnly = false,
                        formFilter = "default",
                        profileId = activeProfile.profileId,
                    )
                    val summary = repo.getTrackerSummary(
                        gameId = activeProfile.baseGameId,
                        regionalOnly = false,
                        profileId = activeProfile.profileId,
                    )
                    val left = catalog.firstOrNull { it.speciesId == 6 } ?: catalog.firstOrNull()
                    val right = catalog.firstOrNull { it.speciesId == 9 } ?: catalog.getOrNull(1)
                    val engine = repo.getTypeEngine(globalGame.id)

                    catalogCacheKey = CatalogCacheKey(globalGame.id, activeProfile.profileId, "default", activeLang)
                    catalogCacheIndexed = catalog.map { it to buildSearchHaystack(it) }

                    // Fast cold startup: show Pokédex immediately without blocking on secondary tabs!
                    _uiState.value = KuroDexUiState(
                        isInitializing = false,
                        languagePref = langPref,
                        activeLanguage = activeLang,
                        strings = uiStrings,
                        generations = generations,
                        activeGame = globalGame,
                        activeTypes = types,
                        catalog = catalog,
                        allActiveCatalog = catalog,
                        compareLeft = left,
                        compareRight = right,
                        compareLeftAbility = left?.ability1,
                        compareRightAbility = right?.ability1,
                        compareLeftProfile = left?.let { engine.defensiveProfile(it, it.ability1) },
                        compareRightProfile = right?.let { engine.defensiveProfile(it, it.ability1) },
                        profiles = profiles,
                        activeProfile = activeProfile,
                        trackerSummary = summary,
                    )
                }
                // Warm up natures & saved teams gently after first frame paints
                scheduleBackgroundWarmup()
            }.onFailure { err ->
                _uiState.update {
                    it.copy(
                        isInitializing = false,
                        initError = err.message ?: "Error al abrir la base de datos offline.",
                    )
                }
            }
        }
    }

    private fun scheduleBackgroundWarmup() {
        secondaryWarmupJob?.cancel()
        secondaryWarmupJob = viewModelScope.launch {
            delay(350)
            if (!::repo.isInitialized) return@launch
            val s = _uiState.value
            withContext(Dispatchers.IO) {
                val natures = repo.listNatures()
                val savedTeams = repo.listTeams(s.activeGame.id)
                _uiState.update { it.copy(natures = natures, savedTeams = savedTeams) }
            }
        }
    }

    fun selectTab(tab: KuroTab) {
        _uiState.update { it.copy(activeTab = tab) }
        if (!::repo.isInitialized) return
        when (tab) {
            KuroTab.TEAM, KuroTab.COMPARE -> ensureFormsAndTeamsLoaded()
            KuroTab.TRACKER -> ensureTrackerLoaded()
            KuroTab.MORE -> ensureEncyclopediaLoaded()
            KuroTab.POKEDEX -> Unit
        }
    }

    private fun ensureFormsAndTeamsLoaded() {
        val s = _uiState.value
        val key = "${s.activeGame.id}:${s.activeProfile?.profileId}:${s.activeLanguage}"
        if (formsLoadedGameKey == key && s.allFormsCatalog.isNotEmpty() && s.natures.isNotEmpty()) return
        viewModelScope.launch {
            withContext(Dispatchers.IO) {
                val allForms = repo.listPokemon(
                    gameId = s.activeGame.id,
                    regionalOnly = false,
                    formFilter = "all",
                    profileId = s.activeProfile?.profileId,
                )
                val natures = if (s.natures.isEmpty()) repo.listNatures() else s.natures
                val savedTeams = repo.listTeams(s.activeGame.id)
                formsLoadedGameKey = key
                _uiState.update {
                    it.copy(
                        allFormsCatalog = allForms,
                        natures = natures,
                        savedTeams = savedTeams,
                    )
                }
            }
        }
    }

    private fun ensureTrackerLoaded() {
        val s = _uiState.value
        val profile = s.activeProfile ?: return
        val key = "${profile.profileId}:${s.activeLanguage}"
        if (trackerLoadedProfileKey == key && s.trackerList.isNotEmpty()) return
        trackerLoadedProfileKey = key
        refreshTracker(debounced = false)
        if (s.natures.isEmpty()) {
            viewModelScope.launch {
                val nats = withContext(Dispatchers.IO) { repo.listNatures() }
                _uiState.update { it.copy(natures = nats) }
            }
        }
    }

    private fun ensureEncyclopediaLoaded() {
        val s = _uiState.value
        val key = "${s.activeGame.generationId}:${s.activeLanguage}"
        if (dexLoadedGenKey == key && dexCacheKey == DexCacheKey(s.activeGame.generationId, s.activeLanguage)) return
        dexLoadedGenKey = key
        refreshEncyclopedia(debounced = false)
    }

    fun setLanguage(pref: String) {
        val normalized = if (pref in KuroI18n.SUPPORTED_PREFS) pref else "auto"
        prefs.edit().putString("ui_language", normalized).apply()
        val resolved = KuroI18n.resolveLanguage(normalized, Locale.getDefault().toLanguageTag())
        val uiStrings = KuroI18n.strings(resolved)
        _uiState.update {
            it.copy(
                languagePref = normalized,
                activeLanguage = resolved,
                strings = uiStrings,
            )
        }
        if (!::repo.isInitialized) return

        invalidateCatalogCache()
        formsLoadedGameKey = null
        trackerLoadedProfileKey = null
        invalidateDexCache()

        viewModelScope.launch {
            val s = _uiState.value
            val profileId = s.activeProfile?.profileId
            withContext(Dispatchers.IO) {
                repo.setLanguage(resolved)
                val generations = repo.listGenerations(includeGlobal = true)
                val updatedGame = repo.getGame(s.activeGame.id)
                val types = repo.listTypes(updatedGame.generationId)
                val natures = repo.listNatures()
                val allMons = repo.listPokemon(
                    gameId = updatedGame.id,
                    regionalOnly = false,
                    formFilter = "default",
                    profileId = profileId,
                )
                val filtered = if (s.filterForm == "default" && s.searchQuery.isBlank() &&
                    s.filterType1Id == null && s.filterType2Id == null &&
                    s.filterRarity == "all" && s.filterCaught == "all"
                ) {
                    allMons
                } else {
                    repo.listPokemon(
                        gameId = updatedGame.id,
                        regionalOnly = false,
                        formFilter = s.filterForm,
                        search = s.searchQuery,
                        typeId = s.filterType1Id,
                        type2Id = s.filterType2Id,
                        rarity = s.filterRarity,
                        caughtFilter = s.filterCaught,
                        profileId = profileId,
                    )
                }
                val engine = repo.getTypeEngine(updatedGame.id)
                val newLeft = s.compareLeft?.let { repo.getPokemonForm(it.formId, updatedGame.id, profileId) } ?: allMons.firstOrNull()
                val newRight = s.compareRight?.let { repo.getPokemonForm(it.formId, updatedGame.id, profileId) } ?: allMons.getOrNull(1)
                val newLeftAb = if (updatedGame.hasAbilities) newLeft?.ability1 else null
                val newRightAb = if (updatedGame.hasAbilities) newRight?.ability1 else null

                catalogCacheKey = CatalogCacheKey(updatedGame.id, profileId, "default", resolved)
                catalogCacheIndexed = allMons.map { it to buildSearchHaystack(it) }

                _uiState.update { cur ->
                    cur.copy(
                        generations = generations,
                        activeGame = updatedGame,
                        activeTypes = types,
                        natures = natures,
                        catalog = filtered,
                        allActiveCatalog = allMons,
                        allFormsCatalog = emptyList(),
                        compareLeft = newLeft,
                        compareRight = newRight,
                        compareLeftAbility = newLeftAb,
                        compareRightAbility = newRightAb,
                        compareLeftProfile = newLeft?.let { m -> engine.defensiveProfile(m, newLeftAb) },
                        compareRightProfile = newRight?.let { m -> engine.defensiveProfile(m, newRightAb) },
                    )
                }
            }
            // Refresh currently open detail or secondary tab if visible
            _uiState.value.detail?.let { d ->
                openPokemonDetail(d.pokemon.formId, overrideGameId = d.effectiveGame.id, keepShiny = d.shiny)
            }
            when (_uiState.value.activeTab) {
                KuroTab.TRACKER -> ensureTrackerLoaded()
                KuroTab.MORE -> ensureEncyclopediaLoaded()
                KuroTab.TEAM, KuroTab.COMPARE -> ensureFormsAndTeamsLoaded()
                KuroTab.POKEDEX -> Unit
            }
        }
    }

    fun clearSnackbar() {
        _uiState.update { it.copy(snackbarMessage = null) }
    }

    private fun showMessage(msg: String) {
        _uiState.update { it.copy(snackbarMessage = msg) }
    }

    // ------------------------------------------------------------------
    // Active Generation Context
    // ------------------------------------------------------------------

    fun selectGameContext(game: GameContext) {
        invalidateCatalogCache()
        formsLoadedGameKey = null
        invalidateDexCache()
        viewModelScope.launch {
            val state = _uiState.value
            val profileId = state.activeProfile?.profileId
            withContext(Dispatchers.IO) {
                val types = repo.listTypes(game.generationId)
                val allMons = repo.listPokemon(
                    gameId = game.id,
                    regionalOnly = false,
                    formFilter = "default",
                    profileId = profileId,
                )
                val filtered = if (state.filterForm == "default" && state.searchQuery.isBlank() &&
                    state.filterType1Id == null && state.filterType2Id == null &&
                    state.filterRarity == "all" && state.filterCaught == "all"
                ) {
                    allMons
                } else {
                    repo.listPokemon(
                        gameId = game.id,
                        regionalOnly = false,
                        formFilter = state.filterForm,
                        search = state.searchQuery,
                        typeId = state.filterType1Id?.takeIf { id -> types.any { it.id == id } },
                        type2Id = state.filterType2Id?.takeIf { id -> types.any { it.id == id } },
                        rarity = state.filterRarity,
                        caughtFilter = state.filterCaught,
                        profileId = profileId,
                    )
                }
                val savedTeams = repo.listTeams(game.id)
                val engine = repo.getTypeEngine(game.id)

                val newMembers = state.teamMembers.mapNotNull { member ->
                    val updatedMon = repo.getPokemonForm(member.pokemon.formId, game.id, profileId) ?: return@mapNotNull null
                    member.copy(
                        pokemon = updatedMon,
                        activeAbility = if (game.hasAbilities) member.activeAbility ?: updatedMon.ability1 else null,
                    )
                }.mapIndexed { i, m -> m.copy(slotIndex = i) }
                val report = computeTeamReport(game, newMembers)

                val newLeft = state.compareLeft?.let { repo.getPokemonForm(it.formId, game.id, profileId) } ?: allMons.firstOrNull()
                val newRight = state.compareRight?.let { repo.getPokemonForm(it.formId, game.id, profileId) } ?: allMons.getOrNull(1)
                val newLeftAb = if (game.hasAbilities) newLeft?.ability1 else null
                val newRightAb = if (game.hasAbilities) newRight?.ability1 else null

                catalogCacheKey = CatalogCacheKey(game.id, profileId, "default", state.activeLanguage)
                catalogCacheIndexed = allMons.map { it to buildSearchHaystack(it) }

                _uiState.update {
                    it.copy(
                        activeGame = game,
                        activeTypes = types,
                        filterType1Id = it.filterType1Id?.takeIf { id -> types.any { t -> t.id == id } },
                        filterType2Id = it.filterType2Id?.takeIf { id -> types.any { t -> t.id == id } },
                        dexMoveTypeId = it.dexMoveTypeId?.takeIf { id -> types.any { t -> t.id == id } },
                        catalog = filtered,
                        allActiveCatalog = allMons,
                        allFormsCatalog = emptyList(),
                        detail = null,
                        teamMembers = newMembers,
                        teamReport = report,
                        savedTeams = savedTeams,
                        recommendations = emptyList(),
                        compareLeft = newLeft,
                        compareRight = newRight,
                        compareLeftAbility = newLeftAb,
                        compareRightAbility = newRightAb,
                        compareLeftProfile = newLeft?.let { m -> engine.defensiveProfile(m, newLeftAb) },
                        compareRightProfile = newRight?.let { m -> engine.defensiveProfile(m, newRightAb) },
                    )
                }
            }
            when (_uiState.value.activeTab) {
                KuroTab.TEAM, KuroTab.COMPARE -> ensureFormsAndTeamsLoaded()
                KuroTab.MORE -> ensureEncyclopediaLoaded()
                else -> Unit
            }
        }
    }

    // ------------------------------------------------------------------
    // Pokédex Catalog & Detail
    // ------------------------------------------------------------------

    fun updateSearch(query: String) {
        _uiState.update { it.copy(searchQuery = query) }
        refreshCatalog(debounced = true)
    }

    fun updateType1Filter(typeId: Int?) {
        _uiState.update { it.copy(filterType1Id = typeId) }
        refreshCatalog(debounced = false)
    }

    fun updateType2Filter(typeId: Int?) {
        _uiState.update { it.copy(filterType2Id = typeId) }
        refreshCatalog(debounced = false)
    }

    fun updateRarityFilter(rarity: String) {
        _uiState.update { it.copy(filterRarity = rarity) }
        refreshCatalog(debounced = false)
    }

    fun updateCaughtFilter(caught: String) {
        _uiState.update { it.copy(filterCaught = caught) }
        refreshCatalog(debounced = false)
    }

    fun updateFormFilter(formFilter: String) {
        _uiState.update { it.copy(filterForm = formFilter) }
        refreshCatalog(debounced = false)
    }

    fun clearCatalogFilters() {
        _uiState.update {
            it.copy(
                searchQuery = "",
                filterType1Id = null,
                filterType2Id = null,
                filterRarity = "all",
                filterCaught = "all",
                filterForm = "default",
            )
        }
        refreshCatalog(debounced = false)
    }

    private fun refreshCatalog(debounced: Boolean) {
        catalogJob?.cancel()
        catalogJob = viewModelScope.launch {
            if (debounced) delay(200)
            val s = _uiState.value
            val key = CatalogCacheKey(s.activeGame.id, s.activeProfile?.profileId, s.filterForm, s.activeLanguage)
            val indexed = if (catalogCacheKey == key && catalogCacheIndexed.isNotEmpty()) {
                catalogCacheIndexed
            } else {
                val baseRows = withContext(Dispatchers.IO) {
                    repo.listPokemon(
                        gameId = s.activeGame.id,
                        regionalOnly = false,
                        formFilter = s.filterForm,
                        profileId = s.activeProfile?.profileId,
                    )
                }
                val built = withContext(Dispatchers.Default) {
                    baseRows.map { it to buildSearchHaystack(it) }
                }
                catalogCacheKey = key
                catalogCacheIndexed = built
                built
            }
            val list = withContext(Dispatchers.Default) {
                val normQuery = normalizeSearch(s.searchQuery)
                val t1 = s.filterType1Id
                val t2 = s.filterType2Id
                val rarity = s.filterRarity
                val caught = s.filterCaught
                indexed.mapNotNull { (mon, haystack) ->
                    if (t1 != null && mon.type1.id != t1 && mon.type2?.id != t1) return@mapNotNull null
                    if (t2 != null && mon.type1.id != t2 && mon.type2?.id != t2) return@mapNotNull null
                    when (rarity) {
                        "common" -> if (mon.isLegendary || mon.isMythical || mon.isParadox) return@mapNotNull null
                        "legendary" -> if (!mon.isLegendary) return@mapNotNull null
                        "mythical" -> if (!mon.isMythical) return@mapNotNull null
                        "paradox" -> if (!mon.isParadox) return@mapNotNull null
                    }
                    when (caught) {
                        "caught" -> if (!mon.caught) return@mapNotNull null
                        "missing" -> if (mon.caught) return@mapNotNull null
                        "shiny" -> if (!mon.shinyCaught) return@mapNotNull null
                    }
                    if (normQuery.isNotEmpty() && normQuery !in haystack) return@mapNotNull null
                    mon
                }
            }
            _uiState.update { it.copy(catalog = list) }
        }
    }

    fun openPokemonDetail(formId: Int, overrideGameId: Int? = null, keepShiny: Boolean = false) {
        detailJob?.cancel()
        detailJob = viewModelScope.launch {
            val s = _uiState.value
            val profileId = s.activeProfile?.profileId
            val isGlobal = s.activeGame.isGlobalCatalog
            val detailState = withContext(Dispatchers.IO) {
                val baseMon = repo.getPokemonForm(formId, overrideGameId ?: s.activeGame.id, profileId)
                    ?: repo.getPokemonForm(formId, ALL_GAMES_ID, profileId)
                    ?: return@withContext null

                val availGens = repo.getGenerationsForForm(baseMon.formId, baseMon.speciesId)
                val formsAll = repo.getFormsForSpecies(
                    speciesId = baseMon.speciesId,
                    gameId = if (isGlobal) ALL_GAMES_ID else (overrideGameId ?: s.activeGame.id),
                    profileId = profileId,
                    includeAllForms = isGlobal,
                )

                val effectiveGame = when {
                    overrideGameId != null -> repo.getGame(overrideGameId)
                    isGlobal -> repo.getLatestGenerationForForm(baseMon.formId, baseMon.speciesId)
                    else -> s.activeGame
                }

                val mon = repo.getPokemonForm(formId, effectiveGame.id, profileId) ?: baseMon
                val forms = if (isGlobal) {
                    formsAll
                } else {
                    repo.getFormsForSpecies(mon.speciesId, effectiveGame.id, profileId, includeAllForms = false)
                }
                val evo = repo.getEvolutionChain(mon.speciesId, effectiveGame.id, formId = mon.formId)
                val engine = repo.getTypeEngine(effectiveGame.id)
                val activeAb = if (effectiveGame.hasAbilities) mon.ability1 else null
                val defProfile = engine.defensiveProfile(mon, activeAb)
                val learnset = repo.getLearnset(
                    formId = mon.formId,
                    gameId = effectiveGame.id,
                    fallbackToBaseForm = true,
                    fallbackToLatestGen = isGlobal,
                )
                val encounters = repo.getEncounters(mon.formId, effectiveGame.id)

                PokemonDetailState(
                    pokemon = mon,
                    effectiveGame = effectiveGame,
                    availableGenerations = availGens,
                    forms = forms,
                    evolutionChain = evo,
                    selectedAbility = activeAb,
                    defensiveProfile = defProfile,
                    learnset = learnset,
                    encounters = encounters,
                    shiny = keepShiny,
                )
            }
            if (detailState != null) {
                _uiState.update { it.copy(detail = detailState) }
            }
        }
    }

    fun closePokemonDetail() {
        detailJob?.cancel()
        _uiState.update { it.copy(detail = null) }
    }

    fun toggleDetailShiny() {
        _uiState.update { state ->
            val d = state.detail ?: return@update state
            state.copy(detail = d.copy(shiny = !d.shiny))
        }
    }

    fun selectDetailAbility(ability: AbilityInfo?) {
        val d = _uiState.value.detail ?: return
        viewModelScope.launch {
            val profile = withContext(Dispatchers.IO) {
                repo.getTypeEngine(d.effectiveGame.id).defensiveProfile(d.pokemon, ability)
            }
            _uiState.update { state ->
                val cur = state.detail ?: return@update state
                state.copy(detail = cur.copy(selectedAbility = ability, defensiveProfile = profile))
            }
        }
    }

    fun toggleDetailCaught(shinyOnly: Boolean = false) {
        val d = _uiState.value.detail ?: return
        val profileId = _uiState.value.activeProfile?.profileId
        viewModelScope.launch {
            withContext(Dispatchers.IO) {
                if (shinyOnly) {
                    repo.setTrackerStatus(
                        gameId = d.effectiveGame.id,
                        formId = d.pokemon.formId,
                        shinyCaught = !d.pokemon.shinyCaught,
                        profileId = profileId,
                    )
                } else {
                    repo.setTrackerStatus(
                        gameId = d.effectiveGame.id,
                        formId = d.pokemon.formId,
                        caught = !d.pokemon.caught,
                        shinyCaught = if (d.pokemon.caught) false else null,
                        profileId = profileId,
                    )
                }
            }
            invalidateCatalogCache()
            openPokemonDetail(d.pokemon.formId, overrideGameId = d.effectiveGame.id, keepShiny = d.shiny)
            refreshCatalog(debounced = false)
            refreshTracker(debounced = false)
        }
    }

    // ------------------------------------------------------------------
    // Team Builder & Analyzer
    // ------------------------------------------------------------------

    private fun computeTeamReport(game: GameContext, members: List<TeamMember>): TeamAnalysisReport? {
        if (members.isEmpty()) return null
        val engine = repo.getTypeEngine(game.id)
        val benchmarks = repo.getTopSpeedThreats(game.id, limit = 8)
        return TeamAnalyzer(game, engine).analyze(members, benchmarks)
    }

    fun updateTeamName(name: String) {
        _uiState.update { it.copy(teamName = name) }
    }

    fun addOrReplaceTeamMember(slotIndex: Int?, pokemon: PokemonForm, hydrateFromTracker: Boolean = true) {
        viewModelScope.launch {
            val s = _uiState.value
            val profileId = s.activeProfile?.profileId
            withContext(Dispatchers.IO) {
                val targetIndex = slotIndex ?: s.teamMembers.size
                if (slotIndex == null && s.teamMembers.size >= 6) {
                    showMessage("El equipo ya tiene 6 integrantes.")
                    return@withContext
                }
                val newMember = if (hydrateFromTracker && pokemon.caught) {
                    repo.buildTeamMemberFromTracker(pokemon.formId, s.activeGame.id, targetIndex, profileId)
                        ?: TeamMember(targetIndex, pokemon, if (s.activeGame.hasAbilities) pokemon.ability1 else null)
                } else {
                    TeamMember(targetIndex, pokemon, if (s.activeGame.hasAbilities) pokemon.ability1 else null)
                }

                val updated = s.teamMembers.toMutableList()
                if (slotIndex != null && slotIndex in updated.indices) {
                    updated[slotIndex] = newMember
                } else {
                    updated.add(newMember)
                }
                val reindexed = updated.mapIndexed { i, m -> m.copy(slotIndex = i) }
                val report = computeTeamReport(s.activeGame, reindexed)
                _uiState.update { it.copy(teamMembers = reindexed, teamReport = report) }
            }
        }
    }

    fun updateTeamMemberBuild(
        slotIndex: Int,
        ability: AbilityInfo?,
        nature: NatureInfo?,
        item: String,
        moves: List<MoveInfo>,
    ) {
        viewModelScope.launch {
            val s = _uiState.value
            if (slotIndex !in s.teamMembers.indices) return@launch
            withContext(Dispatchers.IO) {
                val updated = s.teamMembers.toMutableList()
                updated[slotIndex] = updated[slotIndex].copy(
                    activeAbility = ability,
                    nature = nature,
                    item = item.trim(),
                    moves = moves.take(4),
                )
                val report = computeTeamReport(s.activeGame, updated)
                _uiState.update { it.copy(teamMembers = updated, teamReport = report) }
            }
        }
    }

    fun removeTeamMember(slotIndex: Int) {
        viewModelScope.launch {
            val s = _uiState.value
            val updated = s.teamMembers.filterIndexed { i, _ -> i != slotIndex }
                .mapIndexed { i, m -> m.copy(slotIndex = i) }
            val report = withContext(Dispatchers.IO) { computeTeamReport(s.activeGame, updated) }
            _uiState.update { it.copy(teamMembers = updated, teamReport = report) }
        }
    }

    fun clearTeam() {
        _uiState.update {
            it.copy(
                teamName = "Mi Equipo KuroDex",
                editingTeamId = null,
                teamMembers = emptyList(),
                teamReport = null,
                recommendations = emptyList(),
            )
        }
    }

    fun loadLearnsetMovesForPokemon(formId: Int, onLoaded: (List<MoveInfo>) -> Unit) {
        viewModelScope.launch {
            val s = _uiState.value
            val moves = withContext(Dispatchers.IO) {
                val effectiveGame = if (s.activeGame.isGlobalCatalog) {
                    val mon = repo.getPokemonForm(formId, ALL_GAMES_ID)
                    if (mon != null) repo.getLatestGameWithLearnset(formId, mon.speciesId) ?: s.activeGame
                    else s.activeGame
                } else s.activeGame
                val learnset = repo.getLearnset(formId, effectiveGame.id)
                if (learnset.isNotEmpty()) {
                    learnset.map { it.move }.distinctBy { it.id }.sortedBy { it.name }
                } else {
                    repo.listMoves(s.activeGame.generationId)
                }
            }
            onLoaded(moves)
        }
    }

    fun computeRecommendations(allowLegendaries: Boolean = false) {
        viewModelScope.launch {
            _uiState.update { it.copy(isRecommending = true) }
            val s = _uiState.value
            val recs = withContext(Dispatchers.IO) {
                TeamRecommender(repo, s.activeGame.id).recommend(
                    currentTeam = s.teamMembers,
                    regionalOnly = false,
                    allowLegendaries = allowLegendaries,
                    limit = 8,
                )
            }
            _uiState.update { it.copy(recommendations = recs, isRecommending = false) }
        }
    }

    fun saveCurrentTeam() {
        viewModelScope.launch {
            val s = _uiState.value
            if (s.teamMembers.isEmpty()) {
                showMessage("Agrega al menos 1 Pokémon antes de guardar.")
                return@launch
            }
            withContext(Dispatchers.IO) {
                val slots = s.teamMembers.map { m ->
                    SavedTeamSlot(
                        formId = m.pokemon.formId,
                        abilityId = m.activeAbility?.id,
                        natureId = m.nature?.id,
                        item = m.item,
                        moveIds = m.moves.map { it.id },
                    )
                }
                val id = repo.saveTeam(s.activeGame.id, s.teamName, slots, s.editingTeamId)
                val teams = repo.listTeams(s.activeGame.id)
                _uiState.update {
                    it.copy(
                        editingTeamId = id,
                        savedTeams = teams,
                        snackbarMessage = "Equipo '${s.teamName}' guardado.",
                    )
                }
            }
        }
    }

    fun loadSavedTeam(saved: SavedTeam) {
        viewModelScope.launch {
            val s = _uiState.value
            val profileId = s.activeProfile?.profileId
            withContext(Dispatchers.IO) {
                val allMoves = repo.listMoves(s.activeGame.generationId).associateBy { it.id }
                val allAbilities = repo.listAbilities(s.activeGame.generationId).associateBy { it.id }
                val allNatures = repo.listNatures().associateBy { it.id }

                val members = saved.slots.mapIndexedNotNull { idx, slot ->
                    val mon = repo.getPokemonForm(slot.formId, s.activeGame.id, profileId) ?: return@mapIndexedNotNull null
                    TeamMember(
                        slotIndex = idx,
                        pokemon = mon,
                        activeAbility = slot.abilityId?.let { allAbilities[it] } ?: mon.ability1,
                        nature = slot.natureId?.let { allNatures[it] },
                        moves = slot.moveIds.mapNotNull { allMoves[it] }.take(4),
                        item = slot.item,
                    )
                }
                val report = computeTeamReport(s.activeGame, members)
                _uiState.update {
                    it.copy(
                        teamName = saved.teamName,
                        editingTeamId = saved.teamId,
                        teamMembers = members,
                        teamReport = report,
                        snackbarMessage = "Equipo '${saved.teamName}' cargado.",
                    )
                }
            }
        }
    }

    fun deleteSavedTeam(teamId: Int) {
        viewModelScope.launch {
            val s = _uiState.value
            withContext(Dispatchers.IO) {
                repo.deleteTeam(teamId)
                val teams = repo.listTeams(s.activeGame.id)
                _uiState.update {
                    it.copy(
                        savedTeams = teams,
                        editingTeamId = if (it.editingTeamId == teamId) null else it.editingTeamId,
                        snackbarMessage = "Equipo eliminado.",
                    )
                }
            }
        }
    }

    fun exportTeamShowdown(): String {
        val s = _uiState.value
        return ShowdownCodec.exportShowdown(s.teamMembers, s.activeGame.hasAbilities)
    }

    fun importTeamShowdown(text: String) {
        viewModelScope.launch {
            val s = _uiState.value
            withContext(Dispatchers.IO) {
                val (members, warnings) = ShowdownCodec.importShowdown(text, repo, s.activeGame.id)
                if (members.isEmpty()) {
                    showMessage(warnings.firstOrNull() ?: "No se pudo importar ningún Pokémon válido.")
                    return@withContext
                }
                val report = computeTeamReport(s.activeGame, members)
                val msg = if (warnings.isEmpty()) {
                    "Importados ${members.size} Pokémon desde Showdown."
                } else {
                    "Importados ${members.size} Pokémon (${warnings.size} aviso(s))."
                }
                _uiState.update {
                    it.copy(
                        teamMembers = members,
                        teamReport = report,
                        editingTeamId = null,
                        snackbarMessage = msg,
                    )
                }
            }
        }
    }

    // ------------------------------------------------------------------
    // Compare
    // ------------------------------------------------------------------

    fun setComparePokemon(isLeft: Boolean, pokemon: PokemonForm) {
        viewModelScope.launch {
            val game = _uiState.value.activeGame
            val initialAb = if (game.hasAbilities) pokemon.ability1 else null
            val profile = withContext(Dispatchers.IO) {
                repo.getTypeEngine(game.id).defensiveProfile(pokemon, initialAb)
            }
            _uiState.update { state ->
                if (isLeft) state.copy(
                    compareLeft = pokemon,
                    compareLeftAbility = initialAb,
                    compareLeftProfile = profile,
                ) else state.copy(
                    compareRight = pokemon,
                    compareRightAbility = initialAb,
                    compareRightProfile = profile,
                )
            }
        }
    }

    fun selectCompareAbility(isLeft: Boolean, ability: AbilityInfo?) {
        val state = _uiState.value
        val pokemon = if (isLeft) state.compareLeft else state.compareRight
        if (pokemon == null) return
        viewModelScope.launch {
            val profile = withContext(Dispatchers.IO) {
                repo.getTypeEngine(state.activeGame.id).defensiveProfile(pokemon, ability)
            }
            _uiState.update { cur ->
                if (isLeft) cur.copy(compareLeftAbility = ability, compareLeftProfile = profile)
                else cur.copy(compareRightAbility = ability, compareRightProfile = profile)
            }
        }
    }

    // ------------------------------------------------------------------
    // Secondary Encyclopedia (4-tab quick lookup with in-RAM cache)
    // ------------------------------------------------------------------

    fun selectDexTab(index: Int) {
        val clamped = index.coerceIn(0, 3)
        if (_uiState.value.dexTabIndex == clamped) return
        _uiState.update { it.copy(dexTabIndex = clamped, dexSearch = "") }
        refreshEncyclopedia(debounced = false)
    }

    fun updateDexSearch(query: String) {
        _uiState.update { it.copy(dexSearch = query) }
        refreshEncyclopedia(debounced = true)
    }

    fun updateDexMoveType(typeId: Int?) {
        _uiState.update { it.copy(dexMoveTypeId = typeId) }
        refreshEncyclopedia(debounced = false)
    }

    fun updateDexMoveCategory(category: String) {
        _uiState.update { it.copy(dexMoveCategory = category) }
        refreshEncyclopedia(debounced = false)
    }

    fun updateDexItemCategory(categoryKey: String) {
        _uiState.update { it.copy(dexItemCategory = categoryKey) }
        refreshEncyclopedia(debounced = false)
    }

    fun updateDexNatureUpFilter(stat: String?, neutralOnly: Boolean = false) {
        _uiState.update {
            it.copy(
                dexNatureIncreasedStat = if (neutralOnly) null else stat,
                dexNatureDecreasedStat = if (neutralOnly) null else it.dexNatureDecreasedStat,
                dexNatureNeutralOnly = neutralOnly,
            )
        }
        refreshEncyclopedia(debounced = false)
    }

    fun updateDexNatureDownFilter(stat: String?) {
        _uiState.update {
            it.copy(
                dexNatureDecreasedStat = stat,
                dexNatureNeutralOnly = if (stat != null) false else it.dexNatureNeutralOnly,
            )
        }
        refreshEncyclopedia(debounced = false)
    }

    private fun refreshEncyclopedia(debounced: Boolean) {
        dexJob?.cancel()
        dexJob = viewModelScope.launch {
            if (debounced) delay(120)
            if (!::repo.isInitialized) return@launch
            val s = _uiState.value
            val genId = s.activeGame.generationId
            val lang = s.activeLanguage
            val key = DexCacheKey(genId, lang)

            if (dexCacheKey != key) {
                val loaded = withContext(Dispatchers.IO) {
                    val rawMoves = repo.listMoves(generationId = genId)
                    val rawItems = repo.listItems(generationId = genId)
                    val abilitiesGenId = if (genId < 3) 9 else genId
                    val rawAbilities = repo.listAbilities(generationId = abilitiesGenId)
                    val rawNatures = repo.listNatures()
                    listOf(rawMoves, rawItems, rawAbilities, rawNatures)
                }
                @Suppress("UNCHECKED_CAST")
                val rawMoves = loaded[0] as List<MoveInfo>
                @Suppress("UNCHECKED_CAST")
                val rawItems = loaded[1] as List<ItemInfo>
                @Suppress("UNCHECKED_CAST")
                val rawAbilities = loaded[2] as List<AbilityInfo>
                @Suppress("UNCHECKED_CAST")
                val rawNatures = loaded[3] as List<NatureInfo>

                withContext(Dispatchers.Default) {
                    dexMovesIndexed = rawMoves.map { mv ->
                        mv to normalizeSearch("${mv.name} ${mv.nameEn} ${mv.effectText} ${mv.description} ${mv.typeInfo.name}")
                    }
                    dexItemsIndexed = rawItems.map { it ->
                        it to normalizeSearch("${it.name} ${it.nameEn} ${it.effectText} ${it.description}")
                    }
                    dexAbilitiesIndexed = rawAbilities.map { ab ->
                        ab to normalizeSearch("${ab.name} ${ab.nameEn} ${ab.effectText} ${ab.description}")
                    }
                    dexNaturesIndexed = rawNatures.map { nat ->
                        val extra = if (nat.isNeutral) "neutra neutral" else ""
                        nat to normalizeSearch(
                            "${nat.name} ${nat.nameEn} ${nat.identifier} " +
                                "${KuroI18n.localizeNatureSummary(nat.increasedStat, nat.decreasedStat, lang)} " +
                                "${KuroI18n.localizeStatShort(nat.increasedStat, lang)} " +
                                "${KuroI18n.localizeStatShort(nat.decreasedStat, lang)} $extra"
                        )
                    }
                    dexCacheKey = key
                    dexLoadedGenKey = "$genId:$lang"
                }
                if (s.natures.isEmpty()) {
                    _uiState.update { it.copy(natures = rawNatures) }
                }
            }

            val latest = _uiState.value
            val norm = normalizeSearch(latest.dexSearch)
            val filtered = withContext(Dispatchers.Default) {
                val mvList = dexMovesIndexed.mapNotNull { (mv, hay) ->
                    if (latest.dexMoveTypeId != null && mv.typeInfo.id != latest.dexMoveTypeId) return@mapNotNull null
                    if (latest.dexMoveCategory != "all" && mv.category != latest.dexMoveCategory) return@mapNotNull null
                    if (norm.isNotEmpty() && norm !in hay) return@mapNotNull null
                    mv
                }
                val itemList = dexItemsIndexed.mapNotNull { (item, hay) ->
                    if (latest.dexItemCategory != "all" && item.categoryKey != latest.dexItemCategory) return@mapNotNull null
                    if (norm.isNotEmpty() && norm !in hay) return@mapNotNull null
                    item
                }
                val abList = dexAbilitiesIndexed.mapNotNull { (ab, hay) ->
                    if (norm.isNotEmpty() && norm !in hay) return@mapNotNull null
                    ab
                }
                val natList = dexNaturesIndexed.mapNotNull { (nat, hay) ->
                    if (latest.dexNatureNeutralOnly && !nat.isNeutral) return@mapNotNull null
                    if (latest.dexNatureIncreasedStat != null && nat.increasedStat != latest.dexNatureIncreasedStat) return@mapNotNull null
                    if (latest.dexNatureDecreasedStat != null && nat.decreasedStat != latest.dexNatureDecreasedStat) return@mapNotNull null
                    if (norm.isNotEmpty() && norm !in hay) return@mapNotNull null
                    nat
                }
                Quadruple(mvList, itemList, abList, natList)
            }
            _uiState.update {
                it.copy(
                    moves = filtered.first,
                    items = filtered.second,
                    abilities = filtered.third,
                    filteredNatures = filtered.fourth,
                )
            }
        }
    }

    private data class Quadruple<A, B, C, D>(val first: A, val second: B, val third: C, val fourth: D)

    // ------------------------------------------------------------------
    // Tracker & Custom Playthrough Profiles
    // ------------------------------------------------------------------

    fun selectTrackerProfile(profile: TrackerProfile) {
        invalidateCatalogCache()
        trackerLoadedProfileKey = null
        formsLoadedGameKey = null
        _uiState.update { it.copy(activeProfile = profile, editingTrackerPokemon = null) }
        refreshTracker(debounced = false)
        refreshCatalog(debounced = false)
    }

    fun createTrackerProfile(name: String, baseGameId: Int, notes: String) {
        viewModelScope.launch {
            withContext(Dispatchers.IO) {
                val created = repo.createTrackerProfile(name, baseGameId, notes)
                val profiles = repo.listTrackerProfiles()
                _uiState.update {
                    it.copy(
                        profiles = profiles,
                        activeProfile = created,
                        snackbarMessage = "Partida '${created.name}' creada.",
                    )
                }
            }
            refreshTracker(debounced = false)
            refreshCatalog(debounced = false)
        }
    }

    fun renameActiveProfile(newName: String) {
        val active = _uiState.value.activeProfile ?: return
        viewModelScope.launch {
            withContext(Dispatchers.IO) {
                val updated = repo.updateTrackerProfile(active.profileId, name = newName)
                val profiles = repo.listTrackerProfiles()
                _uiState.update {
                    it.copy(
                        profiles = profiles,
                        activeProfile = updated,
                        snackbarMessage = "Partida renombrada a '${updated.name}'.",
                    )
                }
            }
        }
    }

    fun deleteActiveProfile() {
        val active = _uiState.value.activeProfile ?: return
        viewModelScope.launch {
            withContext(Dispatchers.IO) {
                repo.deleteTrackerProfile(active.profileId)
                val profiles = repo.listTrackerProfiles()
                _uiState.update {
                    it.copy(
                        profiles = profiles,
                        activeProfile = profiles.firstOrNull(),
                        editingTrackerPokemon = null,
                        snackbarMessage = "Partida eliminada.",
                    )
                }
            }
            refreshTracker(debounced = false)
            refreshCatalog(debounced = false)
        }
    }

    fun updateTrackerSearch(query: String) {
        _uiState.update { it.copy(trackerSearch = query) }
        refreshTracker(debounced = true)
    }

    fun updateTrackerFilter(filter: String) {
        _uiState.update { it.copy(trackerFilter = filter) }
        refreshTracker(debounced = false)
    }

    private fun refreshTracker(debounced: Boolean) {
        trackerJob?.cancel()
        trackerJob = viewModelScope.launch {
            if (debounced) delay(200)
            val s = _uiState.value
            val profile = s.activeProfile ?: return@launch
            withContext(Dispatchers.IO) {
                val list = repo.listPokemon(
                    gameId = profile.baseGameId,
                    regionalOnly = false,
                    includeAltForms = false,
                    search = s.trackerSearch,
                    caughtFilter = s.trackerFilter,
                    profileId = profile.profileId,
                )
                val summary = repo.getTrackerSummary(
                    gameId = profile.baseGameId,
                    regionalOnly = false,
                    profileId = profile.profileId,
                )
                _uiState.update { it.copy(trackerList = list, trackerSummary = summary) }
            }
        }
    }

    fun toggleTrackerCaught(pokemon: PokemonForm, shiny: Boolean = false) {
        val profile = _uiState.value.activeProfile ?: return
        viewModelScope.launch {
            withContext(Dispatchers.IO) {
                if (shiny) {
                    repo.setTrackerStatus(
                        gameId = profile.baseGameId,
                        formId = pokemon.formId,
                        shinyCaught = !pokemon.shinyCaught,
                        profileId = profile.profileId,
                    )
                } else {
                    repo.setTrackerStatus(
                        gameId = profile.baseGameId,
                        formId = pokemon.formId,
                        caught = !pokemon.caught,
                        shinyCaught = if (pokemon.caught) false else null,
                        profileId = profile.profileId,
                    )
                }
            }
            invalidateCatalogCache()
            refreshTracker(debounced = false)
            refreshCatalog(debounced = false)
        }
    }

    fun openTrackerEditor(pokemon: PokemonForm) {
        viewModelScope.launch {
            val s = _uiState.value
            val moves = withContext(Dispatchers.IO) {
                val effectiveGame = repo.getLatestGameWithLearnset(pokemon.formId, pokemon.speciesId) ?: s.activeGame
                val learnset = repo.getLearnset(pokemon.formId, effectiveGame.id)
                if (learnset.isNotEmpty()) learnset.map { it.move }.distinctBy { it.id }.sortedBy { it.name }
                else repo.listMoves(s.activeGame.generationId)
            }
            _uiState.update { it.copy(editingTrackerPokemon = pokemon, editingTrackerLearnset = moves) }
        }
    }

    fun closeTrackerEditor() {
        _uiState.update { it.copy(editingTrackerPokemon = null) }
    }

    fun saveTrackerBuild(
        formId: Int,
        caught: Boolean,
        shinyCaught: Boolean,
        level: Int,
        abilityId: Int?,
        natureId: Int?,
        item: String,
        moveIds: List<Int>,
        nickname: String,
        notes: String,
    ) {
        val profile = _uiState.value.activeProfile ?: return
        viewModelScope.launch {
            withContext(Dispatchers.IO) {
                repo.setTrackerStatus(
                    gameId = profile.baseGameId,
                    formId = formId,
                    caught = caught,
                    shinyCaught = shinyCaught,
                    nickname = nickname,
                    notes = notes,
                    level = level,
                    abilityIdSet = true,
                    abilityId = abilityId,
                    natureIdSet = true,
                    natureId = natureId,
                    item = item,
                    moveIds = moveIds,
                    profileId = profile.profileId,
                )
            }
            invalidateCatalogCache()
            _uiState.update { it.copy(editingTrackerPokemon = null, snackbarMessage = "Ficha guardada en '${profile.name}'.") }
            refreshTracker(debounced = false)
            refreshCatalog(debounced = false)
        }
    }

    fun sendTrackerPokemonToTeam(pokemon: PokemonForm) {
        val s = _uiState.value
        if (s.teamMembers.size >= 6) {
            showMessage("Tu equipo ya tiene 6 Pokémon. Libera un espacio en Equipos.")
            return
        }
        addOrReplaceTeamMember(slotIndex = null, pokemon = pokemon, hydrateFromTracker = true)
        _uiState.update {
            it.copy(
                editingTrackerPokemon = null,
                activeTab = KuroTab.TEAM,
                snackbarMessage = "${pokemon.displayName} enviado a tu equipo con su build.",
            )
        }
    }
}
