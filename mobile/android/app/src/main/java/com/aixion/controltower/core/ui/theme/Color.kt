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

/** Colorful Minimalism design tokens matching AixionLab concept art. */
object ColorfulMinimalismColors {
    val midnight = Color(0xFF080C18)
    val midnightSoft = Color(0xFF0B1020)
    val cardNavy = Color(0xFF12192E)
    val cardNavyElevated = Color(0xFF18213B)
    val surfaceSubtle = Color(0xFF1E2845)
    val outline = Color(0xFF2A3558)
    val outlineSoft = Color(0xFF202A47)
    val iris = Color(0xFF6D4AFF)
    val violet = Color(0xFF9B5CFF)
    val lavender = Color(0xFFA78BFA)
    val cyan = Color(0xFF22D3EE)
    val sky = Color(0xFF38BDF8)
    val skyDeep = Color(0xFF0EA5E9)
    val mint = Color(0xFF2DD4BF)
    val rose = Color(0xFFF472B6)
    val approve = Color(0xFF16A34A)
    val approveBright = Color(0xFF22C55E)
    val deny = Color(0xFFDC2626)
    val denyBright = Color(0xFFEF4444)
    val dangerText = Color(0xFFF87171)
    val textPrimary = Color(0xFFF4F7FF)
    val textSecondary = Color(0xFFA5B4D4)
    val textDisabled = Color(0xFF7F90B5)
}

/** Poket V4 / AixionLab-inspired design tokens mapped to Colorful Minimalism. */
object PoketV4Colors {
    val background = ColorfulMinimalismColors.midnight
    val surface = ColorfulMinimalismColors.cardNavy
    val surfaceRaised = ColorfulMinimalismColors.cardNavyElevated
    val accent = ColorfulMinimalismColors.sky
    val accentPressed = ColorfulMinimalismColors.skyDeep
    val textPrimary = ColorfulMinimalismColors.textPrimary
    val textSecondary = ColorfulMinimalismColors.textSecondary
    val border = ColorfulMinimalismColors.outline
    val success = ColorfulMinimalismColors.approveBright
    val warning = ColorfulMinimalismColors.lavender
    val danger = ColorfulMinimalismColors.dangerText
}

/** Colorful Minimalism deep midnight navy palette with iris/violet/cyan/sky accents. */
internal val DarkTowerPalette = TowerPalette(
    canvas = ColorfulMinimalismColors.midnight,
    surface = ColorfulMinimalismColors.cardNavy,
    surfaceRaised = ColorfulMinimalismColors.cardNavyElevated,
    surfaceSubtle = ColorfulMinimalismColors.surfaceSubtle,
    ink = ColorfulMinimalismColors.textPrimary,
    inkMuted = ColorfulMinimalismColors.textSecondary,
    // Keep disabled labels readable on #12192E/#18213B surfaces.
    inkDisabled = ColorfulMinimalismColors.textDisabled,
    line = ColorfulMinimalismColors.outline,
    brand = ColorfulMinimalismColors.sky,
    onBrand = ColorfulMinimalismColors.midnight,
    positive = ColorfulMinimalismColors.approveBright,
    caution = ColorfulMinimalismColors.lavender,
    danger = ColorfulMinimalismColors.dangerText,
    info = ColorfulMinimalismColors.cyan
)

internal val LocalTowerPalette = staticCompositionLocalOf { DarkTowerPalette }

/** Legacy tokens aligned to the Colorful Minimalism palette. */
val TowerBackground = ColorfulMinimalismColors.midnight
val TowerSurface = ColorfulMinimalismColors.cardNavy
val TowerSurfaceRaised = ColorfulMinimalismColors.cardNavyElevated
val TowerSurfaceStrong = ColorfulMinimalismColors.surfaceSubtle
val TowerBorder = ColorfulMinimalismColors.outline
val TowerBorderSoft = ColorfulMinimalismColors.outlineSoft
val TowerTextPrimary = ColorfulMinimalismColors.textPrimary
val TowerTextMuted = ColorfulMinimalismColors.textSecondary
val TowerTextSoft = ColorfulMinimalismColors.textDisabled
val TowerAccent = ColorfulMinimalismColors.sky
val TowerAccentMuted = ColorfulMinimalismColors.skyDeep
val RiskLow = ColorfulMinimalismColors.approveBright
val RiskMedium = ColorfulMinimalismColors.lavender
val RiskHigh = ColorfulMinimalismColors.rose
val RiskCritical = ColorfulMinimalismColors.dangerText
val RiskBlocked = ColorfulMinimalismColors.dangerText
