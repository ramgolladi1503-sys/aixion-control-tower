# Poket P0-M1 v1.55 — FCM Device Registration & Delivery Reliability Report

- **Date (UTC):** `2026-12-24` (local IST `2026-12-25`)
- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private)
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Baseline (v1.54):** `0cc058a3971ebf8b4b3d70129ceebc4d1c7c7675` (`A3_CLEAN_MAC_PKG=PASS_VERIFIED`)
- **v1.55 Implementation:** `8d5e890e395d7498ad8ff69843c98974544b0c48`
- **v1.55 Validation:** `e4f14f6aeb50db56ef2fbfb1d9a399ca8e29cdb7`
- **v1.55 Staging Restart:** `aaa5c938c9a613b67b5cc46755fa1916179b7f76` (`PRE_PID=59187` → `POST_PID=98817`)
- **Production isolation:** `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`), `PORT_8000_FREE`.

## Workstream A — Root Cause Table

| Defect | Location | Exact Root Cause | v1.54 Evidence |
|---|---|---|---|
| Stale `UNREGISTERED` tokens never auto-purged | `backend/app/notifications.py:395-401` | Checked only `error.status == "UNREGISTERED"`. In FCM HTTP v1, `error.status` is `"NOT_FOUND"` while `"UNREGISTERED"` is inside `error.details[].errorCode` (`type.googleapis.com/google.firebase.fcm.v1.FcmError`). | `notification_00d6592e573f`, `notification_122779672d8a` recorded `"FCM_ERROR_404 \| FCM_ERROR_404"`. |
| Bare 404 ambiguity & missing structured error classes | `backend/app/notifications.py:390-402, 568-575` | `SENDER_ID_MISMATCH`, `THIRD_PARTY_AUTH_ERROR`, `QUOTA_EXCEEDED`, `UNAVAILABLE`, and `INTERNAL` collapsed to `FCM_ERROR_<code>`. | `PARTIAL_DELIVERY` on `approval_0baa0f2a0c92`. |
| Expired `APPROVAL_REQUIRED` pushes eligible for retry | `backend/app/notifications.py:598-606` | `dispatch_one_due_push()` did not skip expired or non-`PENDING_REVIEW` approvals before claiming/retrying. | Hardening gap identified in Workstream A. |
| Android FCM token only refreshed on login / permission panel | `AuthRepository.kt:126`, `NotificationPermissionPanel.kt:111` | Reopening an already-authenticated app after an APK update or `onNewToken` never called `registerCurrentDevice()`. | Pixel updated at `16:23 IST` with no new registration until logout/login. |

## Phase A — Read-Only Disk & Gradle Cache Diagnosis
- **Disk free:** `8.6Gi` available / `228Gi` total (`96%` used on `/System/Volumes/Data`).
- **Root cause of Gradle unit-test failures:** **`~/.gradle/caches` is `0B` (empty)** — every missing artifact (`kotlinx-coroutines-bom:1.8.1`, `kotlin-gradle-plugin:1.9.25`, `kotlinx-coroutines-test:1.8.1`) is absent from disk, NOT a repository/DNS failure. `settings.gradle.kts` configures `google()`, `mavenCentral()`, `gradlePluginPortal()`.
- **Ranked reclaim candidates (NO files deleted):**

| Candidate | Size | Reproducible? | Risk |
|---|---|---|---|
| `~/Library/Caches` (selective app caches) | `1.1G` | Yes | Low (avoid active apps) |
| Legacy AixionLab worktrees (`poket-v4-wt`, `poket-ui-v2-wt`, `poket-cm-ui-wt`, `poket-b04-integ-wt`, etc.) | `~900M` total | Yes (git-tracked) | Medium — verify clean/pushed before removing |
| `mobile/android/app/build` | `116M` | Yes (rebuilt) | Low |
| `~/.gradle/wrapper` | `145M` | Yes (re-downloaded) | Low |
| `/tmp/poket_v152_bridge_dist` | `21M` | Yes (rebuild script) | Low (verify SHA if kept) |

## Phase B — Android Unit Tests (`PASS_VERIFIED` — Option 1, `2026-12-24T20:17:32Z–20:22:33Z`)
- **Command:**
  `JAVA_HOME="$(/usr/libexec/java_home -v 17)" ANDROID_HOME="$HOME/Library/Android/sdk" ./gradlew :app:testDebugUnitTest --tests 'com.aixion.controltower.notifications.PushDeviceRegistrationRefreshTest' --no-daemon --console=plain`
- **Result:** `BUILD SUCCESSFUL in 4m 47s` (`EXIT_CODE=0`, `ELAPSED_S=301`, `25 actionable tasks: 3 executed, 22 up-to-date`).
- **XML Report:** `mobile/android/app/build/test-results/testDebugUnitTest/TEST-com.aixion.controltower.notifications.PushDeviceRegistrationRefreshTest.xml`
- **Counts:** **`5 tests, 0 failures, 0 errors, 0 skipped`** (`0.129s`):
  - `permissionDeniedUnregistersActiveDevice` (`0.101s`) — PASS
  - `skipsRefreshWhenFreshAndVersionMatches` (`0.001s`) — PASS
  - `refreshesWhenAppVersionChanges` (`0.021s`) — PASS
  - `refreshesWhenStaleOrPendingToken` (`0.001s`) — PASS
  - `offlineReopenFailsSafelyThenRecoversOnline` (`0.002s`) — PASS
- **Disk guard (`5.0 GiB` / `5,242,880 KiB` floor, zero deletions):**
  - Before: `9,009,984 KiB` (`8.59 GiB`)
  - Minimum during run: `6,860,992 KiB` (`6.54 GiB`)
  - After: `7,928,360 KiB` (`7.56 GiB`) (postflight `7,923,444 KiB`)
- **APK build (`V155_DEBUG_APK_BUILD=BLOCKED` — `2026-12-24T20:27:20Z–20:27:40Z`):**
  - Command: `JAVA_HOME="$(/usr/libexec/java_home -v 17)" ANDROID_HOME="$HOME/Library/Android/sdk" ./gradlew :app:assembleDebug -PAIXION_API_BASE_URL=https://staging-poket.aixionlab.com/ -PAIXION_FIREBASE_CONFIG_ENABLED=true --no-daemon --console=plain`
  - Result: **`EXIT_CODE=1`** (`BUILD FAILED in 16s`, `ELAPSED_S=20`, no retry performed).
  - Exact error: `Failed to create Jar file /Users/madhuram/.gradle/caches/8.10.2/generated-gradle-jars/gradle-api-8.10.2.jar` (atomic rename from `~/.gradle/.tmp/` failed while `~/.gradle/caches` was recreated empty mid-session at `01:57 IST`).
  - Disk guard: Before `7,927,788 KiB` (`7.56 GiB`) → min `7,893,460 KiB` (`7.53 GiB`) → after `7,924,684 KiB` (`7.56 GiB`, postflight `7,923,796 KiB`). No APK installed; existing prior `app-debug.apk` untouched.
- **Isolated `GRADLE_USER_HOME` APK build attempt (`V155_DEBUG_APK_BUILD=BLOCKED` — `2026-12-24T20:30:48Z–20:31:08Z`):**
  - Isolated dir: `/tmp/poket_v155_gradle_home_20261224T2030Z` (`0700`, left intact, final size `0B`; shares `/dev/disk3s5` with `/System/Volumes/Data`).
  - Result: **`EXIT_CODE=1`** (`ELAPSED_S=20`, **0 retries**).
  - Exact error: `Downloading https://services.gradle.org/distributions/gradle-8.10.2-bin.zip failed: timeout (10000ms)` (`SocketTimeoutException: Connect timed out`).
  - Disk guard: Before `7,925,344 KiB` (`7.56 GiB`) → min `7,925,076 KiB` → after `7,926,404 KiB` (postflight `7,925,820 KiB`).
  - Note: `~/.gradle/wrapper/dists/gradle-8.10.2-bin` (`145M`) is already cached locally; invoking that cached `gradle` binary directly with `GRADLE_USER_HOME=/tmp/poket_v155_gradle_home_20261224T2030Z` avoids the wrapper download.
- **Direct cached Gradle 8.10.2 APK build (`V155_DEBUG_APK_BUILD=PASS_VERIFIED` — `2026-12-24T20:37:29Z–20:43:29Z`):**
  - Executable: `/Users/madhuram/.gradle/wrapper/dists/gradle-8.10.2-bin/a04bxjujx95o3nb99gddekhwo/gradle-8.10.2/bin/gradle` (`Gradle 8.10.2`, JVM `17.0.19`)
  - Isolated `GRADLE_USER_HOME`: `/tmp/poket_v155_gradle_home_20261224T2030Z` (`0700`, final size `1.0G`, left intact, **0 deletions**)
  - Command: `"$GRADLE_BIN" :app:assembleDebug -PAIXION_API_BASE_URL=https://staging-poket.aixionlab.com/ -PAIXION_FIREBASE_CONFIG_ENABLED=true --no-daemon --console=plain`
  - Result: **`EXIT_CODE=0`**, `BUILD SUCCESSFUL in 5m 54s` (`ELAPSED_S=360`, `39 actionable tasks: 13 executed, 26 up-to-date`).
  - Freshness: `PRE_EPOCH=1798109386` (prior v1.49 APK) → **`POST_EPOCH=1798145003`** (`2026-12-25T02:13:23 IST`).
  - Artifact: `/Users/madhuram/AixionLab/poket-p0-m1-wt/mobile/android/app/build/outputs/apk/debug/app-debug.apk` (`12,986,886` bytes, SHA-256 **`9e0a0fe35bebd814c22fe9bded2f3f9e5711b7a2def0926ac550350621d00740`**).
  - `aapt` badging: `package='com.aixion.controltower.debug'`, `versionCode='1'`, `versionName='0.1.0'`, `sdkVersion:'26'`, `targetSdkVersion:'35'`, `application-debuggable`.
  - `apksigner`: `Verifies`, `CN=Android Debug`, cert SHA-256 `8c8897c9667834e4a0699c633bff52eb8c524db9e68d6f3d943c2f9b4c00ade7`.
  - `BuildConfig`: `DEBUG=true`, `APPLICATION_ID="com.aixion.controltower.debug"`, `AIXION_API_BASE_URL="https://staging-poket.aixionlab.com/"`, `processDebugGoogleServices` `UP-TO-DATE`.
  - Disk guard (`5.0 GiB` floor, not triggered): Before `7,914,216 KiB` (`7.55 GiB`) → min `5,950,156 KiB` (`5.67 GiB`) → after `5,950,156 KiB` (`5.67 GiB`, postflight `5,919,764 KiB` / `5.65 GiB`). Not installed on Pixel.

## Phase C — Backend Regression, Staging Health & Rollback Integrity
- **Isolated backend suite:** `AIXION_DB_PATH=/tmp/v155_final_val.db pytest tests/test_v155_fcm_reliability.py tests/test_notifications.py tests/test_notification_kind_semantics.py tests/test_device_registration_repository.py -q` → **`61 passed, 4 skipped in 1.55s`**.
- **Staging live (`POST_PID=98817`, `cloudflared` PID `58689` untouched):**
  - `LOCAL_HEALTH=200`, `PUBLIC_HEALTH=200`
  - `LOCAL_UNAUTH_APPROVALS=401`, `PUBLIC_UNAUTH_APPROVALS=401`
- **Production isolation:** `~/.cloudflared/config.yml` SHA-256 `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`, `PORT_8000_FREE`.
- **Rollback backup integrity:**
  - File: `/Users/madhuram/.poket-staging/backups/poket_staging.pre_v155_20261224T200019Z.db` (`MODE: 0o600`, `BYTES: 212992`)
  - `PRAGMA integrity_check`: **`ok`** (`DEVICE_REGISTRATIONS_IN_BACKUP: 3`).
  - **Rollback gaps noted:** Schema is unchanged (no DB migration in v1.55), so rollback is `git checkout 0cc058a -- backend/app/notifications.py` + `launchctl kickstart -k gui/$(id -u)/com.aixion.poket-staging-backend` + restore backup only if needed. Rollback itself was **not** executed.

## Phase D — Pixel Foreground Refresh Verification (`PASS_VERIFIED` — `2026-12-24T20:45:30Z`)
- **APK installed in-place (`adb install -r`):** `/Users/madhuram/AixionLab/poket-p0-m1-wt/mobile/android/app/build/outputs/apk/debug/app-debug.apk` (SHA-256 `9e0a0fe35bebd814c22fe9bded2f3f9e5711b7a2def0926ac550350621d00740`).
- **Device & network:** Physical Pixel 10 Pro Fold (`com.aixion.controltower.debug` `0.1.0`, `lastUpdateTime=2026-12-25 02:15:30`, `POST_NOTIFICATIONS: granted=true`, **`Wi-Fi is disabled`**, active default net `MOBILE[LTE]` `816`).
- **Zero-logout authenticated foreground refresh observed:**
  - Pre-install: `device_4039c92a884a` `updated=2026-12-24T19:06:26.979991Z` `sha12=feb4bb58160e`
  - Post-launch (+2s, **no logout / no login**): **`device_4039c92a884a` `updated=2026-12-24T20:45:32.222835Z` `sha12=feb4bb58160e`** (idempotent single row — `POST_DEVICE_COUNT=3`, no duplicate created).
- **Not executed (requires separate authorization):** No live approval/push triggered, so the two stale pre-update rows (`device_2e62f7d9acbb`, `device_f8f5907ece46`) remain untouched until the next real authorized push exercises v1.55 structured `UNREGISTERED` auto-purge.

## Controlled Staging FCM Acceptance — Phase 0 Decision Gate (`TEST_PATH_BLOCKED` — `2026-12-24T20:56Z`)
- **Finding:** Inspected all callers of `create_notification()` / `dispatch_push()` across `backend/app/`.
  - `backend/app/notifications.py` exposes only `GET /notifications`, `POST /notifications/devices`, `DELETE /notifications/devices/{device_id}`, and `POST /notifications/{notification_id}/read`.
  - `create_notification()` is called only from `agent_task_notifications.py` (agent/approval events) and `main.py:1126` (demo seeding of fake Tradebot approval/project/test-run rows).
- **Decision:** Stopped cleanly as **`TEST_PATH_BLOCKED`**. **Zero** pushes sent, **zero** approvals created, **zero** DB rows mutated, **zero** credentials extracted.
- **Preflight baseline recorded (redacted):**
  - `PRE_DEVICE_COUNT=3`: `device_2e62f7d9acbb` (`8931daeed965`), `device_4039c92a884a` (`feb4bb58160e`), `device_f8f5907ece46` (`0ce4776619c0`).
  - `PRE_NOTIFICATION_COUNT=16`, `PRE_AUDIT_COUNT=65`, `PRE_INVALIDATED_AUDIT_COUNT=0`.
  - Pixel 10 Pro Fold (`61191FDCG000KZ`): `Wi-Fi is disabled`, `POST_NOTIFICATIONS: granted=true`, `lastUpdateTime=2026-12-25 02:15:30`.
  - Disk free: `7,838,216 KiB` (`7.48 GiB`); `BACKEND_PID=98817`, `CLOUDFLARED_PID=58689`, local/public `/health=200`, unauth `/approvals=401`, `~/.cloudflared/config.yml` SHA-256 unchanged, `PORT_8000_FREE`.
- **Minimal separate authorization needed:** Either **(a)** authorize one harmless real staging approval/notification through the existing owner-authenticated approval flow (no agent execution) to trigger the real FCM sender, or **(b)** authorize adding a small owner-authenticated staging-only `POST /notifications/test-push` endpoint.

## Option B — Diagnostic Endpoint Implementation (`V155_DIAGNOSTIC_ENDPOINT_IMPLEMENTATION=CODE_TESTED`)
- Added disabled-by-default `POST /notifications/test-push` in `backend/app/notifications.py` (`POKET_STAGING_DIAGNOSTIC_PUSH_ENABLED=false` fail-closed; production rejected even when flag true; `require_owner`; `extra="forbid"` `device_id`-only request; durable SQLite rate limits `1/device/10m` and `5/owner/24h`; fixed non-actionable `DIAGNOSTIC_TEST` payload; zero approval/task/notification-row side effects; compare-and-delete only on structured `FCM_TOKEN_UNREGISTERED`).
- See `docs/master-blueprint/v1_55/V155_DIAGNOSTIC_PUSH_SECURITY_NOTE.md` (includes Android `ControlTowerMessagingService.kt` non-actionable compatibility note).
- Isolated tests (`backend/tests/test_v155_diagnostic_push.py` + regressions): `AIXION_DB_PATH=/tmp/v155_diag_test.db pytest tests/test_v155_diagnostic_push.py tests/test_v155_fcm_reliability.py tests/test_notifications.py tests/test_notification_kind_semantics.py tests/test_device_registration_repository.py -q` → **`67 passed, 4 skipped in 1.34s`**.
- **NOT deployed / NOT restarted / ZERO live FCM sends.** Staging remains PID `98817` (`DEVICES=3`, `NOTIFS=16`, `AUDITS=65` unchanged).

## Android Diagnostic Notification Handler (`V155_ANDROID_DIAGNOSTIC_HANDLER=CODE_TESTED`)
- Added `DiagnosticNotificationClassifier.kt` + wired `ControlTowerMessagingService.kt` to display exact `entity_type == "diagnostic_test"` AND `notification_kind == "DIAGNOSTIC_TEST"` (with valid `diag_*` correlation ID) on separate channel `aixion_staging_diagnostic` (fixed title/body, no approval deep link or action buttons, respects `POST_NOTIFICATIONS`). Existing approval routing unchanged.
- Targeted unit tests (`DiagnosticNotificationClassifierTest` + `ApprovalNotificationPreviewTest` via direct cached Gradle `8.10.2`, no APK build): **`8 tests, 8 passed, 0 failures, 0 errors, 0 skipped`** (`BUILD SUCCESSFUL in 1m 36s`, `EXIT_CODE=0`, disk min `5,621,496 KiB` / `5.36 GiB`).
- Not yet built into an APK or installed on Pixel; data-only background behavior requires live device verification after separate build/install approvals.
- **Offline staging diagnostic APK build (`V155_DIAGNOSTIC_APK_BUILD=PASS_VERIFIED` — `2026-12-24T21:51:52Z–21:53:13Z`):**
  - Command: `"$GRADLE_BIN" :app:assembleDebug -PAIXION_API_BASE_URL=https://staging-poket.aixionlab.com/ -PAIXION_FIREBASE_CONFIG_ENABLED=true --offline --no-daemon --console=plain` (direct Gradle `8.10.2`, existing isolated `/tmp/poket_v155_gradle_home_20261224T2030Z`).
  - Result: **`EXIT_CODE=0`**, `BUILD SUCCESSFUL in 1m 10s` (`ELAPSED_S=81`, `39 actionable tasks: 13 executed, 26 up-to-date`).
  - Artifact: `/Users/madhuram/AixionLab/poket-p0-m1-wt/mobile/android/app/build/outputs/apk/debug/app-debug.apk` (`12,989,983` bytes, `mtime=2026-12-25T03:23:05 IST`, SHA-256 **`38caca2b93422e30fdd26a7d4014799b2735fb97244ec022e69b943e1813cd23`**; replaced prior `9e0a0fe3...` at output path).
  - DEX inclusion proof (`5/5` True): `DiagnosticNotificationClassifier`, `aixion_staging_diagnostic`, `DIAGNOSTIC_TEST`, `diagnostic_test`, `Poket staging diagnostic`.
  - Identity: `com.aixion.controltower.debug`, `versionCode=1`, `versionName=0.1.0`, `minSdk=26`, `targetSdk=35`, `CN=Android Debug` (`8c8897c9...`), `AIXION_API_BASE_URL=https://staging-poket.aixionlab.com/`.
  - Disk: Before `11,015,828 KiB` (`10.50 GiB`) → min `10,699,556 KiB` (`10.20 GiB`) → after `10,724,192 KiB` (`10.23 GiB`). `LIVE_FCM_SENDS=0`, `STAGING_RESTART=NOT_RUN`.
- **In-place Pixel diagnostic APK install (`V155_PIXEL_DIAGNOSTIC_APK_INSTALL=PASS_VERIFIED` — `2026-12-24T21:57Z`):**
  - Target: Pixel 10 Pro Fold (`61191FDCG000KZ`, `Wi-Fi is disabled`, active default net `816`).
  - Command: `adb -s 61191FDCG000KZ install -r mobile/android/app/build/outputs/apk/debug/app-debug.apk` (SHA-256 `38caca2b93422e30fdd26a7d4014799b2735fb97244ec022e69b943e1813cd23`, signer `CN=Android Debug` / `8c8897c9...`) → **`Success`**.
  - Post-install: `lastUpdateTime=2026-12-25 03:27:10`, `POST_NOTIFICATIONS: granted=true`, `MainActivity` launched cleanly, **`HAS_LOGIN_SCREEN=False, HAS_AUTH_SHELL=True`** (session preserved), **`NO_CRASHES_DETECTED`**.
  - Disk: `10,720,736 KiB` (`10.22 GiB`) → `10,695,876 KiB` (`10.20 GiB`). `LIVE_FCM_SENDS=0`, `STAGING_RESTART=NOT_RUN`, `PRODUCTION_CHANGES=NONE`.
- **Option B staging-only deployment (`V155_DIAGNOSTIC_ENDPOINT_STAGING_DEPLOY=PASS_VERIFIED` — `2026-12-24T22:08:01Z`):**
  - Durable backup (`0600`, online SQLite API, `PRAGMA integrity_check=ok`): `/Users/madhuram/.poket-staging/backups/poket_staging.pre_option_b_20261224T220801Z.db` (`212,992` bytes, SHA-256 `bd1d6121472c3a5a7756a1f41dc1cc9c1cd1e440053585cb30b0b1ba454d0e42`) + `run-staging-backend.sh.pre_option_b_20261224T220801Z`.
  - Flag scope: Added only `export POKET_STAGING_DIAGNOSTIC_PUSH_ENABLED=true` to `~/.poket-staging/run-staging-backend.sh` (`0700`, staging-only).
  - Controlled restart: `PRE_PID=98817` → **`POST_PID=11327`** (ready in `3s`, single listener `127.0.0.1:18088`, `CLOUDFLARED_PID=58689` untouched).
  - No-send validation: `LOCAL_HEALTH=200`, `PUBLIC_HEALTH=200`, `LOCAL_UNAUTH_APPROVALS=401`, `PUBLIC_UNAUTH_APPROVALS=401`, `LOCAL_UNAUTH_TEST_PUSH=401`, `PUBLIC_UNAUTH_TEST_PUSH=401`, `backend.err.log` empty.
  - DB counts unchanged (`INTEGRITY=ok`): `device_registration=3`, `notification=16`, `approval_request=11`, `audit_event=65`, `invalidated=0`.
  - `LIVE_FCM_SENDS=0`, `PIXEL_ACTIONS=0`, `PRODUCTION_CHANGES=NONE`, disk free `11,130,452 KiB` (`10.61 GiB`).
- **Single live Pixel LTE diagnostic push (`PIXEL_FCM_DELIVERY=PASS_VERIFIED` — `2026-12-24T22:21:15.916Z` / `2026-12-25T03:51:15.916 IST`):**
  - `POST_ATTEMPTS=1`, `LIVE_FCM_SENDS=1`, `STALE_DEVICE_SENDS=0`, `PRODUCTION_CHANGES=NONE`.
  - Target: `device_4039c92a884a` ONLY (Pixel 10 Pro Fold `61191FDCG000KZ`, `Wi-Fi is disabled`, active default net `816` `MOBILE[LTE]`).
  - Request: `POST https://staging-poket.aixionlab.com/notifications/test-push` `{"device_id":"device_4039c92a884a"}` (no-redirect handler, 0 retries) → **`HTTP 200`**.
  - Sanitized response: `correlation_id="diag_7d733f6a089d"`, `provider_status="PROVIDER_ACCEPTED"`, `error_category=null`, `device_invalidated=false`, `handset_delivery_confirmed=false`.
  - Passive OS observation (`adb shell dumpsys notification --noredact`): **`NotificationRecord` matched exact `tag=poket_diag_diag_7d733f6a089d`**, `importance=3`, `contentIntent=null` (no approval deep link, no actions), `vis=0`, `android.title="Poket staging diagnostic"`, `android.text="Test notification — no action required"`, `when=1798150878600` (`~2.7s` end-to-end latency over pure LTE).
  - DB pre == post (`INTEGRITY=ok`): `device_registration=3`, `notification=16`, `approval_request=11`, `audit_event=65`, `invalidated=0`. Target `device_4039c92a884a` (`token_sha12=feb4bb58160e`) intact. Disk free `10,514,296 KiB` (`10.03 GiB`).
- **Live stale-token structured `UNREGISTERED` auto-purge (`PIXEL_FCM_UNREGISTERED_CLEANUP=PASS_VERIFIED` — `2026-12-24T22:23:08Z–22:23:11Z`):**
  - `device_2e62f7d9acbb` (`diag_0ed75be8d5e1`, `HTTP 200`): `provider_status="FAILED"`, **`error_category="FCM_TOKEN_UNREGISTERED"`**, **`device_invalidated=true`**, audited via `audit_433d08c2caa5` (`actor="system:fcm"`, `source="diagnostic_test_push"`).
  - `device_f8f5907ece46` (`diag_3b9d68164144`, `HTTP 200`): `provider_status="FAILED"`, **`error_category="FCM_TOKEN_UNREGISTERED"`**, **`device_invalidated=true`**, audited via `audit_c4ae17f7ca0f` (`actor="system:fcm"`, `source="diagnostic_test_push"`).
  - DB counts: `device_registration`: **`3 → 1`**, `audit_event`: **`65 → 67`** (`+2` invalidation events), `notification`: `16 → 16`, `approval_request`: `11 → 11`.
  - Healthy device preserved: **`device_4039c92a884a`** (`token_sha12="feb4bb58160e"`) is now the sole active registration on staging.

## Gate States

| Gate | Status | Notes |
|---|---|---|
| `BACKEND_FCM_RELIABILITY` | **`UNIT_TESTS_PASS`** | `61 passed, 4 skipped in 1.55s` (isolated DB) |
| `STAGING_ROLLOUT` | **`PASS_VERIFIED`** | Live on PID `98817` (`2026-12-24T20:00:27Z`) |
| `STAGING_HEALTH` | **`PASS_VERIFIED`** | Local & public `/health` → `200` |
| `STAGING_AUTH_NEGATIVE` | **`PASS_VERIFIED`** | Local & public unauth `/approvals` → `401` |
| `PRODUCTION_ISOLATION` | **`PASS_VERIFIED`** | `config.yml` SHA-256 unchanged, `PORT_8000_FREE` |
| `ROLLBACK_READY` | **`PASS_VERIFIED`** | `0600` backup `PRAGMA integrity_check: ok` (`3` devices) |
| `ANDROID_FCM_REFRESH_COMPILE` | **`CODE_TESTED`** | `:app:compileDebugKotlin` succeeded on JDK 17 |
| `ANDROID_FCM_REFRESH_UNIT_TESTS` | **`PASS_VERIFIED`** | Option 1: `PushDeviceRegistrationRefreshTest` `5/5` passed (`EXIT_CODE=0`, `4m 47s`, disk min `6.54 GiB`) |
| `V155_DEBUG_APK_BUILD` | **`PASS_VERIFIED`** | Direct Gradle `8.10.2` (`EXIT_CODE=0`, `5m 54s`, `12,986,886` B, SHA-256 `9e0a0fe35bebd814c22fe9bded2f3f9e5711b7a2def0926ac550350621d00740`, staging URL + debug cert verified) |
| `PIXEL_FOREGROUND_REFRESH` | **`PASS_VERIFIED`** | In-place `adb install -r` on Pixel 10 Pro Fold (pure LTE, no logout) auto-refreshed `device_4039c92a884a` at `2026-12-24T20:45:32.222835Z` |
| `PIXEL_FCM_DELIVERY` | **`PASS_VERIFIED`** | `diag_7d733f6a089d` (`HTTP 200`, `PROVIDER_ACCEPTED`) observed in Pixel OS `dumpsys notification` (`tag=poket_diag_diag_7d733f6a089d`, `contentIntent=null`, exact title/body, pure LTE, `~2.7s`) |
| `PIXEL_FCM_UNREGISTERED_CLEANUP` | **`TEST_PATH_BLOCKED`** | Option B endpoint implemented, **not deployed** yet; 0 live sends, 0 deletions |
| `V155_DIAGNOSTIC_ENDPOINT_IMPLEMENTATION` | **`CODE_TESTED`** | `POST /notifications/test-push` disabled by default; `67 passed, 4 skipped` |
| `V155_ANDROID_DIAGNOSTIC_HANDLER` | **`CODE_TESTED`** | `DiagnosticNotificationClassifierTest` `4/4` + `ApprovalNotificationPreviewTest` `4/4` passed |
| `V155_DIAGNOSTIC_APK_BUILD` | **`PASS_VERIFIED`** | Offline Gradle `8.10.2` (`1m 10s`, `12,989,983` B, SHA-256 `38caca2b...`, `5/5` DEX hits) |
| `V155_PIXEL_DIAGNOSTIC_APK_INSTALL` | **`PASS_VERIFIED`** | `adb -s 61191FDCG000KZ install -r` → `Success`; session preserved, `POST_NOTIFICATIONS: granted=true`, no crashes |
| `V155_DIAGNOSTIC_ENDPOINT_STAGING_DEPLOY` | **`PASS_VERIFIED`** | Live on PID `11327` (`2026-12-24T22:08:01Z`), staging-only flag enabled, unauth `POST /notifications/test-push=401`, `0` sends |
| `PIXEL_FCM_UNREGISTERED_CLEANUP` | **`PASS_VERIFIED`** | Both stale rows (`device_2e62f7d9acbb`, `device_f8f5907ece46`) returned structured `FCM_TOKEN_UNREGISTERED` and auto-purged (`3→1`, `audit_event` `65→67`); healthy `device_4039c92a884a` preserved |
| `A3_CLEAN_MAC_PKG` | **`PASS_VERIFIED`** | Historical v1.54 proof preserved unchanged |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** | Unchanged |
| `PUBLIC_DISTRIBUTION` | **`BLOCKED`** | Requires Developer ID signing, notarization, 24/7 hosting, CI |
