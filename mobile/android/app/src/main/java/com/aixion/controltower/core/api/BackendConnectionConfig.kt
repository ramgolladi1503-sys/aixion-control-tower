package com.aixion.controltower.core.api

object BackendConnectionConfig {
    private val LOOPBACK_HOSTS = setOf("127.0.0.1", "localhost", "10.0.2.2", "::1")

    fun normalizeBaseUrl(rawBaseUrl: String): String {
        val trimmed = rawBaseUrl.trim()
        require(trimmed.isNotBlank()) { "AIXION_API_BASE_URL must not be blank." }
        return if (trimmed.endsWith("/")) trimmed else "$trimmed/"
    }

    /**
     * Strict endpoint validation for non-ephemeral staging/production configuration.
     * Rejects blank URLs, embedded credentials, query/fragment components, and
     * insecure http:// URLs for non-loopback hosts.
     */
    fun validateEndpointUrl(rawBaseUrl: String, allowLoopbackHttp: Boolean = true): String {
        val normalized = normalizeBaseUrl(rawBaseUrl)
        val uri = java.net.URI(normalized)
        val scheme = uri.scheme?.lowercase()
            ?: throw IllegalArgumentException("Endpoint URL must include a scheme.")
        val host = uri.host?.lowercase()
            ?: throw IllegalArgumentException("Endpoint URL must include a host.")
        require(uri.rawUserInfo == null) { "Endpoint URL must not contain embedded credentials." }
        require(uri.rawQuery == null && uri.rawFragment == null) {
            "Endpoint URL must not contain query parameters or fragments."
        }
        val isAllowedHttp = scheme == "http" && allowLoopbackHttp && host in LOOPBACK_HOSTS
        require(scheme == "https" || isAllowedHttp) {
            "Insecure endpoint URL rejected; use https:// (or http:// on loopback only)."
        }
        return normalized
    }

    fun healthUrl(rawBaseUrl: String): String {
        return "${normalizeBaseUrl(rawBaseUrl).trimEnd('/')}/health"
    }

    fun debugBuildCommand(rawBaseUrl: String): String {
        return "./gradlew assembleDebug -PAIXION_API_BASE_URL=${normalizeBaseUrl(rawBaseUrl)}"
    }
}
