package com.aixion.controltower.feature.projects

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.aixion.controltower.core.api.dto.DiscoveryConfirmedProjectDto
import com.aixion.controltower.core.api.dto.DiscoveryProjectDetailDto
import com.aixion.controltower.core.api.dto.DiscoveryProposalDto
import com.aixion.controltower.core.ui.components.StatusBadge
import com.aixion.controltower.core.ui.components.TowerPanel
import com.aixion.controltower.core.ui.theme.LocalTowerPalette
import com.aixion.controltower.core.ui.theme.TowerSpacing
import kotlinx.coroutines.launch

internal fun repoIdentityKindLabel(repoIdentity: String): String =
    if (repoIdentity.startsWith("local:")) "Local Git repository (no remote)" else "Git remote identity"

@Composable
internal fun DiscoveredProjectsPanel(
    uiState: DiscoveredProjectsUiState,
    controller: DiscoveredProjectsController,
    onStateChange: (DiscoveredProjectsUiState) -> Unit,
    onRefresh: () -> Unit
) {
    val palette = LocalTowerPalette.current
    val scope = rememberCoroutineScope()

    if (uiState.featureDisabled) return

    TowerPanel(
        elevated = true,
        modifier = Modifier.fillMaxWidth().testTag("discovered_projects_panel")
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            StatusBadge(
                label = "CONFIRMED IDENTITIES (${uiState.confirmedProjects.size})",
                color = palette.positive
            )
            TextButton(enabled = !uiState.submitting, onClick = onRefresh) {
                Text("Refresh")
            }
        }
        Text(
            text = "Confirmed discovered projects",
            color = palette.ink,
            style = MaterialTheme.typography.titleMedium.copy(fontWeight = FontWeight.SemiBold),
            modifier = Modifier.semantics { heading() }
        )
        Text(
            text = "Read-only identities from /discovery/projects. Agent control is NOT granted.",
            color = palette.inkMuted,
            style = MaterialTheme.typography.bodySmall
        )

        uiState.statusMessage?.let { msg ->
            Spacer(modifier = Modifier.height(TowerSpacing.xs))
            Text(text = msg, color = palette.positive, style = MaterialTheme.typography.bodySmall)
        }
        uiState.errorMessage?.let { err ->
            Spacer(modifier = Modifier.height(TowerSpacing.xs))
            Text(text = err, color = palette.danger, style = MaterialTheme.typography.bodySmall)
        }

        if (!uiState.loading && uiState.confirmedProjects.isEmpty() && uiState.errorMessage == null) {
            Spacer(modifier = Modifier.height(TowerSpacing.sm))
            Text(
                text = "No confirmed discovered projects yet.",
                color = palette.inkMuted,
                style = MaterialTheme.typography.bodySmall
            )
        }

        uiState.confirmedProjects.forEach { proj ->
            Spacer(modifier = Modifier.height(TowerSpacing.sm))
            val isExpanded = uiState.expandedProjectDetail?.project_id == proj.project_id
            ConfirmedProjectRow(
                project = proj,
                isExpanded = isExpanded,
                detail = if (isExpanded) uiState.expandedProjectDetail else null,
                onToggleDetail = {
                    scope.launch {
                        onStateChange(controller.toggleDetail(uiState, proj.project_id))
                    }
                }
            )
        }

        val pendingOrDecided = uiState.proposals.filter { it.status != "CONFIRMED" }
        if (pendingOrDecided.isNotEmpty()) {
            Spacer(modifier = Modifier.height(TowerSpacing.md))
            HorizontalDivider(color = palette.inkMuted.copy(alpha = 0.25f))
            Spacer(modifier = Modifier.height(TowerSpacing.sm))
            StatusBadge(label = "DISCOVERY PROPOSALS (${pendingOrDecided.size})", color = palette.brand)
            Spacer(modifier = Modifier.height(TowerSpacing.xs))
            Text(
                text = "Confirming registers project identity only; it does NOT approve commands or resume sessions.",
                color = palette.inkMuted,
                style = MaterialTheme.typography.bodySmall
            )
            pendingOrDecided.forEach { proposal ->
                Spacer(modifier = Modifier.height(TowerSpacing.sm))
                DiscoveryProposalCard(
                    proposal = proposal,
                    enabled = !uiState.submitting,
                    onConfirm = { onStateChange(controller.requestDecision(uiState, proposal, "CONFIRM")) },
                    onReject = { onStateChange(controller.requestDecision(uiState, proposal, "REJECT")) }
                )
            }
        }
    }

    val confirm = uiState.pendingConfirm
    if (confirm != null) {
        val p = confirm.proposal
        val isConfirm = confirm.action == "CONFIRM"
        AlertDialog(
            onDismissRequest = { onStateChange(controller.cancelDecision(uiState)) },
            title = {
                Text(if (isConfirm) "Confirm ${p.display_name}?" else "Reject ${p.display_name}?")
            },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(TowerSpacing.xs)) {
                    Text(
                        "${repoIdentityKindLabel(p.repo_identity)}: ${p.repo_identity}",
                        style = MaterialTheme.typography.bodySmall,
                        fontFamily = FontFamily.Monospace
                    )
                    Text("Worktrees: ${p.worktrees.size} · Confidence: ${p.confidence}", style = MaterialTheme.typography.bodySmall)
                    Text(
                        text = if (isConfirm) {
                            "Registers project identity only. Does NOT grant agent control or imply any session is running."
                        } else {
                            "Marks proposal REJECTED in the discovery registry without modifying any files on disk."
                        },
                        style = MaterialTheme.typography.bodySmall
                    )
                }
            },
            confirmButton = {
                TextButton(
                    enabled = !uiState.submitting,
                    onClick = {
                        val snapshot = uiState
                        onStateChange(snapshot.copy(pendingConfirm = null, submitting = true))
                        scope.launch { onStateChange(controller.submitDecision(snapshot)) }
                    },
                    modifier = Modifier.testTag("discovery_confirm_button")
                ) {
                    Text(
                        text = if (isConfirm) "Confirm project" else "Confirm reject",
                        color = if (isConfirm) palette.positive else palette.danger
                    )
                }
            },
            dismissButton = {
                TextButton(onClick = { onStateChange(controller.cancelDecision(uiState)) }) {
                    Text("Cancel")
                }
            }
        )
    }
}

@Composable
private fun ConfirmedProjectRow(
    project: DiscoveryConfirmedProjectDto,
    isExpanded: Boolean,
    detail: DiscoveryProjectDetailDto?,
    onToggleDetail: () -> Unit
) {
    val palette = LocalTowerPalette.current
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .background(palette.canvas, RoundedCornerShape(10.dp))
            .padding(TowerSpacing.sm),
        verticalArrangement = Arrangement.spacedBy(3.dp)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text(
                text = project.display_name,
                color = palette.ink,
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.SemiBold,
                modifier = Modifier.weight(1f)
            )
            StatusBadge(label = "CONFIRMED", color = palette.positive)
        }
        Text(
            text = "${repoIdentityKindLabel(project.repo_identity)}: ${project.repo_identity}",
            color = palette.inkMuted,
            style = MaterialTheme.typography.bodySmall,
            fontFamily = FontFamily.Monospace
        )
        Text(
            text = "Worktrees: ${project.worktree_count} · Agent control: Not granted · Sessions: ${if (project.observed_session_count > 0) "${project.observed_session_count} historical" else "Unknown"}",
            color = palette.inkMuted,
            style = MaterialTheme.typography.bodySmall
        )
        OutlinedButton(
            onClick = onToggleDetail,
            modifier = Modifier.fillMaxWidth().testTag("confirmed_detail_${project.project_id}")
        ) {
            Text(if (isExpanded) "Hide details" else "View read-only details")
        }
        if (isExpanded && detail != null) {
            ConfirmedProjectDetailCard(detail = detail)
        }
    }
}

@Composable
private fun ConfirmedProjectDetailCard(detail: DiscoveryProjectDetailDto) {
    val palette = LocalTowerPalette.current
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .padding(top = TowerSpacing.xs),
        verticalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        HorizontalDivider(color = palette.inkMuted.copy(alpha = 0.25f))
        Text("Project ID: ${detail.project_id}", color = palette.inkMuted, style = MaterialTheme.typography.bodySmall, fontFamily = FontFamily.Monospace)
        Text(
            "Confirmed by: ${detail.confirmed_by} · At: ${detail.confirmed_at.take(19)}Z",
            color = palette.inkMuted,
            style = MaterialTheme.typography.bodySmall
        )
        Text("Evidence source: ${detail.evidence_source}", color = palette.inkMuted, style = MaterialTheme.typography.bodySmall)
        Text(
            "Agent control: Not granted (read-only identity)",
            color = palette.caution,
            style = MaterialTheme.typography.bodySmall,
            fontWeight = FontWeight.Medium
        )
        Text(
            "Worktrees (${detail.worktrees.size}):",
            color = palette.ink,
            style = MaterialTheme.typography.labelMedium
        )
        detail.worktrees.forEach { wt ->
            Text(
                text = "• ${wt.canonical_path} [${wt.branch.orEmpty()}] ${wt.head_sha.orEmpty().take(7)}",
                color = palette.inkMuted,
                style = MaterialTheme.typography.bodySmall,
                fontFamily = FontFamily.Monospace
            )
        }
        Spacer(modifier = Modifier.height(2.dp))
        Text(
            "Provider sessions:",
            color = palette.ink,
            style = MaterialTheme.typography.labelMedium
        )
        if (detail.observed_sessions.isEmpty()) {
            Text(
                text = "Unknown (0 verified associations) · Antigravity 1.6.3: UNASSOCIATED (no canonical workspace path; titles dropped) · Codex CLI 0.167.0: opt-in metadata only (disabled by default).",
                color = palette.inkMuted,
                style = MaterialTheme.typography.bodySmall
            )
        } else {
            Text(
                text = "Historical/discovered — not proven running (${detail.observed_sessions.size} verified association${if (detail.observed_sessions.size == 1) "" else "s"}):",
                color = palette.caution,
                style = MaterialTheme.typography.bodySmall,
                fontWeight = FontWeight.Medium
            )
            detail.observed_sessions.forEach { s ->
                val shortId = s.provider_session_id.take(8)
                val ts = s.last_observed_at.take(19).replace("T", " ")
                Text(
                    text = "• ${s.provider} [$shortId] · ${if (ts.isNotBlank()) "${ts}Z" else "Unknown time"} · ${s.session_state} (${s.confidence})",
                    color = palette.inkMuted,
                    style = MaterialTheme.typography.bodySmall,
                    fontFamily = FontFamily.Monospace
                )
            }
        }
    }
}

@Composable
private fun DiscoveryProposalCard(
    proposal: DiscoveryProposalDto,
    enabled: Boolean,
    onConfirm: () -> Unit,
    onReject: () -> Unit
) {
    val palette = LocalTowerPalette.current
    val badgeColor = when (proposal.status) {
        "CONFIRMED" -> palette.positive
        "REJECTED", "CONFLICT_UNLINKED" -> palette.danger
        else -> palette.caution
    }
    Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text(
                text = proposal.display_name,
                color = palette.ink,
                style = MaterialTheme.typography.labelLarge
            )
            StatusBadge(label = proposal.status, color = badgeColor)
        }
        Text(
            text = proposal.repo_identity,
            color = palette.inkMuted,
            style = MaterialTheme.typography.bodySmall,
            fontFamily = FontFamily.Monospace
        )
        Text(
            text = "Worktrees: ${proposal.worktrees.size} · ${proposal.confidence} · Sessions: Not verified",
            color = palette.inkMuted,
            style = MaterialTheme.typography.bodySmall
        )
        if (proposal.status == "PROPOSED") {
            Spacer(modifier = Modifier.height(4.dp))
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(TowerSpacing.sm)
            ) {
                Button(
                    onClick = onConfirm,
                    enabled = enabled,
                    colors = ButtonDefaults.buttonColors(containerColor = palette.positive),
                    modifier = Modifier.weight(1f).testTag("discovery_accept_${proposal.proposal_id}")
                ) {
                    Text("Confirm")
                }
                OutlinedButton(
                    onClick = onReject,
                    enabled = enabled,
                    modifier = Modifier.weight(1f).testTag("discovery_reject_${proposal.proposal_id}")
                ) {
                    Text("Reject", color = palette.danger)
                }
            }
        }
    }
}
