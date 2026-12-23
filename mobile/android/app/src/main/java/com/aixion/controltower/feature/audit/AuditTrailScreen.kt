package com.aixion.controltower.feature.audit

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.aixion.controltower.core.ui.components.StatusBadge
import com.aixion.controltower.core.ui.components.TowerHeroPanel
import com.aixion.controltower.core.ui.components.TowerPanel
import com.aixion.controltower.core.ui.components.TowerSectionHeader
import com.aixion.controltower.core.ui.theme.LocalTowerPalette
import com.aixion.controltower.core.ui.theme.TowerSpacing
import com.aixion.controltower.core.ui.theme.towerScreenHorizontalPadding

@Composable
fun AuditTrailScreen(viewModel: AuditTrailViewModel = viewModel()) {
    val state by viewModel.state.collectAsState()
    val palette = LocalTowerPalette.current

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .background(androidx.compose.ui.graphics.Color.Transparent)
            .padding(horizontal = towerScreenHorizontalPadding(), vertical = TowerSpacing.lg),
        verticalArrangement = Arrangement.spacedBy(TowerSpacing.md)
    ) {
        item {
            TowerHeroPanel {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    StatusBadge(
                        label = if (state.loading) "SYNCING" else "AUTHORITATIVE LOG",
                        color = if (state.loading) palette.caution else palette.positive
                    )
                    OutlinedButton(
                        onClick = viewModel::refresh,
                        modifier = Modifier.heightIn(min = 48.dp)
                    ) {
                        Text("Refresh", color = palette.ink)
                    }
                }
                Spacer(modifier = Modifier.height(TowerSpacing.md))
                Text(
                    text = "Evidence & Activity",
                    modifier = Modifier.semantics { heading() },
                    color = palette.ink,
                    style = MaterialTheme.typography.headlineLarge
                )
                Spacer(modifier = Modifier.height(TowerSpacing.xs))
                Text(
                    text = if (state.loading) {
                        "Loading recorded decisions and audit evidence..."
                    } else {
                        "Chronological record of approvals, denials, expiries, and operator events."
                    },
                    color = palette.inkMuted,
                    style = MaterialTheme.typography.bodyMedium
                )
                Spacer(modifier = Modifier.height(TowerSpacing.md))
                StatusBadge(label = "EVENTS ${state.events.size}", color = palette.brand)
            }
        }

        item {
            TowerSectionHeader(
                title = "Decision timeline",
                subtitle = "Unavailable event streams are omitted rather than simulated."
            )
        }

        if (!state.loading && state.events.isEmpty()) {
            item {
                TowerPanel(elevated = true) {
                    Text(
                        "No recorded audit events yet",
                        color = palette.ink,
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.SemiBold
                    )
                    Spacer(modifier = Modifier.height(TowerSpacing.xs))
                    Text(
                        "Verified approvals, rejections, and agent lifecycle actions will appear here chronologically.",
                        color = palette.inkMuted,
                        style = MaterialTheme.typography.bodyMedium
                    )
                }
            }
        }

        items(state.events) { event ->
            val tone = when {
                event.eventType.contains("DEN", ignoreCase = true) ||
                    event.eventType.contains("FAIL", ignoreCase = true) ||
                    event.eventType.contains("REJECT", ignoreCase = true) -> palette.danger
                event.eventType.contains("APPROV", ignoreCase = true) ||
                    event.eventType.contains("CLAIM", ignoreCase = true) -> palette.positive
                event.eventType.contains("EXPIR", ignoreCase = true) -> palette.caution
                else -> palette.brand
            }
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.Top
            ) {
                Column(
                    horizontalAlignment = Alignment.CenterHorizontally,
                    modifier = Modifier.padding(top = 18.dp, end = TowerSpacing.sm)
                ) {
                    Box(
                        modifier = Modifier
                            .size(10.dp)
                            .background(tone, CircleShape)
                    )
                    Spacer(modifier = Modifier.height(6.dp))
                    Box(
                        modifier = Modifier
                            .width(2.dp)
                            .height(52.dp)
                            .background(palette.line)
                    )
                }
                TowerPanel(elevated = true, modifier = Modifier.weight(1f)) {
                    StatusBadge(event.eventType, tone, uppercase = false)
                    Spacer(modifier = Modifier.height(TowerSpacing.xs))
                    Text(
                        event.details,
                        color = palette.ink,
                        style = MaterialTheme.typography.bodyLarge,
                        fontWeight = FontWeight.Medium
                    )
                    Spacer(modifier = Modifier.height(TowerSpacing.xs))
                    Text(
                        "${event.actor} · ${event.timestamp}",
                        color = palette.inkMuted,
                        style = MaterialTheme.typography.bodySmall
                    )
                }
            }
        }
    }
}
