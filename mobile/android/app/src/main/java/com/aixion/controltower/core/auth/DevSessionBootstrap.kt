package com.aixion.controltower.core.auth

import java.net.URI

/**
 * Compile-time and URL-gated guard for emulator-only development session bootstrap.
 *
 * - Always returns false when [isDebugBuild] is false (release builds cannot enable it at runtime).
 * - Requires plain HTTP against an explicit loopback host (10.0.2.2, 127.0.0.1, localhost, ::1).
 * - Never embeds passwords, admin tokens, signing keys, or production credentials in the APK.
 */
object DevSessionBootstrap {
    private val LOOPBACK_HOSTS = setOf("10.0.2.2", "127.0.0.1", "localhost", "::1")

    fun isAllowed(isDebugBuild: Boolean, apiBaseUrl: String, bootstrapSecret: String): Boolean {
        if (!isDebugBuild) return false
        if (bootstrapSecret.trim().length < 16) return false
        val uri = runCatching { URI(apiBaseUrl.trim()) }.getOrNull() ?: return false
        if (uri.scheme?.lowercase() != "http") return false
        val host = uri.host?.lowercase()?.trim('[', ']') ?: return false
        return host in LOOPBACK_HOSTS
    }
}
