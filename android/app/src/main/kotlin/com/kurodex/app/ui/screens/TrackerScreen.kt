package com.kurodex.app.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Add
import androidx.compose.material.icons.rounded.CatchingPokemon
import androidx.compose.material.icons.rounded.Delete
import androidx.compose.material.icons.rounded.Edit
import androidx.compose.material.icons.rounded.Groups
import androidx.compose.material.icons.rounded.KeyboardArrowDown
import androidx.compose.material.icons.rounded.Star
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kurodex.app.data.ALL_GAMES_ID
import com.kurodex.app.data.normalizeSearch
import com.kurodex.app.domain.i18n.KuroI18n
import com.kurodex.app.domain.i18n.KuroUiStrings
import com.kurodex.app.domain.model.MoveInfo
import com.kurodex.app.domain.model.NatureInfo
import com.kurodex.app.domain.model.PokemonForm
import com.kurodex.app.ui.KuroDexUiState
import com.kurodex.app.ui.KuroDexViewModel
import com.kurodex.app.ui.components.DsPokemonListRow
import com.kurodex.app.ui.components.KuroSearchField
import com.kurodex.app.ui.components.TypeBadge
import com.kurodex.app.ui.theme.CarbonBg
import com.kurodex.app.ui.theme.CarbonBorder
import com.kurodex.app.ui.theme.CarbonCard
import com.kurodex.app.ui.theme.CarbonSurface
import com.kurodex.app.ui.theme.CrimsonAccent
import com.kurodex.app.ui.theme.CrimsonDarkBg
import com.kurodex.app.ui.theme.StatusGold
import com.kurodex.app.ui.theme.StatusGreen
import com.kurodex.app.ui.theme.TextMuted
import com.kurodex.app.ui.theme.TextPrimary
import com.kurodex.app.ui.theme.TextSecondary

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TrackerScreen(
    state: KuroDexUiState,
    viewModel: KuroDexViewModel,
    contentPadding: PaddingValues,
) {
    var showProfileSheet by remember { mutableStateOf(false) }
    var showCreateProfileDialog by remember { mutableStateOf(false) }
    var showRenameDialog by remember { mutableStateOf(false) }

    val s = state.strings
    val activeProfile = state.activeProfile
    val summary = state.trackerSummary
    val pct = if (summary.total > 0) summary.caught.toFloat() / summary.total.toFloat() else 0f

    // Progressive pagination (40 items initially, +40 near bottom) for low-end smoothness
    val listState = rememberLazyListState()
    var visibleLimit by remember(state.trackerList) { mutableIntStateOf(40) }
    val visibleTracker = remember(state.trackerList, visibleLimit) {
        if (state.trackerList.size <= visibleLimit) state.trackerList else state.trackerList.take(visibleLimit)
    }
    val shouldLoadMore by remember(state.trackerList.size, visibleLimit) {
        derivedStateOf {
            val lastVisible = listState.layoutInfo.visibleItemsInfo.lastOrNull()?.index ?: 0
            visibleLimit < state.trackerList.size && lastVisible >= visibleLimit - 10
        }
    }
    LaunchedEffect(shouldLoadMore) {
        if (shouldLoadMore) {
            visibleLimit = (visibleLimit + 40).coerceAtMost(state.trackerList.size)
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(CarbonBg)
            .padding(top = contentPadding.calculateTopPadding()),
    ) {
        // Profile Header + Progress Summary
        Surface(
            color = CarbonSurface,
            border = BorderStroke(1.dp, CarbonBorder),
            shape = RoundedCornerShape(14.dp),
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 14.dp, vertical = 10.dp),
        ) {
            Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween,
                ) {
                    Row(
                        modifier = Modifier
                            .weight(1f)
                            .clip(RoundedCornerShape(8.dp))
                            .clickable { showProfileSheet = true }
                            .padding(vertical = 2.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text(s.trackerTitle, style = MaterialTheme.typography.labelSmall, color = TextMuted)
                            Text(
                                text = activeProfile?.name ?: "Mi Partida Principal",
                                style = MaterialTheme.typography.titleMedium,
                                color = TextPrimary,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                            )
                        }
                        Icon(Icons.Rounded.KeyboardArrowDown, contentDescription = "Cambiar partida", tint = CrimsonAccent)
                    }
                    IconButton(onClick = { showCreateProfileDialog = true }) {
                        Icon(Icons.Rounded.Add, contentDescription = "Nueva partida", tint = CrimsonAccent)
                    }
                    IconButton(onClick = { showRenameDialog = true }) {
                        Icon(Icons.Rounded.Edit, contentDescription = "Renombrar", tint = TextSecondary)
                    }
                }

                LinearProgressIndicator(
                    progress = { pct },
                    color = StatusGreen,
                    trackColor = CarbonBg,
                    modifier = Modifier.fillMaxWidth().height(7.dp).clip(RoundedCornerShape(4.dp)),
                )
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                ) {
                    Text("${s.caughtLabel}: ${summary.caught}/${summary.total}", style = MaterialTheme.typography.labelMedium, color = StatusGreen)
                    Text("${s.shinyLabel}: ${summary.shiny}", style = MaterialTheme.typography.labelMedium, color = StatusGold)
                    Text("${s.missingLabel}: ${summary.missing}", style = MaterialTheme.typography.labelMedium, color = TextSecondary)
                }
            }
        }

        // Search & Filter chips
        Column(
            modifier = Modifier.padding(horizontal = 14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            KuroSearchField(
                value = state.trackerSearch,
                onValueChange = viewModel::updateTrackerSearch,
                placeholder = s.trackerSearchHint,
            )
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                listOf(
                    "all" to s.allLabel,
                    "caught" to s.caughtLabel,
                    "missing" to s.missingLabel,
                    "shiny" to s.shinyLabel,
                ).forEach { (key, label) ->
                    KuroFilterChip(
                        selected = state.trackerFilter == key,
                        label = label,
                        onClick = { viewModel.updateTrackerFilter(key) },
                    )
                }
            }
        }

        Spacer(Modifier.height(8.dp))

        LazyColumn(
            state = listState,
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(
                start = 14.dp,
                end = 14.dp,
                bottom = contentPadding.calculateBottomPadding() + 20.dp,
            ),
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            items(
                items = visibleTracker,
                key = { it.formId },
                contentType = { "tracker_row" },
            ) { mon ->
                DsPokemonListRow(
                    pokemon = mon,
                    spriteLoader = viewModel.spriteLoader,
                    subtitle = if (mon.caught) s.trackerCaughtSubFmt.format(mon.caughtLevel, mon.caughtMoveIds.size) else s.trackerUncaughtSub,
                    onClick = { viewModel.openTrackerEditor(mon) },
                    trailing = {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            IconButton(
                                onClick = { viewModel.toggleTrackerCaught(mon, shiny = false) },
                                modifier = Modifier.size(36.dp),
                            ) {
                                Icon(
                                    Icons.Rounded.CatchingPokemon,
                                    contentDescription = "Alternar capturado",
                                    tint = if (mon.caught) StatusGreen else TextMuted,
                                    modifier = Modifier.size(20.dp),
                                )
                            }
                            IconButton(
                                onClick = { viewModel.toggleTrackerCaught(mon, shiny = true) },
                                modifier = Modifier.size(36.dp),
                            ) {
                                Icon(
                                    Icons.Rounded.Star,
                                    contentDescription = "Alternar shiny",
                                    tint = if (mon.shinyCaught) StatusGold else TextMuted,
                                    modifier = Modifier.size(20.dp),
                                )
                            }
                        }
                    },
                )
            }
        }
    }

    // Switch / Delete Profiles Sheet
    if (showProfileSheet) {
        ModalBottomSheet(
            onDismissRequest = { showProfileSheet = false },
            containerColor = CarbonSurface,
            contentColor = TextPrimary,
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp)
                    .padding(bottom = 24.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(s.trackerProfilesTitle, style = MaterialTheme.typography.titleLarge)
                    TextButton(onClick = {
                        showProfileSheet = false
                        showCreateProfileDialog = true
                    }) { Text(s.trackerNewBtn, color = CrimsonAccent) }
                }
                state.profiles.forEach { prof ->
                    val isSelected = prof.profileId == activeProfile?.profileId
                    Surface(
                        shape = RoundedCornerShape(10.dp),
                        color = if (isSelected) CrimsonDarkBg else CarbonCard,
                        border = BorderStroke(1.dp, if (isSelected) CrimsonAccent else CarbonBorder),
                        modifier = Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(10.dp))
                            .clickable {
                                viewModel.selectTrackerProfile(prof)
                                showProfileSheet = false
                            },
                    ) {
                        Row(
                            modifier = Modifier.padding(12.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween,
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text(prof.name, style = MaterialTheme.typography.titleSmall)
                                if (prof.notes.isNotBlank()) {
                                    Text(prof.notes, style = MaterialTheme.typography.bodySmall)
                                }
                            }
                            if (state.profiles.size > 1 && isSelected) {
                                IconButton(onClick = {
                                    viewModel.deleteActiveProfile()
                                    showProfileSheet = false
                                }) {
                                    Icon(Icons.Rounded.Delete, contentDescription = "Eliminar partida", tint = CrimsonAccent)
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    // Create Profile Dialog
    if (showCreateProfileDialog) {
        var newName by remember { mutableStateOf("") }
        var newNotes by remember { mutableStateOf("") }
        AlertDialog(
            onDismissRequest = { showCreateProfileDialog = false },
            containerColor = CarbonSurface,
            titleContentColor = TextPrimary,
            textContentColor = TextPrimary,
            title = { Text(s.trackerNewDialogTitle) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(
                        value = newName,
                        onValueChange = { newName = it },
                        label = { Text(s.trackerNewNameLabel) },
                        singleLine = true,
                        colors = OutlinedTextFieldDefaults.colors(
                            focusedContainerColor = CarbonCard,
                            unfocusedContainerColor = CarbonCard,
                            focusedBorderColor = CrimsonAccent,
                            unfocusedBorderColor = CarbonBorder,
                            focusedTextColor = TextPrimary,
                            unfocusedTextColor = TextPrimary,
                        ),
                    )
                    OutlinedTextField(
                        value = newNotes,
                        onValueChange = { newNotes = it },
                        label = { Text(s.trackerNewNotesLabel) },
                        singleLine = true,
                        colors = OutlinedTextFieldDefaults.colors(
                            focusedContainerColor = CarbonCard,
                            unfocusedContainerColor = CarbonCard,
                            focusedBorderColor = CrimsonAccent,
                            unfocusedBorderColor = CarbonBorder,
                            focusedTextColor = TextPrimary,
                            unfocusedTextColor = TextPrimary,
                        ),
                    )
                }
            },
            confirmButton = {
                Button(
                    onClick = {
                        viewModel.createTrackerProfile(newName.ifBlank { s.trackerNewDialogTitle }, ALL_GAMES_ID, newNotes)
                        showCreateProfileDialog = false
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = CrimsonAccent),
                ) { Text(s.btnCreate) }
            },
            dismissButton = {
                TextButton(onClick = { showCreateProfileDialog = false }) { Text(s.btnCancel, color = TextSecondary) }
            },
        )
    }

    // Rename Active Profile Dialog
    if (showRenameDialog && activeProfile != null) {
        var nameInput by remember(activeProfile) { mutableStateOf(activeProfile.name) }
        AlertDialog(
            onDismissRequest = { showRenameDialog = false },
            containerColor = CarbonSurface,
            titleContentColor = TextPrimary,
            textContentColor = TextPrimary,
            title = { Text(s.trackerRenameTitle) },
            text = {
                OutlinedTextField(
                    value = nameInput,
                    onValueChange = { nameInput = it },
                    label = { Text(s.trackerRenameLabel) },
                    singleLine = true,
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedContainerColor = CarbonCard,
                        unfocusedContainerColor = CarbonCard,
                        focusedBorderColor = CrimsonAccent,
                        unfocusedBorderColor = CarbonBorder,
                        focusedTextColor = TextPrimary,
                        unfocusedTextColor = TextPrimary,
                    ),
                )
            },
            confirmButton = {
                Button(
                    onClick = {
                        viewModel.renameActiveProfile(nameInput)
                        showRenameDialog = false
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = CrimsonAccent),
                ) { Text(s.btnSave) }
            },
            dismissButton = {
                TextButton(onClick = { showRenameDialog = false }) { Text(s.btnCancel, color = TextSecondary) }
            },
        )
    }

    // Full Build Editor Sheet for a Captured Pokémon
    val editingMon = state.editingTrackerPokemon
    if (editingMon != null) {
        TrackerBuildEditorSheet(
            pokemon = editingMon,
            strings = s,
            natures = state.natures,
            learnsetMoves = state.editingTrackerLearnset,
            onSave = { caught, shiny, level, abId, natId, item, moveIds, nick, notes ->
                viewModel.saveTrackerBuild(
                    formId = editingMon.formId,
                    caught = caught,
                    shinyCaught = shiny,
                    level = level,
                    abilityId = abId,
                    natureId = natId,
                    item = item,
                    moveIds = moveIds,
                    nickname = nick,
                    notes = notes,
                )
            },
            onSendToTeam = { viewModel.sendTrackerPokemonToTeam(editingMon) },
            onDismiss = viewModel::closeTrackerEditor,
        )
    }
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
private fun TrackerBuildEditorSheet(
    pokemon: PokemonForm,
    strings: KuroUiStrings,
    natures: List<NatureInfo>,
    learnsetMoves: List<MoveInfo>,
    onSave: (Boolean, Boolean, Int, Int?, Int?, String, List<Int>, String, String) -> Unit,
    onSendToTeam: () -> Unit,
    onDismiss: () -> Unit,
) {
    var caught by remember(pokemon) { mutableStateOf(pokemon.caught) }
    var shiny by remember(pokemon) { mutableStateOf(pokemon.shinyCaught) }
    var level by remember(pokemon) { mutableIntStateOf(pokemon.caughtLevel.coerceIn(1, 100)) }
    var abilityId by remember(pokemon) { mutableStateOf(pokemon.caughtAbilityId ?: pokemon.ability1?.id) }
    var natureId by remember(pokemon) { mutableStateOf(pokemon.caughtNatureId) }
    var item by remember(pokemon) { mutableStateOf(pokemon.caughtItem) }
    var nickname by remember(pokemon) { mutableStateOf(pokemon.nickname) }
    var notes by remember(pokemon) { mutableStateOf(pokemon.notes) }
    val selectedMoveIds = remember(pokemon) { mutableStateListOf<Int>().apply { addAll(pokemon.caughtMoveIds.take(4)) } }
    var moveQuery by remember { mutableStateOf("") }

    val movesById = remember(learnsetMoves) { learnsetMoves.associateBy { it.id } }
    val filteredMoves = remember(learnsetMoves, moveQuery) {
        val norm = normalizeSearch(moveQuery)
        if (norm.isEmpty()) learnsetMoves.take(50)
        else learnsetMoves.filter { norm in normalizeSearch("${it.name} ${it.nameEn} ${it.typeInfo.name}") }.take(50)
    }

    ModalBottomSheet(
        onDismissRequest = onDismiss,
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
        containerColor = CarbonSurface,
        contentColor = TextPrimary,
    ) {
        LazyColumn(
            modifier = Modifier
                .fillMaxWidth()
                .imePadding()
                .padding(horizontal = 16.dp),
            contentPadding = PaddingValues(bottom = 28.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(pokemon.labeledName, style = MaterialTheme.typography.titleLarge)
                    OutlinedButton(
                        onClick = onSendToTeam,
                        border = BorderStroke(1.dp, CrimsonAccent),
                        contentPadding = PaddingValues(horizontal = 10.dp, vertical = 6.dp),
                    ) {
                        Icon(Icons.Rounded.Groups, null, tint = CrimsonAccent, modifier = Modifier.size(16.dp))
                        Spacer(Modifier.width(5.dp))
                        Text(strings.trackerToTeam, color = CrimsonAccent)
                    }
                }
            }
            item {
                Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text(strings.trackerCaughtSwitch, style = MaterialTheme.typography.labelLarge)
                        Switch(
                            checked = caught,
                            onCheckedChange = {
                                caught = it
                                if (!it) shiny = false
                            },
                            colors = SwitchDefaults.colors(checkedThumbColor = Color.White, checkedTrackColor = StatusGreen),
                        )
                    }
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text(strings.shinyLabel, style = MaterialTheme.typography.labelLarge)
                        Switch(
                            checked = shiny,
                            onCheckedChange = {
                                shiny = it
                                if (it) caught = true
                            },
                            colors = SwitchDefaults.colors(checkedThumbColor = CarbonBg, checkedTrackColor = StatusGold),
                        )
                    }
                }
            }
            item {
                Column {
                    Text("${strings.trackerLevelPrefix}: $level", style = MaterialTheme.typography.labelLarge, color = TextPrimary)
                    Slider(
                        value = level.toFloat(),
                        onValueChange = { level = it.toInt().coerceIn(1, 100) },
                        valueRange = 1f..100f,
                        colors = SliderDefaults.colors(thumbColor = CrimsonAccent, activeTrackColor = CrimsonAccent),
                    )
                }
            }
            item {
                OutlinedTextField(
                    value = nickname,
                    onValueChange = { nickname = it },
                    label = { Text(strings.trackerNickLabel) },
                    singleLine = true,
                    shape = RoundedCornerShape(10.dp),
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedContainerColor = CarbonCard,
                        unfocusedContainerColor = CarbonCard,
                        focusedBorderColor = CrimsonAccent,
                        unfocusedBorderColor = CarbonBorder,
                        focusedTextColor = TextPrimary,
                        unfocusedTextColor = TextPrimary,
                    ),
                    modifier = Modifier.fillMaxWidth(),
                )
            }
            item {
                OutlinedTextField(
                    value = item,
                    onValueChange = { item = it },
                    label = { Text(strings.trackerItemLabel) },
                    singleLine = true,
                    shape = RoundedCornerShape(10.dp),
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedContainerColor = CarbonCard,
                        unfocusedContainerColor = CarbonCard,
                        focusedBorderColor = CrimsonAccent,
                        unfocusedBorderColor = CarbonBorder,
                        focusedTextColor = TextPrimary,
                        unfocusedTextColor = TextPrimary,
                    ),
                    modifier = Modifier.fillMaxWidth(),
                )
            }
            if (pokemon.allAbilities.isNotEmpty()) {
                item {
                    Text(strings.teamAbilityLabel, style = MaterialTheme.typography.labelLarge, color = TextSecondary)
                    Spacer(Modifier.height(6.dp))
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        pokemon.allAbilities.forEach { (ab, hidden) ->
                            KuroFilterChip(
                                selected = abilityId == ab.id,
                                label = if (hidden) "${ab.name} (O)" else ab.name,
                                onClick = { abilityId = ab.id },
                            )
                        }
                    }
                }
            }
            item {
                Text(strings.teamNatureLabel, style = MaterialTheme.typography.labelLarge, color = TextSecondary)
                Spacer(Modifier.height(6.dp))
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    natures.forEach { nat ->
                        KuroFilterChip(
                            selected = natureId == nat.id,
                            label = "${nat.name} (${KuroI18n.localizeNatureSummary(nat.increasedStat, nat.decreasedStat, strings.langCode)})",
                            onClick = { natureId = if (natureId == nat.id) null else nat.id },
                        )
                    }
                }
            }
            item {
                Text("${strings.movesTitle} (${selectedMoveIds.size}/4)", style = MaterialTheme.typography.labelLarge, color = TextSecondary)
                Spacer(Modifier.height(6.dp))
                if (selectedMoveIds.isNotEmpty()) {
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        selectedMoveIds.forEach { mid ->
                            val label = movesById[mid]?.name ?: "#$mid"
                            KuroFilterChip(selected = true, label = "$label ✕") {
                                selectedMoveIds.remove(mid)
                            }
                        }
                    }
                    Spacer(Modifier.height(8.dp))
                }
                KuroSearchField(
                    value = moveQuery,
                    onValueChange = { moveQuery = it },
                    placeholder = strings.teamSearchMoveHint,
                )
            }
            items(filteredMoves, key = { it.id }) { mv ->
                val active = mv.id in selectedMoveIds
                Surface(
                    shape = RoundedCornerShape(8.dp),
                    color = if (active) CrimsonDarkBg else CarbonCard,
                    border = BorderStroke(1.dp, if (active) CrimsonAccent else CarbonBorder),
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(8.dp))
                        .clickable {
                            if (active) selectedMoveIds.remove(mv.id)
                            else if (selectedMoveIds.size < 4) selectedMoveIds.add(mv.id)
                        },
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 7.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Text(mv.name, style = MaterialTheme.typography.labelLarge, modifier = Modifier.weight(1f))
                        TypeBadge(mv.typeInfo, compact = true)
                    }
                }
            }
            item {
                OutlinedTextField(
                    value = notes,
                    onValueChange = { notes = it },
                    label = { Text(strings.trackerNotesLabel) },
                    shape = RoundedCornerShape(10.dp),
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedContainerColor = CarbonCard,
                        unfocusedContainerColor = CarbonCard,
                        focusedBorderColor = CrimsonAccent,
                        unfocusedBorderColor = CarbonBorder,
                        focusedTextColor = TextPrimary,
                        unfocusedTextColor = TextPrimary,
                    ),
                    modifier = Modifier.fillMaxWidth(),
                )
            }
            item {
                HorizontalDivider(color = CarbonBorder)
                Spacer(Modifier.height(8.dp))
                Button(
                    onClick = {
                        onSave(caught, shiny, level, abilityId, natureId, item, selectedMoveIds.toList(), nickname, notes)
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = CrimsonAccent),
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Text(strings.trackerSaveSheetBtn)
                }
            }
        }
    }
}
