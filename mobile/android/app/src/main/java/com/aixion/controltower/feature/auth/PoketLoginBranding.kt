package com.aixion.controltower.feature.auth

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.drawscope.translate
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.aixion.controltower.core.ui.theme.ColorfulMinimalismColors
import com.aixion.controltower.core.ui.theme.LocalTowerPalette
import com.aixion.controltower.core.ui.theme.TowerRadius
import com.aixion.controltower.core.ui.theme.TowerSpacing

/**
 * Proposed Poket concept mark recreated as native Compose Canvas vector art
 * (from poket_concept_mark.svg). Uses the cool iris/violet/sky palette with
 * zero peach/orange. Requires brand-owner confirmation before replacing
 * ForgedLogoMark elsewhere in the app.
 */
@Composable
fun PoketConceptMark(
    modifier: Modifier = Modifier,
    size: Dp = 44.dp
) {
    Canvas(
        modifier = modifier
            .size(size)
            .clearAndSetSemantics { }
    ) {
        val sx = this.size.width / 160f
        val sy = this.size.height / 160f
        val outer = Path().apply {
            moveTo(79f * sx, 17f * sy)
            quadraticTo(84f * sx, 13f * sy, 88f * sx, 22f * sy)
            lineTo(141f * sx, 119f * sy)
            quadraticTo(145f * sx, 129f * sy, 134f * sx, 132f * sy)
            lineTo(92f * sx, 117f * sy)
            lineTo(79f * sx, 104f * sy)
            lineTo(40f * sx, 124f * sy)
            quadraticTo(21f * sx, 137f * sy, 17f * sx, 125f * sy)
            quadraticTo(15f * sx, 121f * sy, 20f * sx, 114f * sy)
            lineTo(72f * sx, 23f * sy)
            quadraticTo(75f * sx, 18f * sy, 79f * sx, 17f * sy)
            close()
        }
        drawPath(
            path = outer,
            brush = Brush.linearGradient(
                colors = listOf(
                    ColorfulMinimalismColors.violet,
                    ColorfulMinimalismColors.iris,
                    ColorfulMinimalismColors.sky
                ),
                start = Offset.Zero,
                end = Offset(this.size.width, this.size.height)
            )
        )
        val inner = Path().apply {
            moveTo(28f * sx, 119f * sy)
            lineTo(80f * sx, 83f * sy)
            lineTo(132f * sx, 120f * sy)
            lineTo(82f * sx, 105f * sy)
            close()
        }
        drawPath(
            path = inner,
            color = ColorfulMinimalismColors.midnight.copy(alpha = 0.90f)
        )
    }
}

/**
 * Branded login header displaying the proposed concept mark alongside
 * accessible, scalable Poket / by AixionLab / Your AI Control Tower text.
 */
@Composable
fun PoketLoginBrandHeader(
    modifier: Modifier = Modifier,
    compact: Boolean = false
) {
    val palette = LocalTowerPalette.current
    Row(
        modifier = modifier
            .fillMaxWidth()
            .testTag("poket-login-brand-header"),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(TowerSpacing.md)
    ) {
        PoketConceptMark(
            modifier = Modifier.testTag("poket-concept-mark"),
            size = if (compact) 38.dp else 48.dp
        )
        Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Row(
                verticalAlignment = Alignment.Bottom,
                horizontalArrangement = Arrangement.spacedBy(TowerSpacing.xs)
            ) {
                Text(
                    text = "Poket",
                    color = palette.ink,
                    style = if (compact) MaterialTheme.typography.titleLarge else MaterialTheme.typography.headlineSmall,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.semantics { heading() }
                )
                Text(
                    text = "by AixionLab",
                    color = palette.brand,
                    fontSize = if (compact) 12.sp else 13.sp,
                    fontWeight = FontWeight.Medium,
                    modifier = Modifier.padding(bottom = 2.dp)
                )
            }
            Text(
                text = "Your AI Control Tower",
                color = palette.inkMuted,
                style = MaterialTheme.typography.bodySmall
            )
        }
    }
}

/**
 * Non-interactive decorative approval-card stack inspired by poket_approval_hero.svg.
 * Rendered directly with Compose Canvas using translucent glass fills and cool
 * iris -> violet -> cyan/sky gradient strokes (zero blur allocations, zero peach/orange).
 */
@Composable
fun PoketApprovalHero(
    modifier: Modifier = Modifier,
    compact: Boolean = false
) {
    val heroWidth = if (compact) 144.dp else 300.dp
    val heroHeight = if (compact) 86.dp else 148.dp
    Box(
        modifier = modifier
            .width(heroWidth)
            .height(heroHeight)
            .testTag("poket-approval-hero")
            .clearAndSetSemantics {
                contentDescription = "Decorative illustration of stacked AI approval cards"
            },
        contentAlignment = Alignment.TopEnd
    ) {
        Canvas(
            modifier = Modifier
                .width(heroWidth)
                .height(heroHeight)
        ) {
            val sx = size.width / 700f
            val sy = size.height / 360f
            val s = minOf(sx, sy)
            val offsetX = size.width - 680f * s
            val offsetY = 4f * s

            val edgeBrush = Brush.linearGradient(
                colors = listOf(
                    ColorfulMinimalismColors.sky.copy(alpha = 0.78f),
                    ColorfulMinimalismColors.violet.copy(alpha = 0.70f),
                    ColorfulMinimalismColors.mint.copy(alpha = 0.78f)
                )
            )
            val glassBrush = Brush.linearGradient(
                colors = listOf(
                    Color.White.copy(alpha = 0.08f),
                    ColorfulMinimalismColors.iris.copy(alpha = 0.10f)
                )
            )

            translate(left = offsetX, top = offsetY) {
                rotate(degrees = -5f, pivot = Offset(340f * s, 175f * s)) {
                    val cards = listOf(
                        Triple(90f, 30f, 410f),
                        Triple(140f, 80f, 410f),
                        Triple(190f, 130f, 410f)
                    )
                    cards.forEach { (cx, cy, cw) ->
                        drawRoundRect(
                            brush = glassBrush,
                            topLeft = Offset(cx * s, cy * s),
                            size = Size(cw * s, 185f * s),
                            cornerRadius = CornerRadius(20f * s, 20f * s)
                        )
                        drawRoundRect(
                            brush = edgeBrush,
                            topLeft = Offset(cx * s, cy * s),
                            size = Size(cw * s, 185f * s),
                            cornerRadius = CornerRadius(20f * s, 20f * s),
                            style = Stroke(width = 4.0f * s)
                        )
                    }

                    val checkStroke = Stroke(width = 6.5f * s, cap = StrokeCap.Round, join = StrokeJoin.Round)
                    val rows = listOf(
                        Pair(178f, 195f),
                        Pair(226f, 150f),
                        Pair(274f, 172f)
                    )
                    rows.forEach { (ry, barWidth) ->
                        drawCircle(
                            color = ColorfulMinimalismColors.sky.copy(alpha = 0.90f),
                            radius = 12f * s,
                            center = Offset(240f * s, ry * s),
                            style = Stroke(width = 4.8f * s)
                        )
                        val check = Path().apply {
                            moveTo(233f * s, ry * s)
                            lineTo(239f * s, (ry + 5.5f) * s)
                            lineTo(249f * s, (ry - 6f) * s)
                        }
                        drawPath(
                            path = check,
                            color = ColorfulMinimalismColors.mint,
                            style = checkStroke
                        )
                        drawRoundRect(
                            color = ColorfulMinimalismColors.textPrimary.copy(alpha = 0.38f),
                            topLeft = Offset(270f * s, (ry - 5f) * s),
                            size = Size(barWidth * s, 10f * s),
                            cornerRadius = CornerRadius(5f * s, 5f * s)
                        )
                    }
                }
            }
        }
    }
}

/**
 * Informational (non-interactive) capability cues displayed below the login card
 * when vertical space and font scale allow.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun PoketFeatureCuesRow(
    modifier: Modifier = Modifier
) {
    val palette = LocalTowerPalette.current
    val cues = listOf(
        "Approve on the go",
        "Manage agents",
        "Track activity",
        "Stay in control"
    )
    FlowRow(
        modifier = modifier
            .fillMaxWidth()
            .testTag("poket-login-feature-cues"),
        horizontalArrangement = Arrangement.spacedBy(TowerSpacing.sm, Alignment.CenterHorizontally),
        verticalArrangement = Arrangement.spacedBy(TowerSpacing.sm)
    ) {
        cues.forEach { label ->
            Box(
                modifier = Modifier
                    .background(
                        color = Color.White.copy(alpha = 0.05f),
                        shape = RoundedCornerShape(999.dp)
                    )
                    .border(
                        width = 1.dp,
                        color = palette.line.copy(alpha = 0.45f),
                        shape = RoundedCornerShape(999.dp)
                    )
                    .padding(horizontal = TowerSpacing.md, vertical = 6.dp)
            ) {
                Text(
                    text = label,
                    color = palette.inkMuted,
                    fontSize = 12.sp,
                    fontWeight = FontWeight.Medium
                )
            }
        }
    }
}
