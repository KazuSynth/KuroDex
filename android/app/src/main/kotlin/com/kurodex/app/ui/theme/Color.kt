package com.kurodex.app.ui.theme

import androidx.compose.ui.graphics.Color

val CarbonBg = Color(0xFF0D0F12)
val CarbonSurface = Color(0xFF14171C)
val CarbonCard = Color(0xFF1A1E24)
val CarbonCardElevated = Color(0xFF21262E)
val CarbonBorder = Color(0xFF262B34)
val CarbonBorderSubtle = Color(0xFF303744)

val CrimsonAccent = Color(0xFFDC2626)
val CrimsonHover = Color(0xFFEF4444)
val CrimsonDarkBg = Color(0xFF2A1417)
val CrimsonBorder = Color(0xFF592026)

val TextPrimary = Color(0xFFF3F4F6)
val TextSecondary = Color(0xFF9CA3AF)
val TextMuted = Color(0xFF6B7280)

val StatusGreen = Color(0xFF22C55E)
val StatusGreenBg = Color(0xFF13261C)
val StatusAmber = Color(0xFFF59E0B)
val StatusAmberBg = Color(0xFF2A2012)
val StatusGold = Color(0xFFFACC15)
val StatusBlue = Color(0xFF3B82F6)
val StatusPurple = Color(0xFFA855F7)

fun parseHexColor(hex: String, fallback: Color = CrimsonAccent): Color {
    return runCatching {
        val clean = hex.trim().removePrefix("#")
        val parsed = clean.toLong(16)
        when (clean.length) {
            6 -> Color(0xFF000000 or parsed)
            8 -> Color(parsed)
            else -> fallback
        }
    }.getOrDefault(fallback)
}
