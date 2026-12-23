# Poket — PK-08F Live Android Pairing & Revocation Acceptance Report

**Date:** 2026-12-23 (IST) / 2026-12-23T02:47Z  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `3faa596f87f64743f604bd190dfc760000fd3c72`  
**PK08F_STATUS:** **`PASS_LIVE_PAIRING_AND_REVOCATION`**

---

## 1. Test Environment (Isolated & Sanitized)
- **Physical Device:** Google Pixel 10 Pro Fold (Android 17, USB debugging + temporary `adb reverse tcp:18088 tcp:18088`, **removed immediately after test**).
- **Isolated Backend:** `uvicorn` on `127.0.0.1:18088` (PID `66757`, disposable SQLite `/tmp/poket_pk08f_live/pk08f.sqlite3`, `AIXION_AUTH_ENABLED=true`, `AIXION_TRUST_ENFORCEMENT=true`, `AIXION_DEV_SESSION_BOOTSTRAP=false`).
  - *Note:* Live B04 port `8000` was not running during this check (prior session daemon had been canceled) and was **not** started or modified.
- **APK Installed:** Built from `feat/poket-delivery-slice-v1` HEAD with `-PAIXION_API_BASE_URL="http://127.0.0.1:18088/"`, **SHA-256:** `5ed8d841ad9b84ca8e8f7923f4d0b5f192ac1fd1ebec4b9b43b52476355f80fc`.
- **Privacy note:** Three on-device screenshots were inspected locally to confirm UI rendering (`Paired`, revoke `AlertDialog`, `Revoked`) and then deleted prior to commit because a personal media Picture-in-Picture overlay was visible on the right edge of the Pixel screen.

## 2. Live End-to-End Acceptance Results (Real HTTP + Real Pixel)

| Step | Action | Observed Result | Status |
|---|---|---|---|
| **A** | `POST /agents/pairing-codes` (synthetic owner) | `pair_7cf7b9ea9aa6` created (plaintext stored `0600` only, never printed) | **PASS** |
| **B** | Pixel `PairingPanel` → enter code → tap `Pair desktop` | `POST /agents/pairing-codes/redeem HTTP/1.1 200 OK` | **PASS** |
| **C** | Verify Pixel UI & backend DB | UI showed `Paired · ANTIGRAVITY`, `PK08F Pixel Paired Mac (agent_e1400b7ac392)`, `Enabled on server: true (online presence is not implied)`. Audit logged `agent.paired`. | **PASS** |
| **C2** | One-time Mac credential claim | Claim 1: `200 status=PAIRED has_token=True` · Claim 2: `200 status=CLAIMED has_token=False` | **PASS** |
| **D** | Negative HTTP cases (live isolated backend) | Invalid code: **`404`** · Cross-workspace: **`403`** · Expired code: **`409`** · Replayed live code: **`409`** | **PASS** |
| **E** | Tap `Revoke desktop access` → `Cancel` | Confirmation `AlertDialog` appeared; after `Cancel`, UI remained `Paired` (`STILL_PAIRED_AFTER_CANCEL: True`) | **PASS** |
| **E2** | Tap `Revoke desktop access` → confirm `Revoke` | `POST /agents/agent_e1400b7ac392/token/revoke HTTP/1.1 200 OK`; UI cleared agent & showed `Revoked PK08F Pixel Paired Mac. Its access token is no longer valid.` | **PASS** |
| **F** | Protected call with revoked token + repeat revoke | `POST /agents/approvals` → **`401 Unauthorized`** · Repeat revoke → **`200 OK`** (idempotent) | **PASS** |

## 3. Regression Results (Local — Separate from Hosted CI)
- **Backend regression (PK-08D + PK-08A + delivery + pairing + notifications + B04):** **`76 passed, 1 warning in 3.27s`** (only pre-existing `StarletteDeprecationWarning` from `fastapi/testclient.py:1`).
- **Android `testDebugUnitTest`:** **`52` suites / `211` tests / `0` failures** (baseline from `3faa596`, unchanged Android source).

## 4. Minor Observations & Remaining Gates
- **Observation:** `agent.auth_failed` logged `reason: missing_credentials` on the revoked-token test call (`401` enforced fail-closed; exact message came from auth header handling on `POST /agents/approvals` returning `401 Unauthorized`).
- **Remaining separate gates (PK-08 NOT declared complete from pairing alone):**
  1. Native CameraX/MLKit QR scanner (separate UI enhancement; code-entry / QR JSON paste fallback verified live).
  2. Live phone-approved same-session agent continuation bound to the newly paired token.
  3. Hosted GitHub Actions PR CI (`PK-08` remains **`PARTIAL_BLOCKED`** while repos stay private at `$0` spend).
