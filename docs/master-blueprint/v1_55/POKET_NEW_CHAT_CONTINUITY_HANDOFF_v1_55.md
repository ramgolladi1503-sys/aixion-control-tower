# Poket New Chat Continuity Handoff — v1.55

## CURRENT AUTHORITY
- **Repository:** `ramgolladi1503-sys/aixion-control-tower` (private, `$0` spend)
- **Active Branch:** `feat/poket-p0-m1-remote-control-tower`
- **Worktree:** `/Users/madhuram/AixionLab/poket-p0-m1-wt`
- **Staging:** `https://staging-poket.aixionlab.com/` (`127.0.0.1:18088`, LaunchAgent PID **`98817`**, restarted `2026-12-24T20:00:27Z` with v1.55; `cloudflared` PID `58689` untouched)
- **Protected Production (untouched):** `aixioncontroltower.aixionlab.com`, port `8000` (`PORT_8000_FREE`), `~/.cloudflared/config.yml` SHA-256 `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`.

## v1.55 Validation Summary
- **Backend (`UNIT_TESTS_PASS`):** Fixed obsolete assertion in `backend/tests/test_notifications.py:415-420` (missing `"notification_kind": "STATUS_UPDATE"`). Full isolated suite: **`61 passed, 4 skipped in 1.21s`**, **`LEAKED_V155_ROWS_IN_RUNTIME_DB=0`**.
- **Android (`PASS_VERIFIED` unit tests & APK build):** `PushDeviceRegistrationRefreshTest` passed **`5/5`**. Direct cached `Gradle 8.10.2` `:app:assembleDebug` in isolated `/tmp/poket_v155_gradle_home_20261224T2030Z` (`1.0G`, intact, `0` deletions) succeeded (`EXIT_CODE=0`, `5m 54s`, disk min `5.67 GiB`). Fresh APK: `12,986,886` B, SHA-256 **`9e0a0fe35bebd814c22fe9bded2f3f9e5711b7a2def0926ac550350621d00740`**, `com.aixion.controltower.debug`, `AIXION_API_BASE_URL=https://staging-poket.aixionlab.com/`, `CN=Android Debug`.
- **Staging (`PASS_VERIFIED`):** Live on PID `98817` (`cloudflared` PID `58689` untouched); local/public `/health` `200`, unauth `/approvals` `401`, `0600` backup `PRAGMA integrity_check: ok`.
- **Backend regressions (`UNIT_TESTS_PASS`):** `61 passed, 4 skipped in 1.55s` in isolated `/tmp/v155_final_val.db`.
- **Pixel (`PIXEL_FOREGROUND_REFRESH=PASS_VERIFIED` / `PIXEL_FCM_UNREGISTERED_CLEANUP=NOT_RUN`):** Installed v1.55 debug APK (`adb install -r`, SHA-256 `9e0a0fe3...`) on Pixel 10 Pro Fold (`Wi-Fi is disabled`, `MOBILE[LTE]`, `POST_NOTIFICATIONS: granted=true`). Without logging out, `device_4039c92a884a` automatically refreshed at **`2026-12-24T20:45:32.222835Z`** (`POST_DEVICE_COUNT=3`, idempotent). No live approval triggered yet.
- **`A3_CLEAN_MAC_PKG=PASS_VERIFIED`** preserved from v1.54.

## One Next Operator Action
On the next separately authorized approval/notification, confirm that the two stale pre-update tokens (`device_2e62f7d9acbb`, `device_f8f5907ece46`) auto-purge with `notification.device_token_invalidated` while healthy `device_4039c92a884a` stays active — then proceed to **v1.56 self-service Bridge installer onboarding**.
