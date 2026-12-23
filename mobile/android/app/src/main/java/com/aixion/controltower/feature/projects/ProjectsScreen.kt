package com.aixion.controltower.feature.projects

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.aixion.controltower.core.api.ApiClient
import kotlinx.coroutines.launch
import com.aixion.controltower.core.ui.components.StatusBadge
import com.aixion.controltower.core.ui.components.TowerHeroPanel
import com.aixion.controltower.core.ui.components.TowerPanel
import com.aixion.controltower.core.ui.components.TowerSectionHeader
import com.aixion.controltower.core.ui.theme.LocalTowerPalette
import com.aixion.controltower.core.ui.theme.TowerSpacing
import com.aixion.controltower.core.ui.theme.towerScreenHorizontalPadding

internal fun formatProjectCountBadge(available: Boolean, count: Int): String =
    if (available) count.toString() else "—"

@Composable
fun ProjectsScreen(viewModel: ProjectsViewModel = viewModel()) {
    val state by viewModel.state.collectAsState()
    val palette = LocalTowerPalette.current
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val api = remember { ApiClient.create(context.applicationContext) }
    val discoveryController = remember(api) {
        DiscoveredProjectsController(
            listProposalsCall = { f -> api.listDiscoveryProposals(f) },
            listConfirmedCall = { api.listDiscoveryProjects() },
            confirmCall = { id -> api.confirmDiscoveryProposal(id) },
            rejectCall = { id -> api.rejectDiscoveryProposal(id) },
            detailCall = { id -> api.getDiscoveryProjectDetail(id) }
        )
    }
    var discoveryState by remember { mutableStateOf(DiscoveredProjectsUiState(loading = true)) }

    LaunchedEffect(Unit) {
        discoveryState = discoveryController.refresh(discoveryState.copy(loading = true))
    }

    val totalPending = state.projects.sumOf { it.pendingApprovals }
    val totalBlocked = state.projects.sumOf { it.blockedRequests }
    val activeCountText = formatProjectCountBadge(!state.loading, state.projects.size)
    val confirmedCountText = formatProjectCountBadge(
        !discoveryState.loading && !discoveryState.featureDisabled && discoveryState.errorMessage == null,
        discoveryState.confirmedProjects.size
    )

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
                    Row(horizontalArrangement = Arrangement.spacedBy(TowerSpacing.xs)) {
                        StatusBadge(
                            label = if (state.loading) "ACTIVE: —" else "ACTIVE: $activeCountText",
                            color = palette.brand
                        )
                        StatusBadge(
                            label = "CONFIRMED: $confirmedCountText",
                            color = if (!discoveryState.featureDisabled && discoveryState.errorMessage == null && !discoveryState.loading) {
                                palette.positive
                            } else {
                                palette.inkMuted
                            }
                        )
                    }
                    OutlinedButton(
                        onClick = {
                            viewModel.refresh()
                            scope.launch {
                                discoveryState = discoveryController.refresh(
                                    discoveryState.copy(loading = discoveryState.confirmedProjects.isEmpty() && discoveryState.proposals.isEmpty())
                                )
                            }
                        },
                        modifier = Modifier.heightIn(min = 48.dp)
                    ) {
                        Text("Refresh", color = palette.ink)
                    }
                }
                Spacer(modifier = Modifier.height(TowerSpacing.md))
                Text(
                    text = "Projects & Work",
                    modifier = Modifier.semantics { heading() },
                    color = palette.ink,
                    style = MaterialTheme.typography.headlineLarge
                )
                Spacer(modifier = Modifier.height(TowerSpacing.xs))
                Text(
                    text = "ACTIVE counts agent-controlled projects (/projects). CONFIRMED counts read-only discovered identities (/discovery/projects). Confirming never grants agent control.",
                    color = palette.inkMuted,
                    style = MaterialTheme.typography.bodySmall
                )
                Spacer(modifier = Modifier.height(TowerSpacing.md))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(TowerSpacing.sm)
                ) {
                    ProjectMetricCell(
                        label = "PENDING",
                        value = totalPending.toString(),
                        color = if (totalPending > 0) palette.caution else palette.inkMuted,
                        modifier = Modifier.weight(1f)
                    )
                    ProjectMetricCell(
                        label = "BLOCKED",
                        value = totalBlocked.toString(),
                        color = if (totalBlocked > 0) palette.danger else palette.inkMuted,
                        modifier = Modifier.weight(1f)
                    )
                    ProjectMetricCell(
                        label = "CONFIRMED",
                        value = confirmedCountText,
                        color = if (confirmedCountText != "—") palette.positive else palette.inkMuted,
                        modifier = Modifier.weight(1f)
                    )
                }
            }
        }

        item {
            DiscoveredProjectsPanel(
                uiState = discoveryState,
                controller = discoveryController,
                onStateChange = { discoveryState = it },
                onRefresh = {
                    scope.launch {
                        discoveryState = discoveryController.refresh(
                            discoveryState.copy(loading = discoveryState.proposals.isEmpty() && discoveryState.confirmedProjects.isEmpty())
                        )
                    }
                }
            )
        }

        item {
            TowerSectionHeader(
                title = "Connected projects",
                subtitle = "Cross-agent handoff graphs are unavailable until B06 orchestration is enabled."
            )
        }

        if (!state.loading && state.projects.isEmpty()) {
            item {
                TowerPanel(elevated = true) {
                    Text(
                        "No projects registered yet",
                        color = palette.ink,
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.SemiBold
                    )
                    Spacer(modifier = Modifier.height(TowerSpacing.xs))
                    Text(
                        "Create a project on Control Tower or connect an agent via the Connect tab to see live status here.",
                        color = palette.inkMuted,
                        style = MaterialTheme.typography.bodyMedium
                    )
                }
            }
        }

        items(state.projects) { project ->
            TowerPanel(elevated = true) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        project.name,
                        color = palette.ink,
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.SemiBold,
                        modifier = Modifier.weight(1f)
                    )
                    StatusBadge(label = project.mode, color = palette.brand)
                }
                if (project.description.isNotBlank()) {
                    Spacer(modifier = Modifier.height(TowerSpacing.xs))
                    Text(
                        project.description,
                        color = palette.inkMuted,
                        style = MaterialTheme.typography.bodyMedium
                    )
                }
                Spacer(modifier = Modifier.height(TowerSpacing.sm))
                Row(horizontalArrangement = Arrangement.spacedBy(TowerSpacing.sm)) {
                    StatusBadge(
                        "${project.pendingApprovals} pending",
                        if (project.pendingApprovals > 0) palette.caution else palette.inkMuted,
                        uppercase = false
                    )
                    StatusBadge(
                        "${project.blockedRequests} blocked",
                        if (project.blockedRequests > 0) palette.danger else palette.inkMuted,
                        uppercase = false
                    )
                    StatusBadge("Health ${project.healthScore}", palette.positive, uppercase = false)
                }
            }
        }
    }
}

@Composable
private fun ProjectMetricCell(
    label: String,
    value: String,
    color: androidx.compose.ui.graphics.Color,
    modifier: Modifier = Modifier
) {
    val palette = LocalTowerPalette.current
    Column(
        modifier = modifier
            .background(palette.canvas, RoundedCornerShape(10.dp))
            .border(1.dp, palette.line, RoundedCornerShape(10.dp))
            .padding(TowerSpacing.sm),
        verticalArrangement = Arrangement.spacedBy(2.dp)
    ) {
        Text(label, color = palette.inkMuted, style = MaterialTheme.typography.labelSmall)
        Text(value, color = color, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
    }
}
