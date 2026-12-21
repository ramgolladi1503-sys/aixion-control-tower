# Android Screen & Backend API Inventory (B00 Reconciliation)

## 1. Existing Android Screens (`mobile/android/.../feature/`)

| Screen | Status | Design Theme | Notes |
|---|---|---|---|
| `HomeScreen.kt` | `VERIFIED` (emulator) | Forged Dark (`cc4b9a1`) | Live sync pill, pending count hero, active request card |
| `ApprovalInboxScreen.kt` | `VERIFIED` (emulator) | Forged Dark (`cc4b9a1`) | Real backend queue, zero mock fallback |
| `ApprovalDetailScreen.kt` | `VERIFIED` (emulator) | Forged Dark (`cc4b9a1`) | `codex://tool/...` JSON args, 5-tier `GovernanceVerificationPanel`, `PG-14` `review_fingerprint` gate, `409` stale guard |
| `DiffViewerScreen.kt` | `VERIFIED` (emulator) | Forged Dark (`cc4b9a1`) | Monospace diff view |
| `AuthScreen.kt` | `VERIFIED` (emulator) | Forged Dark (`cc4b9a1`) | `DevSessionBootstrap` (debug + loopback + secret only) |
| `WorkOrdersScreen.kt` | `PARTIAL` | Forged Dark (`cc4b9a1`) | Shows backend `WorkOrder` records; does not yet show `agile_work_orders` 8-state pipeline |
| `AgentAccessScreen.kt` | `IMPLEMENTED_UNPROVEN` | Forged Dark (`cc4b9a1`) | Token/agent management UI |
| `AgentTasksScreen.kt` | `IMPLEMENTED_UNPROVEN` | Forged Dark (`cc4b9a1`) | Task list |
| `AgentRunsScreen.kt` | `IMPLEMENTED_UNPROVEN` | Forged Dark (`cc4b9a1`) | Run history |
| `AuditTrailScreen.kt` | `IMPLEMENTED_UNPROVEN` | Forged Dark (`cc4b9a1`) | Audit events |
| `CommandChatScreen.kt`, `ConnectorsScreen.kt`, `MCPQueueScreen.kt`, `ProjectsScreen.kt`, `RuntimeReadinessScreen.kt`, `TestRunsScreen.kt` | `IMPLEMENTED_UNPROVEN` | Forged Dark (`cc4b9a1`) | Present in repo; not all exercised live on emulator |

*(V3 redesign prototype exists strictly in isolated branch `design/poket-command-center-v3` @ `3cb220b` — unmerged.)*

## 2. Core Verified Backend APIs (`backend/app/`)

- `POST /auth/dev-bootstrap`, `GET /auth/me`, `POST /auth/logout` (`VERIFIED`)
- `GET /projects`, `POST /projects` (`VERIFIED`)
- `GET /agents`, `POST /agents`, `POST /agents/{id}/token/rotate`, `POST /agents/{id}/token/revoke` (`VERIFIED`)
- `POST /agents/approvals`, `GET /agents/approvals/{id}/decision`, `POST /agents/approvals/{id}/consume` (`VERIFIED` via `X-Aixion-Agent-Id` + `X-Aixion-Agent-Token`)
- `GET /approvals`, `GET /approvals/{id}`, `POST /approvals/{id}/approve`, `POST /approvals/{id}/deny` (`VERIFIED` — requires `DecisionCreate` with `review_fingerprint`)
- `POST /agents/tasks/from-dispatch` (`VERIFIED_TEST` — immutable 12-site binding + dispatch provenance)
- `GET /health` (`VERIFIED`)
