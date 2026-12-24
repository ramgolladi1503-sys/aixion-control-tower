# Poket P0-M1 v1.55 — FCM Device Registration & Delivery Reliability Report

- **Date (UTC):** `2026-12-24` (local IST `2026-12-25`)
- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private)
- **Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Baseline commit:** `0cc058a3971ebf8b4b3d70129ceebc4d1c7c7675` (v1.54, `A3_CLEAN_MAC_PKG=PASS_VERIFIED`)
- **Implementation commit:** `8d5e890e395d7498ad8ff69843c98974544b0c48`
- **Production isolation:** `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`), `PORT_8000_FREE`.

## Workstream A — Root Cause Table

| Defect | Location | Exact Root Cause | v1.54 Evidence |
|---|---|---|---|
| Stale `UNREGISTERED` tokens never auto-purged | `backend/app/notifications.py:395-401` | Checked only `error.status == "UNREGISTERED"`. In FCM HTTP v1, `error.status` is `"NOT_FOUND"` while `"UNREGISTERED"` is inside `error.details[].errorCode` (`type.googleapis.com/google.firebase.fcm.v1.FcmError`). | `notification_00d6592e573f` and `notification_122779672d8a` recorded `"FCM_ERROR_404 \| FCM_ERROR_404"` and left stale tokens active. |
| Bare 404 ambiguity & missing structured error classes | `backend/app/notifications.py:390-402, 568-575` | `SENDER_ID_MISMATCH`, `THIRD_PARTY_AUTH_ERROR`, `QUOTA_EXCEEDED`, `UNAVAILABLE`, and `INTERNAL` were collapsed to `FCM_ERROR_<code>`. | `PARTIAL_DELIVERY` on `approval_0baa0f2a0c92` (`notification_3fd057d69035`). |
| Expired `APPROVAL_REQUIRED` pushes eligible for retry | `backend/app/notifications.py:598-606` | `dispatch_one_due_push()` did not skip expired or non-`PENDING_REVIEW` approvals before claiming/retrying. | Hardening gap identified in Workstream A. |
| Android FCM token only refreshed on login / permission panel | `AuthRepository.kt:126`, `NotificationPermissionPanel.kt:111` | Reopening an already-authenticated app after an APK update or `onNewToken` never called `registerCurrentDevice()`. | Pixel updated `com.aixion.controltower.debug` at `16:23 IST` with no new `device_registration` until manual logout/login. |

## Validation Continuation Findings

### Backend Compatibility Fix (`backend/tests/test_notifications.py:415-420`)
- Reproduced `test_agent_task_approval_push_targets_the_linked_approval` in isolated `/tmp/v155_val.db`.
- **Conclusion:** Obsolete test assertion (pre-v1.44), **not** an implementation regression. `notification_kind` is required by Android `ControlTowerMessagingService.kt` and `ApprovalNotificationPreview.kt`.
- Updated the assertion to include `"notification_kind": "STATUS_UPDATE"` (matching `_notification_kind("Approval needed")`).
- **Full isolated suite result (`UNIT_TESTS_PASS`):**
  `AIXION_DB_PATH=/tmp/v155_val.db pytest tests/test_v155_fcm_reliability.py tests/test_notifications.py tests/test_notification_kind_semantics.py tests/test_device_registration_repository.py -q` → **`61 passed, 4 skipped in 1.21s`**, **`LEAKED_V155_ROWS_IN_RUNTIME_DB=0`**.

### Android Gradle Diagnostics
- Disk free on `/System/Volumes/Data`: **`8.6Gi` (`96%` used)**.
- Missing local cache artifacts (confirmed absent, not a network failure):
  - `~/.gradle/caches/modules-2/files-2.1/org.jetbrains.kotlinx/kotlinx-coroutines-bom/1.8.1/`
  - `~/.gradle/caches/modules-2/files-2.1/org.jetbrains.kotlin/kotlin-gradle-plugin/1.9.25/`
- `:app:compileDebugKotlin` **succeeded** on `temurin-17.jdk` + `ANDROID_HOME=$HOME/Library/Android/sdk`.
- `:app:compileDebugUnitTestKotlin` **`NOT_RUN` / blocked** by those missing cache entries. No broad cache wipe or retry loop performed.

### Staging Read-Only Inspection (`STAGING_NOT_DEPLOYED`)
- LaunchAgent: `com.aixion.poket-staging-backend`, PID `59187`, elapsed `11:32:13` (started **before** v1.55 commit `8d5e890`).
- Entry point: `/Library/Frameworks/Python.framework/Versions/3.14/bin/python3 -m uvicorn app.main:app --host 127.0.0.1 --port 18088 --log-level warning` in `/Users/madhuram/AixionLab/poket-p0-m1-wt/backend` (no `--reload`).
- Existing `device_registration` rows (`3` total, **not** manually deleted):
  - `device_f8f5907ece46` (`updated_at: 2026-12-24T08:00:06Z`, `token_sha12: 0ce4776619c0`) — pre-update; returned `FCM_ERROR_404` on pre-v1.55 backend (will be classified by v1.55 structured parser after rollout).
  - `device_2e62f7d9acbb` (`updated_at: 2026-12-24T08:26:08Z`, `token_sha12: 8931daeed965`) — pre-update; returned `FCM_ERROR_404` on pre-v1.55 backend.
  - `device_4039c92a884a` (`updated_at: 2026-12-24T19:06:26Z`, `token_sha12: feb4bb58160e`) — fresh Pixel LTE token from v1.54.

## Reversible Staging Rollout & Pixel Validation Checklist (Awaiting Operator Approval)
1. **Rollback baseline:** Note current commit (`0cc058a` prior to v1.55) so `git checkout 0cc058a -- backend/app/notifications.py` + LaunchAgent restart restores pre-v1.55 behavior immediately. Back up `~/.poket-staging/data/poket_staging.db` (mode `0600`).
2. **Restart staging only:** `launchctl kickstart -k gui/$(id -u)/com.aixion.poket-staging-backend` (do **not** touch `cloudflared` or port `8000`).
3. **Smoke tests:** `GET https://staging-poket.aixionlab.com/health` → `200`; unauthenticated `GET /approvals` → `401`.
4. **Pixel check (optional, separately authorized):** Verify fresh `device_registration` metadata after foreground reopen on new APK (no raw tokens).
5. **Stale-token cleanup check (next separately authorized approval only):** Confirm `notification.device_token_invalidated` audit events only for tokens Firebase explicitly returns `UNREGISTERED` for, and healthy `device_4039c92a884a` remains active.
6. **Rollback criteria:** Any `/health` != `200`, unexpected `5xx` in staging logs, or purge of healthy `device_4039c92a884a`.

### Staging Rollout Execution (`PASS_VERIFIED` — `2026-12-24T20:00:27Z`)
- **Rollback backup (`0600`):** `/Users/madhuram/.poket-staging/backups/poket_staging.pre_v155_20261224T200019Z.db` (`212,992` bytes).
- **Code loaded:** Confirmed `_classify_fcm_error_response()` (line 339) and `_is_expired_actionable_approval()` (line 617) in `/Users/madhuram/AixionLab/poket-p0-m1-wt/backend/app/notifications.py` (`cwd` of LaunchAgent PID).
- **Restart:** `launchctl kickstart -k gui/$(id -u)/com.aixion.poket-staging-backend` (`PRE_PID=59187` → `POST_PID=98817`, `READY_AFTER_SECONDS=3`, single listener on `127.0.0.1:18088`).
- **`cloudflared` untouched:** `CLOUDFLARED_PID=58689` before and after.
- **Smoke checks:** `LOCAL_HEALTH=200`, `PUBLIC_HEALTH=200`, `LOCAL_UNAUTH_APPROVALS=401`, `PUBLIC_UNAUTH_APPROVALS=401`, `backend.err.log` empty.
- **Device registrations unchanged (`3/3`):** `device_2e62f7d9acbb` (`8931daeed965`), `device_4039c92a884a` (`feb4bb58160e`), `device_f8f5907ece46` (`0ce4776619c0`). Zero approvals/pushes triggered.
- **Production isolation:** `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`), `PORT_8000_FREE`.

## Gate States

| Gate | Status | Notes |
|---|---|---|
| `BACKEND_FCM_RELIABILITY` | **`UNIT_TESTS_PASS`** | `61 passed, 4 skipped in 1.21s` (isolated DB, 0 leaked rows) |
| `ANDROID_FCM_REFRESH_COMPILE` | **`CODE_TESTED`** | `:app:compileDebugKotlin` succeeded on JDK 17 |
| `ANDROID_FCM_REFRESH_UNIT_TESTS` | **`NOT_RUN`** | Missing local Gradle cache entries; `8.6Gi` free disk |
| `STAGING_ROLLOUT` | **`PASS_VERIFIED`** | Restarted `PRE_PID=59187` → `POST_PID=98817` (`2026-12-24T20:00:27Z`); ready in `3s` |
| `STAGING_HEALTH` | **`PASS_VERIFIED`** | Local & public `/health` → `200` |
| `STAGING_AUTH_NEGATIVE` | **`PASS_VERIFIED`** | Local & public unauth `/approvals` → `401` |
| `ROLLBACK_READY` | **`PASS_VERIFIED`** | `0600` DB backup + `git checkout 0cc058a -- backend/app/notifications.py` |
| `PIXEL_VERIFICATION` | **`NOT_RUN`** | Deferred until Gradle repair + APK build + operator approval |
| `A3_CLEAN_MAC_PKG` | **`PASS_VERIFIED`** | Historical v1.54 proof preserved unchanged |
| `PK08_HOSTED_CI` | **`PARTIAL_BLOCKED`** | Unchanged |
| `PUBLIC_DISTRIBUTION` | **`BLOCKED`** | Requires Developer ID signing, notarization, 24/7 hosting, CI |
