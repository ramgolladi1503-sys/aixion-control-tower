package com.aixion.controltower.notifications

internal sealed interface DiagnosticDisplayDecision {
    data object Ignored : DiagnosticDisplayDecision
    data object PermissionDenied : DiagnosticDisplayDecision
    data class Show(
        val title: String,
        val body: String,
        val channelId: String,
        val notificationTag: String
    ) : DiagnosticDisplayDecision
}

/**
 * Pure classifier for backend-emitted, non-actionable staging diagnostic pushes.
 * Never produces approval intents, deep links, or task/agent continuation actions.
 */
internal object DiagnosticNotificationClassifier {
    const val ENTITY_TYPE = "diagnostic_test"
    const val NOTIFICATION_KIND = "DIAGNOSTIC_TEST"
    const val TITLE = "Poket staging diagnostic"
    const val BODY = "Test notification — no action required"
    const val CHANNEL_ID = "aixion_staging_diagnostic"
    const val CHANNEL_NAME = "Staging diagnostics"
    const val NOTIFICATION_TAG_PREFIX = "poket_diag_"
    private val CORRELATION_ID_REGEX = Regex("^diag_[A-Za-z0-9_-]{1,64}$")

    fun classify(
        entityType: String?,
        notificationKind: String?,
        entityId: String?,
        notificationId: String?,
        hasNotificationPermission: Boolean
    ): DiagnosticDisplayDecision {
        if (entityType != ENTITY_TYPE || notificationKind != NOTIFICATION_KIND) {
            return DiagnosticDisplayDecision.Ignored
        }
        val correlationId = entityId?.takeIf { it.isNotBlank() }
            ?: notificationId?.takeIf { it.isNotBlank() }
            ?: return DiagnosticDisplayDecision.Ignored
        if (!CORRELATION_ID_REGEX.matches(correlationId)) {
            return DiagnosticDisplayDecision.Ignored
        }
        if (!entityId.isNullOrBlank() && !notificationId.isNullOrBlank() && entityId != notificationId) {
            return DiagnosticDisplayDecision.Ignored
        }
        if (!hasNotificationPermission) {
            return DiagnosticDisplayDecision.PermissionDenied
        }
        return DiagnosticDisplayDecision.Show(
            title = TITLE,
            body = BODY,
            channelId = CHANNEL_ID,
            notificationTag = "$NOTIFICATION_TAG_PREFIX$correlationId"
        )
    }
}
