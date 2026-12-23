package com.aixion.controltower.feature.projects

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.aixion.controltower.core.api.ApiClient
import com.aixion.controltower.core.api.dto.DiscoveryProposalDto
import com.aixion.controltower.core.ui.components.StatusBadge
import com.aixion.controltower.core.ui.components.TowerPanel
import com.aixion.controltower.core.ui.theme.LocalTowerPalette
import com.aixion.controltower.core.ui.theme.TowerSpacing
import kotlinx.coroutines.launch

@Composable
internal fun DiscoveredProjectsPanel() {
    val palette = LocalTowerPalette.current
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val api = remember { ApiClient.create(context.applicationContext) }
    val controller = remember(api) {
        DiscoveredProjectsController(
            listProposalsCall = { f -> api.listDiscoveryProposals(f) },
            listConfirmedCall = { api.listDiscoveryProjects() },
            confirmCall = { id -> api.confirmDiscoveryProposal(id) },
            rejectCall = { id -> api.rejectDiscoveryProposal(id) },
            detailCall = { id -> api.getDiscoveryProjectDetail(id) }
        )
    }
    var uiState by remember { mutableStateOf(DiscoveredProjectsUiState(loading = true)) }

    LaunchedEffect(Unit) {
        uiState = controller.refresh(uiState.copy(loading = true))
    }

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
            StatusBadge(label = "DISCOVERED PROJECTS", color = palette.brand)
            TextButton(
                enabled = !uiState.submitting,
                onClick = { scope.launch { uiState = controller.refresh(uiState.copy(loading = uiState.proposals.isEmpty())) } }
            ) {
                Text("Refresh")
            }
        }
        Text(
            text = "Project proposals",
            color = palette.ink,
            style = MaterialTheme.typography.titleMedium.copy(fontWeight = FontWeight.SemiBold),
            modifier = Modifier.semantics { heading() }
        )
        Text(
            text = "Read-only Git discovery. Confirming a project does NOT approve commands, resume sessions, or grant agent control.",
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

        if (!uiState.loading && uiState.proposals.isEmpty() && uiState.errorMessage == null) {
            Spacer(modifier = Modifier.height(TowerSpacing.sm))
            Text(
                text = "No discovered project proposals yet.",
                color = palette.inkMuted,
                style = MaterialTheme.typography.bodySmall
            )
        }

        uiState.proposals.forEach { proposal ->
            Spacer(modifier = Modifier.height(TowerSpacing.sm))
            DiscoveryProposalCard(
                proposal = proposal,
                enabled = !uiState.submitting,
                onConfirm = {
                    uiState = controller.requestDecision(uiState, proposal, "CONFIRM")
                },
                onReject = {
                    uiState = controller.requestDecision(uiState, proposal, "REJECT")
                }
            )
        }
    }

    val confirm = uiState.pendingConfirm
    if (confirm != null) {
        val p = confirm.proposal
        val isConfirm = confirm.action == "CONFIRM"
        AlertDialog(
            onDismissRequest = { if (!uiState.submitting) uiState = controller.cancelDecision(uiState) },
            title = {
                Text(if (isConfirm) "Confirm ${p.display_name}?" else "Reject ${p.display_name}?")
            },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(TowerSpacing.xs)) {
                    Text("Identity: ${p.repo_identity}", style = MaterialTheme.typography.bodySmall, fontFamily = FontFamily.Monospace)
                    Text("Worktrees: ${p.worktrees.size} · Confidence: ${p.confidence}", style = MaterialTheme.typography.bodySmall)
                    Text(
                        text = if (isConfirm) {
                            "This registers the project identity only. It does NOT approve commands or imply any session is running."
                        } else {
                            "This marks the proposal REJECTED in the discovery registry without modifying any files on disk."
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
                        uiState = snapshot.copy(pendingConfirm = null, submitting = true)
                        scope.launch { uiState = controller.submitDecision(snapshot) }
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
                TextButton(
                    onClick = { uiState = controller.cancelDecision(uiState) }
                ) {
                    Text("Cancel")
                }
            }
        )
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
            text = "Worktrees: ${proposal.worktrees.size} · ${proposal.confidence} · Sessions: UNKNOWN (not auto-resumable)",
            color = palette.inkMuted,
            style = MaterialTheme.typography.bodySmall
        )
        proposal.worktrees.take(3).forEach { wt ->
            Text(
                text = "• ${wt.canonical_path} [${wt.branch.orEmpty()}]",
                color = palette.inkMuted,
                style = MaterialTheme.typography.bodySmall,
                fontFamily = FontFamily.Monospace
            )
        }
        if (proposal.worktrees.size > 3) {
            Text(
                text = "  +${proposal.worktrees.size - 3} more worktrees",
                color = palette.inkMuted,
                style = MaterialTheme.typography.bodySmall
            )
        }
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
