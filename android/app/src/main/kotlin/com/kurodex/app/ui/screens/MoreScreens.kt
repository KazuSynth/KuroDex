package com.kurodex.app.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Backup
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.PrimaryTabRow
import androidx.compose.material3.Surface
import androidx.compose.material3.Tab
import androidx.compose.material3.TabRowDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.kurodex.app.domain.i18n.KuroI18n
import com.kurodex.app.ui.KuroDexUiState
import com.kurodex.app.ui.KuroDexViewModel
import com.kurodex.app.ui.components.KuroSearchField
import com.kurodex.app.ui.components.TypeBadge
import com.kurodex.app.ui.theme.CarbonBg
import com.kurodex.app.ui.theme.CarbonBorder
import com.kurodex.app.ui.theme.CarbonCard
import com.kurodex.app.ui.theme.CarbonSurface
import com.kurodex.app.ui.theme.CrimsonAccent
import com.kurodex.app.ui.theme.StatusAmber
import com.kurodex.app.ui.theme.StatusGreen
import com.kurodex.app.ui.theme.TextMuted
import com.kurodex.app.ui.theme.TextPrimary
import com.kurodex.app.ui.theme.TextSecondary

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MoreHubScreen(
    state: KuroDexUiState,
    viewModel: KuroDexViewModel,
    contentPadding: PaddingValues,
) {
    val s = state.strings
    var topSection by remember { mutableIntStateOf(0) } // 0 = Enciclopedia, 1 = Respaldo

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(CarbonBg)
            .padding(top = contentPadding.calculateTopPadding()),
    ) {
        PrimaryTabRow(
            selectedTabIndex = topSection,
            containerColor = CarbonSurface,
            contentColor = TextPrimary,
            indicator = {
                TabRowDefaults.PrimaryIndicator(
                    modifier = Modifier.tabIndicatorOffset(topSection),
                    color = CrimsonAccent,
                )
            },
        ) {
            Tab(
                selected = topSection == 0,
                onClick = { topSection = 0 },
                text = { Text(s.moreEncyclopedia) },
                selectedContentColor = CrimsonAccent,
                unselectedContentColor = TextSecondary,
            )
            Tab(
                selected = topSection == 1,
                onClick = { topSection = 1 },
                text = { Text(s.moreBackup) },
                selectedContentColor = CrimsonAccent,
                unselectedContentColor = TextSecondary,
            )
        }

        if (topSection == 0) {
            EncyclopediaContent(state, viewModel, contentPadding.calculateBottomPadding())
        } else {
            BackupEmptyScreen(
                title = s.moreBackup,
                description = s.backupDesc,
                bottomPadding = contentPadding.calculateBottomPadding(),
            )
        }
    }
}

@Composable
private fun EncyclopediaContent(
    state: KuroDexUiState,
    viewModel: KuroDexViewModel,
    bottomPadding: androidx.compose.ui.unit.Dp,
) {
    val s = state.strings
    Column(modifier = Modifier.fillMaxSize()) {
        // Sub-tabs: Movimientos / Habilidades / Naturalezas
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 14.dp, vertical = 10.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            listOf(0 to s.dexTabMoves, 1 to s.dexTabAbilities, 2 to s.dexTabNatures).forEach { (idx, label) ->
                KuroFilterChip(
                    selected = state.dexTabIndex == idx,
                    label = label,
                    onClick = { viewModel.selectDexTab(idx) },
                )
            }
        }

        if (state.dexTabIndex != 2) {
            KuroSearchField(
                value = state.dexSearch,
                onValueChange = viewModel::updateDexSearch,
                placeholder = if (state.dexTabIndex == 0) s.dexSearchMoves else s.dexSearchAbilities,
                modifier = Modifier.padding(horizontal = 14.dp),
            )
            Spacer(Modifier.height(8.dp))
        }

        if (state.dexTabIndex == 0) {
            LazyRow(
                contentPadding = PaddingValues(horizontal = 14.dp),
                horizontalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                items(
                    listOf(
                        "all" to s.catAll,
                        "physical" to s.catPhysical,
                        "special" to s.catSpecial,
                        "status" to s.catStatus,
                    )
                ) { (cat, label) ->
                    KuroFilterChip(
                        selected = state.dexMoveCategory == cat,
                        label = label,
                        onClick = { viewModel.updateDexMoveCategory(cat) },
                    )
                }
            }
            Spacer(Modifier.height(8.dp))
        }

        when (state.dexTabIndex) {
            0 -> {
                LazyColumn(
                    modifier = Modifier.fillMaxSize(),
                    contentPadding = PaddingValues(start = 14.dp, end = 14.dp, bottom = bottomPadding + 20.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    items(state.moves, key = { it.id }) { mv ->
                        Surface(
                            shape = RoundedCornerShape(12.dp),
                            color = CarbonSurface,
                            border = BorderStroke(1.dp, CarbonBorder),
                            modifier = Modifier.fillMaxWidth(),
                        ) {
                            Column(modifier = Modifier.padding(12.dp)) {
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    horizontalArrangement = Arrangement.SpaceBetween,
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    Text(mv.name, style = MaterialTheme.typography.titleSmall, color = TextPrimary)
                                    TypeBadge(mv.typeInfo, compact = true)
                                }
                                Spacer(Modifier.height(4.dp))
                                Text(
                                    text = "${KuroI18n.localizeMoveCategory(mv.category, s.langCode)} · ${s.powShort}: ${mv.power ?: "—"} · ${s.accShort}: ${mv.accuracy ?: "—"}% · PP: ${mv.pp ?: "—"}",
                                    style = MaterialTheme.typography.labelMedium,
                                    color = StatusAmber,
                                )
                                if (mv.description.isNotBlank()) {
                                    Spacer(Modifier.height(4.dp))
                                    Text(mv.description, style = MaterialTheme.typography.bodySmall, color = TextSecondary)
                                }
                            }
                        }
                    }
                }
            }
            1 -> {
                LazyColumn(
                    modifier = Modifier.fillMaxSize(),
                    contentPadding = PaddingValues(start = 14.dp, end = 14.dp, bottom = bottomPadding + 20.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    items(state.abilities, key = { it.id }) { ab ->
                        Surface(
                            shape = RoundedCornerShape(12.dp),
                            color = CarbonSurface,
                            border = BorderStroke(1.dp, CarbonBorder),
                            modifier = Modifier.fillMaxWidth(),
                        ) {
                            Column(modifier = Modifier.padding(12.dp)) {
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    horizontalArrangement = Arrangement.SpaceBetween,
                                ) {
                                    Text(ab.name, style = MaterialTheme.typography.titleSmall, color = TextPrimary)
                                    Text(ab.nameEn, style = MaterialTheme.typography.labelSmall, color = TextMuted)
                                }
                                if (ab.description.isNotBlank()) {
                                    Spacer(Modifier.height(4.dp))
                                    Text(ab.description, style = MaterialTheme.typography.bodySmall, color = TextSecondary)
                                }
                            }
                        }
                    }
                }
            }
            else -> {
                LazyColumn(
                    modifier = Modifier.fillMaxSize(),
                    contentPadding = PaddingValues(start = 14.dp, end = 14.dp, bottom = bottomPadding + 20.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp),
                ) {
                    items(state.natures, key = { it.id }) { nat ->
                        Surface(
                            shape = RoundedCornerShape(10.dp),
                            color = CarbonSurface,
                            border = BorderStroke(1.dp, CarbonBorder),
                            modifier = Modifier.fillMaxWidth(),
                        ) {
                            Row(
                                modifier = Modifier.padding(horizontal = 14.dp, vertical = 12.dp),
                                horizontalArrangement = Arrangement.SpaceBetween,
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                Column {
                                    Text(nat.name, style = MaterialTheme.typography.titleSmall, color = TextPrimary)
                                    Text(nat.nameEn, style = MaterialTheme.typography.labelSmall, color = TextMuted)
                                }
                                Text(
                                    text = KuroI18n.localizeNatureSummary(nat.increasedStat, nat.decreasedStat, s.langCode),
                                    style = MaterialTheme.typography.labelLarge,
                                    fontWeight = FontWeight.SemiBold,
                                    color = if (nat.isNeutral) TextSecondary else StatusGreen,
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun BackupEmptyScreen(
    title: String,
    description: String,
    bottomPadding: androidx.compose.ui.unit.Dp,
) {
    Box(
        modifier = Modifier
            .fillMaxSize()
            .padding(24.dp)
            .padding(bottom = bottomPadding),
        contentAlignment = Alignment.Center,
    ) {
        Surface(
            shape = RoundedCornerShape(16.dp),
            color = CarbonSurface,
            border = BorderStroke(1.dp, CarbonBorder),
        ) {
            Column(
                modifier = Modifier.padding(28.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                Icon(
                    imageVector = Icons.Rounded.Backup,
                    contentDescription = null,
                    tint = TextMuted,
                    modifier = Modifier.size(44.dp),
                )
                Text(title, style = MaterialTheme.typography.titleLarge, color = TextPrimary)
                Text(
                    text = description,
                    style = MaterialTheme.typography.bodyMedium,
                    color = TextSecondary,
                )
            }
        }
    }
}
