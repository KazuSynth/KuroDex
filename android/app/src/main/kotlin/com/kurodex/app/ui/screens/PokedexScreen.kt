package com.kurodex.app.ui.screens

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.grid.rememberLazyGridState
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.rounded.AutoAwesome
import androidx.compose.material.icons.rounded.CatchingPokemon
import androidx.compose.material.icons.rounded.FilterList
import androidx.compose.material.icons.rounded.KeyboardArrowDown
import androidx.compose.material.icons.rounded.Language
import androidx.compose.material.icons.rounded.LocationOn
import androidx.compose.material.icons.rounded.Star
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kurodex.app.R
import com.kurodex.app.data.SpriteLoader
import com.kurodex.app.domain.i18n.KuroI18n
import com.kurodex.app.domain.i18n.KuroUiStrings
import com.kurodex.app.domain.model.GameContext
import com.kurodex.app.domain.model.PokemonForm
import com.kurodex.app.domain.model.TypeInfo
import com.kurodex.app.ui.KuroDexUiState
import com.kurodex.app.ui.KuroDexViewModel
import com.kurodex.app.ui.PokemonDetailState
import com.kurodex.app.ui.components.ClickableAbilityCard
import com.kurodex.app.ui.components.EvolutionTreeSection
import com.kurodex.app.ui.components.FormCategoryBadge
import com.kurodex.app.ui.components.GenerationPickerSheet
import com.kurodex.app.ui.components.KuroSearchField
import com.kurodex.app.ui.components.LanguagePickerSheet
import com.kurodex.app.ui.components.MultiplierBadge
import com.kurodex.app.ui.components.PokemonSprite
import com.kurodex.app.ui.components.SectionPanel
import com.kurodex.app.ui.components.StatBarRow
import com.kurodex.app.ui.components.TypeBadge
import com.kurodex.app.ui.theme.CarbonBg
import com.kurodex.app.ui.theme.CarbonBorder
import com.kurodex.app.ui.theme.CarbonCard
import com.kurodex.app.ui.theme.CarbonCardElevated
import com.kurodex.app.ui.theme.CarbonSurface
import com.kurodex.app.ui.theme.CrimsonAccent
import com.kurodex.app.ui.theme.CrimsonDarkBg
import com.kurodex.app.ui.theme.StatusAmber
import com.kurodex.app.ui.theme.StatusGold
import com.kurodex.app.ui.theme.StatusGreen
import com.kurodex.app.ui.theme.TextMuted
import com.kurodex.app.ui.theme.TextPrimary
import com.kurodex.app.ui.theme.TextSecondary

@Composable
fun PokedexScreen(
    state: KuroDexUiState,
    viewModel: KuroDexViewModel,
    contentPadding: PaddingValues,
) {
    val s = state.strings
    val detail = state.detail
    if (detail != null) {
        BackHandler { viewModel.closePokemonDetail() }
        PokemonDetailScreen(
            detail = detail,
            strings = s,
            isGlobalContext = state.activeGame.isGlobalCatalog,
            spriteLoader = viewModel.spriteLoader,
            contentPadding = contentPadding,
            onBack = viewModel::closePokemonDetail,
            onToggleShiny = viewModel::toggleDetailShiny,
            onSelectAbility = viewModel::selectDetailAbility,
            onSelectForm = { form ->
                viewModel.openPokemonDetail(
                    formId = form.formId,
                    overrideGameId = if (state.activeGame.isGlobalCatalog) null else detail.effectiveGame.id,
                    keepShiny = detail.shiny,
                )
            },
            onSelectGeneration = { gen ->
                viewModel.openPokemonDetail(
                    formId = detail.pokemon.formId,
                    overrideGameId = gen.id,
                    keepShiny = detail.shiny,
                )
            },
            onSelectEvolutionStage = { stage ->
                viewModel.openPokemonDetail(
                    formId = stage.defaultFormId,
                    overrideGameId = if (state.activeGame.isGlobalCatalog) null else detail.effectiveGame.id,
                    keepShiny = detail.shiny,
                )
            },
            onToggleCaught = { viewModel.toggleDetailCaught(shinyOnly = false) },
            onToggleShinyCaught = { viewModel.toggleDetailCaught(shinyOnly = true) },
        )
        return
    }

    var showGenSheet by remember { mutableStateOf(false) }
    var showFilterSheet by remember { mutableStateOf(false) }
    var showLangSheet by remember { mutableStateOf(false) }

    // Progressive pagination: start with 40 items and auto-expand +40 as the user scrolls near the bottom.
    // Keeps low-end Android devices snappy with fewer active items in memory.
    val gridState = rememberLazyGridState()
    var visibleLimit by remember(state.catalog) { mutableIntStateOf(40) }
    val visibleCatalog = remember(state.catalog, visibleLimit) {
        if (state.catalog.size <= visibleLimit) state.catalog else state.catalog.take(visibleLimit)
    }
    val shouldLoadMore by remember(state.catalog.size, visibleLimit) {
        derivedStateOf {
            val lastVisible = gridState.layoutInfo.visibleItemsInfo.lastOrNull()?.index ?: 0
            visibleLimit < state.catalog.size && lastVisible >= visibleLimit - 10
        }
    }
    LaunchedEffect(shouldLoadMore) {
        if (shouldLoadMore) {
            visibleLimit = (visibleLimit + 40).coerceAtMost(state.catalog.size)
        }
    }

    val activeFilterCount = listOfNotNull(
        state.filterType1Id,
        state.filterType2Id,
        state.filterRarity.takeIf { it != "all" },
        state.filterCaught.takeIf { it != "all" },
        state.filterForm.takeIf { it != "default" },
    ).size

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(CarbonBg)
            .padding(top = contentPadding.calculateTopPadding()),
    ) {
        // Branded KuroDex Header + Generation Selector
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp, vertical = 10.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Image(
                painter = painterResource(id = R.drawable.kurodex_logo),
                contentDescription = "KuroDex",
                modifier = Modifier
                    .size(34.dp)
                    .clip(RoundedCornerShape(8.dp)),
            )
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = "KuroDex",
                    style = MaterialTheme.typography.titleLarge,
                    color = TextPrimary,
                )
                Text(
                    text = "${state.catalog.size} Pokémon · ${state.activeGame.regionTitle}",
                    style = MaterialTheme.typography.bodySmall,
                    color = TextSecondary,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
            // Compact Language Button (Auto / ES / PT-BR / EN)
            Surface(
                shape = RoundedCornerShape(10.dp),
                color = CarbonCard,
                border = BorderStroke(1.dp, CarbonBorder),
                modifier = Modifier
                    .clip(RoundedCornerShape(10.dp))
                    .clickable { showLangSheet = true },
            ) {
                Row(
                    modifier = Modifier.padding(horizontal = 8.dp, vertical = 7.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(3.dp),
                ) {
                    Icon(
                        Icons.Rounded.Language,
                        contentDescription = s.langTitle,
                        tint = TextSecondary,
                        modifier = Modifier.size(16.dp),
                    )
                    Text(
                        text = s.langShortBadge,
                        style = MaterialTheme.typography.labelMedium,
                        fontWeight = FontWeight.Bold,
                        color = TextPrimary,
                    )
                }
            }
            Surface(
                shape = RoundedCornerShape(10.dp),
                color = CarbonCard,
                border = BorderStroke(1.dp, CrimsonAccent.copy(alpha = 0.7f)),
                modifier = Modifier
                    .clip(RoundedCornerShape(10.dp))
                    .clickable { showGenSheet = true },
            ) {
                Row(
                    modifier = Modifier.padding(horizontal = 10.dp, vertical = 7.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(4.dp),
                ) {
                    Text(
                        text = if (state.activeGame.isGlobalCatalog) s.globalShort else state.activeGame.shortName,
                        style = MaterialTheme.typography.labelLarge,
                        color = TextPrimary,
                    )
                    Icon(
                        Icons.Rounded.KeyboardArrowDown,
                        contentDescription = s.historicalContextTitle,
                        tint = CrimsonAccent,
                        modifier = Modifier.size(18.dp),
                    )
                }
            }
        }

        // Search + Filter Button
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp)
                .padding(bottom = 10.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            KuroSearchField(
                value = state.searchQuery,
                onValueChange = viewModel::updateSearch,
                placeholder = s.searchPokedexHint,
                modifier = Modifier.weight(1f),
            )
            Surface(
                shape = RoundedCornerShape(12.dp),
                color = if (activeFilterCount > 0) CrimsonDarkBg else CarbonCard,
                border = BorderStroke(1.dp, if (activeFilterCount > 0) CrimsonAccent else CarbonBorder),
                modifier = Modifier
                    .size(54.dp)
                    .clip(RoundedCornerShape(12.dp))
                    .clickable { showFilterSheet = true },
            ) {
                Box(contentAlignment = Alignment.Center) {
                    Icon(
                        Icons.Rounded.FilterList,
                        contentDescription = "Filtros",
                        tint = if (activeFilterCount > 0) CrimsonAccent else TextPrimary,
                    )
                    if (activeFilterCount > 0) {
                        Box(
                            modifier = Modifier
                                .align(Alignment.TopEnd)
                                .padding(6.dp)
                                .size(16.dp)
                                .clip(CircleShape)
                                .background(CrimsonAccent),
                            contentAlignment = Alignment.Center,
                        ) {
                            Text(
                                text = activeFilterCount.toString(),
                                style = MaterialTheme.typography.labelSmall,
                                color = Color.White,
                            )
                        }
                    }
                }
            }
        }

        // Quick Form Filter Bar (Base / Todas / Regionales / Megas / Gigamax / Especiales)
        LazyRow(
            modifier = Modifier
                .fillMaxWidth()
                .padding(bottom = 8.dp),
            contentPadding = PaddingValues(horizontal = 16.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            val formOptions = listOf(
                "default" to s.formBase,
                "all" to s.formAll,
                "regional" to s.formRegional,
                "mega" to s.formMega,
                "gmax" to s.formGmax,
                "special" to s.formSpecial,
            )
            items(formOptions) { (key, label) ->
                KuroFilterChip(
                    selected = state.filterForm == key,
                    label = label,
                    onClick = { viewModel.updateFormFilter(key) },
                )
            }
        }

        // Catalog Grid (2 spacious columns on phones = ~50% fewer simultaneous sprites for low-end smoothness)
        if (state.catalog.isEmpty()) {
            Box(
                modifier = Modifier.fillMaxSize().padding(24.dp),
                contentAlignment = Alignment.Center,
            ) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(s.noPokemonFound, style = MaterialTheme.typography.titleMedium)
                    Spacer(Modifier.height(6.dp))
                    TextButton(onClick = viewModel::clearCatalogFilters) {
                        Text(s.clearFilters, color = CrimsonAccent)
                    }
                }
            }
        } else {
            LazyVerticalGrid(
                state = gridState,
                columns = GridCells.Adaptive(minSize = 148.dp),
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(
                    start = 12.dp,
                    end = 12.dp,
                    top = 2.dp,
                    bottom = contentPadding.calculateBottomPadding() + 16.dp,
                ),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                items(
                    items = visibleCatalog,
                    key = { it.formId },
                    contentType = { "pokemon_card" },
                ) { mon ->
                    PokemonGridCard(
                        pokemon = mon,
                        spriteLoader = viewModel.spriteLoader,
                        onClick = { viewModel.openPokemonDetail(mon.formId) },
                    )
                }
            }
        }
    }

    if (showLangSheet) {
        LanguagePickerSheet(
            selectedPref = state.languagePref,
            activeLang = state.activeLanguage,
            strings = s,
            onSelect = viewModel::setLanguage,
            onDismiss = { showLangSheet = false },
        )
    }

    if (showGenSheet) {
        GenerationPickerSheet(
            generations = state.generations,
            selectedId = state.activeGame.id,
            title = s.historicalContextTitle,
            searchHint = s.genSearchHint,
            globalSub = s.genGlobalSub,
            upToPrefix = s.genUpToPrefix,
            activeLabel = s.activeTag,
            onSelect = viewModel::selectGameContext,
            onDismiss = { showGenSheet = false },
        )
    }

    if (showFilterSheet) {
        CatalogFiltersSheet(
            strings = s,
            types = state.activeTypes,
            type1Id = state.filterType1Id,
            type2Id = state.filterType2Id,
            rarity = state.filterRarity,
            caught = state.filterCaught,
            formFilter = state.filterForm,
            onType1Change = viewModel::updateType1Filter,
            onType2Change = viewModel::updateType2Filter,
            onRarityChange = viewModel::updateRarityFilter,
            onCaughtChange = viewModel::updateCaughtFilter,
            onFormFilterChange = viewModel::updateFormFilter,
            onClearAll = viewModel::clearCatalogFilters,
            onDismiss = { showFilterSheet = false },
        )
    }
}

@Composable
private fun PokemonGridCard(
    pokemon: PokemonForm,
    spriteLoader: SpriteLoader,
    onClick: () -> Unit,
) {
    Surface(
        shape = RoundedCornerShape(12.dp),
        color = CarbonSurface,
        border = BorderStroke(1.dp, if (pokemon.caught) StatusGreen.copy(alpha = 0.45f) else CarbonBorder),
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .clickable(onClick = onClick),
    ) {
        Column(
            modifier = Modifier.padding(8.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    text = pokemon.dexNumberStr,
                    style = MaterialTheme.typography.labelSmall,
                    color = TextMuted,
                )
                Row(
                    horizontalArrangement = Arrangement.spacedBy(3.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    if (!pokemon.isDefault) {
                        FormCategoryBadge(pokemon.formCategory)
                    }
                    if (pokemon.shinyCaught) {
                        Icon(
                            Icons.Rounded.Star,
                            contentDescription = "Shiny capturado",
                            tint = StatusGold,
                            modifier = Modifier.size(13.dp),
                        )
                    } else if (pokemon.caught) {
                        Icon(
                            Icons.Rounded.CatchingPokemon,
                            contentDescription = "Capturado",
                            tint = StatusGreen,
                            modifier = Modifier.size(13.dp),
                        )
                    }
                }
            }
            PokemonSprite(
                spriteLoader = spriteLoader,
                spritePath = pokemon.spritePath,
                shinyPath = pokemon.shinyPath,
                speciesId = pokemon.speciesId,
                formId = pokemon.formId,
                shiny = pokemon.shinyCaught,
                contentDescription = pokemon.displayName,
                size = 68.dp,
            )
            Text(
                text = pokemon.displayName,
                style = MaterialTheme.typography.labelLarge,
                color = TextPrimary,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            Spacer(Modifier.height(4.dp))
            Row(
                horizontalArrangement = Arrangement.spacedBy(4.dp, Alignment.CenterHorizontally),
                modifier = Modifier.fillMaxWidth(),
            ) {
                TypeBadge(pokemon.type1, compact = true)
                pokemon.type2?.let { TypeBadge(it, compact = true) }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
private fun CatalogFiltersSheet(
    strings: KuroUiStrings,
    types: List<TypeInfo>,
    type1Id: Int?,
    type2Id: Int?,
    rarity: String,
    caught: String,
    formFilter: String,
    onType1Change: (Int?) -> Unit,
    onType2Change: (Int?) -> Unit,
    onRarityChange: (String) -> Unit,
    onCaughtChange: (String) -> Unit,
    onFormFilterChange: (String) -> Unit,
    onClearAll: () -> Unit,
    onDismiss: () -> Unit,
) {
    ModalBottomSheet(
        onDismissRequest = onDismiss,
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
        containerColor = CarbonSurface,
        contentColor = TextPrimary,
    ) {
        LazyColumn(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp),
            contentPadding = PaddingValues(bottom = 28.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(strings.catalogFiltersTitle, style = MaterialTheme.typography.titleLarge)
                    TextButton(onClick = onClearAll) {
                        Text(strings.reset, color = CrimsonAccent)
                    }
                }
            }
            item {
                Text(strings.rarityLabel, style = MaterialTheme.typography.labelLarge, color = TextSecondary)
                Spacer(Modifier.height(6.dp))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    listOf(
                        "all" to strings.rarityAll,
                        "common" to strings.rarityCommon,
                        "legendary" to strings.rarityLegendary,
                        "mythical" to strings.rarityMythical,
                        "paradox" to strings.rarityParadox,
                    ).forEach { (key, label) ->
                        KuroFilterChip(selected = rarity == key, label = label) { onRarityChange(key) }
                    }
                }
            }
            item {
                Text(strings.formsSectionTitle, style = MaterialTheme.typography.labelLarge, color = TextSecondary)
                Spacer(Modifier.height(6.dp))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    listOf(
                        "default" to strings.formsBaseOnly,
                        "all" to strings.formsAllCount,
                        "regional" to strings.formRegional,
                        "mega" to strings.formsMegaPrimal,
                        "gmax" to strings.formGmax,
                        "special" to strings.formSpecial,
                    ).forEach { (key, label) ->
                        KuroFilterChip(selected = formFilter == key, label = label) { onFormFilterChange(key) }
                    }
                }
            }
            item {
                Text(strings.captureStatusTitle, style = MaterialTheme.typography.labelLarge, color = TextSecondary)
                Spacer(Modifier.height(6.dp))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    listOf(
                        "all" to strings.allLabel,
                        "caught" to strings.caughtLabel,
                        "missing" to strings.missingLabel,
                        "shiny" to strings.shinyLabel,
                    ).forEach { (key, label) ->
                        KuroFilterChip(selected = caught == key, label = label) { onCaughtChange(key) }
                    }
                }
            }
            item {
                Text(strings.type1Label, style = MaterialTheme.typography.labelLarge, color = TextSecondary)
                Spacer(Modifier.height(6.dp))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    KuroFilterChip(selected = type1Id == null, label = strings.anyLabel) { onType1Change(null) }
                    types.forEach { t ->
                        KuroFilterChip(selected = type1Id == t.id, label = t.name) {
                            onType1Change(if (type1Id == t.id) null else t.id)
                        }
                    }
                }
            }
            item {
                Text(strings.type2Label, style = MaterialTheme.typography.labelLarge, color = TextSecondary)
                Spacer(Modifier.height(6.dp))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    KuroFilterChip(selected = type2Id == null, label = strings.anyLabel) { onType2Change(null) }
                    types.forEach { t ->
                        KuroFilterChip(selected = type2Id == t.id, label = t.name) {
                            onType2Change(if (type2Id == t.id) null else t.id)
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun KuroFilterChip(
    selected: Boolean,
    label: String,
    onClick: () -> Unit,
) {
    FilterChip(
        selected = selected,
        onClick = onClick,
        label = { Text(label, maxLines = 1) },
        colors = FilterChipDefaults.filterChipColors(
            containerColor = CarbonCard,
            labelColor = TextSecondary,
            selectedContainerColor = CrimsonAccent,
            selectedLabelColor = Color.White,
        ),
        border = FilterChipDefaults.filterChipBorder(
            enabled = true,
            selected = selected,
            borderColor = CarbonBorder,
            selectedBorderColor = CrimsonAccent,
        ),
    )
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
private fun PokemonDetailScreen(
    detail: PokemonDetailState,
    strings: KuroUiStrings,
    isGlobalContext: Boolean,
    spriteLoader: SpriteLoader,
    contentPadding: PaddingValues,
    onBack: () -> Unit,
    onToggleShiny: () -> Unit,
    onSelectAbility: (com.kurodex.app.domain.model.AbilityInfo?) -> Unit,
    onSelectForm: (PokemonForm) -> Unit,
    onSelectGeneration: (GameContext) -> Unit,
    onSelectEvolutionStage: (com.kurodex.app.domain.model.EvolutionStage) -> Unit,
    onToggleCaught: () -> Unit,
    onToggleShinyCaught: () -> Unit,
) {
    val mon = detail.pokemon
    var learnMethodFilter by remember { mutableStateOf("all") }
    var showPerMonGenSheet by remember { mutableStateOf(false) }

    val filteredLearnset = remember(detail.learnset, learnMethodFilter) {
        if (learnMethodFilter == "all") detail.learnset
        else detail.learnset.filter { it.method == learnMethodFilter }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(CarbonBg),
    ) {
        TopAppBar(
            title = {
                Column {
                    Text(
                        text = mon.labeledName,
                        style = MaterialTheme.typography.titleMedium,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                    Text(
                        text = "${detail.effectiveGame.shortName} · ${mon.genus.ifBlank { mon.rarityLabel }}",
                        style = MaterialTheme.typography.bodySmall,
                        color = TextSecondary,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
            },
            navigationIcon = {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Rounded.ArrowBack, contentDescription = "Volver al catálogo", tint = TextPrimary)
                }
            },
            actions = {
                IconButton(onClick = onToggleShiny) {
                    Icon(
                        Icons.Rounded.AutoAwesome,
                        contentDescription = "Alternar Shiny",
                        tint = if (detail.shiny) StatusGold else TextSecondary,
                    )
                }
                IconButton(onClick = onToggleCaught) {
                    Icon(
                        Icons.Rounded.CatchingPokemon,
                        contentDescription = "Capturado",
                        tint = if (mon.caught) StatusGreen else TextSecondary,
                    )
                }
            },
            colors = TopAppBarDefaults.topAppBarColors(
                containerColor = CarbonSurface,
                titleContentColor = TextPrimary,
            ),
        )

        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(
                start = 14.dp,
                end = 14.dp,
                top = 12.dp,
                bottom = contentPadding.calculateBottomPadding() + 24.dp,
            ),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            // Hero Card
            item {
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = CarbonSurface,
                    border = BorderStroke(1.dp, CarbonBorder),
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                    ) {
                        PokemonSprite(
                            spriteLoader = spriteLoader,
                            spritePath = mon.spritePath,
                            shinyPath = mon.shinyPath,
                            speciesId = mon.speciesId,
                            formId = mon.formId,
                            shiny = detail.shiny,
                            contentDescription = mon.displayName,
                            size = 140.dp,
                            animateTransition = true,
                        )
                        Spacer(Modifier.height(8.dp))
                        // Prominent Normal / Shiny Visual Toggle
                        Surface(
                            shape = RoundedCornerShape(20.dp),
                            color = CarbonCard,
                            border = BorderStroke(1.dp, if (detail.shiny) StatusGold else CarbonBorder),
                        ) {
                            Row(
                                modifier = Modifier.padding(3.dp),
                                horizontalArrangement = Arrangement.spacedBy(4.dp),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                Surface(
                                    shape = RoundedCornerShape(16.dp),
                                    color = if (!detail.shiny) CrimsonAccent else Color.Transparent,
                                    modifier = Modifier
                                        .clip(RoundedCornerShape(16.dp))
                                        .clickable { if (detail.shiny) onToggleShiny() },
                                ) {
                                    Text(
                                        text = strings.normalLabel,
                                        style = MaterialTheme.typography.labelMedium,
                                        fontWeight = FontWeight.SemiBold,
                                        color = if (!detail.shiny) Color.White else TextSecondary,
                                        modifier = Modifier.padding(horizontal = 14.dp, vertical = 5.dp),
                                    )
                                }
                                Surface(
                                    shape = RoundedCornerShape(16.dp),
                                    color = if (detail.shiny) StatusGold else Color.Transparent,
                                    modifier = Modifier
                                        .clip(RoundedCornerShape(16.dp))
                                        .clickable { if (!detail.shiny) onToggleShiny() },
                                ) {
                                    Row(
                                        modifier = Modifier.padding(horizontal = 14.dp, vertical = 5.dp),
                                        verticalAlignment = Alignment.CenterVertically,
                                        horizontalArrangement = Arrangement.spacedBy(4.dp),
                                    ) {
                                        Icon(
                                            Icons.Rounded.AutoAwesome,
                                            contentDescription = null,
                                            tint = if (detail.shiny) CarbonBg else StatusGold,
                                            modifier = Modifier.size(14.dp),
                                        )
                                        Text(
                                            text = strings.shinyLabel,
                                            style = MaterialTheme.typography.labelMedium,
                                            fontWeight = FontWeight.Bold,
                                            color = if (detail.shiny) CarbonBg else TextSecondary,
                                        )
                                    }
                                }
                            }
                        }
                        Spacer(Modifier.height(8.dp))
                        Row(
                            horizontalArrangement = Arrangement.spacedBy(8.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            TypeBadge(mon.type1)
                            mon.type2?.let { TypeBadge(it) }
                            if (!mon.isDefault) {
                                FormCategoryBadge(mon.formCategory)
                            }
                        }
                        if (detail.forms.size <= 1) {
                            Spacer(Modifier.height(6.dp))
                            Text(
                                text = "${strings.singleFormSuffix} (${detail.effectiveGame.shortName})",
                                style = MaterialTheme.typography.labelSmall,
                                color = TextMuted,
                            )
                        } else {
                            Spacer(Modifier.height(10.dp))
                            LazyRow(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally),
                            ) {
                                items(detail.forms, key = { it.formId }) { form ->
                                    KuroFilterChip(
                                        selected = form.formId == mon.formId,
                                        label = form.formName,
                                        onClick = { onSelectForm(form) },
                                    )
                                }
                            }
                        }
                        if (mon.flavorText.isNotBlank()) {
                            Spacer(Modifier.height(10.dp))
                            Text(
                                text = mon.flavorText,
                                style = MaterialTheme.typography.bodyMedium,
                                color = TextSecondary,
                            )
                        }
                        Spacer(Modifier.height(10.dp))
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceEvenly,
                        ) {
                            MiniMeta(strings.heightLabel, "%.1f m".format(mon.heightM))
                            MiniMeta(strings.weightLabel, "%.1f kg".format(mon.weightKg))
                            MiniMeta(strings.catchRateLabel, mon.captureRate.toString())
                            MiniMeta(strings.genderLabel, if (mon.genderRate < 0) "—" else mon.genderDisplay.substringBefore(" "))
                        }

                        // Per-Pokémon Generation Switcher in Global mode
                        if (isGlobalContext && detail.availableGenerations.size > 1) {
                            Spacer(Modifier.height(12.dp))
                            Surface(
                                shape = RoundedCornerShape(10.dp),
                                color = CarbonCard,
                                border = BorderStroke(1.dp, CrimsonAccent.copy(alpha = 0.6f)),
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clip(RoundedCornerShape(10.dp))
                                    .clickable { showPerMonGenSheet = true },
                            ) {
                                Row(
                                    modifier = Modifier.padding(horizontal = 12.dp, vertical = 9.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.SpaceBetween,
                                ) {
                                    Text(
                                        text = "${strings.historicalDataPrefix}: ${detail.effectiveGame.name}",
                                        style = MaterialTheme.typography.labelLarge,
                                        color = TextPrimary,
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                        modifier = Modifier.weight(1f),
                                    )
                                    Icon(Icons.Rounded.KeyboardArrowDown, contentDescription = null, tint = CrimsonAccent)
                                }
                            }
                        }

                        // Quick Capture + Shiny Pills
                        Spacer(Modifier.height(10.dp))
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.spacedBy(8.dp),
                        ) {
                            Surface(
                                shape = RoundedCornerShape(10.dp),
                                color = if (mon.caught) Color(0xFF13261C) else CarbonCard,
                                border = BorderStroke(1.dp, if (mon.caught) StatusGreen else CarbonBorder),
                                modifier = Modifier
                                    .weight(1f)
                                    .clip(RoundedCornerShape(10.dp))
                                    .clickable(onClick = onToggleCaught),
                            ) {
                                Row(
                                    modifier = Modifier.padding(vertical = 8.dp),
                                    horizontalArrangement = Arrangement.Center,
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    Icon(Icons.Rounded.CatchingPokemon, null, tint = if (mon.caught) StatusGreen else TextSecondary, modifier = Modifier.size(16.dp))
                                    Spacer(Modifier.width(6.dp))
                                    Text(if (mon.caught) strings.caughtLabel else strings.markCaught, style = MaterialTheme.typography.labelMedium, color = if (mon.caught) StatusGreen else TextPrimary)
                                }
                            }
                            Surface(
                                shape = RoundedCornerShape(10.dp),
                                color = if (mon.shinyCaught) Color(0xFF2B2410) else CarbonCard,
                                border = BorderStroke(1.dp, if (mon.shinyCaught) StatusGold else CarbonBorder),
                                modifier = Modifier
                                    .weight(1f)
                                    .clip(RoundedCornerShape(10.dp))
                                    .clickable(onClick = onToggleShinyCaught),
                            ) {
                                Row(
                                    modifier = Modifier.padding(vertical = 8.dp),
                                    horizontalArrangement = Arrangement.Center,
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    Icon(Icons.Rounded.Star, null, tint = if (mon.shinyCaught) StatusGold else TextSecondary, modifier = Modifier.size(16.dp))
                                    Spacer(Modifier.width(6.dp))
                                    Text(if (mon.shinyCaught) "${strings.shinyLabel} ✓" else strings.markShiny, style = MaterialTheme.typography.labelMedium, color = if (mon.shinyCaught) StatusGold else TextPrimary)
                                }
                            }
                        }
                    }
                }
            }

            // Base Stats
            item {
                SectionPanel(
                    title = strings.baseStatsTitle,
                    trailing = {
                        Text(
                            text = "Total ${mon.bst}",
                            style = MaterialTheme.typography.labelLarge,
                            color = CrimsonAccent,
                        )
                    },
                ) {
                    Column(verticalArrangement = Arrangement.spacedBy(7.dp)) {
                        StatBarRow(strings.statHp, mon.hp)
                        StatBarRow(strings.statAtk, mon.atk)
                        StatBarRow(strings.statDef, mon.defense)
                        StatBarRow(strings.statSpa, mon.spa)
                        StatBarRow(strings.statSpd, mon.spd)
                        StatBarRow(strings.statSpe, mon.spe)
                    }
                }
            }

            // Abilities + Interactive Defensive Profile
            item {
                SectionPanel("${strings.abilitiesDefenseTitle} (${detail.effectiveGame.shortName})") {
                    if (detail.effectiveGame.hasAbilities && mon.allAbilities.isNotEmpty()) {
                        Text(
                            text = strings.tapAbilityHint,
                            style = MaterialTheme.typography.bodySmall,
                            color = TextSecondary,
                        )
                        Spacer(Modifier.height(8.dp))
                        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            mon.allAbilities.forEach { (ab, isHidden) ->
                                ClickableAbilityCard(
                                    ability = ab,
                                    isHidden = isHidden,
                                    selected = detail.selectedAbility?.id == ab.id,
                                    onClick = { onSelectAbility(ab) },
                                    primaryLabel = strings.abilityPrimary,
                                    hiddenLabel = strings.abilityHidden,
                                    activeLabel = strings.activeTag,
                                )
                            }
                        }
                        HorizontalDivider(modifier = Modifier.padding(vertical = 10.dp), color = CarbonBorder)
                    }

                    val dp = detail.defensiveProfile
                    if (dp.weaknesses.isNotEmpty()) {
                        Text(strings.weaknessesLabel, style = MaterialTheme.typography.labelMedium, color = CrimsonAccent)
                        Spacer(Modifier.height(6.dp))
                        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            dp.weaknesses.forEach { (t, m) -> MultiplierBadge(t, m) }
                        }
                        Spacer(Modifier.height(10.dp))
                    }
                    if (dp.immunities.isNotEmpty()) {
                        Text(strings.immunitiesLabel, style = MaterialTheme.typography.labelMedium, color = Color(0xFF60A5FA))
                        Spacer(Modifier.height(6.dp))
                        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            dp.immunities.forEach { t -> MultiplierBadge(t, 0.0) }
                        }
                        Spacer(Modifier.height(10.dp))
                    }
                    if (dp.resistances.isNotEmpty()) {
                        Text(strings.resistancesLabel, style = MaterialTheme.typography.labelMedium, color = StatusGreen)
                        Spacer(Modifier.height(6.dp))
                        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            dp.resistances.forEach { (t, m) -> MultiplierBadge(t, m) }
                        }
                    }
                }
            }

            // Evolution Chain
            if (detail.evolutionChain.size > 1) {
                item {
                    SectionPanel(strings.evolutionChainTitle) {
                        EvolutionTreeSection(
                            stages = detail.evolutionChain,
                            currentFormId = mon.formId,
                            shiny = detail.shiny,
                            spriteLoader = spriteLoader,
                            onStageClick = onSelectEvolutionStage,
                            branchedFmt = strings.evoBranchedFmt,
                        )
                    }
                }
            }

            // Encounters
            if (detail.encounters.isNotEmpty()) {
                item {
                    SectionPanel("${strings.encountersTitle} (${detail.encounters.size})") {
                        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            detail.encounters.take(25).forEach { enc ->
                                Surface(
                                    shape = RoundedCornerShape(8.dp),
                                    color = CarbonCard,
                                    modifier = Modifier.fillMaxWidth(),
                                ) {
                                    Row(
                                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 8.dp),
                                        verticalAlignment = Alignment.CenterVertically,
                                    ) {
                                        Icon(Icons.Rounded.LocationOn, null, tint = CrimsonAccent, modifier = Modifier.size(16.dp))
                                        Spacer(Modifier.width(8.dp))
                                        Column(modifier = Modifier.weight(1f)) {
                                            Text(enc.locationName, style = MaterialTheme.typography.labelLarge, color = TextPrimary)
                                            Text("${enc.method} · ${enc.levelRangeDisplay}", style = MaterialTheme.typography.bodySmall, color = TextSecondary)
                                        }
                                        Text("${enc.chance}%", style = MaterialTheme.typography.labelLarge, color = StatusAmber)
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // Learnset
            item {
                SectionPanel(
                    title = "${strings.movesTitle} (${filteredLearnset.size})",
                ) {
                    LazyRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        val methods = listOf(
                            "all" to strings.allLabel,
                            "level-up" to strings.methodLevel,
                            "machine" to strings.methodMachine,
                            "tutor" to strings.methodTutor,
                            "egg" to strings.methodEgg,
                        )
                        items(methods) { (key, label) ->
                            KuroFilterChip(selected = learnMethodFilter == key, label = label) {
                                learnMethodFilter = key
                            }
                        }
                    }
                    Spacer(Modifier.height(10.dp))
                    if (filteredLearnset.isEmpty()) {
                        Text(strings.noMovesRecorded, style = MaterialTheme.typography.bodyMedium)
                    } else {
                        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            filteredLearnset.take(80).forEach { entry ->
                                val mv = entry.move
                                Surface(
                                    shape = RoundedCornerShape(8.dp),
                                    color = CarbonCard,
                                    modifier = Modifier.fillMaxWidth(),
                                ) {
                                    Row(
                                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 8.dp),
                                        verticalAlignment = Alignment.CenterVertically,
                                    ) {
                                        Text(
                                            text = KuroI18n.localizeLevelDisplay(entry.method, entry.level, strings.langCode),
                                            style = MaterialTheme.typography.labelSmall,
                                            color = StatusAmber,
                                            modifier = Modifier.width(50.dp),
                                        )
                                        Column(modifier = Modifier.weight(1f)) {
                                            Text(mv.name, style = MaterialTheme.typography.labelLarge, color = TextPrimary)
                                            Text(
                                                text = "${KuroI18n.localizeMoveCategory(mv.category, strings.langCode)} · ${strings.powShort}: ${mv.power ?: "—"} · ${strings.accShort}: ${mv.accuracy ?: "—"}%",
                                                style = MaterialTheme.typography.bodySmall,
                                                color = TextSecondary,
                                            )
                                        }
                                        TypeBadge(mv.typeInfo, compact = true)
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if (showPerMonGenSheet) {
        GenerationPickerSheet(
            generations = detail.availableGenerations,
            selectedId = detail.effectiveGame.id,
            title = "${strings.genForPokemonPrefix} ${mon.name}",
            searchHint = strings.genSearchHint,
            globalSub = strings.genGlobalSub,
            upToPrefix = strings.genUpToPrefix,
            activeLabel = strings.activeTag,
            onSelect = onSelectGeneration,
            onDismiss = { showPerMonGenSheet = false },
        )
    }
}

@Composable
private fun MiniMeta(label: String, value: String) {
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Text(label, style = MaterialTheme.typography.labelSmall, color = TextMuted)
        Text(value, style = MaterialTheme.typography.labelLarge, color = TextPrimary)
    }
}
