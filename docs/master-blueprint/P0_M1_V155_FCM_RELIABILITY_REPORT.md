# Poket P0-M1 v1.55 — FCM Device Registration & Delivery Reliability Report

- **Date (UTC):** `2026-12-24` (local IST `2026-12-25`)
- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private)
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Baseline commit:** `0cc058a3971ebf8b4b3d70129ceebc4d1c7c7675` (v1.54, `A3_CLEAN_MAC_PKG=PASS_VERIFIED`)
- **Production isolation:** `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`), `PORT_8000_FREE`.

## Workstream A — Root Cause Table

| Defect | Location | Exact Root Cause | v1.54 Evidence |
|---|---|---|---|
| Stale `UNREGISTERED` tokens never auto-purged | `backend/app/notifications.py:395-401` | `_send_fcm_to_token()` checked only `response.json()["error"]["status"] == "UNREGISTERED"`. In FCM HTTP v1, `error.status` is `"NOT_FOUND"` while `"UNREGISTERED"` is inside `error.details[].errorCode` (`type.googleapis.com/google.firebase.fcm.v1.FcmError`). | `notification_00d6592e573f` and `notification_122779672d8a` recorded `"FCM_ERROR_404 \| FCM_ERROR_404"` and left stale tokens active. |
| Bare 404 ambiguity & missing structured error classes | `backend/app/notifications.py:390-402, 568-575` | `SENDER_ID_MISMATCH`, `THIRD_PARTY_AUTH_ERROR`, `QUOTA_EXCEEDED`, `UNAVAILABLE`, and `INTERNAL` were collapsed to `FCM_ERROR_<code>` instead of distinct non-purge / retryable classes. | `PARTIAL_DELIVERY` on `approval_0baa0f2a0c92` (`notification_3fd057d69035`). |
| Expired `APPROVAL_REQUIRED` pushes eligible for retry | `backend/app/notifications.py:598-606` | `dispatch_one_due_push()` did not check whether a referenced `APPROVAL_REQUIRED` approval was already expired or non-`PENDING_REVIEW` before claiming/retrying. | Hardening gap identified in Workstream A. |
| Android FCM token only refreshed on login / permission panel | `mobile/android/app/src/main/java/com/aixion/controltower/data/repository/AuthRepository.kt:126`, `NotificationPermissionPanel.kt:111` | Reopening an already-authenticated app (even after an APK update or `onNewToken`) never called `PushDeviceRegistrationRepository.registerCurrentDevice()`. | Pixel updated `com.aixion.controltower.debug` at `16:23 IST` with no new `device_registration` until manual logout/login (`device_4039c92a884a`). |

## Workstream B — Backend Changes
- **`backend/app/notifications.py`:**
  - Added `_classify_fcm_error_response()` parsing `error.details[]` (`@type == "type.googleapis.com/google.firebase.fcm.v1.FcmError"`) with safe fallback to `error.status` / `FCM_ERROR_{status_code}`:
    - `UNREGISTERED` → `FCM_TOKEN_UNREGISTERED` (auto-purged only when `current.token == token`, audited via `notification.device_token_invalidated`, never retried).
    - `SENDER_ID_MISMATCH` → `FCM_SENDER_ID_MISMATCH` (surfaced, never purged, never retried).
    - `THIRD_PARTY_AUTH_ERROR` → `FCM_AUTH_ERROR` (surfaced, never purged, never retried).
    - `QUOTA_EXCEEDED` / `UNAVAILABLE` / `INTERNAL` → retryable with existing exponential backoff; never purged.
    - Bare HTTP `404` without structured `UNREGISTERED` → `FCM_ERROR_404` (never purged).
  - Added `_is_expired_actionable_approval()` guard in `dispatch_one_due_push()`: skips `APPROVAL_REQUIRED` pushes when approval is expired or non-`PENDING_REVIEW` (`push_status = "SKIPPED"`, `push_error = "APPROVAL_NO_LONGER_ACTIONABLE"`).
- **`backend/tests/test_v155_fcm_reliability.py`:** 6 new isolated unit tests covering all required scenarios (no raw tokens in logs).

## Workstream C — Android Changes
- **`mobile/android/app/src/main/java/com/aixion/controltower/notifications/PushDeviceRegistrationRepository.kt`:**
  - Added metadata tracking (`last_registered_at_millis`, `last_registered_app_version`, `hasPendingFcmToken()`), cleared on `clearActiveRegistration()`.
  - Added idempotent `refreshRegistrationIfNeeded(maxAgeMillis = 12h, force = false)` — skips redundant POST when active, version matches, no pending `onNewToken`, and age `< 12h`; refreshes on APK update, stale age, pending token, missing registration, or permission revoke.
- **`mobile/android/app/src/main/java/com/aixion/controltower/ControlTowerApp.kt`:**
  - Wired `PushDeviceRegistrationRepository.refreshRegistrationIfNeeded()` into the existing `ForegroundRefreshEffect` (`15m` interval with backoff on `BACKEND_UNAVAILABLE`), strictly gated on `authState.sessionChecked && authState.authenticated`.
- **`mobile/android/app/src/test/java/com/aixion/controltower/notifications/PushDeviceRegistrationRefreshTest.kt`:** 5 unit tests covering fresh skip, app-version change, stale/pending token, offline→online recovery, and permission-revoked cleanup.

## Verification Matrix

| Layer | Status | Exact Result |
|---|---|---|
| Backend v1.55 + related regressions | **`CODE_TESTED`** | `AIXION_DB_PATH=/tmp/v155_unit_test.db pytest tests/test_v155_fcm_reliability.py tests/test_notification_kind_semantics.py tests/test_device_registration_repository.py -q` → **`14 passed, 4 skipped` (0.72s)**. Note: `test_notifications.py::test_agent_task_approval_push_targets_the_linked_approval` has 1 pre-existing failure (expects older dict without `notification_kind`). |
| Android main compile | **`CODE_TESTED`** | `:app:compileDebugKotlin` succeeded on `temurin-17.jdk` + `ANDROID_HOME=$HOME/Library/Android/sdk` (both `PushDeviceRegistrationRepository.kt` and `ControlTowerApp.kt`). |
| Android unit tests | **`NOT_RUN`** | `:app:compileDebugUnitTestKotlin` blocked by missing local Gradle cache entries (`kotlinx-coroutines-bom:1.8.1.pom`, `kotlin-gradle-plugin-1.9.25-gradle82.jar`). Not marked PASS. |
| Staging rollout | **`NOT_RUN`** | No staging backend restart performed (requires separate authorization). |
| Physical Pixel verification | **`NOT_RUN`** | No APK reinstall, login, or live approval performed (optional operator-assisted check deferred). |
| `A3_CLEAN_MAC_PKG` (v1.54) | **`PASS_VERIFIED`** | Historical v1.54 clean-Mac E2E proof preserved unchanged. |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** | Unchanged. |
| `PUBLIC_DISTRIBUTION` | **`BLOCKED`** | Requires Developer ID signing, notarization, 24/7 hosting, CI. |

## Residual Risks & v1.56 Recommendation
- Local Gradle cache on Mac 1 should be repaired (`./gradlew --refresh-dependencies` or fresh `GRADLE_USER_HOME`) before running the full Android test suite and staging APK build.
- Two stale pre-update `device_registration` rows remain in the running staging DB until staging is restarted with the v1.55 backend and processes an `UNREGISTERED` response.
- **v1.56 recommendation:** Once the v1.55 backend is deployed to staging and the Android unit tests pass, focus v1.56 on **self-service Bridge installer onboarding** (QR pairing + automated staging health check + single-command clean-Mac setup guide) to move Track B private beta forward.
