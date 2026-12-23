package com.aixion.controltower.feature.projects

import com.aixion.controltower.core.api.dto.DiscoveryConfirmedProjectListResponseDto
import com.aixion.controltower.core.api.dto.DiscoveryProjectDetailDto
import com.aixion.controltower.core.api.dto.DiscoveryProposalDecisionResponseDto
import com.aixion.controltower.core.api.dto.DiscoveryProposalDto
import com.aixion.controltower.core.api.dto.DiscoveryProposalListResponseDto
import com.aixion.controltower.core.api.dto.DiscoveryWorktreeDto
import kotlinx.coroutines.runBlocking
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import retrofit2.HttpException
import retrofit2.Response
import java.io.IOException

class DiscoveredProjectsControllerTest {
    private val sampleProposal = DiscoveryProposalDto(
        proposal_id = "dprop_demo_1",
        project_id = "proj_demo_1",
        repo_identity = "github.com/ram/demo",
        display_name = "demo",
        status = "PROPOSED",
        confidence = "HIGH_REMOTE_ORIGIN",
        worktrees = listOf(DiscoveryWorktreeDto("wt_1", "/Volumes/TradeBot/demo", "main"))
    )

    @Test
    fun featureFlagOff404HidesPanelGracefully() = runBlocking {
        val c = DiscoveredProjectsController(
            listProposalsCall = { throw httpError(404) },
            listConfirmedCall = { DiscoveryConfirmedProjectListResponseDto() },
            confirmCall = { unsupported() },
            rejectCall = { unsupported() },
            detailCall = { unsupported() }
        )
        val s = c.refresh(DiscoveredProjectsUiState(loading = true))
        assertTrue(s.featureDisabled)
        assertNull(s.errorMessage)
    }

    @Test
    fun confirmAndRejectRequireExplicitConfirmationAndRefresh() = runBlocking {
        var confirmedId: String? = null
        var rejectedId: String? = null
        val c = DiscoveredProjectsController(
            listProposalsCall = { DiscoveryProposalListResponseDto(listOf(sampleProposal), total = 1) },
            listConfirmedCall = { DiscoveryConfirmedProjectListResponseDto() },
            confirmCall = { id ->
                confirmedId = id
                DiscoveryProposalDecisionResponseDto(id, "proj_demo_1", "github.com/ram/demo", "CONFIRMED", "owner", "dev_1", "now")
            },
            rejectCall = { id ->
                rejectedId = id
                DiscoveryProposalDecisionResponseDto(id, "proj_demo_1", "github.com/ram/demo", "REJECTED", "owner", "dev_2", "now")
            },
            detailCall = { DiscoveryProjectDetailDto("proj_demo_1") }
        )

        val loaded = c.refresh(DiscoveredProjectsUiState(loading = true))
        assertEquals(1, loaded.proposals.size)

        val askConfirm = c.requestDecision(loaded, sampleProposal, "CONFIRM")
        assertEquals("CONFIRM", askConfirm.pendingConfirm?.action)
        val doneConfirm = c.submitDecision(askConfirm)
        assertEquals("dprop_demo_1", confirmedId)
        assertTrue(doneConfirm.statusMessage!!.contains("CONFIRMED"))

        val askReject = c.requestDecision(loaded, sampleProposal, "REJECT")
        val doneReject = c.submitDecision(askReject)
        assertEquals("dprop_demo_1", rejectedId)
        assertTrue(doneReject.statusMessage!!.contains("REJECTED"))
    }

    @Test
    fun blocksConflictConfirmDoubleTapAndFormatsErrorsSafely() = runBlocking {
        var calls = 0
        val c = DiscoveredProjectsController(
            listProposalsCall = { DiscoveryProposalListResponseDto(listOf(sampleProposal), total = 1) },
            listConfirmedCall = { DiscoveryConfirmedProjectListResponseDto() },
            confirmCall = {
                calls += 1
                throw httpError(409)
            },
            rejectCall = { unsupported() },
            detailCall = { unsupported() }
        )

        val conflict = c.requestDecision(
            DiscoveredProjectsUiState(),
            sampleProposal.copy(status = "CONFLICT_UNLINKED"),
            "CONFIRM"
        )
        assertNull(conflict.pendingConfirm)
        assertTrue(conflict.errorMessage!!.contains("conflict"))

        val doubleTap = c.submitDecision(DiscoveredProjectsUiState(submitting = true, pendingConfirm = DiscoveryConfirmDialogState(sampleProposal, "CONFIRM")))
        assertEquals(0, calls)
        assertTrue(doubleTap.submitting)

        assertTrue(safeDiscoveryErrorMessage(httpError(401)).contains("session expired"))
        assertTrue(safeDiscoveryErrorMessage(httpError(403)).contains("not authorized"))
        assertTrue(safeDiscoveryErrorMessage(IOException("reset")).contains("No network connection"))
    }

    @Test
    fun formatsIndependentCountsAndLocalRepoDetailAndTogglesClosed() = runBlocking {
        assertEquals("—", formatProjectCountBadge(available = false, count = 0))
        assertEquals("9", formatProjectCountBadge(available = true, count = 9))
        assertEquals("Local Git repository (no remote)", repoIdentityKindLabel("local:repo_b72eddf1c7ff"))
        assertEquals("Git remote identity", repoIdentityKindLabel("github.com/ramgolladi1503-sys/aixion-control-tower"))

        val mahaDetail = DiscoveryProjectDetailDto(
            project_id = "proj_a2cefd4b7a8c",
            repo_identity = "local:repo_b72eddf1c7ff",
            display_name = "Mahabharata",
            worktrees = listOf(DiscoveryWorktreeDto("wt_1", "/Volumes/TradeBot/Mahabharatam/Mahabharata", "research", "abc1234")),
            observed_sessions = emptyList()
        )
        val c = DiscoveredProjectsController(
            listProposalsCall = { DiscoveryProposalListResponseDto() },
            listConfirmedCall = { DiscoveryConfirmedProjectListResponseDto() },
            confirmCall = { unsupported() },
            rejectCall = { unsupported() },
            detailCall = { mahaDetail }
        )

        val opened = c.toggleDetail(DiscoveredProjectsUiState(), "proj_a2cefd4b7a8c")
        assertEquals("Mahabharata", opened.expandedProjectDetail?.display_name)
        assertTrue(opened.expandedProjectDetail!!.observed_sessions.isEmpty())

        val closed = c.toggleDetail(opened, "proj_a2cefd4b7a8c")
        assertNull(closed.expandedProjectDetail)
    }

    private fun httpError(code: Int): HttpException =
        HttpException(Response.error<Unit>(code, """{"detail":"err"}""".toResponseBody("application/json".toMediaType())))

    private fun <T> unsupported(): T = throw UnsupportedOperationException()
}
