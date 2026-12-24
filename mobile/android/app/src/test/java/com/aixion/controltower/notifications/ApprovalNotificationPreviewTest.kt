package com.aixion.controltower.notifications

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class ApprovalNotificationPreviewTest {
    @Test
    fun remoteTaskAndProjectDetailsNeverAppearInPreview() {
        val privateTitle = "Approval needed: Refactor customer billing service"
        val privateBody = "CRITICAL risk request mentions customer-account secrets."

        val preview = ApprovalNotificationPreview.fromUntrustedPush(
            remoteTitle = privateTitle,
            remoteBody = privateBody
        )

        assertEquals("Aixion Control Tower", preview.title)
        assertEquals("Approval needed. Open the app to review.", preview.body)
        assertFalse(preview.title.contains("customer", ignoreCase = true))
        assertFalse(preview.body.contains("secret", ignoreCase = true))
    }

    @Test
    fun emptyPushCopyStillProducesActionableGenericPreview() {
        val preview = ApprovalNotificationPreview.fromUntrustedPush(remoteTitle = null, remoteBody = "")

        assertEquals("Aixion Control Tower", preview.title)
        assertEquals("Approval needed. Open the app to review.", preview.body)
    }

    @Test
    fun decisionConfirmedNeverMasqueradesAsApprovalNeeded() {
        val preview = ApprovalNotificationPreview.fromUntrustedPush(
            remoteTitle = "Approval approved: secret repo",
            remoteBody = "Approved from mobile detail review.",
            notificationKind = "DECISION_CONFIRMED"
        )

        assertEquals("Aixion Control Tower", preview.title)
        assertEquals("Decision recorded. Open the app to view status.", preview.body)
        assertFalse(preview.body.contains("Approval needed", ignoreCase = true))
        assertFalse(preview.body.contains("secret", ignoreCase = true))
    }

    @Test
    fun unknownNotificationKindFailsConservatively() {
        val preview = ApprovalNotificationPreview.fromUntrustedPush(
            remoteTitle = "Something private",
            remoteBody = "Sensitive details",
            notificationKind = "FUTURE_UNKNOWN_KIND"
        )

        assertEquals("Aixion Control Tower", preview.title)
        assertEquals("Update available. Open the app to view status.", preview.body)
        assertFalse(preview.body.contains("Approval needed", ignoreCase = true))
        assertFalse(preview.body.contains("Sensitive", ignoreCase = true))
    }
}
