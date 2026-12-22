# Poket B04 Consolidated Continuation & Reliability Closure Report

**Date:** 2026-12-23 (IST) / 2026-12-22T21:51Z  
**Branch:** `integ/b04-v4-remote`  
**Base Cellular Acceptance Commit:** `61e3ad557f04a52de77f3efb6cf7a17e5497337c`  
**Login UX Fix Commit:** `b8830d1c94fcfc7df8cf66e7afc57670c67dd544`  
**Public Endpoint:** `https://aixioncontroltower.aixionlab.com` (Cloudflare Tunnel `poket-mac`, free tier, 4/4 QUIC edges `1xbom11, 1xbom12, 2xnag01`, 0 inbound router ports)  
**Governance:** `docs/build-scope.json` remains at `active: "B04"` (no auto-promotion, no merge to `main`).

## 1. Live Cellular Acceptance (Preserved Baseline)

- **Test A (`ANTIGRAVITY` — Approve):** `approval_84b254df2e15`, Pixel cellular `APPROVED` → `decision 200` → `consume 200` → replay `409` → marker `/tmp/b04_cellular_agy_approve.txt` present (**PASS**).
- **Test B (`CODEX` — Deny):** `approval_e871a697b5a9`, Pixel cellular `DENIED` → `decision 200` → PTY: *"denied by the Control Tower. It did not run."* → replay `409` (`DENIED → APPROVED`) → marker `/tmp/b04_cellular_codex_deny.txt` absent (**PASS**).
- Full details: [B04_CELLULAR_ACCEPTANCE_REPORT.md](B04_CELLULAR_ACCEPTANCE_REPORT.md) and [b04_live_cellular_acceptance.json](b04_live_cellular_acceptance.json).

## 2. P0 — PostgreSQL Persistence & Restart Suite: **81/81 PASSED**

Executed against a disposable local PostgreSQL instance (`127.0.0.1:55432`, `aixion_b04_test`, `psycopg 3.3.10`, stopped and removed after testing):

```text
pytest -q \
  tests/test_postgres_lifespan_restart_e2e.py \
  tests/test_postgres_lifespan_approval_expiry.py \
  tests/test_postgres_approval_repository.py \
  tests/test_postgres_codex_permission_restart.py \
  tests/test_postgres_antigravity_restart.py \
  tests/test_postgres_notification_dispatch_loop.py \
  tests/test_postgres_auth_session_temporal.py \
  tests/test_b04_remote_simulation.py

81 passed, 1 warning in 49.03s
```

### Root Cause of the 9 Previously Failing Tests (All Fixed, Zero Production Changes)

All 9 failures exited cleanly with `rc=0` and:
> `ScopeContract denied (UNCLASSIFIED_TASK_DENIED): Task lacks frozen ScopeContract and explicit trusted legacy_mode=true; failing closed.`

They passed raw env vars instead of a `0600` private `--config` JSON with `"legacy_mode": true` (required by B01/B02 fail-closed hardening so env vars cannot bypass ScopeContract). Fixed strictly in the 3 test fixtures:

| Test File | Repaired Tests | Status |
|---|---|---|
| `backend/tests/test_postgres_lifespan_restart_e2e.py` | 2 (`approve`, `deny`) | **PASS** |
| `backend/tests/test_postgres_codex_permission_restart.py` | 5 (reattach, restart consume, reviewer denial, dead-hook expired lease, missing `provider_call_id`) | **PASS** |
| `backend/tests/test_postgres_antigravity_restart.py` | 2 (`approve`, `deny`) | **PASS** |

## 3. P0 — Login UX Fix & Verification

- Updated `AuthFailure.kt`, `AuthViewModel.kt`, and `AuthFailureTest.kt`.
- Android `testDebugUnitTest` targeting `https://aixioncontroltower.aixionlab.com/`: **`51` suites, `208` tests, `0` failures, `0` errors, `0` skipped** (`BUILD SUCCESSFUL` in `1m 49s`).
- Live backend anti-enumeration check: both wrong email and wrong password return `HTTP 401 {"detail":"Invalid credentials"}`.
- Updated remote debug APK SHA-256: `6123d2f9fe7df8def5578834ee6a8363729791ac8ea229414022b5977e92e2ad`.
- **On-device Pixel screenshots:** Pending USB reconnection (`adb devices -l` currently empty while Pixel is disconnected).

## 4. P0 — Remote Reliability & Recovery Matrix

| Check | Observed Result | Status |
|---|---|---|
| Cloudflare Tunnel `poket-mac` (`cloudflared tunnel info`) | 4/4 QUIC edges (`1xbom11, 1xbom12, 2xnag01`) | **PASS** |
| Public `GET /health` via `aixioncontroltower.aixionlab.com` | `HTTP 200 {"status":"ok","service":"aixion-control-tower"}` | **PASS** |
| Unauthenticated `GET /approvals` | `HTTP 401` | **PASS (fail-closed)** |
| `POST /auth/dev-bootstrap` exposed? | `HTTP 404` | **PASS (disabled)** |
| Duplicate / conflicting decision without fingerprint | `HTTP 409` | **PASS (fail-closed)** |
| Invalid bearer token `GET /approvals` | `HTTP 401` | **PASS (fail-closed)** |
| `POST /auth/logout` → reuse old token on `GET /approvals` | `204` → `401` | **PASS (revoked)** |
| Auto-restart LaunchAgents | `com.aixion.cloudflared.plist` present; `deploy/cloudflare/com.aixion.poket-backend.plist.template` added | **READY** |
| Real PostgreSQL API restart & hook reattach recovery | All 9 subprocess restart E2E tests pass | **PASS** |

*Remaining live drills before production promotion:* Mac sleep/wake test and switching session daemons to persistent `launchctl` agents during a scheduled maintenance window.

## 5. P1 — Background Notifications Status

- Reliable Android background/lock-screen delivery while the app is killed or Doze-idle requires **Firebase Cloud Messaging (FCM)**; HTTP polling cannot reliably wake Doze-idle Android devices without a foreground service notification.
- Backend (`postgres_notification_dispatcher.py`, `notification_outbox_repository.py`) and Android (`PushDeviceRegistrationRepository.kt`, `ApprovalNotificationChannel.kt`, `NotificationDeepLink.kt`) are already implemented and degrade cleanly to `FIREBASE_NOT_CONFIGURED`.
- **Foreground remote approvals work without Firebase**, and zero Spaceship DNS or Cloudflare Tunnel changes are needed.
- **Blocked external prerequisite:** Firebase `google-services.json` (Android) + service-account key (backend).

## 6. P1 — Customer Pairing Status

- Design authority: [DEVICE_PAIRING_DESIGN.md](DEVICE_PAIRING_DESIGN.md) (`POST /agents/pairing-codes`, `POST /agents/pairing-codes/redeem`, Keychain storage, `POST /agents/{agent_id}/token/revoke`).
- Backend grep confirmed **no pairing routes implemented yet** in `backend/app/` — remains a cleanly scoped next feature slice after B04 closure.

## 7. FCM HTTP v1 Audit & Hardening (2026-12-23)

### Explicit Verdict Status
- `PASS_FOREGROUND_CELLULAR`: **PASS** (Antigravity `approval_84b254df2e15` Approve + Codex `approval_e871a697b5a9` Deny over real cellular)
- `PASS_AGENT_RESUME_DENY`: **PASS** (marker A created, marker B absent, PTY denied, replay `409`)
- `PASS_BACKEND_RECOVERY`: **PASS** (real PostgreSQL restart suite `81/81 passed`, `poket-mac` 4/4 QUIC edges, `GET /health 200`)
- `PASS_FCM_BACKGROUND`: **PARTIAL_BLOCKED** (code & tests verified; missing external `google-services.json` + FCM service-account credentials)
- `PASS_FCM_LOCKSCREEN`: **PARTIAL_BLOCKED** (code sets `VISIBILITY_PRIVATE` + generic text; live Pixel lock-screen push pending Firebase credentials)
- **Customer Pairing (`DEVICE_PAIRING_DESIGN.md`):** **NOT_VERIFIED / NOT_IMPLEMENTED** (design only; secondary to live FCM acceptance)

### FCM Implementation Gap Matrix

| Component | Status | Notes |
|---|---|---|
| `backend/app/notifications.py` (`_send_fcm_to_token`) | **VERIFIED** | FCM HTTP v1 OAuth 2.0 ADC, `data`-only payload, generic lock-screen text, `UNREGISTERED` token cleanup, **bounded `android.ttl` (default `600s`, clamped `1..2419200s`) added** |
| `backend/app/postgres_notification_dispatcher.py` | **VERIFIED** | Claim leases + heartbeat renewal, bounded retry backoff (`81/81` PG suite green) |
| `google-auth` in backend venv | **VERIFIED** | `google-auth 2.63.7` installed |
| `ControlTowerMessagingService.kt` | **VERIFIED** | `onNewToken` encrypted, `onMessageReceived` ignores non-approval pushes, generic preview, `IMPORTANCE_HIGH`, `VISIBILITY_PRIVATE`, deep link to `Route.ApprovalDetail` |
| `PushDeviceRegistrationRepository.kt` | **VERIFIED** | Graceful `FIREBASE_NOT_CONFIGURED` fallback; user-bound registration; logout unregister |
| `mobile/android/app/build.gradle.kts` | **EXISTS** | Applies `com.google.gms.google-services` when `AIXION_FIREBASE_CONFIG_ENABLED=true` and `google-services.json` exists |
| Exact Android `applicationId`s | **VERIFIED** | Release: `com.aixion.controltower` · Debug: `com.aixion.controltower.debug` |
| `mobile/android/app/google-services.json` | **MISSING (external)** | Required for live FCM APK build (keep gitignored) |
| `AIXION_FCM_PROJECT_ID` / `GOOGLE_APPLICATION_CREDENTIALS` | **MISSING (external)** | Required for live backend FCM HTTP v1 send (never commit) |

### Regression Executed After `android.ttl` Addition
- `pytest tests/test_notifications.py tests/test_b04_remote_simulation.py tests/test_approval_expiry_repository_scope.py tests/test_store_persistence_authority.py` → **`61 passed, 1 warning in 3.69s`**.
- `docs/build-scope.json` remains at `active: "B04"`; no merge to `main`.

## 8. Live Firebase Cloud Messaging (FCM HTTP v1) Acceptance — **ALL VERDICTS `PASS`** (2026-12-23)

- **Firebase Project:** `poket-control-tower` (Project Number `886186761513`, free **Spark** plan, FCM API V1 enabled, legacy disabled).
- **Android Apps Registered:** `com.aixion.controltower.debug`, `com.aixion.controltower`.
- **FCM-Enabled Remote Debug APK SHA-256:** `ceb6015ab5cb02585bdcccdfec32a64e493dd35a83274d1153410c68043fded1` (`0` `adb reverse` rules, `POST_NOTIFICATIONS: granted=true`).
- **Device Registered:** `device_3272d94a2b2c` (`POST /notifications/devices HTTP/1.1 200 OK`, no token printed or committed).
- **Login UX Verified On-Device:**
  - `Your session expired. Please sign in again.` → [pixel_session_expired.png](pixel_session_expired.png)
  - `Incorrect email or password.` → confirmed directly by founder on Pixel.
- **Root Cause Caught & Fixed:** Local backend startup must pass **`AIXION_DB_PATH`** (not `AIXION_SQLITE_PATH`) so the isolated remote SQLite DB is used.

### Live Locked-Screen / Background FCM End-to-End Test

| Field | Observed Value |
|---|---|
| Approval ID | `approval_899ae7b1802f` (`Antigravity`) |
| Notification ID | `notification_e5cf6a295998` |
| Created (UTC) | `2026-12-22T22:26:01.288219Z` |
| FCM Dispatch | `PENDING → SENDING → SENT` (`push_error=None`, `attempts=1`) |
| Founder Delivery | Confirmed received on Pixel 10 Pro Fold (`49.15.200.76`) |
| Decision (UTC) | `2026-12-22T22:26:28.615312Z` (`POST /approvals/approval_899ae7b1802f/decision 200 OK`) |
| Total Round-Trip | **`27.3 s`** (create → push → tap → approve) |
| Agent Resume | `POST /agents/approvals/approval_899ae7b1802f/consume 200 OK` |
| Marker File | `/tmp/b04_fcm_lockscreen_agy_2.txt` **`present`** (`B04_FCM_LOCKSCREEN_APPROVED`) |
| Antigravity Exit | `SUCCESS` (exit code `0`, `36.57 s`) |

### Final Explicit Verdict Matrix
- **`PASS_FOREGROUND_CELLULAR`:** **PASS** (Antigravity `approval_84b254df2e15` Approve + Codex `approval_e871a697b5a9` Deny)
- **`PASS_FCM_BACKGROUND`:** **PASS**
- **`PASS_FCM_LOCKSCREEN`:** **PASS** (`approval_899ae7b1802f` delivered via real FCM HTTP v1, deep-linked, approved, resumed)
- **`PASS_BACKEND_RECOVERY`:** **PASS** (PostgreSQL suite `81/81 passed`, `poket-mac` 4/4 QUIC edges)
- **`PASS_AGENT_RESUME_DENY`:** **PASS**
- **Evidence JSON:** [b04_fcm_live_acceptance.json](b04_fcm_live_acceptance.json)

## 9. Customer Pairing Backend Implementation (2026-12-23)

Implemented strictly per [DEVICE_PAIRING_DESIGN.md](DEVICE_PAIRING_DESIGN.md):
- **New router:** `backend/app/agent_pairing_routes.py` (mounted before `agent_router` in `backend/app/main.py`)
  - `POST /agents/pairing-codes` — owner-authenticated, issues 128+-bit random single-use pairing code + `qr_payload`, persists only `SHA-256(code)` in dedicated `agent_pairing_codes` table (`TTL = 300 s`), logs `agent.pairing_code_created` (zero plaintext code).
  - `POST /agents/pairing-codes/redeem` — owner-authenticated, constant-time `hmac.compare_digest` hash match, enforces workspace isolation (`403`), expiry (`409`), and single-use replay rejection (`409`); registers `ExternalAgent` scoped strictly to `[project_id]` + 5 approval actions; holds one-time token strictly in ephemeral in-memory handoff (`TTL = 120 s`), logs `agent.paired`.
  - `GET /agents/pairing-codes/{pairing_id}/status` — owner + creator-scoped (`403`); pops ephemeral token on first read (`PAIRED` → `CLAIMED` with `agent_token: null` on subsequent reads).
  - Reuses existing `POST /agents/{agent_id}/token/revoke` for immediate revocation (`401`).
- **Tests:** `backend/tests/test_agent_pairing_routes.py` — **`3/3 passed`**:
  - Happy path + one-time claim + replay `409` + zero plaintext persisted + revoke `401`.
  - Expired code rejected `409`.
  - Cross-workspace redeem and status inspection rejected `403`.
- **Combined backend regression:** `pytest tests/test_agent_pairing_routes.py tests/test_notifications.py tests/test_b04_remote_simulation.py tests/test_approval_expiry_repository_scope.py tests/test_store_persistence_authority.py` → **`64 passed, 1 warning in 3.00s`**.

### Remaining Release Blockers (Before Production Promotion)
1. **Android Connect UI wiring** for QR scan / code entry calling `POST /agents/pairing-codes/redeem` and `POST /agents/{agent_id}/token/revoke`.
2. **PostgreSQL adapter** for `agent_pairing_codes` (current implementation uses SQLite table `agent_pairing_codes`; add PostgreSQL migration/repository before multi-worker cloud rollout).
3. **Unattended Mac LaunchAgent cutover** (`com.aixion.cloudflared.plist` + `com.aixion.poket-backend.plist.template`) and sleep/wake verification.
4. **Governance promotion:** `docs/build-scope.json` remains at `active: "B04"`; no merge to `main`.
