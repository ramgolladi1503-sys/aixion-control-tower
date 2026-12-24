# Poket P0-M1 v1.45 — WS-2 Live Failure Injection & Recovery Report

**Date (UTC):** 2026-12-24
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `738fba77c36ed8b0dd34202fe2b775a40a7aeb1c`)
**Staging Endpoint:** `https://staging-poket.aixionlab.com/` (`poket-staging` → `http://127.0.0.1:18088`, `$0`, single-Mac dev, **NOT 24/7**).
**Overall WS-2 Verdict:** **`PASS_VERIFIED`** (`6/6` live failure-injection scenarios passed on isolated staging).

## 1. Live Failure-Injection Results (Staging HTTPS, Strict TLS)

| ID | Scenario | Observed Result | Status |
|---|---|---|---|
| **S1** | Backend restart (`launchctl kickstart -k com.aixion.poket-staging-backend`) while `PENDING_REVIEW` | `approval_bdf5e4c30f50`: `fingerprint_survived: true`, `hb_pre: 200`, `hb_post: 200`, `decision_http: 200`, `consume_http: 200` | **`PASS`** |
| **S2** | Dedicated staging tunnel restart (`launchctl kickstart -k com.aixion.poket-staging-cloudflared`) while `PENDING_REVIEW` | `BridgeConnectivitySupervisor` recovered to `CONNECTED` (`last_status_code: 200`), pending approval survived | **`PASS`** |
| **S3** | Expired lease / late approve (live v1.41 `approval_ce765e859d61`) | `approval_status_before: EXPIRED`, `late_approve_http: 409` (`"Approval cannot transition from EXPIRED to APPROVED"`) | **`PASS`** |
| **S4** | Mid-session token revocation while `PENDING_REVIEW` | `revoke_http: 200`, `hb_http: 401`, `decision_poll_http: 401`, `consume_http: 401`, Bridge `AUTH_REQUIRED`, **`retries_after_401: 0`** | **`PASS`** |
| **S5** | Replay approve, conflicting deny, double consume | `replay_http: 409`, `conflict_http: 409`, `double_consume_http: 409`, `delivery_claim_rows: 1` | **`PASS`** |
| **S6** | Post-terminal heartbeat attempt on approved & consumed request | `heartbeat_http: 409` (`"Approval invocation is no longer live"`) | **`PASS`** |

## 2. Regression Tests & Production Isolation

- **Bridge (`pytest bridge/tests/`):** `17/17` passed.
- **Backend (`test_notification_kind_semantics.py` + `test_p0_m1_reliability_security.py`):** `5/5` passed.
- **Production isolation:** `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`), `PORT_8000_FREE`.
- **Android APK:** unchanged from v1.42/v1.43 (`225/225` unit tests verified in v1.44; `v1.44` notification-kind APK rebuild optional before next live push test).

## 3. Gate Summary

| Gate | Status |
|---|---|
| `WS2_FAILURE_INJECTION` | **`PASS_VERIFIED`** (`6/6` live scenarios) |
| `PERSISTENT_PUBLIC_ENDPOINT` | **`PASS_LIVE`** (`$0`, single-Mac dev, **NOT 24/7**) |
| `HUMAN_APPROVE_AND_RESUME` | **`PASS_VERIFIED`** (preserved from v1.43) |
| `A3_UNFOLDED_BRANDED_LOGIN` | **`PASS_VERIFIED`** (preserved from v1.44, `2076 x 2152`) |
| `NOTIFICATION_KIND_SEMANTICS` | **`PASS_TESTED`** (preserved from v1.44) |
| `A3_CLEAN_MAC_PKG` | `CLEAN_MAC_NOT_RUN` |
| `PK08_HOSTED_CI` | `PARTIAL_BLOCKED` |

## 4. Next Highest-Risk Remaining Item

1. Rebuild & install the APK with the `v1.44` `notification_kind` fix so the physical Pixel shows `"Decision recorded. Open the app to view status."` live instead of the old hardcoded `"Approval needed"` text.
2. Execute `A3_CLEAN_MAC_PKG` once a separate clean Mac/macOS VM is available.
