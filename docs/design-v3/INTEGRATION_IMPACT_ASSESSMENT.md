# Poket V3 — Integration Impact Assessment

**Status:** **`DESIGN_PREVIEW_ONLY` — Zero production Android, backend, or soak files modified.**

## 1. Backend API Impact

| V3 Feature | Existing Endpoint | Change Needed |
|---|---|---|
| Home Approvals Count & Detail | `GET /approvals`, `GET /approvals/{id}`, `POST /approvals/{id}/approve\|deny` | **None** — fully supported today |
| Agents Tab | `GET /agents` | **None** — basic list exists; optional future field for CLI auth status |
| Work Orders 8-State Pipeline | `GET /work-orders` | **Small read-only addition (future):** expose `agile_work_orders` & `agile_transitions` summary from Coordinator SQLite/Postgres |
| Activity Tab | `GET /audit-events` | **None** — chronological audit stream exists today |
| Governance Verification Panel | `ApprovalDetail` payload | **Already implemented** in `feat/poket-forged-ui-recovery-v1` |

## 2. Android Code Impact (When Approved for Implementation)

- **No backend schema changes required** for Phase 1 UI rollout (Home, Approvals, Agents, Activity).
- **Bottom navigation update:** Expand 4 tabs (`Home / Approvals / Connect / Account`) → 5 tabs (`Home / Approvals / Agents / Work Orders / Activity`), moving `Connect` & `Account` into a compact top-right sheet on `Home` (preserving all existing deep links and unit tests!).
- **Reuse existing ViewModels & Repositories:** `HomeViewModel`, `ApprovalsViewModel`, `WorkOrdersViewModel`, `AgentAccessViewModel`, `AuditTrailViewModel` — zero mock fallbacks.
- **Estimated effort:** ~1–2 focused sessions after the 4-hour soak completes and founder approves the V3 previews.

## 3. Explicit Non-Goals (Preserved)

- No changes to `PG-12/13/14`, `review_fingerprint`, `UNCLASSIFIED_TASK_DENIED`, or Codex hook protocol.
- No fake/simulated live agent states when backend is disconnected.
- No automatic merge, deployment, or unattended agent execution controls.
