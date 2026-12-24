package com.aixion.controltower.feature.auth

import android.app.Application
import android.content.Context
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import android.net.NetworkRequest
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.aixion.controltower.core.api.ApiClient
import com.aixion.controltower.core.auth.AuthFailure
import com.aixion.controltower.data.repository.AuthRepository
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class AuthUiState(
    val email: String = "",
    val password: String = "",
    val displayName: String = "",
    val inviteCode: String = "",
    val verificationCode: String = "",
    val privacyRemovalReason: String = "",
    val loading: Boolean = false,
    val authenticated: Boolean = false,
    val sessionChecked: Boolean = false,
    val verificationRequired: Boolean = false,
    val emailVerified: Boolean = false,
    val devVerificationCode: String? = null,
    val userLabel: String? = null,
    val message: String? = null
)

class AuthViewModel(application: Application) : AndroidViewModel(application) {
    private val repository = AuthRepository(
        api = ApiClient.create(application.applicationContext),
        context = application.applicationContext
    )

    private val _state = MutableStateFlow(AuthUiState())
    val state: StateFlow<AuthUiState> = _state.asStateFlow()

    private val connectivityManager: ConnectivityManager? =
        application.getSystemService(Context.CONNECTIVITY_SERVICE) as? ConnectivityManager
    private var networkCallbackRegistered = false
    private val networkCallback = object : ConnectivityManager.NetworkCallback() {
        override fun onCapabilitiesChanged(network: Network, capabilities: NetworkCapabilities) {
            val validated = capabilities.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET) &&
                capabilities.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED)
            if (validated) {
                onValidatedConnectivityAvailable()
            }
        }
    }

    init {
        registerConnectivityCallback()
        refreshSession()
    }

    internal fun onValidatedConnectivityAvailable() {
        _state.update(::clearStaleOfflineMessageOnNetworkRestored)
    }

    private fun registerConnectivityCallback() {
        val manager = connectivityManager ?: return
        if (networkCallbackRegistered) return
        runCatching {
            val request = NetworkRequest.Builder()
                .addCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                .addCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED)
                .build()
            manager.registerNetworkCallback(request, networkCallback)
            networkCallbackRegistered = true
        }
    }

    override fun onCleared() {
        if (networkCallbackRegistered) {
            runCatching { connectivityManager?.unregisterNetworkCallback(networkCallback) }
            networkCallbackRegistered = false
        }
        super.onCleared()
    }

    fun updateEmail(value: String) {
        _state.value = _state.value.copy(email = value)
    }

    fun updatePassword(value: String) {
        _state.value = _state.value.copy(password = value)
    }

    fun updateDisplayName(value: String) {
        _state.value = _state.value.copy(displayName = value)
    }

    fun updateInviteCode(value: String) {
        _state.value = _state.value.copy(inviteCode = value)
    }

    fun updateVerificationCode(value: String) {
        _state.value = _state.value.copy(verificationCode = value)
    }

    fun updatePrivacyRemovalReason(value: String) {
        _state.value = _state.value.copy(privacyRemovalReason = value)
    }

    fun login() {
        val current = _state.value
        viewModelScope.launch {
            _state.value = current.copy(loading = true, sessionChecked = false, message = null)
            runCatching {
                repository.login(current.email, current.password)
            }.onSuccess { label ->
                _state.value = _state.value.copy(
                    loading = false,
                    authenticated = true,
                    sessionChecked = true,
                    verificationRequired = false,
                    emailVerified = true,
                    userLabel = label,
                    message = "Logged in."
                )
                syncPushRegistration()
            }.onFailure { error ->
                _state.value = _state.value.copy(
                    loading = false,
                    authenticated = false,
                    sessionChecked = true,
                    userLabel = null,
                    message = AuthFailure.loginMessage(error)
                )
            }
        }
    }

    fun register() {
        val current = _state.value
        viewModelScope.launch {
            _state.value = current.copy(loading = true, sessionChecked = true, message = null)
            runCatching {
                repository.register(current.email, current.password, current.displayName, current.inviteCode)
            }.onSuccess { response ->
                _state.value = _state.value.copy(
                    loading = false,
                    authenticated = false,
                    sessionChecked = true,
                    verificationRequired = response.verification_required,
                    emailVerified = response.user.email_verified,
                    devVerificationCode = response.dev_verification_code,
                    userLabel = listOf(response.user.display_name, response.user.email, response.user.role)
                        .filter { it.isNotBlank() }
                        .joinToString(" • "),
                    message = response.message
                )
            }.onFailure { error ->
                _state.value = _state.value.copy(
                    loading = false,
                    authenticated = false,
                    sessionChecked = true,
                    userLabel = null,
                    message = "Registration failed: ${AuthFailure.operatorMessage(error)}"
                )
            }
        }
    }

    fun verifyEmail() {
        val current = _state.value
        viewModelScope.launch {
            _state.value = current.copy(loading = true, message = null)
            runCatching {
                repository.verifyEmail(current.email, current.verificationCode)
            }.onSuccess { response ->
                _state.value = _state.value.copy(
                    loading = false,
                    verificationRequired = !response.verified,
                    emailVerified = response.user.email_verified,
                    devVerificationCode = null,
                    message = response.message
                )
            }.onFailure { error ->
                _state.value = _state.value.copy(
                    loading = false,
                    message = "Verification failed: ${AuthFailure.operatorMessage(error)}"
                )
            }
        }
    }

    fun resendVerification() {
        val current = _state.value
        viewModelScope.launch {
            _state.value = current.copy(loading = true, message = null)
            runCatching {
                repository.resendVerification(current.email)
            }.onSuccess { response ->
                _state.value = _state.value.copy(
                    loading = false,
                    verificationRequired = response.verification_required,
                    emailVerified = response.user.email_verified,
                    devVerificationCode = response.dev_verification_code,
                    message = response.message
                )
            }.onFailure { error ->
                _state.value = _state.value.copy(
                    loading = false,
                    message = "Resend failed: ${AuthFailure.operatorMessage(error)}"
                )
            }
        }
    }

    fun requestPrivacyAccountRemoval() {
        val current = _state.value
        viewModelScope.launch {
            _state.value = current.copy(loading = true, message = null)
            runCatching {
                repository.requestPrivacyAccountRemoval(current.privacyRemovalReason)
            }.onSuccess { response ->
                _state.value = AuthUiState(
                    sessionChecked = true,
                    message = "${response.message} Sign in again only if support reactivates access."
                )
            }.onFailure { error ->
                _state.value = _state.value.copy(
                    loading = false,
                    message = "Privacy request failed: ${AuthFailure.operatorMessage(error)}"
                )
            }
        }
    }

    fun refreshSession() {
        if (!repository.hasSavedToken()) {
            if (repository.isDevBootstrapAllowed()) {
                attemptDevBootstrap("Starting local development session...")
                return
            }
            _state.value = _state.value.copy(
                loading = false,
                authenticated = false,
                sessionChecked = true,
                userLabel = null
            )
            return
        }
        viewModelScope.launch {
            _state.value = _state.value.copy(loading = true, authenticated = false, sessionChecked = false, message = "Verifying saved session...")
            runCatching {
                repository.currentUserLabel()
            }.onSuccess { label ->
                _state.value = _state.value.copy(
                    loading = false,
                    authenticated = true,
                    sessionChecked = true,
                    emailVerified = true,
                    userLabel = label,
                    message = "Session verified."
                )
                syncPushRegistration()
            }.onFailure { error ->
                repository.logout()
                if (repository.isDevBootstrapAllowed()) {
                    attemptDevBootstrap("Renewing expired local development session...")
                    return@onFailure
                }
                _state.value = _state.value.copy(
                    loading = false,
                    authenticated = false,
                    sessionChecked = true,
                    userLabel = null,
                    message = AuthFailure.sessionMessage(error)
                )
            }
        }
    }

    private fun attemptDevBootstrap(statusMessage: String) {
        viewModelScope.launch {
            _state.value = _state.value.copy(
                loading = true,
                authenticated = false,
                sessionChecked = false,
                message = statusMessage
            )
            runCatching {
                repository.bootstrapDevSession()
            }.onSuccess { label ->
                _state.value = _state.value.copy(
                    loading = false,
                    authenticated = true,
                    sessionChecked = true,
                    emailVerified = true,
                    userLabel = label,
                    message = "Local development session active."
                )
                syncPushRegistration()
            }.onFailure {
                _state.value = _state.value.copy(
                    loading = false,
                    authenticated = false,
                    sessionChecked = true,
                    userLabel = null,
                    message = "Sign in to continue."
                )
            }
        }
    }

    fun logout() {
        if (_state.value.loading) return
        _state.value = _state.value.copy(loading = true, message = "Signing out…")
        viewModelScope.launch {
            val deviceCleanupSucceeded = try {
                repository.logout()
            } catch (cancelled: kotlinx.coroutines.CancellationException) {
                throw cancelled
            } catch (_: Exception) {
                false
            }
            _state.value = AuthUiState(
                sessionChecked = true,
                message = if (deviceCleanupSucceeded) {
                    "Logged out. This device was removed from approval alerts and its server session was revoked."
                } else {
                    "Logged out locally. Server sign-out or approval-alert cleanup could not be confirmed."
                }
            )
        }
    }

    private fun syncPushRegistration() {
        viewModelScope.launch {
            repository.registerPushDeviceIfAllowed()
        }
    }
}

internal fun clearStaleOfflineMessageOnNetworkRestored(current: AuthUiState): AuthUiState {
    return if (!current.authenticated && current.message == AuthFailure.NO_INTERNET_MESSAGE) {
        current.copy(message = null)
    } else {
        current
    }
}
