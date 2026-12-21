# Poket Command Center V3 — Design Architecture & Navigation Map

**Branch:** `design/poket-command-center-v3` (base `b281edf47f2d911f190bd925919de672ff6e8634`)  
**Status:** **`DESIGN_PREVIEW_ONLY — NOT INTEGRATED, AWAITING FOUNDER REVIEW`**

## 1. Screen Inventory & Navigation Architecture

5-tab bottom navigation tuned for one-handed Android thumb reach (`48dp` minimum touch targets, `56dp`–`64dp` bar height, `412×915` / `390×844` baseline):

| Tab | Screen | Primary Operational Question | Key Existing Screen / API Reused |
|---|---|---|---|
| **1. Home** | Command Center | *"What needs my attention right now?"* | `HomeScreen.kt`, `GET /projects`, `GET /approvals`, `agile_work_orders` summary |
| **2. Approvals** | Inbox + Detail + Diff | *"What exact action is paused, and is it safe?"* | `ApprovalInboxScreen.kt`, `ApprovalDetailScreen.kt`, `DiffViewerScreen.kt`, `POST /approvals/{id}/approve\|deny` |
| **3. Agents** | Agent Roster + Detail | *"Which agents are connected, blocked, or idle?"* | `AgentAccessScreen.kt`, `AgentTasksScreen.kt`, `AgentRunsScreen.kt`, `GET /agents` |
| **4. Work Orders** | Agile Pipeline | *"Where is every work order, and what is blocking it?"* | `WorkOrdersScreen.kt`, `GET /work-orders`, `agile_work_orders` / `agile_transitions` |
| **5. Activity** | Chronological Audit | *"What actually happened and when?"* | `AuditTrailScreen.kt`, `GET /audit-events` |

Secondary screens kept reachable from overflow/context links (no bottom-nav bloat):
- `Account` / Session / Connection Diagnostics (`AuthScreen`, `RuntimeReadinessScreen`)
- `Connect` / Connectors (`ConnectorsScreen`, `MCPQueueScreen`)

## 2. Information Hierarchy (No Decorative Dashboards)

- **Above the fold on Home:**
  1. Single compact sync/auth pill (`Synced` / `Offline` / `401`).
  2. Primary action hero (`N approvals require review`) — one tap to Approvals.
  3. **Active Work Order strip** showing exact 8-state Agile stage (`CREATED → ... → COMPLETED`) — never fake progress bars.
  4. **Blocked / Attention strip** (shown only when `blocked > 0`, hidden when clean).
  5. **Agent Pulse row** (`Codex`, `Claude Code`, `Antigravity` with real capability/auth state).
- **Approval Detail Safety Gate:**
  - Exact `review_fingerprint` bound, `codex://tool/...` monospace payload or unified diff, `Expires in ...` live countdown, 5-tier `GovernanceVerificationPanel`, mandatory `"I reviewed the exact tool name and arguments above."` checkbox before enabling **`Approve request`**, and clear **`Reject`** outline button always accessible.
  - Distinct explicit states: **`PENDING_REVIEW`**, **`APPROVED`**, **`DENIED`**, **`EXPIRED`**, **`STALE_409`** (`"This approval changed after it was opened. No decision was sent."`).

## 3. Accessibility & Android Ergonomics

- Minimum `48dp` interactive touch targets on all buttons, checkboxes, chips, and tab items.
- WCAG AA contrast (`>= 4.5:1` body/muted/disabled, `>= 7.0:1` primary headings) matching `TowerPaletteContrastTest`.
- Every status color paired with text label + icon (never color alone).
- Support `fontScale` up to `1.3x` without clipping CTA labels.
- Landscape rotation verified safe (`Decision Gate` scrolls or collapses cleanly).
