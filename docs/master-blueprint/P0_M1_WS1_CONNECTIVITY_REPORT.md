# Poket P0-M1 WS-1 — Persistent Connectivity Report (v1.39)

**Date (UTC):** 2026-12-23
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `08cfc9698806a0ac8bb90bd90d5a67c5ab7eb4ae`)
**Overall WS-1 Verdict:** `PASS_ISOLATED_SLICE` (`PERSISTENT_PUBLIC_ENDPOINT=BLOCKED_OWNER_INFRA_APPROVAL`)

> **Important:** Persistent public connectivity is **not yet available for daily use** because no dedicated nonproduction hostname/tunnel or hosted relay is provisioned without owner approval. This slice delivers the complete, tested connectivity supervision, strict URL validation, fail-closed TLS/auth handling, and Android endpoint validation ready to bind once an approved endpoint exists.

## 1. Phase 0 Reality Findings

- Protected production `~/.cloudflared/config.yml` (`da03e539...`) maps `aixioncontroltower.aixionlab.com` → `http://127.0.0.1:8000` (untouched).
- `PORT_8000_FREE`, `PORT_18088_FREE`, `NO_CLOUDFLARED_RUNNING`, `NO_NGROK_RUNNING`.
- Ephemeral `inductile-saberlike-elfriede.ngrok-free.dev` returns `404` when staging stops; NOT hardcoded in any new connectivity path.

## 2. Implemented Deliverables

- **WS-1A Decision:** `docs/p0-m1/CONNECTIVITY_OPTIONS.md` comparing (a) dedicated nonprod Cloudflare Tunnel + LaunchAgent vs (b) isolated hosted relay/backend. Recommends (a) for `$0` single-user dev and (b) for 24/7 multi-user RC.
- **WS-1B Bridge Supervision:** `bridge/connectivity.py` (stdlib-only) — strict `validate_endpoint_url()`, `redact_diagnostic_text()`, `BackoffPolicy` (bounded exponential + jitter), `BridgeConnectivitySupervisor` (`DISCONNECTED`, `CONNECTING`, `CONNECTED`, `DEGRADED`, `RECONNECTING`, `AUTH_REQUIRED`), read-only pending-approval reconciliation, immediate halt on `401`/`403` and TLS errors, cancellation, strict `ssl.create_default_context()` verification.
- **WS-1B Android Validation:** `BackendConnectionConfig.validateEndpointUrl()` in `mobile/android/app/src/main/java/com/aixion/controltower/core/api/BackendConnectionConfig.kt` (rejects embedded credentials, query/fragment, insecure remote `http://`; preserves existing LAN/debug helpers).
- **WS-1C Tests:** `bridge/tests/test_connectivity_ws1.py` (`7` tests) + `BackendConnectionConfigTest.kt` (`+2` tests).

## 3. Acceptance Gate Matrix

| Gate | Status | Evidence |
|---|---|---|
| Architecture decision (`CONNECTIVITY_OPTIONS.md`) | `PASS` | Option (a) vs (b) documented; owner infra gate isolated |
| Strict URL validation (Bridge & Android) | `PASS` | Rejects blank/relative/creds/query/fragment/insecure remote `http://` |
| Healthy endpoint → `CONNECTED` + reconciliation | `PASS` | `test_healthy_offline_restored_and_reconciled_lifecycle` |
| Offline → `DEGRADED`, bounded retry, redacted logs | `PASS` | `test_healthy_offline_restored_and_reconciled_lifecycle`, `test_redact_diagnostic_text_masks_secrets_and_tokens` |
| Restored → `RECONNECTING` → `CONNECTED`, correlation intact | `PASS` | `pending_reconciled_ids == ["approval_ws1_001"]`, no duplicate claim |
| Token revoked → `401` + `AUTH_REQUIRED` (no retry loop) | `PASS` | `test_revoked_token_enters_auth_required_and_halts_retries` |
| Expired approval after outage → `409` fail-closed | `PASS` | `backend/tests/test_p0_m1_reliability_security.py` (`2 passed`) |
| TLS/hostname mismatch → fail closed (no `CERT_NONE`) | `PASS` | `test_tls_mismatch_fails_closed_without_retry` |
| Cancellation stops retry loop cleanly | `PASS` | `test_cancel_stops_wait_for_connection` |
| Bridge regression (`test_poket_bridge.py`) | `PASS` | `10/10` passed (`17/17` total Bridge tests) |
| Android unit tests (`testDebugUnitTest`) | `PASS` | `223/223` passed (`54` suites, `0` failures, `0` errors, `0` skipped) |
| Live persistent public HTTPS endpoint (daily use) | `BLOCKED` | `PERSISTENT_PUBLIC_ENDPOINT=BLOCKED_OWNER_INFRA_APPROVAL` |
| `A3_UNFOLDED_BRANDED_LOGIN` | `NOT_RUN` | Pixel remained folded; awaiting unfold capture |
| `A3_CLEAN_MAC_PKG` | `NOT_RUN` | `CLEAN_MAC_NOT_RUN` (no separate clean Mac/VM) |
| `PK08_HOSTED_CI` | `BLOCKED` | `PARTIAL_BLOCKED` (unchanged, out of scope) |

## 4. Owner Decision Required for Daily-Use Persistent Connectivity

Approve one of:
1. **Option (a) `$0` single-user dev:** Authorize creating a separate nonproduction Cloudflare Tunnel + DNS subdomain (e.g. `staging-poket.aixionlab.com`) pointing to `127.0.0.1:18088`, leaving production `aixioncontroltower.aixionlab.com` / `~/.cloudflared/config.yml` untouched.
2. **Option (b) 24/7 RC:** Authorize an isolated hosted relay/backend account and secret storage.
