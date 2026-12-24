package com.aixion.controltower.feature.auth

import com.aixion.controltower.core.auth.AuthFailure
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Test

class AuthNetworkRecoveryTest {
    @Test
    fun validatedConnectivityClearsStaleOfflineMessageWithoutAuthenticating() {
        val offline = AuthUiState(
            authenticated = false,
            sessionChecked = true,
            message = AuthFailure.NO_INTERNET_MESSAGE
        )

        val recovered = clearStaleOfflineMessageOnNetworkRestored(offline)

        assertNull(recovered.message)
        assertFalse(recovered.authenticated)
        assertNull(recovered.userLabel)
    }

    @Test
    fun validatedConnectivityDoesNotClearInvalidCredentialsError() {
        val authError = AuthUiState(
            authenticated = false,
            sessionChecked = true,
            message = "Incorrect email or password."
        )

        val afterCallback = clearStaleOfflineMessageOnNetworkRestored(authError)

        assertEquals("Incorrect email or password.", afterCallback.message)
        assertFalse(afterCallback.authenticated)
    }

    @Test
    fun validatedConnectivityDoesNotClearSessionExpiredError() {
        val expired = AuthUiState(
            authenticated = false,
            sessionChecked = true,
            message = "Your session expired. Please sign in again."
        )

        val afterCallback = clearStaleOfflineMessageOnNetworkRestored(expired)

        assertEquals("Your session expired. Please sign in again.", afterCallback.message)
        assertFalse(afterCallback.authenticated)
    }

    @Test
    fun repeatedCallbacksAreIdempotent() {
        val initial = AuthUiState(
            authenticated = false,
            message = AuthFailure.NO_INTERNET_MESSAGE
        )
        val once = clearStaleOfflineMessageOnNetworkRestored(initial)
        val twice = clearStaleOfflineMessageOnNetworkRestored(once)

        assertEquals(once, twice)
        assertNull(twice.message)
    }
}
