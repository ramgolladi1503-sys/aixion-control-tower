package com.aixion.controltower.core.api

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class BackendConnectionConfigTest {
    @Test
    fun normalizeBaseUrlAddsTrailingSlashForLanBackend() {
        assertEquals(
            "http://192.168.1.20:8000/",
            BackendConnectionConfig.normalizeBaseUrl("http://192.168.1.20:8000")
        )
    }

    @Test
    fun normalizeBaseUrlKeepsExistingTrailingSlash() {
        assertEquals(
            "http://10.0.2.2:8000/",
            BackendConnectionConfig.normalizeBaseUrl("http://10.0.2.2:8000/")
        )
    }

    @Test
    fun normalizeBaseUrlTrimsWhitespace() {
        assertEquals(
            "http://192.168.1.20:8000/",
            BackendConnectionConfig.normalizeBaseUrl("  http://192.168.1.20:8000  ")
        )
    }

    @Test
    fun normalizeBaseUrlRejectsBlankUrl() {
        assertThrows(IllegalArgumentException::class.java) {
            BackendConnectionConfig.normalizeBaseUrl("   ")
        }
    }

    @Test
    fun healthUrlShowsPhoneBrowserCheckTarget() {
        assertEquals(
            "http://192.168.1.20:8000/health",
            BackendConnectionConfig.healthUrl("http://192.168.1.20:8000")
        )
    }

    @Test
    fun debugBuildCommandShowsLanOverride() {
        assertEquals(
            "./gradlew assembleDebug -PAIXION_API_BASE_URL=http://192.168.1.20:8000/",
            BackendConnectionConfig.debugBuildCommand("http://192.168.1.20:8000")
        )
    }

    @Test
    fun validateEndpointUrlAcceptsHttpsAndLoopbackHttp() {
        assertEquals(
            "https://staging-poket.example.com/",
            BackendConnectionConfig.validateEndpointUrl("https://staging-poket.example.com")
        )
        assertEquals(
            "http://127.0.0.1:18088/",
            BackendConnectionConfig.validateEndpointUrl("http://127.0.0.1:18088")
        )
    }

    @Test
    fun validateEndpointUrlRejectsInsecureRemoteAndCredentials() {
        assertThrows(IllegalArgumentException::class.java) {
            BackendConnectionConfig.validateEndpointUrl("http://staging-poket.example.com/")
        }
        assertThrows(IllegalArgumentException::class.java) {
            BackendConnectionConfig.validateEndpointUrl("https://user:pass@staging-poket.example.com/")
        }
        assertThrows(IllegalArgumentException::class.java) {
            BackendConnectionConfig.validateEndpointUrl("https://staging-poket.example.com/?token=abc")
        }
    }
}
