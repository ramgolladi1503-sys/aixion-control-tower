package com.aixion.controltower.core.auth

import retrofit2.HttpException
import java.io.IOException
import java.io.InterruptedIOException
import java.net.ConnectException
import java.net.NoRouteToHostException
import java.net.SocketTimeoutException
import java.net.UnknownHostException

object AuthFailure {
    const val INCORRECT_CREDENTIALS_MESSAGE = "Incorrect email or password."
    const val SESSION_EXPIRED_MESSAGE = "Your session expired. Please sign in again."
    const val NO_INTERNET_MESSAGE = "No internet connection. Check your connection."
    const val SERVER_UNAVAILABLE_MESSAGE = "Unable to connect to Poket. Try again."
    const val RATE_LIMITED_MESSAGE = "Too many attempts. Please try again later."

    fun isUnauthorized(error: Throwable): Boolean {
        return error is HttpException && error.code() == 401
    }

    fun isRateLimited(error: Throwable): Boolean {
        return error is HttpException && error.code() == 429
    }

    fun isNoInternet(error: Throwable): Boolean {
        return error is UnknownHostException || error is NoRouteToHostException
    }

    fun isServerUnavailable(error: Throwable): Boolean {
        return (error is HttpException && error.code() in 500..599) ||
            error is ConnectException ||
            error is SocketTimeoutException ||
            error is InterruptedIOException ||
            error is IOException
    }

    fun shouldClearSavedSession(error: Throwable): Boolean {
        return isUnauthorized(error)
    }

    fun loginMessage(error: Throwable): String {
        return when {
            isUnauthorized(error) -> INCORRECT_CREDENTIALS_MESSAGE
            isRateLimited(error) -> RATE_LIMITED_MESSAGE
            isNoInternet(error) -> NO_INTERNET_MESSAGE
            isServerUnavailable(error) -> SERVER_UNAVAILABLE_MESSAGE
            else -> SERVER_UNAVAILABLE_MESSAGE
        }
    }

    fun sessionMessage(error: Throwable): String {
        return when {
            isUnauthorized(error) -> SESSION_EXPIRED_MESSAGE
            isRateLimited(error) -> RATE_LIMITED_MESSAGE
            isNoInternet(error) -> NO_INTERNET_MESSAGE
            else -> SERVER_UNAVAILABLE_MESSAGE
        }
    }

    fun operatorMessage(error: Throwable): String {
        return when {
            isUnauthorized(error) -> SESSION_EXPIRED_MESSAGE
            isRateLimited(error) -> RATE_LIMITED_MESSAGE
            isNoInternet(error) -> NO_INTERNET_MESSAGE
            isServerUnavailable(error) -> SERVER_UNAVAILABLE_MESSAGE
            else -> SERVER_UNAVAILABLE_MESSAGE
        }
    }
}
