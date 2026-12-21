package com.aixion.controltower.feature.approvals

import android.app.Application
import android.content.Context
import com.aixion.controltower.core.api.ControlTowerApi
import com.aixion.controltower.core.api.dto.ApprovalRequestDto
import com.aixion.controltower.core.api.dto.DecisionRequestDto
import com.aixion.controltower.core.api.dto.ProjectDto
import com.aixion.controltower.core.api.dto.RiskAssessmentDto
import com.aixion.controltower.core.model.ApprovalStatus
import com.aixion.controltower.core.model.ApprovalSummary
import com.aixion.controltower.core.model.RiskLevel
import com.aixion.controltower.data.repository.ApprovalRepository
import com.aixion.controltower.data.repository.BaseFakeControlTowerApi
import com.aixion.controltower.data.repository.ProjectRepository
import com.aixion.controltower.data.repository.toUiSummary
import java.io.IOException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.runCurrent
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.setMain
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import retrofit2.HttpException
import retrofit2.Response

@OptIn(ExperimentalCoroutinesApi::class)
class ApprovalDecisionViewModelTest {
    @Test
    fun inboxSelectionIsRejectedUntilInitialRefreshFinishes() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            val refreshResult = CompletableDeferred<List<ApprovalRequestDto>>()
            val api = RecordingApprovalApi().apply {
                listResult = { refreshResult.await() }
            }
            val viewModel = newViewModel(api)
            runCurrent()

            assertTrue(viewModel.state.value.refreshing)
            viewModel.selectApproval(approvalSummary(REQUEST_ID))
            assertEquals(null, viewModel.state.value.selectedApproval)

            refreshResult.complete(listOf(approvalDto(REQUEST_ID, "REQUESTED")))
            runCurrent()
            viewModel.selectApproval(approvalSummary(REQUEST_ID))

            assertEquals(REQUEST_ID, viewModel.state.value.selectedApproval?.id)
        } finally {
            Dispatchers.resetMain()
        }
    }

    @Test
    fun quickDuplicateTapsDispatchOnlyOneDecision() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            assertEquals(approvalSummary(REQUEST_ID), approvalDto(REQUEST_ID, "REQUESTED").toUiSummary())
            val api = RecordingApprovalApi()
            val viewModel = newViewModel(api)
            runCurrent()
            viewModel.selectApproval(approvalSummary(REQUEST_ID))

            viewModel.decide("approve", "reviewed")
            viewModel.decide("approve", "reviewed")
            runCurrent()

            assertEquals("A rapid second tap must not issue another server decision.", 1, api.decisionCalls)
            assertEquals(listOf(REQUEST_ID), api.decisionApprovalIds)
        } finally {
            Dispatchers.resetMain()
        }
    }

    @Test
    fun resolvedProjectNameDoesNotBlockExactApprovalDecision() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            val api = RecordingApprovalApi()
            val viewModel = newViewModel(api)
            runCurrent()
            viewModel.selectApproval(approvalSummary(REQUEST_ID).copy(projectName = "Reviewed project"))

            viewModel.decide("approve", "reviewed")
            runCurrent()

            assertEquals(1, api.decisionCalls)
            assertEquals(listOf(REQUEST_ID), api.decisionApprovalIds)
            assertEquals(listOf(REQUEST_ID), api.statusApprovalIds)
            assertEquals("Reviewed project", viewModel.state.value.approvals.single().projectName)
            assertEquals(ApprovalStatus.APPROVED, viewModel.state.value.approvals.single().status)
        } finally {
            Dispatchers.resetMain()
        }
    }

    @Test
    fun changedApprovalSnapshotIsUpdatedAndDecisionIsNotSent() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            val api = RecordingApprovalApi().apply {
                getResult = { id, _ -> approvalDto(id, "REQUESTED").copy(title = "Changed after review") }
            }
            val viewModel = newViewModel(api)
            runCurrent()
            val reviewed = approvalSummary(REQUEST_ID)
            viewModel.selectApproval(reviewed)

            viewModel.decide("approve", "reviewed")
            runCurrent()

            assertEquals("A changed approval must never receive a decision POST.", 0, api.decisionCalls)
            assertEquals(listOf(REQUEST_ID), api.statusApprovalIds)
            assertEquals("Changed after review", viewModel.state.value.selectedApproval?.title)
            assertEquals("Changed after review", viewModel.state.value.approvals.single().title)
            assertFalse(viewModel.state.value.decisionInFlight)
            assertFalse(viewModel.state.value.decisionNeedsReconciliation)
            assertTrue(viewModel.state.value.lastActionMessage.orEmpty().contains("No decision was sent"))
        } finally {
            Dispatchers.resetMain()
        }
    }

    @Test
    fun failedApprovalPreflightDoesNotSendDecision() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            val api = RecordingApprovalApi().apply {
                getResult = { _, _ -> throw IOException("approval refresh unavailable") }
            }
            val viewModel = newViewModel(api)
            runCurrent()
            viewModel.selectApproval(approvalSummary(REQUEST_ID))

            viewModel.decide("approve", "reviewed")
            runCurrent()

            assertEquals(0, api.decisionCalls)
            assertEquals(listOf(REQUEST_ID), api.statusApprovalIds)
            assertFalse(viewModel.state.value.decisionInFlight)
            assertFalse(viewModel.state.value.decisionNeedsReconciliation)
            assertTrue(viewModel.state.value.lastActionMessage.orEmpty().contains("No decision was sent"))
        } finally {
            Dispatchers.resetMain()
        }
    }

    @Test
    fun ambiguousDecisionStaysBlockedUntilSameApprovalIsReconciled() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            val api = RecordingApprovalApi().apply {
                decideResult = { _, _ -> throw IOException("decision response lost") }
                getResult = { id, callNumber ->
                    when (callNumber) {
                        1 -> approvalDto(id, "REQUESTED") // Preflight must match the snapshot the reviewer saw.
                        2 -> throw IOException("status endpoint unavailable")
                        else -> approvalDto(id, "APPROVED")
                    }
                }
            }
            val viewModel = newViewModel(api)
            runCurrent()
            viewModel.selectApproval(approvalSummary(REQUEST_ID))

            viewModel.decide("approve", "reviewed")
            runCurrent()

            assertEquals(1, api.decisionCalls)
            assertEquals(listOf(REQUEST_ID), api.decisionApprovalIds)
            assertEquals(listOf(REQUEST_ID, REQUEST_ID), api.statusApprovalIds)
            assertTrue(viewModel.state.value.decisionNeedsReconciliation)
            assertEquals(REQUEST_ID, viewModel.state.value.lastActionApprovalId)
            assertEquals(ApprovalStatus.REQUESTED, viewModel.state.value.selectedApproval?.status)
            assertTrue(viewModel.state.value.approvals.none { it.status == ApprovalStatus.APPROVED })
            assertFalse(canStartApprovalDecision(viewModel.state.value))

            // A further tap while the response remains ambiguous must stay local.
            viewModel.decide("approve", "reviewed")
            runCurrent()
            assertEquals(1, api.decisionCalls)
            assertTrue(viewModel.state.value.decisionNeedsReconciliation)

            viewModel.reconcileDecisionStatus()
            runCurrent()

            assertEquals(listOf(REQUEST_ID, REQUEST_ID, REQUEST_ID), api.statusApprovalIds)
            assertFalse(viewModel.state.value.decisionNeedsReconciliation)
            assertEquals(REQUEST_ID, viewModel.state.value.lastActionApprovalId)
            assertEquals(ApprovalStatus.APPROVED, viewModel.state.value.approvals.single().status)
            assertTrue(canStartApprovalDecision(viewModel.state.value))
            assertEquals(1, api.decisionCalls)
        } finally {
            Dispatchers.resetMain()
        }
    }

    @Test
    fun reconciliationShowingStillPendingDoesNotResubmitDecision() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            val api = RecordingApprovalApi().apply {
                decideResult = { _, _ -> throw IOException("decision response lost") }
                getResult = { id, callNumber ->
                    when (callNumber) {
                        1 -> approvalDto(id, "REQUESTED")
                        2 -> throw IOException("automatic status check failed")
                        else -> approvalDto(id, "REQUESTED")
                    }
                }
            }
            val viewModel = newViewModel(api)
            runCurrent()
            viewModel.selectApproval(approvalSummary(REQUEST_ID))

            viewModel.decide("approve", "reviewed")
            runCurrent()
            assertTrue(viewModel.state.value.decisionNeedsReconciliation)

            viewModel.reconcileDecisionStatus()
            runCurrent()

            assertEquals(listOf(REQUEST_ID, REQUEST_ID, REQUEST_ID), api.statusApprovalIds)
            assertEquals(listOf(REQUEST_ID), api.decisionApprovalIds)
            assertEquals(1, api.decisionCalls)
            assertFalse(viewModel.state.value.decisionNeedsReconciliation)
            assertEquals(ApprovalStatus.REQUESTED, viewModel.state.value.selectedApproval?.status)
            assertEquals(REQUEST_ID, viewModel.state.value.lastActionApprovalId)
        } finally {
            Dispatchers.resetMain()
        }
    }

    @Test
    fun reconciliationShowingConflictingTerminalStateDoesNotResubmitDecision() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            val api = RecordingApprovalApi().apply {
                decideResult = { _, _ -> throw IOException("decision response lost") }
                getResult = { id, callNumber ->
                    when (callNumber) {
                        1 -> approvalDto(id, "REQUESTED")
                        2 -> throw IOException("automatic status check failed")
                        else -> approvalDto(id, "DENIED")
                    }
                }
            }
            val viewModel = newViewModel(api)
            runCurrent()
            viewModel.selectApproval(approvalSummary(REQUEST_ID))

            viewModel.decide("approve", "reviewed")
            runCurrent()
            viewModel.reconcileDecisionStatus()
            runCurrent()

            assertEquals(listOf(REQUEST_ID, REQUEST_ID, REQUEST_ID), api.statusApprovalIds)
            assertEquals(listOf(REQUEST_ID), api.decisionApprovalIds)
            assertEquals(1, api.decisionCalls)
            assertFalse(viewModel.state.value.decisionNeedsReconciliation)
            assertEquals(ApprovalStatus.DENIED, viewModel.state.value.selectedApproval?.status)
            assertTrue(viewModel.state.value.lastActionMessage.orEmpty().contains("No decision retry was sent."))
        } finally {
            Dispatchers.resetMain()
        }
    }

    @Test
    fun repeatedReconciliationFailuresKeepDecisionUnknownAndBlocked() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            val api = RecordingApprovalApi().apply {
                decideResult = { _, _ -> throw IOException("decision response lost") }
                getResult = { id, callNumber ->
                    if (callNumber == 1) approvalDto(id, "REQUESTED")
                    else throw IOException("status endpoint unavailable")
                }
            }
            val viewModel = newViewModel(api)
            runCurrent()
            viewModel.selectApproval(approvalSummary(REQUEST_ID))

            viewModel.decide("approve", "reviewed")
            runCurrent()
            assertTrue(viewModel.state.value.decisionNeedsReconciliation)

            viewModel.reconcileDecisionStatus()
            runCurrent()
            viewModel.decide("approve", "reviewed")
            runCurrent()

            assertEquals(listOf(REQUEST_ID, REQUEST_ID, REQUEST_ID), api.statusApprovalIds)
            assertEquals(listOf(REQUEST_ID), api.decisionApprovalIds)
            assertEquals(1, api.decisionCalls)
            assertTrue(viewModel.state.value.decisionNeedsReconciliation)
            assertFalse(canStartApprovalDecision(viewModel.state.value))
            assertEquals(REQUEST_ID, viewModel.state.value.lastActionApprovalId)
        } finally {
            Dispatchers.resetMain()
        }
    }

    @Test
    fun mismatchedDecisionResponseRequiresSameRequestStatusAndNeverRetries() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            val api = RecordingApprovalApi().apply {
                decideResult = { id, _ -> approvalDto(id, "DENIED") }
                getResult = { id, callNumber ->
                    when (callNumber) {
                        1 -> approvalDto(id, "REQUESTED")
                        2 -> throw IOException("automatic status check failed")
                        else -> approvalDto(id, "DENIED")
                    }
                }
            }
            val viewModel = newViewModel(api)
            runCurrent()
            viewModel.selectApproval(approvalSummary(REQUEST_ID))

            viewModel.decide("approve", "reviewed")
            runCurrent()
            assertTrue(viewModel.state.value.decisionNeedsReconciliation)

            viewModel.reconcileDecisionStatus()
            runCurrent()

            assertEquals(listOf(REQUEST_ID), api.decisionApprovalIds)
            assertEquals(1, api.decisionCalls)
            assertEquals(listOf(REQUEST_ID, REQUEST_ID, REQUEST_ID), api.statusApprovalIds)
            assertFalse(viewModel.state.value.decisionNeedsReconciliation)
            assertEquals(ApprovalStatus.DENIED, viewModel.state.value.selectedApproval?.status)
            assertEquals(REQUEST_ID, viewModel.state.value.lastActionApprovalId)
            assertTrue(viewModel.state.value.lastActionMessage.orEmpty().contains("No decision retry was sent."))
        } finally {
            Dispatchers.resetMain()
        }
    }

    @Test
    fun reconciliationWithDifferentApprovalIdKeepsOriginalDecisionUnknown() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            val api = RecordingApprovalApi().apply {
                decideResult = { _, _ -> throw IOException("decision response lost") }
                getResult = { id, callNumber ->
                    when (callNumber) {
                        1 -> approvalDto(id, "REQUESTED")
                        2 -> throw IOException("automatic status check failed")
                        else -> approvalDto("different-approval", "APPROVED")
                    }
                }
            }
            val viewModel = newViewModel(api)
            runCurrent()
            val original = approvalSummary(REQUEST_ID)
            viewModel.selectApproval(original)
            val approvalsBeforeReconciliation = viewModel.state.value.approvals

            viewModel.decide("approve", "reviewed")
            runCurrent()
            assertTrue(viewModel.state.value.decisionNeedsReconciliation)

            viewModel.reconcileDecisionStatus()
            runCurrent()

            assertEquals(listOf(REQUEST_ID), api.decisionApprovalIds)
            assertEquals(1, api.decisionCalls)
            assertEquals(listOf(REQUEST_ID, REQUEST_ID, REQUEST_ID), api.statusApprovalIds)
            assertEquals(original, viewModel.state.value.selectedApproval)
            assertEquals(approvalsBeforeReconciliation, viewModel.state.value.approvals)
            assertFalse(viewModel.state.value.approvals.any { it.id == "different-approval" })
            assertTrue(viewModel.state.value.decisionNeedsReconciliation)
            assertFalse(viewModel.state.value.decisionInFlight)
            assertEquals(REQUEST_ID, viewModel.state.value.lastActionApprovalId)
            assertTrue(viewModel.state.value.lastActionMessage.orEmpty().contains("different approval"))
            assertFalse(canStartApprovalDecision(viewModel.state.value))
        } finally {
            Dispatchers.resetMain()
        }
    }

    @Test
    fun decisionSubmitsExactReviewFingerprintForApproveAndReject() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            val api = RecordingApprovalApi()
            val viewModel = newViewModel(api)
            runCurrent()
            viewModel.selectApproval(approvalSummary(REQUEST_ID))

            viewModel.decide("approve", "reviewed")
            runCurrent()

            assertEquals(1, api.decisionCalls)
            assertEquals("sha256:expected-fingerprint", api.decisionPayloads.single().review_fingerprint)
            assertEquals("approve", api.decisionPayloads.single().decision)

            val rejectId = "approval-request-reject"
            viewModel.selectApproval(approvalSummary(rejectId).copy(reviewFingerprint = "sha256:reject-fp"))
            api.getResult = { id, _ -> approvalDto(id, "REQUESTED", reviewFingerprint = "sha256:reject-fp") }
            viewModel.decide("reject", "too risky")
            runCurrent()

            assertEquals(2, api.decisionCalls)
            assertEquals("sha256:reject-fp", api.decisionPayloads.last().review_fingerprint)
            assertEquals("reject", api.decisionPayloads.last().decision)
        } finally {
            Dispatchers.resetMain()
        }
    }

    @Test
    fun missingReviewFingerprintFailsClosedWithoutSendingDecision() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            val api = RecordingApprovalApi().apply {
                getResult = { id, _ -> approvalDto(id, "REQUESTED", reviewFingerprint = null) }
            }
            val viewModel = newViewModel(api)
            runCurrent()
            viewModel.selectApproval(approvalSummary(REQUEST_ID).copy(reviewFingerprint = null))

            viewModel.decide("approve", "reviewed")
            runCurrent()

            assertEquals(0, api.decisionCalls)
            assertTrue(viewModel.state.value.lastActionMessage.orEmpty().contains("fingerprint is missing"))
            assertTrue(viewModel.state.value.lastActionMessage.orEmpty().contains("No decision was sent."))
        } finally {
            Dispatchers.resetMain()
        }
    }

    @Test
    fun changedReviewFingerprintBlocksDecisionAndUpdatesSelectedSnapshot() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            val api = RecordingApprovalApi().apply {
                getResult = { id, _ -> approvalDto(id, "REQUESTED", reviewFingerprint = "sha256:new-fingerprint") }
            }
            val viewModel = newViewModel(api)
            runCurrent()
            viewModel.selectApproval(approvalSummary(REQUEST_ID))

            viewModel.decide("approve", "reviewed")
            runCurrent()

            assertEquals(0, api.decisionCalls)
            assertEquals("sha256:new-fingerprint", viewModel.state.value.selectedApproval?.reviewFingerprint)
            assertTrue(viewModel.state.value.lastActionMessage.orEmpty().contains("changed after it was opened"))
        } finally {
            Dispatchers.resetMain()
        }
    }

    @Test
    fun http409ConflictShowsRenewedReviewMessageWithoutRetrying() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            val conflictResponse = Response.error<ApprovalRequestDto>(
                409,
                """{"detail":"Approval changed"}""".toResponseBody("application/json".toMediaType())
            )
            val api = RecordingApprovalApi().apply {
                decideResult = { _, _ -> throw HttpException(conflictResponse) }
                getResult = { id, callNumber ->
                    if (callNumber == 1) approvalDto(id, "REQUESTED")
                    else approvalDto(id, "REQUESTED", reviewFingerprint = "sha256:updated-after-409")
                }
            }
            val viewModel = newViewModel(api)
            runCurrent()
            viewModel.selectApproval(approvalSummary(REQUEST_ID))

            viewModel.decide("approve", "reviewed")
            runCurrent()

            assertEquals(1, api.decisionCalls)
            assertFalse(viewModel.state.value.decisionInFlight)
            assertFalse(viewModel.state.value.decisionNeedsReconciliation)
            assertEquals("sha256:updated-after-409", viewModel.state.value.selectedApproval?.reviewFingerprint)
            assertTrue(viewModel.state.value.lastActionMessage.orEmpty().contains("HTTP 409"))
            assertTrue(viewModel.state.value.lastActionMessage.orEmpty().contains("No retry was sent."))
        } finally {
            Dispatchers.resetMain()
        }
    }

    @Test
    fun refreshAndOpenApprovalResolveProjectNameAndClearStaleError() = runTest {
        Dispatchers.setMain(StandardTestDispatcher(testScheduler))
        try {
            val api = RecordingApprovalApi().apply {
                projectsResult = listOf(ProjectDto(id = "project-1", name = "Control Tower"))
                listResult = { throw IOException("HTTP 401 unauthorized before login") }
            }
            val application = allocateWithoutConstructor(TestApplication::class.java) as TestApplication
            val viewModel = ApprovalsViewModel(
                application,
                ApprovalRepository(api),
                projectRepository = ProjectRepository(api)
            )
            runCurrent()
            assertTrue(viewModel.state.value.hasError)

            viewModel.openApprovalById(REQUEST_ID)
            runCurrent()
            assertFalse(viewModel.state.value.hasError)
            assertEquals("Control Tower", viewModel.state.value.selectedApproval?.projectName)

            api.listResult = { listOf(approvalDto(REQUEST_ID, "REQUESTED")) }
            viewModel.refresh()
            runCurrent()
            assertEquals("Control Tower", viewModel.state.value.approvals.single().projectName)
        } finally {
            Dispatchers.resetMain()
        }
    }

    private fun newViewModel(api: ControlTowerApi): ApprovalsViewModel {
        val application = allocateWithoutConstructor(TestApplication::class.java) as TestApplication
        return ApprovalsViewModel(application, ApprovalRepository(api), projectRepository = ProjectRepository(api))
    }

    private class RecordingApprovalApi : BaseFakeControlTowerApi() {
        var decisionCalls = 0
        val decisionApprovalIds = mutableListOf<String>()
        val decisionPayloads = mutableListOf<DecisionRequestDto>()
        val statusApprovalIds = mutableListOf<String>()
        var projectsResult: List<ProjectDto> = emptyList()
        var decideResult: suspend (String, DecisionRequestDto) -> ApprovalRequestDto = { id, payload ->
            approvalDto(id, when (payload.decision) {
                "approve" -> "APPROVED"
                "reject" -> "DENIED"
                "revise" -> "REVISION_REQUESTED"
                else -> "REQUESTED"
            })
        }
        var getResult: suspend (String, Int) -> ApprovalRequestDto = { id, _ -> approvalDto(id, "REQUESTED") }
        var listResult: suspend () -> List<ApprovalRequestDto> = { emptyList() }

        override suspend fun listProjects(): List<ProjectDto> = projectsResult

        override suspend fun listApprovals(): List<ApprovalRequestDto> = listResult()

        override suspend fun getApproval(approvalId: String): ApprovalRequestDto {
            statusApprovalIds += approvalId
            return getResult(approvalId, statusApprovalIds.size)
        }

        override suspend fun decideApproval(
            approvalId: String,
            payload: DecisionRequestDto
        ): ApprovalRequestDto {
            decisionCalls += 1
            decisionApprovalIds += approvalId
            decisionPayloads += payload
            return decideResult(approvalId, payload)
        }
    }

    private class TestApplication : Application() {
        override fun getApplicationContext(): Context = this
    }

    private companion object {
        const val REQUEST_ID = "approval-request-123"
        val unsafe: Any = Class.forName("sun.misc.Unsafe").getDeclaredField("theUnsafe").run {
            isAccessible = true
            requireNotNull(get(null))
        }

        fun allocateWithoutConstructor(type: Class<*>): Any = unsafe.javaClass
            .getMethod("allocateInstance", Class::class.java)
            .invoke(unsafe, type)
            .let(::requireNotNull)
    }
}

private fun approvalDto(
    id: String,
    status: String,
    reviewFingerprint: String? = "sha256:expected-fingerprint"
) = ApprovalRequestDto(
    id = id,
    project_id = "project-1",
    title = "Approval request",
    summary = "Review this change",
    agent_name = "Antigravity",
    target_branch = "main",
    status = status,
    risk = RiskAssessmentDto(level = "LOW"),
    source_provider = "ANTIGRAVITY",
    source_agent_id = "agent-1",
    source_session_id = "session-1",
    source_invocation_id = "invocation-1",
    expires_at = "2099-01-01T00:00:00Z",
    verified_source = true,
    review_fingerprint = reviewFingerprint
)

private fun approvalSummary(id: String) = ApprovalSummary(
    id = id,
    projectName = "Project",
    title = "Approval request",
    summary = "Review this change",
    agentName = "Antigravity",
    targetBranch = "main",
    status = ApprovalStatus.REQUESTED,
    risk = RiskLevel.LOW,
    files = emptyList(),
    requiredActions = emptyList(),
    testPlan = emptyList(),
    rollbackPlan = "",
    sourceProvider = "ANTIGRAVITY",
    sourceAgentId = "agent-1",
    sourceSessionId = "session-1",
    sourceInvocationId = "invocation-1",
    expiresAt = "2099-01-01T00:00:00Z",
    verifiedSource = true,
    projectId = "project-1",
    reviewFingerprint = "sha256:expected-fingerprint"
)
