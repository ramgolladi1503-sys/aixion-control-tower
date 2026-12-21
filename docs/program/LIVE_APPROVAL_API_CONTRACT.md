# Live Governed Approval API Contract (for Poket UI V2)

- **Branch:** `integ/poket-governed-approval-e2e`
- **Base commit:** `d4fae21890a2bc3ec2ca1d4d55b86625cd390baf`
- **Purpose:** Minimal, stable API contract shared between the P0/P1 Scope Harness + host-hook backend and the parallel Poket UI V2 workstream (`feat/poket-command-center-v2`). No UI-specific authorization logic is introduced.

## 1. Required Fields & Authoritative Sources

| Contract Concept | Field(s) | Authoritative Endpoint / Model | Notes |
|---|---|---|---|
| **Task ID** | `id` | `GET /agents/tasks/{task_id}` (`AgentTask`) | Immutable server-generated ID (`agent_task_*`). |
| **Host run / session ID** | `source_session_id`, `source_invocation_id` | `GET /approvals/{approval_id}` (`ApprovalRequest`) | Correlates paused host hook callback to mobile review. |
| **Approval request ID** | `id` | `GET /approvals`, `GET /approvals/{approval_id}` | Single-use decision binding (`approval_*`). |
| **Project & agent identity** | `project_id`, `external_agent_id`, `external_agent_name`, `source_provider` | `AgentTask` + `ApprovalRequest` | Cross-checked against authenticated caller and receipt. |
| **Requested action & targets** | `files[].path`, `files[].change_type`, `title`, `summary` | `ApprovalRequest` | Display-safe relative/virtual paths only (e.g. `codex://tool/...`). Never expose unrestricted host filesystem paths or secrets. |
| **Scope validation result** | `scope_governed`, `scope_contract_id`, `scope_contract_sha256` | `AgentTask` + `ApprovalRequest` | UI must distinguish: approval record exists, exact WO v2 hash verified, Scope Contract verified, host enforcement verified, and OS sandbox enforcement not yet verified. |
| **Diff or command details** | `files[].diff`, `files[].new_content` | `ApprovalRequest` | Bounded (`MAX_ARGUMENTS_BYTES=48 KiB`), redacted for secret patterns prior to creation. |
| **Approval status & expiration** | `status`, `expires_at`, `approved_payload_hash_version`, `review_fingerprint` | `ApprovalRequest` | `review_fingerprint` (`sha256:review-v1:...`) MUST be echoed on every approve/deny decision. |
| **Decision endpoint & auth** | `POST /approvals/{approval_id}/approve`, `POST /approvals/{approval_id}/deny` | Control Tower authenticated user session (Bearer token) | Body includes `{reason, review_fingerprint}`. Returns HTTP `409` on stale/duplicate/conflicting decisions. |
| **Resulting host execution status** | `GET /agents/tasks/{task_id}` (`status`) + `GET /agents/approvals/{approval_id}/decision` (`status`, `consumed`) | Control Tower backend | Host hook calls `POST /agents/approvals/{approval_id}/consume` atomically before emitting `allow`/`auto_approve`. |

## 2. Governed Task Dispatch Endpoint

- **Endpoint:** `POST /agents/tasks/from-dispatch`
- **Auth:** `require_external_agent` (Bearer token) + HMAC-SHA256 signed `DispatchReceiptV1` (`AIXION_DISPATCH_RECEIPT_KEYS_JSON`).
- **Verification:** Verifies signature, keyring `key_id`, clock skew (`<=60s`), expiry, `approval_hash_version == "v2"`, and authoritative persisted `ApprovalRequest` match (`id`, `APPROVED`, non-expired, `project_id`, `work_order_id`, `approved_payload_hash`, `scope_contract_id`, `scope_contract_sha256`, `repository`, `source_agent_id`).
- **Idempotency:** Atomic DB uniqueness on `dispatch_provenance(idempotency_key)`. Identical replay returns existing task (`200`); conflicting receipt returns `409`.

## 3. UI Display & Safety Rules

- Do **not** auto-approve on backgrounding, network loss, or stale state.
- Do **not** display raw secrets, signing keys, or unrestricted local host paths.
- Show explicit security-tier badges distinguishing:
  1. `Approval record exists`
  2. `Exact work-order authorization verified (v2)`
  3. `Scope Contract verified (SHA-256)`
  4. `Host hook enforcement verified` (only when live host evidence exists)
  5. `OS sandbox enforcement: NOT YET VERIFIED`
