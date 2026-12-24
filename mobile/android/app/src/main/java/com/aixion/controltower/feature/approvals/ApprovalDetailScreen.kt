package com.aixion.controltower.feature.approvals

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CheckboxDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.aixion.controltower.core.model.ApprovalStatus
import com.aixion.controltower.core.model.ApprovalSummary
import com.aixion.controltower.core.model.RiskLevel
import com.aixion.controltower.core.ui.components.ColorfulWaveAccentStrip
import com.aixion.controltower.core.ui.components.DiffBlock
import com.aixion.controltower.core.ui.components.RiskBadge
import com.aixion.controltower.core.ui.components.StatusBadge
import com.aixion.controltower.core.ui.components.TowerPanel
import com.aixion.controltower.core.ui.components.TowerSectionHeader
import com.aixion.controltower.core.ui.theme.ColorfulMinimalismColors
import com.aixion.controltower.core.ui.theme.LocalTowerPalette
import com.aixion.controltower.core.ui.theme.TowerRadius
import com.aixion.controltower.core.ui.theme.TowerSpacing
import com.aixion.controltower.core.ui.theme.towerScreenHorizontalPadding
import kotlinx.coroutines.delay
import java.time.Duration
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.time.format.FormatStyle
import java.util.Locale

@Composable
fun ApprovalDetailScreen(
    viewModel: ApprovalsViewModel = viewModel(),
    onOpenDiff: () -> Unit = {},
    onDecisionSubmitted: () -> Unit = {}
) {
    val state by viewModel.state.collectAsState()
    val approval = state.selectedApproval

    if (approval == null) {
        val detailMessage = state.lastActionMessage?.takeIf {
            it.startsWith("Failed to open approval") &&
                (state.lastActionApprovalId == state.detailTargetApprovalId || state.detailTargetApprovalId == null)
        } ?: state.errorMessage
        val retryTarget = state.detailTargetApprovalId?.takeIf { state.openingApprovalId == null }
        ApprovalDetailEmptyContent(
            loading = state.openingApprovalId != null,
            message = detailMessage,
            onRetry = retryTarget?.let { targetId -> { viewModel.openApprovalById(targetId) } }
        )
        return
    }

    ApprovalDetailContent(
        approval = approval,
        lastActionMessage = state.lastActionMessage,
        lastActionApprovalId = state.lastActionApprovalId,
        decisionInFlight = state.decisionInFlight,
        decisionNeedsReconciliation = state.decisionNeedsReconciliation,
        onReconcileDecision = viewModel::reconcileDecisionStatus,
        onOpenDiff = onOpenDiff,
        onApprove = {
            viewModel.decide(
                decision = "approve",
                reason = "Approved from mobile detail review.",
                onCompleted = onDecisionSubmitted
            )
        },
        onReject = {
            viewModel.decide(
                decision = "reject",
                reason = "Rejected from mobile detail review.",
                onCompleted = onDecisionSubmitted
            )
        },
    )
}

@Composable
private fun GovernanceVerificationPanel(approval: ApprovalSummary) {
    val palette = LocalTowerPalette.current
    val hasFingerprint = !approval.reviewFingerprint.isNullOrBlank()
    val sourceVerified = approval.verifiedSource
    TowerPanel(
        modifier = Modifier
            .fillMaxWidth()
            .testTag("approval-governance-panel")
    ) {
        Text(
            text = "Governance Verification",
            style = MaterialTheme.typography.titleSmall,
            fontWeight = FontWeight.SemiBold,
            color = palette.ink
        )
        Spacer(modifier = Modifier.height(6.dp))
        GovernanceTierRow(label = "Approval record exists", verified = true)
        GovernanceTierRow(label = "Review fingerprint bound", verified = hasFingerprint)
        GovernanceTierRow(label = "Connector source verified", verified = sourceVerified)
        GovernanceTierRow(label = "Host hook enforcement (pending live run)", verified = false)
        GovernanceTierRow(label = "OS sandbox enforcement: NOT YET VERIFIED", verified = false)
    }
}

@Composable
private fun GovernanceTierRow(label: String, verified: Boolean) {
    val palette = LocalTowerPalette.current
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 2.dp),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically
    ) {
        Text(
            text = label,
            style = MaterialTheme.typography.bodySmall,
            color = palette.inkMuted,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.weight(1f)
        )
        Text(
            text = if (verified) "VERIFIED" else "PENDING",
            style = MaterialTheme.typography.labelSmall,
            fontWeight = FontWeight.SemiBold,
            color = if (verified) palette.positive else palette.inkMuted
        )
    }
}

@Composable
internal fun ApprovalDetailEmptyContent(
    loading: Boolean,
    message: String?,
    onRetry: (() -> Unit)?
) {
    val palette = LocalTowerPalette.current
    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(androidx.compose.ui.graphics.Color.Transparent)
            .padding(horizontal = towerScreenHorizontalPadding(), vertical = TowerSpacing.lg),
        verticalArrangement = Arrangement.Center
    ) {
        TowerPanel(elevated = true) {
            when {
                loading -> {
                    Text(
                        "Loading requested approval…",
                        modifier = Modifier.testTag("approval-detail-loading"),
                        color = palette.ink,
                        fontSize = 18.sp,
                        fontWeight = FontWeight.SemiBold
                    )
                    Spacer(modifier = Modifier.height(TowerSpacing.sm))
                    Text(
                        "The app is fetching this approval from the authenticated backend.",
                        color = palette.inkMuted,
                        fontSize = 14.sp
                    )
                }
                message != null -> {
                    Text(
                        "Approval unavailable",
                        color = palette.ink,
                        fontSize = 22.sp,
                        fontWeight = FontWeight.SemiBold
                    )
                    Spacer(modifier = Modifier.height(TowerSpacing.sm))
                    Text(
                        message,
                        modifier = Modifier.testTag("approval-detail-open-error"),
                        color = palette.inkMuted,
                        fontSize = 14.sp
                    )
                    onRetry?.let { retry ->
                        Spacer(modifier = Modifier.height(TowerSpacing.md))
                        OutlinedButton(
                            onClick = retry,
                            modifier = Modifier
                                .fillMaxWidth()
                                .heightIn(min = 48.dp)
                        ) {
                            Text("Retry approval load", color = palette.brand)
                        }
                    }
                }
                else -> {
                    Text(
                        "No approval selected",
                        color = palette.ink,
                        fontSize = 22.sp,
                        fontWeight = FontWeight.SemiBold
                    )
                    Spacer(modifier = Modifier.height(TowerSpacing.sm))
                    Text(
                        "Open the inbox and select a request to review.",
                        color = palette.inkMuted,
                        fontSize = 14.sp
                    )
                }
            }
        }
    }
}

@Composable
fun ApprovalDetailContent(
    approval: ApprovalSummary,
    lastActionMessage: String?,
    onOpenDiff: () -> Unit,
    onApprove: () -> Unit,
    onReject: () -> Unit,
    lastActionApprovalId: String? = null,
    decisionInFlight: Boolean = false,
    decisionNeedsReconciliation: Boolean = false,
    onReconcileDecision: () -> Unit = {}
) {
    val palette = LocalTowerPalette.current
    var decisionClock by remember(approval.id) { mutableStateOf(Instant.now()) }
    val expiryInstant = remember(approval.expiresAt) {
        ApprovalDecisionPolicy.expiryInstant(approval.expiresAt)
    }
    LaunchedEffect(approval.id, approval.expiresAt) {
        while (true) {
            val now = Instant.now()
            decisionClock = now
            val expiry = expiryInstant ?: break
            val remainingMillis = Duration.between(now, expiry).toMillis()
            if (remainingMillis <= 0) break
            delay(minOf(remainingMillis, 1_000L))
        }
    }
    val decisionBlockReason = ApprovalDecisionPolicy.blockReason(approval, decisionClock)
    val hasUnsupportedData = approval.status == ApprovalStatus.UNKNOWN || approval.risk == RiskLevel.UNKNOWN
    val isBlocked = approval.status == ApprovalStatus.BLOCKED || approval.risk == RiskLevel.BLOCKED
    val isPending = approval.status in setOf(ApprovalStatus.REQUESTED, ApprovalStatus.PENDING_REVIEW)
    val canDecide = !decisionInFlight && !decisionNeedsReconciliation &&
        isPending && !isBlocked && !hasUnsupportedData && decisionBlockReason == null
    val hasRequiredActions = approval.requiredActions.isNotEmpty()
    val hasExactToolRequest = approval.hasExactToolRequestPayload()
    // Review acknowledgment is strictly bound to approval.id + reviewFingerprint.
    // Whenever either changes, the reviewer must explicitly re-acknowledge.
    var reviewedCurrentFingerprint by remember(approval.id, approval.reviewFingerprint) {
        mutableStateOf(false)
    }
    val requiresFullDiffReview = requiresExplicitRiskConfirmation(approval.risk) &&
        !hasExactToolRequest && approval.files.isNotEmpty()
    var fullDiffOpened by rememberSaveable(approval.id, approval.files, approval.risk, approval.status) {
        mutableStateOf(false)
    }
    var fullDiffReviewed by remember(approval.id, approval.reviewFingerprint) {
        mutableStateOf(false)
    }
    val canApprove = canDecide && !hasRequiredActions &&
        (!hasExactToolRequest || reviewedCurrentFingerprint) &&
        (!requiresFullDiffReview || (fullDiffOpened && fullDiffReviewed))
    val requiresRiskConfirmation = requiresExplicitRiskConfirmation(approval.risk)
    var showRiskConfirmation by remember(approval.id) { mutableStateOf(false) }
    var showTechnicalDetails by remember(approval.id) { mutableStateOf(false) }

    val horizontalPadding = towerScreenHorizontalPadding()

    // Poket V4 layout blueprint:
    // CompactApprovalHeader + LazyColumn(weight(1f)) + non-overlapping ReviewAndDecisionFooter.
    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(androidx.compose.ui.graphics.Color.Transparent)
    ) {
        CompactApprovalHeader(
            approval = approval,
            now = decisionClock,
            hasUnsupportedData = hasUnsupportedData,
            modifier = Modifier
                .fillMaxWidth()
                .testTag("approval-detail-hero")
        )

        LazyColumn(
            modifier = Modifier
                .testTag("approval-detail-list")
                .weight(1f)
                .fillMaxWidth()
                .padding(horizontal = horizontalPadding),
            contentPadding = PaddingValues(top = TowerSpacing.md, bottom = TowerSpacing.md),
            verticalArrangement = Arrangement.spacedBy(TowerSpacing.md)
        ) {
            if (lastActionMessage != null && lastActionApprovalId == approval.id) {
                item { DetailPanel(title = "Last Action", body = lastActionMessage) }
            }

            if (hasUnsupportedData) {
                item {
                    WarningPanel(
                        title = "Unsupported approval data",
                        body = "The backend returned a status or risk value this app does not recognize. Decisions are disabled until the app and backend versions are compatible."
                    )
                }
            } else if (isBlocked) {
                item {
                    WarningPanel(
                        title = "Approval blocked",
                        body = "This request violates a hard safety rule. It cannot be approved from mobile."
                    )
                }
            } else if (decisionBlockReason != null) {
                item {
                    WarningPanel(
                        title = "Decision blocked",
                        body = decisionBlockReason
                    )
                }
            } else if (!isPending && !decisionNeedsReconciliation && !decisionInFlight) {
                item {
                    ReadOnlyStatusPanel(status = approval.status)
                }
            }

            if (hasRequiredActions) {
                item { RequiredActionsPanel(actions = approval.requiredActions) }
            }

            if (hasExactToolRequest) {
                item { ExactToolRequestHeader() }
                items(approval.files) { file -> DiffBlock(file = file) }
                item {
                    ExactToolDecisionContext(
                        approval = approval,
                        modifier = Modifier.testTag("approval-exact-tool-decision-context")
                    )
                }
            } else {
                item {
                    DetailPanel(
                        title = "Summary",
                        body = approval.summary.ifBlank { "No summary supplied by the backend." }
                    )
                }
                item {
                    TowerSectionHeader(
                        title = "File Changes",
                        subtitle = "Long lines scroll horizontally. Open the full diff before approving risky changes.",
                        modifier = Modifier.testTag("approval-file-changes")
                    )
                }
                items(approval.files) { file -> DiffBlock(file = file) }
                item {
                    OutlinedButton(
                        onClick = {
                            if (requiresFullDiffReview) {
                                fullDiffOpened = true
                                fullDiffReviewed = false
                            }
                            onOpenDiff()
                        },
                        border = BorderStroke(1.dp, palette.brand),
                        modifier = Modifier
                            .fillMaxWidth()
                            .heightIn(min = 48.dp)
                            .testTag("approval-full-diff-review")
                    ) {
                        Text("Review Full Diff", color = palette.brand, fontWeight = FontWeight.SemiBold)
                    }
                }
            }

            item {
                DetailPanel(
                    title = "Risk Rationale",
                    body = approval.riskReasons.ifEmpty {
                        listOf("No risk rationale was supplied by the backend.")
                    }.joinToString("\n")
                )
            }
            item {
                DetailPanel(
                    title = "Test Plan",
                    body = approval.testPlan.ifEmpty { listOf("No tests listed") }.joinToString("\n")
                )
            }
            item {
                DetailPanel(
                    title = "Rollback Plan",
                    body = approval.rollbackPlan.ifBlank { "No rollback plan provided" }
                )
            }
            item {
                GovernanceVerificationPanel(approval = approval)
            }
            // Technical details collapsed by default so critical info sits above the fold.
            item {
                TechnicalDetailsDisclosure(
                    approval = approval,
                    expanded = showTechnicalDetails,
                    onToggle = { showTechnicalDetails = !showTechnicalDetails }
                )
            }
        }

        // Non-overlapping footer strictly inside Column, shown ONLY while pending/reconciling/submitting.
        // Terminal states (APPROVED, DENIED, REJECTED, EXPIRED, etc.) are strictly read-only.
        if (canDecide || decisionInFlight || decisionNeedsReconciliation) {
            ReviewAndDecisionFooter(
                approval = approval,
                canApprove = canApprove,
                canDecide = canDecide,
                hasExactToolRequest = hasExactToolRequest,
                exactToolChecked = reviewedCurrentFingerprint,
                onExactToolCheckedChange = { reviewedCurrentFingerprint = it },
                requiresFullDiffReview = requiresFullDiffReview,
                fullDiffOpened = fullDiffOpened,
                fullDiffChecked = fullDiffReviewed,
                onFullDiffCheckedChange = { fullDiffReviewed = it },
                decisionInFlight = decisionInFlight,
                decisionNeedsReconciliation = decisionNeedsReconciliation,
                lastActionMessage = lastActionMessage,
                lastActionApprovalId = lastActionApprovalId,
                onReconcileDecision = onReconcileDecision,
                onApprove = {
                    if (requiresRiskConfirmation) {
                        showRiskConfirmation = true
                    } else {
                        onApprove()
                    }
                },
                onDeny = onReject,
                modifier = Modifier.fillMaxWidth()
            )
        }
    }

    if (showRiskConfirmation) {
        AlertDialog(
            containerColor = palette.surfaceRaised,
            titleContentColor = palette.ink,
            textContentColor = palette.ink,
            onDismissRequest = { showRiskConfirmation = false },
            title = { Text("Confirm high-risk approval") },
            text = {
                Column(
                    modifier = Modifier
                        .testTag("approval-high-risk-confirmation")
                        .heightIn(max = 380.dp)
                        .verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(TowerSpacing.sm)
                ) {
                    Text(
                        "1. What is being authorized",
                        color = palette.inkMuted,
                        style = MaterialTheme.typography.labelMedium,
                        fontWeight = FontWeight.SemiBold
                    )
                    Text(
                        approval.title,
                        color = palette.ink,
                        style = MaterialTheme.typography.titleSmall,
                        fontWeight = FontWeight.SemiBold
                    )
                    if (approval.summary.isNotBlank()) {
                        Text(
                            approval.summary,
                            color = palette.inkMuted,
                            style = MaterialTheme.typography.bodyMedium
                        )
                    }
                    Text(
                        "2. Affected project & risk",
                        color = palette.inkMuted,
                        style = MaterialTheme.typography.labelMedium,
                        fontWeight = FontWeight.SemiBold
                    )
                    Text(
                        "${approval.projectName} · ${approval.targetBranch.ifBlank { "Current workspace" }} · " +
                            "${approval.risk.name.lowercase().replace('_', ' ').replaceFirstChar { it.titlecase() }} risk",
                        color = palette.ink,
                        style = MaterialTheme.typography.bodyMedium
                    )
                    if (approval.riskReasons.isNotEmpty()) {
                        Text(
                            "3. What can change",
                            color = palette.inkMuted,
                            style = MaterialTheme.typography.labelMedium,
                            fontWeight = FontWeight.SemiBold
                        )
                        Text(
                            approval.riskReasons.joinToString("\n"),
                            color = palette.ink,
                            style = MaterialTheme.typography.bodyMedium
                        )
                    }
                    if (hasExactToolRequest) {
                        Text(
                            "4. Exact requested action",
                            color = palette.inkMuted,
                            style = MaterialTheme.typography.labelMedium,
                            fontWeight = FontWeight.SemiBold
                        )
                        approval.files.forEach { file ->
                            Column(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .background(palette.canvas, RoundedCornerShape(8.dp))
                                    .border(1.dp, palette.line, RoundedCornerShape(8.dp))
                                    .padding(TowerSpacing.sm),
                                verticalArrangement = Arrangement.spacedBy(TowerSpacing.xs)
                            ) {
                                Text(
                                    file.path,
                                    modifier = Modifier.testTag("approval-confirmation-tool-path"),
                                    color = palette.brand,
                                    style = MaterialTheme.typography.labelMedium,
                                    fontWeight = FontWeight.SemiBold
                                )
                                Text(
                                    file.diff,
                                    modifier = Modifier
                                        .testTag("approval-confirmation-tool-arguments")
                                        .horizontalScroll(rememberScrollState()),
                                    color = palette.ink,
                                    style = MaterialTheme.typography.bodySmall,
                                    fontFamily = FontFamily.Monospace,
                                    softWrap = false
                                )
                            }
                        }
                    }
                }
            },
            confirmButton = {
                Button(
                    onClick = {
                        showRiskConfirmation = false
                        onApprove()
                    },
                    enabled = canApprove && !decisionInFlight,
                    colors = ButtonDefaults.buttonColors(
                        containerColor = ColorfulMinimalismColors.approveBright,
                        contentColor = ColorfulMinimalismColors.midnight
                    ),
                    modifier = Modifier.heightIn(min = 48.dp)
                ) { Text("Approve this request", fontWeight = FontWeight.SemiBold) }
            },
            dismissButton = {
                OutlinedButton(
                    onClick = { showRiskConfirmation = false },
                    modifier = Modifier.heightIn(min = 48.dp)
                ) { Text("Go back", color = palette.ink) }
            }
        )
    }
}

@Composable
@OptIn(ExperimentalLayoutApi::class)
private fun CompactApprovalHeader(
    approval: ApprovalSummary,
    now: Instant,
    hasUnsupportedData: Boolean,
    modifier: Modifier = Modifier
) {
    val palette = LocalTowerPalette.current
    val horizontalPadding = towerScreenHorizontalPadding()
    val statusLabel = authoritativeStatusLabel(approval.status, hasUnsupportedData)
    val statusColor = when {
        hasUnsupportedData -> palette.danger
        approval.status == ApprovalStatus.APPROVED -> palette.positive
        approval.status == ApprovalStatus.BLOCKED ||
            approval.status == ApprovalStatus.REJECTED ||
            approval.status == ApprovalStatus.FAILED ||
            approval.status == ApprovalStatus.TESTS_FAILED -> palette.danger
        approval.status in setOf(ApprovalStatus.REQUESTED, ApprovalStatus.PENDING_REVIEW) -> palette.caution
        else -> palette.inkMuted
    }
    val expiryCountdown = formatApprovalExpiryCountdown(approval.expiresAt, now)
    val expiringSoon = ApprovalDecisionPolicy.expiryInstant(approval.expiresAt)?.let {
        Duration.between(now, it).seconds in 1..300
    } == true

    Column(
        modifier = modifier
            .background(palette.surface)
            .padding(horizontal = horizontalPadding, vertical = TowerSpacing.md),
        verticalArrangement = Arrangement.spacedBy(TowerSpacing.xs)
    ) {
        FlowRow(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(TowerSpacing.sm),
            verticalArrangement = Arrangement.spacedBy(TowerSpacing.xs)
        ) {
            StatusBadge(
                label = statusLabel,
                color = statusColor,
                fontSize = 12.sp,
                uppercase = false
            )
            RiskBadge(approval.risk, readable = true)
            Text(
                text = expiryCountdown,
                color = if (expiringSoon) palette.caution else palette.inkMuted,
                fontSize = 12.sp,
                lineHeight = 16.sp,
                modifier = Modifier
                    .align(Alignment.CenterVertically)
                    .testTag("approval-decision-expiry-countdown")
            )
        }
        Text(
            text = approval.title,
            color = palette.ink,
            fontSize = 19.sp,
            fontWeight = FontWeight.SemiBold,
            lineHeight = 24.sp,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis
        )
        Text(
            text = buildString {
                append(approval.sourceLabel)
                append(" · ")
                append(approval.projectName.ifBlank { "No project" })
                if (approval.verifiedSource) append(" · Verified")
            },
            color = palette.inkMuted,
            fontSize = 13.sp,
            lineHeight = 18.sp,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.testTag("approval-decision-context")
        )
        Spacer(modifier = Modifier.height(2.dp))
        ColorfulWaveAccentStrip(
            modifier = Modifier.fillMaxWidth()
        )
    }
}

private fun authoritativeStatusLabel(status: ApprovalStatus, hasUnsupportedData: Boolean): String {
    if (hasUnsupportedData || status == ApprovalStatus.UNKNOWN) return "Unsupported data"
    return status.name.lowercase().replace('_', ' ').replaceFirstChar { it.titlecase() }
}

@Composable
private fun ReadOnlyStatusPanel(status: ApprovalStatus) {
    val palette = LocalTowerPalette.current
    val statusText = authoritativeStatusLabel(status, hasUnsupportedData = false)
    val accentColor = when (status) {
        ApprovalStatus.APPROVED -> palette.positive
        ApprovalStatus.REJECTED, ApprovalStatus.FAILED, ApprovalStatus.TESTS_FAILED, ApprovalStatus.BLOCKED -> palette.danger
        else -> palette.inkMuted
    }
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .background(accentColor.copy(alpha = 0.10f), RoundedCornerShape(TowerRadius.md))
            .border(1.dp, accentColor.copy(alpha = 0.35f), RoundedCornerShape(TowerRadius.md))
            .padding(TowerSpacing.md)
    ) {
        Text(
            text = "Read-only · $statusText",
            color = accentColor,
            fontSize = 14.sp,
            fontWeight = FontWeight.SemiBold
        )
        Spacer(modifier = Modifier.height(TowerSpacing.xs))
        Text(
            text = "Backend status is $statusText. Decision controls are hidden for closed requests.",
            color = palette.ink,
            fontSize = 14.sp,
            lineHeight = 20.sp
        )
    }
}

@Composable
private fun ReviewAndDecisionFooter(
    approval: ApprovalSummary,
    canApprove: Boolean,
    canDecide: Boolean,
    hasExactToolRequest: Boolean,
    exactToolChecked: Boolean,
    onExactToolCheckedChange: (Boolean) -> Unit,
    requiresFullDiffReview: Boolean,
    fullDiffOpened: Boolean,
    fullDiffChecked: Boolean,
    onFullDiffCheckedChange: (Boolean) -> Unit,
    decisionInFlight: Boolean,
    decisionNeedsReconciliation: Boolean,
    lastActionMessage: String? = null,
    lastActionApprovalId: String? = null,
    onReconcileDecision: () -> Unit,
    onApprove: () -> Unit,
    onDeny: () -> Unit,
    modifier: Modifier = Modifier
) {
    val palette = LocalTowerPalette.current
    val horizontalPadding = towerScreenHorizontalPadding()
    val riskLabel = approval.risk.name.lowercase().replace('_', ' ').replaceFirstChar { it.titlecase() }

    Column(
        modifier = modifier
            .background(palette.surface)
    ) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(1.dp)
                .background(palette.line)
        )
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = horizontalPadding, vertical = TowerSpacing.sm),
            verticalArrangement = Arrangement.spacedBy(TowerSpacing.xs)
        ) {
            if (lastActionMessage != null && lastActionApprovalId == approval.id && !decisionInFlight && !decisionNeedsReconciliation) {
                val isError = lastActionMessage.contains("409") ||
                    lastActionMessage.contains("401") ||
                    lastActionMessage.contains("blocked", ignoreCase = true) ||
                    lastActionMessage.contains("unavailable", ignoreCase = true) ||
                    lastActionMessage.contains("failed", ignoreCase = true) ||
                    lastActionMessage.contains("rejected", ignoreCase = true) ||
                    lastActionMessage.contains("no longer live", ignoreCase = true) ||
                    lastActionMessage.contains("expired", ignoreCase = true)
                Text(
                    text = lastActionMessage,
                    color = if (isError) palette.danger else palette.ink,
                    fontSize = 13.sp,
                    lineHeight = 18.sp,
                    modifier = Modifier
                        .fillMaxWidth()
                        .testTag("approval-footer-last-action")
                        .semantics { liveRegion = LiveRegionMode.Polite }
                )
            }
            if (decisionNeedsReconciliation) {
                Text(
                    text = "Previous decision response was lost. Check server status before retrying.",
                    color = palette.caution,
                    fontSize = 13.sp,
                    lineHeight = 18.sp,
                    modifier = Modifier
                        .testTag("approval-decision-status")
                        .semantics { liveRegion = LiveRegionMode.Polite }
                )
                OutlinedButton(
                    onClick = onReconcileDecision,
                    enabled = !decisionInFlight,
                    border = BorderStroke(1.dp, palette.brand),
                    modifier = Modifier
                        .fillMaxWidth()
                        .heightIn(min = 48.dp)
                ) {
                    Text("Check server status", color = palette.brand, fontWeight = FontWeight.SemiBold)
                }
            } else if (decisionInFlight) {
                Text(
                    text = "Sending decision and waiting for authoritative backend status…",
                    color = palette.caution,
                    fontSize = 13.sp,
                    lineHeight = 18.sp,
                    modifier = Modifier
                        .testTag("approval-decision-status")
                        .semantics { liveRegion = LiveRegionMode.Polite }
                )
            } else if (canDecide) {
                if (hasExactToolRequest) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .heightIn(min = 48.dp)
                            .testTag("approval-exact-tool-review-acknowledgement")
                            .toggleable(
                                value = exactToolChecked,
                                role = Role.Checkbox,
                                onValueChange = onExactToolCheckedChange
                            ),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Checkbox(
                            checked = exactToolChecked,
                            onCheckedChange = null,
                            colors = CheckboxDefaults.colors(
                                checkedColor = palette.brand,
                                checkmarkColor = palette.onBrand,
                                uncheckedColor = palette.inkMuted
                            ),
                            modifier = Modifier.testTag("approval-exact-tool-reviewed")
                        )
                        Text(
                            text = "I reviewed the exact tool request and arguments above.",
                            color = palette.ink,
                            fontSize = 13.sp,
                            lineHeight = 18.sp,
                            modifier = Modifier.weight(1f)
                        )
                    }
                } else if (requiresFullDiffReview) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .heightIn(min = 48.dp)
                            .testTag("approval-full-diff-review-acknowledgement")
                            .toggleable(
                                value = fullDiffChecked,
                                enabled = fullDiffOpened,
                                role = Role.Checkbox,
                                onValueChange = onFullDiffCheckedChange
                            ),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Checkbox(
                            checked = fullDiffChecked,
                            onCheckedChange = null,
                            enabled = fullDiffOpened,
                            colors = CheckboxDefaults.colors(
                                checkedColor = palette.brand,
                                checkmarkColor = palette.onBrand,
                                uncheckedColor = palette.inkMuted
                            ),
                            modifier = Modifier.testTag("approval-full-diff-reviewed")
                        )
                        Text(
                            text = if (fullDiffOpened) {
                                "I reviewed the full file diff above."
                            } else {
                                "Open the full diff before acknowledging review."
                            },
                            color = if (fullDiffOpened) palette.ink else palette.inkMuted,
                            fontSize = 13.sp,
                            lineHeight = 18.sp,
                            modifier = Modifier.weight(1f)
                        )
                    }
                }

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(TowerSpacing.sm),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    OutlinedButton(
                        onClick = onDeny,
                        enabled = canDecide && !decisionInFlight,
                        border = BorderStroke(1.dp, ColorfulMinimalismColors.denyBright.copy(alpha = 0.85f)),
                        modifier = Modifier
                            .weight(1f)
                            .heightIn(min = 48.dp)
                            .semantics {
                                contentDescription = "Deny ${approval.title}. Risk level: $riskLabel."
                            }
                    ) {
                        Text("Deny", color = palette.danger, fontWeight = FontWeight.SemiBold)
                    }
                    Button(
                        onClick = onApprove,
                        enabled = canApprove && !decisionInFlight,
                        colors = ButtonDefaults.buttonColors(
                            containerColor = ColorfulMinimalismColors.approveBright,
                            contentColor = ColorfulMinimalismColors.midnight,
                            disabledContainerColor = palette.surfaceSubtle,
                            disabledContentColor = palette.inkDisabled
                        ),
                        modifier = Modifier
                            .weight(1.3f)
                            .heightIn(min = 48.dp)
                            .semantics {
                                contentDescription = "Approve ${approval.title}. Risk level: $riskLabel."
                            }
                    ) {
                        Text("Approve", fontWeight = FontWeight.SemiBold)
                    }
                }
            }
        }
    }
}

@Composable
private fun ExactToolRequestHeader() {
    val palette = LocalTowerPalette.current
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .testTag("approval-exact-tool-request"),
        verticalArrangement = Arrangement.spacedBy(TowerSpacing.xs)
    ) {
        Text(
            text = "Exact requested tool action",
            color = palette.ink,
            fontSize = 16.sp,
            fontWeight = FontWeight.SemiBold,
            lineHeight = 22.sp,
            modifier = Modifier.testTag("approval-exact-tool-request-header")
        )
        Text(
            text = "Inspect the exact tool name and arguments below. Long lines scroll horizontally.",
            color = palette.inkMuted,
            fontSize = 13.sp,
            lineHeight = 18.sp
        )
    }
}

@Composable
private fun ExactToolDecisionContext(
    approval: ApprovalSummary,
    modifier: Modifier = Modifier
) {
    val palette = LocalTowerPalette.current
    val riskReasons = approval.riskReasons.map(String::trim).filter(String::isNotEmpty)
    TowerPanel(modifier = modifier, elevated = false) {
        Text("Policy & context", color = palette.ink, style = MaterialTheme.typography.titleSmall)
        Spacer(modifier = Modifier.height(TowerSpacing.xs))
        DecisionContextLine(
            "Provider",
            "${approval.sourceLabel} · ${if (approval.verifiedSource) "Verified source" else "Source not verified"}"
        )
        DecisionContextLine("Project", approval.projectName.ifBlank { "Not provided" })
        DecisionContextLine("Target", approval.targetBranch.ifBlank { "Not provided" })
        DecisionContextLine("Expires", formatLocalizedApprovalExpiry(approval.expiresAt))
        Spacer(modifier = Modifier.height(TowerSpacing.xs))
        Text(
            text = "Risk rationale",
            color = palette.inkMuted,
            style = MaterialTheme.typography.bodySmall,
            fontWeight = FontWeight.Medium
        )
        if (riskReasons.isEmpty()) {
            Text(
                text = "No risk rationale was supplied by the backend.",
                color = palette.ink,
                style = MaterialTheme.typography.bodySmall
            )
        } else {
            riskReasons.forEach { reason ->
                Text(reason, color = palette.ink, style = MaterialTheme.typography.bodySmall)
            }
        }
    }
}

internal fun ApprovalSummary.hasExactToolRequestPayload(): Boolean = files.any { file ->
    file.changeType.equals("tool_call", ignoreCase = true) ||
        file.changeType.equals("mcp_tool_call", ignoreCase = true) ||
        file.path.startsWith("mcp://", ignoreCase = true) ||
        file.path.startsWith("antigravity://tool/", ignoreCase = true) ||
        file.path.startsWith("codex://tool/", ignoreCase = true)
}

internal fun requiresExplicitRiskConfirmation(risk: RiskLevel): Boolean =
    risk == RiskLevel.HIGH || risk == RiskLevel.CRITICAL

@Composable
private fun TechnicalDetailsDisclosure(
    approval: ApprovalSummary,
    expanded: Boolean,
    onToggle: () -> Unit
) {
    val palette = LocalTowerPalette.current
    TowerPanel(elevated = false) {
        TextButton(
            onClick = onToggle,
            modifier = Modifier
                .fillMaxWidth()
                .heightIn(min = 48.dp)
        ) {
            Text(
                text = if (expanded) "Hide technical details" else "Show technical details (ID & fingerprint)",
                color = palette.brand,
                fontWeight = FontWeight.Medium
            )
        }
        if (expanded) {
            Spacer(modifier = Modifier.height(TowerSpacing.xs))
            Text(
                "Request and connector identifiers",
                color = palette.ink,
                fontSize = 13.sp,
                fontWeight = FontWeight.SemiBold
            )
            Spacer(modifier = Modifier.height(TowerSpacing.xs))
            Text(
                buildList {
                    add("Approval ID: ${approval.id}")
                    add("Review fingerprint: ${approval.reviewFingerprint?.ifBlank { null } ?: "Not provided"}")
                    add("Source invocation ID: ${approval.sourceInvocationId ?: "Not provided"}")
                    add("Project: ${approval.projectName}")
                    if (approval.projectId.isNotBlank()) add("Project ID: ${approval.projectId}")
                    add("Agent: ${approval.agentName}")
                    add("Provider: ${approval.sourceProvider}")
                    add("Source agent ID: ${approval.sourceAgentId ?: "Not provided"}")
                    add("Session ID: ${approval.sourceSessionId ?: "Not provided"}")
                    add("Expires at: ${formatLocalizedApprovalExpiry(approval.expiresAt)}")
                    add("Source verified: ${if (approval.verifiedSource) "Yes" else "No"}")
                }.joinToString("\n"),
                color = palette.inkMuted,
                fontSize = 12.sp,
                fontFamily = FontFamily.Monospace,
                lineHeight = 18.sp
            )
        }
    }
}

internal fun formatLocalizedApprovalExpiry(
    value: String?,
    locale: Locale = Locale.getDefault(),
    zoneId: ZoneId = ZoneId.systemDefault()
): String {
    if (value.isNullOrBlank()) return "Not provided"
    val instant = ApprovalDecisionPolicy.expiryInstant(value) ?: return value
    return DateTimeFormatter.ofLocalizedDateTime(FormatStyle.MEDIUM)
        .withLocale(locale)
        .withZone(zoneId)
        .format(instant)
}

internal fun formatApprovalExpiryCountdown(value: String?, now: Instant): String {
    val expiry = ApprovalDecisionPolicy.expiryInstant(value)
        ?: return "Expiry unavailable"
    val secondsLeft = Duration.between(now, expiry).seconds
    if (secondsLeft <= 0) return "Expired"
    if (secondsLeft < 60) return "Expires in less than a minute"
    val minutesLeft = (secondsLeft + 59) / 60
    if (minutesLeft < 60) return "Expires in about $minutesLeft ${if (minutesLeft == 1L) "minute" else "minutes"}"
    val hoursLeft = (minutesLeft + 59) / 60
    return "Expires in about $hoursLeft ${if (hoursLeft == 1L) "hour" else "hours"}"
}

@Composable
private fun DecisionContextLine(label: String, value: String) {
    val palette = LocalTowerPalette.current
    val fontScale = LocalDensity.current.fontScale
    BoxWithConstraints(modifier = Modifier.fillMaxWidth()) {
        val stackLabelAndValue = shouldStackDecisionContext(maxWidth, fontScale)
        if (stackLabelAndValue) {
            Column(verticalArrangement = Arrangement.spacedBy(TowerSpacing.xs)) {
                Text(
                    label,
                    color = palette.inkMuted,
                    fontSize = 13.sp,
                    fontWeight = FontWeight.Medium,
                    lineHeight = 18.sp
                )
                Text(
                    value,
                    color = palette.ink,
                    fontSize = 13.sp,
                    lineHeight = 18.sp
                )
            }
        } else {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(TowerSpacing.sm),
                verticalAlignment = Alignment.Top
            ) {
                Text(
                    label,
                    color = palette.inkMuted,
                    fontSize = 13.sp,
                    fontWeight = FontWeight.Medium,
                    lineHeight = 18.sp,
                    modifier = Modifier.width(88.dp)
                )
                Text(
                    value,
                    color = palette.ink,
                    fontSize = 13.sp,
                    lineHeight = 18.sp,
                    modifier = Modifier.weight(1f)
                )
            }
        }
    }
}

internal fun shouldStackDecisionContext(maxWidth: androidx.compose.ui.unit.Dp, fontScale: Float): Boolean =
    maxWidth < 360.dp || fontScale >= 1.5f

@Composable
private fun DetailPanel(title: String, body: String, modifier: Modifier = Modifier) {
    val palette = LocalTowerPalette.current
    TowerPanel(modifier = modifier, elevated = false) {
        Text(
            title,
            color = palette.inkMuted,
            fontSize = 12.sp,
            fontWeight = FontWeight.Medium,
            letterSpacing = 0.8.sp
        )
        Spacer(modifier = Modifier.height(TowerSpacing.xs))
        Text(body, color = palette.ink, style = MaterialTheme.typography.bodyMedium)
    }
}

@Composable
private fun WarningPanel(title: String, body: String) {
    val palette = LocalTowerPalette.current
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .background(palette.danger.copy(alpha = 0.12f), RoundedCornerShape(TowerRadius.md))
            .border(1.dp, palette.danger.copy(alpha = 0.35f), RoundedCornerShape(TowerRadius.md))
            .padding(TowerSpacing.md)
    ) {
        Text(title, color = palette.danger, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
        Spacer(modifier = Modifier.height(TowerSpacing.xs))
        Text(body, color = palette.ink, fontSize = 14.sp, lineHeight = 20.sp)
    }
}

@Composable
private fun RequiredActionsPanel(actions: List<String>) {
    val palette = LocalTowerPalette.current
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .background(palette.danger.copy(alpha = 0.10f), RoundedCornerShape(TowerRadius.md))
            .border(1.dp, palette.danger.copy(alpha = 0.30f), RoundedCornerShape(TowerRadius.md))
            .padding(TowerSpacing.md)
    ) {
        Text("Required Before Approval", color = palette.danger, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
        Spacer(modifier = Modifier.height(TowerSpacing.xs))
        actions.forEach { action ->
            Text("• $action", color = palette.ink, fontSize = 14.sp, lineHeight = 20.sp)
        }
    }
}
