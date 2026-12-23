# Poket — PK-08H Native QR Pairing & Bounded Readiness Report

**Date:** 2026-12-23 (IST) / 2026-12-23T09:24Z  
**Branch:** `feat/poket-delivery-slice-v1`  
**Base SHA:** `980a5e94c52dae66ea79a3bd17b57124b9ece8b9`  
**PK08H_STATUS:** **`PASS_LIVE_NATIVE_QR_PAIRING`** (real physical **Pixel 10 Pro Fold camera** scanned server-issued QR codes via Google Code Scanner, **no** pasted JSON substitute, explicit confirmation before redeem, live expired `409`, live valid `200`, one-time token claim `PAIRED → CLAIMED`, and revoked-credential `401` proof using `X-Aixion-Agent-Id` + `X-Aixion-Agent-Token`).  
**PK-08 Hosted PR CI:** **`PARTIAL_BLOCKED`** (kept separate; all repos private, `$0` spend).

---

## 1. Implementation Summary

- **Dependency added:** `com.google.android.gms:play-services-code-scanner:16.1.0` in [build.gradle.kts](../../mobile/android/app/build.gradle.kts).
  - System-mediated Google Code Scanner: **zero `CAMERA` permission required** in `AndroidManifest.xml`.
  - Handles camera UI, autofocus, torch, permission prompt, cancel, and activity lifecycle safely.
  - License/compatibility: Google Play Services SDK (consistent with existing `firebase-messaging:24.1.0` and `kotlinx-coroutines-play-services:1.8.1`).
- **Strict QR Schema Parser & Controller:** [PairingFlowController.kt](../../mobile/android/app/src/main/java/com/aixion/controltower/feature/connectors/PairingFlowController.kt)
  - Actual backend schema confirmed in `backend/app/agent_pairing_routes.py:229`: `{"v": 1, "pairing_id": "...", "code": "..."}`.
  - `parsePairingPayload()` enforces `MAX_PAIRING_PAYLOAD_LENGTH = 512`, strict `Gson` JSON object parsing, integer `v == 1`, `pairing_id` regex `^[A-Za-z0-9._-]{3,80}$`, and `code` regex `^[A-Za-z0-9._-]{8,128}$`.
  - Rejects malformed JSON, non-object JSON, wrong/missing version, missing fields, oversized inputs, and whitespace-containing codes without echoing raw payloads or plaintext codes.
  - `applyScannedQrPayload()` **does NOT auto-redeem**; requires explicit user tap on **Pair desktop** and displays `Ready to pair request: <pairing_id>`.
  - `codeInput` stays strictly in memory (`remember`, never persisted in `savedInstanceState` or logs).
- **UI:** [ConnectorsScreen.kt](../../mobile/android/app/src/main/java/com/aixion/controltower/feature/connectors/ConnectorsScreen.kt)
  - Added visible **Scan QR code** button (`testTag("pairing_scan_qr_button")`) with `enableAutoZoom()`.
  - Preserved manual code / pasted QR JSON fallback (`pairing_code_input`).
  - Preserved guarded revocation confirmation dialog and explicit `"Enabled on server: ... (online presence is not implied)"` copy.

## 2. Automated Test Results

- **Android Unit Tests (`testDebugUnitTest`, OpenJDK 17, clean `GRADLE_USER_HOME`):**
  - **`52 suites / 214 tests / 0 failures / 0 errors / 0 skipped`** (+3 new tests in `PairingFlowControllerTest.kt`)
- **Android Build (`assembleDebug -PAIXION_API_BASE_URL=http://127.0.0.1:18088/`):**
  - **`BUILD SUCCESSFUL`**
  - **APK SHA-256:** `7991ae7afeef4e6e11a840a114f81bdd4e5e582958600e0b4ea432fda1b5b081`
- **Backend Regressions (SQLite/unit scope):**
  - `pytest -q tests/*pairing* tests/*delivery* tests/*governed* tests/*context* tests/*agent_auth*`
  - **`61 passed, 24 skipped, 1 warning in 1.66s`** (24 skipped = PostgreSQL-only tests without `AIXION_DATABASE_URL`; pre-existing `StarletteDeprecationWarning`).
- **Build environment note:** Shared `~/.gradle/caches` had evicted JARs (`kotlin-gradle-plugin-1.9.25-gradle82.jar` and others); built cleanly using isolated `GRADLE_USER_HOME=/tmp/poket_gradle_home` and OpenJDK 17 (`temurin-17.jdk`).

## 3. Live Physical Pixel 10 Pro Fold Camera Evidence

- **Device:** Google Pixel 10 Pro Fold (`61191FDCG000KZ`), isolated backend `127.0.0.1:18088` (`/tmp/poket_pk08h_live/pk08h.sqlite3`, zero touch to live B04 `8000`).
- **QR generation:** Rendered server-issued `qr_payload` locally via macOS built-in `CoreImage` (`CIQRCodeGenerator`), mode `0600`.
- **Camera scan 1 (expired negative test, real camera):**
  - `pair_2bd2a158c36a` (expired `2026-12-23T09:22:33.433139+00:00`) → founder scanned with Pixel camera → `POST /agents/pairing-codes/redeem` → **`409 Conflict`**.
- **Camera scan 2 (valid pairing + revoke proof, real camera):**
  - `pair_e057a19a9ba3` (issued fresh, scanned with Pixel camera on Mac screen, explicit tap **Pair desktop**)
  - `POST /agents/pairing-codes/redeem` → **`200 OK`**
  - Claim 1 (`GET /agents/pairing-codes/pair_e057a19a9ba3/status`) → **`200 OK`**, `status=PAIRED`, `agent_id=agent_39017a6cc765`, `has_token=true` (token never printed)
  - Claim 2 (`GET /agents/pairing-codes/pair_e057a19a9ba3/status`) → **`200 OK`**, `status=CLAIMED`, `has_token=false` (one-time claim verified)
  - Pre-revoke auth (`X-Aixion-Agent-Id` + `X-Aixion-Agent-Token` on `POST /agents/approvals` `{}`) → **`422`** (passed auth; validation only)
  - Revoke (`POST /agents/agent_39017a6cc765/token/revoke`) → **`200 OK`**
  - Post-revoke auth (exact same `X-Aixion-Agent-Id` + `X-Aixion-Agent-Token`) → **`401 External agent token is revoked or not configured`**

## 4. Security & Cleanup

- Temporary `adb reverse tcp:18088` removed; `adb reverse --list` verified empty.
- Isolated `uvicorn` daemon on `127.0.0.1:18088` stopped cleanly.
- Temporary sensitive files (`pk08h_qr.png`, `pk08h_qr2.png`, `qr_payload.json`, `creds.json`) deleted from `/tmp/poket_pk08h_live/`.
- Zero secrets, pairing codes, QR PNGs, or personal screenshots committed.
- Protected resources untouched: `main`, `integ/b04-v4-remote`, `docs/build-scope.json`, DNS, global provider configs, live B04 port `8000`.

## 5. Remaining Separate Gate

- **PK-08 GitHub-hosted PR CI:** **`PARTIAL_BLOCKED`** until a real GitHub-hosted green check runs on the exact PR SHA (all repos private, `$0` spend).
