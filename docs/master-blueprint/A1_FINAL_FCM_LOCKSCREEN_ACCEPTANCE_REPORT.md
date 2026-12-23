# Poket A1 Final FCM Lock-Screen Acceptance Report

**Date (UTC):** 2026-12-23
**Branch:** `feat/poket-delivery-slice-v1`
**Base Commit:** `f99b11ff7a70133cdc63ea1f8bb082a2f511ce0b` (v1.30)
**A1 Verdict:** **`PASS_VERIFIED`**

## Summary

All strict A1 acceptance criteria are now independently verified for the **same fresh approval (`approval_31da2b81e353`)**:

1. **Genuine `agy` native approval created while physical Pixel 10 Pro Fold was locked on pure cellular:** `PASS`
2. **Automatic inline outbox dispatch invoked by application (zero manual `_send_fcm_to_token` call):** `PASS` (`notification_be08974226b0`, `push_status: "SENT"`, `push_attempts: 1`, `push_error: null`)
3. **Android received & displayed notification while app was frozen & screen locked:** `PASS` (`AixionFCM: Push received`, `NotificationRecord(id=1178675917, channel=aixion_agent_tasks, importance=4, vis=PRIVATE)`)
4. **Founder explicitly confirmed lock-screen banner visibly appeared before opening Poket:** `PASS` (`yes`)
5. **Founder explicitly confirmed tapping the notification deep-linked directly to `approval_31da2b81e353`:** `PASS` (`yes`, corroborated by `ActivityTaskManager: START u0 ... MainActivity (has extras) ... realCallingUid=10259`)
6. **Approving resumed the exact same original `agy` session and produced expected marker:** `PASS` (`A1F_AUTOMATIC_FCM_LOCKSCREEN_OK`, hook `decision: "auto_approve"`, exit `0` / `DONE`)
7. **Security invariants & cleanup verified:** `PASS` (replay `APPROVE` `409`, conflicting `DENY` `409`, token revoke `200` → post-revoke `401`, all staging daemons/files cleaned, ports `18088` & `8000` free, `cloudflared` untouched, Pixel Wi-Fi restored)

No production code changes were required — the v1.30 gap was solely omitting `AIXION_PUSH_DISPATCH_ENABLED=true` on the isolated `AIXION_PROFILE=test` staging process.

## Preflight & Configuration Evidence

- **Branch / Base HEAD:** `feat/poket-delivery-slice-v1` @ `f99b11ff7a70133cdc63ea1f8bb082a2f511ce0b` (clean tree)
- **Settings interpretation (`backend/app/settings.py`):**
  - `AIXION_OUTBOX_DISPATCH_MODE` defaults to `"inline"` (starts `notification_dispatch_loop()` in `main.py:679–682` when `push_dispatch_enabled=True`).
  - `AIXION_PUSH_DISPATCH_ENABLED` defaults to `false`; explicitly set to `true` on staging PID `33830`.
- **Verified runtime env flags on PID `33830` (secrets redacted):**
  - `AIXION_PROFILE=test`
  - `AIXION_AUTH_ENABLED=true`
  - `AIXION_OUTBOX_DISPATCH_MODE=inline`
  - `AIXION_PUSH_DISPATCH_ENABLED=true`
  - `AIXION_FCM_PROJECT_ID=poket-control-tower`
  - Private Google credentials present at `/tmp/poket_remote_b04/firebase-service-account.json` (`0600`, contents never logged/committed)
- **Isolated staging endpoint:** `https://inductile-saberlike-elfriede.ngrok-free.dev` → `127.0.0.1:18088` (disposable SQLite `/tmp/poket_a1f_staging/a1f.sqlite3`)
- **Unauthenticated fail-closed check:** `GET /approvals` → `401` (`Missing bearer token`)
- **Android APK:** `com.aixion.controltower.debug`, SHA-256 `a1b59e0898831757e9acefbf7f7ea9f2b1570dbfbaf0fa593a96924b3e10a8f2`, built with `-PAIXION_FIREBASE_CONFIG_ENABLED=true` (`processDebugGoogleServices` executed)
- **Android notification permission & channel:**
  - `android.permission.POST_NOTIFICATIONS: granted=true`
  - Channel `aixion_agent_tasks`: `mImportance=4` (HIGH), `mShowBadge=true`, `mDeleted=false`, `Delegate: com.google.android.gms enabled=true`
  - Lock-screen visibility in `ControlTowerMessagingService.kt`: `NotificationCompat.VISIBILITY_PRIVATE`
- **Cellular isolation prior to launch:**
  - `wifi_on=0` (prior state `1`, restored to `1` on cleanup)
  - `adb reverse --list`: empty
  - Lock state: `showing=true mDreamingLockscreen=true`
- **Fresh FCM device registration:** `device_9f65cfad7403` (`user_99ab61741e78`, `workspace_8dfa9aa2d429`, `token: <redacted:len=142>`)

## Stage-by-Stage Timeline (Fresh Approval `approval_31da2b81e353`)

| Stage | Timestamp (UTC / IST) | Independent Evidence |
|---|---|---|
| App frozen while locked | `01:45:31.695` IST | `ActivityManager: freezing 16182 com.aixion.controltower.debug` |
| Genuine `agy` hook creates approval | `20:15:38.118494Z` | `approval_31da2b81e353`, `audit_f8d6b752a59f: approval.created_by_agent` |
| Outbox created & auto-dispatched | `20:15:38.122727Z` | `notification_be08974226b0`, `push_status: "SENT"`, `push_attempts: 1`, `push_error: null` *(zero manual send)* |
| Secondary notification auto-dispatched | — | `notification_1a91f292503b`, `push_status: "SENT"`, `push_attempts: 1`, `push_error: null` |
| FCM unfroze app on Pixel | `01:45:41.358` IST | `ActivityManager: sync unfroze 16182 com.aixion.controltower.debug for 3` |
| Android app received FCM data push | `01:45:41.427` IST | `I AixionFCM: Push received` |
| Android displayed lock-screen notif | `01:45:41.743` IST | `NotificationRecord(id=1178675917, channel=aixion_agent_tasks, importance=4, vis=PRIVATE)`, `seen=true` |
| Founder saw banner before opening app | confirmed | Founder reply: **`yes`** |
| Notification tapped → deep-link launch | `01:46:05.740` IST | `ActivityTaskManager: START u0 {flg=0x24000000 xflg=0x4 cmp=com.aixion.controltower.debug/com.aixion.controltower.MainActivity (has extras)} ... realCallingUid=10259` + founder reply: **`yes`** |
| Founder approved `approval_31da2b81e353` | `20:16:11.213663Z` | `audit_fc9f2eaaa2f6: approval.decision`, status `APPROVED` |
| Hook claimed delivery once | `20:16:12.964634Z` | `audit_83a6f9316589: approval.delivery_claimed`, hook stderr `decision: "auto_approve"` |
| Same `agy` session resumed & finished | `01:46:15` IST | Marker `agy_a1f_lockscreen_ok.txt` = `A1F_AUTOMATIC_FCM_LOCKSCREEN_OK`, exit `0`, stdout `DONE` |
| Token revoked | `20:16:23.884124Z` | `audit_30ebb9003bcb: agent.token_revoked` (`200`), post-revoke probe `401` |

## Distinguished Stages (No Conflation)

- **Server dispatched (`SENT`):** Independently verified in SQLite (`push_status="SENT"`, `push_attempts=1`, `push_error=null`).
- **Firebase HTTP v1 accepted:** Implicitly confirmed by `push_status="SENT"` with zero error and verified by downstream delivery.
- **Android received:** Independently verified via `adb logcat` (`I AixionFCM: Push received`).
- **Android displayed:** Independently verified via `dumpsys notification` + `NotifAttentionHelper: buzzBeepBlinkLocked` (`importance=4`, `vis=PRIVATE`, `seen=true`).
- **Founder visually saw banner before opening app:** Explicitly confirmed by founder (`yes`).
- **Notification tap deep-linked to exact approval:** Verified by `ActivityTaskManager` SystemUI launch (`realCallingUid=10259`, `has extras`) + explicit founder confirmation (`yes`).

## Security Checks & Prior A1 Evidence Preserved

- **Replay `APPROVE` (`approval_31da2b81e353`):** `409` (`Approval cannot transition from APPROVED to APPROVED`)
- **Conflicting `DENY` (`approval_31da2b81e353`):** `409` (`Approval cannot transition from APPROVED to DENIED`)
- **Token revoke (`POST /agents/agent_adc759012f52/token/revoke`):** `200`
- **Post-revoke agent probe:** `401` (`Invalid or expired session`)
- **Prior A1 Codex `0.180.0` public HTTPS 8s timeout (v1.30, unchanged):** `approval_0f59e049d6a0`, `EXPIRED`/`deny`, marker absent, late/replay/conflicting/stale-fp `409`, revoke `200` → `401` (`PASS`).
- **Prior A2 real PostgreSQL 17.11 + pairing (v1.29, unchanged):** `390/390` PG suite passed, transactional `FOR UPDATE` pairing (`PASS_VERIFIED`).

## Cleanup & Isolation Verification

- Disposable `ngrok` (`task-6092`) and `uvicorn` (`task-6103`) stopped.
- `/tmp/poket_a1f_staging` removed.
- `PORT_18088_FREE`, `PORT_8000_FREE`.
- `NO_CLOUDFLARED_RUNNING`; `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`).
- `adb reverse --list` empty.
- Pixel Wi-Fi restored (`wifi_on=1`).
- No test marker outside disposable temp paths.
- Zero production files, secrets, tokens, or credentials modified or committed.
- Paid spend: `$0`. All repos remain private.

## Next Recommendation

With **A2 (`PASS_VERIFIED`)** and **A1 (`PASS_VERIFIED`)** both closed, the next authorized milestone is **A3 (Android UI + Bridge integration)**, subject to explicit owner approval for any `bridge/` build-scope amendment in `docs/build-scope.json`.
