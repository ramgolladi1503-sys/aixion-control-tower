package com.aixion.controltower.feature.projects

import com.aixion.controltower.core.api.dto.DiscoveryConfirmedProjectDto
import com.aixion.controltower.core.api.dto.DiscoveryConfirmedProjectListResponseDto
import com.aixion.controltower.core.api.dto.DiscoveryProjectDetailDto
import com.aixion.controltower.core.api.dto.DiscoveryProposalDecisionResponseDto
import com.aixion.controltower.core.api.dto.DiscoveryProposalDto
import com.aixion.controltower.core.api.dto.DiscoveryProposalListResponseDto
import retrofit2.HttpException
import java.io.IOException

internal data class DiscoveryConfirmDialogState(
    val proposal: DiscoveryProposalDto,
    val action: String // CONFIRM | REJECT
)

internal data class DiscoveredProjectsUiState(
    val featureDisabled: Boolean = false,
    val loading: Boolean = false,
    val submitting: Boolean = false,
    val proposals: List<DiscoveryProposalDto> = emptyList(),
    val confirmedProjects: List<DiscoveryConfirmedProjectDto> = emptyList(),
    val expandedProjectDetail: DiscoveryProjectDetailDto? = null,
    val pendingConfirm: DiscoveryConfirmDialogState? = null,
    val statusMessage: String? = null,
    val errorMessage: String? = null
)

internal fun safeDiscoveryErrorMessage(error: Throwable): String {
    return when (error) {
        is HttpException -> when (error.code()) {
            401 -> "Your session expired. Sign in again to manage discovery proposals."
            403 -> "You are not authorized to access this workspace's discovery registry."
            404 -> "Discovery proposal not found or discovery routes are disabled."
            409 -> "This proposal has an unresolved conflict and cannot be confirmed yet."
            else -> "Unable to update discovery state. Refresh and try again."
        }
        is IOException -> "No network connection. Check your connection and try again."
        else -> "Unable to complete discovery request. Try again."
    }
}

internal class DiscoveredProjectsController(
    private val listProposalsCall: suspend (String?) -> DiscoveryProposalListResponseDto,
    private val listConfirmedCall: suspend () -> DiscoveryConfirmedProjectListResponseDto,
    private val confirmCall: suspend (String) -> DiscoveryProposalDecisionResponseDto,
    private val rejectCall: suspend (String) -> DiscoveryProposalDecisionResponseDto,
    private val detailCall: suspend (String) -> DiscoveryProjectDetailDto
) {
    suspend fun refresh(current: DiscoveredProjectsUiState): DiscoveredProjectsUiState {
        return try {
            val props = listProposalsCall(null)
            val confirmed = listConfirmedCall()
            current.copy(
                featureDisabled = false,
                loading = false,
                proposals = props.proposals,
                confirmedProjects = confirmed.projects,
                errorMessage = null
            )
        } catch (error: Throwable) {
            if (error is HttpException && error.code() == 404) {
                return DiscoveredProjectsUiState(featureDisabled = true, loading = false)
            }
            current.copy(
                loading = false,
                errorMessage = safeDiscoveryErrorMessage(error)
            )
        }
    }

    fun requestDecision(
        current: DiscoveredProjectsUiState,
        proposal: DiscoveryProposalDto,
        action: String
    ): DiscoveredProjectsUiState {
        if (current.submitting) return current
        val norm = action.uppercase()
        if (norm != "CONFIRM" && norm != "REJECT") return current
        if (norm == "CONFIRM" && proposal.status == "CONFLICT_UNLINKED") {
            return current.copy(
                errorMessage = "Resolve the repository conflict before confirming this proposal."
            )
        }
        return current.copy(
            pendingConfirm = DiscoveryConfirmDialogState(proposal = proposal, action = norm),
            errorMessage = null,
            statusMessage = null
        )
    }

    fun cancelDecision(current: DiscoveredProjectsUiState): DiscoveredProjectsUiState {
        return current.copy(pendingConfirm = null)
    }

    /**
     * Submits server-authoritative confirm/reject. Caller MUST pass the pre-submitting
     * snapshot so the double-tap guard protects concurrent clicks without blocking the first.
     */
    suspend fun submitDecision(snapshot: DiscoveredProjectsUiState): DiscoveredProjectsUiState {
        if (snapshot.submitting) return snapshot
        val confirm = snapshot.pendingConfirm ?: return snapshot
        val target = confirm.proposal
        return try {
            val res = if (confirm.action == "CONFIRM") {
                confirmCall(target.proposal_id)
            } else {
                rejectCall(target.proposal_id)
            }
            val refreshed = refresh(snapshot.copy(submitting = false, pendingConfirm = null))
            refreshed.copy(
                submitting = false,
                pendingConfirm = null,
                statusMessage = "${target.display_name} -> ${res.status} (project identity only; no agent control granted)."
            )
        } catch (error: Throwable) {
            snapshot.copy(
                submitting = false,
                pendingConfirm = null,
                errorMessage = safeDiscoveryErrorMessage(error)
            )
        }
    }

    suspend fun toggleDetail(
        current: DiscoveredProjectsUiState,
        projectId: String
    ): DiscoveredProjectsUiState {
        if (current.expandedProjectDetail?.project_id == projectId) {
            return current.copy(expandedProjectDetail = null)
        }
        return try {
            val detail = detailCall(projectId)
            current.copy(expandedProjectDetail = detail, errorMessage = null)
        } catch (error: Throwable) {
            current.copy(errorMessage = safeDiscoveryErrorMessage(error))
        }
    }
}
