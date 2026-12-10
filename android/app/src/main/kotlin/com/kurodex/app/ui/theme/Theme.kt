package com.kurodex.app.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val KuroDarkColorScheme = darkColorScheme(
    primary = CrimsonAccent,
    onPrimary = Color.White,
    primaryContainer = CrimsonDarkBg,
    onPrimaryContainer = TextPrimary,
    secondary = CrimsonHover,
    onSecondary = Color.White,
    secondaryContainer = CarbonCardElevated,
    onSecondaryContainer = TextPrimary,
    tertiary = StatusGreen,
    onTertiary = CarbonBg,
    background = CarbonBg,
    onBackground = TextPrimary,
    surface = CarbonSurface,
    onSurface = TextPrimary,
    surfaceVariant = CarbonCard,
    onSurfaceVariant = TextSecondary,
    surfaceContainerLowest = CarbonBg,
    surfaceContainerLow = CarbonSurface,
    surfaceContainer = CarbonCard,
    surfaceContainerHigh = CarbonCardElevated,
    surfaceContainerHighest = Color(0xFF282E38),
    outline = CarbonBorder,
    outlineVariant = CarbonBorderSubtle,
    error = CrimsonHover,
    onError = Color.White,
)

@Composable
fun KuroDexTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = KuroDarkColorScheme,
        typography = KuroTypography,
        content = content,
    )
}
