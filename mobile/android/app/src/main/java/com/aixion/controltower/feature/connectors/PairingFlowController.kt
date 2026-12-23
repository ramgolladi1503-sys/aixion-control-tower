package com.aixion.controltower.feature.connectors

import com.aixion.controltower.core.api.dto.ExternalAgentDto
import com.aixion.controltower.core.api.dto.PairingCodeRedeemRequestDto
import com.aixion.controltower.core.api.dto.PairingCodeRedeemResponseDto
import retrofit2.HttpException
import java.io.IOException

enum class PairingStatus {
    IDLE,
    PENDING,
    PAIRED,
    REVOKED,
    FAILED
}

data class PairingUiState(
    val status: PairingStatus = PairingStatus.IDLE,
    val codeInput: String = "",
    val deviceLabel: String = "",
    val pairedAgent: ExternalAgentDto? = null,
    val pairingId: String? = null,
    val pairedAt: String? = null,
    val message: String? = null,
    val revokeConfirmVisible: Boolean = false
)

/**
 * Extracts the raw pairing code from either a pasted code string or a Poket QR JSON payload
 * (`{"v":1,"pairing_id":"...","code":"..."}`). Never logs or exposes plaintext codes.
 */
internal fun extractPairingCode(rawInput: String): String {
    val trimmed = rawInput.trim()
    if (trimmed.startsWith("{") && trimmed.endsWith("}")) {
        val match = Regex(""""code"\s*:\s*"([^"]+)"""").find(trimmed)
        if (match != null) return match.groupValues[1].trim()
    }
    return trimmed
}

internal fun safePairingErrorMessage(error: Throwable, isRevoke: Boolean = false): String {
    return when (error) {
        is HttpException -> when (error.code()) {
            401 -> "Your session expired. Sign in again before pairing."
            403 -> "This pairing code or agent belongs to a different account or workspace."
            404 -> if (isRevoke) "Agent not found or already removed." else "Invalid pairing code. Check the code and try again."
            409 -> "This pairing code has expired or was already used."
            429 -> "Too many attempts. Please wait and try again."
            else -> "Unable to complete request. Try again."
        }
        is IOException -> "No network connection. Check your connection and try again."
        else -> "Unable to complete request. Try again."
    }
}

internal class PairingFlowController(
    private val redeemCall: suspend (PairingCodeRedeemRequestDto) -> PairingCodeRedeemResponseDto,
    private val revokeCall: suspend (String) -> ExternalAgentDto
) {
    suspend fun redeem(current: PairingUiState): PairingUiState {
        val code = extractPairingCode(current.codeInput)
        if (code.length < 8) {
            return current.copy(
                status = PairingStatus.FAILED,
                message = "Enter a valid pairing code (8+ characters) or paste the QR payload."
            )
        }
        return try {
            val response = redeemCall(
                PairingCodeRedeemRequestDto(
                    code = code,
                    device_label = current.deviceLabel.trim()
                )
            )
            current.copy(
                status = PairingStatus.PAIRED,
                codeInput = "",
                pairedAgent = response.agent,
                pairingId = response.pairing_id,
                pairedAt = response.paired_at,
                revokeConfirmVisible = false,
                message = "Paired with ${response.agent.display_name} (${response.agent.provider})."
            )
        } catch (error: Throwable) {
            current.copy(
                status = PairingStatus.FAILED,
                codeInput = "",
                message = safePairingErrorMessage(error, isRevoke = false)
            )
        }
    }

    fun requestRevokeConfirmation(current: PairingUiState): PairingUiState {
        if (current.pairedAgent == null) return current
        return current.copy(revokeConfirmVisible = true)
    }

    fun cancelRevokeConfirmation(current: PairingUiState): PairingUiState {
        return current.copy(revokeConfirmVisible = false)
    }

    suspend fun confirmRevoke(current: PairingUiState): PairingUiState {
        val agent = current.pairedAgent ?: return current.copy(revokeConfirmVisible = false)
        return try {
            revokeCall(agent.id)
            PairingUiState(
                status = PairingStatus.REVOKED,
                message = "Revoked ${agent.display_name}. Its access token is no longer valid."
            )
        } catch (error: Throwable) {
            current.copy(
                status = PairingStatus.FAILED,
                revokeConfirmVisible = false,
                message = safePairingErrorMessage(error, isRevoke = true)
            )
        }
    }
}
