# Poket A3 Fast-Forward Integration Record & P0-M1 Mission Charter (v1.38)

**Date (UTC):** 2026-12-23
**Branch:** `feat/poket-p0-m1-remote-control-tower` (worktree: `/Users/madhuram/AixionLab/poket-p0-m1-wt`)
**Base SHA:** `e5450131c6a33554c645cb926fe2ca59cbe7dde4`

## 1. Authorized A3 Fast-Forward Integration Record

- **Target branch:** `feat/poket-delivery-slice-v1`
- **Before SHA:** `4f8228ee527f2f1dc9ee82e829f2d77b204910b7` (v1.32)
- **After SHA (`LOCAL == REMOTE`):** `e5450131c6a33554c645cb926fe2ca59cbe7dde4` (v1.37)
- **Ancestry proof:** `merge-base = 4f8228ee527f2f1dc9ee82e829f2d77b204910b7` (strict ancestor, `9` commits fast-forwarded via `git merge --ff-only`, zero force-push, zero `--no-ff`).
- **Source preserved unchanged:** `origin/feat/poket-a3-stage2-integration-v1` @ `e5450131c6a33554c645cb926fe2ca59cbe7dde4`.
- **Protected branches untouched:** `main` (`9a22281...`), `integ/b04-v4-remote` (`5f8eb6e...`), `PORT_8000_FREE`, `NO_CLOUDFLARED_RUNNING`, `~/.cloudflared/config.yml` unchanged.
- **Preserved proofs:** A1 (`v1.31` `PASS_VERIFIED`), A2 (`v1.29` `PASS_VERIFIED`), A3 live installed-Bridge `agy`+FCM cellular resume (`v1.37` `PASS_VERIFIED`, founder confirmed `(a)/(b)/(c)`), A3 installed-Bridge Codex `0.180.0` `7.97s` fail-closed timeout (`v1.36` `PASS_VERIFIED`).
- **Open A3 gaps (NOT relabeled as passed):**
  - `A3_UNFOLDED_BRANDED_LOGIN`: `NOT_RUN`
  - `A3_CLEAN_MAC_PKG`: `CLEAN_MAC_NOT_RUN`
  - `PK08_HOSTED_CI`: `PARTIAL_BLOCKED`

## 2. P0-M1 Mission Goal

> A developer can install Poket on a Mac and Pixel, pair supported agents, receive a genuine native approval remotely over cellular, safely approve/deny, resume the exact originating session, and recover predictably from network interruptions without manually starting an ephemeral tunnel.

## 3. Six-Workstream Ownership & Dependency Plan

*(Executed as sequential/isolated logical workstreams under one integration owner in this runtime; no fake parallel agents claimed.)*

| Workstream | Owner Area | Exclusive File Scope | Dependencies | First Executable Deliverable |
|---|---|---|---|---|
| **WS-1: Persistent Connectivity (A4)** | Stable authenticated relay, reconnect/backoff, sleep/wake, observability | `docs/p0-m1/CONNECTIVITY_OPTIONS.md`, relay/health configs (no prod DNS edits) | None | Non-prod persistent relay comparison & health/backoff spec (no hardcoded ngrok URLs) |
| **WS-2: Reliability (A5)** | State machine, idempotency, expiry, restart recovery, audit reconciliation | `backend/tests/test_p0_m1_reliability_security.py` | Baseline `e545013` | Executable tests: (a) offline until expiry, (b) restart while pending |
| **WS-3: Security (A6)** | Threat model, token expiry/revocation, pairing, rate limits, redaction | `backend/tests/test_p0_m1_reliability_security.py` | WS-2 | Executable negative tests: `401` unauth/revoked, `409` replay/conflict/stale-fp, cross-workspace isolation |
| **WS-4: Android Experience** | Online/offline/reconnecting states, deep-links, folded/unfolded Pixel UX | `mobile/android/` | WS-1 API states | Unfolded branded-login capture + Android unit regression |
| **WS-5: Mac Bridge & Adapters** | Standalone `.pkg`, bundled hooks, startup persistence, diagnostics | `bridge/`, `integrations/` | WS-1 endpoint config | Bridge unit/lifecycle tests + clean-Mac readiness |
| **WS-6: Integration & QA** | E2E harness, release candidate, provenance, final acceptance matrix | `docs/master-blueprint/`, `docs/p0-m1/` | WS-1..WS-5 | Unified RC acceptance manifest & GitHub sync |

## 4. Dependency Graph

`WS-1 (A4 Persistent Connectivity) ──▶ WS-4 (Android reconnect UX) & WS-5 (Bridge config)`
`WS-2 (A5 Reliability) ──▶ WS-3 (A6 Security negative tests) ──▶ WS-6 (Integration & QA RC matrix)`
