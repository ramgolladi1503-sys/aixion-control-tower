# Poket New Chat Continuity Handoff — v1.55

## CURRENT AUTHORITY
- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private, `$0` spend)
- **Active Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Worktree:** `/Users/madhuram/AixionLab/poket-p0-m1-wt`
- **Staging:** `https://staging-poket.aixionlab.com/` (`127.0.0.1:18088`, LaunchAgent PID **`11327`**, restarted `2026-12-24T22:08:01Z` with Option B `POKET_STAGING_DIAGNOSTIC_PUSH_ENABLED=true` staging-only; `cloudflared` PID `58689` untouched)
- **Protected Production (untouched):** `aixioncontroltower.aixionlab.com`, port `8000` (`PORT_8000_FREE`), `~/.cloudflared/config.yml` SHA-256 `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`.

## v1.55 Validation Summary
- **Backend (`UNIT_TESTS_PASS`):** Fixed obsolete assertion in `backend/tests/test_notifications.py:415-420` (missing `"notification_kind": "STATUS_UPDATE"`). Full isolated suite: **`61 passed, 4 skipped in 1.21s`**, **`LEAKED_V155_ROWS_IN_RUNTIME_DB=0`**.
- **Android (`PASS_VERIFIED` unit tests & APK build):** `PushDeviceRegistrationRefreshTest` passed **`5/5`**. Direct cached `Gradle 8.10.2` `:app:assembleDebug` in isolated `/tmp/poket_v155_gradle_home_20261224T2030Z` (`1.0G`, intact, `0` deletions) succeeded (`EXIT_CODE=0`, `5m 54s`, disk min `5.67 GiB`). Fresh APK: `12,986,886` B, SHA-256 **`9e0a0fe35bebd814c22fe9bded2f3f9e5711b7a2def0926ac550350621d00740`**, `com.aixion.controltower.debug`, `AIXION_API_BASE_URL=https://staging-poket.aixionlab.com/`, `CN=Android Debug`.
- **Staging (`PASS_VERIFIED`):** Live on PID `98817` (`cloudflared` PID `58689` untouched); local/public `/health` `200`, unauth `/approvals` `401`, `0600` backup `PRAGMA integrity_check: ok`.
- **Backend regressions (`UNIT_TESTS_PASS`):** `61 passed, 4 skipped in 1.55s` in isolated `/tmp/v155_final_val.db`.
- **Pixel diagnostic APK install (`V155_PIXEL_DIAGNOSTIC_APK_INSTALL=PASS_VERIFIED`):** Installed `app-debug.apk` (SHA-256 `38caca2b...`, signer `8c8897c9...`) in-place via `adb -s 61191FDCG000KZ install -r` → `Success` (`lastUpdateTime=2026-12-25 03:27:10`, `POST_NOTIFICATIONS: granted=true`, `Wi-Fi is disabled`, `HAS_LOGIN_SCREEN=False`, `HAS_AUTH_SHELL=True`, `NO_CRASHES_DETECTED`). `LIVE_FCM_SENDS=0`, `STAGING_RESTART=NOT_RUN`, `PRODUCTION_CHANGES=NONE`.
- **Diagnostic APK build (`V155_DIAGNOSTIC_APK_BUILD=PASS_VERIFIED`):** Offline direct Gradle `8.10.2`, `12,989,983` B, `5/5` DEX hits.
- **Option B staging deploy (`V155_DIAGNOSTIC_ENDPOINT_STAGING_DEPLOY=PASS_VERIFIED`):** Live on PID `11327` (`3s` ready), `0600` backup `bd1d6121...` (`integrity=ok`), local/public `/health=200`, unauth `/approvals=401`, unauth `POST /notifications/test-push=401`, DB counts unchanged (`3/16/11/65/0`), `LIVE_FCM_SENDS=0`, `PIXEL_ACTIONS=0`, `PRODUCTION_CHANGES=NONE`.
- **Live Pixel LTE diagnostic push (`PIXEL_FCM_DELIVERY=PASS_VERIFIED`):** `POST /notifications/test-push` for `device_4039c92a884a` ONLY (`POST_ATTEMPTS=1`, `LIVE_FCM_SENDS=1`, `STALE_DEVICE_SENDS=0`) → **`HTTP 200`**, `correlation_id=diag_7d733f6a089d`, `PROVIDER_ACCEPTED`. Observed in Pixel OS `dumpsys notification --noredact` (`tag=poket_diag_diag_7d733f6a089d`, `contentIntent=null`, `importance=3`, exact title/body, pure LTE, `~2.7s`). DB pre == post (`3/16/11/65/0`).
- **Stale-token cleanup (`PIXEL_FCM_UNREGISTERED_CLEANUP=PASS_VERIFIED`):** Both stale rows (`device_2e62f7d9acbb` / `diag_0ed75be8d5e1` / `audit_433d08c2caa5` and `device_f8f5907ece46` / `diag_3b9d68164144` / `audit_c4ae17f7ca0f`) returned structured `FCM_TOKEN_UNREGISTERED` and auto-purged (`device_registration` `3→1`, `audit_event` `65→67`, `notification=16`, `approval_request=11`). Healthy `device_4039c92a884a` (`token_sha12=feb4bb58160e`) is now the sole active registration on staging.
- **`A3_CLEAN_MAC_PKG=PASS_VERIFIED`** preserved from v1.54.

## One Next Operator Action
**v1.55 FCM reliability is fully closed (`PASS_VERIFIED` end-to-end).** Ready to proceed to **v1.56 self-service Bridge installer onboarding**.
