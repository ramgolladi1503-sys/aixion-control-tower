package com.aixion.controltower.feature.connectors

import com.aixion.controltower.core.api.dto.ExternalAgentDto
import com.aixion.controltower.core.api.dto.PairingCodeRedeemRequestDto
import com.aixion.controltower.core.api.dto.PairingCodeRedeemResponseDto
import com.google.gson.JsonParser
import retrofit2.HttpException
import java.io.IOException

internal const val MAX_PAIRING_PAYLOAD_LENGTH = 512
internal const val SUPPORTED_QR_VERSION = 1
private val PAIRING_ID_REGEX = Regex("^[A-Za-z0-9._-]{3,80}$")
private val PAIRING_CODE_REGEX = Regex("^[A-Za-z0-9._-]{8,128}$")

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
    val scannedPairingId: String? = null,
    val deviceLabel: String = "",
    val pairedAgent: ExternalAgentDto? = null,
    val pairingId: String? = null,
    val pairedAt: String? = null,
    val message: String? = null,
    val revokeConfirmVisible: Boolean = false
)

internal sealed class ParsedPairingPayload {
    data class Valid(
        val code: String,
        val pairingId: String? = null,
        val fromQrJson: Boolean = false
    ) : ParsedPairingPayload()

    data class Invalid(val userMessage: String) : ParsedPairingPayload()
}

/**
 * Strictly parses either a Poket QR JSON payload (`{"v":1,"pairing_id":"...","code":"..."}`)
 * or a raw pairing code string. Rejects oversized, wrong-version, malformed, and missing-field
 * payloads without ever echoing plaintext codes or raw QR content in error messages.
 */
internal fun parsePairingPayload(rawInput: String): ParsedPairingPayload {
    if (rawInput.length > MAX_PAIRING_PAYLOAD_LENGTH) {
        return ParsedPairingPayload.Invalid("QR payload is too large. Use a valid Poket Bridge QR code.")
    }
    val trimmed = rawInput.trim()
    if (trimmed.isEmpty()) {
        return ParsedPairingPayload.Invalid("Enter a valid pairing code (8+ characters) or scan a QR code.")
    }

    if (trimmed.startsWith("{") || trimmed.endsWith("}")) {
        val obj = try {
            val element = JsonParser.parseString(trimmed)
            if (!element.isJsonObject) {
                return ParsedPairingPayload.Invalid("Invalid QR payload format.")
            }
            element.asJsonObject
        } catch (_: Exception) {
            return ParsedPairingPayload.Invalid("Invalid QR payload format.")
        }

        val versionEl = obj.get("v")
        if (versionEl == null || !versionEl.isJsonPrimitive || !versionEl.asJsonPrimitive.isNumber) {
            return ParsedPairingPayload.Invalid("QR payload is missing a supported version.")
        }
        val versionNum = try {
            val dbl = versionEl.asDouble
            if (dbl % 1.0 != 0.0) null else dbl.toInt()
        } catch (_: Exception) {
            null
        }
        if (versionNum != SUPPORTED_QR_VERSION) {
            return ParsedPairingPayload.Invalid("Unsupported QR payload version. Update Poket or use manual code entry.")
        }

        val pairingIdEl = obj.get("pairing_id")
        if (pairingIdEl == null || !pairingIdEl.isJsonPrimitive || !pairingIdEl.asJsonPrimitive.isString) {
            return ParsedPairingPayload.Invalid("QR payload is missing pairing_id.")
        }
        val pairingId = pairingIdEl.asString.trim()
        if (!PAIRING_ID_REGEX.matches(pairingId)) {
            return ParsedPairingPayload.Invalid("QR payload contains an invalid pairing_id.")
        }

        val codeEl = obj.get("code")
        if (codeEl == null || !codeEl.isJsonPrimitive || !codeEl.asJsonPrimitive.isString) {
            return ParsedPairingPayload.Invalid("QR payload is missing pairing code.")
        }
        val code = codeEl.asString.trim()
        if (!PAIRING_CODE_REGEX.matches(code)) {
            return ParsedPairingPayload.Invalid("QR payload contains an invalid pairing code.")
        }

        return ParsedPairingPayload.Valid(code = code, pairingId = pairingId, fromQrJson = true)
    }

    if (!PAIRING_CODE_REGEX.matches(trimmed)) {
        return ParsedPairingPayload.Invalid("Enter a valid pairing code (8+ characters) or scan a QR code.")
    }
    return ParsedPairingPayload.Valid(code = trimmed, pairingId = null, fromQrJson = false)
}

/**
 * Extracts the raw pairing code from either a pasted code string or a valid Poket QR JSON payload
 * (`{"v":1,"pairing_id":"...","code":"..."}`). Returns empty string for invalid payloads.
 * Never logs or exposes plaintext codes.
 */
internal fun extractPairingCode(rawInput: String): String {
    return when (val parsed = parsePairingPayload(rawInput)) {
        is ParsedPairingPayload.Valid -> parsed.code
        is ParsedPairingPayload.Invalid -> ""
    }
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
    /**
     * Handles a scanned QR payload WITHOUT auto-redeeming. Requires explicit user tap on
     * "Pair desktop" to send the redeem request. Never echoes raw QR content or plaintext codes.
     */
    fun applyScannedQrPayload(current: PairingUiState, rawQr: String): PairingUiState {
        return when (val parsed = parsePairingPayload(rawQr)) {
            is ParsedPairingPayload.Valid -> {
                if (!parsed.fromQrJson || parsed.pairingId == null) {
                    current.copy(
                        status = PairingStatus.FAILED,
                        codeInput = "",
                        scannedPairingId = null,
                        message = "Scanned QR code is not a valid Poket pairing payload."
                    )
                } else {
                    current.copy(
                        status = PairingStatus.IDLE,
                        codeInput = rawQr.trim(),
                        scannedPairingId = parsed.pairingId,
                        message = "QR scanned (${parsed.pairingId}). Tap Pair desktop to confirm."
                    )
                }
            }
            is ParsedPairingPayload.Invalid -> current.copy(
                status = PairingStatus.FAILED,
                codeInput = "",
                scannedPairingId = null,
                message = parsed.userMessage
            )
        }
    }

    fun onScanCancelled(current: PairingUiState): PairingUiState {
        return current.copy(
            status = if (current.pairedAgent != null) PairingStatus.PAIRED else PairingStatus.IDLE,
            message = "QR scan canceled. You can scan again or enter a code below."
        )
    }

    fun onScanFailed(current: PairingUiState, userMessage: String): PairingUiState {
        return current.copy(
            status = PairingStatus.FAILED,
            message = userMessage
        )
    }

    suspend fun redeem(current: PairingUiState): PairingUiState {
        val parsed = parsePairingPayload(current.codeInput)
        if (parsed is ParsedPairingPayload.Invalid) {
            return current.copy(
                status = PairingStatus.FAILED,
                codeInput = "",
                scannedPairingId = null,
                message = parsed.userMessage
            )
        }
        val code = (parsed as ParsedPairingPayload.Valid).code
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
                scannedPairingId = null,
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
                scannedPairingId = null,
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
