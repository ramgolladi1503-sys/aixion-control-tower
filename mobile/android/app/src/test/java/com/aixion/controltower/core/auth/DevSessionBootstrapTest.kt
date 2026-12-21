package com.aixion.controltower.core.auth

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DevSessionBootstrapTest {
    private val validSecret = "local-disposable-secret-123456"

    @Test
    fun allowsDebugLoopbackHttpEndpointsWithSecret() {
        assertTrue(DevSessionBootstrap.isAllowed(true, "http://10.0.2.2:8000/", validSecret))
        assertTrue(DevSessionBootstrap.isAllowed(true, "http://127.0.0.1:8000/", validSecret))
        assertTrue(DevSessionBootstrap.isAllowed(true, "http://localhost:8011/", validSecret))
        assertTrue(DevSessionBootstrap.isAllowed(true, "http://[::1]:8000/", validSecret))
    }

    @Test
    fun rejectsReleaseBuildsEvenOnLoopbackWithSecret() {
        assertFalse(DevSessionBootstrap.isAllowed(false, "http://10.0.2.2:8000/", validSecret))
        assertFalse(DevSessionBootstrap.isAllowed(false, "http://127.0.0.1:8000/", validSecret))
        assertFalse(DevSessionBootstrap.isAllowed(false, "http://localhost:8000/", validSecret))
    }

    @Test
    fun rejectsMissingOrShortCallerSecret() {
        assertFalse(DevSessionBootstrap.isAllowed(true, "http://10.0.2.2:8000/", ""))
        assertFalse(DevSessionBootstrap.isAllowed(true, "http://10.0.2.2:8000/", "too-short"))
    }

    @Test
    fun rejectsNonLoopbackAndHttpsAndMalformedUrls() {
        assertFalse(DevSessionBootstrap.isAllowed(true, "https://api.aixion.example/", validSecret))
        assertFalse(DevSessionBootstrap.isAllowed(true, "http://api.aixion.example:8000/", validSecret))
        assertFalse(DevSessionBootstrap.isAllowed(true, "https://10.0.2.2:8000/", validSecret))
        assertFalse(DevSessionBootstrap.isAllowed(true, "http://192.168.1.10:8000/", validSecret))
        assertFalse(DevSessionBootstrap.isAllowed(true, "", validSecret))
        assertFalse(DevSessionBootstrap.isAllowed(true, "not a url", validSecret))
    }
}
