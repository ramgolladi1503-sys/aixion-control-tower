# B00–B09 Evidence Matrix

> Status definitions: `VERIFIED` | `PARTIAL` | `UNVERIFIED` | `NOT IMPLEMENTED` | `BLOCKED`  
> Evidence types clearly separated: **Local Test** | **Emulator** | **Real Provider Session** | **Physical Device** | **Cellular**

| Gate | Requirement Summary (`docs/BUILD_PLAN.md`) | Status | Evidence Type(s) Present | Gaps / Missing Exit Evidence |
|---|---|---|---|---|
| **B00** | Reconcile `main`, PR #208, donor snapshot `5428d13`, record baseline & rollback | **VERIFIED** | Local (`docs/evidence/B00/integration-001.json`, `docs/b00-reconciliation/*`) | Owner review of this updated reconciliation snapshot pending |
| **B01** | Codex permission hook replay, hash, session, expired lease, denial, restart (isolated SQLite) | **PARTIAL** | Local (`54/54` pytest incl. `test_sqlite_codex_permission_restart.py`, `FI-01..09` `9/9`, `SEC-01..07` `7/7`) | Bound-claim interactive native `codex` TUI shell session replay not yet separately signed off by independent reviewer |
| **B02** | USB Android debug build loop (approve → deny → approve) on real Codex + Antigravity | **BLOCKED** | Emulator verified (`approval_1b9211739ded` allow, `approval_777bb9155253` deny) | **No physical Android handset attached** (`adb devices -l` empty); real Antigravity USB loop pending |
| **B03** | Desktop minimal companion racing laptop vs phone in both orders | **NOT IMPLEMENTED** | Server-side race verified (`FI-03`: `[200, 409]`) | No desktop companion UI built yet |
| **B04** | Private HTTPS + FCM background alerts over cellular (10 prompts/provider) | **BLOCKED** | Local loopback HTTP + emulator only | Requires private VPN/TLS HTTPS route (WireGuard / Tailscale eligibility) + eligible FCM + physical handset on cellular |
| **B05** | Provider capability reporting, denial feedback receipt & recovery (incl. Claude Code) | **PARTIAL** | Real Codex hook (`DENIED`), real Claude Code review (`APPROVED` w/ context, `44.77s`) | Live denial-with-feedback receipt (`PG-11`) & interactive session steering not yet verified across providers |
| **B06** | Structured tasks, dependencies, cycle rejection, mobile board | **PARTIAL** | Local prototype (`scripts/agile_team_orchestrator.py` SQLite 8-state machine + illegal-skip/retry guards) | Not yet integrated into Control Tower backend API or Android `WorkOrdersScreen` with cycle-rejection DB transactions |
| **B07** | Scoped worktrees, conflict warnings, artifact handoff | **PARTIAL** | Local (`WO-AGILE-001` isolated sandbox branch `feat/task-priority` @ `51f1a69` + diff SHA-256) | Overlap conflict detection & automated cross-provider transfer receipts not yet implemented |
| **B08** | Independent review, scope-change invalidation, evidence history | **PARTIAL** | Real Codex → Claude Code → `pytest` → Poket Approve (`WO-AGILE-001` `10/10`) | Scope-change recursive review invalidation & automated `Agent OS` → Control Tower UI surfacing incomplete |
| **B09** | 100 real cellular prompts across 3 verified providers & 2 projects | **BLOCKED** | None (depends on `B02–B08`) | Blocked by `B02`, `B04`, `B05`, and physical device availability |
