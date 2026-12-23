package com.aixion.controltower.core.api.dto

data class HandoffRecordDto(
    val handoff_id: String,
    val state: String,
    val version: Int = 1,
    val workspace_id: String = "",
    val project_id: String = "",
    val story_id: String = "",
    val task_id: String = "",
    val source_provider: String = "",
    val source_provider_version: String = "",
    val source_session_id: String = "",
    val target_provider: String = "",
    val target_provider_version: String? = null,
    val target_session_id: String? = null,
    val context_packet_hash: String = "",
    val source_commit_sha: String = "",
    val envelope_hash: String = "",
    val scoped_objective: String = "",
    val allowed_artifacts: List<String> = emptyList(),
    val expires_at: String = "",
    val review_independence: String = "NON_INDEPENDENT",
    val result_summary: String? = null,
    val result_hash: String? = null,
    val decided_by: String? = null,
    val decision_note: String? = null,
    val updated_at: String = "",
    val merged: Boolean = false,
    val released: Boolean = false
)

data class HandoffListResponseDto(
    val handoffs: List<HandoffRecordDto> = emptyList(),
    val total: Int = 0,
    val limit: Int = 50,
    val offset: Int = 0
)

data class HandoffEventDto(
    val event_id: String,
    val handoff_id: String,
    val event_type: String,
    val actor: String,
    val created_at: String
)

data class HandoffEventsResponseDto(
    val handoff_id: String,
    val state: String,
    val events: List<HandoffEventDto> = emptyList()
)

data class HandoffDecisionRequestDto(
    val decision: String,
    val expected_result_hash: String,
    val expected_source_commit_sha: String,
    val note: String = ""
)
