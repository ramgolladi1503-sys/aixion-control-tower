package com.aixion.controltower.core.api.dto

data class DiscoveryWorktreeDto(
    val worktree_identity: String = "",
    val canonical_path: String = "",
    val branch: String? = null,
    val head_sha: String? = null,
    val observed_at: String? = null
)

data class DiscoverySessionDto(
    val provider: String = "",
    val provider_session_id: String = "",
    val session_state: String = "UNKNOWN",
    val evidence_source: String = "",
    val confidence: String = "",
    val last_observed_at: String = ""
)

data class DiscoveryProposalDto(
    val proposal_id: String,
    val workspace_id: String = "",
    val project_id: String = "",
    val repo_identity: String = "",
    val display_name: String = "",
    val status: String = "PROPOSED",
    val confidence: String = "",
    val evidence_source: String = "",
    val worktrees: List<DiscoveryWorktreeDto> = emptyList(),
    val redacted_credentials: Boolean = false,
    val conflict_reason: String? = null,
    val observed_at: String = "",
    val decided_by: String? = null,
    val updated_at: String = ""
)

data class DiscoveryProposalListResponseDto(
    val proposals: List<DiscoveryProposalDto> = emptyList(),
    val total: Int = 0
)

data class DiscoveryProposalDecisionResponseDto(
    val proposal_id: String,
    val project_id: String,
    val repo_identity: String,
    val status: String,
    val decided_by: String,
    val event_id: String,
    val updated_at: String
)

data class DiscoveryConfirmedProjectDto(
    val project_id: String,
    val workspace_id: String = "",
    val repo_identity: String = "",
    val display_name: String = "",
    val confirmed_by: String = "",
    val confirmed_at: String = "",
    val evidence_source: String = "",
    val worktree_count: Int = 0,
    val observed_session_count: Int = 0,
    val status: String = "CONFIRMED"
)

data class DiscoveryConfirmedProjectListResponseDto(
    val projects: List<DiscoveryConfirmedProjectDto> = emptyList(),
    val total: Int = 0
)

data class DiscoveryProjectDetailDto(
    val project_id: String,
    val workspace_id: String = "",
    val repo_identity: String = "",
    val display_name: String = "",
    val confirmed_by: String = "",
    val confirmed_at: String = "",
    val evidence_source: String = "",
    val status: String = "CONFIRMED",
    val worktrees: List<DiscoveryWorktreeDto> = emptyList(),
    val observed_sessions: List<DiscoverySessionDto> = emptyList()
)
