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

/** Poket V4 / AixionLab-inspired design tokens. */
object PoketV4Colors {
    val background = Color(0xFF090F11)
    val surface = Color(0xFF151D20)
    val surfaceRaised = Color(0xFF1D272A)
    val accent = Color(0xFFFF922B)
    val accentPressed = Color(0xFFDF7418)
    val textPrimary = Color(0xFFF5F1E9)
    val textSecondary = Color(0xFFA3ADB0)
    val border = Color(0xFF344044)
    val success = Color(0xFF52B788)
    val warning = Color(0xFFDDAA54)
    val danger = Color(0xFFE46D6D)
}

/** Poket V4 dark obsidian/charcoal palette with warm orange accent. */
internal val DarkTowerPalette = TowerPalette(
    canvas = PoketV4Colors.background,
    surface = PoketV4Colors.surface,
    surfaceRaised = PoketV4Colors.surfaceRaised,
    surfaceSubtle = Color(0xFF232F33),
    ink = PoketV4Colors.textPrimary,
    inkMuted = PoketV4Colors.textSecondary,
    // Keep disabled labels readable on #151D20/#1D272A surfaces.
    inkDisabled = Color(0xFF7D8A8E),
    line = PoketV4Colors.border,
    brand = PoketV4Colors.accent,
    onBrand = PoketV4Colors.background,
    positive = PoketV4Colors.success,
    caution = PoketV4Colors.warning,
    danger = PoketV4Colors.danger,
    info = PoketV4Colors.textSecondary
)

internal val LocalTowerPalette = staticCompositionLocalOf { DarkTowerPalette }

/** Legacy tokens aligned to the Poket V4 palette. */
val TowerBackground = PoketV4Colors.background
val TowerSurface = PoketV4Colors.surface
val TowerSurfaceRaised = PoketV4Colors.surfaceRaised
val TowerSurfaceStrong = Color(0xFF232F33)
val TowerBorder = PoketV4Colors.border
val TowerBorderSoft = Color(0xFF273236)
val TowerTextPrimary = PoketV4Colors.textPrimary
val TowerTextMuted = PoketV4Colors.textSecondary
val TowerTextSoft = Color(0xFF7D8A8E)
val TowerAccent = PoketV4Colors.accent
val TowerAccentMuted = PoketV4Colors.accentPressed
val RiskLow = PoketV4Colors.success
val RiskMedium = PoketV4Colors.warning
val RiskHigh = PoketV4Colors.accent
val RiskCritical = PoketV4Colors.danger
val RiskBlocked = PoketV4Colors.danger
