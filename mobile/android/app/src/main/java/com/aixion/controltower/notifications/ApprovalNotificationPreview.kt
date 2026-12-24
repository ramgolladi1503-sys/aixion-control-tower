package com.aixion.controltower.notifications

/** Minimal lock-screen copy for approval pushes; remote text may contain private work details. */
internal data class ApprovalNotificationPreview(
    val title: String,
    val body: String
) {
    companion object {
        /** Remote push title/body are deliberately ignored until an explicit privacy opt-in exists. */
        fun fromUntrustedPush(
            @Suppress("UNUSED_PARAMETER") remoteTitle: String?,
            @Suppress("UNUSED_PARAMETER") remoteBody: String?,
            notificationKind: String? = null
        ): ApprovalNotificationPreview {
            val body = when (notificationKind?.trim()?.uppercase()) {
                "DECISION_CONFIRMED" -> "Decision recorded. Open the app to view status."
                "APPROVAL_REQUIRED", null, "" -> "Approval needed. Open the app to review."
                else -> "Update available. Open the app to view status."
            }
            return ApprovalNotificationPreview(
                title = "Aixion Control Tower",
                body = body
            )
        }
    }
}
