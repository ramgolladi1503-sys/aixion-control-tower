# Poket PK-12 — Prioritized Critical Path to the Approved Product Goal

**Date:** 2026-12-24 (IST)  
**Source of Truth:** [PK12_APPROVED_SCOPE_TO_IMPLEMENTATION_GAP_REPORT.md](PK12_APPROVED_SCOPE_TO_IMPLEMENTATION_GAP_REPORT.md) + [pk12_scope_traceability.json](pk12_scope_traceability.json).  
**Constraint:** `$0` spend, all repos private, no merges to `main`/`integ/b04-v4-remote`, no DNS or live B04 changes without explicit founder approval.

---

## Track A — Usable Poket Remote-Control Product (Immediate Priority)

*Goal: One coherent, installable Mac Bridge ↔ secure Cloudflare HTTPS relay (`aixioncontroltower.aixionlab.com`) ↔ Android Poket app delivering real Antigravity & Codex approvals over cellular with FCM push, QR pairing, timeout fail-closed, and reliable recovery.*

| Order | Milestone | Why on Critical Path | Already Available (Branch) | Exact Missing Work | Measurable End-to-End Acceptance | Owner Gate |
|---:|---|---|---|---|---|---|
| **A1** | **Unify Remote B04 + Pairing + Projects + Handoffs on One Isolated Acceptance Build** *(RECOMMENDED NEXT MILESTONE)* | B04 remote HTTPS/cellular/FCM is **already proven** on `integ/b04-v4-remote`, and pairing/QR/handoffs/discovery/timeout fail-closed are **already proven** locally on `feat/poket-delivery-slice-v1` — but they have never been exercised **together over real cellular + FCM**! | `integ/b04-v4-remote` (`5f8eb6e`) is already an ancestor of `feat/poket-delivery-slice-v1` (`d44f7f9`) | Build one FCM-enabled APK targeting an isolated remote staging endpoint (or founder-approved B04 maintenance window); run full cellular round-trip: QR pair → Antigravity FCM lock-screen Approve → Codex `PermissionRequest` timeout `EXPIRED`/`deny` → Projects overview → revoke `401` | Fresh cellular Pixel session (0 `adb reverse`, Wi-Fi off) completes QR pair + FCM lock-screen Approve + Codex timeout fail-closed + revoke `401` with audit proof | Founder approval before touching live B04 `8000` / DNS |
| **A2** | **PostgreSQL Verification & Parity** | Production persistence requires real PostgreSQL, not SQLite only (`POSTGRES_NOT_EXECUTED_ENVIRONMENT_BLOCKED`) | PG migrations & repos exist in `backend/app/postgres_*.py`; `81/81` passed earlier on B04 | Start local disposable PostgreSQL 16+ instance, set `AIXION_TEST_POSTGRES_DSN`, run full PG suite incl. `agent_pairing_codes` + `test_postgres_codex_installed_hook.py` | `0 failed, 0 errors` on PG-only suites against real PostgreSQL | Local install/start of disposable PG only (`$0`) |
| **A3** | **Integrate Colorful Minimalism UI + Headless Bridge Dev Package** | Customers need the polished V4/CM Android UI and one-step Mac Bridge install (no manual Python/env setup) | `feat/poket-colorful-minimalism-ui` (`f4dda59`), `feat/poket-bridge-installer-v1` (`bfaf5a0`) | Rebase/cherry-pick into a dedicated integration branch; run clean-Mac unsigned `.pkg` install → browser QR pair → real approval → uninstall test; capture folded/unfolded Pixel screenshots | Clean user installs Bridge `.pkg`, scans QR on Pixel, receives approval, uninstalls cleanly preserving original configs | Founder amendment to `docs/build-scope.json` for `bridge/` root |

---

## Track B — Complete Approved AI Workforce Control Tower

*Goal: Versioned objectives, GitHub App repository governance, governed story/defect lifecycle, single-provider then multi-provider delivery (incl. Claude), desktop dashboard, multi-pod scale, and signed installers.*

| Order | Milestone | Why on Critical Path | Already Available | Exact Missing Work | Acceptance Scenario | Owner Gate |
|---:|---|---|---|---|---|---|
| **B1** | **Unblock PK-08 Private Hosted CI** | Single-provider delivery (SC-18) requires genuinely passing CI on exact PR head SHA | Stage D webhooks, `TaskContextPacket`, `context_adapter.py`, `poket-sandbox-test` | Resolve GitHub Actions quota/billing (or approve isolated zero-cost CI alternative) | Supervised provider edits sandbox PR #1 → Actions passes on exact SHA → SHA-bound human decision (`DONE != RELEASED`) | Founder billing / runner policy decision |
| **B2** | **Claude / Claude Code Provider Adapter** | Multi-provider workflow (`Claude → Antigravity → Codex → Claude QA`) requires a verified Claude adapter | `HandoffEnvelope` + pixel Accept/Reject (PK-09A..C) | Implement & probe real Claude hook/CLI contract with fail-closed boundaries | Genuine `Claude` ↔ `Codex` governed handoff stopping at `HUMAN_REVIEW_PENDING` | Explicit authorization to probe installed Claude CLI |
| **B3** | **Desktop Web Dashboard & Portfolio/Kanban UI** | Blueprint PK-10/PK-11 desktop surface on shared backend APIs | Deferred by design | Build read-only React/TypeScript dashboard consuming authoritative `/projects`, `/discovery/*`, `/handoffs`, `/approvals` | Real data rendered with zero fake metrics; RBAC + workspace isolation verified | Founder greenlight after Track A + B1 |
| **B4** | **Signed Public Installers & Multi-Pod Scale** | Public distribution & 4-pod workforce scheduling | Unsigned dev `.pkg` prototype | Apple Developer ID signing/notarization, Windows `.exe` signing, scheduler/budget controls | Notarized macOS `.pkg` installs cleanly with Gatekeeper; 4-pod pilot completes with rollback proof | Paid certs + release governance approval |

---

## Recommended Single Next Milestone: **A1 — Unified Cellular + FCM Acceptance of Current Delivery Branch**

**Why A1 is the highest-leverage next step (not another micro-audit):**
- We should **NOT** rebuild remote connectivity (B04 already proved Cloudflare Tunnel + cellular + FCM).
- We should **NOT** keep adding isolated discovery tweaks before proving the **integrated** flow (QR pairing + FCM lock-screen + Codex timeout fail-closed + Projects + Handoffs) works together on a real Pixel over cellular with **0 `adb reverse`**.
- **Concrete end-to-end acceptance test:**
  1. Founder confirms test window (using an isolated port or temporary staging tunnel — never breaking live B04).
  2. Pixel (Wi-Fi off, USB unplugged, cellular only) scans a native QR pairing code (`200`), receives an FCM background/lock-screen approval notification for Antigravity, taps **Approve**, verifies same-session resume.
  3. Interactive PTY Codex `PermissionRequest` emits and times out after `8s` → `EXPIRED` / `deny` / marker absent / late `409`.
  4. Revoke paired device token → `401`.
  5. Preserve audit evidence & stop temporary processes cleanly.
