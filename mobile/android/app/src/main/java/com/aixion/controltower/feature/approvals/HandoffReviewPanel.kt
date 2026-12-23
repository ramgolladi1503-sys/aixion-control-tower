package com.aixion.controltower.feature.approvals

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
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.aixion.controltower.core.api.ApiClient
import com.aixion.controltower.core.api.dto.HandoffRecordDto
import com.aixion.controltower.core.ui.components.StatusBadge
import com.aixion.controltower.core.ui.components.TowerPanel
import com.aixion.controltower.core.ui.theme.LocalTowerPalette
import com.aixion.controltower.core.ui.theme.TowerSpacing
import kotlinx.coroutines.launch

@Composable
internal fun HandoffReviewPanel(refreshSignal: Int = 0) {
    val palette = LocalTowerPalette.current
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val api = remember(context) { ApiClient.create(context.applicationContext) }
    val controller = remember(api) {
        HandoffReviewController(
            listCall = { state -> api.listHandoffs(state = state) },
            getCall = { id -> api.getHandoff(id) },
            eventsCall = { id -> api.listHandoffEvents(id) },
            decideCall = { id, body -> api.decideHandoff(id, body) }
        )
    }
    var uiState by remember { mutableStateOf(HandoffReviewUiState(loading = true)) }

    LaunchedEffect(api, refreshSignal) {
        uiState = controller.refresh(uiState.copy(loading = uiState.handoffs.isEmpty()))
    }

    if (uiState.featureDisabled) return
    if (!uiState.loading && uiState.handoffs.isEmpty() && uiState.errorMessage == null && uiState.statusMessage == null) {
        return
    }

    TowerPanel(
        elevated = true,
        modifier = Modifier.fillMaxWidth().testTag("handoff_review_panel")
    ) {
        StatusBadge(
            label = "MULTI-PROVIDER HANDOFF REVIEW",
            color = palette.brand
        )
        Spacer(modifier = Modifier.height(TowerSpacing.xs))
        Text(
            text = "Pending handoff decisions",
            color = palette.ink,
            style = MaterialTheme.typography.titleMedium.copy(fontWeight = FontWeight.SemiBold),
            modifier = Modifier.semantics { heading() }
        )
        Text(
            text = "Separate from command permission approvals. Cross-provider labels do not prove independent QA.",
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

        if (uiState.requiresRefetch) {
            Spacer(modifier = Modifier.height(TowerSpacing.xs))
            OutlinedButton(
                onClick = { scope.launch { uiState = controller.refresh(uiState.copy(loading = true)) } },
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Refresh handoffs")
            }
        }

        uiState.handoffs.forEach { handoff ->
            Spacer(modifier = Modifier.height(TowerSpacing.sm))
            HandoffReviewCard(
                handoff = handoff,
                eventCount = uiState.eventsById[handoff.handoff_id]?.size ?: 0,
                enabled = !uiState.submitting && !uiState.loading,
                onAccept = {
                    scope.launch {
                        uiState = controller.requestDecision(uiState, handoff.handoff_id, "ACCEPTED")
                    }
                },
                onReject = {
                    scope.launch {
                        uiState = controller.requestDecision(uiState, handoff.handoff_id, "REJECTED")
                    }
                }
            )
        }
    }

    val confirm = uiState.pendingConfirm
    if (confirm != null) {
        val h = confirm.handoff
        val isAccept = confirm.decision == "ACCEPTED"
        AlertDialog(
            onDismissRequest = { if (!uiState.submitting) uiState = controller.cancelConfirm(uiState) },
            title = {
                Text(if (isAccept) "Accept ${h.handoff_id}?" else "Reject ${h.handoff_id}?")
            },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(TowerSpacing.xs)) {
                    Text("Route: ${h.source_provider} -> ${h.target_provider} (${h.review_independence})")
                    Text(
                        text = "SHA: ${h.source_commit_sha.take(12)} · Result: ${h.result_hash.orEmpty().take(20)}...",
                        style = MaterialTheme.typography.bodySmall,
                        fontFamily = FontFamily.Monospace
                    )
                    Text(
                        text = "Accepting never merges, deploys, or releases code.",
                        style = MaterialTheme.typography.bodySmall
                    )
                    OutlinedTextField(
                        value = confirm.note,
                        onValueChange = { uiState = controller.updateConfirmNote(uiState, it) },
                        label = { Text("Decision note (optional)") },
                        singleLine = false,
                        modifier = Modifier.fillMaxWidth().testTag("handoff_decision_note")
                    )
                }
            },
            confirmButton = {
                TextButton(
                    enabled = !uiState.submitting,
                    onClick = {
                        val snapshot = uiState
                        uiState = snapshot.copy(submitting = true)
                        scope.launch { uiState = controller.confirmDecision(snapshot) }
                    },
                    modifier = Modifier.testTag("handoff_confirm_button")
                ) {
                    Text(
                        text = if (isAccept) "Confirm Accept" else "Confirm Reject",
                        color = if (isAccept) palette.positive else palette.danger
                    )
                }
            },
            dismissButton = {
                TextButton(
                    enabled = !uiState.submitting,
                    onClick = { uiState = controller.cancelConfirm(uiState) }
                ) {
                    Text("Cancel")
                }
            }
        )
    }
}

@Composable
private fun HandoffReviewCard(
    handoff: HandoffRecordDto,
    eventCount: Int,
    enabled: Boolean,
    onAccept: () -> Unit,
    onReject: () -> Unit
) {
    val palette = LocalTowerPalette.current
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(
            text = "${handoff.handoff_id} · ${handoff.source_provider} ${handoff.source_provider_version} -> ${handoff.target_provider} ${handoff.target_provider_version.orEmpty()}",
            color = palette.ink,
            style = MaterialTheme.typography.labelLarge
        )
        Text(
            text = "Story: ${handoff.story_id} · Task: ${handoff.task_id} · State: ${handoff.state}",
            color = palette.inkMuted,
            style = MaterialTheme.typography.bodySmall
        )
        Text(
            text = "Provenance: ${handoff.review_independence} · Events: $eventCount · merged=${handoff.merged} released=${handoff.released}",
            color = palette.inkMuted,
            style = MaterialTheme.typography.bodySmall
        )
        if (handoff.scoped_objective.isNotBlank()) {
            Text(
                text = "Objective: ${handoff.scoped_objective}",
                color = palette.ink,
                style = MaterialTheme.typography.bodySmall
            )
        }
        if (!handoff.result_summary.isNullOrBlank()) {
            Text(
                text = "Result: ${handoff.result_summary}",
                color = palette.ink,
                style = MaterialTheme.typography.bodySmall
            )
        }
        Text(
            text = "Artifacts: ${handoff.allowed_artifacts.joinToString(", ")}",
            color = palette.inkMuted,
            style = MaterialTheme.typography.bodySmall
        )
        Text(
            text = "SHA: ${handoff.source_commit_sha}\nResult hash: ${handoff.result_hash.orEmpty()}\nExpires: ${handoff.expires_at}",
            color = palette.inkMuted,
            style = MaterialTheme.typography.bodySmall,
            fontFamily = FontFamily.Monospace
        )
        Spacer(modifier = Modifier.height(4.dp))
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(TowerSpacing.sm)
        ) {
            Button(
                onClick = onAccept,
                enabled = enabled,
                colors = ButtonDefaults.buttonColors(containerColor = palette.positive),
                modifier = Modifier.weight(1f).testTag("handoff_accept_${handoff.handoff_id}")
            ) {
                Text("Accept")
            }
            OutlinedButton(
                onClick = onReject,
                enabled = enabled,
                modifier = Modifier.weight(1f).testTag("handoff_reject_${handoff.handoff_id}")
            ) {
                Text("Reject", color = palette.danger)
            }
        }
    }
}
