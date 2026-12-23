# Poket A3 — Login Connectivity Root Cause & Branding Polish Report (v1.35)

**Date (UTC):** 2026-12-23
**Branch:** `feat/poket-a3-stage2-integration-v1` (worktree: `/Users/madhuram/AixionLab/poket-a3-stage2-wt`)
**Base Commit:** `d77192f7709a98078d660e5803c20700a339c2d2`
**Overall A3 Status:** **`IN_PROGRESS`** *(login connectivity root cause proven & fixed on cellular, branding polished; full unified Bridge-installed Codex `0.180.0` check and clean-Mac `.pkg` test remain open)*

## Root Cause (Phase 0 — Verified Facts)

- **Baked-in APK endpoint:** `BuildConfig.AIXION_API_BASE_URL = "https://inductile-saberlike-elfriede.ngrok-free.dev/"`
- **DNS & TLS:** Both healthy (`REMOTE_IP=2406:da1a:e91:9301:...`, `SSL_VERIFY=0`). Android `INTERNET` permission granted.
- **Actual HTTP failure:** **`HTTP 404`** because **zero local `ngrok` or `uvicorn` staging processes were running** (`PORT_18088_FREE`, `PORT_8000_FREE`, `NO_TUNNEL_OR_UVICORN_RUNNING`) after A3 Stage 2 teardown cleanly stopped them.
- **Conclusion:** Not a DNS, TLS, API path, or Android permission defect. The installed debug APK targets an ephemeral staging tunnel (`ngrok-free.dev`) that only serves traffic while the disposable staging backend + tunnel are active.

## Phase 1 — Real Cellular Login Proof (`wifi_on=0`, zero `adb reverse`)

- Started isolated disposable `uvicorn` (`127.0.0.1:18088`, disposable SQLite) + `ngrok` (`https://inductile-saberlike-elfriede.ngrok-free.dev` → `HTTP_CODE=200 SSL_VERIFY=0`).
- **Fresh APK:** `6364d6bb91c0e136f426d21c43eb138f5c88f91ee4ac68a84bf781052b8f26ec` (before: `aa5d9484c47dfddafc504cfe907e3f9903e88c7f6184658488b023448d63d32d`), built with `-PAIXION_FIREBASE_CONFIG_ENABLED=true`.
- **Android unit tests:** **`221 passed, 0 failures, 0 errors, 0 skipped`**.
- **Physical Pixel 10 Pro Fold pure-cellular IPv6 logs (`2402:8100:...`):**
  1. Launch clean (no error shown before user action): `pixel_a3c_login_clean.png`
  2. Invalid password: `POST /auth/login 401 Unauthorized` → red centered **`"Incorrect email or password."`** (`pixel_a3c_login_invalid_pw.png`)
  3. Valid login: `POST /auth/login 200 OK` → `GET /auth/me 200 OK` → `GET /projects 200 OK` → `POST /notifications/devices 200 OK` → `GET /approvals 200 OK` → **`Live backend connected · Synced`** (`pixel_a3c_home_cellular.png`)
  4. Logout & re-login: `POST /auth/logout 204 No Content` → `POST /auth/login 200 OK` → `GET /auth/me 200 OK`

## Phase 2 — Login Branding Polish

- Replaced the awkward `3 + 1` wrapped feature cue pills (`Stay in control` orphan) with **one calm, centered explanatory line**: `"Approve on the go · Manage agents · Track activity"`.
- Preserved: top-left `PoketConceptMark` + `Poket by AixionLab / Your AI Control Tower`, top-right compact `PoketApprovalHero`, full-screen cool **Sky Cyan (`#38BDF8`) / Iris / Violet / Mint** wave backdrop (zero peach/orange), transparent glass card, and centered red `#F87171` error messages.

## Cleanup & Isolation

- Disposable `ngrok` (`task-6510`) and `uvicorn` (`task-6516`) stopped; `/tmp/poket_a3c_staging` deleted.
- `PORT_18088_FREE`, `PORT_8000_FREE`, `NO_CLOUDFLARED_RUNNING`.
- `~/.cloudflared/config.yml` SHA-256 unchanged: `da03e5391ef1ab4b324fff7009dafef3a073daf3ff1855af2aa54c4a10b4b621`.
- `adb reverse --list` empty; Pixel Wi-Fi restored (`wifi_on=1`).
- Note: `scrcpy` mirroring window remains open per user request (non-mutating display mirror).
