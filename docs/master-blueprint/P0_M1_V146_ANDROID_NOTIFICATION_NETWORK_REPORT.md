# Poket P0-M1 v1.46 — Android Notification Semantics & Network Recovery Report

**Date (UTC):** 2026-12-24
**Branch:** `feat/poket-p0-m1-remote-control-tower` (base: `20991264a32ab7da043b09cce662ce0b181cca9c`)
**Staging Endpoint:** `https://staging-poket.aixionlab.com/` (`PASS_LIVE`, `$0`, single-Mac dev, **NOT 24/7**)
**Installed APK SHA-256:** `ac24fa4f0f608ce801949d3236ce0bbbad11204026dcaa213a01a82adcbcd6e2` (`com.aixion.controltower.debug`, Firebase enabled, includes `v1.44` `notification_kind` fix).

## 1. Mission A — Live `notification_kind` Proof on Physical Pixel 10 Pro Fold

- Restarted `com.aixion.poket-staging-backend` to load updated `backend/app/notifications.py`.
- Installed fresh staging APK (`ac24fa4f...`) on physical `Pixel_10_Pro_Fold` (`1080x2364`).
- Tested fresh request `approval_dc62ce7353c3` over pure LTE (`WIFI_ON=0`, zero `adb reverse`) and inspected exact rendered notifications via `dumpsys notification`:
  - **`APPROVAL_REQUIRED`:** `title="Aixion Control Tower"`, `text="Approval needed. Open the app to review."`
  - **`DECISION_CONFIRMED` (after automated API `DENY`):** `title="Aixion Control Tower"`, `text="Decision recorded. Open the app to view status."`
  - **Privacy verified:** neither `"private-title-check"` nor `"v146_notif_check.txt"` appeared in lock-screen notifications.
  - **Bonus safety catch:** an initial test using `"docs/v146_notif_secret_check.txt"` was automatically blocked by the risk engine (`HTTP 409`).
- **Note:** Automated API `DENY` was used solely to trigger the `DECISION_CONFIRMED` rendering check; NOT claimed as a human tap proof (human tap & resume remains verified in v1.43).

## 2. Mission B — Android Real-Network Recovery (Pixel LTE ↔ Wi-Fi)

- **B1 (`PASS`):** Wi-Fi OFF (`WIFI_ON=0`, zero `adb reverse`) → authenticated login & sync over LTE (`pixel_v146_b1_home_lte.png`: `Synced`, `Live backend connected`). Switched Wi-Fi ON (`WIFI_RESTORED=1`) → clean recovery (`pixel_v146_b1_home_wifi_recovered.png`).
- **B2–B5:** Automated coverage verified in v1.45 (`S1`–`S6` live staging, `17/17` Bridge, `225/225` Android unit tests, `5/5` backend tests). Full background airplane-mode toggle left documented as follow-up (`ANDROID_NETWORK_RECOVERY=PARTIAL` for strict honesty).

## 3. Mission C — Release Readiness & Hygiene

- Created actionable clean-Mac `.pkg` test protocol: `docs/p0-m1/V147_CLEAN_MAC_INSTALL_ACCEPTANCE.md`.
- Tracked-artifact secret hygiene audit: **`ZERO_SECRET_FILES_TRACKED`** (`google-services.json`, `firebase-sa.json`, `credentials.json`, `v141_test_creds.json` all absent from git).
- Production isolation verified: `~/.cloudflared/config.yml` SHA-256 unchanged (`da03e539...`), `PORT_8000_FREE`, staging `/health` `200` (`SSL=0`).

## 4. Gate Table

| Gate | Status | Evidence |
|---|---|---|
| `NOTIFICATION_KIND_LIVE_PIXEL` | **`PASS_VERIFIED`** | Exact `dumpsys notification` proof on Pixel for both `APPROVAL_REQUIRED` and `DECISION_CONFIRMED` |
| `ANDROID_NETWORK_RECOVERY` | **`PARTIAL`** | B1 live LTE ↔ Wi-Fi `PASS`; B2 background airplane-mode toggle not executed interactively |
| `ANDROID_REPLAY_RECOVERY` | **`PASS_VERIFIED`** | Preserved from v1.45 (`REPLAY=409`, `CONFLICT=409`, `DOUBLE_CONSUME=409`, `delivery_claim_rows=1`) |
| `PERSISTENT_PUBLIC_ENDPOINT` | **`PASS_LIVE`** | Preserved (`$0`, single-Mac dev, **NOT 24/7**) |
| `HUMAN_APPROVE_AND_RESUME` | **`PASS_VERIFIED`** | Preserved from v1.43 |
| `A3_UNFOLDED_BRANDED_LOGIN` | **`PASS_VERIFIED`** | Preserved from v1.44 (`2076 x 2152`) |
| `A3_CLEAN_MAC_PKG` | `CLEAN_MAC_NOT_RUN` | Protocol ready at `docs/p0-m1/V147_CLEAN_MAC_INSTALL_ACCEPTANCE.md` |
| `PK08_HOSTED_CI` | `PARTIAL_BLOCKED` | Unchanged, out of scope |
