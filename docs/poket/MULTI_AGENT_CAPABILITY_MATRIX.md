# Poket Multi-Agent Capability Matrix

**Date:** 2026-12-21  
**Baseline Control Tower Commit:** `602cadd71963a4c31b7bcf8264bab84161797baf` (`feat/poket-command-center-v2`, clean clone at `/Users/madhuram/AixionLab/poket-ma-ct`)  
**Baseline Agent OS Commit:** `9de4bdeb868afedefc53e31fc48217a4443e3ea6` (`integ/scope-harness-p0p1` at `/Users/madhuram/AixionLab/aixion-agent-os`)

> Legend: `VERIFIED_LIVE` | `VERIFIED_TEST` | `IMPLEMENTED_UNPROVEN` | `PARTIAL` | `UNSUPPORTED` | `UNKNOWN`

## 1. Installed Agent CLIs & Host Interfaces

| Provider | Installed Path | Version | Auth Status | Non-Interactive Execution | External Pause / Resume for Approval | Status |
|---|---|---|---|---|---|---|
| **Codex CLI** | `/usr/local/bin/codex` | `codex-cli 0.167.0` | Logged in using ChatGPT | `codex exec [OPTIONS] [PROMPT]` (supports `resume`, `fork`, `review`) | `PermissionRequest` hook (`integrations/codex/aixion_permission_request_hook.py`) synchronously pauses the host request, polls Control Tower, consumes single-use decision, returns `allow`/`deny`. Direct hook invocation verified live with Android emulator taps; native `codex` interactive TUI pause/resume remains separate from hook-subprocess tests. | `PARTIAL` (hook live, interactive TUI pause unproven in this run) |
| **Claude Code CLI** | `/Users/madhuram/.local/bin/claude` | `2.1.221 (Claude Code)` | Logged in (`claude.ai`, Pro subscription) | `claude -p / --print` | Supports `PreToolUse`, `PostToolUse`, `SessionStart` hooks in `~/.claude/settings.json`. No Aixion Control Tower Claude adapter exists yet in `aixion-agent-os/adapters/` or `poket-ma-ct/integrations/`. | `IMPLEMENTED_UNPROVEN` (CLI auth verified; Aixion adapter to be added) |
| **Antigravity CLI (`agy`)** | `/Users/madhuram/.local/bin/agy` | `1.5.30` | Local session available | `agy -p / --print`, `--output-format stream-json`, `--json-schema`, `--resume` | `PreToolUse` hook (`integrations/antigravity/aixion_pre_tool_hook.py`) exists and implements fail-closed `auto_approve`/`deny` + heartbeat lease. Live host pause/resume across `agy` CLI subprocess is not yet proven in this program. | `IMPLEMENTED_UNPROVEN` |

## 2. Repository Capabilities

| Subsystem | Location | Key Capabilities Verified | Status |
|---|---|---|---|
| **Control Tower Work Orders & Persistence** | `backend/app/models.py`, `backend/app/work_order_repository.py` | Transactional SQLite/Postgres `WorkOrder` + matching `AuditEvent` creation with project/workspace scope checks. | `VERIFIED_TEST` |
| **AgentTask & Immutable Scope Binding** | `backend/app/agent_task_models.py`, `backend/app/agent_task_repository.py`, `backend/app/dispatch_receipt.py` | Immutable 12-site `assert_agent_task_scope_binding_immutable()`, HMAC-SHA256 dispatch receipts, `POST /agents/tasks/from-dispatch` with authoritative approval check. | `VERIFIED_TEST` |
| **Approval Decisions & Review Fingerprint** | `backend/app/approval_decisions.py`, `backend/app/approval_integrity.py`, `backend/app/approval_lifecycle.py` | Single-use decision consumption, expiry enforcement, `review_fingerprint` binding (`PG-14`), HTTP `409` on stale/changed approval. | `VERIFIED_LIVE` |
| **Dev Session Bootstrap** | `backend/app/auth_routes.py`, `mobile/android/.../DevSessionBootstrap.kt` | Loopback + `AIXION_ENV=local` + caller secret `X-Aixion-Dev-Bootstrap-Secret` + automatic `workspace_dev_emulator` creation (`602cadd7`). | `VERIFIED_LIVE` |
| **Codex `PermissionRequest` Hook** | `integrations/codex/aixion_permission_request_hook.py` | Fails closed on error/timeout/mismatch; verified live against `127.0.0.1:8000` + Android 15 emulator tap (`allow` & `deny`). | `VERIFIED_LIVE` |
| **Antigravity `PreToolUse` Hook** | `integrations/antigravity/aixion_pre_tool_hook.py` | Unit-tested fail-closed gate with heartbeat lease and 6-field scope binding (`integrations/scope_contract_guard.py`). Not live-verified in this pass. | `VERIFIED_TEST` |
| **Claude Code Adapter** | *None in baseline* | Missing from `aixion-agent-os/adapters/` and `poket-ma-ct/integrations/`. Will be added minimally as an independent read-only diff reviewer adapter for Phase D. | `UNSUPPORTED` (baseline) → targeted in Phase B/D |
| **Agent OS Supervisor & Scope Harness** | `aixion-agent-os/supervisor/` (`dispatcher.py`, `scope_harness.py`, `reconciliation.py`, `evidence_contract.py`) | Frozen Scope Contract, v2 approval payload hashing, SQLite durable run state, 71/71 passing unit tests. | `VERIFIED_TEST` |
| **Control Tower Bridge** | `aixion-agent-os/adapters/control_tower_bridge.py` | JSONL telemetry append (`orchestration/control_tower_telemetry.jsonl`) — append-only local event log, not an HTTP task orchestrator. | `PARTIAL` |
| **Poket Android UI V2** | `mobile/android/.../feature/` (`HomeScreen`, `ApprovalInboxScreen`, `ApprovalDetailScreen`, `WorkOrdersScreen`, `AgentTasksScreen`, `AgentRunsScreen`, `TestRunsScreen`, `DiffViewerScreen`, `AuditTrailScreen`) | Direct Command Center launch, live `ApprovalDetailScreen` with 5-tier `GovernanceVerificationPanel`, live `PG-14` expired/stale guard, real tap Approve/Deny. `WorkOrdersScreen` displays real backend work orders with no mock fallback. | `VERIFIED_LIVE` (Approvals) / `IMPLEMENTED_UNPROVEN` (Full Agile pipeline display) |
| **Interactive Codex TUI Pause/Resume** | `codex` CLI (`0.167.0`) | Direct hook subprocess verified; full interactive TUI keystroke pause/resume not run in this session. | `UNKNOWN` |
| **Physical Android Handset** | N/A | Emulator `aixion_arm64_api35` (`emulator-5554`) verified; real handset remains `PHYSICAL_DEVICE_PENDING`. | `UNSUPPORTED` (no handset attached) |
| **OS-Level Sandbox Containment** | N/A | Mobile approval buttons and Python hook checks do not constitute kernel/OS-level filesystem sandboxing for arbitrary shell commands. | `UNSUPPORTED` |

## 3. Smallest Safe Integration Path

1. Keep existing Control Tower backend (`127.0.0.1:8000`) and Poket Android UI V2 (`602cadd7`) completely intact — do not rewrite or introduce a second approval system.
2. Add a thin, durable SQLite-backed **Agile Team Coordinator** (`scripts/agile_team_orchestrator.py`) that enforces the exact 8-state happy-path lifecycle (`CREATED → PLANNED → ASSIGNED → RUNNING → REVIEW → QA → FOUNDER_APPROVAL → COMPLETED`) plus `FAILED`, `BLOCKED`, `DENIED`, `CANCELLED` and persists every transition, artifact hash, review finding, QA result, and Control Tower correlation ID.
3. Add a disposable sandbox repository (`/Users/madhuram/AixionLab/pilots/poket-agile-sandbox`) implementing **Example A**: add a validated `priority` field (`low`, `medium`, `high`, `critical`) with API tests and documentation to a minimal FastAPI task service.
4. Execute **real `codex exec`** as Developer, **real `claude -p`** as independent Reviewer, **real `pytest`** as QA, and **real Control Tower + Android 15 emulator tap** for final Founder Approval (`allow`) and separate Denial (`deny`) gates.
