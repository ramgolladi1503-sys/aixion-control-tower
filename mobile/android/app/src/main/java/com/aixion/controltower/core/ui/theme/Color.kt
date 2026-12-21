package com.aixion.controltower.core.ui.theme

import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color

/** Semantic colors for Control Tower's calm, high-clarity approval surfaces. */
internal data class TowerPalette(
    val canvas: Color,
    val surface: Color,
    val surfaceRaised: Color,
    val surfaceSubtle: Color,
    val ink: Color,
    val inkMuted: Color,
    val inkDisabled: Color,
    val line: Color,
    val brand: Color,
    val onBrand: Color,
    val positive: Color,
    val caution: Color,
    val danger: Color,
    val info: Color
)

internal val LightTowerPalette = TowerPalette(
    canvas = Color(0xFFF4F2EC),
    surface = Color(0xFFFBFAF6),
    surfaceRaised = Color(0xFFFFFFFF),
    surfaceSubtle = Color(0xFFEAE8E0),
    ink = Color(0xFF20241F),
    inkMuted = Color(0xFF596057),
    // Keep disabled labels readable while pairing them with a state label/icon.
    inkDisabled = Color(0xFF656B61),
    line = Color(0xFFD4D5CC),
    brand = Color(0xFF53664D),
    onBrand = Color(0xFFFFFFFF),
    positive = Color(0xFF286348),
    caution = Color(0xFF805600),
    danger = Color(0xFFA23F35),
    info = Color(0xFF3B6178)
)

/** Forged Dark obsidian palette recovered from PR119-PR122 (commit 963017e). */
internal val DarkTowerPalette = TowerPalette(
    canvas = Color(0xFF050608),
    surface = Color(0xFF111317),
    surfaceRaised = Color(0xFF16181D),
    surfaceSubtle = Color(0xFF1F2229),
    ink = Color(0xFFF5F7FA),
    inkMuted = Color(0xFF969DA9),
    // Lightened from historical #626977 to satisfy WCAG AA 4.5:1 on #111317 surface.
    inkDisabled = Color(0xFF8A92A0),
    line = Color(0xFF3B3F4A),
    brand = Color(0xFFF5F7FA),
    onBrand = Color(0xFF050608),
    positive = Color(0xFF84D5B4),
    caution = Color(0xFFE3B258),
    danger = Color(0xFFE87A7A),
    info = Color(0xFFC58AF9)
)

internal val LocalTowerPalette = staticCompositionLocalOf { DarkTowerPalette }

/** Legacy tokens match the exact Forged Dark values from commit 963017e. */
val TowerBackground = Color(0xFF050608)
val TowerSurface = Color(0xFF111317)
val TowerSurfaceRaised = Color(0xFF16181D)
val TowerSurfaceStrong = Color(0xFF1F2229)
val TowerBorder = Color(0xFF3B3F4A)
val TowerBorderSoft = Color(0xFF252932)
val TowerTextPrimary = Color(0xFFF5F7FA)
val TowerTextMuted = Color(0xFF969DA9)
val TowerTextSoft = Color(0xFF626977)
val TowerAccent = Color(0xFFF5F7FA)
val TowerAccentMuted = Color(0xFFC7CCD4)
val RiskLow = Color(0xFF84D5B4)
val RiskMedium = Color(0xFFE3B258)
val RiskHigh = Color(0xFFE89A68)
val RiskCritical = Color(0xFFE87A7A)
val RiskBlocked = Color(0xFFC58AF9)
