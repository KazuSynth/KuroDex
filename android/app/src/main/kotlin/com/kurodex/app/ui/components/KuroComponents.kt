package com.kurodex.app.ui.components

import androidx.compose.animation.Crossfade
import androidx.compose.animation.core.tween
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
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
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowForward
import androidx.compose.material.icons.rounded.Close
import androidx.compose.material.icons.rounded.Search
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.FilterQuality
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.kurodex.app.data.SpriteLoader
import com.kurodex.app.data.normalizeSearch
import com.kurodex.app.domain.i18n.KuroUiStrings
import com.kurodex.app.domain.model.AbilityInfo
import com.kurodex.app.domain.model.EvolutionStage
import com.kurodex.app.domain.model.GameContext
import com.kurodex.app.domain.model.PokemonForm
import com.kurodex.app.domain.model.TypeInfo
import com.kurodex.app.ui.theme.CarbonBg
import com.kurodex.app.ui.theme.CarbonBorder
import com.kurodex.app.ui.theme.CarbonCard
import com.kurodex.app.ui.theme.CarbonCardElevated
import com.kurodex.app.ui.theme.CarbonSurface
import com.kurodex.app.ui.theme.CrimsonAccent
import com.kurodex.app.ui.theme.CrimsonDarkBg
import com.kurodex.app.ui.theme.StatusAmber
import com.kurodex.app.ui.theme.StatusBlue
import com.kurodex.app.ui.theme.StatusGold
import com.kurodex.app.ui.theme.StatusGreen
import com.kurodex.app.ui.theme.TextMuted
import com.kurodex.app.ui.theme.TextPrimary
import com.kurodex.app.ui.theme.TextSecondary
import com.kurodex.app.ui.theme.parseHexColor

@Composable
fun PokemonSprite(
    spriteLoader: SpriteLoader,
    spritePath: String,
    shinyPath: String,
    speciesId: Int,
    shiny: Boolean,
    contentDescription: String,
    modifier: Modifier = Modifier,
    size: Dp = 64.dp,
    formId: Int = speciesId,
    animateTransition: Boolean = false,
) {
    val activePath = if (shiny && shinyPath.isNotBlank()) shinyPath else spritePath
    val targetPx = with(LocalDensity.current) { size.roundToPx() }
    var bitmap by remember(activePath, formId, speciesId, shiny, targetPx) {
        mutableStateOf<ImageBitmap?>(
            spriteLoader.getCached(
                relativePath = activePath,
                formId = formId,
                speciesId = speciesId,
                shiny = shiny,
                targetPx = targetPx,
            )
        )
    }

    LaunchedEffect(activePath, formId, speciesId, shiny, targetPx) {
        if (bitmap == null) {
            bitmap = spriteLoader.load(
                relativePath = activePath,
                formId = formId,
                speciesId = speciesId,
                shiny = shiny,
                targetPx = targetPx,
            )
        }
    }

    Box(
        modifier = modifier.size(size),
        contentAlignment = Alignment.Center,
    ) {
        if (animateTransition) {
            Crossfade(
                targetState = bitmap,
                animationSpec = tween(durationMillis = 150),
                label = "sprite_crossfade",
            ) { img ->
                PokemonSpriteImageOrPlaceholder(
                    img = img,
                    speciesId = speciesId,
                    contentDescription = contentDescription,
                    size = size,
                    filterQuality = FilterQuality.Medium,
                )
            }
        } else {
            PokemonSpriteImageOrPlaceholder(
                img = bitmap,
                speciesId = speciesId,
                contentDescription = contentDescription,
                size = size,
                filterQuality = FilterQuality.Low,
            )
        }
    }
}

@Composable
private fun PokemonSpriteImageOrPlaceholder(
    img: ImageBitmap?,
    speciesId: Int,
    contentDescription: String,
    size: Dp,
    filterQuality: FilterQuality,
) {
    if (img != null) {
        Image(
            bitmap = img,
            contentDescription = contentDescription,
            contentScale = ContentScale.Fit,
            filterQuality = filterQuality,
            modifier = Modifier.size(size),
        )
    } else {
        Box(
            modifier = Modifier
                .size(size * 0.72f)
                .clip(CircleShape)
                .background(CarbonCardElevated),
            contentAlignment = Alignment.Center,
        ) {
            Text(
                text = "#%03d".format(speciesId),
                style = MaterialTheme.typography.labelSmall,
                color = TextMuted,
            )
        }
    }
}

@Composable
fun MiniPokeballIndicator(
    caught: Boolean,
    shiny: Boolean,
    modifier: Modifier = Modifier,
    size: Dp = 18.dp,
) {
    Canvas(modifier = modifier.size(size)) {
        val r = this.size.minDimension / 2f
        val center = Offset(r, r)
        val strokePx = 1.6.dp.toPx()

        if (!caught && !shiny) {
            drawCircle(
                color = CarbonBorder,
                radius = r - strokePx,
                center = center,
                style = Stroke(width = strokePx),
            )
            drawLine(
                color = CarbonBorder,
                start = Offset(strokePx, r),
                end = Offset(this.size.width - strokePx, r),
                strokeWidth = strokePx,
            )
            drawCircle(
                color = CarbonBg,
                radius = r * 0.28f,
                center = center,
            )
            drawCircle(
                color = CarbonBorder,
                radius = r * 0.28f,
                center = center,
                style = Stroke(width = strokePx * 0.9f),
            )
        } else {
            val topColor = if (shiny) StatusGold else CrimsonAccent
            val bottomColor = Color(0xFFF3F4F6)
            val outlineColor = Color(0xFF181A1F)

            // Top hemisphere
            drawArc(
                color = topColor,
                startAngle = 180f,
                sweepAngle = 180f,
                useCenter = true,
                topLeft = Offset(strokePx * 0.5f, strokePx * 0.5f),
                size = Size(this.size.width - strokePx, this.size.height - strokePx),
            )
            // Bottom hemisphere
            drawArc(
                color = bottomColor,
                startAngle = 0f,
                sweepAngle = 180f,
                useCenter = true,
                topLeft = Offset(strokePx * 0.5f, strokePx * 0.5f),
                size = Size(this.size.width - strokePx, this.size.height - strokePx),
            )
            // Center band + border
            drawLine(
                color = outlineColor,
                start = Offset(strokePx * 0.5f, r),
                end = Offset(this.size.width - strokePx * 0.5f, r),
                strokeWidth = strokePx * 1.15f,
            )
            drawCircle(
                color = outlineColor,
                radius = r - strokePx * 0.5f,
                center = center,
                style = Stroke(width = strokePx),
            )
            // Center button
            drawCircle(
                color = bottomColor,
                radius = r * 0.3f,
                center = center,
            )
            drawCircle(
                color = outlineColor,
                radius = r * 0.3f,
                center = center,
                style = Stroke(width = strokePx * 0.9f),
            )
        }
    }
}

@Composable
fun FormCategoryBadge(
    formCategory: String,
    modifier: Modifier = Modifier,
) {
    val (label, color) = when (formCategory) {
        "mega" -> "MEGA" to Color(0xFFEC4899)
        "gmax" -> "G-MAX" to Color(0xFFE11D48)
        "regional" -> "REG" to Color(0xFF38BDF8)
        "special" -> "ESP" to StatusAmber
        else -> return
    }
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(4.dp),
        color = color.copy(alpha = 0.22f),
        border = BorderStroke(1.dp, color.copy(alpha = 0.8f)),
    ) {
        Text(
            text = label,
            fontSize = 9.sp,
            fontWeight = FontWeight.Bold,
            color = color,
            maxLines = 1,
            modifier = Modifier.padding(horizontal = 4.dp, vertical = 1.dp),
        )
    }
}

@Composable
fun DsPokemonListRow(
    pokemon: PokemonForm,
    spriteLoader: SpriteLoader,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    subtitle: String? = null,
    highlighted: Boolean = false,
    trailing: (@Composable () -> Unit)? = null,
) {
    val borderColor = when {
        highlighted -> CrimsonAccent
        pokemon.shinyCaught -> StatusGold.copy(alpha = 0.5f)
        pokemon.caught -> StatusGreen.copy(alpha = 0.42f)
        else -> CarbonBorder
    }
    Surface(
        shape = RoundedCornerShape(10.dp),
        color = if (highlighted) CrimsonDarkBg else CarbonSurface,
        border = BorderStroke(1.dp, borderColor),
        modifier = modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(10.dp))
            .clickable(onClick = onClick),
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 7.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            MiniPokeballIndicator(
                caught = pokemon.caught,
                shiny = pokemon.shinyCaught,
                size = 18.dp,
            )
            Spacer(Modifier.width(8.dp))
            PokemonSprite(
                spriteLoader = spriteLoader,
                spritePath = pokemon.spritePath,
                shinyPath = pokemon.shinyPath,
                speciesId = pokemon.speciesId,
                formId = pokemon.formId,
                shiny = pokemon.shinyCaught,
                contentDescription = pokemon.displayName,
                size = 42.dp,
            )
            Spacer(Modifier.width(9.dp))
            Column(modifier = Modifier.weight(1f)) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(5.dp),
                ) {
                    Text(
                        text = pokemon.dexNumberStr,
                        style = MaterialTheme.typography.labelSmall,
                        color = TextMuted,
                        fontWeight = FontWeight.Bold,
                    )
                    Text(
                        text = if (pokemon.nickname.isNotBlank()) "${pokemon.displayName} · \"${pokemon.nickname}\"" else pokemon.displayName,
                        style = MaterialTheme.typography.titleSmall,
                        color = TextPrimary,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.weight(1f, fill = false),
                    )
                    if (!pokemon.isDefault) {
                        FormCategoryBadge(pokemon.formCategory)
                    }
                }
                Spacer(Modifier.height(3.dp))
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(5.dp),
                ) {
                    TypeBadge(pokemon.type1, compact = true)
                    pokemon.type2?.let { TypeBadge(it, compact = true) }
                    if (!subtitle.isNullOrBlank()) {
                        Text(
                            text = subtitle,
                            style = MaterialTheme.typography.labelSmall,
                            color = TextSecondary,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                            modifier = Modifier.padding(start = 2.dp),
                        )
                    }
                }
            }
            if (trailing != null) {
                Spacer(Modifier.width(6.dp))
                trailing()
            } else {
                Spacer(Modifier.width(6.dp))
                Text(
                    text = "BST ${pokemon.bst}",
                    style = MaterialTheme.typography.labelSmall,
                    fontWeight = FontWeight.SemiBold,
                    color = TextSecondary,
                )
            }
        }
    }
}

@Composable
fun ClickableAbilityCard(
    ability: AbilityInfo,
    isHidden: Boolean,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    primaryLabel: String = "Principal",
    hiddenLabel: String = "Oculta",
    activeLabel: String = "Activa",
) {
    val badgeColor = if (isHidden) StatusAmber else StatusBlue
    Surface(
        shape = RoundedCornerShape(10.dp),
        color = if (selected) CrimsonDarkBg else CarbonCard,
        border = BorderStroke(
            width = if (selected) 1.5.dp else 1.dp,
            color = if (selected) CrimsonAccent else CarbonBorder,
        ),
        modifier = modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(10.dp))
            .clickable(onClick = onClick),
    ) {
        Column(modifier = Modifier.padding(horizontal = 11.dp, vertical = 9.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(7.dp),
            ) {
                Surface(
                    shape = RoundedCornerShape(5.dp),
                    color = badgeColor.copy(alpha = 0.2f),
                    border = BorderStroke(1.dp, badgeColor.copy(alpha = 0.7f)),
                ) {
                    Text(
                        text = if (isHidden) hiddenLabel else primaryLabel,
                        fontSize = 10.sp,
                        fontWeight = FontWeight.Bold,
                        color = badgeColor,
                        modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp),
                    )
                }
                Text(
                    text = ability.name,
                    style = MaterialTheme.typography.titleSmall,
                    color = TextPrimary,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.weight(1f),
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                if (selected) {
                    Surface(
                        shape = RoundedCornerShape(5.dp),
                        color = CrimsonAccent,
                    ) {
                        Text(
                            text = activeLabel,
                            fontSize = 10.sp,
                            fontWeight = FontWeight.Bold,
                            color = Color.White,
                            modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp),
                        )
                    }
                }
            }
            if (ability.description.isNotBlank()) {
                Spacer(Modifier.height(5.dp))
                Text(
                    text = ability.description,
                    style = MaterialTheme.typography.bodySmall,
                    color = TextSecondary,
                )
            }
        }
    }
}

@Composable
fun TypeBadge(
    typeInfo: TypeInfo,
    modifier: Modifier = Modifier,
    compact: Boolean = false,
) {
    val bg = parseHexColor(typeInfo.colorHex)
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(6.dp),
        color = bg.copy(alpha = 0.22f),
        border = BorderStroke(1.dp, bg.copy(alpha = 0.75f)),
    ) {
        Text(
            text = typeInfo.name,
            color = TextPrimary,
            fontSize = if (compact) 10.sp else 11.sp,
            fontWeight = FontWeight.SemiBold,
            maxLines = 1,
            modifier = Modifier.padding(
                horizontal = if (compact) 6.dp else 8.dp,
                vertical = if (compact) 2.dp else 3.dp,
            ),
        )
    }
}

@Composable
fun MultiplierBadge(
    typeInfo: TypeInfo,
    multiplier: Double,
    modifier: Modifier = Modifier,
) {
    val typeColor = parseHexColor(typeInfo.colorHex)
    val multText = when (multiplier) {
        0.0 -> "0×"
        0.25 -> "¼×"
        0.5 -> "½×"
        2.0 -> "2×"
        4.0 -> "4×"
        else -> "${"%.2f".format(multiplier).trimEnd('0').trimEnd('.')}×"
    }
    val multColor = when {
        multiplier == 0.0 -> StatusBlue
        multiplier >= 4.0 -> Color(0xFFFF4D4D)
        multiplier > 1.0 -> CrimsonAccent
        multiplier <= 0.25 -> StatusGreen
        else -> Color(0xFF4ADE80)
    }
    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(8.dp),
        color = CarbonCard,
        border = BorderStroke(1.dp, typeColor.copy(alpha = 0.5f)),
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(5.dp),
        ) {
            Box(
                modifier = Modifier
                    .size(8.dp)
                    .clip(CircleShape)
                    .background(typeColor)
            )
            Text(
                text = typeInfo.name,
                style = MaterialTheme.typography.labelMedium,
                color = TextPrimary,
            )
            Text(
                text = multText,
                style = MaterialTheme.typography.labelMedium,
                fontWeight = FontWeight.Bold,
                color = multColor,
            )
        }
    }
}

@Composable
fun StatBarRow(
    label: String,
    value: Int,
    maxValue: Int = 200,
    modifier: Modifier = Modifier,
) {
    val fraction = (value.toFloat() / maxValue.toFloat()).coerceIn(0f, 1f)
    val barColor = when {
        value >= 120 -> Color(0xFF22C55E)
        value >= 90 -> Color(0xFF84CC16)
        value >= 65 -> StatusAmber
        else -> CrimsonAccent
    }
    Row(
        modifier = modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            text = label,
            style = MaterialTheme.typography.labelMedium,
            color = TextSecondary,
            modifier = Modifier.width(62.dp),
        )
        Text(
            text = value.toString(),
            style = MaterialTheme.typography.labelLarge,
            color = TextPrimary,
            textAlign = TextAlign.End,
            modifier = Modifier.width(34.dp),
        )
        Spacer(Modifier.width(10.dp))
        Box(
            modifier = Modifier
                .weight(1f)
                .height(8.dp)
                .clip(RoundedCornerShape(4.dp))
                .background(CarbonBg)
        ) {
            Box(
                modifier = Modifier
                    .fillMaxWidth(fraction)
                    .height(8.dp)
                    .clip(RoundedCornerShape(4.dp))
                    .background(barColor)
            )
        }
    }
}

@Composable
fun KuroSearchField(
    value: String,
    onValueChange: (String) -> Unit,
    placeholder: String,
    modifier: Modifier = Modifier,
) {
    OutlinedTextField(
        value = value,
        onValueChange = onValueChange,
        placeholder = { Text(placeholder, color = TextMuted, maxLines = 1, overflow = TextOverflow.Ellipsis) },
        singleLine = true,
        leadingIcon = { Icon(Icons.Rounded.Search, contentDescription = null, tint = TextSecondary) },
        trailingIcon = {
            if (value.isNotEmpty()) {
                IconButton(onClick = { onValueChange("") }) {
                    Icon(Icons.Rounded.Close, contentDescription = "Limpiar búsqueda", tint = TextSecondary)
                }
            }
        },
        shape = RoundedCornerShape(12.dp),
        colors = OutlinedTextFieldDefaults.colors(
            focusedContainerColor = CarbonCard,
            unfocusedContainerColor = CarbonCard,
            focusedBorderColor = CrimsonAccent,
            unfocusedBorderColor = CarbonBorder,
            focusedTextColor = TextPrimary,
            unfocusedTextColor = TextPrimary,
            cursorColor = CrimsonAccent,
        ),
        modifier = modifier.fillMaxWidth(),
    )
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun EvolutionTreeSection(
    stages: List<EvolutionStage>,
    currentFormId: Int,
    shiny: Boolean,
    spriteLoader: SpriteLoader,
    onStageClick: (EvolutionStage) -> Unit,
    branchedFmt: String = "Evoluciona en (%d formas)",
) {
    if (stages.isEmpty()) return

    // Index stages by defaultFormId so appended Mega/Primal/G-Max nodes
    // (which share speciesId with their base stage) never collide or loop!
    val baseFormBySpecies = LinkedHashMap<Int, Int>()
    for (st in stages) {
        if (st.speciesId !in baseFormBySpecies) {
            baseFormBySpecies[st.speciesId] = st.defaultFormId
        }
    }

    val childrenByFormId = LinkedHashMap<Int?, MutableList<EvolutionStage>>()
    for (stage in stages) {
        val parentFormId = when {
            stage.evolvesFromSpeciesId == null -> null
            stage.evolvesFromSpeciesId == stage.speciesId -> {
                val baseForm = baseFormBySpecies[stage.speciesId]
                if (baseForm != null && baseForm != stage.defaultFormId) baseForm else null
            }
            else -> baseFormBySpecies[stage.evolvesFromSpeciesId]
        }
        childrenByFormId.getOrPut(parentFormId) { mutableListOf() }.add(stage)
    }

    val roots = childrenByFormId[null].orEmpty()

    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        for (root in roots) {
            val level1 = childrenByFormId[root.defaultFormId].orEmpty()
            if (level1.size >= 3) {
                Column(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    EvolutionStageCard(
                        stage = root,
                        isSelected = root.defaultFormId == currentFormId,
                        shiny = shiny,
                        spriteLoader = spriteLoader,
                        onClick = onStageClick,
                    )
                    Text(
                        text = branchedFmt.format(level1.size),
                        style = MaterialTheme.typography.labelMedium,
                        color = TextSecondary,
                    )
                    FlowRow(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally),
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        level1.forEach { child ->
                            EvolutionStageCard(
                                stage = child,
                                isSelected = child.defaultFormId == currentFormId,
                                shiny = shiny,
                                spriteLoader = spriteLoader,
                                onClick = onStageClick,
                                showCondition = true,
                            )
                        }
                    }
                }
            } else {
                val paths = buildEvolutionPathsByForm(root, childrenByFormId, emptySet())
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    for (path in paths) {
                        FlowRow(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.spacedBy(6.dp),
                            verticalArrangement = Arrangement.spacedBy(8.dp),
                            itemVerticalAlignment = Alignment.CenterVertically,
                        ) {
                            path.forEachIndexed { idx, stage ->
                                if (idx > 0) {
                                    Column(
                                        horizontalAlignment = Alignment.CenterHorizontally,
                                        modifier = Modifier.padding(horizontal = 2.dp),
                                    ) {
                                        Icon(
                                            Icons.AutoMirrored.Rounded.ArrowForward,
                                            contentDescription = null,
                                            tint = CrimsonAccent,
                                            modifier = Modifier.size(16.dp),
                                        )
                                        if (stage.evolutionDetail.isNotBlank()) {
                                            Text(
                                                text = stage.evolutionDetail,
                                                style = MaterialTheme.typography.labelSmall,
                                                color = TextSecondary,
                                                textAlign = TextAlign.Center,
                                                maxLines = 2,
                                                overflow = TextOverflow.Ellipsis,
                                                modifier = Modifier.width(78.dp),
                                            )
                                        }
                                    }
                                }
                                EvolutionStageCard(
                                    stage = stage,
                                    isSelected = stage.defaultFormId == currentFormId,
                                    shiny = shiny,
                                    spriteLoader = spriteLoader,
                                    onClick = onStageClick,
                                    showCondition = false,
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}

private fun buildEvolutionPathsByForm(
    node: EvolutionStage,
    childrenMap: Map<Int?, List<EvolutionStage>>,
    visited: Set<Int>,
): List<List<EvolutionStage>> {
    if (node.defaultFormId in visited) return listOf(listOf(node))
    val nextVisited = visited + node.defaultFormId
    val children = childrenMap[node.defaultFormId].orEmpty()
    if (children.isEmpty()) return listOf(listOf(node))
    return children.flatMap { child ->
        buildEvolutionPathsByForm(child, childrenMap, nextVisited).map { subPath -> listOf(node) + subPath }
    }
}

@Composable
private fun EvolutionStageCard(
    stage: EvolutionStage,
    isSelected: Boolean,
    shiny: Boolean,
    spriteLoader: SpriteLoader,
    onClick: (EvolutionStage) -> Unit,
    showCondition: Boolean = false,
) {
    Surface(
        shape = RoundedCornerShape(10.dp),
        color = if (isSelected) CrimsonDarkBg else CarbonCard,
        border = BorderStroke(1.dp, if (isSelected) CrimsonAccent else CarbonBorder),
        modifier = Modifier
            .clip(RoundedCornerShape(10.dp))
            .clickable { onClick(stage) }
            .width(if (showCondition) 106.dp else 94.dp),
    ) {
        Column(
            modifier = Modifier.padding(8.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            PokemonSprite(
                spriteLoader = spriteLoader,
                spritePath = stage.spritePath,
                shinyPath = stage.shinyPath,
                speciesId = stage.speciesId,
                formId = stage.defaultFormId,
                shiny = shiny,
                contentDescription = stage.name,
                size = 50.dp,
            )
            Text(
                text = stage.dexNumberStr,
                style = MaterialTheme.typography.labelSmall,
                color = TextMuted,
            )
            Text(
                text = stage.name,
                style = MaterialTheme.typography.labelMedium,
                fontWeight = FontWeight.SemiBold,
                color = TextPrimary,
                textAlign = TextAlign.Center,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )
            if (showCondition && stage.evolutionDetail.isNotBlank()) {
                Spacer(Modifier.height(3.dp))
                Text(
                    text = stage.evolutionDetail,
                    style = MaterialTheme.typography.labelSmall,
                    color = StatusAmber,
                    textAlign = TextAlign.Center,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun GenerationPickerSheet(
    generations: List<GameContext>,
    selectedId: Int,
    title: String = "Seleccionar Generación",
    searchHint: String = "Buscar generación o región (ej. Teselia, Gen V)...",
    globalSub: String = "1,296 formas · Regionales, Megas y Gigamax",
    upToPrefix: String = "Hasta",
    activeLabel: String = "Activa",
    onSelect: (GameContext) -> Unit,
    onDismiss: () -> Unit,
) {
    var query by remember { mutableStateOf("") }
    val filtered = remember(generations, query) {
        val norm = normalizeSearch(query)
        if (norm.isEmpty()) generations
        else generations.filter {
            norm in normalizeSearch("${it.name} ${it.shortName} ${it.regionTitle} gen ${it.generationId}")
        }
    }

    ModalBottomSheet(
        onDismissRequest = onDismiss,
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
        containerColor = CarbonSurface,
        contentColor = TextPrimary,
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .imePadding()
                .padding(horizontal = 16.dp)
                .padding(bottom = 24.dp),
        ) {
            Text(title, style = MaterialTheme.typography.titleLarge)
            Spacer(Modifier.height(10.dp))
            KuroSearchField(
                value = query,
                onValueChange = { query = it },
                placeholder = searchHint,
            )
            Spacer(Modifier.height(10.dp))
            LazyColumn(
                modifier = Modifier.heightIn(max = 420.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                items(filtered, key = { it.id }) { gen ->
                    val isSelected = gen.id == selectedId
                    Surface(
                        shape = RoundedCornerShape(10.dp),
                        color = if (isSelected) CrimsonDarkBg else CarbonCard,
                        border = BorderStroke(1.dp, if (isSelected) CrimsonAccent else CarbonBorder),
                        modifier = Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(10.dp))
                            .clickable {
                                onSelect(gen)
                                onDismiss()
                            },
                    ) {
                        Row(
                            modifier = Modifier.padding(horizontal = 14.dp, vertical = 12.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween,
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    text = gen.name,
                                    style = MaterialTheme.typography.titleSmall,
                                    color = TextPrimary,
                                )
                                Text(
                                    text = if (gen.isGlobalCatalog) globalSub
                                    else "$upToPrefix #${gen.maxSpeciesId} · ${gen.regionTitle}",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = TextSecondary,
                                )
                            }
                            if (isSelected) {
                                Surface(
                                    shape = RoundedCornerShape(6.dp),
                                    color = CrimsonAccent,
                                ) {
                                    Text(
                                        text = activeLabel,
                                        style = MaterialTheme.typography.labelSmall,
                                        color = Color.White,
                                        modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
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

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun LanguagePickerSheet(
    selectedPref: String,
    activeLang: String,
    strings: KuroUiStrings,
    onSelect: (String) -> Unit,
    onDismiss: () -> Unit,
) {
    val activeLabel = when (activeLang) {
        "pt_BR" -> strings.langPtBr
        "en" -> strings.langEn
        else -> strings.langEs
    }
    val options = listOf(
        Triple("auto", strings.langAuto, activeLabel),
        Triple("es", strings.langEs, "ES"),
        Triple("pt_BR", strings.langPtBr, "PT-BR"),
        Triple("en", strings.langEn, "EN"),
    )

    ModalBottomSheet(
        onDismissRequest = onDismiss,
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
        containerColor = CarbonSurface,
        contentColor = TextPrimary,
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp)
                .padding(bottom = 26.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text(strings.langTitle, style = MaterialTheme.typography.titleLarge)
            Spacer(Modifier.height(2.dp))
            options.forEach { (code, label, subtitle) ->
                val isSelected = selectedPref == code
                Surface(
                    shape = RoundedCornerShape(10.dp),
                    color = if (isSelected) CrimsonDarkBg else CarbonCard,
                    border = BorderStroke(1.dp, if (isSelected) CrimsonAccent else CarbonBorder),
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(10.dp))
                        .clickable {
                            onSelect(code)
                            onDismiss()
                        },
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 14.dp, vertical = 12.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween,
                    ) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text(
                                text = label,
                                style = MaterialTheme.typography.titleSmall,
                                color = TextPrimary,
                            )
                            Text(
                                text = subtitle,
                                style = MaterialTheme.typography.bodySmall,
                                color = TextSecondary,
                            )
                        }
                        if (isSelected) {
                            Surface(
                                shape = RoundedCornerShape(6.dp),
                                color = CrimsonAccent,
                            ) {
                                Text(
                                    text = strings.activeTag,
                                    style = MaterialTheme.typography.labelSmall,
                                    color = Color.White,
                                    modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp),
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun PokemonPickerSheet(
    pokemonList: List<PokemonForm>,
    spriteLoader: SpriteLoader,
    title: String = "Seleccionar Pokémon",
    allFormsList: List<PokemonForm>? = null,
    selectedFormId: Int? = null,
    searchHint: String = "Buscar por nombre, #número, forma o tipo...",
    onlyCaughtLabel: String = "Solo capturados",
    includeFormsLabel: String = "Formas (Reg/Mega/G-Max)",
    onSelect: (PokemonForm) -> Unit,
    onDismiss: () -> Unit,
) {
    var query by remember { mutableStateOf("") }
    var onlyCaught by remember { mutableStateOf(false) }
    var includeAltForms by remember { mutableStateOf(false) }

    val sourceList = if (includeAltForms && !allFormsList.isNullOrEmpty()) allFormsList else pokemonList

    val filtered = remember(sourceList, query, onlyCaught) {
        val norm = normalizeSearch(query)
        sourceList.filter { p ->
            if (onlyCaught && !p.caught) return@filter false
            if (norm.isEmpty()) return@filter true
            norm in normalizeSearch(
                "${p.speciesId} ${p.dexNumberStr} ${p.displayName} ${p.nameEn} ${p.formName} ${p.type1.name} ${p.type2?.name ?: ""} ${p.nickname}"
            )
        }
    }

    ModalBottomSheet(
        onDismissRequest = onDismiss,
        sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true),
        containerColor = CarbonSurface,
        contentColor = TextPrimary,
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .imePadding()
                .padding(horizontal = 16.dp)
                .padding(bottom = 24.dp),
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(title, style = MaterialTheme.typography.titleLarge)
                Text(
                    text = "${filtered.size} Pokémon",
                    style = MaterialTheme.typography.labelMedium,
                    color = TextSecondary,
                )
            }
            Spacer(Modifier.height(10.dp))
            KuroSearchField(
                value = query,
                onValueChange = { query = it },
                placeholder = searchHint,
            )
            Spacer(Modifier.height(8.dp))
            Row(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                FilterChip(
                    selected = onlyCaught,
                    onClick = { onlyCaught = !onlyCaught },
                    label = { Text(onlyCaughtLabel, maxLines = 1) },
                    colors = FilterChipDefaults.filterChipColors(
                        containerColor = CarbonCard,
                        labelColor = TextSecondary,
                        selectedContainerColor = CrimsonAccent,
                        selectedLabelColor = Color.White,
                    ),
                    border = FilterChipDefaults.filterChipBorder(
                        enabled = true,
                        selected = onlyCaught,
                        borderColor = CarbonBorder,
                        selectedBorderColor = CrimsonAccent,
                    ),
                )
                if (!allFormsList.isNullOrEmpty() && allFormsList.size > pokemonList.size) {
                    FilterChip(
                        selected = includeAltForms,
                        onClick = { includeAltForms = !includeAltForms },
                        label = { Text(includeFormsLabel, maxLines = 1) },
                        colors = FilterChipDefaults.filterChipColors(
                            containerColor = CarbonCard,
                            labelColor = TextSecondary,
                            selectedContainerColor = CrimsonAccent,
                            selectedLabelColor = Color.White,
                        ),
                        border = FilterChipDefaults.filterChipBorder(
                            enabled = true,
                            selected = includeAltForms,
                            borderColor = CarbonBorder,
                            selectedBorderColor = CrimsonAccent,
                        ),
                    )
                }
            }
            Spacer(Modifier.height(8.dp))
            LazyColumn(
                modifier = Modifier.heightIn(max = 460.dp),
                contentPadding = PaddingValues(bottom = 12.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                items(filtered, key = { it.formId }, contentType = { "picker_row" }) { mon ->
                    DsPokemonListRow(
                        pokemon = mon,
                        spriteLoader = spriteLoader,
                        highlighted = selectedFormId != null && mon.formId == selectedFormId,
                        onClick = {
                            onSelect(mon)
                            onDismiss()
                        },
                    )
                }
            }
        }
    }
}

@Composable
fun SectionPanel(
    title: String,
    modifier: Modifier = Modifier,
    trailing: (@Composable () -> Unit)? = null,
    content: @Composable () -> Unit,
) {
    Surface(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(14.dp),
        color = CarbonSurface,
        border = BorderStroke(1.dp, CarbonBorder),
    ) {
        Column(modifier = Modifier.padding(14.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                Text(
                    text = title,
                    style = MaterialTheme.typography.titleSmall,
                    color = TextPrimary,
                )
                trailing?.invoke()
            }
            HorizontalDivider(
                modifier = Modifier.padding(vertical = 10.dp),
                color = CarbonBorder,
            )
            content()
        }
    }
}
