package com.aixion.controltower.feature.connectors

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.Alignment
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import com.aixion.controltower.core.api.ApiClient
import com.google.mlkit.vision.barcode.common.Barcode
import com.google.mlkit.vision.codescanner.GmsBarcodeScannerOptions
import com.google.mlkit.vision.codescanner.GmsBarcodeScanning
import kotlinx.coroutines.launch
import com.aixion.controltower.core.ui.components.ForgedLogoMark
import com.aixion.controltower.core.ui.components.StatusBadge
import com.aixion.controltower.core.ui.components.TowerHeroPanel
import com.aixion.controltower.core.ui.components.TowerPanel
import com.aixion.controltower.core.ui.theme.LocalTowerPalette
import com.aixion.controltower.core.ui.theme.TowerSpacing
import com.aixion.controltower.core.ui.theme.towerScreenHorizontalPadding

@Composable
fun ConnectorsScreen(
    onOpenAgentAccess: (String) -> Unit = {}
) {
    ConnectorsContent(onOpenAgentAccess = onOpenAgentAccess)
}

@Composable
fun ConnectorsContent(
    onOpenAgentAccess: (String) -> Unit = {}
) {
    val palette = LocalTowerPalette.current
    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .background(androidx.compose.ui.graphics.Color.Transparent)
            .padding(horizontal = towerScreenHorizontalPadding(), vertical = TowerSpacing.lg),
        verticalArrangement = Arrangement.spacedBy(TowerSpacing.lg)
    ) {
        item { ConnectorsHero() }
        item { PairingPanel() }
        item { SetupJourneyPanel() }
        item { NativeAgentAccessPanel(onOpenAgentAccess = onOpenAgentAccess) }
    }
}

@Composable
private fun PairingPanel() {
    val palette = LocalTowerPalette.current
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val api = remember(context) { ApiClient.create(context.applicationContext) }
    val controller = remember(api) {
        PairingFlowController(
            redeemCall = { api.redeemPairingCode(it) },
            revokeCall = { agentId -> api.revokeExternalAgentToken(agentId) }
        )
    }
    var pairingState by remember { mutableStateOf(PairingUiState()) }

    TowerPanel(modifier = Modifier.fillMaxWidth().testTag("pairing_panel")) {
        Text(
            text = "Pair a desktop",
            style = MaterialTheme.typography.titleMedium,
            color = palette.ink,
            modifier = Modifier.semantics { heading() }
        )
        Spacer(modifier = Modifier.height(TowerSpacing.xs))
        Text(
            text = "Scan the QR code from Poket Bridge, or enter the short-lived pairing code / QR JSON below.",
            style = MaterialTheme.typography.bodySmall,
            color = palette.inkMuted
        )
        Spacer(modifier = Modifier.height(TowerSpacing.sm))

        val paired = pairingState.pairedAgent
        if (paired != null) {
            StatusBadge(label = "Paired · ${paired.provider}", color = palette.positive, uppercase = false)
            Spacer(modifier = Modifier.height(TowerSpacing.xs))
            Text(
                text = "${paired.display_name} (${paired.id})",
                style = MaterialTheme.typography.bodyMedium,
                color = palette.ink
            )
            Text(
                text = "Enabled on server: ${paired.enabled} (online presence is not implied)",
                style = MaterialTheme.typography.bodySmall,
                color = palette.inkMuted
            )
            Spacer(modifier = Modifier.height(TowerSpacing.sm))
            OutlinedButton(
                onClick = { pairingState = controller.requestRevokeConfirmation(pairingState) },
                enabled = pairingState.status != PairingStatus.PENDING,
                modifier = Modifier.fillMaxWidth().testTag("pairing_revoke_button")
            ) {
                Text("Revoke desktop access")
            }
        } else {
            OutlinedButton(
                onClick = {
                    val options = GmsBarcodeScannerOptions.Builder()
                        .setBarcodeFormats(Barcode.FORMAT_QR_CODE)
                        .enableAutoZoom()
                        .build()
                    val scanner = GmsBarcodeScanning.getClient(context, options)
                    scanner.startScan()
                        .addOnSuccessListener { barcode ->
                            val rawValue = barcode.rawValue.orEmpty()
                            pairingState = controller.applyScannedQrPayload(pairingState, rawValue)
                        }
                        .addOnCanceledListener {
                            pairingState = controller.onScanCancelled(pairingState)
                        }
                        .addOnFailureListener {
                            pairingState = controller.onScanFailed(
                                pairingState,
                                "QR scanner is unavailable or permission was denied. Enter the pairing code manually below."
                            )
                        }
                },
                enabled = pairingState.status != PairingStatus.PENDING,
                modifier = Modifier.fillMaxWidth().testTag("pairing_scan_qr_button")
            ) {
                Text("Scan QR code")
            }
            Spacer(modifier = Modifier.height(TowerSpacing.sm))
            OutlinedTextField(
                value = pairingState.codeInput,
                onValueChange = {
                    pairingState = pairingState.copy(
                        codeInput = it,
                        scannedPairingId = null
                    )
                },
                label = { Text("Pairing code or QR payload") },
                singleLine = true,
                enabled = pairingState.status != PairingStatus.PENDING,
                modifier = Modifier.fillMaxWidth().testTag("pairing_code_input")
            )
            pairingState.scannedPairingId?.let { scannedId ->
                Spacer(modifier = Modifier.height(TowerSpacing.xs))
                Text(
                    text = "Ready to pair request: $scannedId",
                    style = MaterialTheme.typography.bodySmall,
                    color = palette.brand
                )
            }
            Spacer(modifier = Modifier.height(TowerSpacing.sm))
            Button(
                onClick = {
                    val pending = pairingState.copy(status = PairingStatus.PENDING, message = null)
                    pairingState = pending
                    scope.launch {
                        pairingState = controller.redeem(pending)
                    }
                },
                enabled = pairingState.status != PairingStatus.PENDING && pairingState.codeInput.isNotBlank(),
                modifier = Modifier.fillMaxWidth().testTag("pairing_redeem_button")
            ) {
                Text(if (pairingState.status == PairingStatus.PENDING) "Pairing..." else "Pair desktop")
            }
        }

        pairingState.message?.let { msg ->
            Spacer(modifier = Modifier.height(TowerSpacing.xs))
            Text(
                text = msg,
                style = MaterialTheme.typography.bodySmall,
                color = when (pairingState.status) {
                    PairingStatus.PAIRED -> palette.positive
                    PairingStatus.FAILED -> palette.danger
                    else -> palette.inkMuted
                }
            )
        }
    }

    if (pairingState.revokeConfirmVisible && pairingState.pairedAgent != null) {
        val target = pairingState.pairedAgent!!
        AlertDialog(
            onDismissRequest = { pairingState = controller.cancelRevokeConfirmation(pairingState) },
            title = { Text("Revoke ${target.display_name}?") },
            text = {
                Text("This immediately invalidates the desktop agent token on the server and blocks further approval requests from it.")
            },
            confirmButton = {
                TextButton(
                    onClick = {
                        scope.launch {
                            pairingState = controller.confirmRevoke(pairingState)
                        }
                    }
                ) {
                    Text("Revoke", color = palette.danger)
                }
            },
            dismissButton = {
                TextButton(
                    onClick = { pairingState = controller.cancelRevokeConfirmation(pairingState) }
                ) {
                    Text("Cancel")
                }
            }
        )
    }
}

@Composable
private fun ConnectorsHero() {
    val palette = LocalTowerPalette.current
    TowerHeroPanel {
        BoxWithConstraints(modifier = Modifier.fillMaxWidth()) {
            val showBrandMark = maxWidth >= 380.dp && LocalDensity.current.fontScale < 1.3f
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(TowerSpacing.md),
                verticalAlignment = Alignment.Top
            ) {
                Column(modifier = if (showBrandMark) Modifier.weight(1f) else Modifier.fillMaxWidth()) {
                    StatusBadge(label = "ONE-TIME SETUP", color = palette.brand)
                    Spacer(modifier = Modifier.height(TowerSpacing.md))
                    Text(
                        "Approve desktop work from your phone",
                        modifier = Modifier.semantics { heading() },
                        color = palette.ink,
                        style = MaterialTheme.typography.headlineLarge
                    )
                    Spacer(modifier = Modifier.height(TowerSpacing.sm))
                    Text(
                        "Connect the coding agent on your computer. Keep that computer and the same agent session running while an approval is waiting.",
                        color = palette.inkMuted,
                        style = MaterialTheme.typography.bodyMedium
                    )
                }
                if (showBrandMark) {
                    ForgedLogoMark(
                        modifier = Modifier.testTag("connect-hero-logo"),
                        size = 44.dp,
                        color = palette.ink.copy(alpha = 0.78f)
                    )
                }
            }
        }
    }
}

@Composable
private fun SetupJourneyPanel() {
    val palette = LocalTowerPalette.current
    TowerPanel {
        Text(
            "How phone approvals work",
            modifier = Modifier.semantics { heading() },
            color = palette.ink,
            style = MaterialTheme.typography.titleLarge
        )
        Spacer(modifier = Modifier.height(TowerSpacing.md))
        SetupStep(number = "1", title = "Set up the agent", detail = "Install its Control Tower hook on the computer running your project.")
        Spacer(modifier = Modifier.height(TowerSpacing.sm))
        SetupStep(number = "2", title = "Keep the session running", detail = "The computer must stay online so the same agent task can resume.")
        Spacer(modifier = Modifier.height(TowerSpacing.sm))
        SetupStep(number = "3", title = "Decide from your phone", detail = "Review the exact request, then approve or deny it in the app.")
    }
}

@Composable
private fun SetupStep(number: String, title: String, detail: String) {
    val palette = LocalTowerPalette.current
    Row(
        horizontalArrangement = Arrangement.spacedBy(TowerSpacing.sm),
        verticalAlignment = Alignment.Top
    ) {
        StatusBadge(label = number, color = palette.brand)
        Column(modifier = Modifier.weight(1f)) {
            Text(title, color = palette.ink, style = MaterialTheme.typography.titleSmall)
            Text(detail, color = palette.inkMuted, style = MaterialTheme.typography.bodyMedium)
        }
    }
}

@Composable
private fun NativeAgentAccessPanel(onOpenAgentAccess: (String) -> Unit) {
    val palette = LocalTowerPalette.current
    val clipboard = androidx.compose.ui.platform.LocalClipboardManager.current
    var showAgyGuide by remember { mutableStateOf(true) }
    var showCodexGuide by remember { mutableStateOf(false) }

    TowerPanel(elevated = true) {
        StatusBadge(label = "Verified live · Cellular + FCM + QR pairing", color = palette.positive, uppercase = false)
        Spacer(modifier = Modifier.height(TowerSpacing.sm))
        Text(
            "Antigravity CLI (workspace PreToolUse hook)",
            modifier = Modifier.semantics { heading() },
            color = palette.ink,
            style = MaterialTheme.typography.titleLarge
        )
        Spacer(modifier = Modifier.height(TowerSpacing.xs))
        Text(
            "Intercepts tool calls via workspace-local .agents/hooks.json (PreToolUse) and pauses until you Approve or Deny here. No global config changes required.",
            color = palette.inkMuted,
            style = MaterialTheme.typography.bodyMedium
        )
        Spacer(modifier = Modifier.height(TowerSpacing.sm))
        OutlinedButton(
            onClick = { showAgyGuide = !showAgyGuide },
            modifier = Modifier.fillMaxWidth()
        ) {
            Text(if (showAgyGuide) "Hide setup steps" else "Show guided setup steps")
        }
        if (showAgyGuide) {
            Spacer(modifier = Modifier.height(TowerSpacing.sm))
            GuideStepRow("1", "Connect Pixel over USB", "adb reverse tcp:8000 tcp:8000") {
                clipboard.setText(androidx.compose.ui.text.AnnotatedString("adb reverse tcp:8000 tcp:8000"))
            }
            Spacer(modifier = Modifier.height(TowerSpacing.xs))
            GuideStepRow("2", "Enroll Antigravity agent & workspace hook", "python3 integrations/antigravity/setup_workspace.py --help") {
                clipboard.setText(androidx.compose.ui.text.AnnotatedString("python3 integrations/antigravity/setup_workspace.py --help"))
            }
            Spacer(modifier = Modifier.height(TowerSpacing.xs))
            GuideStepRow("3", "Verify hook preflight", "python3 integrations/antigravity/aixion_pre_tool_hook.py --check") {
                clipboard.setText(androidx.compose.ui.text.AnnotatedString("python3 integrations/antigravity/aixion_pre_tool_hook.py --check"))
            }
            Spacer(modifier = Modifier.height(TowerSpacing.xs))
            Text(
                "Note: Remote cellular push notifications require FCM (B04). Local USB tests require adb reverse active.",
                color = palette.inkMuted,
                style = MaterialTheme.typography.bodySmall
            )
        }
        Spacer(modifier = Modifier.height(TowerSpacing.sm))
        Button(onClick = { onOpenAgentAccess("ANTIGRAVITY") }, modifier = Modifier.fillMaxWidth()) {
            Text("Manage Antigravity access")
        }
    }

    TowerPanel {
        StatusBadge(label = "Verified live · Cellular + timeout fail-closed", color = palette.positive, uppercase = false)
        Spacer(modifier = Modifier.height(TowerSpacing.sm))
        Text(
            "Codex CLI (native PermissionRequest hook)",
            modifier = Modifier.semantics { heading() },
            color = palette.ink,
            style = MaterialTheme.typography.titleLarge
        )
        Spacer(modifier = Modifier.height(TowerSpacing.xs))
        Text(
            "Intercepts escalated PermissionRequest events from project-local .codex/hooks.json. Commands permitted directly inside -s workspace-write do not emit PermissionRequest.",
            color = palette.inkMuted,
            style = MaterialTheme.typography.bodyMedium
        )
        Spacer(modifier = Modifier.height(TowerSpacing.sm))
        OutlinedButton(
            onClick = { showCodexGuide = !showCodexGuide },
            modifier = Modifier.fillMaxWidth()
        ) {
            Text(if (showCodexGuide) "Hide setup steps" else "Show guided setup steps")
        }
        if (showCodexGuide) {
            Spacer(modifier = Modifier.height(TowerSpacing.sm))
            GuideStepRow("1", "Connect Pixel over USB", "adb reverse tcp:8000 tcp:8000") {
                clipboard.setText(androidx.compose.ui.text.AnnotatedString("adb reverse tcp:8000 tcp:8000"))
            }
            Spacer(modifier = Modifier.height(TowerSpacing.xs))
            GuideStepRow("2", "Launch Codex with hooks enabled", "codex -s workspace-write -a on-request --enable hooks") {
                clipboard.setText(androidx.compose.ui.text.AnnotatedString("codex -s workspace-write -a on-request --enable hooks"))
            }
            Spacer(modifier = Modifier.height(TowerSpacing.xs))
            Text(
                "Limitation: Poket governs only hook-emitted escalated requests; it is not a universal OS-level sandbox.",
                color = palette.caution,
                style = MaterialTheme.typography.bodySmall
            )
        }
        Spacer(modifier = Modifier.height(TowerSpacing.sm))
        OutlinedButton(onClick = { onOpenAgentAccess("CODEX") }, modifier = Modifier.fillMaxWidth()) {
            Text("Manage Codex access")
        }
    }
}

@Composable
private fun GuideStepRow(
    number: String,
    title: String,
    command: String,
    onCopy: () -> Unit
) {
    val palette = LocalTowerPalette.current
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .background(palette.canvas, androidx.compose.foundation.shape.RoundedCornerShape(8.dp))
            .padding(TowerSpacing.sm),
        verticalArrangement = Arrangement.spacedBy(TowerSpacing.xs)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text("$number. $title", color = palette.ink, style = MaterialTheme.typography.labelLarge, modifier = Modifier.weight(1f))
            OutlinedButton(onClick = onCopy) {
                Text("Copy", style = MaterialTheme.typography.labelSmall)
            }
        }
        Text(
            command,
            color = palette.brand,
            style = MaterialTheme.typography.bodySmall,
            fontFamily = androidx.compose.ui.text.font.FontFamily.Monospace
        )
    }
}
