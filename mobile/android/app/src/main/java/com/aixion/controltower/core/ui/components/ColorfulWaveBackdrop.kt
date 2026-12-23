package com.aixion.controltower.core.ui.components

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.unit.dp
import com.aixion.controltower.core.ui.theme.ColorfulMinimalismColors

/**
 * Pure Compose Canvas abstract wave artwork for the Colorful Minimalism theme.
 *
 * Uses static bezier curves so it stays calm, crisp, battery-friendly, and
 * naturally respects reduced-motion preferences with zero external assets.
 */
@Composable
fun ColorfulWaveBackdrop(
    modifier: Modifier = Modifier,
    intensity: Float = 1f
) {
    val clamped = intensity.coerceIn(0.2f, 1f)
    Canvas(modifier = modifier) {
        val w = size.width
        val h = size.height
        if (w <= 0f || h <= 0f) return@Canvas

        // Deep midnight navy base gradient.
        drawRect(
            brush = Brush.verticalGradient(
                colors = listOf(
                    ColorfulMinimalismColors.midnight,
                    ColorfulMinimalismColors.midnightSoft
                )
            )
        )

        // Restrained top-right iris/violet hero glow.
        drawCircle(
            brush = Brush.radialGradient(
                colors = listOf(
                    ColorfulMinimalismColors.iris.copy(alpha = 0.34f * clamped),
                    ColorfulMinimalismColors.violet.copy(alpha = 0.16f * clamped),
                    Color.Transparent
                ),
                center = Offset(w * 0.86f, h * 0.14f),
                radius = maxOf(w, h) * 0.68f
            ),
            radius = maxOf(w, h) * 0.68f,
            center = Offset(w * 0.86f, h * 0.14f)
        )

        // Luminous lower-left cyan/mint glow.
        drawCircle(
            brush = Brush.radialGradient(
                colors = listOf(
                    ColorfulMinimalismColors.cyan.copy(alpha = 0.24f * clamped),
                    ColorfulMinimalismColors.mint.copy(alpha = 0.10f * clamped),
                    Color.Transparent
                ),
                center = Offset(w * 0.14f, h * 0.78f),
                radius = maxOf(w, h) * 0.60f
            ),
            radius = maxOf(w, h) * 0.60f,
            center = Offset(w * 0.14f, h * 0.78f)
        )

        // Warm lower-right apricot bloom for balanced full-screen warmth.
        drawCircle(
            brush = Brush.radialGradient(
                colors = listOf(
                    ColorfulMinimalismColors.apricot.copy(alpha = 0.16f * clamped),
                    ColorfulMinimalismColors.iris.copy(alpha = 0.08f * clamped),
                    Color.Transparent
                ),
                center = Offset(w * 0.90f, h * 0.72f),
                radius = maxOf(w, h) * 0.50f
            ),
            radius = maxOf(w, h) * 0.50f,
            center = Offset(w * 0.90f, h * 0.72f)
        )

        // Soft upper violet ribbon wave.
        val upperWave = Path().apply {
            moveTo(-w * 0.08f, h * 0.34f)
            cubicTo(
                w * 0.22f, h * 0.14f,
                w * 0.54f, h * 0.44f,
                w * 1.08f, h * 0.20f
            )
            lineTo(w * 1.08f, h)
            lineTo(-w * 0.08f, h)
            close()
        }
        drawPath(
            path = upperWave,
            brush = Brush.linearGradient(
                colors = listOf(
                    ColorfulMinimalismColors.iris.copy(alpha = 0.14f * clamped),
                    ColorfulMinimalismColors.violet.copy(alpha = 0.08f * clamped),
                    ColorfulMinimalismColors.cyan.copy(alpha = 0.04f * clamped)
                ),
                start = Offset(0f, h * 0.15f),
                end = Offset(w, h * 0.72f)
            )
        )

        // Soft mid cyan/mint ribbon wave.
        val midWave = Path().apply {
            moveTo(-w * 0.08f, h * 0.62f)
            cubicTo(
                w * 0.28f, h * 0.42f,
                w * 0.62f, h * 0.80f,
                w * 1.08f, h * 0.50f
            )
            lineTo(w * 1.08f, h)
            lineTo(-w * 0.08f, h)
            close()
        }
        drawPath(
            path = midWave,
            brush = Brush.linearGradient(
                colors = listOf(
                    ColorfulMinimalismColors.cyan.copy(alpha = 0.14f * clamped),
                    ColorfulMinimalismColors.mint.copy(alpha = 0.09f * clamped),
                    ColorfulMinimalismColors.iris.copy(alpha = 0.05f * clamped)
                ),
                start = Offset(0f, h * 0.48f),
                end = Offset(w, h * 0.96f)
            )
        )

        // Warm apricot highlight crest along the mid wave.
        val apricotCrest = Path().apply {
            moveTo(-w * 0.06f, h * 0.78f)
            cubicTo(
                w * 0.30f, h * 0.58f,
                w * 0.66f, h * 0.94f,
                w * 1.06f, h * 0.66f
            )
        }
        drawPath(
            path = apricotCrest,
            brush = Brush.horizontalGradient(
                colors = listOf(
                    ColorfulMinimalismColors.iris.copy(alpha = 0.32f * clamped),
                    ColorfulMinimalismColors.cyan.copy(alpha = 0.40f * clamped),
                    ColorfulMinimalismColors.apricot.copy(alpha = 0.48f * clamped)
                )
            ),
            style = Stroke(width = 2.2f.dp.toPx(), cap = StrokeCap.Round)
        )

        // Secondary delicate violet/cyan crest line.
        val upperCrest = Path().apply {
            moveTo(-w * 0.06f, h * 0.34f)
            cubicTo(
                w * 0.22f, h * 0.14f,
                w * 0.54f, h * 0.44f,
                w * 1.06f, h * 0.20f
            )
        }
        drawPath(
            path = upperCrest,
            brush = Brush.horizontalGradient(
                colors = listOf(
                    ColorfulMinimalismColors.violet.copy(alpha = 0.34f * clamped),
                    ColorfulMinimalismColors.cyan.copy(alpha = 0.26f * clamped),
                    ColorfulMinimalismColors.mint.copy(alpha = 0.22f * clamped)
                )
            ),
            style = Stroke(width = 1.4f.dp.toPx(), cap = StrokeCap.Round)
        )
    }
}

/**
 * Compact decorative multi-color accent strip for headers/dividers where
 * content clarity must remain completely unobstructed.
 */
@Composable
fun ColorfulWaveAccentStrip(
    modifier: Modifier = Modifier
) {
    Canvas(
        modifier = modifier
            .fillMaxWidth()
            .height(2.dp)
    ) {
        drawRect(
            brush = Brush.horizontalGradient(
                colors = listOf(
                    ColorfulMinimalismColors.iris,
                    ColorfulMinimalismColors.violet,
                    ColorfulMinimalismColors.cyan,
                    ColorfulMinimalismColors.mint,
                    ColorfulMinimalismColors.apricot
                )
            )
        )
    }
}
