package com.aixion.controltower.feature.approvals

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.aixion.controltower.core.api.ApiClient
import com.aixion.controltower.core.model.ApprovalSummary
import com.aixion.controltower.core.model.ApprovalHistoryEvent
import com.aixion.controltower.core.model.ApprovalStatus
import com.aixion.controltower.data.repository.ApprovalRepository
import com.aixion.controltower.data.repository.ProjectRepository
import java.time.Clock
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import retrofit2.HttpException

internal fun decisionMatchesStatus(decision: String?, status: ApprovalStatus): Boolean {
    val expected = when (decision?.lowercase()) {
        "approve" -> ApprovalStatus.APPROVED
        "reject" -> ApprovalStatus.DENIED
        "revise" -> ApprovalStatus.REVISION_REQUESTED
        else -> null
    }
    return expected != null && status == expected
}

internal fun decisionOutcomeUnknown(
    current: ApprovalsUiState,
    approvalId: String,
    decision: String?,
    message: String
): ApprovalsUiState = current.copy(
    decisionInFlight = false,
    decisionNeedsReconciliation = true,
    decisionBeingReconciled = decision,
    lastActionMessage = message,
    lastActionApprovalId = approvalId
)

internal fun canStartApprovalDecision(state: ApprovalsUiState): Boolean =
    !state.decisionInFlight && !state.decisionNeedsReconciliation

internal fun retainDecisionInHistory(
    history: List<ApprovalSummary>,
    updated: ApprovalSummary
): List<ApprovalSummary> = if (history.any { it.id == updated.id }) {
    history.map { if (it.id == updated.id) updated else it }
} else {
    history + updated
}

data class ApprovalsUiState(
    val loading: Boolean = true,
    val refreshing: Boolean = false,
    val approvals: List<ApprovalSummary> = emptyList(),
    val approvalHistory: List<ApprovalHistoryEvent> = emptyList(),
    val historyLoading: Boolean = false,
    val historyLoaded: Boolean = false,
    val historyLimit: Int = 50,
    val historyHasMore: Boolean = false,
    val historyErrorMessage: String? = null,
    val selectedApproval: ApprovalSummary? = null,
    val openingApprovalId: String? = null,
    val detailTargetApprovalId: String? = null,
    val lastActionMessage: String? = null,
    val lastActionApprovalId: String? = null,
    val decisionInFlight: Boolean = false,
    val decisionNeedsReconciliation: Boolean = false,
    val decisionBeingReconciled: String? = null,
    val errorMessage: String? = null
) {
    val hasError: Boolean = errorMessage != null
}

internal fun canSelectApprovalFromInbox(state: ApprovalsUiState): Boolean =
    !state.loading && !state.refreshing && !state.hasError

internal fun reconcileApprovalsAfterRefresh(
    current: ApprovalsUiState,
    refreshedApprovals: List<ApprovalSummary>
): ApprovalsUiState {
    val targetId = current.openingApprovalId
        ?: current.detailTargetApprovalId
        ?: current.selectedApproval?.id
    val exactMatch = targetId?.let { id -> refreshedApprovals.firstOrNull { it.id == id } }
    val selected = when {
        targetId == null -> refreshedApprovals.firstOrNull()
        exactMatch != null -> exactMatch
        current.openingApprovalId != null -> null
        else -> current.selectedApproval?.takeIf { it.id == targetId }
    }
    val recoveredDeepLinkFailure = exactMatch != null &&
        (current.openingApprovalId != null || current.lastActionMessage?.startsWith("Failed to open approval") == true)

    return current.copy(
        loading = false,
        approvals = refreshedApprovals,
        selectedApproval = selected,
        openingApprovalId = current.openingApprovalId?.takeIf { selected == null },
        lastActionMessage = if (recoveredDeepLinkFailure) {
            "Opened approval from notification or linked work."
        } else {
            current.lastActionMessage
        },
        lastActionApprovalId = if (recoveredDeepLinkFailure) targetId else current.lastActionApprovalId,
        errorMessage = null
    )
}

class ApprovalsViewModel internal constructor(
    application: Application,
    private val repository: ApprovalRepository,
    private val clock: Clock = Clock.systemUTC(),
    private val projectRepository: ProjectRepository? = null
) : AndroidViewModel(application) {
    constructor(application: Application) : this(
        application,
        ApprovalRepository(ApiClient.create(application.applicationContext)),
        Clock.systemUTC(),
        ProjectRepository(ApiClient.create(application.applicationContext))
    )

    private var cachedProjectNamesById: Map<String, String> = emptyMap()

    private suspend fun loadProjectNamesById(): Map<String, String> {
        val repo = projectRepository ?: return cachedProjectNamesById
        return try {
            val resolved = repo.listProjects().associate { it.id to it.name }
            cachedProjectNamesById = resolved
            resolved
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (_: Exception) {
            cachedProjectNamesById
        }
    }

    private val decisionSubmissionLock = Any()

    private val _state = MutableStateFlow(ApprovalsUiState())
    val state: StateFlow<ApprovalsUiState> = _state.asStateFlow()
    private var openApprovalRequestSequence = 0L
    private var refreshInFlight = false
    private var historyRequestInFlight = false

    init {
        refresh()
    }

    fun refresh() {
        viewModelScope.launch { refresh(showLoading = true) }
    }

    fun loadApprovalHistory(forceRefresh: Boolean = false) {
        if (historyRequestInFlight || (_state.value.historyLoaded && !forceRefresh)) return
        viewModelScope.launch {
            if (historyRequestInFlight || (_state.value.historyLoaded && !forceRefresh)) return@launch
            historyRequestInFlight = true
            _state.value = _state.value.copy(historyLoading = true, historyErrorMessage = null)
            try {
                val page = repository.listApprovalHistory()
                _state.value = _state.value.copy(
                    approvalHistory = page.events,
                    historyLoading = false,
                    historyLoaded = true,
                    historyLimit = page.limit,
                    historyHasMore = page.hasMore,
                    historyErrorMessage = null
                )
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                _state.value = _state.value.copy(
                    historyLoading = false,
                    historyLoaded = false,
                    historyErrorMessage = "Decision history could not be loaded. Retry when the backend is reachable."
                )
            } finally {
                historyRequestInFlight = false
                _state.value = _state.value.copy(historyLoading = false)
            }
        }
    }

    suspend fun refreshInForeground(): Boolean? = refresh(showLoading = false)

    private suspend fun refresh(showLoading: Boolean): Boolean? {
        if (refreshInFlight) return null
        refreshInFlight = true
        _state.value = _state.value.copy(
            loading = showLoading,
            refreshing = true,
            errorMessage = null
        )
        try {
            val projectNames = loadProjectNamesById()
            val approvals = repository.listApprovals(projectNames)
            _state.value = reconcileApprovalsAfterRefresh(_state.value, approvals)
            return true
        } catch (cancelled: kotlinx.coroutines.CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            _state.value = _state.value.copy(
                loading = false,
                errorMessage = "Backend approval sync failed. No mock approvals shown. ${error.message ?: "Retry when the backend is reachable."}"
            )
            return false
        } finally {
            refreshInFlight = false
            _state.value = _state.value.copy(
                loading = if (showLoading && _state.value.loading) false else _state.value.loading,
                refreshing = false
            )
        }
    }

    fun selectApproval(approval: ApprovalSummary) {
        if (!canSelectApprovalFromInbox(_state.value) ||
            _state.value.decisionInFlight ||
            _state.value.decisionNeedsReconciliation
        ) return
        openApprovalRequestSequence += 1
        _state.value = _state.value.copy(
            selectedApproval = approval,
            openingApprovalId = null,
            detailTargetApprovalId = null,
            lastActionMessage = null,
            lastActionApprovalId = null
        )
    }

    fun openApprovalById(approvalId: String) {
        if (_state.value.decisionInFlight || _state.value.decisionNeedsReconciliation) return
        openApprovalRequestSequence += 1
        val requestSequence = openApprovalRequestSequence
        if (approvalId.isBlank() || approvalId.length > 128 || approvalId.any(Char::isWhitespace)) {
            _state.value = _state.value.copy(
                selectedApproval = null,
                openingApprovalId = null,
                detailTargetApprovalId = null,
                loading = false,
                lastActionMessage = "Failed to open approval: invalid approval identifier.",
                lastActionApprovalId = approvalId
            )
            return
        }

        _state.value = _state.value.copy(
            selectedApproval = null,
            openingApprovalId = approvalId,
            detailTargetApprovalId = approvalId,
            loading = true,
            errorMessage = null,
            lastActionMessage = null,
            lastActionApprovalId = approvalId
        )
        viewModelScope.launch {
            val cachedApproval = _state.value.approvals.firstOrNull { it.id == approvalId }
            if (cachedApproval != null) {
                if (requestSequence != openApprovalRequestSequence) return@launch
                _state.value = _state.value.copy(
                    loading = false,
                    selectedApproval = cachedApproval,
                    openingApprovalId = null,
                    detailTargetApprovalId = approvalId,
                    lastActionMessage = "Opened approval from notification or linked work.",
                    lastActionApprovalId = approvalId
                )
                return@launch
            }

            val selected = try {
                val raw = repository.getApproval(approvalId)
                val resolvedName = if (raw.projectName.isBlank() || raw.projectName == "Project") {
                    loadProjectNamesById()[raw.projectId] ?: raw.projectName
                } else {
                    raw.projectName
                }
                if (resolvedName != raw.projectName) raw.copy(projectName = resolvedName) else raw
            } catch (cancelled: kotlinx.coroutines.CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                if (requestSequence != openApprovalRequestSequence) return@launch
                val current = _state.value
                if (current.selectedApproval?.id == approvalId && current.openingApprovalId == null) {
                    return@launch
                }
                _state.value = _state.value.copy(
                    loading = false,
                    selectedApproval = null,
                    openingApprovalId = null,
                    detailTargetApprovalId = approvalId,
                    lastActionMessage = "Failed to open approval $approvalId: ${error.message ?: "backend request failed"}",
                    lastActionApprovalId = approvalId
                )
                return@launch
            }
            if (requestSequence != openApprovalRequestSequence) return@launch
            _state.value = _state.value.copy(
                loading = false,
                selectedApproval = selected,
                openingApprovalId = null,
                detailTargetApprovalId = approvalId,
                lastActionMessage = "Opened approval from notification or linked work.",
                lastActionApprovalId = approvalId
            )
        }
    }

    fun decide(decision: String, reason: String, onCompleted: () -> Unit = {}) {
        val approval = synchronized(decisionSubmissionLock) {
            val current = _state.value
            if (!canStartApprovalDecision(current)) return
            val selected = current.selectedApproval ?: return
            if (selected.status != ApprovalStatus.REQUESTED &&
                selected.status != ApprovalStatus.PENDING_REVIEW
            ) return
            _state.value = current.copy(
                decisionInFlight = true,
                decisionBeingReconciled = null,
                lastActionMessage = "Sending $decision decision...",
                lastActionApprovalId = selected.id
            )
            selected
        }
        viewModelScope.launch {
            val latest = try {
                repository.getApproval(approval.id, approval.projectName)
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                _state.value = _state.value.copy(
                    decisionInFlight = false,
                    lastActionMessage = "Approval could not be refreshed before the decision. No decision was sent. Refresh and review the request before trying again. ${error.message ?: ""}".trim(),
                    lastActionApprovalId = approval.id
                )
                return@launch
            }
            if (latest != approval) {
                _state.value = _state.value.copy(
                    decisionInFlight = false,
                    decisionNeedsReconciliation = false,
                    decisionBeingReconciled = null,
                    selectedApproval = latest,
                    approvals = retainDecisionInHistory(_state.value.approvals, latest),
                    lastActionMessage = "This approval changed after it was opened. No decision was sent. Review the current request before deciding.",
                    lastActionApprovalId = latest.id
                )
                return@launch
            }
            if (latest.status != ApprovalStatus.REQUESTED &&
                latest.status != ApprovalStatus.PENDING_REVIEW
            ) {
                _state.value = _state.value.copy(
                    decisionInFlight = false,
                    decisionNeedsReconciliation = false,
                    decisionBeingReconciled = null,
                    selectedApproval = latest,
                    approvals = retainDecisionInHistory(_state.value.approvals, latest),
                    lastActionMessage = "This approval is now ${latest.status.name}. No decision was sent.",
                    lastActionApprovalId = latest.id
                )
                return@launch
            }
            val expiryBlockReason = ApprovalDecisionPolicy.blockReason(latest, clock.instant())
            if (expiryBlockReason != null) {
                _state.value = _state.value.copy(
                    decisionInFlight = false,
                    decisionNeedsReconciliation = false,
                    decisionBeingReconciled = null,
                    selectedApproval = latest,
                    approvals = retainDecisionInHistory(_state.value.approvals, latest),
                    lastActionMessage = "$expiryBlockReason No decision was sent.",
                    lastActionApprovalId = latest.id
                )
                return@launch
            }
            val updated = try {
                repository.decide(
                    approval.id,
                    decision,
                    reason,
                    approval.projectName,
                    reviewFingerprint = latest.reviewFingerprint
                ).also { result ->
                    if (!decisionMatchesStatus(decision, result.status)) {
                        throw IllegalStateException(
                            "Server returned ${result.status.name} for the requested $decision decision."
                        )
                    }
                }
            } catch (cancelled: CancellationException) {
                _state.value = decisionOutcomeUnknown(
                    _state.value,
                    approval.id,
                    decision,
                    "Decision request was interrupted. The server result is unknown. Check this approval’s status before retrying."
                )
                throw cancelled
            } catch (error: Exception) {
                reconcileDecisionAfterFailure(approval, decision, error, onCompleted)
                return@launch
            }
            completeDecision(approval, updated, decision, onCompleted)
        }
    }

    private suspend fun reconcileDecisionAfterFailure(
        original: ApprovalSummary,
        decision: String,
        error: Exception,
        onCompleted: () -> Unit
    ) {
        val latest = try {
            val raw = repository.getApproval(original.id, original.projectName)
            if (raw.projectName.isBlank() || raw.projectName == "Project") {
                cachedProjectNamesById[raw.projectId]?.let { raw.copy(projectName = it) } ?: raw
            } else {
                raw
            }
        } catch (cancelled: CancellationException) {
            _state.value = decisionOutcomeUnknown(
                _state.value,
                original.id,
                decision,
                "Decision status check was interrupted. The server result remains unknown; check again before retrying."
            )
            throw cancelled
        } catch (_: Exception) {
            _state.value = decisionOutcomeUnknown(
                _state.value,
                original.id,
                decision,
                "Decision result is unknown. The server could not confirm whether it committed. Check this approval’s status before retrying. ${error.message ?: ""}".trim()
            )
            return
        }

        if (error is HttpException && error.code() == 409) {
            val serverDetail = runCatching {
                val rawBody = error.response()?.errorBody()?.string().orEmpty()
                if (rawBody.isNotBlank()) {
                    com.google.gson.JsonParser.parseString(rawBody)
                        .asJsonObject
                        .get("detail")
                        ?.takeIf { it.isJsonPrimitive }
                        ?.asString
                        ?.trim()
                } else {
                    null
                }
            }.getOrNull()
            val message = when {
                !serverDetail.isNullOrBlank() -> "$serverDetail (HTTP 409). No retry was sent."
                latest.status == ApprovalStatus.REQUESTED || latest.status == ApprovalStatus.PENDING_REVIEW ->
                    "Approval changed or its review fingerprint was rejected (HTTP 409). Reload and review the current request before deciding. No retry was sent."
                else ->
                    "This approval is now ${latest.status.name} (HTTP 409). No decision retry was sent."
            }
            _state.value = _state.value.copy(
                decisionInFlight = false,
                decisionNeedsReconciliation = false,
                decisionBeingReconciled = null,
                selectedApproval = latest,
                approvals = _state.value.approvals.map { if (it.id == latest.id) latest else it },
                lastActionMessage = message,
                lastActionApprovalId = latest.id
            )
            return
        }

        if (latest.status == com.aixion.controltower.core.model.ApprovalStatus.REQUESTED ||
            latest.status == com.aixion.controltower.core.model.ApprovalStatus.PENDING_REVIEW
        ) {
            _state.value = _state.value.copy(
                decisionInFlight = false,
                decisionNeedsReconciliation = false,
                decisionBeingReconciled = null,
                selectedApproval = latest,
                approvals = _state.value.approvals.map { if (it.id == latest.id) latest else it },
                lastActionMessage = "Decision was not confirmed. The server still shows this approval as pending. Review its current details before retrying. ${error.message ?: ""}".trim(),
                lastActionApprovalId = latest.id
            )
            return
        }

        if (decisionMatchesStatus(decision, latest.status)) {
            completeDecision(original, latest, decision, onCompleted, reconciled = true)
            return
        }

        _state.value = _state.value.copy(
            decisionInFlight = false,
            decisionNeedsReconciliation = false,
            decisionBeingReconciled = null,
            selectedApproval = latest,
            approvals = _state.value.approvals.map { if (it.id == latest.id) latest else it },
            lastActionMessage = "This approval is now ${latest.status.name}; the requested $decision decision was not confirmed. No retry was sent.",
            lastActionApprovalId = latest.id
        )
    }

    fun reconcileDecisionStatus() {
        val approvalId = _state.value.selectedApproval?.id ?: return
        if (!_state.value.decisionNeedsReconciliation || _state.value.decisionInFlight) return
        viewModelScope.launch {
            _state.value = _state.value.copy(decisionInFlight = true)
            try {
                val latest = repository.getApproval(approvalId)
                if (latest.id != approvalId) {
                    _state.value = _state.value.copy(
                        decisionInFlight = false,
                        decisionNeedsReconciliation = true,
                        lastActionMessage = "Decision result is still unknown. The server returned a different approval; check this request's status before retrying.",
                        lastActionApprovalId = approvalId
                    )
                    return@launch
                }
                val decision = _state.value.decisionBeingReconciled
                if (decision != null && decisionMatchesStatus(decision, latest.status)) {
                    completeDecision(_state.value.selectedApproval ?: latest, latest, decision, {})
                } else {
                    _state.value = _state.value.copy(
                        decisionInFlight = false,
                        decisionNeedsReconciliation = false,
                        decisionBeingReconciled = null,
                        selectedApproval = latest,
                        approvals = _state.value.approvals.map { if (it.id == latest.id) latest else it },
                        lastActionMessage = if (latest.status == com.aixion.controltower.core.model.ApprovalStatus.REQUESTED || latest.status == com.aixion.controltower.core.model.ApprovalStatus.PENDING_REVIEW) {
                            "Server confirms this approval is still pending. Review its current details before retrying."
                        } else {
                            "Server reports status ${latest.status.name}. No decision retry was sent."
                        },
                        lastActionApprovalId = latest.id
                    )
                }
            } catch (cancelled: CancellationException) {
                _state.value = decisionOutcomeUnknown(
                    _state.value,
                    approvalId,
                    _state.value.decisionBeingReconciled,
                    "Decision status check was interrupted. The result remains unknown; check again before retrying."
                )
                throw cancelled
            } catch (error: Exception) {
                _state.value = _state.value.copy(
                    decisionInFlight = false,
                    decisionNeedsReconciliation = true,
                    lastActionMessage = "Decision result is still unknown. Status check failed: ${error.message ?: "backend request failed"}",
                    lastActionApprovalId = approvalId
                )
            }
        }
    }

    private suspend fun completeDecision(
        original: ApprovalSummary,
        updated: ApprovalSummary,
        decision: String,
        onCompleted: () -> Unit,
        reconciled: Boolean = false
    ) {
        val resolveMessage = if (original.isMCPToolApproval && updated.status == com.aixion.controltower.core.model.ApprovalStatus.APPROVED) {
            try {
                val result = repository.resolveMCPApproval(original.id)
                if (result.forwarded) " MCP request forwarded." else " MCP resolve: ${result.reason}"
            } catch (cancelled: CancellationException) {
                " MCP forwarding was interrupted and remains unconfirmed."
            } catch (error: Exception) {
                " MCP forwarding remains unconfirmed: ${error.message ?: "backend request failed"}."
            }
        } else {
            ""
        }
        val history = retainDecisionInHistory(_state.value.approvals, updated)
        val otherApprovals = history.filterNot { it.id == updated.id }
        val nextSelection = otherApprovals.firstOrNull {
            it.status == com.aixion.controltower.core.model.ApprovalStatus.REQUESTED ||
                it.status == com.aixion.controltower.core.model.ApprovalStatus.PENDING_REVIEW
        } ?: otherApprovals.firstOrNull() ?: updated
        _state.value = _state.value.copy(
            decisionInFlight = false,
            decisionNeedsReconciliation = false,
            decisionBeingReconciled = null,
            approvals = history,
            selectedApproval = nextSelection,
            openingApprovalId = null,
            detailTargetApprovalId = null,
            lastActionMessage = if (reconciled) {
                "Server confirms the $decision decision was recorded. The response was lost, so status was reconciled.$resolveMessage"
            } else {
                "Decision sent: $decision. Request moved out of the active queue.$resolveMessage"
            },
            lastActionApprovalId = updated.id
        )
        onCompleted()
    }
}
