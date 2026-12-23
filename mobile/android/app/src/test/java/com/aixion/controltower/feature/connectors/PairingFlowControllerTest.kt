package com.aixion.controltower.feature.connectors

import com.aixion.controltower.core.api.dto.ExternalAgentDto
import com.aixion.controltower.core.api.dto.PairingCodeRedeemResponseDto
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

class PairingFlowControllerTest {
    private val sampleAgent = ExternalAgentDto(
        id = "agent_paired_01",
        provider = "ANTIGRAVITY",
        display_name = "Mac Antigravity",
        auth_type = "API_KEY",
        allowed_project_ids = listOf("proj_1"),
        allowed_actions = listOf("CREATE_APPROVAL"),
        enabled = true
    )

    @Test
    fun extractsRawCodeOrQrJsonPayload() {
        assertEquals("PAIR_CODE_12345678", extractPairingCode("  PAIR_CODE_12345678  "))
        assertEquals(
            "abc123def456ghi789",
            extractPairingCode("""{"v":1,"pairing_id":"pair_1","code":"abc123def456ghi789"}""")
        )
    }

    @Test
    fun redeemPairsAgentClearsInputAndGuardedRevokeClearsState() = runBlocking {
        var revokedId: String? = null
        val controller = PairingFlowController(
            redeemCall = {
                PairingCodeRedeemResponseDto(
                    pairing_id = "pair_1",
                    agent = sampleAgent,
                    paired_at = "2026-12-23T01:20:00Z",
                    device_label = "Pixel 10 Pro Fold"
                )
            },
            revokeCall = { id ->
                revokedId = id
                sampleAgent.copy(enabled = false)
            }
        )

        val paired = controller.redeem(PairingUiState(codeInput = "VALID_CODE_1234567890", deviceLabel = "Pixel"))
        assertEquals(PairingStatus.PAIRED, paired.status)
        assertEquals("", paired.codeInput)
        assertEquals("agent_paired_01", paired.pairedAgent?.id)

        val confirming = controller.requestRevokeConfirmation(paired)
        assertTrue(confirming.revokeConfirmVisible)

        val revoked = controller.confirmRevoke(confirming)
        assertEquals("agent_paired_01", revokedId)
        assertEquals(PairingStatus.REVOKED, revoked.status)
        assertNull(revoked.pairedAgent)
        assertFalse(revoked.revokeConfirmVisible)
    }

    @Test
    fun handlesExpiredInvalidCrossWorkspaceAndNetworkErrorsSafely() = runBlocking {
        for ((code, expectedSub) in listOf(
            409 to "expired or was already used",
            404 to "Invalid pairing code",
            403 to "different account or workspace",
            401 to "session expired"
        )) {
            val controller = PairingFlowController(
                redeemCall = { throw httpError(code, """{"detail":"secret token leak"}""") },
                revokeCall = { sampleAgent }
            )
            val result = controller.redeem(PairingUiState(codeInput = "CODE_1234567890"))
            assertEquals(PairingStatus.FAILED, result.status)
            assertEquals("", result.codeInput)
            assertTrue(result.message!!.contains(expectedSub))
            assertFalse(result.message!!.contains("secret token leak"))
        }

        val offlineController = PairingFlowController(
            redeemCall = { throw IOException("connection reset") },
            revokeCall = { sampleAgent }
        )
        val offline = offlineController.redeem(PairingUiState(codeInput = "CODE_1234567890"))
        assertEquals(PairingStatus.FAILED, offline.status)
        assertTrue(offline.message!!.contains("No network connection"))
    }

    private fun httpError(code: Int, rawBody: String): HttpException {
        return HttpException(Response.error<Unit>(code, rawBody.toResponseBody("application/json".toMediaType())))
    }
}
