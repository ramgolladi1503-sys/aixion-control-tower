package com.aixion.controltower.core.auth

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DevSessionBootstrapTest {
    @Test
    fun allowsDebugLoopbackHttpEndpoints() {
        assertTrue(DevSessionBootstrap.isAllowed(true, "http://10.0.2.2:8000/"))
        assertTrue(DevSessionBootstrap.isAllowed(true, "http://127.0.0.1:8000/"))
        assertTrue(DevSessionBootstrap.isAllowed(true, "http://localhost:8011/"))
        assertTrue(DevSessionBootstrap.isAllowed(true, "http://[::1]:8000/"))
    }

    @Test
    fun rejectsReleaseBuildsEvenOnLoopback() {
        assertFalse(DevSessionBootstrap.isAllowed(false, "http://10.0.2.2:8000/"))
        assertFalse(DevSessionBootstrap.isAllowed(false, "http://127.0.0.1:8000/"))
        assertFalse(DevSessionBootstrap.isAllowed(false, "http://localhost:8000/"))
    }

    @Test
    fun rejectsNonLoopbackAndHttpsAndMalformedUrls() {
        assertFalse(DevSessionBootstrap.isAllowed(true, "https://api.aixion.example/"))
        assertFalse(DevSessionBootstrap.isAllowed(true, "http://api.aixion.example:8000/"))
        assertFalse(DevSessionBootstrap.isAllowed(true, "https://10.0.2.2:8000/"))
        assertFalse(DevSessionBootstrap.isAllowed(true, "http://192.168.1.10:8000/"))
        assertFalse(DevSessionBootstrap.isAllowed(true, ""))
        assertFalse(DevSessionBootstrap.isAllowed(true, "not a url"))
    }
}
