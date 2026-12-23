package com.aixion.controltower.core.api

import com.aixion.controltower.core.api.dto.AccountDeletionInfoDto
import com.aixion.controltower.core.api.dto.AccountDeletionRequestDto
import com.aixion.controltower.core.api.dto.AccountDeletionResponseDto
import com.aixion.controltower.core.api.dto.ApprovalRequestDto
import com.aixion.controltower.core.api.dto.ApprovalHistoryResponseDto
import com.aixion.controltower.core.api.dto.AuditEventDto
import com.aixion.controltower.core.api.dto.AuthResponseDto
import com.aixion.controltower.core.api.dto.AuthUserDto
import com.aixion.controltower.core.api.dto.ConnectorCreateDto
import com.aixion.controltower.core.api.dto.ConnectorCredentialStatusDto
import com.aixion.controltower.core.api.dto.ConnectorDto
import com.aixion.controltower.core.api.dto.ConnectorSchemaMapperDto
import com.aixion.controltower.core.api.dto.ConnectorSchemaMapperPreviewRequestDto
import com.aixion.controltower.core.api.dto.ConnectorSchemaMapperPreviewResponseDto
import com.aixion.controltower.core.api.dto.ConnectorSchemaMapperStatusDto
import com.aixion.controltower.core.api.dto.ConnectorSecretIssueResponseDto
import com.aixion.controltower.core.api.dto.ConnectorSecretRequestDto
import com.aixion.controltower.core.api.dto.ConnectorSimulationRequestDto
import com.aixion.controltower.core.api.dto.ConnectorSimulationResponseDto
import com.aixion.controltower.core.api.dto.ConnectorTemplateDto
import com.aixion.controltower.core.api.dto.ConnectorTemplateListDto
import com.aixion.controltower.core.api.dto.DecisionRequestDto
import com.aixion.controltower.core.api.dto.IdeaCreateDto
import com.aixion.controltower.core.api.dto.IdeaDto
import com.aixion.controltower.core.api.dto.InviteCreateRequestDto
import com.aixion.controltower.core.api.dto.InviteCreateResponseDto
import com.aixion.controltower.core.api.dto.InviteDto
import com.aixion.controltower.core.api.dto.LoginRequestDto
import com.aixion.controltower.core.api.dto.MCPGatewayDecisionDto
import com.aixion.controltower.core.api.dto.MCPPendingHealthDto
import com.aixion.controltower.core.api.dto.MCPPendingRequestDto
import com.aixion.controltower.core.api.dto.DeviceRegistrationDto
import com.aixion.controltower.core.api.dto.DeviceRegistrationRequestDto
import com.aixion.controltower.core.api.dto.AgentCreateRequestDto
import com.aixion.controltower.core.api.dto.AgentCredentialStatusDto
import com.aixion.controltower.core.api.dto.AgentRegistrationResponseDto
import com.aixion.controltower.core.api.dto.ExternalAgentDto
import com.aixion.controltower.core.api.dto.DiscoveryConfirmedProjectListResponseDto
import com.aixion.controltower.core.api.dto.DiscoveryProjectDetailDto
import com.aixion.controltower.core.api.dto.DiscoveryProposalDecisionResponseDto
import com.aixion.controltower.core.api.dto.DiscoveryProposalListResponseDto
import com.aixion.controltower.core.api.dto.HandoffDecisionRequestDto
import com.aixion.controltower.core.api.dto.HandoffEventsResponseDto
import com.aixion.controltower.core.api.dto.HandoffListResponseDto
import com.aixion.controltower.core.api.dto.HandoffRecordDto
import com.aixion.controltower.core.api.dto.PairingCodeRedeemRequestDto
import com.aixion.controltower.core.api.dto.PairingCodeRedeemResponseDto
import com.aixion.controltower.core.api.dto.PendingRetryRequestDto
import com.aixion.controltower.core.api.dto.ProjectCreateDto
import com.aixion.controltower.core.api.dto.ProjectDto
import com.aixion.controltower.core.api.dto.RegisterRequestDto
import com.aixion.controltower.core.api.dto.RegistrationResponseDto
import com.aixion.controltower.core.api.dto.ResendVerificationRequestDto
import com.aixion.controltower.core.api.dto.RoleChoicesDto
import com.aixion.controltower.core.api.dto.RoleUpdateRequestDto
import com.aixion.controltower.core.api.dto.SessionDto
import com.aixion.controltower.core.api.dto.SessionRevokeResponseDto
import com.aixion.controltower.core.api.dto.TestRunDto
import com.aixion.controltower.core.api.dto.VerifyEmailRequestDto
import com.aixion.controltower.core.api.dto.VerifyEmailResponseDto
import com.aixion.controltower.core.api.dto.WorkOrderCreateDto
import com.aixion.controltower.core.api.dto.WorkOrderDto
import retrofit2.http.Body
import retrofit2.http.DELETE
import retrofit2.http.GET
import retrofit2.http.Header
import retrofit2.http.PATCH
import retrofit2.http.POST
import retrofit2.http.PUT
import retrofit2.http.Path
import retrofit2.http.Query

interface ControlTowerApi {
    @GET("health")
    suspend fun health(): Map<String, String>

    @POST("auth/register")
    suspend fun register(@Body payload: RegisterRequestDto): RegistrationResponseDto

    @POST("auth/verify-email")
    suspend fun verifyEmail(@Body payload: VerifyEmailRequestDto): VerifyEmailResponseDto

    @POST("auth/resend-verification")
    suspend fun resendVerification(@Body payload: ResendVerificationRequestDto): RegistrationResponseDto

    @POST("auth/login")
    suspend fun login(@Body payload: LoginRequestDto): AuthResponseDto

    @POST("auth/dev-bootstrap")
    suspend fun devBootstrap(
        @Header("X-Aixion-Dev-Bootstrap-Secret") bootstrapSecret: String
    ): AuthResponseDto

    @POST("auth/logout")
    suspend fun logout()

    @GET("auth/me")
    suspend fun me(): AuthUserDto

    @POST("notifications/devices")
    suspend fun registerNotificationDevice(@Body payload: DeviceRegistrationRequestDto): DeviceRegistrationDto

    @DELETE("notifications/devices/{deviceId}")
    suspend fun unregisterNotificationDevice(@Path("deviceId") deviceId: String)

    @GET("auth/account-deletion-info")
    suspend fun accountDeletionInfo(): AccountDeletionInfoDto

    @POST("auth/account-deletion-request")
    suspend fun requestAccountDeletion(@Body payload: AccountDeletionRequestDto): AccountDeletionResponseDto

    @GET("auth/roles")
    suspend fun listRoleChoices(): RoleChoicesDto

    @GET("auth/users")
    suspend fun listUsers(): List<AuthUserDto>

    @PATCH("auth/users/{userId}/role")
    suspend fun updateUserRole(@Path("userId") userId: String, @Body payload: RoleUpdateRequestDto): AuthUserDto

    @POST("auth/invites")
    suspend fun createInvite(@Body payload: InviteCreateRequestDto): InviteCreateResponseDto

    @GET("auth/invites")
    suspend fun listInvites(): List<InviteDto>

    @POST("auth/invites/{inviteId}/revoke")
    suspend fun revokeInvite(@Path("inviteId") inviteId: String): InviteDto

    @GET("auth/sessions")
    suspend fun listSessions(): List<SessionDto>

    @POST("auth/users/{userId}/sessions/revoke")
    suspend fun revokeUserSessions(@Path("userId") userId: String): SessionRevokeResponseDto

    @GET("projects")
    suspend fun listProjects(): List<ProjectDto>

    @POST("projects")
    suspend fun createProject(@Body payload: ProjectCreateDto): ProjectDto

    @GET("agents")
    suspend fun listExternalAgents(): List<ExternalAgentDto>

    @POST("agents")
    suspend fun createExternalAgent(@Body payload: AgentCreateRequestDto): AgentRegistrationResponseDto

    @GET("agents/{agentId}/credentials")
    suspend fun getExternalAgentCredentials(@Path("agentId") agentId: String): AgentCredentialStatusDto

    @POST("agents/{agentId}/token/rotate")
    suspend fun rotateExternalAgentToken(@Path("agentId") agentId: String): AgentRegistrationResponseDto

    @POST("agents/{agentId}/token/revoke")
    suspend fun revokeExternalAgentToken(@Path("agentId") agentId: String): ExternalAgentDto

    @POST("agents/pairing-codes/redeem")
    suspend fun redeemPairingCode(@Body payload: PairingCodeRedeemRequestDto): PairingCodeRedeemResponseDto

    @GET("handoffs")
    suspend fun listHandoffs(
        @Query("state") state: String? = null,
        @Query("limit") limit: Int = 20,
        @Query("offset") offset: Int = 0
    ): HandoffListResponseDto

    @GET("handoffs/{handoffId}")
    suspend fun getHandoff(@Path("handoffId") handoffId: String): HandoffRecordDto

    @GET("handoffs/{handoffId}/events")
    suspend fun listHandoffEvents(@Path("handoffId") handoffId: String): HandoffEventsResponseDto

    @POST("handoffs/{handoffId}/decision")
    suspend fun decideHandoff(
        @Path("handoffId") handoffId: String,
        @Body payload: HandoffDecisionRequestDto
    ): HandoffRecordDto

    @GET("discovery/proposals")
    suspend fun listDiscoveryProposals(
        @Query("status_filter") statusFilter: String? = null
    ): DiscoveryProposalListResponseDto

    @POST("discovery/proposals/{proposalId}/confirm")
    suspend fun confirmDiscoveryProposal(
        @Path("proposalId") proposalId: String
    ): DiscoveryProposalDecisionResponseDto

    @POST("discovery/proposals/{proposalId}/reject")
    suspend fun rejectDiscoveryProposal(
        @Path("proposalId") proposalId: String
    ): DiscoveryProposalDecisionResponseDto

    @GET("discovery/projects")
    suspend fun listDiscoveryProjects(): DiscoveryConfirmedProjectListResponseDto

    @GET("discovery/projects/{projectId}")
    suspend fun getDiscoveryProjectDetail(
        @Path("projectId") projectId: String
    ): DiscoveryProjectDetailDto

    @GET("ideas")
    suspend fun listIdeas(): List<IdeaDto>

    @POST("ideas")
    suspend fun createIdea(@Body payload: IdeaCreateDto): IdeaDto

    @GET("work-orders")
    suspend fun listWorkOrders(): List<WorkOrderDto>

    @POST("work-orders")
    suspend fun createWorkOrder(@Body payload: WorkOrderCreateDto): WorkOrderDto

    @GET("approvals")
    suspend fun listApprovals(): List<ApprovalRequestDto>

    @GET("approvals/history")
    suspend fun listApprovalHistory(@Query("limit") limit: Int = 50): ApprovalHistoryResponseDto

    @GET("approvals/{approvalId}")
    suspend fun getApproval(@Path("approvalId") approvalId: String): ApprovalRequestDto

    @POST("approvals/{approvalId}/decision")
    suspend fun decideApproval(@Path("approvalId") approvalId: String, @Body payload: DecisionRequestDto): ApprovalRequestDto

    @GET("test-runs")
    suspend fun listTestRuns(): List<TestRunDto>

    @GET("audit")
    suspend fun listAuditEvents(): List<AuditEventDto>

    @GET("connectors")
    suspend fun listConnectors(): List<ConnectorDto>

    @POST("connectors")
    suspend fun createConnector(@Body payload: ConnectorCreateDto): ConnectorDto

    @GET("connectors/templates")
    suspend fun listConnectorTemplates(): ConnectorTemplateListDto

    @GET("connectors/templates/{templateId}")
    suspend fun getConnectorTemplate(@Path("templateId") templateId: String): ConnectorTemplateDto

    @POST("connectors/{connectorId}/enable")
    suspend fun enableConnector(@Path("connectorId") connectorId: String): ConnectorDto

    @POST("connectors/{connectorId}/disable")
    suspend fun disableConnector(@Path("connectorId") connectorId: String): ConnectorDto

    @GET("connectors/{connectorId}/credentials")
    suspend fun getConnectorCredentials(@Path("connectorId") connectorId: String): ConnectorCredentialStatusDto

    @POST("connectors/{connectorId}/secret/issue")
    suspend fun issueConnectorSecret(@Path("connectorId") connectorId: String, @Body payload: ConnectorSecretRequestDto): ConnectorSecretIssueResponseDto

    @POST("connectors/{connectorId}/secret/rotate")
    suspend fun rotateConnectorSecret(@Path("connectorId") connectorId: String, @Body payload: ConnectorSecretRequestDto): ConnectorSecretIssueResponseDto

    @POST("connectors/{connectorId}/secret/revoke")
    suspend fun revokeConnectorSecret(@Path("connectorId") connectorId: String): ConnectorDto

    @GET("connectors/{connectorId}/schema-mapper")
    suspend fun getConnectorSchemaMapper(@Path("connectorId") connectorId: String): ConnectorSchemaMapperStatusDto

    @PUT("connectors/{connectorId}/schema-mapper")
    suspend fun updateConnectorSchemaMapper(@Path("connectorId") connectorId: String, @Body payload: ConnectorSchemaMapperDto): ConnectorSchemaMapperStatusDto

    @POST("connectors/{connectorId}/schema-mapper/preview")
    suspend fun previewConnectorSchemaMapper(
        @Path("connectorId") connectorId: String,
        @Body payload: ConnectorSchemaMapperPreviewRequestDto
    ): ConnectorSchemaMapperPreviewResponseDto

    @POST("connectors/{connectorId}/simulate")
    suspend fun simulateConnectorWebhook(
        @Path("connectorId") connectorId: String,
        @Body payload: ConnectorSimulationRequestDto
    ): ConnectorSimulationResponseDto

    @GET("mcp-gateway/pending-requests")
    suspend fun listMCPPendingRequests(
        @Query("project_id") projectId: String? = null,
        @Query("status") status: String? = null,
        @Query("approval_request_id") approvalRequestId: String? = null
    ): List<MCPPendingRequestDto>

    @GET("mcp-gateway/pending-requests/health")
    suspend fun getMCPPendingHealth(@Query("project_id") projectId: String? = null): MCPPendingHealthDto

    @GET("mcp-gateway/pending-requests/{pendingRequestId}")
    suspend fun getMCPPendingRequest(@Path("pendingRequestId") pendingRequestId: String): MCPPendingRequestDto

    @POST("mcp-gateway/pending-requests/{pendingRequestId}/retry")
    suspend fun retryMCPPendingRequest(@Path("pendingRequestId") pendingRequestId: String, @Body payload: PendingRetryRequestDto): MCPPendingRequestDto

    @POST("mcp-gateway/approvals/{approvalId}/resolve")
    suspend fun resolveMCPApproval(@Path("approvalId") approvalId: String): MCPGatewayDecisionDto
}
