package com.aixion.controltower.core.auth

import okhttp3.MediaType.Companion.toMediaType
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import retrofit2.HttpException
import retrofit2.Response
import java.net.ConnectException
import java.net.SocketTimeoutException
import java.net.UnknownHostException

class AuthFailureTest {
    @Test
    fun unauthorizedHttpFailureClearsSavedSessionAndShowsSessionExpiredMessage() {
        val error = httpError(401)

        assertTrue(AuthFailure.isUnauthorized(error))
        assertTrue(AuthFailure.shouldClearSavedSession(error))
        assertEquals(
            "Your session expired. Please sign in again.",
            AuthFailure.sessionMessage(error)
        )
        assertEquals(
            "Your session expired. Please sign in again.",
            AuthFailure.operatorMessage(error)
        )
    }

    @Test
    fun loginUnauthorizedShowsIncorrectEmailOrPassword() {
        val error = httpError(401, """{"detail":"Invalid token eyJhbGciOi secret"}""")

        val message = AuthFailure.loginMessage(error)
        assertEquals("Incorrect email or password.", message)
        assertFalse(message.contains("eyJ"))
        assertFalse(message.contains("secret"))
        assertFalse(message.contains("Session expired"))
    }

    @Test
    fun rateLimitedLoginShowsRateLimitMessage() {
        val error = httpError(429, """{"detail":"Too many login attempts for user@example.com"}""")

        assertTrue(AuthFailure.isRateLimited(error))
        assertFalse(AuthFailure.shouldClearSavedSession(error))
        assertEquals("Too many attempts. Please try again later.", AuthFailure.loginMessage(error))
        assertEquals("Too many attempts. Please try again later.", AuthFailure.sessionMessage(error))
    }

    @Test
    fun noInternetShowsConnectivityMessageWithoutLeakingHostname() {
        val error = UnknownHostException("Unable to resolve host aixioncontroltower.aixionlab.com")

        assertTrue(AuthFailure.isNoInternet(error))
        assertFalse(AuthFailure.shouldClearSavedSession(error))
        assertEquals("No internet connection. Check your connection.", AuthFailure.loginMessage(error))
        assertEquals("No internet connection. Check your connection.", AuthFailure.sessionMessage(error))
        assertFalse(AuthFailure.loginMessage(error).contains("aixioncontroltower"))
    }

    @Test
    fun serverUnavailableAndTimeoutShowSafeRetryMessage() {
        val serverError = httpError(503, """{"detail":"sqlite locked /tmp/secret.db"}""")
        val connectError = ConnectException("Failed to connect to 127.0.0.1:8000")
        val timeoutError = SocketTimeoutException("timeout")

        assertTrue(AuthFailure.isServerUnavailable(serverError))
        assertFalse(AuthFailure.shouldClearSavedSession(serverError))
        assertEquals("Unable to connect to Poket. Try again.", AuthFailure.loginMessage(serverError))
        assertEquals("Unable to connect to Poket. Try again.", AuthFailure.loginMessage(connectError))
        assertEquals("Unable to connect to Poket. Try again.", AuthFailure.loginMessage(timeoutError))
        assertFalse(AuthFailure.loginMessage(serverError).contains("sqlite"))
    }

    @Test
    fun unexpectedExceptionNeverLeaksRawBackendMessageOrCredentials() {
        val error = IllegalStateException("raw backend failure with Bearer secret-token-123")

        assertFalse(AuthFailure.isUnauthorized(error))
        assertFalse(AuthFailure.shouldClearSavedSession(error))
        assertEquals("Unable to connect to Poket. Try again.", AuthFailure.loginMessage(error))
        assertEquals("Unable to connect to Poket. Try again.", AuthFailure.operatorMessage(error))
        assertFalse(AuthFailure.operatorMessage(error).contains("secret-token"))
    }

    private fun httpError(code: Int, rawBody: String = "{}"): HttpException {
        val body = rawBody.toResponseBody("application/json".toMediaType())
        return HttpException(Response.error<Unit>(code, body))
    }
}
