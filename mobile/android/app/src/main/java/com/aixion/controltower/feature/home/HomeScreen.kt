package com.aixion.controltower.feature.home

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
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
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.aixion.controltower.core.model.ApprovalSummary
import com.aixion.controltower.core.ui.ForegroundRefreshEffect
import com.aixion.controltower.core.ui.components.ApprovalCard
import com.aixion.controltower.core.ui.components.ColorfulWaveBackdrop
import com.aixion.controltower.core.ui.components.ForgedLogoMark
import com.aixion.controltower.core.ui.components.StatusBadge
import com.aixion.controltower.core.ui.components.TowerPanel
import com.aixion.controltower.core.ui.components.TowerSectionHeader
import com.aixion.controltower.core.ui.theme.LocalTowerPalette
import com.aixion.controltower.core.ui.theme.TowerPalette
import com.aixion.controltower.core.ui.theme.TowerRadius
import com.aixion.controltower.core.ui.theme.TowerSpacing
import com.aixion.controltower.core.ui.theme.towerScreenHorizontalPadding
import java.text.DateFormat
import java.time.Instant
import java.util.Date

@Composable
fun HomeScreen(
    viewModel: HomeViewModel = viewModel(),
    onApprovalSelected: (ApprovalSummary) -> Unit = {},
    onOpenConnect: () -> Unit = {},
    onOpenApprovals: () -> Unit = {},
    onOpenProjects: () -> Unit = {},
    onOpenActivity: () -> Unit = {}
) {
    val palette = LocalTowerPalette.current
    val state by viewModel.state.collectAsState()
    ForegroundRefreshEffect(onRefresh = viewModel::refreshInForeground)

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .background(palette.canvas)
            .padding(horizontal = towerScreenHorizontalPadding()),
        contentPadding = PaddingValues(vertical = TowerSpacing.lg),
        verticalArrangement = Arrangement.spacedBy(TowerSpacing.lg)
    ) {
        item {
            HomeHeader(
                loading = state.loading,
                refreshing = state.refreshing,
                hasError = state.hasError,
                hasSuccessfulSync = state.hasSuccessfulSync,
                lastSuccessfulSyncAt = state.lastSuccessfulSyncAt
            )
        }

        item {
            HomeAttentionHero(state = state)
        }

        item {
            HomeConnectionStatusCard(
                state = state,
                onRetry = viewModel::refresh
            )
        }

        item {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(TowerSpacing.sm)
            ) {
                OutlinedButton(
                    onClick = onOpenProjects,
                    modifier = Modifier
                        .weight(1f)
                        .heightIn(min = 48.dp)
                ) {
                    Text("Projects", color = palette.ink, fontWeight = FontWeight.SemiBold)
                }
                OutlinedButton(
                    onClick = onOpenActivity,
                    modifier = Modifier
                        .weight(1f)
                        .heightIn(min = 48.dp)
                ) {
                    Text("Activity", color = palette.ink, fontWeight = FontWeight.SemiBold)
                }
            }
        }

        state.errorMessage?.let { message ->
            item {
                ErrorPanel(
                    title = "Live backend data unavailable",
                    body = message,
                    onRetry = viewModel::refresh,
                    retryEnabled = !state.loading
                )
            }
        }

        if (state.hasError) {
            item {
                EmptyHomePanel(
                    title = "No fallback approvals loaded",
                    body = "Authenticated screens wait for live backend data instead of showing demo counts. Use Retry after the backend is reachable."
                )
            }
        } else if (!state.refreshing && state.hasSuccessfulSync && state.actionRequiredApprovals.isNotEmpty()) {
            item {
                HomeApprovalPreview(
                    approvals = state.actionRequiredApprovals,
                    totalPendingCount = state.actionRequiredCount,
                    onApprovalSelected = onApprovalSelected,
                    onOpenApprovals = onOpenApprovals
                )
            }
        } else if (!state.refreshing && state.hasSuccessfulSync && state.unsupportedApprovals.isEmpty()) {
            item {
                EmptyHomePanel(
                    title = "No approvals waiting",
                    body = "The approval queue is clear. New requests will appear here when an agent needs your decision."
                )
            }
        }

        if (!state.hasError && !state.refreshing && state.hasSuccessfulSync && state.unsupportedApprovals.isNotEmpty()) {
            item {
                ErrorPanel(
                    title = "Approval data is not recognized",
                    body = "Update the app or backend before deciding. These requests remain visible but cannot be approved.",
                    onRetry = viewModel::refresh,
                    retryEnabled = !state.loading
                )
            }
            item {
                TowerSectionHeader(
                    title = "Unsupported approval data",
                    subtitle = "Decision controls are disabled for unrecognized status or risk values."
                )
            }
            items(state.unsupportedApprovals) { approval ->
                ApprovalCard(approval = approval, onClick = { onApprovalSelected(approval) })
            }
        }

        item {
            HomeAgentConnectionPanel(onOpenConnect = onOpenConnect)
        }

        item {
            Spacer(modifier = Modifier.height(TowerSpacing.sm))
        }
    }
}

@Composable
private fun HomeAttentionHero(state: HomeUiState) {
    val palette = LocalTowerPalette.current
    val shape = RoundedCornerShape(TowerRadius.lg)
    Box(
        modifier = Modifier
            .fillMaxWidth()
            .clip(shape)
            .background(palette.surface)
            .border(1.dp, palette.line, shape)
    ) {
        ColorfulWaveBackdrop(
            modifier = Modifier.matchParentSize(),
            intensity = 0.78f
        )
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(TowerSpacing.xl),
            verticalArrangement = Arrangement.spacedBy(TowerSpacing.md)
        ) {
            Text(
                text = "What needs your attention?",
                color = palette.inkMuted,
                style = MaterialTheme.typography.labelLarge,
                modifier = Modifier.semantics { heading() }
            )
            HomeStatusHero(state)
        }
    }
}

@Composable
internal fun HomeStatusHero(state: HomeUiState) {
    val palette = LocalTowerPalette.current
    BoxWithConstraints(modifier = Modifier.fillMaxWidth()) {
        val showBrandMark = maxWidth >= 380.dp && LocalDensity.current.fontScale < 1.3f
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(TowerSpacing.md),
            verticalAlignment = Alignment.Top
        ) {
            Column(modifier = if (showBrandMark) Modifier.weight(1f) else Modifier.fillMaxWidth()) {
                StatusBadge(
                    label = when {
                        state.hasError -> "Backend error"
                        !state.hasSuccessfulSync && !state.loading && !state.refreshing -> "Not verified"
                        state.unsupportedApprovals.isNotEmpty() -> "Unsupported approval"
                        state.actionRequiredCount > 0 -> "${state.actionRequiredCount} pending"
                        state.refreshing -> "Syncing"
                        else -> "Queue clear"
                    },
                    color = homeHeroStatusColor(state, palette),
                    fontSize = 13.sp,
                    uppercase = false
                )
                Spacer(modifier = Modifier.height(TowerSpacing.sm))
                Text(
                    text = homeHeroTitle(state),
                    modifier = Modifier
                        .fillMaxWidth()
                        .testTag("home-status-title")
                        .semantics {
                            heading()
                            liveRegion = LiveRegionMode.Polite
                        },
                    color = palette.ink,
                    style = MaterialTheme.typography.headlineLarge
                )
                Spacer(modifier = Modifier.height(TowerSpacing.xs))
                Text(
                    text = homeHeroSubtitle(state),
                    color = palette.inkMuted,
                    style = MaterialTheme.typography.bodyMedium
                )
            }
            if (showBrandMark) {
                ForgedLogoMark(
                    modifier = Modifier.testTag("home-hero-logo"),
                    size = 44.dp,
                    color = if (state.actionRequiredCount > 0) palette.brand else palette.inkMuted
                )
            }
        }
    }
}

internal fun homeHeroStatusColor(state: HomeUiState, palette: TowerPalette) = when {
    state.hasError || state.unsupportedApprovals.isNotEmpty() -> palette.danger
    state.actionRequiredCount > 0 -> palette.caution
    state.loading || state.refreshing || !state.hasSuccessfulSync -> palette.caution
    else -> palette.inkMuted
}

@Composable
private fun HomeConnectionStatusCard(
    state: HomeUiState,
    onRetry: () -> Unit
) {
    val palette = LocalTowerPalette.current
    val statusColor = when {
        state.hasError -> palette.danger
        state.loading || state.refreshing || !state.hasSuccessfulSync -> palette.caution
        else -> palette.positive
    }
    val statusTitle = when {
        state.hasError -> "Backend unreachable"
        state.loading -> "Connecting to Control Tower…"
        state.refreshing -> "Refreshing live queue…"
        state.hasSuccessfulSync -> "Live backend connected"
        else -> "Connection not verified"
    }
    val statusDetail = when {
        state.hasError -> "Unable to sync approvals. Retry when reachable."
        state.hasSuccessfulSync -> "${state.projects.size} ${if (state.projects.size == 1) "project" else "projects"} · ${state.actionRequiredCount} ${if (state.actionRequiredCount == 1) "approval" else "approvals"} waiting"
        else -> "Waiting for first authoritative backend sync."
    }

    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(TowerRadius.md))
            .background(palette.surfaceRaised)
            .border(1.dp, palette.line, RoundedCornerShape(TowerRadius.md))
            .padding(horizontal = TowerSpacing.lg, vertical = TowerSpacing.md),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(TowerSpacing.md)
    ) {
        Box(
            modifier = Modifier
                .size(10.dp)
                .clip(CircleShape)
                .background(statusColor)
        )
        Column(modifier = Modifier.weight(1f)) {
            Text(
                text = statusTitle,
                color = palette.ink,
                fontSize = 14.sp,
                fontWeight = FontWeight.SemiBold,
                lineHeight = 20.sp
            )
            Text(
                text = statusDetail,
                color = palette.inkMuted,
                fontSize = 13.sp,
                lineHeight = 18.sp
            )
        }
        if (state.hasError) {
            OutlinedButton(
                onClick = onRetry,
                enabled = !state.loading,
                modifier = Modifier.heightIn(min = 48.dp)
            ) {
                Text("Retry", color = palette.brand)
            }
        }
    }
}

@Composable
internal fun HomeAgentConnectionPanel(onOpenConnect: () -> Unit) {
    val palette = LocalTowerPalette.current
    TowerPanel(elevated = false) {
        Text(
            text = "Connect an agent",
            modifier = Modifier.semantics { heading() },
            color = palette.ink,
            style = MaterialTheme.typography.titleMedium
        )
        Spacer(modifier = Modifier.height(TowerSpacing.sm))
        Text(
            text = "Set up Antigravity or Codex on the computer running your work. Keep that computer online while approvals are pending.",
            color = palette.inkMuted,
            style = MaterialTheme.typography.bodyMedium
        )
        Spacer(modifier = Modifier.height(TowerSpacing.md))
        Button(
            onClick = onOpenConnect,
            colors = ButtonDefaults.buttonColors(
                containerColor = palette.brand,
                contentColor = palette.onBrand
            ),
            modifier = Modifier
                .fillMaxWidth()
                .heightIn(min = 48.dp)
        ) {
            Text("Connect platform", fontWeight = FontWeight.SemiBold)
        }
    }
}

@Composable
internal fun HomeApprovalPreview(
    approvals: List<ApprovalSummary>,
    onApprovalSelected: (ApprovalSummary) -> Unit,
    onOpenApprovals: () -> Unit,
    totalPendingCount: Int = approvals.size
) {
    val palette = LocalTowerPalette.current
    Column(verticalArrangement = Arrangement.spacedBy(TowerSpacing.md)) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            TowerSectionHeader(
                title = "Needs your decision",
                subtitle = "Review the exact request before approving or denying it.",
                modifier = Modifier.weight(1f)
            )
            StatusBadge(
                label = totalPendingCount.toString(),
                color = palette.brand,
                fontSize = 13.sp,
                uppercase = false
            )
        }
        approvals.take(3).forEach { approval ->
            ApprovalCard(approval = approval, onClick = { onApprovalSelected(approval) })
        }
        TextButton(
            onClick = onOpenApprovals,
            modifier = Modifier
                .fillMaxWidth()
                .heightIn(min = 48.dp)
        ) {
            Text("See all approvals", color = palette.brand, fontWeight = FontWeight.SemiBold)
        }
    }
}

@Composable
private fun HomeHeader(
    loading: Boolean,
    refreshing: Boolean,
    hasError: Boolean,
    hasSuccessfulSync: Boolean,
    lastSuccessfulSyncAt: Instant?
) {
    val palette = LocalTowerPalette.current
    val badgeColor = when {
        hasError -> palette.danger
        loading || refreshing || !hasSuccessfulSync -> palette.caution
        else -> palette.positive
    }
    Column {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(TowerSpacing.sm)
            ) {
                ForgedLogoMark(size = 24.dp, color = palette.brand)
                Column {
                    Text(
                        text = "Poket",
                        color = palette.ink,
                        fontSize = 18.sp,
                        fontWeight = FontWeight.SemiBold,
                        lineHeight = 20.sp
                    )
                    Text(
                        text = "AixionLab Control Tower",
                        color = palette.inkMuted,
                        fontSize = 12.sp,
                        lineHeight = 14.sp
                    )
                }
            }
            Spacer(modifier = Modifier.width(TowerSpacing.sm))
            StatusBadge(
                label = homeBackendStatusLabel(
                    loading = loading,
                    refreshing = refreshing,
                    hasError = hasError,
                    hasSuccessfulSync = hasSuccessfulSync
                ),
                color = badgeColor,
                fontSize = 13.sp,
                uppercase = false
            )
        }
        lastSuccessfulSyncAt?.let { syncedAt -> HomeSyncTimestamp(syncedAt) }
    }
}

@Composable
internal fun HomeSyncTimestamp(syncedAt: Instant) {
    val palette = LocalTowerPalette.current
    Text(
        text = "Last successful sync · ${DateFormat.getDateTimeInstance(DateFormat.MEDIUM, DateFormat.SHORT).format(Date.from(syncedAt))}",
        color = palette.inkMuted,
        fontSize = 13.sp,
        lineHeight = 18.sp,
        modifier = Modifier.padding(top = TowerSpacing.sm)
    )
}

@Composable
private fun ErrorPanel(title: String, body: String, onRetry: () -> Unit, retryEnabled: Boolean) {
    val palette = LocalTowerPalette.current
    TowerPanel(elevated = true) {
        StatusBadge(label = "Real data required", color = palette.danger, fontSize = 13.sp, uppercase = false)
        Spacer(modifier = Modifier.height(TowerSpacing.sm))
        Text(
            text = title,
            color = palette.ink,
            fontSize = 16.sp,
            fontWeight = FontWeight.SemiBold
        )
        Spacer(modifier = Modifier.height(TowerSpacing.sm))
        Text(
            text = body,
            color = palette.inkMuted,
            fontSize = 14.sp,
            lineHeight = 21.sp
        )
        Spacer(modifier = Modifier.height(TowerSpacing.md))
        Button(
            onClick = onRetry,
            enabled = retryEnabled,
            colors = ButtonDefaults.buttonColors(
                containerColor = palette.brand,
                contentColor = palette.onBrand
            ),
            modifier = Modifier.heightIn(min = 48.dp)
        ) {
            Text("Retry sync", fontWeight = FontWeight.SemiBold)
        }
    }
}

@Composable
private fun EmptyHomePanel(title: String, body: String) {
    val palette = LocalTowerPalette.current
    TowerPanel(elevated = true) {
        Text(
            text = title,
            color = palette.ink,
            fontSize = 16.sp,
            fontWeight = FontWeight.SemiBold
        )
        Spacer(modifier = Modifier.height(TowerSpacing.sm))
        Text(
            text = body,
            color = palette.inkMuted,
            fontSize = 14.sp,
            lineHeight = 21.sp
        )
    }
}
