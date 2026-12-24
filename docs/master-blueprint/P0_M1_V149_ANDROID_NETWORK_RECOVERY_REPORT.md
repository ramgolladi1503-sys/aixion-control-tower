# Poket P0-M1 v1.49 — Android Network Recovery Fix Report

**Date (UTC):** 2026-12-24
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `67ea89309de119a3ce35c7eab03a8f760c6df340`)
**Staging Endpoint:** `https://staging-poket.aixionlab.com/` (`PASS_LIVE`, `$0`, single-Mac dev, **NOT 24/7**)
**Installed Staging APK SHA-256:** `0862859e2344becb5751e07a2253d802bf1232c511a190c502beacf36d2e6fa5` (Firebase enabled; **installed on physical `Pixel_10_Pro_Fold` (`61191FDCG000KZ`)**).

## 1. Root Cause & Minimal Fix

- **Root cause (from v1.48 B2):** `AuthViewModel` had no `ConnectivityManager.NetworkCallback` and `AndroidManifest.xml` lacked `ACCESS_NETWORK_STATE`, so `AuthFailure.NO_INTERNET_MESSAGE` (`"No internet connection. Check your connection."`) remained statically displayed after airplane mode ended and connectivity returned.
- **Minimal, lifecycle-safe fix:**
  - `mobile/android/app/src/main/AndroidManifest.xml`: added `<uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />`.
  - `mobile/android/app/src/main/java/com/aixion/controltower/feature/auth/AuthViewModel.kt`: registered a `NetworkCallback` in `init` requiring **both** `NET_CAPABILITY_INTERNET` and `NET_CAPABILITY_VALIDATED`; atomically updates via `MutableStateFlow.update(::clearStaleOfflineMessageOnNetworkRestored)`; unregisters cleanly in `onCleared()`.
  - `clearStaleOfflineMessageOnNetworkRestored()` clears **only** `AuthFailure.NO_INTERNET_MESSAGE` when `!authenticated`; never clears `401` invalid credentials or session-expired messages; never sets `authenticated=true` or triggers logins/retries.

## 2. Test Results

- **Android (`testDebugUnitTest`):** **`229/229` passed** (`55` suites, `0` failures, `0` errors, `0` skipped), including `4` new tests in `AuthNetworkRecoveryTest.kt`.
- **Android (`assembleDebug`):** **`PASS`** (`0862859e2344becb5751e07a2253d802bf1232c511a190c502beacf36d2e6fa5`).
- **Bridge (`pytest bridge/tests/`):** **`18/18` passed**.
- **Backend (`test_notification_kind_semantics.py` + `test_p0_m1_reliability_security.py`):** **`5/5` passed**.
- **Production isolation:** `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e539...`), `PORT_8000_FREE`, staging `/health` `200` (`SSL=0`).

## 3. Physical Pixel Acceptance (`B2-A / B2-C` — **`PASS_VERIFIED`**)

- **B2-A (`PASS`):** Under airplane mode ON (`pixel_v149_b2a_offline.png`), tapping **Log in** showed red centered `"No internet connection. Check your connection."`. Disabling airplane mode and restoring Wi-Fi **without touching the app** (`pixel_v149_b2a_autocleared.png`) **automatically cleared the banner** while remaining on Login (zero false `Synced` / auth state).
- **B2-C (`PASS`):** After a wrong-password `401` (`"Incorrect email or password."`), toggling airplane mode ON → OFF (`pixel_v149_b2c_401_preserved.png`) **preserved the authentication error** (never cleared by the connectivity callback).
- **Pixel restored:** `AIRPLANE_AFTER=0`, `WIFI_RESTORED=1`.
- **`ANDROID_NETWORK_RECOVERY`:** **`PASS_VERIFIED`**.

## 4. Gate Summary

| Gate | Status |
|---|---|
| `ANDROID_NETWORK_RECOVERY_CODE_AND_UNIT_TESTS` | **`PASS`** (`229/229`) |
| `ANDROID_NETWORK_RECOVERY` (live Pixel B2-A/B2-C) | **`PASS_VERIFIED`** |
| `WS3_SECURITY_HARDENING` | **`PASS_BOUNDED`** (preserved from v1.48) |
| `PERSISTENT_PUBLIC_ENDPOINT` | **`PASS_LIVE`** (`$0`, single-Mac dev, **NOT 24/7**) |
| `HUMAN_APPROVE_AND_RESUME` | **`PASS_VERIFIED`** (preserved from v1.43) |
| `A3_UNFOLDED_BRANDED_LOGIN` | **`PASS_VERIFIED`** (preserved from v1.44, `2076 x 2152`) |
| `WS2_FAILURE_INJECTION` | **`PASS_VERIFIED`** (preserved from v1.45, `6/6`) |
| `NOTIFICATION_KIND_LIVE_PIXEL` | **`PASS_VERIFIED`** (preserved from v1.46) |
| `PACKAGING_CHECKS` | **`PASS`** (preserved from v1.47) |
| `A3_CLEAN_MAC_PKG` | `CLEAN_MAC_NOT_RUN` |
| `PK08_HOSTED_CI` | `PARTIAL_BLOCKED` |
