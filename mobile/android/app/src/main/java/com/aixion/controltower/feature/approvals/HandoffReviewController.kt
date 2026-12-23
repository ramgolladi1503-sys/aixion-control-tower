package com.aixion.controltower.feature.approvals

import com.aixion.controltower.core.api.dto.HandoffDecisionRequestDto
import com.aixion.controltower.core.api.dto.HandoffEventDto
import com.aixion.controltower.core.api.dto.HandoffEventsResponseDto
import com.aixion.controltower.core.api.dto.HandoffListResponseDto
import com.aixion.controltower.core.api.dto.HandoffRecordDto
import retrofit2.HttpException
import java.io.IOException

internal data class HandoffConfirmState(
    val handoff: HandoffRecordDto,
    val decision: String, // ACCEPTED | REJECTED
    val note: String = ""
)

internal data class HandoffReviewUiState(
    val featureDisabled: Boolean = false,
    val loading: Boolean = false,
    val submitting: Boolean = false,
    val requiresRefetch: Boolean = false,
    val handoffs: List<HandoffRecordDto> = emptyList(),
    val eventsById: Map<String, List<HandoffEventDto>> = emptyMap(),
    val pendingConfirm: HandoffConfirmState? = null,
    val statusMessage: String? = null,
    val errorMessage: String? = null
)

internal fun safeHandoffErrorMessage(error: Throwable): String {
    return when (error) {
        is HttpException -> when (error.code()) {
            401 -> "Your session expired. Sign in again before deciding."
            403 -> "You are not authorized to decide this handoff."
            404 -> "Handoff not found or handoff routes are disabled."
            409 -> "This handoff changed, expired, or was already decided. Refresh before trying again."
            else -> "Unable to complete handoff request. Refresh and try again."
        }
        is IOException -> "No network connection. Check your connection and try again."
        else -> "Unable to complete handoff request. Try again."
    }
}

internal class HandoffReviewController(
    private val listCall: suspend (String?) -> HandoffListResponseDto,
    private val getCall: suspend (String) -> HandoffRecordDto,
    private val eventsCall: suspend (String) -> HandoffEventsResponseDto,
    private val decideCall: suspend (String, HandoffDecisionRequestDto) -> HandoffRecordDto
) {
    suspend fun refresh(current: HandoffReviewUiState): HandoffReviewUiState {
        return try {
            val res = listCall("HUMAN_REVIEW_PENDING")
            val eventsMap = mutableMapOf<String, List<HandoffEventDto>>()
            for (h in res.handoffs) {
                try {
                    eventsMap[h.handoff_id] = eventsCall(h.handoff_id).events
                } catch (_: Throwable) {
                    eventsMap[h.handoff_id] = emptyList()
                }
            }
            current.copy(
                featureDisabled = false,
                loading = false,
                requiresRefetch = false,
                handoffs = res.handoffs,
                eventsById = eventsMap,
                errorMessage = null
            )
        } catch (error: Throwable) {
            if (error is HttpException && error.code() == 404) {
                // Feature flag disabled on backend — hide cleanly without alarming the user
                return HandoffReviewUiState(featureDisabled = true, loading = false)
            }
            current.copy(
                loading = false,
                errorMessage = safeHandoffErrorMessage(error)
            )
        }
    }

    /**
     * Authoritatively refetches the handoff and its events before presenting confirmation.
     * Prevents stale hashes or already-decided records from entering the confirm dialog.
     */
    suspend fun requestDecision(
        current: HandoffReviewUiState,
        handoffId: String,
        decision: String
    ): HandoffReviewUiState {
        if (current.submitting) return current
        val normalized = decision.uppercase()
        if (normalized != "ACCEPTED" && normalized != "REJECTED") return current
        return try {
            val fresh = getCall(handoffId)
            val events = try {
                eventsCall(handoffId).events
            } catch (_: Throwable) {
                current.eventsById[handoffId].orEmpty()
            }
            if (fresh.state != "HUMAN_REVIEW_PENDING") {
                return current.copy(
                    requiresRefetch = true,
                    pendingConfirm = null,
                    errorMessage = "Handoff is now ${fresh.state}. Refresh the list."
                )
            }
            if (fresh.result_hash.isNullOrBlank() || fresh.source_commit_sha.isBlank()) {
                return current.copy(
                    requiresRefetch = true,
                    pendingConfirm = null,
                    errorMessage = "Missing bound result hash or source commit SHA. Refresh required."
                )
            }
            current.copy(
                pendingConfirm = HandoffConfirmState(handoff = fresh, decision = normalized),
                eventsById = current.eventsById + (handoffId to events),
                errorMessage = null,
                statusMessage = null
            )
        } catch (error: Throwable) {
            val conflict = error is HttpException && error.code() == 409
            current.copy(
                pendingConfirm = null,
                requiresRefetch = conflict,
                errorMessage = safeHandoffErrorMessage(error)
            )
        }
    }

    fun updateConfirmNote(current: HandoffReviewUiState, note: String): HandoffReviewUiState {
        val pending = current.pendingConfirm ?: return current
        return current.copy(pendingConfirm = pending.copy(note = note.take(1000)))
    }

    fun cancelConfirm(current: HandoffReviewUiState): HandoffReviewUiState {
        return current.copy(pendingConfirm = null)
    }

    /**
     * Submits the bound decision using ONLY the authoritatively fetched result_hash and
     * source_commit_sha. Never sends a client-supplied human actor and never succeeds optimistically.
     */
    suspend fun confirmDecision(current: HandoffReviewUiState): HandoffReviewUiState {
        if (current.submitting) return current
        val confirm = current.pendingConfirm ?: return current
        val target = confirm.handoff
        val resultHash = target.result_hash
        if (resultHash.isNullOrBlank() || target.source_commit_sha.isBlank()) {
            return current.copy(
                pendingConfirm = null,
                requiresRefetch = true,
                errorMessage = "Cannot submit without bound result hash and source commit SHA."
            )
        }
        return try {
            val updated = decideCall(
                target.handoff_id,
                HandoffDecisionRequestDto(
                    decision = confirm.decision,
                    expected_result_hash = resultHash,
                    expected_source_commit_sha = target.source_commit_sha,
                    note = confirm.note.trim()
                )
            )
            val remaining = current.handoffs.filterNot { it.handoff_id == updated.handoff_id }
            current.copy(
                submitting = false,
                pendingConfirm = null,
                handoffs = remaining,
                errorMessage = null,
                statusMessage = "${updated.handoff_id} -> ${updated.state} (merged=${updated.merged}, released=${updated.released})."
            )
        } catch (error: Throwable) {
            val isConflict = error is HttpException && error.code() == 409
            current.copy(
                submitting = false,
                pendingConfirm = null,
                requiresRefetch = isConflict,
                errorMessage = safeHandoffErrorMessage(error)
            )
        }
    }
}
