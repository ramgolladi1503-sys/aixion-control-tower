package com.aixion.controltower.notifications

import android.Manifest
import android.content.Context
import android.content.SharedPreferences
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.content.ContextCompat
import com.aixion.controltower.BuildConfig
import com.aixion.controltower.core.api.ApiClient
import com.aixion.controltower.core.api.ControlTowerApi
import com.aixion.controltower.core.api.dto.DeviceRegistrationDto
import com.aixion.controltower.core.api.dto.DeviceRegistrationRequestDto
import com.aixion.controltower.core.auth.SecureStringPreferences
import com.google.firebase.messaging.FirebaseMessaging
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.tasks.await
import kotlinx.coroutines.withTimeout

internal enum class PushRegistrationResult {
    REGISTERED,
    REGISTERED_CLEANUP_PENDING,
    PERMISSION_REQUIRED,
    PERMISSION_REQUIRED_CLEANUP_PENDING,
    FIREBASE_NOT_CONFIGURED,
    BACKEND_UNAVAILABLE
}

internal interface PushRegistrationApi {
    suspend fun currentUserId(): String
    suspend fun registerDevice(payload: DeviceRegistrationRequestDto): DeviceRegistrationDto
    suspend fun unregisterDevice(deviceId: String)
}

internal interface PushRegistrationStateStore {
    fun migrateLegacyPendingToken()
    fun activeDeviceId(): String?
    fun activeUserId(): String?
    fun saveActiveRegistration(deviceId: String, userId: String)
    fun lastRegisteredAtMillis(): Long = 0L
    fun lastRegisteredAppVersion(): String? = null
    fun hasPendingFcmToken(): Boolean = false
    fun saveRegistrationMetadata(registeredAtMillis: Long, appVersion: String) {}
    fun readPendingUnregistrations(): MutableSet<Pair<String, String>>
    fun writePendingUnregistrations(pending: Set<Pair<String, String>>)
    fun clearActiveRegistration()
    fun clearPendingFcmToken()
}

internal class PushDeviceRegistrationRepository internal constructor(
    private val api: PushRegistrationApi,
    private val hasNotificationPermission: () -> Boolean,
    private val currentFcmToken: suspend () -> String?,
    private val state: PushRegistrationStateStore,
    private val appVersion: String,
    private val nowMillis: () -> Long = { System.currentTimeMillis() }
) {
    constructor(context: Context) : this(
        api = ApiPushRegistrationAdapter(ApiClient.create(context.applicationContext)),
        hasNotificationPermission = {
            Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU ||
                ContextCompat.checkSelfPermission(
                    context.applicationContext,
                    Manifest.permission.POST_NOTIFICATIONS
                ) == PackageManager.PERMISSION_GRANTED
        },
        currentFcmToken = {
            FirebaseMessaging.getInstance().token.await().takeIf(String::isNotBlank)
        },
        state = SharedPreferencesPushRegistrationStateStore(context.applicationContext),
        appVersion = BuildConfig.VERSION_NAME
    )

    suspend fun refreshRegistrationIfNeeded(
        maxAgeMillis: Long = DEFAULT_REFRESH_MAX_AGE_MILLIS,
        force: Boolean = false
    ): PushRegistrationResult {
        if (!hasNotificationPermission()) {
            return registerCurrentDevice()
        }
        val currentNow = nowMillis()
        val lastAt = state.lastRegisteredAtMillis()
        val ageMillis = if (lastAt > 0L && currentNow >= lastAt) currentNow - lastAt else Long.MAX_VALUE
        val hasActive = !state.activeDeviceId().isNullOrBlank() && !state.activeUserId().isNullOrBlank()
        val versionMatches = state.lastRegisteredAppVersion() == appVersion
        val hasPendingToken = state.hasPendingFcmToken()
        if (!force && hasActive && versionMatches && !hasPendingToken && ageMillis < maxAgeMillis) {
            return PushRegistrationResult.REGISTERED
        }
        return registerCurrentDevice()
    }

    suspend fun registerCurrentDevice(): PushRegistrationResult {
        if (!hasNotificationPermission()) {
            return if (unregisterCurrentDevice()) {
                PushRegistrationResult.PERMISSION_REQUIRED
            } else {
                PushRegistrationResult.PERMISSION_REQUIRED_CLEANUP_PENDING
            }
        }

        // Migrate old plaintext tokens before network access. The FCM token is
        // never copied into registration state or logged by this repository.
        state.migrateLegacyPendingToken()

        val userId = try {
            api.currentUserId()
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (_: Exception) {
            return PushRegistrationResult.BACKEND_UNAVAILABLE
        }
        retryPendingUnregistrations(userId)

        val token = try {
            currentFcmToken()?.takeIf(String::isNotBlank)
                ?: return PushRegistrationResult.FIREBASE_NOT_CONFIGURED
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (_: Exception) {
            return PushRegistrationResult.FIREBASE_NOT_CONFIGURED
        }

        return try {
            val previousDeviceId = state.activeDeviceId()
            val previousUserId = state.activeUserId()
            val registration = api.registerDevice(
                DeviceRegistrationRequestDto(
                    token = token,
                    app_version = appVersion
                )
            )
            if (registration.id.isBlank() ||
                (!registration.user_id.isNullOrBlank() && registration.user_id != userId)
            ) {
                // Do not persist a response that cannot be bound to this device
                // and authenticated account. Keep prior local state and token
                // cleanup intent so the caller can retry after server recovery.
                return PushRegistrationResult.BACKEND_UNAVAILABLE
            }
            state.saveActiveRegistration(
                registration.id,
                registration.user_id?.takeIf(String::isNotBlank) ?: userId
            )
            state.saveRegistrationMetadata(nowMillis(), appVersion)
            state.clearPendingFcmToken()

            val pending = state.readPendingUnregistrations()
            if (previousDeviceId != null && previousDeviceId != registration.id &&
                !previousUserId.isNullOrBlank()
            ) {
                pending += previousDeviceId to previousUserId
            }
            // A successful registration may reassign this token to the active
            // account; cleanup for that same row would now be stale.
            pending.removeAll { it.first == registration.id }
            val cleanupPending = cleanupUnregistrations(pending, userId)
            if (cleanupPending.isNotEmpty()) {
                state.writePendingUnregistrations(cleanupPending)
                PushRegistrationResult.REGISTERED_CLEANUP_PENDING
            } else {
                state.writePendingUnregistrations(emptySet())
                PushRegistrationResult.REGISTERED
            }
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (_: Exception) {
            PushRegistrationResult.BACKEND_UNAVAILABLE
        }
    }

    suspend fun unregisterCurrentDevice(): Boolean {
        val pending = state.readPendingUnregistrations()
        val deviceId = state.activeDeviceId()
        val deviceOwnerId = state.activeUserId()
        if (!deviceId.isNullOrBlank() && !deviceOwnerId.isNullOrBlank()) {
            pending += deviceId to deviceOwnerId
        }
        if (pending.isEmpty()) {
            state.clearActiveRegistration()
            return true
        }

        // Persist cleanup intent before network I/O so process death cannot
        // silently lose the only reference to the server registration.
        state.writePendingUnregistrations(pending)
        return try {
            val userId = api.currentUserId()
            val remaining = cleanupUnregistrations(pending, userId)
            state.writePendingUnregistrations(remaining)
            remaining.isEmpty()
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (_: Exception) {
            false
        } finally {
            state.clearActiveRegistration()
        }
    }

    suspend fun retryPendingUnregistrations(userId: String? = null) {
        val currentUserId = userId ?: try {
            api.currentUserId()
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (_: Exception) {
            return
        }
        state.writePendingUnregistrations(
            cleanupUnregistrations(state.readPendingUnregistrations(), currentUserId)
        )
    }

    private suspend fun cleanupUnregistrations(
        pending: Set<Pair<String, String>>,
        currentUserId: String
    ): Set<Pair<String, String>> {
        val remaining = pending.toMutableSet()
        for ((deviceId, ownerId) in pending) {
            if (ownerId != currentUserId) continue
            val removed = try {
                withTimeout(UNREGISTER_TIMEOUT_MILLIS) {
                    api.unregisterDevice(deviceId)
                }
                true
            } catch (cancelled: CancellationException) {
                if (cancelled !is kotlinx.coroutines.TimeoutCancellationException) throw cancelled
                false
            } catch (_: Exception) {
                false
            }
            if (removed) remaining.remove(deviceId to ownerId)
        }
        return remaining
    }

    private class ApiPushRegistrationAdapter(
        private val api: ControlTowerApi
    ) : PushRegistrationApi {
        override suspend fun currentUserId(): String = api.me().id

        override suspend fun registerDevice(
            payload: DeviceRegistrationRequestDto
        ): DeviceRegistrationDto = api.registerNotificationDevice(payload)

        override suspend fun unregisterDevice(deviceId: String) {
            api.unregisterNotificationDevice(deviceId)
        }
    }

    private class SharedPreferencesPushRegistrationStateStore(
        context: Context
    ) : PushRegistrationStateStore {
        private val appContext = context.applicationContext
        private val preferences = appContext.getSharedPreferences(PREFERENCES, Context.MODE_PRIVATE)

        override fun migrateLegacyPendingToken() {
            // Reading through the encrypted store migrates values written by
            // older releases before any request sends a token to the backend.
            SecureStringPreferences.get(
                appContext,
                PREFERENCES,
                PENDING_FCM_TOKEN,
                PUSH_TOKEN_KEY_ALIAS
            )
        }

        override fun activeDeviceId(): String? = preferences.getString(REGISTERED_DEVICE_ID, null)

        override fun activeUserId(): String? = preferences.getString(REGISTERED_USER_ID, null)

        override fun lastRegisteredAtMillis(): Long =
            preferences.getLong(LAST_REGISTERED_AT_MILLIS, 0L)

        override fun lastRegisteredAppVersion(): String? =
            preferences.getString(LAST_REGISTERED_APP_VERSION, null)

        override fun hasPendingFcmToken(): Boolean =
            !SecureStringPreferences.get(
                appContext,
                PREFERENCES,
                PENDING_FCM_TOKEN,
                PUSH_TOKEN_KEY_ALIAS
            ).isNullOrBlank()

        override fun saveActiveRegistration(deviceId: String, userId: String) {
            preferences.edit()
                .putString(REGISTERED_DEVICE_ID, deviceId)
                .putString(REGISTERED_USER_ID, userId)
                .apply()
        }

        override fun saveRegistrationMetadata(registeredAtMillis: Long, appVersion: String) {
            preferences.edit()
                .putLong(LAST_REGISTERED_AT_MILLIS, registeredAtMillis)
                .putString(LAST_REGISTERED_APP_VERSION, appVersion)
                .apply()
        }

        override fun readPendingUnregistrations(): MutableSet<Pair<String, String>> {
            return preferences.getStringSet(PENDING_UNREGISTER_DEVICE_IDS, emptySet())
                .orEmpty()
                .mapNotNull { encoded ->
                    val separator = encoded.indexOf('|')
                    if (separator <= 0 || separator == encoded.lastIndex) null
                    else encoded.substring(0, separator) to encoded.substring(separator + 1)
                }
                .toMutableSet()
        }

        override fun writePendingUnregistrations(pending: Set<Pair<String, String>>) {
            preferences.edit()
                .putStringSet(
                    PENDING_UNREGISTER_DEVICE_IDS,
                    pending.map { (id, owner) -> "$id|$owner" }.toSet()
                )
                .commit()
        }

        override fun clearActiveRegistration() {
            preferences.edit()
                .remove(REGISTERED_DEVICE_ID)
                .remove(REGISTERED_USER_ID)
                .remove(LAST_REGISTERED_AT_MILLIS)
                .remove(LAST_REGISTERED_APP_VERSION)
                .commit()
            clearPendingFcmToken()
        }

        override fun clearPendingFcmToken() {
            SecureStringPreferences.remove(
                appContext,
                PREFERENCES,
                PENDING_FCM_TOKEN,
                PUSH_TOKEN_KEY_ALIAS
            )
        }

        private companion object {
            const val PREFERENCES = "aixion_push"
            const val REGISTERED_DEVICE_ID = "registered_device_id"
            const val REGISTERED_USER_ID = "registered_user_id"
            const val LAST_REGISTERED_AT_MILLIS = "last_registered_at_millis"
            const val LAST_REGISTERED_APP_VERSION = "last_registered_app_version"
            const val PENDING_FCM_TOKEN = "pending_fcm_token"
            const val PUSH_TOKEN_KEY_ALIAS = "com.aixion.controltower.push.token.v1"
            const val PENDING_UNREGISTER_DEVICE_IDS = "pending_unregister_device_ids"
        }
    }

    internal companion object {
        const val UNREGISTER_TIMEOUT_MILLIS = 4_000L
        const val DEFAULT_REFRESH_MAX_AGE_MILLIS = 12L * 60L * 60L * 1_000L
    }
}
