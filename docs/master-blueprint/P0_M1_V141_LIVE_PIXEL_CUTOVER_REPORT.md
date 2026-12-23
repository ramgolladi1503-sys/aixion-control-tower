# Poket P0-M1 v1.41 — Live Pixel Cutover Report

**Date (UTC):** 2026-12-23
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `58c15f2d308d2a158e12116cff87b013fabc99b7`)
**Staging Endpoint:** `https://staging-poket.aixionlab.com/` (`poket-staging` / `36892121-f43a-4047-9f6a-8e3217cb85b8` → `http://127.0.0.1:18088`, cost `$0`, single-Mac dev, **NOT 24/7**).
**APK Installed on Pixel 10 Pro Fold (`61191FDCG000KZ`):** `com.aixion.controltower.debug`, SHA-256 `401c4e4e0dffa91f6425d1c7bfc33a721ab70ed09b19a9f1276acbe17c31aff3` (`-PAIXION_API_BASE_URL=https://staging-poket.aixionlab.com/ -PAIXION_FIREBASE_CONFIG_ENABLED=true`).

## 1. Verified Live Gate Matrix

| Gate | Status | Evidence |
|---|---|---|
| Staging HTTPS health + strict TLS + unauth `401` | `PASS` | `HTTP 200`, `SSL=0`, `/approvals` `401` |
| Production isolation (`~/.cloudflared/config.yml`, port `8000`) | `PASS` | SHA-256 unchanged (`da03e539...`), `PORT_8000_FREE` |
| Public HTTPS auth lifecycle (negative & positive) | `PASS` | `REGISTER=200`, bad login `401`, valid `200`, `/auth/me` `200`, `/projects` `200`, `/approvals` `200`, `LOGOUT=204` |
| Staging APK built & installed on Pixel | `PASS` | SHA-256 `401c4e4e...`, `google-services.json` gitignored (`0600`) |
| Pure-cellular Pixel login (`WIFI_ON=0`, zero `adb reverse`) | `PASS` | `pixel_v141_folded_login_cellular.png`, `pixel_v141_login_401_red.png`, `pixel_v141_home_cellular.png` (`Synced`, `Live backend connected`) |
| Real FCM device registration on staging DB | `PASS` | `kv_store`: `('device_registration', 1)` |
| Automatic FCM push `SENT` (no manual send) | `PASS` | `notification_8d69e53ccb21` & `notification_2cd2fd5ff7a6` both `SENT` (`push_attempts=1`) after copying SA (`0600`) and setting `AIXION_FCM_PROJECT_ID=poket-control-tower` |
| Deep-link tap opens exact Approval Detail | `PASS` | Owner tapped notification on locked LTE Pixel and landed directly on Approval Detail |
| Fail-closed guard for missing installation/session IDs | `PASS` | `approval_1e258426a820` showed `"Decision blocked — The connector installation, session, or invocation identity is missing."` (`pixel_v141_decision_blocked.png`) |
| Owner tap **Approve** → `APPROVED` + same-session resume | `BLOCKED` | On `approval_ce765e859d61`, owner's tap returned **`HTTP 409`** (`pixel_v141_approve_top_banner.png`). Backend fingerprint matched (`STORED_FP == COMPUTED_FP`), `verified_source=True`, `required_actions=[]`; root cause needs targeted HTTP request/response trace |
| Approval Detail UX bug discovered | `OPEN` | `Last Action` `HTTP 409` banner renders at the **top** of the scroll view, invisible when the user taps `Approve` at the bottom |
| `PERSISTENT_PUBLIC_ENDPOINT` | `PARTIAL_LIVE` | Infra, TLS, LaunchAgents, Bridge `CONNECTED`, LTE Pixel login, FCM registration, auto-FCM `SENT`, and deep-link all `PASS`; live `APPROVED` transition blocked by `HTTP 409` |
| `A3_UNFOLDED_BRANDED_LOGIN` | `NOT_RUN` | Pixel remained folded (`1080x2364`) during this session |
| `A3_CLEAN_MAC_PKG` | `CLEAN_MAC_NOT_RUN` | No separate clean Mac/VM |
| `PK08_HOSTED_CI` | `PARTIAL_BLOCKED` | Unchanged, out of scope |

## 2. Captured Evidence (`docs/evidence/p0-m1-v141/`)

- `pixel_v141_folded_login_cellular.png` (LTE-only launch, red centered session-expired message)
- `pixel_v141_login_401_red.png` (LTE-only invalid password `401`, red centered error)
- `pixel_v141_home_cellular.png` (LTE-only Home, `Synced`, `Live backend connected`, `1 project · 0 approvals waiting`)
- `pixel_v141_decision_blocked.png` (fail-closed `Decision blocked` on `approval_1e258426a820`)
- `pixel_v141_after_approve_tap.png` (bottom view after Approve tap on `approval_ce765e859d61`)
- `pixel_v141_approve_top_banner.png` (scrolled top revealing `HTTP 409` `Last Action` banner)

## 3. Next Concrete P0-M1 Step

1. Diagnose the exact `HTTP 409` payload returned on `POST /approvals/{id}/decision` for a real Android tap (log sanitized 409 `detail` on staging backend).
2. Surface `Last Action` / error feedback **adjacent to the Approve/Deny footer** in `ApprovalDetailScreen.kt` (not only at the top of the scroll view) so users immediately see why a tap was rejected.
3. Re-run one human-approved live tap + claim/409/revoke proof, and capture `A3_UNFOLDED_BRANDED_LOGIN` once the Pixel is unfolded.
