package com.kurodex.app.ui.screens

import androidx.compose.foundation.BorderStroke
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
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Add
import androidx.compose.material.icons.rounded.AutoFixHigh
import androidx.compose.material.icons.rounded.Close
import androidx.compose.material.icons.rounded.Code
import androidx.compose.material.icons.rounded.Delete
import androidx.compose.material.icons.rounded.FolderOpen
import androidx.compose.material.icons.rounded.Save
import androidx.compose.material.icons.rounded.Warning
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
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
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kurodex.app.data.SpriteLoader
import com.kurodex.app.data.normalizeSearch
import com.kurodex.app.domain.i18n.KuroI18n
import com.kurodex.app.domain.i18n.KuroUiStrings
import com.kurodex.app.domain.model.AbilityInfo
import com.kurodex.app.domain.model.MoveInfo
import com.kurodex.app.domain.model.NatureInfo
import com.kurodex.app.domain.model.TeamMember
import com.kurodex.app.ui.KuroDexUiState
import com.kurodex.app.ui.KuroDexViewModel
import com.kurodex.app.ui.components.KuroSearchField
import com.kurodex.app.ui.components.PokemonPickerSheet
import com.kurodex.app.ui.components.PokemonSprite
import com.kurodex.app.ui.components.SectionPanel
import com.kurodex.app.ui.components.TypeBadge
import com.kurodex.app.ui.theme.CarbonBg
import com.kurodex.app.ui.theme.CarbonBorder
import com.kurodex.app.ui.theme.CarbonCard
import com.kurodex.app.ui.theme.CarbonSurface
import com.kurodex.app.ui.theme.CrimsonAccent
import com.kurodex.app.ui.theme.CrimsonBorder
import com.kurodex.app.ui.theme.CrimsonDarkBg
import com.kurodex.app.ui.theme.StatusAmber
import com.kurodex.app.ui.theme.StatusAmberBg
import com.kurodex.app.ui.theme.StatusGreen
import com.kurodex.app.ui.theme.TextMuted
import com.kurodex.app.ui.theme.TextPrimary
import com.kurodex.app.ui.theme.TextSecondary

@OptIn(ExperimentalLayoutApi::class, ExperimentalMaterial3Api::class)
@Composable
fun TeamBuilderScreen(
    state: KuroDexUiState,
    viewModel: KuroDexViewModel,
    contentPadding: PaddingValues,
) {
    var pickingSlot by remember { mutableStateOf<Int?>(null) }
    var editingMember by remember { mutableStateOf<TeamMember?>(null) }
    var showRecommendSheet by remember { mutableStateOf(false) }
    var showSavedTeamsSheet by remember { mutableStateOf(false) }
    var showShowdownDialog by remember { mutableStateOf(false) }

    val s = state.strings
    val report = state.teamReport

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .background(CarbonBg),
        contentPadding = PaddingValues(
            start = 14.dp,
            end = 14.dp,
            top = contentPadding.calculateTopPadding() + 12.dp,
            bottom = contentPadding.calculateBottomPadding() + 24.dp,
        ),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(s.teamBuilderTitle, style = MaterialTheme.typography.headlineSmall)
                OutlinedTextField(
                    value = state.teamName,
                    onValueChange = viewModel::updateTeamName,
                    label = { Text(s.teamNameLabel) },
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
                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp),
                ) {
                    Button(
                        onClick = viewModel::saveCurrentTeam,
                        colors = ButtonDefaults.buttonColors(containerColor = CrimsonAccent),
                        contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp),
                    ) {
                        Icon(Icons.Rounded.Save, null, modifier = Modifier.size(16.dp))
                        Spacer(Modifier.width(6.dp))
                        Text(s.btnSave)
                    }
                    OutlinedButton(
                        onClick = { showSavedTeamsSheet = true },
                        border = BorderStroke(1.dp, CarbonBorder),
                        contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp),
                    ) {
                        Icon(Icons.Rounded.FolderOpen, null, modifier = Modifier.size(16.dp), tint = TextPrimary)
                        Spacer(Modifier.width(6.dp))
                        Text("${s.btnLoad} (${state.savedTeams.size})", color = TextPrimary)
                    }
                    OutlinedButton(
                        onClick = {
                            viewModel.computeRecommendations()
                            showRecommendSheet = true
                        },
                        border = BorderStroke(1.dp, CrimsonAccent),
                        contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp),
                    ) {
                        Icon(Icons.Rounded.AutoFixHigh, null, modifier = Modifier.size(16.dp), tint = CrimsonAccent)
                        Spacer(Modifier.width(6.dp))
                        Text(s.btnSuggest, color = CrimsonAccent)
                    }
                    OutlinedButton(
                        onClick = { showShowdownDialog = true },
                        border = BorderStroke(1.dp, CarbonBorder),
                        contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp),
                    ) {
                        Icon(Icons.Rounded.Code, null, modifier = Modifier.size(16.dp), tint = TextPrimary)
                        Spacer(Modifier.width(6.dp))
                        Text("Showdown", color = TextPrimary)
                    }
                }
            }
        }

        // 6 Team Slots (2 columns x 3 rows)
        item {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                for (rowIdx in 0 until 3) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        for (colIdx in 0 until 2) {
                            val slotIndex = rowIdx * 2 + colIdx
                            val member = state.teamMembers.getOrNull(slotIndex)
                            val role = report?.memberRoles?.getOrNull(slotIndex)
                            TeamSlotCard(
                                slotIndex = slotIndex,
                                slotPrefix = s.teamSlotPrefix,
                                member = member,
                                role = role,
                                spriteLoader = viewModel.spriteLoader,
                                onAddClick = { pickingSlot = slotIndex },
                                onEditClick = { member?.let { editingMember = it } },
                                onRemoveClick = { viewModel.removeTeamMember(slotIndex) },
                                modifier = Modifier.weight(1f),
                            )
                        }
                    }
                }
            }
        }

        // Analysis Report
        if (report != null) {
            item {
                val scoreColor = when {
                    report.balanceScore >= 75 -> StatusGreen
                    report.balanceScore >= 50 -> StatusAmber
                    else -> CrimsonAccent
                }
                SectionPanel(
                    title = "${s.teamDiagTitle} (${state.activeGame.shortName})",
                    trailing = {
                        Text(
                            text = "${report.balanceScore} / 100",
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.Bold,
                            color = scoreColor,
                        )
                    },
                ) {
                    LinearProgressIndicator(
                        progress = { report.balanceScore / 100f },
                        color = scoreColor,
                        trackColor = CarbonBg,
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(8.dp)
                            .clip(RoundedCornerShape(4.dp)),
                    )
                    Spacer(Modifier.height(10.dp))
                    Text(
                        text = s.teamOffenseBalanceFmt.format(
                            report.physicalAttackers,
                            report.specialAttackers,
                            report.mixedAttackers,
                        ),
                        style = MaterialTheme.typography.bodyMedium,
                        color = TextPrimary,
                    )

                    if (report.criticalAlerts.isNotEmpty()) {
                        Spacer(Modifier.height(10.dp))
                        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            report.criticalAlerts.forEach { alert ->
                                Surface(
                                    shape = RoundedCornerShape(8.dp),
                                    color = CrimsonDarkBg,
                                    border = BorderStroke(1.dp, CrimsonBorder),
                                    modifier = Modifier.fillMaxWidth(),
                                ) {
                                    Row(modifier = Modifier.padding(10.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                        Icon(Icons.Rounded.Warning, null, tint = CrimsonAccent, modifier = Modifier.size(16.dp))
                                        Text(alert, style = MaterialTheme.typography.bodySmall, color = TextPrimary)
                                    }
                                }
                            }
                        }
                    }

                    if (report.warnings.isNotEmpty()) {
                        Spacer(Modifier.height(8.dp))
                        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            report.warnings.forEach { warn ->
                                Surface(
                                    shape = RoundedCornerShape(8.dp),
                                    color = StatusAmberBg,
                                    border = BorderStroke(1.dp, StatusAmber.copy(alpha = 0.5f)),
                                    modifier = Modifier.fillMaxWidth(),
                                ) {
                                    Text(
                                        text = warn,
                                        style = MaterialTheme.typography.bodySmall,
                                        color = TextPrimary,
                                        modifier = Modifier.padding(10.dp),
                                    )
                                }
                            }
                        }
                    }
                }
            }

            // Offensive Coverage
            item {
                SectionPanel("${s.teamOffenseCovTitle} (${report.coveredTypes.size}/${report.activeTypes.size})") {
                    if (report.uncoveredTypes.isEmpty()) {
                        Text(s.teamFullCov, color = StatusGreen, style = MaterialTheme.typography.bodyMedium)
                    } else {
                        Text(s.teamUncoveredLabel, style = MaterialTheme.typography.labelMedium, color = CrimsonAccent)
                        Spacer(Modifier.height(6.dp))
                        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            report.uncoveredTypes.forEach { TypeBadge(it, compact = true) }
                        }
                    }
                    Spacer(Modifier.height(10.dp))
                    Text(s.teamCoveredLabel, style = MaterialTheme.typography.labelMedium, color = StatusGreen)
                    Spacer(Modifier.height(6.dp))
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        report.coveredTypes.forEach { TypeBadge(it, compact = true) }
                    }
                }
            }

            // Speed Tiers
            if (report.speedTiers.isNotEmpty()) {
                item {
                    SectionPanel(s.teamSpeedTiersTitle) {
                        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            report.speedTiers.take(12).forEach { tier ->
                                Surface(
                                    shape = RoundedCornerShape(8.dp),
                                    color = if (tier.isTeamMember) CrimsonDarkBg else CarbonCard,
                                    border = BorderStroke(1.dp, if (tier.isTeamMember) CrimsonAccent else CarbonBorder),
                                    modifier = Modifier.fillMaxWidth(),
                                ) {
                                    Row(
                                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 7.dp),
                                        horizontalArrangement = Arrangement.SpaceBetween,
                                        verticalAlignment = Alignment.CenterVertically,
                                    ) {
                                        Column(modifier = Modifier.weight(1f)) {
                                            Text(tier.name, style = MaterialTheme.typography.labelLarge, color = TextPrimary)
                                            Text(tier.note, style = MaterialTheme.typography.labelSmall, color = TextSecondary)
                                        }
                                        Text(
                                            text = "${s.teamSpeedShort} ${tier.effectiveSpeed}",
                                            style = MaterialTheme.typography.labelLarge,
                                            fontWeight = FontWeight.Bold,
                                            color = if (tier.isTeamMember) StatusGreen else StatusAmber,
                                        )
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    val slotToPick = pickingSlot
    if (slotToPick != null) {
        PokemonPickerSheet(
            pokemonList = state.allActiveCatalog,
            allFormsList = state.allFormsCatalog,
            spriteLoader = viewModel.spriteLoader,
            title = "Pokémon #${slotToPick + 1}",
            searchHint = s.pickerSearchHint,
            onlyCaughtLabel = s.onlyCaughtChip,
            includeFormsLabel = s.includeFormsChip,
            onSelect = { viewModel.addOrReplaceTeamMember(slotToPick, it) },
            onDismiss = { pickingSlot = null },
        )
    }

    val memberToEdit = editingMember
    if (memberToEdit != null) {
        TeamMemberEditorSheet(
            member = memberToEdit,
            strings = s,
            natures = state.natures,
            hasAbilities = state.activeGame.hasAbilities,
            viewModel = viewModel,
            onReplacePokemon = {
                editingMember = null
                pickingSlot = memberToEdit.slotIndex
            },
            onSave = { ab, nat, item, moves ->
                viewModel.updateTeamMemberBuild(memberToEdit.slotIndex, ab, nat, item, moves)
                editingMember = null
            },
            onDismiss = { editingMember = null },
        )
    }

    if (showRecommendSheet) {
        ModalBottomSheet(
            onDismissRequest = { showRecommendSheet = false },
            sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
            containerColor = CarbonSurface,
            contentColor = TextPrimary,
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp)
                    .padding(bottom = 24.dp),
            ) {
                Text(s.teamSmartSuggestions, style = MaterialTheme.typography.titleLarge)
                Spacer(Modifier.height(8.dp))
                if (state.isRecommending) {
                    Box(modifier = Modifier.fillMaxWidth().padding(32.dp), contentAlignment = Alignment.Center) {
                        CircularProgressIndicator(color = CrimsonAccent)
                    }
                } else {
                    LazyColumn(
                        modifier = Modifier.heightIn(max = 460.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        items(state.recommendations, key = { it.pokemon.formId }) { rec ->
                            Surface(
                                shape = RoundedCornerShape(12.dp),
                                color = CarbonCard,
                                border = BorderStroke(1.dp, CarbonBorder),
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clip(RoundedCornerShape(12.dp))
                                    .clickable {
                                        viewModel.addOrReplaceTeamMember(null, rec.pokemon, hydrateFromTracker = false)
                                        showRecommendSheet = false
                                    },
                            ) {
                                Row(
                                    modifier = Modifier.padding(10.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    PokemonSprite(
                                        spriteLoader = viewModel.spriteLoader,
                                        spritePath = rec.pokemon.spritePath,
                                        shinyPath = rec.pokemon.shinyPath,
                                        speciesId = rec.pokemon.speciesId,
                                        formId = rec.pokemon.formId,
                                        shiny = false,
                                        contentDescription = rec.pokemon.displayName,
                                        size = 52.dp,
                                    )
                                    Spacer(Modifier.width(10.dp))
                                    Column(modifier = Modifier.weight(1f)) {
                                        Text(rec.pokemon.labeledName, style = MaterialTheme.typography.titleSmall)
                                        rec.reasons.forEach { reason ->
                                            Text("• $reason", style = MaterialTheme.typography.bodySmall, color = TextSecondary)
                                        }
                                    }
                                    Text(
                                        text = "+${rec.score.toInt()}",
                                        style = MaterialTheme.typography.labelLarge,
                                        color = StatusGreen,
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if (showSavedTeamsSheet) {
        ModalBottomSheet(
            onDismissRequest = { showSavedTeamsSheet = false },
            containerColor = CarbonSurface,
            contentColor = TextPrimary,
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp)
                    .padding(bottom = 24.dp),
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(s.teamSavedTeamsTitle, style = MaterialTheme.typography.titleLarge)
                    TextButton(onClick = {
                        viewModel.clearTeam()
                        showSavedTeamsSheet = false
                    }) { Text(s.teamNewEmpty, color = CrimsonAccent) }
                }
                Spacer(Modifier.height(8.dp))
                if (state.savedTeams.isEmpty()) {
                    Text(s.teamNoSaved, style = MaterialTheme.typography.bodyMedium)
                } else {
                    LazyColumn(
                        modifier = Modifier.heightIn(max = 360.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        items(state.savedTeams, key = { it.teamId }) { saved ->
                            Surface(
                                shape = RoundedCornerShape(10.dp),
                                color = CarbonCard,
                                border = BorderStroke(1.dp, CarbonBorder),
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clip(RoundedCornerShape(10.dp))
                                    .clickable {
                                        viewModel.loadSavedTeam(saved)
                                        showSavedTeamsSheet = false
                                    },
                            ) {
                                Row(
                                    modifier = Modifier.padding(12.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.SpaceBetween,
                                ) {
                                    Column(modifier = Modifier.weight(1f)) {
                                        Text(saved.teamName, style = MaterialTheme.typography.titleSmall)
                                        Text("${saved.slots.size} ${s.teamMembersSuffix}", style = MaterialTheme.typography.bodySmall)
                                    }
                                    IconButton(onClick = { viewModel.deleteSavedTeam(saved.teamId) }) {
                                        Icon(Icons.Rounded.Delete, contentDescription = null, tint = CrimsonAccent)
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if (showShowdownDialog) {
        val clipboard = LocalClipboardManager.current
        var pasteText by remember { mutableStateOf(viewModel.exportTeamShowdown()) }
        AlertDialog(
            onDismissRequest = { showShowdownDialog = false },
            containerColor = CarbonSurface,
            titleContentColor = TextPrimary,
            textContentColor = TextPrimary,
            title = { Text(s.teamShowdownTitle) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(s.teamShowdownHint, style = MaterialTheme.typography.bodySmall)
                    OutlinedTextField(
                        value = pasteText,
                        onValueChange = { pasteText = it },
                        modifier = Modifier.fillMaxWidth().height(200.dp),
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
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    TextButton(onClick = {
                        clipboard.setText(AnnotatedString(pasteText))
                    }) { Text(s.btnCopy, color = StatusGreen) }
                    Button(
                        onClick = {
                            viewModel.importTeamShowdown(pasteText)
                            showShowdownDialog = false
                        },
                        colors = ButtonDefaults.buttonColors(containerColor = CrimsonAccent),
                    ) { Text(s.btnImport) }
                }
            },
            dismissButton = {
                TextButton(onClick = { showShowdownDialog = false }) { Text(s.btnClose, color = TextSecondary) }
            },
        )
    }
}

@Composable
private fun TeamSlotCard(
    slotIndex: Int,
    slotPrefix: String,
    member: TeamMember?,
    role: String?,
    spriteLoader: SpriteLoader,
    onAddClick: () -> Unit,
    onEditClick: () -> Unit,
    onRemoveClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Surface(
        shape = RoundedCornerShape(12.dp),
        color = CarbonSurface,
        border = BorderStroke(1.dp, if (member != null) CarbonBorder else CarbonBorder.copy(alpha = 0.6f)),
        modifier = modifier
            .height(136.dp)
            .clip(RoundedCornerShape(12.dp))
            .clickable { if (member == null) onAddClick() else onEditClick() },
    ) {
        if (member == null) {
            Column(
                modifier = Modifier.fillMaxSize().padding(10.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center,
            ) {
                Icon(Icons.Rounded.Add, contentDescription = null, tint = CrimsonAccent)
                Spacer(Modifier.height(4.dp))
                Text("$slotPrefix ${slotIndex + 1}", style = MaterialTheme.typography.labelMedium, color = TextMuted)
            }
        } else {
            Box(modifier = Modifier.fillMaxSize().padding(8.dp)) {
                IconButton(
                    onClick = onRemoveClick,
                    modifier = Modifier.align(Alignment.TopEnd).size(22.dp),
                ) {
                    Icon(Icons.Rounded.Close, contentDescription = "Quitar", tint = TextMuted, modifier = Modifier.size(16.dp))
                }
                Column(
                    modifier = Modifier.fillMaxSize(),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center,
                ) {
                    PokemonSprite(
                        spriteLoader = spriteLoader,
                        spritePath = member.pokemon.spritePath,
                        shinyPath = member.pokemon.shinyPath,
                        speciesId = member.pokemon.speciesId,
                        formId = member.pokemon.formId,
                        shiny = member.pokemon.shinyCaught,
                        contentDescription = member.pokemon.displayName,
                        size = 54.dp,
                    )
                    Text(
                        text = member.pokemon.labeledName,
                        style = MaterialTheme.typography.labelLarge,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(3.dp), modifier = Modifier.padding(top = 2.dp)) {
                        TypeBadge(member.pokemon.type1, compact = true)
                        member.pokemon.type2?.let { TypeBadge(it, compact = true) }
                    }
                    if (!role.isNullOrBlank()) {
                        Spacer(Modifier.height(2.dp))
                        Text(
                            text = role,
                            style = MaterialTheme.typography.labelSmall,
                            color = StatusAmber,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                        )
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
private fun TeamMemberEditorSheet(
    member: TeamMember,
    strings: KuroUiStrings,
    natures: List<NatureInfo>,
    hasAbilities: Boolean,
    viewModel: KuroDexViewModel,
    onReplacePokemon: () -> Unit,
    onSave: (AbilityInfo?, NatureInfo?, String, List<MoveInfo>) -> Unit,
    onDismiss: () -> Unit,
) {
    var selectedAbility by remember(member) { mutableStateOf(member.activeAbility) }
    var selectedNature by remember(member) { mutableStateOf(member.nature) }
    var itemText by remember(member) { mutableStateOf(member.item) }
    val selectedMoves = remember(member) { mutableStateListOf<MoveInfo>().apply { addAll(member.moves) } }
    var availableMoves by remember(member.pokemon.formId) { mutableStateOf<List<MoveInfo>>(emptyList()) }
    var moveQuery by remember { mutableStateOf("") }

    LaunchedEffect(member.pokemon.formId) {
        viewModel.loadLearnsetMovesForPokemon(member.pokemon.formId) { availableMoves = it }
    }

    val filteredMoves = remember(availableMoves, moveQuery) {
        val norm = normalizeSearch(moveQuery)
        if (norm.isEmpty()) availableMoves.take(60)
        else availableMoves.filter { norm in normalizeSearch("${it.name} ${it.nameEn} ${it.typeInfo.name}") }.take(60)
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
                    Text(member.pokemon.labeledName, style = MaterialTheme.typography.titleLarge)
                    TextButton(onClick = onReplacePokemon) { Text(strings.btnChangePokemon, color = CrimsonAccent) }
                }
            }
            if (hasAbilities && member.pokemon.allAbilities.isNotEmpty()) {
                item {
                    Text(strings.teamAbilityLabel, style = MaterialTheme.typography.labelLarge, color = TextSecondary)
                    Spacer(Modifier.height(6.dp))
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        member.pokemon.allAbilities.forEach { (ab, hidden) ->
                            KuroFilterChip(
                                selected = selectedAbility?.id == ab.id,
                                label = if (hidden) "${ab.name} (O)" else ab.name,
                                onClick = { selectedAbility = ab },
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
                            selected = selectedNature?.id == nat.id,
                            label = "${nat.name} (${KuroI18n.localizeNatureSummary(nat.increasedStat, nat.decreasedStat, strings.langCode)})",
                            onClick = { selectedNature = if (selectedNature?.id == nat.id) null else nat },
                        )
                    }
                }
            }
            item {
                OutlinedTextField(
                    value = itemText,
                    onValueChange = { itemText = it },
                    label = { Text(strings.teamItemLabel) },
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
                Text("${strings.movesTitle} (${selectedMoves.size}/4)", style = MaterialTheme.typography.labelLarge, color = TextSecondary)
                Spacer(Modifier.height(6.dp))
                if (selectedMoves.isNotEmpty()) {
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        selectedMoves.forEach { mv ->
                            KuroFilterChip(selected = true, label = "${mv.name} ✕") {
                                selectedMoves.removeAll { it.id == mv.id }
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
                val isAdded = selectedMoves.any { it.id == mv.id }
                Surface(
                    shape = RoundedCornerShape(8.dp),
                    color = if (isAdded) CrimsonDarkBg else CarbonCard,
                    border = BorderStroke(1.dp, if (isAdded) CrimsonAccent else CarbonBorder),
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(8.dp))
                        .clickable {
                            if (isAdded) selectedMoves.removeAll { it.id == mv.id }
                            else if (selectedMoves.size < 4) selectedMoves.add(mv)
                        },
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 8.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text(mv.name, style = MaterialTheme.typography.labelLarge)
                            Text("${KuroI18n.localizeMoveCategory(mv.category, strings.langCode)} · ${strings.powShort} ${mv.power ?: "—"}", style = MaterialTheme.typography.bodySmall)
                        }
                        TypeBadge(mv.typeInfo, compact = true)
                    }
                }
            }
            item {
                HorizontalDivider(color = CarbonBorder)
                Spacer(Modifier.height(8.dp))
                Button(
                    onClick = { onSave(selectedAbility, selectedNature, itemText, selectedMoves.toList()) },
                    colors = ButtonDefaults.buttonColors(containerColor = CrimsonAccent),
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Text(strings.teamApplySlot)
                }
            }
        }
    }
}
