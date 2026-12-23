package com.aixion.controltower.feature.approvals

import com.aixion.controltower.core.api.dto.HandoffDecisionRequestDto
import com.aixion.controltower.core.api.dto.HandoffEventDto
import com.aixion.controltower.core.api.dto.HandoffEventsResponseDto
import com.aixion.controltower.core.api.dto.HandoffListResponseDto
import com.aixion.controltower.core.api.dto.HandoffRecordDto
import kotlinx.coroutines.runBlocking
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import retrofit2.HttpException
import retrofit2.Response
import java.io.IOException

class HandoffReviewControllerTest {
    private val sample = HandoffRecordDto(
        handoff_id = "hoff_test_01",
        state = "HUMAN_REVIEW_PENDING",
        project_id = "proj_1",
        story_id = "story_09c",
        task_id = "task_09c",
        source_provider = "ANTIGRAVITY",
        source_provider_version = "1.6.3",
        source_session_id = "src_01",
        target_provider = "CODEX",
        target_provider_version = "0.167.0",
        target_session_id = "codex_01",
        context_packet_hash = "sha256:aaaa",
        source_commit_sha = "6e11c7db9e646ed9b4cc708ec1ced18c43ba72da",
        envelope_hash = "sha256:bbbb",
        scoped_objective = "Write harmless marker",
        allowed_artifacts = listOf("handoff_result.txt"),
        expires_at = "2026-12-23T12:00:00Z",
        review_independence = "INDEPENDENT",
        result_summary = "Wrote marker file.",
        result_hash = "sha256:cccc",
        merged = false,
        released = false
    )

    @Test
    fun featureFlagDisabled404HidesPanelGracefully() = runBlocking {
        val controller = HandoffReviewController(
            listCall = { throw httpError(404) },
            getCall = { sample },
            eventsCall = { HandoffEventsResponseDto("hoff_test_01", "HUMAN_REVIEW_PENDING") },
            decideCall = { _, _ -> sample }
        )
        val state = controller.refresh(HandoffReviewUiState(loading = true))
        assertTrue(state.featureDisabled)
        assertNull(state.errorMessage)
    }

    @Test
    fun acceptAndRejectSendBoundHashesAndPreserveNoMergeOrRelease() = runBlocking {
        var captured: HandoffDecisionRequestDto? = null
        val controller = HandoffReviewController(
            listCall = { HandoffListResponseDto(listOf(sample), total = 1) },
            getCall = { sample },
            eventsCall = {
                HandoffEventsResponseDto(
                    "hoff_test_01",
                    "HUMAN_REVIEW_PENDING",
                    listOf(HandoffEventDto("hev_1", "hoff_test_01", "handoff.prepared", "ANTIGRAVITY", "2026-12-23T10:00:00Z"))
                )
            },
            decideCall = { _, req ->
                captured = req
                sample.copy(state = req.decision, decided_by = "owner_1", merged = false, released = false)
            }
        )

        val loaded = controller.refresh(HandoffReviewUiState(loading = true))
        assertEquals(1, loaded.handoffs.size)

        val confirm = controller.requestDecision(loaded, "hoff_test_01", "ACCEPTED")
        assertEquals("ACCEPTED", confirm.pendingConfirm?.decision)
        val noted = controller.updateConfirmNote(confirm, "Reviewed marker output")

        val done = controller.confirmDecision(noted)
        assertEquals("ACCEPTED", captured?.decision)
        assertEquals("sha256:cccc", captured?.expected_result_hash)
        assertEquals("6e11c7db9e646ed9b4cc708ec1ced18c43ba72da", captured?.expected_source_commit_sha)
        assertEquals("Reviewed marker output", captured?.note)
        assertTrue(done.handoffs.isEmpty())
        assertTrue(done.statusMessage!!.contains("merged=false, released=false"))
    }

    @Test
    fun conflict409RequiresRefetchAndPreventsDoubleTapAndStaleSubmit() = runBlocking {
        val conflictController = HandoffReviewController(
            listCall = { HandoffListResponseDto(listOf(sample), total = 1) },
            getCall = { sample },
            eventsCall = { HandoffEventsResponseDto("hoff_test_01", "HUMAN_REVIEW_PENDING") },
            decideCall = { _, _ -> throw httpError(409) }
        )

        val loaded = conflictController.refresh(HandoffReviewUiState(loading = true))
        val confirm = conflictController.requestDecision(loaded, "hoff_test_01", "REJECTED")
        val afterConflict = conflictController.confirmDecision(confirm)
        assertTrue(afterConflict.requiresRefetch)
        assertNull(afterConflict.pendingConfirm)
        assertTrue(afterConflict.errorMessage!!.contains("Refresh"))

        // Double tap guard while submitting=true
        var calls = 0
        val guardController = HandoffReviewController(
            listCall = { HandoffListResponseDto(listOf(sample), total = 1) },
            getCall = { sample },
            eventsCall = { HandoffEventsResponseDto("hoff_test_01", "HUMAN_REVIEW_PENDING") },
            decideCall = { _, _ ->
                calls += 1
                sample.copy(state = "ACCEPTED")
            }
        )
        val blocked = guardController.confirmDecision(confirm.copy(submitting = true))
        assertEquals(0, calls)
        assertTrue(blocked.submitting)

        // Missing result hash fails closed before API call
        val missingHashController = HandoffReviewController(
            listCall = { HandoffListResponseDto(listOf(sample.copy(result_hash = null)), total = 1) },
            getCall = { sample.copy(result_hash = null) },
            eventsCall = { HandoffEventsResponseDto("hoff_test_01", "HUMAN_REVIEW_PENDING") },
            decideCall = { _, _ -> sample }
        )
        val missingHash = missingHashController.requestDecision(loaded, "hoff_test_01", "ACCEPTED")
        assertFalse(missingHash.errorMessage.isNullOrBlank())
        assertNull(missingHash.pendingConfirm)

        // Network failure shows safe copy
        val offlineMsg = safeHandoffErrorMessage(IOException("reset"))
        assertTrue(offlineMsg.contains("No network connection"))
    }

    private fun httpError(code: Int): HttpException {
        return HttpException(Response.error<Unit>(code, """{"detail":"internal"}""".toResponseBody("application/json".toMediaType())))
    }
}
