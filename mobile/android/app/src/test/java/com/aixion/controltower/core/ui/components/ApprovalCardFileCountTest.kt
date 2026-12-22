package com.aixion.controltower.core.ui.components

import org.junit.Assert.assertEquals
import org.junit.Test

class ApprovalCardFileCountTest {
    @Test
    fun formatsSingularAndPluralFileCounts() {
        assertEquals("0 files", formatApprovalFileCount(0))
        assertEquals("1 file", formatApprovalFileCount(1))
        assertEquals("2 files", formatApprovalFileCount(2))
        assertEquals("12 files", formatApprovalFileCount(12))
    }
}
