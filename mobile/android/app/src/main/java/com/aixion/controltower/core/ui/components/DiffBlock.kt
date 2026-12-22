package com.aixion.controltower.core.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.aixion.controltower.core.model.FileChangeSummary
import com.aixion.controltower.core.ui.theme.LocalTowerPalette
import com.aixion.controltower.core.ui.theme.TowerRadius
import com.aixion.controltower.core.ui.theme.TowerSpacing

@Composable
fun DiffBlock(file: FileChangeSummary, modifier: Modifier = Modifier) {
    val palette = LocalTowerPalette.current
    TowerPanel(modifier = modifier, elevated = true) {
        Text(
            text = file.path,
            color = palette.ink,
            fontSize = 15.sp,
            fontWeight = FontWeight.SemiBold,
            lineHeight = 20.sp
        )
        Spacer(modifier = Modifier.height(TowerSpacing.sm))
        RiskBadge(risk = file.risk, readable = true)
        Spacer(modifier = Modifier.height(TowerSpacing.md))
        SelectionContainer {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(palette.canvas, RoundedCornerShape(TowerRadius.sm))
                    .border(1.dp, palette.line, RoundedCornerShape(TowerRadius.sm))
                    .horizontalScroll(rememberScrollState())
                    .padding(TowerSpacing.md)
            ) {
                file.diff.lines().forEach { line ->
                    val color = when {
                        line.startsWith("+") -> palette.positive
                        line.startsWith("-") -> palette.danger
                        else -> palette.ink
                    }
                    Text(
                        text = line,
                        color = color,
                        fontSize = 13.sp,
                        fontFamily = FontFamily.Monospace,
                        lineHeight = 20.sp,
                        softWrap = false
                    )
                }
            }
        }
    }
}
