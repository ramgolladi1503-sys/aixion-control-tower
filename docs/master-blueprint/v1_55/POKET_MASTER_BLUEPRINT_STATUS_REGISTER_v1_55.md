# Poket Master Blueprint Status Register — v1.55 (Append-Only)

- **Baseline:** `0cc058a3971ebf8b4b3d70129ceebc4d1c7c7675` (v1.54)
- **Implementation:** `8d5e890e395d7498ad8ff69843c98974544b0c48`
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Report:** `docs/master-blueprint/P0_M1_V155_FCM_RELIABILITY_REPORT.md`
- **Manifest:** `docs/master-blueprint/p0_m1_v155_evidence_manifest.json`

## Gate States

| Gate | Status | Notes |
|---|---|---|
| `BACKEND_FCM_RELIABILITY` | **`UNIT_TESTS_PASS`** | `61 passed, 4 skipped in 1.21s` in isolated `/tmp/v155_val.db`, 0 leaked runtime DB rows; fixed obsolete `notification_kind` assertion in `test_notifications.py` |
| `ANDROID_FCM_REFRESH_COMPILE` | **`CODE_TESTED`** | `:app:compileDebugKotlin` succeeded on JDK 17 |
| `ANDROID_FCM_REFRESH_UNIT_TESTS` | **`NOT_RUN`** | Missing local Gradle cache entries (`kotlinx-coroutines-bom:1.8.1`, `kotlin-gradle-plugin:1.9.25`), disk `8.6Gi` free |
| `STAGING_ROLLOUT` | **`PASS_VERIFIED`** | Restarted `com.aixion.poket-staging-backend` (`PRE_PID=59187` → `POST_PID=98817` at `2026-12-24T20:00:27Z`); `cloudflared` PID `58689` untouched; `0600` DB backup saved |
| `STAGING_HEALTH` | **`PASS_VERIFIED`** | Local & public `/health` → `200` |
| `STAGING_AUTH_NEGATIVE` | **`PASS_VERIFIED`** | Local & public unauth `/approvals` → `401` |
| `ROLLBACK_READY` | **`PASS_VERIFIED`** | `0600` backup `PRAGMA integrity_check: ok` (`212,992` bytes, `3` devices) + `git checkout 0cc058a -- backend/app/notifications.py` |
| `ANDROID_FCM_REFRESH_UNIT_TESTS` | **`PASS_VERIFIED`** | Option 1: `PushDeviceRegistrationRefreshTest` `5/5` passed (`EXIT_CODE=0`, `4m 47s`, disk min `6.54 GiB`, zero deletions) |
| `V155_DEBUG_APK_BUILD` | **`PASS_VERIFIED`** | Direct Gradle `8.10.2` in isolated `GRADLE_USER_HOME` (`1.0G`, `0` deletions); `EXIT_CODE=0`, `5m 54s`, `12,986,886` B, SHA-256 `9e0a0fe35bebd814c22fe9bded2f3f9e5711b7a2def0926ac550350621d00740`, `com.aixion.controltower.debug`, staging URL verified |
| `PIXEL_FOREGROUND_REFRESH` | **`PASS_VERIFIED`** | In-place `adb install -r` (SHA-256 `9e0a0fe3...`) on Pixel 10 Pro Fold over pure LTE auto-refreshed `device_4039c92a884a` (`19:06:26Z` → `20:45:32Z`) with no logout |
| `PIXEL_FCM_DELIVERY` | **`PASS_VERIFIED`** | `diag_7d733f6a089d` (`HTTP 200`, `PROVIDER_ACCEPTED`) observed in Pixel OS `dumpsys notification` (`tag=poket_diag_diag_7d733f6a089d`, `contentIntent=null`, exact title/body, pure LTE, `~2.7s`) |
| `PIXEL_FCM_UNREGISTERED_CLEANUP` | **`TEST_PATH_BLOCKED`** | Option B endpoint implemented, **not deployed** yet; 0 live sends, 0 deletions |
| `V155_DIAGNOSTIC_ENDPOINT_IMPLEMENTATION` | **`CODE_TESTED`** | Disabled-by-default `POST /notifications/test-push`; `67 passed, 4 skipped in 1.34s` |
| `V155_ANDROID_DIAGNOSTIC_HANDLER` | **`CODE_TESTED`** | `DiagnosticNotificationClassifierTest` `4/4` + `ApprovalNotificationPreviewTest` `4/4` passed |
| `V155_DIAGNOSTIC_APK_BUILD` | **`PASS_VERIFIED`** | Offline Gradle `8.10.2` (`1m 10s`, `12,989,983` B, SHA-256 `38caca2b...`, `5/5` DEX hits) |
| `V155_PIXEL_DIAGNOSTIC_APK_INSTALL` | **`PASS_VERIFIED`** | `adb install -r` → `Success`; session preserved, `POST_NOTIFICATIONS: granted=true`, `NO_CRASHES_DETECTED` |
| `V155_DIAGNOSTIC_ENDPOINT_STAGING_DEPLOY` | **`PASS_VERIFIED`** | Live on PID `11327` (`2026-12-24T22:08:01Z`), `0600` backup `ok`, unauth `POST /notifications/test-push=401`, `0` sends |
| `PIXEL_FCM_UNREGISTERED_CLEANUP` | **`PASS_VERIFIED`** | Both stale rows (`device_2e62f7d9acbb`, `device_f8f5907ece46`) returned structured `FCM_TOKEN_UNREGISTERED` and auto-purged (`3→1`, `audit_event` `65→67`); healthy `device_4039c92a884a` preserved |
| `A3_CLEAN_MAC_PKG` | **`PASS_VERIFIED`** | Preserved from v1.54 |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** | Unchanged |
| `PUBLIC_DISTRIBUTION` | **`BLOCKED`** | Requires Developer ID signing, notarization, 24/7 hosting, CI |
