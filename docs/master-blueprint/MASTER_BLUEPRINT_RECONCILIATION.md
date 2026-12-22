# Poket Master Blueprint — Baseline Reconciliation & Execution Program

**Date:** 2026-12-23 (IST)  
**Reconciliation Branch:** `integ/b04-v4-remote`  
**Governance:** `docs/build-scope.json` remains at `active: "B04"` (no auto-promotion, no merge to `main`, no DNS/production changes).

## 1. Live Git Worktrees & Branches Verified

| Branch | Worktree | HEAD SHA | Status |
|---|---|---|---|
| `integ/b04-v4-remote` | `/Users/madhuram/AixionLab/poket-b04-integ-wt` | `dfdbd7deb8d4cedb1ad4060846d811d9fb5f4a58` | Clean; public `GET /health` → **`HTTP 200`** |
| `feat/poket-bridge-installer-v1` | `/Users/madhuram/AixionLab/poket-bridge-wt` | `bfaf5a0123583762bc1b8ee8aaf35446c4054916` | Clean; dev `.pkg` `16K` verified at `/tmp/poket_bridge_dist/` |
| `feat/poket-colorful-minimalism-ui` | `/Users/madhuram/AixionLab/poket-cm-ui-wt` | `3f8d677ac1a7e407fc3bac5ef66fbcfc62596dd0` | Clean; APK `12M` built (`51/208/0` unit tests) |
| `feat/poket-b03-desktop-companion` | `/Users/madhuram/AixionLab/poket-b01-wt` | `91fbd2c` | Preserved B03 baseline |
| `feat/poket-v4-ux-completion` | `/Users/madhuram/AixionLab/poket-v4-wt` | `71c2015` | Preserved V4 UX baseline |
| `feat/poket-android-hardening-v1` | `/Users/madhuram/AixionLab/poket-ma-ct` | `f99e0c3` | Preserved hardening baseline |
| `audit/poket-b00-reconciliation` | `/Users/madhuram/AixionLab/poket-b00-wt` | `85b4cbc` | Preserved B00 audit |

- **Current Pixel USB state:** `adb devices -l` returned empty (Pixel disconnected; on-device Colorful Minimalism inspection awaits reconnection).

## 2. Master Blueprint Capability Matrix

| Capability | Classification | Verifiable Evidence / Gap |
|---|---|---|
| Remote HTTPS control plane (`aixioncontroltower.aixionlab.com`) | **`VERIFIED_IMPLEMENTED`** | Live `GET /health 200`, Cloudflare Tunnel `poket-mac` (4/4 QUIC edges), 0 inbound ports |
| Cellular foreground approval (Antigravity APPROVE + Codex DENY) | **`VERIFIED_IMPLEMENTED`** | `B04_CELLULAR_ACCEPTANCE_REPORT.md` (`approval_84b254df2e15`, `approval_e871a697b5a9`) |
| FCM HTTP v1 background & lock-screen push + deep-link + resume | **`VERIFIED_IMPLEMENTED`** | `b04_fcm_live_acceptance.json` (`poket-control-tower`, `approval_899ae7b1802f`, `27.3 s` round-trip) |
| Approval security invariants (fingerprints, expiry, replay `409`, audit) | **`VERIFIED_IMPLEMENTED`** | Real PostgreSQL suite **`81/81 passed`**, live `401`/`409` checks |
| Login UX error differentiation (`AuthFailure.kt`) | **`VERIFIED_IMPLEMENTED`** | On-device `pixel_session_expired.png` + founder verified `Incorrect email or password.` |
| Customer pairing backend (`/agents/pairing-codes`, `redeem`, `status`, `revoke`) | **`IMPLEMENTED_UNVERIFIED`** | SQLite table + `3/3` unit/security tests + `64/64` regression; **gap:** PostgreSQL adapter + Android Connect UI + live phone redemption |
| Headless Poket Bridge (`bridge/poket_bridge.py`, unsigned `.pkg`, `web/index.html`) | **`PROTOTYPE`** | `7/7` tests + unsigned dev `.pkg` (`16K`); **gap:** Apple signing/notarization, clean-Mac test, Windows `.exe`, `docs/build-scope.json` root |
| Android Colorful Minimalism redesign (`feat/poket-colorful-minimalism-ui`) | **`IMPLEMENTED_UNVERIFIED`** | `51/208/0` unit tests + APK built; **gap:** real Pixel folded/unfolded inspection + screenshots |
| Existing GitHub worker helpers (`github_runner.py`, `agent_worker_github_*.py`) | **`IMPLEMENTED_UNVERIFIED`** | Branch/file/PR helpers exist in `backend/app/`; **gap:** full GitHub App OAuth/webhook idempotency/Actions status integration |
| Shared project context packet (Objectives, Requirements, ADRs, Evidence) | **`PLANNED`** | `Project`, `Idea`, `WorkOrder`, `TestRun` models exist; versioned cross-provider context packet not yet built |
| Delivery lifecycle (`Backlog → Ready → Assigned → Dev → Review/CI → QA → UAT → Done`) | **`PLANNED`** | State machine & rework routing not yet implemented as a unified governed workflow |
| Single-provider full story delivery (with self-verification label) | **`PLANNED`** | Gated behind GitHub App MVP + context packet + lifecycle transitions |
| Multi-provider delivery (`Claude → Antigravity → Codex → Claude QA`) | **`PLANNED`** | Gated behind single-provider delivery + handoff packet |
| Multi-pod / multi-repo autonomous scheduling | **`BLOCKED`** | Explicitly deferred until smaller workflows pass |
| Signed/notarized macOS `.pkg` & Windows `.exe` public distribution | **`BLOCKED`** | Requires Apple Developer ID cert (`productsign`/`notarytool`) and Windows code-signing cert |

## 3. Architecture Decision Register (ADR)

| ID | Decision | Status | Rationale |
|---|---|---|---|
| **ADR-001** | Keep Spaceship registrar + Cloudflare Free Tunnel `poket-mac` (`aixioncontroltower.aixionlab.com`) | Accepted | ISP CGNAT (`AS55836`) blocks inbound ports; $0/mo, verified live over cellular |
| **ADR-002** | Firebase Cloud Messaging HTTP v1 (Spark free plan) is transport-only, never approval authority | Accepted | Generic `data`-only payloads; backend remains sole decision authority |
| **ADR-003** | Fail-closed hooks require `0600` `--config` JSON with explicit `legacy_mode` or frozen `ScopeContract` | Accepted | Prevents untrusted env vars from bypassing authorization (`81/81` PG tests green) |
| **ADR-004** | Dedicated `agent_pairing_codes` table stores only `SHA-256(code)` and ephemeral in-memory token handoff | Accepted | Survives `store.persist()` table rewrites; zero plaintext secrets on disk |
| **ADR-005** | Do not add `bridge/` to `docs/build-scope.json` or merge UI/Bridge branches without explicit founder approval | Open Gate | Preserves strict milestone scope governance |

## 4. Prioritized Execution Backlog (Next Slices)

1. **Gap Closure A — Pixel Colorful Minimalism Inspection:** Reconnect Pixel → install FCM-enabled Colorful Minimalism APK → capture folded/unfolded screenshots (Login, Home, Approvals, Approval Detail scroll + sticky Approve/Deny).
2. **Gap Closure B — Android Connect Pairing UI + PG Adapter:** Wire `ConnectorsScreen.kt` to `POST /agents/pairing-codes/redeem` & `POST /agents/{agent_id}/token/revoke`; add PostgreSQL migration/repository for `agent_pairing_codes`.
3. **Step 4 — GitHub App MVP:** Reuse `github_runner.py` / `agent_worker_github_*.py`; add repo-to-project mapping, webhook HMAC signature verification + idempotency ledger, and Actions check status sync (least-privilege permissions; no auto-merge).
4. **Step 5 — Versioned Project Context Packet:** Build deterministic JSON packet aggregating `Project`, `Objective`, `Requirement`, `ADR`, `WorkOrder`, `TestRun`, and `Defect` references for Codex/Antigravity/Claude handoffs.
5. **Step 6 — Governed Delivery Lifecycle:** Explicit state transitions `Backlog → Ready → Assigned → Development → Code Review/CI → QA → UAT → Done` with defect/rework routing and separate release-authorization gate.
6. **Steps 7–8 — Single-Provider & Multi-Provider Story Pilots:** Execute one real story end-to-end with one provider (self-verification labeled), then `Claude → Antigravity → Codex → Claude QA`.
7. **Step 9 — Multi-Pod Expansion:** Design only after Steps 7–8 pass with traceable GitHub artifacts and independent QA.
