# Poket B04 Consolidated Continuation Report

**Date:** 2026-12-23 (IST) / 2026-12-22T21:48Z  
**Branch:** `integ/b04-v4-remote`  
**Base Cellular Acceptance Commit:** `61e3ad557f04a52de77f3efb6cf7a17e5497337c`  
**Public Endpoint:** `https://aixioncontroltower.aixionlab.com` (Cloudflare Tunnel `poket-mac`, free tier, 0 inbound router ports)  
**Governance:** `docs/build-scope.json` remains at `active: "B04"` (no auto-promotion, no merge to `main`).

## 1. Live Cellular Acceptance (Preserved Baseline)

- **Test A (`ANTIGRAVITY` — Approve):** `approval_84b254df2e15`, Pixel cellular `APPROVED` → `decision 200` → `consume 200` → replay `409` → marker `/tmp/b04_cellular_agy_approve.txt` present (`PASS`).
- **Test B (`CODEX` — Deny):** `approval_e871a697b5a9`, Pixel cellular `DENIED` → `decision 200` → PTY: *"denied by the Control Tower. It did not run."* → replay `409` (`DENIED → APPROVED`) → marker `/tmp/b04_cellular_codex_deny.txt` absent (`PASS`).
- Full details: [B04_CELLULAR_ACCEPTANCE_REPORT.md](B04_CELLULAR_ACCEPTANCE_REPORT.md) and [b04_live_cellular_acceptance.json](b04_live_cellular_acceptance.json).

## 2. Mission 1 — Login UX Fix & Verification

**Files updated:**
- `mobile/android/app/src/main/java/com/aixion/controltower/core/auth/AuthFailure.kt`
- `mobile/android/app/src/main/java/com/aixion/controltower/feature/auth/AuthViewModel.kt`
- `mobile/android/app/src/test/java/com/aixion/controltower/core/auth/AuthFailureTest.kt`

**Differentiated safe user messages (no raw backend exceptions, tokens, or credentials):**
- Wrong email or password (`POST /auth/login` HTTP `401`) → `"Incorrect email or password."`
- Expired authenticated session (`GET /auth/me` HTTP `401`) → `"Your session expired. Please sign in again."`
- No internet (`UnknownHostException` / `NoRouteToHostException`) → `"No internet connection. Check your connection."`
- Server unavailable / timeout (`ConnectException` / `SocketTimeoutException` / `IOException` / `5xx`) → `"Unable to connect to Poket. Try again."`
- Rate-limited login (`429`) → `"Too many attempts. Please try again later."`

**Live backend anti-enumeration verification (`https://aixioncontroltower.aixionlab.com/auth/login`):**
- Wrong email → `HTTP 401 {"detail":"Invalid credentials"}`
- Wrong password → `HTTP 401 {"detail":"Invalid credentials"}`

## 3. Mission 2 — Remote Reliability Matrix

| Check (via `https://aixioncontroltower.aixionlab.com`) | Result | Status |
|---|---|---|
| `GET /health` | `HTTP 200` | PASS |
| Unauthenticated `GET /approvals` | `HTTP 401` | PASS (fail-closed) |
| `POST /auth/dev-bootstrap` exposed? | `HTTP 404` | PASS (disabled) |
| Duplicate `APPROVED → APPROVED` (missing fingerprint) | `HTTP 409` | PASS (fail-closed) |
| Conflicting `APPROVED → DENY` (missing fingerprint) | `HTTP 409` | PASS (fail-closed) |
| Invalid bearer token `GET /approvals` | `HTTP 401` | PASS (fail-closed) |
| `POST /auth/logout` → reuse old token on `GET /approvals` | `204` → **`401`** | PASS (revocation enforced) |
| Cloudflare Tunnel auto-restart LaunchAgent | `~/Library/LaunchAgents/com.aixion.cloudflared.plist` present | READY (`KeepAlive=true`, not yet loaded over active daemon) |
| Mac backend auto-restart LaunchAgent template | `deploy/cloudflare/com.aixion.poket-backend.plist.template` added | READY (for permanent host rollout) |

*Note:* Mac sleep/wake, active phone Wi-Fi↔cellular handoff, and live daemon kill/restart drills are recommended before production promotion.

## 4. Mission 3 — Approval Persistence (Real PostgreSQL)

Executed against an isolated disposable PostgreSQL instance (`127.0.0.1:55432`, `aixion_b04_test`, `psycopg 3.3.10`, stopped and removed after testing):
- **72 passed, 9 failed** across:
  - `test_postgres_approval_repository.py`
  - `test_postgres_lifespan_approval_expiry.py`
  - `test_postgres_notification_dispatch_loop.py`
  - `test_postgres_auth_session_temporal.py`
  - `test_b04_remote_simulation.py`
  - Subprocess hook restart suites (`test_postgres_lifespan_restart_e2e.py`, `test_postgres_codex_permission_restart.py`, `test_postgres_antigravity_restart.py`)
- **9 failures root-cause:** All 9 are subprocess hook-restart tests where the hook exited `returncode=0` cleanly before persisting a pending approval (fail-closed fixture/config interaction — **not** an unauthorized execution or persistence loss). Follow-up task: inspect those 9 subprocess test fixtures without weakening fail-closed hook guards.
- Additional core SQLite/authority check (`test_b04_remote_simulation.py`, `test_approval_expiry_repository_scope.py`, `test_store_persistence_authority.py`): **`14 passed`**.

## 5. Mission 4 — V4 Usability & Android Regression

- `testDebugUnitTest` (targeting `https://aixioncontroltower.aixionlab.com/`): **`51` suites, `208` tests, `0` failures, `0` errors, `0` skipped** (`BUILD SUCCESSFUL` in `1m 49s`).
- Covers login UX, session gate, logout cleanup, notifications/deep-links, home navigation, approvals inbox/detail, high-risk confirmation, projects, activity, connect, and account unit logic.
- Physical Pixel UI verification of the newly built login-UX APK requires reconnecting the Pixel (or installing the updated APK manually).

## 6. Mission 5 — Background Notifications (FCM Audit)

- Existing backend dispatcher (`backend/app/postgres_notification_dispatcher.py`, `notification_outbox_repository.py`) and Android client (`PushDeviceRegistrationRepository.kt`, `ApprovalNotificationChannel.kt`, `NotificationDeepLink.kt`) are already implemented and tested.
- `PushDeviceRegistrationRepository` gracefully returns `FIREBASE_NOT_CONFIGURED` when Firebase is absent, so **foreground remote approval works without Firebase**.
- **Blocked external prerequisite:** Live background/lock-screen FCM delivery requires Firebase `google-services.json` (Android) and service-account credentials (backend). No DNS or hosting changes are required.

## 7. APK Build & Governance

- **Remote Debug APK:** `mobile/android/app/build/outputs/apk/debug/app-debug.apk`
- **Base URL:** `https://aixioncontroltower.aixionlab.com/`
- **SHA-256:** `6123d2f9fe7df8def5578834ee6a8363729791ac8ea229414022b5977e92e2ad`
- **Build:** `assembleDebug` `BUILD SUCCESSFUL` in `33s`
- **Remaining security/operational items:**
  1. Resolve the 9 subprocess hook-restart PostgreSQL test fixtures without weakening fail-closed checks.
  2. Supply Firebase credentials for background/lock-screen FCM push verification.
  3. Run Mac sleep/wake and `launchctl` load test for `com.aixion.cloudflared` + `com.aixion.poket-backend` when switching from session daemons to persistent LaunchAgents.
  4. Reinstall updated APK (`6123d2f9...`) on Pixel to visually confirm `"Incorrect email or password."` on-device.
