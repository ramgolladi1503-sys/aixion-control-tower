# Poket — PK-08E Private-First Android Pairing & Revocation Report

**Date:** 2026-12-23 (IST)  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `be827924a169ff9e876d9e717f1e3b0a9ad28a1e`  
**PK08E_STATUS:** **`PARTIAL_BLOCKED`** (Android pairing/revoke UI, real API contract wiring, APK build, and unit/backend tests all **PASS**; live on-device pairing-code redeem+revoke against an isolated running backend and native camera QR scanner remain open).

## 1. Real Backend Contracts Verified & Wired
- **`POST /agents/pairing-codes/redeem`** (exists in `backend/app/agent_pairing_routes.py`) → wired via `ControlTowerApi.redeemPairingCode(...)` using `PairingCodeRedeemRequestDto` / `PairingCodeRedeemResponseDto`.
- **`POST /agents/{agentId}/token/revoke`** (already existed in `ControlTowerApi.kt:146`) → wired behind an explicit confirmation `AlertDialog` in `PairingPanel`.
- **No fabricated online status:** Paired card displays exact server `display_name`, `id`, `provider`, and `enabled` with explicit note: *"online presence is not implied"*.
- **QR / Camera gap (honest):** No CameraX/MLKit dependency exists in `build.gradle.kts`, so `PairingPanel` supports **pairing code entry OR pasted Poket QR JSON payload** (`{"v":1,"pairing_id":"...","code":"..."}`).

## 2. Files Changed
- `mobile/android/app/src/main/java/com/aixion/controltower/core/api/dto/ConnectorDtos.kt`
- `mobile/android/app/src/main/java/com/aixion/controltower/core/api/ControlTowerApi.kt`
- `mobile/android/app/src/main/java/com/aixion/controltower/feature/connectors/PairingFlowController.kt` (new)
- `mobile/android/app/src/main/java/com/aixion/controltower/feature/connectors/ConnectorsScreen.kt`
- `mobile/android/app/src/test/java/com/aixion/controltower/data/repository/BaseFakeControlTowerApi.kt`
- `mobile/android/app/src/test/java/com/aixion/controltower/feature/connectors/PairingFlowControllerTest.kt` (new)

## 3. Exact Test Results (Local — Separate from Hosted CI)
- **Android `testDebugUnitTest`:** **`52` suites / `211` tests / `0` failures / `0` errors / `0` skipped** (`BUILD SUCCESSFUL in 1m 27s`).
  - Covers raw code & QR JSON extraction, `redeem` success clearing plaintext input, confirmation-gated `revoke` clearing agent state, safe error mapping for `409` (expired/reused), `404` (invalid), `403` (cross-workspace), `401` (expired session), and offline `IOException` without leaking backend error text.
- **Android `assembleDebug`:** `SHA-256: 88cccf51b105cb932488c95d45eeb150349dde96b2fb8f6e60f24632df515922`.
- **Backend regression (pairing + PK-08D + delivery + notifications + B04):** **`76 passed, 1 warning in 3.43s`** (only pre-existing `StarletteDeprecationWarning` from `fastapi/testclient.py:1`).

## 4. Safeguards & Remaining Gates
- All repositories remain **private**; `$0` spend; zero billing/runner/DNS/`main`/`integ/b04-v4-remote`/live-B04/`docs/build-scope.json` changes.
- **PK-08 hosted CI status:** Remains **`PARTIAL_BLOCKED`** (separate from local tests).
- **Next smallest action:** Run one live Pixel-against-isolated-backend pairing test (`POST /agents/pairing-codes` → paste code into Pixel `PairingPanel` → confirm `Paired` → tap `Revoke desktop access` → confirm `HTTP 401` on revoked token).
