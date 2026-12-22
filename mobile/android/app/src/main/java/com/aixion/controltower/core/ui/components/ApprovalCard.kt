package com.aixion.controltower.core.ui.components

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.background
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp
import com.aixion.controltower.core.model.ApprovalSummary
import com.aixion.controltower.core.ui.theme.LocalTowerPalette
import com.aixion.controltower.core.ui.theme.TowerRadius
import com.aixion.controltower.core.ui.theme.TowerSpacing
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale

@Composable
@OptIn(ExperimentalLayoutApi::class)
fun ApprovalCard(
    approval: ApprovalSummary,
    modifier: Modifier = Modifier,
    onClick: (() -> Unit)? = null
) {
    val palette = LocalTowerPalette.current
    val clickableModifier = if (onClick != null) {
        modifier.clickable(role = Role.Button, onClick = onClick)
    } else {
        modifier
    }

    TowerPanel(modifier = clickableModifier, elevated = true) {
        FlowRow(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalArrangement = Arrangement.spacedBy(TowerSpacing.sm)
        ) {
            Text(
                text = approval.projectName,
                color = palette.inkMuted,
                fontSize = 14.sp,
                fontWeight = FontWeight.Medium,
                lineHeight = 20.sp,
                modifier = Modifier.weight(1f, fill = false)
            )
            RiskBadge(risk = approval.risk, readable = true)
        }
        Spacer(modifier = Modifier.height(TowerSpacing.md))
        Text(
            text = approval.title,
            color = palette.ink,
            style = MaterialTheme.typography.titleMedium.copy(fontWeight = FontWeight.SemiBold)
        )
        Spacer(modifier = Modifier.height(TowerSpacing.sm))
        Text(
            text = approval.summary,
            color = palette.ink,
            style = MaterialTheme.typography.bodyLarge,
            modifier = Modifier
                .fillMaxWidth()
                .testTag("approval-card-summary-surface")
                .clip(RoundedCornerShape(TowerRadius.sm))
                .background(palette.surfaceSubtle)
                .padding(horizontal = TowerSpacing.md, vertical = TowerSpacing.sm)
        )
        Spacer(modifier = Modifier.height(TowerSpacing.md))
        val expiryLabel = formatApprovalExpiry(approval.expiresAt)
        Text(
            text = expiryLabel,
            color = if (expiryLabel == EXPIRY_UNAVAILABLE) palette.caution else palette.inkMuted,
            fontSize = 14.sp,
            fontWeight = FontWeight.Medium,
            lineHeight = 20.sp
        )
        Spacer(modifier = Modifier.height(TowerSpacing.lg))
        FlowRow(
            horizontalArrangement = Arrangement.spacedBy(TowerSpacing.sm),
            verticalArrangement = Arrangement.spacedBy(TowerSpacing.sm)
        ) {
            StatusBadge(
                label = approval.status.name.lowercase().replace('_', ' ').replaceFirstChar { it.titlecase() },
                color = palette.inkMuted,
                fontSize = 14.sp,
                uppercase = false
            )
            SourceBadge(approval = approval)
            StatusBadge(
                label = formatApprovalFileCount(approval.files.size),
                color = palette.inkMuted,
                fontSize = 14.sp,
                uppercase = false
            )
        }
        if (onClick != null) {
            Spacer(modifier = Modifier.height(TowerSpacing.sm))
            Text(
                text = "Review request",
                color = palette.brand,
                fontSize = 14.sp,
                fontWeight = FontWeight.Medium,
                lineHeight = 20.sp,
                textAlign = TextAlign.End,
                modifier = Modifier.fillMaxWidth()
            )
        }
    }
}

private const val EXPIRY_UNAVAILABLE = "Expiry unavailable"

internal fun formatApprovalFileCount(count: Int): String =
    if (count == 1) "1 file" else "$count files"

internal fun formatApprovalExpiry(expiresAt: String?): String {
    if (expiresAt.isNullOrBlank()) return EXPIRY_UNAVAILABLE
    return runCatching {
        val localFormatter = DateTimeFormatter
            .ofPattern("MMM d, yyyy 'at' h:mm a (XXX)", Locale.getDefault())
            .withZone(ZoneId.systemDefault())
        "Expires ${localFormatter.format(Instant.parse(expiresAt))}"
    }.getOrDefault(EXPIRY_UNAVAILABLE)
}
