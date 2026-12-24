package com.aixion.controltower.notifications

import com.aixion.controltower.core.api.dto.DeviceRegistrationDto
import com.aixion.controltower.core.api.dto.DeviceRegistrationRequestDto
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Test

class PushDeviceRegistrationRefreshTest {
    private class FakeApi(
        var failNext: Boolean = false,
        private val userId: String = "user_1"
    ) : PushRegistrationApi {
        var registerCalls = 0
        var unregisterCalls = 0

        override suspend fun currentUserId(): String {
            if (failNext) throw RuntimeException("offline")
            return userId
        }

        override suspend fun registerDevice(payload: DeviceRegistrationRequestDto): DeviceRegistrationDto {
            if (failNext) throw RuntimeException("offline")
            registerCalls += 1
            return DeviceRegistrationDto(
                id = "device_$registerCalls",
                user_id = userId,
                platform = payload.platform,
                app_version = payload.app_version,
                created_at = "2026-12-24T00:00:00Z",
                updated_at = "2026-12-24T00:00:00Z"
            )
        }

        override suspend fun unregisterDevice(deviceId: String) {
            unregisterCalls += 1
        }
    }

    private class FakeStateStore(
        var deviceId: String? = null,
        var ownerId: String? = null,
        var registeredAt: Long = 0L,
        var registeredVersion: String? = null,
        var pendingToken: Boolean = false
    ) : PushRegistrationStateStore {
        private var pending = mutableSetOf<Pair<String, String>>()

        override fun migrateLegacyPendingToken() {}
        override fun activeDeviceId(): String? = deviceId
        override fun activeUserId(): String? = ownerId
        override fun lastRegisteredAtMillis(): Long = registeredAt
        override fun lastRegisteredAppVersion(): String? = registeredVersion
        override fun hasPendingFcmToken(): Boolean = pendingToken

        override fun saveActiveRegistration(deviceId: String, userId: String) {
            this.deviceId = deviceId
            this.ownerId = userId
        }

        override fun saveRegistrationMetadata(registeredAtMillis: Long, appVersion: String) {
            this.registeredAt = registeredAtMillis
            this.registeredVersion = appVersion
        }

        override fun readPendingUnregistrations(): MutableSet<Pair<String, String>> = pending.toMutableSet()
        override fun writePendingUnregistrations(pending: Set<Pair<String, String>>) {
            this.pending = pending.toMutableSet()
        }

        override fun clearActiveRegistration() {
            deviceId = null
            ownerId = null
            registeredAt = 0L
            registeredVersion = null
            pendingToken = false
        }

        override fun clearPendingFcmToken() {
            pendingToken = false
        }
    }

    @Test
    fun skipsRefreshWhenFreshAndVersionMatches() = runBlocking {
        val api = FakeApi()
        val state = FakeStateStore(
            deviceId = "dev_1",
            ownerId = "user_1",
            registeredAt = 1_000_000L,
            registeredVersion = "0.1.0",
            pendingToken = false
        )
        val repo = PushDeviceRegistrationRepository(
            api = api,
            hasNotificationPermission = { true },
            currentFcmToken = { "tok_abc" },
            state = state,
            appVersion = "0.1.0",
            nowMillis = { 1_060_000L }
        )

        assertEquals(PushRegistrationResult.REGISTERED, repo.refreshRegistrationIfNeeded())
        assertEquals(0, api.registerCalls)
    }

    @Test
    fun refreshesWhenAppVersionChanges() = runBlocking {
        val api = FakeApi()
        val state = FakeStateStore(
            deviceId = "dev_1",
            ownerId = "user_1",
            registeredAt = 1_000_000L,
            registeredVersion = "0.1.0"
        )
        val repo = PushDeviceRegistrationRepository(
            api = api,
            hasNotificationPermission = { true },
            currentFcmToken = { "tok_new" },
            state = state,
            appVersion = "0.2.0",
            nowMillis = { 1_010_000L }
        )

        assertEquals(PushRegistrationResult.REGISTERED, repo.refreshRegistrationIfNeeded())
        assertEquals(1, api.registerCalls)
        assertEquals("0.2.0", state.registeredVersion)
    }

    @Test
    fun refreshesWhenStaleOrPendingToken() = runBlocking {
        val api = FakeApi()
        val state = FakeStateStore(
            deviceId = "dev_1",
            ownerId = "user_1",
            registeredAt = 1_000L,
            registeredVersion = "0.1.0",
            pendingToken = true
        )
        val repo = PushDeviceRegistrationRepository(
            api = api,
            hasNotificationPermission = { true },
            currentFcmToken = { "tok_rotated" },
            state = state,
            appVersion = "0.1.0",
            nowMillis = { 2_000L }
        )

        assertEquals(PushRegistrationResult.REGISTERED, repo.refreshRegistrationIfNeeded())
        assertEquals(1, api.registerCalls)
        assertEquals(false, state.pendingToken)
    }

    @Test
    fun offlineReopenFailsSafelyThenRecoversOnline() = runBlocking {
        val api = FakeApi(failNext = true)
        val state = FakeStateStore()
        var now = 10_000L
        val repo = PushDeviceRegistrationRepository(
            api = api,
            hasNotificationPermission = { true },
            currentFcmToken = { "tok_online" },
            state = state,
            appVersion = "0.1.0",
            nowMillis = { now }
        )

        assertEquals(PushRegistrationResult.BACKEND_UNAVAILABLE, repo.refreshRegistrationIfNeeded())
        assertEquals(0, api.registerCalls)

        api.failNext = false
        now = 20_000L
        assertEquals(PushRegistrationResult.REGISTERED, repo.refreshRegistrationIfNeeded())
        assertEquals(1, api.registerCalls)
        assertEquals(20_000L, state.registeredAt)
    }

    @Test
    fun permissionDeniedUnregistersActiveDevice() = runBlocking {
        val api = FakeApi()
        val state = FakeStateStore(
            deviceId = "dev_1",
            ownerId = "user_1",
            registeredAt = 10_000L,
            registeredVersion = "0.1.0"
        )
        val repo = PushDeviceRegistrationRepository(
            api = api,
            hasNotificationPermission = { false },
            currentFcmToken = { "tok" },
            state = state,
            appVersion = "0.1.0",
            nowMillis = { 10_000L }
        )

        assertEquals(PushRegistrationResult.PERMISSION_REQUIRED, repo.refreshRegistrationIfNeeded())
        assertEquals(1, api.unregisterCalls)
        assertEquals(null, state.deviceId)
    }
}
