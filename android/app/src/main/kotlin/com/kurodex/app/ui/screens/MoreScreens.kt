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
import androidx.compose.material.icons.rounded.Info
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
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.kurodex.app.domain.i18n.KuroI18n
import com.kurodex.app.domain.model.AbilityInfo
import com.kurodex.app.domain.model.ItemInfo
import com.kurodex.app.domain.model.MoveInfo
import com.kurodex.app.domain.model.NatureInfo
import com.kurodex.app.ui.KuroDexUiState
import com.kurodex.app.ui.KuroDexViewModel
import com.kurodex.app.ui.components.KuroSearchField
import com.kurodex.app.ui.components.TypeBadge
import com.kurodex.app.ui.theme.CarbonBg
import com.kurodex.app.ui.theme.CarbonBorder
import com.kurodex.app.ui.theme.CarbonCard
import com.kurodex.app.ui.theme.CarbonSurface
import com.kurodex.app.ui.theme.CrimsonAccent
import com.kurodex.app.ui.theme.CrimsonBorder
import com.kurodex.app.ui.theme.CrimsonDarkBg
import com.kurodex.app.ui.theme.CrimsonHover
import com.kurodex.app.ui.theme.StatusAmber
import com.kurodex.app.ui.theme.StatusAmberBg
import com.kurodex.app.ui.theme.StatusBlue
import com.kurodex.app.ui.theme.StatusGreen
import com.kurodex.app.ui.theme.StatusGreenBg
import com.kurodex.app.ui.theme.TextMuted
import com.kurodex.app.ui.theme.TextPrimary
import com.kurodex.app.ui.theme.TextSecondary

private val ITEM_CATEGORY_KEYS = listOf(
    "all",
    "held_battle",
    "berries",
    "evolution",
    "medicine",
    "balls",
    "training",
)

private val NATURE_STAT_CODES = listOf("atk", "def", "spa", "spd", "spe")

private fun romanGen(gen: Int): String = when (gen) {
    1 -> "I"
    2 -> "II"
    3 -> "III"
    4 -> "IV"
    5 -> "V"
    6 -> "VI"
    7 -> "VII"
    8 -> "VIII"
    9 -> "IX"
    else -> gen.toString()
}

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
    bottomPadding: Dp,
) {
    val s = state.strings
    val searchPlaceholder = when (state.dexTabIndex) {
        0 -> s.dexSearchMoves
        1 -> s.dexSearchItems
        2 -> s.dexSearchAbilities
        else -> s.dexSearchNatures
    }

    Column(modifier = Modifier.fillMaxSize()) {
        // 4-tab scrollable chip row: 0: Movimientos, 1: Objetos, 2: Habilidades, 3: Naturalezas
        LazyRow(
            modifier = Modifier
                .fillMaxWidth()
                .padding(vertical = 10.dp),
            contentPadding = PaddingValues(horizontal = 14.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            val tabs = listOf(
                0 to s.dexTabMoves,
                1 to s.dexTabItems,
                2 to s.dexTabAbilities,
                3 to s.dexTabNatures,
            )
            items(tabs, key = { it.first }) { (idx, label) ->
                KuroFilterChip(
                    selected = state.dexTabIndex == idx,
                    label = label,
                    onClick = { viewModel.selectDexTab(idx) },
                )
            }
        }

        // Quick search visible across all 4 tabs
        KuroSearchField(
            value = state.dexSearch,
            onValueChange = viewModel::updateDexSearch,
            placeholder = searchPlaceholder,
            modifier = Modifier.padding(horizontal = 14.dp),
        )
        Spacer(Modifier.height(8.dp))

        // Tab-specific compact filter chips
        when (state.dexTabIndex) {
            0 -> MoveFilterRows(state, viewModel)
            1 -> ItemCategoryRow(state, viewModel)
            2 -> {
                if (state.activeGame.generationId < 3) {
                    AbilitiesGen12NoticeBanner(s.dexAbilitiesGen12Notice)
                    Spacer(Modifier.height(8.dp))
                }
            }
            3 -> NatureFilterRows(state, viewModel)
        }

        // Content list
        val listPadding = PaddingValues(start = 14.dp, end = 14.dp, bottom = bottomPadding + 20.dp)
        when (state.dexTabIndex) {
            0 -> {
                if (state.moves.isEmpty()) {
                    DexEmptyNotice(s.dexNoResults)
                } else {
                    LazyColumn(
                        modifier = Modifier.fillMaxSize(),
                        contentPadding = listPadding,
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        items(state.moves, key = { it.id }, contentType = { "move" }) { mv ->
                            MoveCard(mv = mv, state = state)
                        }
                    }
                }
            }
            1 -> {
                if (state.items.isEmpty()) {
                    DexEmptyNotice(s.dexNoResults)
                } else {
                    LazyColumn(
                        modifier = Modifier.fillMaxSize(),
                        contentPadding = listPadding,
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        items(state.items, key = { it.id }, contentType = { "item" }) { item ->
                            ItemCard(item = item, state = state)
                        }
                    }
                }
            }
            2 -> {
                if (state.abilities.isEmpty()) {
                    DexEmptyNotice(s.dexNoResults)
                } else {
                    LazyColumn(
                        modifier = Modifier.fillMaxSize(),
                        contentPadding = listPadding,
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        items(state.abilities, key = { it.id }, contentType = { "ability" }) { ab ->
                            AbilityCard(ab = ab)
                        }
                    }
                }
            }
            else -> {
                if (state.filteredNatures.isEmpty()) {
                    DexEmptyNotice(s.dexNoResults)
                } else {
                    LazyColumn(
                        modifier = Modifier.fillMaxSize(),
                        contentPadding = listPadding,
                        verticalArrangement = Arrangement.spacedBy(6.dp),
                    ) {
                        items(state.filteredNatures, key = { it.id }, contentType = { "nature" }) { nat ->
                            NatureCard(nat = nat, state = state)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun MoveFilterRows(
    state: KuroDexUiState,
    viewModel: KuroDexViewModel,
) {
    val s = state.strings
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
            ),
            key = { it.first },
        ) { (cat, label) ->
            KuroFilterChip(
                selected = state.dexMoveCategory == cat,
                label = label,
                onClick = { viewModel.updateDexMoveCategory(cat) },
            )
        }
    }
    Spacer(Modifier.height(6.dp))
    LazyRow(
        contentPadding = PaddingValues(horizontal = 14.dp),
        horizontalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        item(key = "all_types") {
            KuroFilterChip(
                selected = state.dexMoveTypeId == null,
                label = s.dexAllTypes,
                onClick = { viewModel.updateDexMoveType(null) },
            )
        }
        items(state.activeTypes, key = { it.id }) { typeInfo ->
            KuroFilterChip(
                selected = state.dexMoveTypeId == typeInfo.id,
                label = typeInfo.name,
                onClick = {
                    val next = if (state.dexMoveTypeId == typeInfo.id) null else typeInfo.id
                    viewModel.updateDexMoveType(next)
                },
            )
        }
    }
    Spacer(Modifier.height(8.dp))
}

@Composable
private fun ItemCategoryRow(
    state: KuroDexUiState,
    viewModel: KuroDexViewModel,
) {
    val lang = state.strings.langCode
    LazyRow(
        contentPadding = PaddingValues(horizontal = 14.dp),
        horizontalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        items(ITEM_CATEGORY_KEYS, key = { it }) { catKey ->
            KuroFilterChip(
                selected = state.dexItemCategory == catKey,
                label = KuroI18n.localizeItemCategory(catKey, lang),
                onClick = { viewModel.updateDexItemCategory(catKey) },
            )
        }
    }
    Spacer(Modifier.height(8.dp))
}

@Composable
private fun AbilitiesGen12NoticeBanner(message: String) {
    Surface(
        shape = RoundedCornerShape(10.dp),
        color = StatusAmberBg,
        border = BorderStroke(1.dp, StatusAmber.copy(alpha = 0.45f)),
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 14.dp),
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 12.dp, vertical = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Icon(
                imageVector = Icons.Rounded.Info,
                contentDescription = null,
                tint = StatusAmber,
                modifier = Modifier.size(16.dp),
            )
            Text(
                text = message,
                style = MaterialTheme.typography.labelMedium,
                color = StatusAmber,
            )
        }
    }
}

@Composable
private fun NatureFilterRows(
    state: KuroDexUiState,
    viewModel: KuroDexViewModel,
) {
    val s = state.strings
    val lang = s.langCode
    LazyRow(
        contentPadding = PaddingValues(horizontal = 14.dp),
        horizontalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        item(key = "nat_all") {
            KuroFilterChip(
                selected = !state.dexNatureNeutralOnly && state.dexNatureIncreasedStat == null,
                label = s.dexNatureAll,
                onClick = { viewModel.updateDexNatureUpFilter(stat = null, neutralOnly = false) },
            )
        }
        item(key = "nat_neutral") {
            KuroFilterChip(
                selected = state.dexNatureNeutralOnly,
                label = s.dexNatureNeutral,
                onClick = { viewModel.updateDexNatureUpFilter(stat = null, neutralOnly = true) },
            )
        }
        items(NATURE_STAT_CODES, key = { "up_$it" }) { code ->
            KuroFilterChip(
                selected = !state.dexNatureNeutralOnly && state.dexNatureIncreasedStat == code,
                label = "+${KuroI18n.localizeStatShort(code, lang)}",
                onClick = {
                    val next = if (state.dexNatureIncreasedStat == code) null else code
                    viewModel.updateDexNatureUpFilter(stat = next, neutralOnly = false)
                },
            )
        }
    }
    if (!state.dexNatureNeutralOnly) {
        Spacer(Modifier.height(6.dp))
        LazyRow(
            contentPadding = PaddingValues(horizontal = 14.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            item(key = "down_any") {
                KuroFilterChip(
                    selected = state.dexNatureDecreasedStat == null,
                    label = s.dexNatureDownAny,
                    onClick = { viewModel.updateDexNatureDownFilter(null) },
                )
            }
            items(NATURE_STAT_CODES, key = { "down_$it" }) { code ->
                KuroFilterChip(
                    selected = state.dexNatureDecreasedStat == code,
                    label = "−${KuroI18n.localizeStatShort(code, lang)}",
                    onClick = {
                        val next = if (state.dexNatureDecreasedStat == code) null else code
                        viewModel.updateDexNatureDownFilter(next)
                    },
                )
            }
        }
    }
    Spacer(Modifier.height(8.dp))
}

@Composable
private fun MoveCard(
    mv: MoveInfo,
    state: KuroDexUiState,
) {
    val s = state.strings
    val primary = mv.primaryEffect
    val secondary = mv.description.takeIf { it.isNotBlank() && it != primary }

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
                Column(modifier = Modifier.weight(1f).padding(end = 8.dp)) {
                    Text(mv.name, style = MaterialTheme.typography.titleSmall, color = TextPrimary)
                    if (mv.nameEn.isNotBlank() && !mv.nameEn.equals(mv.name, ignoreCase = true)) {
                        Text(mv.nameEn, style = MaterialTheme.typography.labelSmall, color = TextMuted)
                    }
                }
                TypeBadge(mv.typeInfo, compact = true)
            }
            Spacer(Modifier.height(6.dp))
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                Text(
                    text = "${KuroI18n.localizeMoveCategory(mv.category, s.langCode)} · ${s.powShort}: ${mv.power ?: "—"} · ${s.accShort}: ${mv.accuracy?.let { "$it%" } ?: "—"} · PP: ${mv.pp ?: "—"}",
                    style = MaterialTheme.typography.labelMedium,
                    color = StatusAmber,
                    modifier = Modifier.weight(1f),
                )
                if (mv.priority != 0) {
                    val prioText = if (mv.priority > 0) "${s.dexPriorityLabel} +${mv.priority}" else "${s.dexPriorityLabel} ${mv.priority}"
                    val prioColor = if (mv.priority > 0) StatusGreen else CrimsonHover
                    val prioBg = if (mv.priority > 0) StatusGreenBg else CrimsonDarkBg
                    DexMetaPill(text = prioText, textColor = prioColor, bgColor = prioBg)
                }
                if (mv.effectChance != null) {
                    DexMetaPill(
                        text = "${mv.effectChance}${s.dexEffectChanceSuffix}",
                        textColor = StatusBlue,
                        bgColor = StatusBlue.copy(alpha = 0.14f),
                    )
                }
            }
            if (primary.isNotBlank()) {
                Spacer(Modifier.height(6.dp))
                Text(primary, style = MaterialTheme.typography.bodySmall, color = TextPrimary)
            }
            if (secondary != null) {
                Spacer(Modifier.height(4.dp))
                Text(secondary, style = MaterialTheme.typography.labelSmall, color = TextMuted)
            }
        }
    }
}

@Composable
private fun ItemCard(
    item: ItemInfo,
    state: KuroDexUiState,
) {
    val s = state.strings
    val primary = item.primaryEffect
    val secondary = item.description.takeIf { it.isNotBlank() && it != primary }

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
                Column(modifier = Modifier.weight(1f).padding(end = 8.dp)) {
                    Text(item.name, style = MaterialTheme.typography.titleSmall, color = TextPrimary)
                    if (item.nameEn.isNotBlank() && !item.nameEn.equals(item.name, ignoreCase = true)) {
                        Text(item.nameEn, style = MaterialTheme.typography.labelSmall, color = TextMuted)
                    }
                }
                DexMetaPill(
                    text = KuroI18n.localizeItemCategory(item.categoryKey, s.langCode),
                    textColor = TextSecondary,
                    bgColor = CarbonCard,
                    borderColor = CarbonBorder,
                )
            }
            if (primary.isNotBlank()) {
                Spacer(Modifier.height(6.dp))
                Text(primary, style = MaterialTheme.typography.bodySmall, color = TextPrimary)
            }
            if (secondary != null) {
                Spacer(Modifier.height(4.dp))
                Text(secondary, style = MaterialTheme.typography.labelSmall, color = TextMuted)
            }
            Spacer(Modifier.height(6.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                DexMetaPill(
                    text = "${s.dexDebutPrefix} ${romanGen(item.debutGenerationId)}",
                    textColor = TextMuted,
                    bgColor = CarbonBg,
                    borderColor = CarbonBorder,
                )
                if (item.flingPower != null && item.flingPower > 0) {
                    DexMetaPill(
                        text = "${s.dexFlingLabel} ${item.flingPower}",
                        textColor = StatusAmber,
                        bgColor = StatusAmberBg,
                    )
                }
            }
        }
    }
}

@Composable
private fun AbilityCard(ab: AbilityInfo) {
    val primary = ab.primaryEffect
    val secondary = ab.description.takeIf { it.isNotBlank() && it != primary }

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
                Text(
                    ab.name,
                    style = MaterialTheme.typography.titleSmall,
                    color = TextPrimary,
                    modifier = Modifier.weight(1f).padding(end = 8.dp),
                )
                if (ab.nameEn.isNotBlank() && !ab.nameEn.equals(ab.name, ignoreCase = true)) {
                    Text(ab.nameEn, style = MaterialTheme.typography.labelSmall, color = TextMuted)
                }
            }
            if (primary.isNotBlank()) {
                Spacer(Modifier.height(6.dp))
                Text(primary, style = MaterialTheme.typography.bodySmall, color = TextPrimary)
            }
            if (secondary != null) {
                Spacer(Modifier.height(4.dp))
                Text(secondary, style = MaterialTheme.typography.labelSmall, color = TextMuted)
            }
        }
    }
}

@Composable
private fun NatureCard(
    nat: NatureInfo,
    state: KuroDexUiState,
) {
    val s = state.strings
    val lang = s.langCode

    Surface(
        shape = RoundedCornerShape(10.dp),
        color = CarbonSurface,
        border = BorderStroke(1.dp, CarbonBorder),
        modifier = Modifier.fillMaxWidth(),
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 14.dp, vertical = 10.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Column(modifier = Modifier.weight(1f).padding(end = 8.dp)) {
                Text(nat.name, style = MaterialTheme.typography.titleSmall, color = TextPrimary)
                if (nat.nameEn.isNotBlank() && !nat.nameEn.equals(nat.name, ignoreCase = true)) {
                    Text(nat.nameEn, style = MaterialTheme.typography.labelSmall, color = TextMuted)
                }
            }
            if (nat.isNeutral) {
                DexMetaPill(
                    text = s.dexNatureNeutralBadge,
                    textColor = TextSecondary,
                    bgColor = CarbonCard,
                    borderColor = CarbonBorder,
                )
            } else {
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    DexMetaPill(
                        text = "+10% ${KuroI18n.localizeStatShort(nat.increasedStat, lang)}",
                        textColor = StatusGreen,
                        bgColor = StatusGreenBg,
                        borderColor = StatusGreen.copy(alpha = 0.35f),
                    )
                    DexMetaPill(
                        text = "−10% ${KuroI18n.localizeStatShort(nat.decreasedStat, lang)}",
                        textColor = CrimsonHover,
                        bgColor = CrimsonDarkBg,
                        borderColor = CrimsonBorder,
                    )
                }
            }
        }
    }
}

@Composable
private fun DexMetaPill(
    text: String,
    textColor: Color,
    bgColor: Color,
    borderColor: Color? = null,
) {
    Surface(
        shape = RoundedCornerShape(6.dp),
        color = bgColor,
        border = borderColor?.let { BorderStroke(1.dp, it) },
    ) {
        Text(
            text = text,
            style = MaterialTheme.typography.labelSmall,
            fontWeight = FontWeight.SemiBold,
            color = textColor,
            modifier = Modifier.padding(horizontal = 7.dp, vertical = 3.dp),
        )
    }
}

@Composable
private fun DexEmptyNotice(message: String) {
    Box(
        modifier = Modifier
            .fillMaxSize()
            .padding(24.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = message,
            style = MaterialTheme.typography.bodyMedium,
            color = TextMuted,
        )
    }
}

@Composable
private fun BackupEmptyScreen(
    title: String,
    description: String,
    bottomPadding: Dp,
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
