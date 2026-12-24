# Poket P0-M1 v1.42 — Live Heartbeat Approval Proof & Android Footer Error Fix

**Date (UTC):** 2026-12-24
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `396dc605da2336e93679576408abe96f06ec8d47`)
**Staging Endpoint:** `https://staging-poket.aixionlab.com/` (`poket-staging` → `http://127.0.0.1:18088`, cost `$0`, single-Mac dev, **NOT 24/7**).
**Installed APK SHA-256:** `6119b306a22542f28d6997b41ce57fa5e187924f7dbbf808e0c031c06cfa5225` (`com.aixion.controltower.debug`, Firebase enabled).

## 1. Root Cause of v1.41 `HTTP 409` (Confirmed, No Security Guard Loosened)

- `POST /agents/approvals` sets `approval.expires_at` using `agent_approval_ttl_seconds` (`600s` / 10 min) while `approval_invocation_leases.expires_at` uses `external_agent_invocation_lease_ttl_seconds` (`60s` without heartbeat).
- In v1.41, `approval_ce765e859d61` was sent without a heartbeat loop, so its lease expired at `23:05:04Z` (`04:35:04 IST`) — `78s` before the owner tapped Approve at `04:36:22 IST`. The backend correctly failed closed with `HTTP 409` (`"Connector invocation is no longer live; reload the request."`).

## 2. Android UX Fixes Delivered

- `mobile/android/app/src/main/java/com/aixion/controltower/feature/approvals/ApprovalDetailScreen.kt`: `Last Action` / error feedback now renders **directly above the Approve/Deny footer** (`palette.danger` for errors, `LiveRegionMode.Polite`), immediately visible even when scrolled to the bottom.
- `mobile/android/app/src/main/java/com/aixion/controltower/feature/approvals/ApprovalsViewModel.kt`: extracts and surfaces the backend's exact sanitized `detail` string on `HTTP 409` instead of replacing it with a generic fingerprint-mismatch message.

## 3. Regression Tests

- **Android (`testDebugUnitTest`):** `223/223` passed (`54` suites, `0` failures, `0` errors, `0` skipped).
- **Bridge (`pytest bridge/tests/`):** `17/17` passed.
- **Backend (`test_p0_m1_reliability_security.py`):** `2/2` passed.

## 4. Live Physical Pixel LTE Heartbeat Approval Proof (`approval_8452f177678e`)

- **Conditions:** `Pixel_10_Pro_Fold` (`1080x2364`, folded), `WIFI_ON=0` (pure LTE), `ADB_REVERSE` empty, screen locked prior to push.
- **Timeline (UTC, 2026-12-24):**
  - `06:57:25.160Z`: `approval_8452f177678e` created (`session: agy-sess-551b2b61-4502-4814-8372-02eba79fc773`, `inv: v142-inv-1798095444`, `inst: poket-bridge-v142-mac`).
  - Automatic FCM dispatch: `notification_ab80ee1968ff` → **`SENT`** (`push_attempts=1`, `push_error=null`, zero manual send).
  - `06:57:45.608Z` (`16.95s` elapsed): Heartbeat #1 renewed lease (`http_status: 200`, `live: true`, extended `expires_at` to `06:58:45.524700Z`).
  - `06:57:58.286Z` (`30.13s` elapsed): Owner tapped **Approve** on locked LTE Pixel → backend committed **`APPROVED`** (`docs/evidence/p0-m1-v142/pixel_v142_approved_lte.png`).
  - Replay `APPROVE` → **`409`**, Conflicting `DENY` → **`409`**.
  - Disposable agent token revoke → **`200`**, subsequent probe → **`401`**.
- **Honest runner gap:** The inline Python runner called `POST /agents/approvals/{id}/claim` (`404`) instead of the actual consume route `POST /agents/approvals/{id}/consume`, so the harmless marker file was not written (`marker_written: false`). Because of this, `PERSISTENT_PUBLIC_ENDPOINT` is **`PASS_LIVE`** for the full human-approved LTE + heartbeat path, while `HUMAN_APPROVE_AND_RESUME` stays **`PARTIAL_VERIFIED`** until the consume route writes the marker in an end-to-end `agy` hook run (note: live `agy` hook resume was already verified in v1.37 on ngrok).
- **Cleanup:** Pixel Wi-Fi restored (`WIFI_RESTORED=1`). Production `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e539...`), `PORT_8000_FREE`.

## 5. Gate Matrix

| Gate | Status | Evidence |
|---|---|---|
| `HTTP 409` root cause & Android footer UX fix | `PASS` | `ApprovalDetailScreen.kt`, `ApprovalsViewModel.kt`, `223/223` Android tests |
| Staging HTTPS, TLS, LaunchAgents, prod isolation | `PASS` | `HTTP 200`, `SSL=0`, `PORT_8000_FREE`, `config.yml` unchanged |
| Bridge `/api/status?probe=1` live | `PASS` | `CONNECTED` (`200`) |
| Live LTE auto-FCM + active heartbeat + human **Approve** | `PASS` | `approval_8452f177678e`, `HB#1 200 live=True`, `APPROVED` (`pixel_v142_approved_lte.png`) |
| Replay/conflict `409` + revoke `200→401` | `PASS` | `replay_409=409`, `conflict_409=409`, `revoke=200->401` |
| Runner consume/marker write on new URL | `PARTIAL` | Script called `/claim` (`404`) instead of `/consume`; `marker_written=false` |
| `PERSISTENT_PUBLIC_ENDPOINT` | `PASS_LIVE` | DNS + tunnel + LaunchAgents + Bridge + LTE Pixel + auto-FCM + live human `APPROVED` (single-Mac, NOT 24/7) |
| `A3_UNFOLDED_BRANDED_LOGIN` | `NOT_RUN` | Pixel remained folded (`1080x2364`) |
| `A3_CLEAN_MAC_PKG` | `CLEAN_MAC_NOT_RUN` | No separate clean Mac/VM |
| `PK08_HOSTED_CI` | `PARTIAL_BLOCKED` | Unchanged, out of scope |
