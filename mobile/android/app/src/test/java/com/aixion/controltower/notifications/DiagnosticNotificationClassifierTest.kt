package com.aixion.controltower.notifications

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DiagnosticNotificationClassifierTest {
    @Test
    fun validDiagnosticPushReturnsNonActionableShowDecision() {
        val decision = DiagnosticNotificationClassifier.classify(
            entityType = "diagnostic_test",
            notificationKind = "DIAGNOSTIC_TEST",
            entityId = "diag_abc123def456",
            notificationId = "diag_abc123def456",
            hasNotificationPermission = true
        )
        assertTrue(decision is DiagnosticDisplayDecision.Show)
        val show = decision as DiagnosticDisplayDecision.Show
        assertEquals("Poket staging diagnostic", show.title)
        assertEquals("Test notification — no action required", show.body)
        assertEquals("aixion_staging_diagnostic", show.channelId)
        assertFalse(show.channelId == ApprovalNotificationChannel.ID)
        assertEquals("poket_diag_diag_abc123def456", show.notificationTag)
    }

    @Test
    fun approvalPushIsIgnoredByDiagnosticClassifier() {
        val decision = DiagnosticNotificationClassifier.classify(
            entityType = "approval_request",
            notificationKind = "APPROVAL_REQUIRED",
            entityId = "approval_123456",
            notificationId = "notification_123456",
            hasNotificationPermission = true
        )
        assertEquals(DiagnosticDisplayDecision.Ignored, decision)
    }

    @Test
    fun malformedOrMismatchedDiagnosticPushIsIgnored() {
        assertEquals(
            DiagnosticDisplayDecision.Ignored,
            DiagnosticNotificationClassifier.classify(
                entityType = "diagnostic_test",
                notificationKind = "APPROVAL_REQUIRED",
                entityId = "diag_123",
                notificationId = "diag_123",
                hasNotificationPermission = true
            )
        )
        assertEquals(
            DiagnosticDisplayDecision.Ignored,
            DiagnosticNotificationClassifier.classify(
                entityType = "approval_request",
                notificationKind = "DIAGNOSTIC_TEST",
                entityId = "diag_123",
                notificationId = "diag_123",
                hasNotificationPermission = true
            )
        )
        assertEquals(
            DiagnosticDisplayDecision.Ignored,
            DiagnosticNotificationClassifier.classify(
                entityType = "diagnostic_test",
                notificationKind = "DIAGNOSTIC_TEST",
                entityId = "approval_123",
                notificationId = "approval_123",
                hasNotificationPermission = true
            )
        )
        assertEquals(
            DiagnosticDisplayDecision.Ignored,
            DiagnosticNotificationClassifier.classify(
                entityType = "diagnostic_test",
                notificationKind = "DIAGNOSTIC_TEST",
                entityId = "diag_111",
                notificationId = "diag_222",
                hasNotificationPermission = true
            )
        )
        assertEquals(
            DiagnosticDisplayDecision.Ignored,
            DiagnosticNotificationClassifier.classify(
                entityType = "diagnostic_test",
                notificationKind = "DIAGNOSTIC_TEST",
                entityId = null,
                notificationId = null,
                hasNotificationPermission = true
            )
        )
    }

    @Test
    fun permissionDeniedFailsSafelyWithoutShowingNotification() {
        val decision = DiagnosticNotificationClassifier.classify(
            entityType = "diagnostic_test",
            notificationKind = "DIAGNOSTIC_TEST",
            entityId = "diag_abc123",
            notificationId = "diag_abc123",
            hasNotificationPermission = false
        )
        assertEquals(DiagnosticDisplayDecision.PermissionDenied, decision)
    }
}
