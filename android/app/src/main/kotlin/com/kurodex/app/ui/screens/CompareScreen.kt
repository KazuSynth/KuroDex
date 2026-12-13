package com.kurodex.app.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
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
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kurodex.app.data.SpriteLoader
import com.kurodex.app.domain.model.AbilityInfo
import com.kurodex.app.domain.model.DefensiveProfile
import com.kurodex.app.domain.model.PokemonForm
import com.kurodex.app.ui.KuroDexUiState
import com.kurodex.app.ui.KuroDexViewModel
import com.kurodex.app.ui.components.ClickableAbilityCard
import com.kurodex.app.ui.components.FormCategoryBadge
import com.kurodex.app.ui.components.MultiplierBadge
import com.kurodex.app.ui.components.PokemonPickerSheet
import com.kurodex.app.ui.components.PokemonSprite
import com.kurodex.app.ui.components.SectionPanel
import com.kurodex.app.ui.components.TypeBadge
import com.kurodex.app.ui.theme.CarbonBg
import com.kurodex.app.ui.theme.CarbonBorder
import com.kurodex.app.ui.theme.CarbonSurface
import com.kurodex.app.ui.theme.CrimsonAccent
import com.kurodex.app.ui.theme.StatusGreen
import com.kurodex.app.ui.theme.TextMuted
import com.kurodex.app.ui.theme.TextPrimary
import com.kurodex.app.ui.theme.TextSecondary

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun CompareScreen(
    state: KuroDexUiState,
    viewModel: KuroDexViewModel,
    contentPadding: PaddingValues,
) {
    val s = state.strings
    var pickingLeft by remember { mutableStateOf<Boolean?>(null) }

    val left = state.compareLeft
    val right = state.compareRight

    BoxWithConstraints(modifier = Modifier.fillMaxSize().background(CarbonBg)) {
        val isWide = maxWidth >= 700.dp

        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(
                start = 14.dp,
                end = 14.dp,
                top = contentPadding.calculateTopPadding() + 12.dp,
                bottom = contentPadding.calculateBottomPadding() + 24.dp,
            ),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item {
                Column {
                    Text(s.compareTitle, style = MaterialTheme.typography.headlineSmall)
                    Text(
                        text = s.compareSubtitle,
                        style = MaterialTheme.typography.bodyMedium,
                    )
                }
            }

            // Two DS Selector Cards (NO extra redundant Lista DS button!)
            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    CompareHeaderCard(
                        pokemon = left,
                        label = "Pokémon A",
                        tapToChange = s.tapToChange,
                        tapToPick = s.tapToPick,
                        spriteLoader = viewModel.spriteLoader,
                        onClick = { pickingLeft = true },
                        modifier = Modifier.weight(1f),
                    )
                    CompareHeaderCard(
                        pokemon = right,
                        label = "Pokémon B",
                        tapToChange = s.tapToChange,
                        tapToPick = s.tapToPick,
                        spriteLoader = viewModel.spriteLoader,
                        onClick = { pickingLeft = false },
                        modifier = Modifier.weight(1f),
                    )
                }
            }

            if (left != null && right != null) {
                // Base Stats Comparison
                item {
                    SectionPanel(s.statsComparisonTitle) {
                        val rows = listOf(
                            Triple(s.statHp, left.hp, right.hp),
                            Triple(s.statAtk, left.atk, right.atk),
                            Triple(s.statDef, left.defense, right.defense),
                            Triple(s.statSpa, left.spa, right.spa),
                            Triple(s.statSpd, left.spd, right.spd),
                            Triple(s.statSpe, left.spe, right.spe),
                            Triple("Total", left.bst, right.bst),
                        )
                        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                            rows.forEach { (label, a, b) ->
                                val isTotal = label == "Total"
                                val maxRef = if (isTotal) 720f else 200f
                                val aWins = a > b
                                val bWins = b > a
                                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                    Row(
                                        modifier = Modifier.fillMaxWidth(),
                                        horizontalArrangement = Arrangement.SpaceBetween,
                                    ) {
                                        Text(
                                            text = "$a${if (aWins) " (+${a - b})" else ""}",
                                            style = MaterialTheme.typography.labelLarge,
                                            color = if (aWins) StatusGreen else TextPrimary,
                                        )
                                        Text(
                                            text = label,
                                            style = MaterialTheme.typography.labelMedium,
                                            fontWeight = if (isTotal) FontWeight.Bold else FontWeight.Medium,
                                            color = if (isTotal) CrimsonAccent else TextSecondary,
                                        )
                                        Text(
                                            text = "${if (bWins) "(+${b - a}) " else ""}$b",
                                            style = MaterialTheme.typography.labelLarge,
                                            color = if (bWins) StatusGreen else TextPrimary,
                                        )
                                    }
                                    Row(
                                        modifier = Modifier.fillMaxWidth(),
                                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                                    ) {
                                        Box(
                                            modifier = Modifier
                                                .weight(1f)
                                                .height(7.dp)
                                                .clip(RoundedCornerShape(4.dp))
                                                .background(CarbonBg),
                                            contentAlignment = Alignment.CenterEnd,
                                        ) {
                                            Box(
                                                modifier = Modifier
                                                    .fillMaxWidth((a / maxRef).coerceIn(0f, 1f))
                                                    .height(7.dp)
                                                    .clip(RoundedCornerShape(4.dp))
                                                    .background(if (aWins) StatusGreen else CrimsonAccent)
                                            )
                                        }
                                        Box(
                                            modifier = Modifier
                                                .weight(1f)
                                                .height(7.dp)
                                                .clip(RoundedCornerShape(4.dp))
                                                .background(CarbonBg),
                                            contentAlignment = Alignment.CenterStart,
                                        ) {
                                            Box(
                                                modifier = Modifier
                                                    .fillMaxWidth((b / maxRef).coerceIn(0f, 1f))
                                                    .height(7.dp)
                                                    .clip(RoundedCornerShape(4.dp))
                                                    .background(if (bWins) StatusGreen else Color(0xFF3B82F6))
                                            )
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                // Abilities (Principal & Oculta) — unified clickable cards (recalculates weaknesses!)
                if (state.activeGame.hasAbilities) {
                    item {
                        SectionPanel(s.abilitiesSectionTitle) {
                            Text(
                                text = s.tapAbilityHint,
                                style = MaterialTheme.typography.bodySmall,
                                color = TextSecondary,
                            )
                            Spacer(Modifier.height(10.dp))
                            if (isWide) {
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    horizontalArrangement = Arrangement.spacedBy(12.dp),
                                ) {
                                    CompareAbilitiesColumn(
                                        pokemon = left,
                                        selectedAbility = state.compareLeftAbility,
                                        primaryLabel = s.abilityPrimary,
                                        hiddenLabel = s.abilityHidden,
                                        activeLabel = s.activeTag,
                                        onSelect = { viewModel.selectCompareAbility(true, it) },
                                        modifier = Modifier.weight(1f),
                                    )
                                    CompareAbilitiesColumn(
                                        pokemon = right,
                                        selectedAbility = state.compareRightAbility,
                                        primaryLabel = s.abilityPrimary,
                                        hiddenLabel = s.abilityHidden,
                                        activeLabel = s.activeTag,
                                        onSelect = { viewModel.selectCompareAbility(false, it) },
                                        modifier = Modifier.weight(1f),
                                    )
                                }
                            } else {
                                Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                                    CompareAbilitiesColumn(
                                        pokemon = left,
                                        selectedAbility = state.compareLeftAbility,
                                        primaryLabel = s.abilityPrimary,
                                        hiddenLabel = s.abilityHidden,
                                        activeLabel = s.activeTag,
                                        onSelect = { viewModel.selectCompareAbility(true, it) },
                                    )
                                    HorizontalDivider(color = CarbonBorder)
                                    CompareAbilitiesColumn(
                                        pokemon = right,
                                        selectedAbility = state.compareRightAbility,
                                        primaryLabel = s.abilityPrimary,
                                        hiddenLabel = s.abilityHidden,
                                        activeLabel = s.activeTag,
                                        onSelect = { viewModel.selectCompareAbility(false, it) },
                                    )
                                }
                            }
                        }
                    }
                }

                // Defensive Weaknesses & Immunities
                item {
                    SectionPanel(s.weaknessesImmunitiesTitle) {
                        if (isWide) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.spacedBy(12.dp),
                            ) {
                                CompareDefenseColumn(
                                    pokemon = left,
                                    profile = state.compareLeftProfile,
                                    immunitiesLabel = s.immunitiesLabel,
                                    modifier = Modifier.weight(1f),
                                )
                                CompareDefenseColumn(
                                    pokemon = right,
                                    profile = state.compareRightProfile,
                                    immunitiesLabel = s.immunitiesLabel,
                                    modifier = Modifier.weight(1f),
                                )
                            }
                        } else {
                            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                                CompareDefenseColumn(left, state.compareLeftProfile, s.immunitiesLabel)
                                HorizontalDivider(color = CarbonBorder)
                                CompareDefenseColumn(right, state.compareRightProfile, s.immunitiesLabel)
                            }
                        }
                    }
                }
            }
        }
    }

    val targetSide = pickingLeft
    if (targetSide != null) {
        PokemonPickerSheet(
            pokemonList = state.allActiveCatalog,
            allFormsList = state.allFormsCatalog,
            spriteLoader = viewModel.spriteLoader,
            title = if (targetSide) "Pokémon A" else "Pokémon B",
            selectedFormId = if (targetSide) left?.formId else right?.formId,
            searchHint = s.pickerSearchHint,
            onlyCaughtLabel = s.onlyCaughtChip,
            includeFormsLabel = s.includeFormsChip,
            onSelect = { viewModel.setComparePokemon(targetSide, it) },
            onDismiss = { pickingLeft = null },
        )
    }
}

@Composable
private fun CompareAbilitiesColumn(
    pokemon: PokemonForm,
    selectedAbility: AbilityInfo?,
    primaryLabel: String,
    hiddenLabel: String,
    activeLabel: String,
    onSelect: (AbilityInfo) -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(modifier = modifier, verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text(
            text = pokemon.labeledName,
            style = MaterialTheme.typography.labelLarge,
            color = TextPrimary,
            fontWeight = FontWeight.SemiBold,
        )
        if (pokemon.allAbilities.isEmpty()) {
            Text("—", style = MaterialTheme.typography.bodySmall, color = TextMuted)
        } else {
            pokemon.allAbilities.forEach { (ab, isHidden) ->
                ClickableAbilityCard(
                    ability = ab,
                    isHidden = isHidden,
                    selected = selectedAbility?.id == ab.id,
                    primaryLabel = primaryLabel,
                    hiddenLabel = hiddenLabel,
                    activeLabel = activeLabel,
                    onClick = { onSelect(ab) },
                )
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun CompareDefenseColumn(
    pokemon: PokemonForm,
    profile: DefensiveProfile?,
    immunitiesLabel: String,
    modifier: Modifier = Modifier,
) {
    Column(modifier = modifier, verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text(
            text = pokemon.labeledName,
            style = MaterialTheme.typography.labelLarge,
            color = TextPrimary,
            fontWeight = FontWeight.SemiBold,
        )
        val weaknesses = profile?.weaknesses.orEmpty()
        val immunities = profile?.immunities.orEmpty()
        if (weaknesses.isEmpty()) {
            Text("—", style = MaterialTheme.typography.bodySmall, color = StatusGreen)
        } else {
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(6.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                weaknesses.forEach { (t, m) -> MultiplierBadge(t, m) }
            }
        }
        if (immunities.isNotEmpty()) {
            Text(immunitiesLabel, style = MaterialTheme.typography.labelSmall, color = Color(0xFF60A5FA))
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(6.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                immunities.forEach { t -> MultiplierBadge(t, 0.0) }
            }
        }
    }
}

@Composable
private fun CompareHeaderCard(
    pokemon: PokemonForm?,
    label: String,
    tapToChange: String,
    tapToPick: String,
    spriteLoader: SpriteLoader,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Surface(
        modifier = modifier
            .clip(RoundedCornerShape(14.dp))
            .clickable(onClick = onClick),
        shape = RoundedCornerShape(14.dp),
        color = CarbonSurface,
        border = BorderStroke(1.dp, CarbonBorder),
    ) {
        Column(
            modifier = Modifier.padding(12.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(label, style = MaterialTheme.typography.labelSmall, color = TextMuted)
                if (pokemon != null && !pokemon.isDefault) {
                    FormCategoryBadge(pokemon.formCategory)
                }
            }
            if (pokemon != null) {
                PokemonSprite(
                    spriteLoader = spriteLoader,
                    spritePath = pokemon.spritePath,
                    shinyPath = pokemon.shinyPath,
                    speciesId = pokemon.speciesId,
                    formId = pokemon.formId,
                    shiny = pokemon.shinyCaught,
                    contentDescription = pokemon.displayName,
                    size = 78.dp,
                )
                Text(
                    text = pokemon.labeledName,
                    style = MaterialTheme.typography.titleSmall,
                    textAlign = TextAlign.Center,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                Spacer(Modifier.height(4.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                    TypeBadge(pokemon.type1, compact = true)
                    pokemon.type2?.let { TypeBadge(it, compact = true) }
                }
                Spacer(Modifier.height(5.dp))
                Text(tapToChange, style = MaterialTheme.typography.labelSmall, color = CrimsonAccent)
            } else {
                Spacer(Modifier.height(24.dp))
                Text(tapToPick, style = MaterialTheme.typography.labelLarge, color = CrimsonAccent)
                Spacer(Modifier.height(24.dp))
            }
        }
    }
}
