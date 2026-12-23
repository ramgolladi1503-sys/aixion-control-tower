# Poket PK-12 — Approved Scope-to-Implementation Gap Report

**Date:** 2026-12-24 (IST)  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `d44f7f9e45190e7f4cc9768caff3398152e14937` (PK-11)  
**Authoritative Blueprint Inspected:** [Poket_Master_Product_Architecture_v1_8_AppendOnly.docx](v1_8/Poket_Master_Product_Architecture_v1_8_AppendOnly.docx) (Sections 1–14, PK-01..PK-15, Appendices E–F; `1,942,356` bytes), [MASTER_BLUEPRINT_RECONCILIATION.md](MASTER_BLUEPRINT_RECONCILIATION.md), and [docs/build-scope.json](../build-scope.json) (`active: "B04"`).

> **Important Distinction (Branch Ancestry Verified):**
> - `git merge-base --is-ancestor integ/b04-v4-remote HEAD` → **`YES`** (`feat/poket-delivery-slice-v1` contains `integ/b04-v4-remote` at `5f8eb6e`).
> - `git merge-base --is-ancestor feat/poket-bridge-installer-v1 HEAD` → **`NO`** (separate unmerged worktree at `bfaf5a0`).
> - `git merge-base --is-ancestor feat/poket-colorful-minimalism-ui HEAD` → **`NO`** (separate unmerged worktree at `f4dda59`).
> - B04 live remote HTTPS, cellular approval, and FCM push are **already proven** on `integ/b04-v4-remote` — **do NOT rebuild remote connectivity from scratch.**

---

## 1. Status Totals (20 Approved Capabilities)

| Status | Count |
|---|---:|
| **`VERIFIED_END_TO_END`** | **7** |
| **`VERIFIED_COMPONENT_ONLY`** | **2** |
| **`IMPLEMENTED_UNVERIFIED`** | **4** |
| **`PROTOTYPE`** | **1** |
| **`PLANNED`** | **3** |
| **`BLOCKED`** | **3** |
| **Total Inventoried** | **20** |

*(Machine-readable matrix: [pk12_scope_traceability.json](pk12_scope_traceability.json).)*

---

## 2. Full Approved-Scope Traceability Matrix

| Scope ID | Blueprint Ref | User-Facing Outcome | Branch / SHA | Evidence / Tests | Status | Precise Missing Proof / Gap |
|---|---|---|---|---|---|---|
| **SC-01** | Sec 2.1, PK-01 | Remote HTTPS control plane (`aixioncontroltower.aixionlab.com`, Cloudflare Tunnel `poket-mac`, 0 inbound ports) | `integ/b04-v4-remote` (`5f8eb6e`), contained in delivery | `b04_live_cellular_acceptance.json` (`AS55836` CGNAT) | `VERIFIED_END_TO_END` | Live B04 LaunchAgent / unattended reboot soak; delivery branch not yet deployed to live `8000` |
| **SC-02** | Sec 2, 11, PK-01 | Cellular foreground approvals (Antigravity `APPROVE`, Codex `DENY`) | `integ/b04-v4-remote` (`5f8eb6e`) | `approval_84b254df2e15`, `approval_e871a697b5a9`, replay `409` | `VERIFIED_END_TO_END` | Re-verify after integrating CM UI + Bridge branches |
| **SC-03** | Sec 2, 11, PK-01 | FCM HTTP v1 background & lock-screen push + deep-link + resume (`poket-control-tower`, Spark free) | `integ/b04-v4-remote` (`5f8eb6e`) | `b04_fcm_live_acceptance.json` (`approval_899ae7b1802f`, `27.3s`) | `VERIFIED_END_TO_END` | Not yet re-verified on `feat/poket-delivery-slice-v1` APK build with pairing/handoff/projects screens |
| **SC-04** | Sec 12, PK-01, PK-09D, PK-11 | Approval security invariants: fingerprints, expiry, replay `409`, revoke `401`, emitted Codex `PermissionRequest` timeout fail-closed (`8.02s` → `EXPIRED`/`deny`) | `feat/poket-delivery-slice-v1` (`d44f7f9`) | PK-09D (`approval_88830267f2cc`/`f5346a748a27`), PK-11 (`approval_4cfc2285fd50`), `77/77` hook tests repaired in PK-12 | `VERIFIED_END_TO_END` | Non-interactive `codex exec` not intercepted; PG-only suite `POSTGRES_NOT_EXECUTED_ENVIRONMENT_BLOCKED`; mid-wait revoke not separately re-run |
| **SC-05** | Sec 11, PK-01 | Login UX error differentiation (invalid creds, expired session, offline, server down, rate limit) | `integ/b04-v4-remote` (`5f8eb6e`) | `pixel_session_expired.png`, founder-verified invalid creds | `VERIFIED_COMPONENT_ONLY` | Offline & rate-limit screenshots not archived on latest delivery APK |
| **SC-06** | Sec 3, 12, PK-04 | Customer pairing end-to-end: short-lived single-use codes, native Google Code Scanner QR, claim, guarded revoke (`401`) | `feat/poket-delivery-slice-v1` (`475aea9`) | PK-08F, PK-08H (`pair_e057a19a9ba3`, expired `409`, revoke `401`) | `VERIFIED_END_TO_END` | PostgreSQL adapter for `agent_pairing_codes` + cellular test against live `aixioncontroltower.aixionlab.com` |
| **SC-07** | Sec 4, 11, PK-10A..F | Read-only project discovery, mount scan (`/Volumes/TradeBot`), Pixel confirm/reject, unified `ACTIVE` vs `CONFIRMED` overview, opted-in Codex `session_meta` association (`1` verified / `553` unassociated / `0` leaks) | `feat/poket-delivery-slice-v1` (`f1b78db`) | PK-10A..F reports, PK-10F external ChatGPT screenshot review (`PASS`), `54/221/0` Android tests | `VERIFIED_END_TO_END` | Owner explicit verbal sign-off on PK-10F cards (historical `PARTIAL_BLOCKED` preserved); Antigravity CLI emits no workspace path |
| **SC-08** | Sec 7.1, PK-09A..C | Multi-provider governed handoff (`HandoffEnvelope`, `agy` → `codex`, Pixel Accept/Reject, `merged=false`, `released=false`) | `feat/poket-delivery-slice-v1` (`d75b1f6`) | PK-09A (`hoff_5976416c52a3`), PK-09C (`hoff_32d207024868`/`hoff_9b78238d8564`) | `VERIFIED_END_TO_END` | Claude adapter not yet integrated; same-session resume only proven for `agy` (PK-08G) |
| **SC-09** | Sec 12, PK-11 | Codex `PermissionRequest` hook unit/HTTP regression suite (`ScopeContract` fail-closed parity) | `feat/poket-delivery-slice-v1` (`PK-12`) | `test_codex_permission_request_hook.py` + `test_codex_hook_http_integration.py` + `test_codex_workspace_hook_setup_safety.py` → **`69 passed`** (`77 passed` incl. discovery) | `VERIFIED_COMPONENT_ONLY` | PostgreSQL installed-hook tests (`test_postgres_codex_installed_hook.py`) remain `POSTGRES_NOT_EXECUTED_ENVIRONMENT_BLOCKED` |
| **SC-10** | Sec 11, 14, PK-03 | Android Colorful Minimalism visual redesign (`Home/Approvals/Projects/Activity/Connect`, midnight navy + violet/cyan/apricot waves) | `feat/poket-colorful-minimalism-ui` (`f4dda59`, **unmerged**) | `51/208/0` unit tests + APK built on branch | `IMPLEMENTED_UNVERIFIED` | **Unmerged** into delivery/integration branch; folded/unfolded Pixel screenshots + sticky approval-detail UX verification pending |
| **SC-11** | Sec 9, PK-05, App E–F | GitHub App MVP: selected-repo auth, HMAC SHA-256 raw-byte webhooks, delivery idempotency, Stage D per-resource event reconciliation | `feat/poket-delivery-slice-v1` (`91d23dc`) | Stage C/D live sandbox webhooks on `poket-sandbox-test` | `IMPLEMENTED_UNVERIFIED` | Full PR-with-passing-CI story blocked by PK-08 private Actions billing/quota (`$0` spend); PG persistence adapter not live-tested |
| **SC-12** | Sec 5, PK-06 | Versioned Project Authority Store & deterministic `TaskContextPacket` (`context_adapter.py`, hash verification, redaction) | `feat/poket-delivery-slice-v1` (`e850929`) | PK-08A/B local + `agy 1.6.2` receipt ack (`52790159`) | `IMPLEMENTED_UNVERIFIED` | End-to-end packet-driven code edit → passing Actions CI → SHA-bound human decision unproven |
| **SC-13** | Sec 8, PK-07 | Governed story & defect lifecycle (`Backlog → Ready → Assigned → Dev → Review/CI → QA → UAT → Done`, `DONE != RELEASED`) | `feat/poket-delivery-slice-v1` (`8f12992`) | Unit/integration tests + Stage D state transitions | `IMPLEMENTED_UNVERIFIED` | Not yet exercised end-to-end with a real agent delivering a story to passing CI + UAT |
| **SC-14** | Sec 3, PK-02 | Headless Poket Bridge (`bridge/poket_bridge.py`, unsigned dev macOS `.pkg` `16K`, download page mockup) | `feat/poket-bridge-installer-v1` (`bfaf5a0`, **unmerged**) | `7/7` tests + unsigned dev `.pkg` | `PROTOTYPE` | **Unmerged**; clean-Mac install/uninstall/pairing round-trip pending; `bridge/` not in `docs/build-scope.json` |
| **SC-15** | Sec 4, PK-09 | Claude / Claude Code provider adapter & independent QA role | *(none yet)* | Referenced in blueprint Sec 4 & 7.1 | `PLANNED` | No adapter implementation or live hook contract verified |
| **SC-16** | Sec 10, PK-10 (blueprint) | Desktop browser dashboard (React/TypeScript, same backend as Android) | *(deferred)* | Explicitly deferred in blueprint & v1.4 handoff | `PLANNED` | Not started; gated on authoritative backend APIs |
| **SC-17** | Sec 8, 11, PK-11 (blueprint) | Portfolio, Kanban, docs & evidence UI views | *(deferred)* | Explicitly deferred | `PLANNED` | Requires PK-05..07 live data |
| **SC-18** | Sec 7.2, 9, PK-08 | Single-provider story pilot with genuine passing GitHub-hosted private PR CI | `feat/poket-delivery-slice-v1` (`2fc85b5`) | Run `51202718775` blocked (`steps: []`, account billing/quota) | `BLOCKED` | GitHub private Actions quota/payment owner decision (`$0` spend constraint) |
| **SC-19** | Sec 3, PK-13 | Signed/notarized macOS `.pkg` & Windows `.exe` public distribution | `feat/poket-bridge-installer-v1` (`bfaf5a0`) | Unsigned dev `.pkg` only | `BLOCKED` | Requires Apple Developer ID cert (`productsign`/`notarytool`) & Windows code-signing cert |
| **SC-20** | Sec 6, 10, PK-12/PK-14 | Four-pod autonomous multi-project workforce & `docs/build-scope.json` root amendment | *(governance gate)* | `docs/build-scope.json` remains `active: "B04"` | `BLOCKED` | Requires PK-08/09 passing + explicit founder amendment to `docs/build-scope.json` |

---

## 3. Top 5 Real Gaps to the Founder-Approved Product Goal

1. **Fragmented branches (Track A):** `feat/poket-colorful-minimalism-ui` (`f4dda59`) and `feat/poket-bridge-installer-v1` (`bfaf5a0`) are **unmerged** relative to `feat/poket-delivery-slice-v1` (`d44f7f9`). Customers still cannot install one Bridge + one Android APK that combines verified B04 cellular/FCM + QR pairing + Colorful Minimalism UI + Projects/Handoffs.
2. **PostgreSQL runtime verification gap:** `agent_pairing_codes`, discovery tables, and delivery webhook persistence have **not** been executed against a real PostgreSQL instance on this branch (`POSTGRES_NOT_EXECUTED_ENVIRONMENT_BLOCKED`).
3. **PK-08 private GitHub-hosted PR CI (`BLOCKED`, `$0` spend):** Prevents end-to-end single-provider delivery acceptance (SC-18) with genuine passing Actions checks on an exact PR head SHA.
4. **Live remote acceptance on the unified delivery branch:** B04 remote HTTPS/cellular/FCM is proven on `integ/b04-v4-remote`, **not** yet re-verified with the new QR pairing, Handoff Review, and Projects Discovery screens over cellular + FCM.
5. **Claude adapter & signed installers (Track B):** No Claude Code adapter exists yet (SC-15), and public distribution requires Apple/Windows signing certificates (SC-19) plus a founder `docs/build-scope.json` amendment (SC-20).
